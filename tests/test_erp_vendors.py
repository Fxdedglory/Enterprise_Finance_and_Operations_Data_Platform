from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_vendors import VendorManagementService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def vendor_management_service(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[VendorManagementService]:
    service = VendorManagementService(
        vendors_path=tmp_path / "data" / "erp" / "vendors.csv",
        workflow_operations_path=tmp_path / "metadata" / "workflow_operations.json",
    )
    monkeypatch.setattr(backend_main, "vendor_management_service", service)
    yield service


def vendor_payload(vendor_number: str = "V-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "vendor_number": vendor_number,
        "vendor_name": "Northwind Medical Supplies",
        "vendor_type": "Supplier",
        "tax_id": "12-3456789",
        "payment_terms": "Net 30",
        "default_currency": "USD",
        "status": "Active",
        "address_line1": "100 Supply Way",
        "address_line2": "",
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98101",
        "country": "US",
        "contact_name": "Avery Stone",
        "contact_email": "avery@example.com",
        "contact_phone": "555-0100",
        "banking_reference": "",
        "actor": "ap.manager@example.com",
    }
    payload.update(overrides)
    return payload


def commit_vendor(
    client: TestClient,
    payload: dict[str, object],
) -> dict[str, object]:
    response = client.post(
        "/api/erp/ap/vendors/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def vendor_rows(service: VendorManagementService) -> list[dict[str, str]]:
    return read_erp_csv(service.vendors_path)


def test_vendor_create_preview_does_not_mutate_data(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/ap/vendors/preview", json=vendor_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not vendor_management_service.vendors_path.exists()
    assert read_workflow_operations(vendor_management_service.workflow_operations_path) == []


def test_vendor_create_commit_requires_confirm_generation_header(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/ap/vendors/commit", json=vendor_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert vendor_rows(vendor_management_service) == []
    assert read_workflow_operations(vendor_management_service.workflow_operations_path) == []


def test_vendor_create_commit_writes_csv_record_and_appends_audit_event(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)

    response_payload = commit_vendor(client, vendor_payload(vendor_number="V-110", default_currency="usd"))

    rows = vendor_rows(vendor_management_service)
    operations = read_workflow_operations(vendor_management_service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["vendor_number"] == "V-110"
    assert rows[0]["default_currency"] == "USD"
    assert rows[0]["status"] == "Active"
    assert rows[0]["source_workflow"] == "Vendor Management"
    assert rows[0]["source_operation_id"] == operations[0]["operation_id"]
    assert len(operations) == 1
    assert operations[0]["module"] == "ERP"
    assert operations[0]["domain"] == "Accounts Payable"
    assert operations[0]["workflow"] == "Vendor Management"
    assert operations[0]["action"] == "CREATE_VENDOR"
    assert operations[0]["record_type"] == "vendor"
    assert operations[0]["record_id"] == response_payload["record_id"]
    assert operations[0]["confirm_generation"] is True
    assert operations[0]["result_summary"]["transaction_eligible"] is True


def test_duplicate_vendor_number_is_rejected(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)
    commit_vendor(client, vendor_payload(vendor_number="V-120"))

    response = client.post("/api/erp/ap/vendors/preview", json=vendor_payload(vendor_number="V-120"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "vendor_number"
    assert payload["validation"]["errors"][0]["code"] == "duplicate"
    assert len(vendor_rows(vendor_management_service)) == 1


def test_missing_vendor_name_is_rejected(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/ap/vendors/preview", json=vendor_payload(vendor_name=""))

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "vendor_name"
    assert payload["validation"]["errors"][0]["code"] == "required"
    assert not vendor_management_service.vendors_path.exists()


def test_invalid_contact_email_is_rejected(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/ap/vendors/preview", json=vendor_payload(contact_email="not-email"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "contact_email"
    assert payload["validation"]["errors"][0]["code"] == "invalid_email"


def test_default_currency_is_normalized_or_invalid_rejected(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)
    commit_vendor(client, vendor_payload(vendor_number="V-130", default_currency="eur"))

    invalid_response = client.post(
        "/api/erp/ap/vendors/preview",
        json=vendor_payload(vendor_number="V-131", default_currency="US1"),
    )

    rows = vendor_rows(vendor_management_service)
    payload = invalid_response.json()
    assert rows[0]["default_currency"] == "EUR"
    assert invalid_response.status_code == 200
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "default_currency"
    assert payload["validation"]["errors"][0]["code"] == "invalid_currency"


def test_vendor_status_change_preview_does_not_mutate_data(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)
    commit_response = commit_vendor(client, vendor_payload(vendor_number="V-140"))
    vendor_id = str(commit_response["record_id"])
    before = vendor_management_service.vendors_path.read_text(encoding="utf-8")

    response = client.post(
        f"/api/erp/ap/vendors/{vendor_id}/status/preview",
        json={"status": "On Hold", "actor": "ap.manager@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert vendor_management_service.vendors_path.read_text(encoding="utf-8") == before


def test_vendor_status_change_commit_updates_status_and_audit_event(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)
    commit_response = commit_vendor(client, vendor_payload(vendor_number="V-150"))
    vendor_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/ap/vendors/{vendor_id}/status/commit",
        json={"status": "On Hold", "actor": "ap.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    rows = vendor_rows(vendor_management_service)
    operations = read_workflow_operations(vendor_management_service.workflow_operations_path)
    assert response.status_code == 200
    assert rows[0]["status"] == "On Hold"
    assert operations[-1]["action"] == "CHANGE_VENDOR_STATUS"
    assert operations[-1]["status_before"] == "Active"
    assert operations[-1]["status_after"] == "On Hold"
    assert operations[-1]["record_id"] == vendor_id
    assert operations[-1]["result_summary"]["transaction_eligible"] is False


def test_invalid_vendor_status_transition_is_rejected(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)
    commit_response = commit_vendor(client, vendor_payload(vendor_number="V-160", status="Inactive"))
    vendor_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/ap/vendors/{vendor_id}/status/preview",
        json={"status": "Active", "actor": "ap.manager@example.com"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "status"
    assert payload["validation"]["errors"][0]["code"] == "invalid_transition"
    assert "reactivation workflow" in payload["validation"]["errors"][0]["message"]
    assert vendor_rows(vendor_management_service)[0]["status"] == "Inactive"


def test_vendor_eligibility_helper_returns_true_only_for_active(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)
    active_response = commit_vendor(client, vendor_payload(vendor_number="V-170", status="Active"))
    inactive_response = commit_vendor(client, vendor_payload(vendor_number="V-171", status="Inactive"))

    assert vendor_management_service.is_vendor_transaction_eligible(str(active_response["record_id"])) is True
    assert vendor_management_service.is_vendor_transaction_eligible("V-170") is True
    assert vendor_management_service.is_vendor_transaction_eligible(str(inactive_response["record_id"])) is False
    assert vendor_management_service.is_vendor_transaction_eligible("V-171") is False


def test_banking_reference_change_is_represented_in_audit_summary(
    vendor_management_service: VendorManagementService,
) -> None:
    client = TestClient(app)
    commit_response = commit_vendor(client, vendor_payload(vendor_number="V-180"))
    vendor_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/ap/vendors/{vendor_id}/commit",
        json=vendor_payload(
            vendor_number="ignored-on-update",
            vendor_name="Northwind Medical Supplies",
            banking_reference="ACH-UPDATED",
        ),
        headers={"X-Confirm-Generation": "true"},
    )

    operations = read_workflow_operations(vendor_management_service.workflow_operations_path)
    assert response.status_code == 200
    assert operations[-1]["action"] == "UPDATE_VENDOR"
    assert operations[-1]["request_summary"]["banking_reference_changed"] is True
    assert operations[-1]["result_summary"]["banking_reference_changed"] is True
