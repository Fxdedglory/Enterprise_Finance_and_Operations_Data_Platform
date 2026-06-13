from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_customers import CustomerManagementService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def customer_management_service(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[CustomerManagementService]:
    service = CustomerManagementService(
        customers_path=tmp_path / "data" / "erp" / "customers.csv",
        workflow_operations_path=tmp_path / "metadata" / "workflow_operations.json",
    )
    monkeypatch.setattr(backend_main, "customer_management_service", service)
    yield service


def customer_payload(customer_number: str = "C-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "customer_number": customer_number,
        "customer_name": "Contoso Retail Group",
        "customer_type": "Commercial",
        "tax_id": "98-7654321",
        "payment_terms": "Net 30",
        "default_currency": "USD",
        "credit_limit": "25000.00",
        "status": "Active",
        "billing_address_line1": "200 Market Street",
        "billing_address_line2": "",
        "billing_city": "Seattle",
        "billing_state": "WA",
        "billing_postal_code": "98101",
        "billing_country": "US",
        "shipping_address_line1": "200 Market Street",
        "shipping_address_line2": "",
        "shipping_city": "Seattle",
        "shipping_state": "WA",
        "shipping_postal_code": "98101",
        "shipping_country": "US",
        "contact_name": "Jordan Lee",
        "contact_email": "jordan@example.com",
        "contact_phone": "555-0200",
        "actor": "ar.manager@example.com",
    }
    payload.update(overrides)
    return payload


def commit_customer(
    client: TestClient,
    payload: dict[str, object],
) -> dict[str, object]:
    response = client.post(
        "/api/erp/ar/customers/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def customer_rows(service: CustomerManagementService) -> list[dict[str, str]]:
    return read_erp_csv(service.customers_path)


def test_customer_create_preview_does_not_mutate_data(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/ar/customers/preview", json=customer_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not customer_management_service.customers_path.exists()
    assert read_workflow_operations(customer_management_service.workflow_operations_path) == []


def test_customer_create_commit_requires_confirm_generation_header(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/ar/customers/commit", json=customer_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert customer_rows(customer_management_service) == []
    assert read_workflow_operations(customer_management_service.workflow_operations_path) == []


def test_customer_create_commit_writes_csv_record_and_appends_audit_event(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)

    response_payload = commit_customer(client, customer_payload(customer_number="C-110", default_currency="usd"))

    rows = customer_rows(customer_management_service)
    operations = read_workflow_operations(customer_management_service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["customer_number"] == "C-110"
    assert rows[0]["default_currency"] == "USD"
    assert rows[0]["credit_limit"] == "25000.00"
    assert rows[0]["status"] == "Active"
    assert rows[0]["source_workflow"] == "Customer Management"
    assert rows[0]["source_operation_id"] == operations[0]["operation_id"]
    assert len(operations) == 1
    assert operations[0]["module"] == "ERP"
    assert operations[0]["domain"] == "Accounts Receivable"
    assert operations[0]["workflow"] == "Customer Management"
    assert operations[0]["action"] == "CREATE_CUSTOMER"
    assert operations[0]["record_type"] == "customer"
    assert operations[0]["record_id"] == response_payload["record_id"]
    assert operations[0]["confirm_generation"] is True
    assert operations[0]["result_summary"]["customer_number"] == "C-110"
    assert operations[0]["result_summary"]["customer_name"] == "Contoso Retail Group"
    assert operations[0]["result_summary"]["customer_type"] == "Commercial"
    assert operations[0]["result_summary"]["default_currency"] == "USD"
    assert operations[0]["result_summary"]["credit_limit"] == "25000.00"
    assert operations[0]["result_summary"]["status"] == "Active"
    assert operations[0]["result_summary"]["invoice_eligible"] is True


def test_duplicate_customer_number_is_rejected(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)
    commit_customer(client, customer_payload(customer_number="C-120"))

    response = client.post("/api/erp/ar/customers/preview", json=customer_payload(customer_number="C-120"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "customer_number"
    assert payload["validation"]["errors"][0]["code"] == "duplicate"
    assert len(customer_rows(customer_management_service)) == 1


def test_missing_customer_name_is_rejected(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/ar/customers/preview", json=customer_payload(customer_name=""))

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "customer_name"
    assert payload["validation"]["errors"][0]["code"] == "required"
    assert not customer_management_service.customers_path.exists()


def test_invalid_contact_email_is_rejected(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/ar/customers/preview", json=customer_payload(contact_email="not-email"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "contact_email"
    assert payload["validation"]["errors"][0]["code"] == "invalid_email"


def test_invalid_credit_limit_is_rejected(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)

    nonnumeric = client.post(
        "/api/erp/ar/customers/preview",
        json=customer_payload(customer_number="C-130", credit_limit="not-money"),
    )
    negative = client.post(
        "/api/erp/ar/customers/preview",
        json=customer_payload(customer_number="C-131", credit_limit="-1.00"),
    )

    assert nonnumeric.status_code == 200
    assert nonnumeric.json()["status"] == "validation_failed"
    assert nonnumeric.json()["validation"]["errors"][0]["code"] == "invalid_money"
    assert negative.status_code == 200
    assert negative.json()["status"] == "validation_failed"
    assert negative.json()["validation"]["errors"][0]["code"] == "negative_credit_limit"


def test_default_currency_is_normalized_or_invalid_rejected(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)
    commit_customer(client, customer_payload(customer_number="C-140", default_currency="eur"))

    invalid_response = client.post(
        "/api/erp/ar/customers/preview",
        json=customer_payload(customer_number="C-141", default_currency="US1"),
    )

    rows = customer_rows(customer_management_service)
    payload = invalid_response.json()
    assert rows[0]["default_currency"] == "EUR"
    assert invalid_response.status_code == 200
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "default_currency"
    assert payload["validation"]["errors"][0]["code"] == "invalid_currency"


def test_customer_status_change_preview_does_not_mutate_data(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)
    commit_response = commit_customer(client, customer_payload(customer_number="C-150"))
    customer_id = str(commit_response["record_id"])
    before = customer_management_service.customers_path.read_text(encoding="utf-8")

    response = client.post(
        f"/api/erp/ar/customers/{customer_id}/status/preview",
        json={"status": "Credit Hold", "actor": "ar.manager@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert customer_management_service.customers_path.read_text(encoding="utf-8") == before


def test_customer_status_change_commit_updates_status_and_audit_event(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)
    commit_response = commit_customer(client, customer_payload(customer_number="C-160"))
    customer_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/ar/customers/{customer_id}/status/commit",
        json={"status": "Credit Hold", "actor": "ar.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    rows = customer_rows(customer_management_service)
    operations = read_workflow_operations(customer_management_service.workflow_operations_path)
    assert response.status_code == 200
    assert rows[0]["status"] == "Credit Hold"
    assert operations[-1]["action"] == "CHANGE_CUSTOMER_STATUS"
    assert operations[-1]["status_before"] == "Active"
    assert operations[-1]["status_after"] == "Credit Hold"
    assert operations[-1]["record_id"] == customer_id
    assert operations[-1]["result_summary"]["invoice_eligible"] is False


def test_invalid_customer_status_transition_is_rejected(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)
    commit_response = commit_customer(client, customer_payload(customer_number="C-170", status="Inactive"))
    customer_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/ar/customers/{customer_id}/status/preview",
        json={"status": "Active", "actor": "ar.manager@example.com"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "status"
    assert payload["validation"]["errors"][0]["code"] == "invalid_transition"
    assert "reactivation workflow" in payload["validation"]["errors"][0]["message"]
    assert customer_rows(customer_management_service)[0]["status"] == "Inactive"


def test_customer_invoice_eligibility_helper_returns_true_only_for_active(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)
    active_response = commit_customer(client, customer_payload(customer_number="C-180", status="Active"))
    draft_response = commit_customer(client, customer_payload(customer_number="C-181", status="Draft"))
    hold_response = commit_customer(client, customer_payload(customer_number="C-182", status="Credit Hold"))
    blocked_response = commit_customer(client, customer_payload(customer_number="C-183", status="Blocked"))
    inactive_response = commit_customer(client, customer_payload(customer_number="C-184", status="Inactive"))

    assert customer_management_service.is_customer_invoice_eligible(str(active_response["record_id"])) is True
    assert customer_management_service.is_customer_invoice_eligible("C-180") is True
    assert customer_management_service.is_customer_invoice_eligible(str(draft_response["record_id"])) is False
    assert customer_management_service.is_customer_invoice_eligible(str(hold_response["record_id"])) is False
    assert customer_management_service.is_customer_invoice_eligible(str(blocked_response["record_id"])) is False
    assert customer_management_service.is_customer_invoice_eligible(str(inactive_response["record_id"])) is False


def test_customer_credit_hold_helper_and_balance_scaffold(
    customer_management_service: CustomerManagementService,
) -> None:
    client = TestClient(app)
    hold_response = commit_customer(client, customer_payload(customer_number="C-190", status="Credit Hold"))
    active_response = commit_customer(client, customer_payload(customer_number="C-191", status="Active"))

    balance = customer_management_service.customer_balance_summary(str(active_response["record_id"]))

    assert customer_management_service.is_customer_on_credit_hold(str(hold_response["record_id"])) is True
    assert customer_management_service.is_customer_on_credit_hold("C-190") is True
    assert customer_management_service.is_customer_on_credit_hold(str(active_response["record_id"])) is False
    assert balance["customer_number"] == "C-191"
    assert balance["open_balance"] == "0.00"
    assert balance["source"] == "customer_management_scaffold"
