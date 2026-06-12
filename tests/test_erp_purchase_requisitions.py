from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_purchase_requisitions import PurchaseRequisitionsService
from app.backend.erp_vendors import VendorManagementService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def requisition_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    accounts_service = ChartOfAccountsService(
        accounts_path=tmp_path / "data" / "erp" / "chart_of_accounts.csv",
        workflow_operations_path=workflow_operations_path,
    )
    vendor_management_service = VendorManagementService(
        vendors_path=tmp_path / "data" / "erp" / "vendors.csv",
        workflow_operations_path=workflow_operations_path,
    )
    purchase_requisitions_service = PurchaseRequisitionsService(
        requisitions_path=tmp_path / "data" / "erp" / "requisitions.csv",
        lines_path=tmp_path / "data" / "erp" / "requisition_lines.csv",
        accounts_service=accounts_service,
        vendor_management_service=vendor_management_service,
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "vendor_management_service", vendor_management_service)
    monkeypatch.setattr(backend_main, "purchase_requisitions_service", purchase_requisitions_service)
    yield {
        "accounts": accounts_service,
        "vendors": vendor_management_service,
        "requisitions": purchase_requisitions_service,
        "operations_path": workflow_operations_path,
    }


def account_payload(account_code: str = "6000", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "account_code": account_code,
        "account_name": f"Procurement Account {account_code}",
        "account_type": "Expense",
        "normal_balance": "Debit",
        "parent_account_code": "",
        "is_posting_account": True,
        "status": "Active",
        "effective_date": "2026-01-01",
        "retired_date": "",
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def vendor_payload(vendor_number: str = "V-REQ", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "vendor_number": vendor_number,
        "vendor_name": "Preferred Supplier",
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
        "contact_name": "Taylor Supplier",
        "contact_email": "supplier@example.com",
        "contact_phone": "555-0199",
        "banking_reference": "",
        "actor": "ap.manager@example.com",
    }
    payload.update(overrides)
    return payload


def requisition_payload(requisition_number: str = "PR-001", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "requisition_number": requisition_number,
        "requester": "Jordan Buyer",
        "department": "Operations",
        "cost_center": "",
        "requested_date": "2026-06-12",
        "needed_by_date": "2026-06-20",
        "preferred_vendor_id": "",
        "business_justification": "Replace critical lab supplies for production readiness.",
        "currency": "usd",
        "actor": "buyer@example.com",
        "lines": [
            {
                "item_description": "Sterile tubing set",
                "category": "Supplies",
                "quantity": "2",
                "unit_price": "15.25",
                "line_amount": "30.50",
                "gl_account_code": "",
                "department": "Operations",
                "project": "",
                "memo": "Production support",
            },
            {
                "item_description": "Calibration service",
                "category": "Services",
                "quantity": "1",
                "unit_price": "120.00",
                "line_amount": "120.00",
                "gl_account_code": "",
                "department": "Operations",
                "project": "",
                "memo": "Monthly calibration",
            },
        ],
    }
    payload.update(overrides)
    return payload


def update_payload(**overrides: object) -> dict[str, object]:
    payload = requisition_payload()
    payload.pop("requisition_number")
    payload.update(overrides)
    return payload


def commit_account(client: TestClient, payload: dict[str, object]) -> dict[str, object]:
    response = client.post(
        "/api/erp/gl/chart-of-accounts/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def commit_vendor(client: TestClient, payload: dict[str, object]) -> dict[str, object]:
    response = client.post(
        "/api/erp/ap/vendors/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def commit_requisition(client: TestClient, payload: dict[str, object]) -> dict[str, object]:
    response = client.post(
        "/api/erp/procurement/requisitions/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def commit_requisition_action(client: TestClient, requisition_id: str, action: str, reason: str = "") -> dict[str, object]:
    response = client.post(
        f"/api/erp/procurement/requisitions/{requisition_id}/{action}/commit",
        json={"actor": "procurement.manager@example.com", "reason": reason},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def requisition_rows(service: PurchaseRequisitionsService) -> list[dict[str, str]]:
    return read_erp_csv(service.requisitions_path)


def line_rows(service: PurchaseRequisitionsService) -> list[dict[str, str]]:
    return read_erp_csv(service.lines_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    return {str(error["code"]) for error in payload["validation"]["errors"]}


def test_requisition_create_preview_does_not_mutate_data(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]

    response = client.post("/api/erp/procurement/requisitions/preview", json=requisition_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not service.requisitions_path.exists()
    assert not service.lines_path.exists()
    assert read_workflow_operations(service.workflow_operations_path) == []


def test_requisition_create_commit_requires_confirm_generation_header(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]

    response = client.post("/api/erp/procurement/requisitions/commit", json=requisition_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert requisition_rows(service) == []
    assert line_rows(service) == []


def test_requisition_create_commit_writes_header_lines_and_audit_event(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]

    response_payload = commit_requisition(client, requisition_payload("PR-010"))

    rows = requisition_rows(service)
    lines = line_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["requisition_number"] == "PR-010"
    assert rows[0]["status"] == "Draft"
    assert rows[0]["approval_status"] == "Not Submitted"
    assert rows[0]["total_amount"] == "150.50"
    assert rows[0]["currency"] == "USD"
    assert rows[0]["source_workflow"] == "Purchase Requisitions"
    assert len(lines) == 2
    assert {line["line_amount"] for line in lines} == {"30.50", "120.00"}
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Procurement"
    assert operations[-1]["workflow"] == "Purchase Requisitions"
    assert operations[-1]["action"] == "CREATE_REQUISITION"
    assert operations[-1]["record_type"] == "purchase_requisition"
    assert operations[-1]["record_id"] == response_payload["record_id"]
    assert operations[-1]["confirm_generation"] is True


def test_duplicate_requisition_number_is_rejected(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]
    commit_requisition(client, requisition_payload("PR-020"))

    response = client.post("/api/erp/procurement/requisitions/preview", json=requisition_payload("PR-020"))

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "duplicate" in error_codes(response.json())
    assert len(requisition_rows(service)) == 1


def test_missing_requester_is_rejected(requisition_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/procurement/requisitions/preview", json=requisition_payload(requester=""))

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "required" in error_codes(response.json())


def test_invalid_needed_by_date_is_rejected(requisition_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/procurement/requisitions/preview",
        json=requisition_payload(requested_date="2026-06-20", needed_by_date="2026-06-12"),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "date_order" in error_codes(response.json())


def test_missing_business_justification_is_rejected(requisition_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/procurement/requisitions/preview",
        json=requisition_payload(business_justification=""),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "required" in error_codes(response.json())


def test_line_quantity_less_than_or_equal_to_zero_is_rejected(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/procurement/requisitions/preview",
        json=requisition_payload(
            lines=[
                {
                    "item_description": "Invalid quantity",
                    "quantity": "0",
                    "unit_price": "20.00",
                    "line_amount": "0.00",
                }
            ],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "quantity_positive" in error_codes(response.json())


def test_line_amount_and_total_amount_calculate_correctly(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/procurement/requisitions/preview",
        json=requisition_payload(
            "PR-030",
            lines=[
                {
                    "item_description": "Computed line",
                    "quantity": "3",
                    "unit_price": "11.10",
                    "line_amount": "",
                }
            ],
        ),
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["status"] == "preview_ready"
    assert payload["preview"]["lines"][0]["line_amount"] == "33.30"
    assert payload["preview"]["requisition"]["total_amount"] == "33.30"


def test_line_amount_mismatch_is_rejected(requisition_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/procurement/requisitions/preview",
        json=requisition_payload(
            lines=[
                {
                    "item_description": "Mismatch",
                    "quantity": "2",
                    "unit_price": "10.00",
                    "line_amount": "19.99",
                }
            ],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "line_amount_mismatch" in error_codes(response.json())


def test_invalid_preferred_vendor_id_is_rejected(requisition_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/procurement/requisitions/preview",
        json=requisition_payload(preferred_vendor_id="VEND-MISSING"),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "not_found" in error_codes(response.json())


def test_inactive_on_hold_or_blocked_vendor_is_rejected_when_supplied(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    statuses = ["Inactive", "On Hold", "Blocked"]
    vendor_ids = [
        str(commit_vendor(client, vendor_payload(f"V-{status.replace(' ', '-')}", status=status))["record_id"])
        for status in statuses
    ]

    for index, vendor_id in enumerate(vendor_ids, start=1):
        response = client.post(
            "/api/erp/procurement/requisitions/preview",
            json=requisition_payload(f"PR-VENDOR-{index}", preferred_vendor_id=vendor_id),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "validation_failed"
        assert "vendor_not_eligible" in error_codes(response.json())


def test_invalid_gl_account_code_is_rejected_when_supplied(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/procurement/requisitions/preview",
        json=requisition_payload(
            lines=[
                {
                    "item_description": "GL checked line",
                    "quantity": "1",
                    "unit_price": "10.00",
                    "line_amount": "10.00",
                    "gl_account_code": "NOPE",
                }
            ],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "not_found" in error_codes(response.json())


def test_non_posting_account_is_rejected_when_supplied(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_account(client, account_payload("9999", is_posting_account=False))

    response = client.post(
        "/api/erp/procurement/requisitions/preview",
        json=requisition_payload(
            lines=[
                {
                    "item_description": "Non-posting checked line",
                    "quantity": "1",
                    "unit_price": "10.00",
                    "line_amount": "10.00",
                    "gl_account_code": "9999",
                }
            ],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "non_posting_account" in error_codes(response.json())


def test_submit_preview_does_not_mutate_data(requisition_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]
    commit_response = commit_requisition(client, requisition_payload("PR-040"))
    requisition_id = str(commit_response["record_id"])
    before_header = service.requisitions_path.read_text(encoding="utf-8")
    before_lines = service.lines_path.read_text(encoding="utf-8")
    operations_before = read_workflow_operations(service.workflow_operations_path)

    response = client.post(
        f"/api/erp/procurement/requisitions/{requisition_id}/submit/preview",
        json={"actor": "procurement.manager@example.com", "reason": ""},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert service.requisitions_path.read_text(encoding="utf-8") == before_header
    assert service.lines_path.read_text(encoding="utf-8") == before_lines
    assert read_workflow_operations(service.workflow_operations_path) == operations_before


def test_submit_commit_updates_status_and_audit_event(requisition_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]
    commit_response = commit_requisition(client, requisition_payload("PR-050"))
    requisition_id = str(commit_response["record_id"])

    commit_requisition_action(client, requisition_id, "submit")

    rows = requisition_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert rows[0]["status"] == "Pending Approval"
    assert rows[0]["approval_status"] == "Pending Approval"
    assert operations[-1]["action"] == "SUBMIT_REQUISITION"
    assert operations[-1]["status_before"] == "Draft"
    assert operations[-1]["status_after"] == "Pending Approval"


def test_approve_commit_updates_status_and_audit_event(requisition_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]
    commit_response = commit_requisition(client, requisition_payload("PR-060"))
    requisition_id = str(commit_response["record_id"])
    commit_requisition_action(client, requisition_id, "submit")

    commit_requisition_action(client, requisition_id, "approve")

    rows = requisition_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert rows[0]["status"] == "Approved"
    assert rows[0]["approved_by"] == "procurement.manager@example.com"
    assert operations[-1]["action"] == "APPROVE_REQUISITION"
    assert operations[-1]["status_before"] == "Pending Approval"
    assert operations[-1]["status_after"] == "Approved"


def test_reject_commit_updates_status_reason_and_audit_event(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]
    commit_response = commit_requisition(client, requisition_payload("PR-070"))
    requisition_id = str(commit_response["record_id"])
    commit_requisition_action(client, requisition_id, "submit")

    commit_requisition_action(client, requisition_id, "reject", reason="Budget unavailable")

    rows = requisition_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert rows[0]["status"] == "Rejected"
    assert rows[0]["rejection_reason"] == "Budget unavailable"
    assert operations[-1]["action"] == "REJECT_REQUISITION"
    assert operations[-1]["status_before"] == "Pending Approval"
    assert operations[-1]["status_after"] == "Rejected"


def test_cancel_commit_updates_status_reason_and_audit_event(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]
    commit_response = commit_requisition(client, requisition_payload("PR-080"))
    requisition_id = str(commit_response["record_id"])

    commit_requisition_action(client, requisition_id, "cancel", reason="Request no longer needed")

    rows = requisition_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert rows[0]["status"] == "Canceled"
    assert rows[0]["cancel_reason"] == "Request no longer needed"
    assert operations[-1]["action"] == "CANCEL_REQUISITION"
    assert operations[-1]["status_before"] == "Draft"
    assert operations[-1]["status_after"] == "Canceled"


def test_invalid_status_transition_is_rejected(requisition_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]
    commit_response = commit_requisition(client, requisition_payload("PR-090"))
    requisition_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/procurement/requisitions/{requisition_id}/approve/preview",
        json={"actor": "procurement.manager@example.com", "reason": ""},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "invalid_transition" in error_codes(response.json())
    assert requisition_rows(service)[0]["status"] == "Draft"


def test_po_conversion_eligibility_helper_returns_true_only_for_approved(
    requisition_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: PurchaseRequisitionsService = requisition_services["requisitions"]
    approved_response = commit_requisition(client, requisition_payload("PR-100"))
    approved_id = str(approved_response["record_id"])
    canceled_response = commit_requisition(client, requisition_payload("PR-101"))
    canceled_id = str(canceled_response["record_id"])

    assert service.is_requisition_po_conversion_eligible(approved_id) is False
    commit_requisition_action(client, approved_id, "submit")
    assert service.is_requisition_po_conversion_eligible(approved_id) is False
    commit_requisition_action(client, approved_id, "approve")
    commit_requisition_action(client, canceled_id, "cancel", reason="No longer needed")

    assert service.is_requisition_po_conversion_eligible(approved_id) is True
    assert service.is_requisition_po_conversion_eligible("PR-100") is True
    assert service.is_requisition_po_conversion_eligible(canceled_id) is False
