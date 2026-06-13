from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_ar_invoices import ARInvoicesService
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_customers import CustomerManagementService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def ar_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    accounts_service = ChartOfAccountsService(
        accounts_path=tmp_path / "data" / "erp" / "chart_of_accounts.csv",
        workflow_operations_path=workflow_operations_path,
    )
    fiscal_periods_service = FiscalPeriodsService(
        periods_path=tmp_path / "data" / "erp" / "fiscal_periods.csv",
        workflow_operations_path=workflow_operations_path,
    )
    customer_management_service = CustomerManagementService(
        customers_path=tmp_path / "data" / "erp" / "customers.csv",
        workflow_operations_path=workflow_operations_path,
    )
    ar_invoices_service = ARInvoicesService(
        invoices_path=tmp_path / "data" / "erp" / "ar_invoices.csv",
        lines_path=tmp_path / "data" / "erp" / "ar_invoice_lines.csv",
        distributions_path=tmp_path / "data" / "erp" / "ar_invoice_distributions.csv",
        customer_management_service=customer_management_service,
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "customer_management_service", customer_management_service)
    monkeypatch.setattr(backend_main, "ar_invoices_service", ar_invoices_service)
    yield {
        "accounts": accounts_service,
        "fiscal_periods": fiscal_periods_service,
        "customers": customer_management_service,
        "ar_invoices": ar_invoices_service,
        "operations_path": workflow_operations_path,
    }


def account_payload(account_code: str = "4000", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "account_code": account_code,
        "account_name": "Product Revenue",
        "account_type": "Revenue",
        "normal_balance": "Credit",
        "parent_account_code": "",
        "is_posting_account": True,
        "status": "Active",
        "effective_date": "2026-01-01",
        "retired_date": "",
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def fiscal_period_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "fiscal_year": "2026",
        "period_number": "6",
        "period_name": "Jun 2026",
        "start_date": "2026-06-01",
        "end_date": "2026-06-30",
        "status": "Open",
        "is_adjustment_period": False,
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def customer_payload(customer_number: str = "C-AR", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "customer_number": customer_number,
        "customer_name": "Northwind Stores",
        "customer_type": "Commercial",
        "tax_id": "98-7654321",
        "payment_terms": "Net 30",
        "default_currency": "USD",
        "credit_limit": "50000.00",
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


def ar_invoice_payload(invoice_number: str, customer_id: str, account_code: str = "4000", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "invoice_number": invoice_number,
        "customer_id": customer_id,
        "invoice_date": "2026-06-16",
        "due_date": "2026-07-16",
        "posting_date": "",
        "period_id": "",
        "payment_terms": "Net 30",
        "currency": "usd",
        "tax_amount": "1.00",
        "shipping_amount": "2.00",
        "discount_amount": "3.00",
        "credit_hold_override": False,
        "credit_hold_override_reason": "",
        "notes": "Customer invoice test",
        "actor": "ar.clerk@example.com",
        "lines": [
            {
                "item_description": "Subscription services",
                "category": "Services",
                "quantity": "2",
                "unit_price": "12.50",
                "line_amount": "",
                "revenue_account_code": account_code,
                "department": "Sales",
                "project": "",
                "memo": "Monthly services",
            }
        ],
    }
    payload.update(overrides)
    return payload


def update_payload_from_create(payload: dict[str, object]) -> dict[str, object]:
    return {key: value for key, value in payload.items() if key != "invoice_number"}


def commit_account(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/gl/chart-of-accounts/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_period(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/gl/fiscal-periods/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_customer(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/ar/customers/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_ar_invoice(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/ar/invoices/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_ar_invoice_action(
    client: TestClient,
    ar_invoice_id: str,
    action: str,
    **payload: object,
) -> dict[str, Any]:
    body = {
        "actor": "ar.manager@example.com",
        "reason": "",
        "posting_date": "",
        "period_id": "",
        "credit_hold_override": False,
        "credit_hold_override_reason": "",
    }
    body.update(payload)
    response = client.post(
        f"/api/erp/ar/invoices/{ar_invoice_id}/{action}/commit",
        json=body,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def setup_ar_dependencies(client: TestClient) -> tuple[str, str]:
    account_id = commit_account(client, account_payload())
    customer_id = commit_customer(client, customer_payload())
    return account_id, customer_id


def invoice_rows(service: ARInvoicesService) -> list[dict[str, str]]:
    return read_erp_csv(service.invoices_path)


def invoice_line_rows(service: ARInvoicesService) -> list[dict[str, str]]:
    return read_erp_csv(service.lines_path)


def invoice_distribution_rows(service: ARInvoicesService) -> list[dict[str, str]]:
    return read_erp_csv(service.distributions_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    errors = payload.get("validation", payload.get("detail", {})).get("errors", [])
    return {str(error["code"]) for error in errors}


def test_ar_invoice_create_preview_does_not_mutate_data(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ar_service: ARInvoicesService = ar_services["ar_invoices"]
    _account_id, customer_id = setup_ar_dependencies(client)
    operations_before = read_workflow_operations(ar_service.workflow_operations_path)

    response = client.post(
        "/api/erp/ar/invoices/preview",
        json=ar_invoice_payload("AR-001", customer_id),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not ar_service.invoices_path.exists()
    assert not ar_service.lines_path.exists()
    assert not ar_service.distributions_path.exists()
    assert read_workflow_operations(ar_service.workflow_operations_path) == operations_before


def test_ar_invoice_create_commit_requires_confirm_generation_header(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ar_service: ARInvoicesService = ar_services["ar_invoices"]
    _account_id, customer_id = setup_ar_dependencies(client)

    response = client.post(
        "/api/erp/ar/invoices/commit",
        json=ar_invoice_payload("AR-002", customer_id),
    )

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert invoice_rows(ar_service) == []
    assert invoice_line_rows(ar_service) == []


def test_ar_invoice_create_commit_writes_records_calculates_amounts_and_appends_audit(
    ar_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    ar_service: ARInvoicesService = ar_services["ar_invoices"]
    _account_id, customer_id = setup_ar_dependencies(client)

    ar_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-003", customer_id))

    invoices = invoice_rows(ar_service)
    lines = invoice_line_rows(ar_service)
    distributions = invoice_distribution_rows(ar_service)
    operations = read_workflow_operations(ar_service.workflow_operations_path)
    assert len(invoices) == 1
    assert invoices[0]["ar_invoice_id"] == ar_invoice_id
    assert invoices[0]["subtotal_amount"] == "25"
    assert invoices[0]["tax_amount"] == "1"
    assert invoices[0]["shipping_amount"] == "2"
    assert invoices[0]["discount_amount"] == "3"
    assert invoices[0]["total_amount"] == "25"
    assert invoices[0]["open_amount"] == "0"
    assert invoices[0]["currency"] == "USD"
    assert len(lines) == 1
    assert lines[0]["line_amount"] == "25"
    assert len(distributions) >= 2
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Accounts Receivable"
    assert operations[-1]["workflow"] == "AR Invoices"
    assert operations[-1]["action"] == "CREATE_AR_INVOICE"
    assert operations[-1]["record_type"] == "ar_invoice"
    assert operations[-1]["record_id"] == ar_invoice_id
    assert operations[-1]["result_summary"]["invoice_number"] == "AR-003"
    assert operations[-1]["result_summary"]["customer_id"] == customer_id
    assert operations[-1]["result_summary"]["total_amount"] == "25"
    assert operations[-1]["result_summary"]["payment_status"] == "Unpaid"


def test_duplicate_invoice_number_is_rejected(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, customer_id = setup_ar_dependencies(client)
    commit_ar_invoice(client, ar_invoice_payload("AR-004", customer_id))

    response = client.post(
        "/api/erp/ar/invoices/preview",
        json=ar_invoice_payload("AR-004", customer_id),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "duplicate" in error_codes(response.json())


def test_missing_customer_id_is_rejected(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_account(client, account_payload())

    response = client.post(
        "/api/erp/ar/invoices/preview",
        json=ar_invoice_payload("AR-005", ""),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert "required" in error_codes(payload)


def test_draft_blocked_inactive_and_credit_hold_customer_are_rejected(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_account(client, account_payload())
    for index, status in enumerate(["Draft", "Blocked", "Inactive", "Credit Hold"], start=1):
        customer_id = commit_customer(client, customer_payload(f"C-AR-{index}", status=status))
        response = client.post(
            "/api/erp/ar/invoices/preview",
            json=ar_invoice_payload(f"AR-CUST-{index}", customer_id),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "validation_failed"
        assert "customer_not_invoice_eligible" in error_codes(response.json())


def test_credit_hold_customer_posting_requires_override_reason(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    customer_service: CustomerManagementService = ar_services["customers"]
    _account_id, customer_id = setup_ar_dependencies(client)
    period_id = commit_period(client, fiscal_period_payload())
    ar_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-006", customer_id))
    commit_ar_invoice_action(client, ar_invoice_id, "submit")
    commit_ar_invoice_action(client, ar_invoice_id, "approve")
    customer_service._replace_customer(
        customer_service.list_customers(),
        customer_id,
        {**customer_service.list_customers()[0], "status": "Credit Hold"},
    )

    blocked = client.post(
        f"/api/erp/ar/invoices/{ar_invoice_id}/post/preview",
        json={"actor": "ar.manager@example.com", "posting_date": "2026-06-20", "period_id": period_id},
    )
    allowed = client.post(
        f"/api/erp/ar/invoices/{ar_invoice_id}/post/preview",
        json={
            "actor": "ar.manager@example.com",
            "posting_date": "2026-06-20",
            "period_id": period_id,
            "credit_hold_override": True,
            "credit_hold_override_reason": "CFO approved credit hold shipment.",
        },
    )

    assert blocked.status_code == 200
    assert blocked.json()["status"] == "validation_failed"
    assert "customer_not_invoice_eligible" in error_codes(blocked.json())
    assert allowed.status_code == 200
    assert allowed.json()["status"] == "preview_ready"


def test_invalid_due_date_currency_quantity_and_amounts_are_rejected(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, customer_id = setup_ar_dependencies(client)

    response = client.post(
        "/api/erp/ar/invoices/preview",
        json=ar_invoice_payload(
            "AR-007",
            customer_id,
            currency="US",
            due_date="2026-06-01",
            discount_amount="-1.00",
            lines=[
                {
                    "item_description": "Bad line",
                    "category": "Services",
                    "quantity": "0",
                    "unit_price": "12.50",
                    "line_amount": "1.00",
                    "revenue_account_code": "4000",
                }
            ],
        ),
    )

    assert response.status_code == 200
    codes = error_codes(response.json())
    assert "invalid_due_date" in codes
    assert "invalid_currency" in codes
    assert "quantity_positive" in codes
    assert "line_amount_mismatch" in codes
    assert "invalid_amount" in codes


def test_invalid_and_nonposting_revenue_accounts_are_rejected(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, customer_id = setup_ar_dependencies(client)
    commit_account(client, account_payload("4100", is_posting_account=False))

    invalid_response = client.post(
        "/api/erp/ar/invoices/preview",
        json=ar_invoice_payload("AR-008", customer_id, account_code="9999"),
    )
    nonposting_response = client.post(
        "/api/erp/ar/invoices/preview",
        json=ar_invoice_payload("AR-009", customer_id, account_code="4100"),
    )

    assert invalid_response.status_code == 200
    assert "account_not_found" in error_codes(invalid_response.json())
    assert nonposting_response.status_code == 200
    assert "account_not_posting" in error_codes(nonposting_response.json())


def test_posting_requires_open_fiscal_period(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, customer_id = setup_ar_dependencies(client)
    ar_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-010", customer_id))
    commit_ar_invoice_action(client, ar_invoice_id, "submit")
    commit_ar_invoice_action(client, ar_invoice_id, "approve")

    response = client.post(
        f"/api/erp/ar/invoices/{ar_invoice_id}/post/preview",
        json={"actor": "ar.manager@example.com", "posting_date": "2026-06-20", "period_id": "FP-2026-6"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "posting_period_not_open" in error_codes(response.json())


def test_submit_preview_does_not_mutate_data(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ar_service: ARInvoicesService = ar_services["ar_invoices"]
    _account_id, customer_id = setup_ar_dependencies(client)
    ar_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-011", customer_id))
    before = ar_service.invoices_path.read_text(encoding="utf-8")

    response = client.post(
        f"/api/erp/ar/invoices/{ar_invoice_id}/submit/preview",
        json={"actor": "ar.manager@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert ar_service.invoices_path.read_text(encoding="utf-8") == before


def test_submit_approve_reject_post_and_void_actions_update_status_and_audit(
    ar_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    ar_service: ARInvoicesService = ar_services["ar_invoices"]
    _account_id, customer_id = setup_ar_dependencies(client)
    period_id = commit_period(client, fiscal_period_payload())
    posting_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-012", customer_id))
    rejected_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-013", customer_id))
    void_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-014", customer_id))

    commit_ar_invoice_action(client, posting_invoice_id, "submit")
    commit_ar_invoice_action(client, posting_invoice_id, "approve")
    commit_ar_invoice_action(
        client,
        posting_invoice_id,
        "post",
        posting_date="2026-06-20",
        period_id=period_id,
    )
    commit_ar_invoice_action(client, rejected_invoice_id, "submit")
    commit_ar_invoice_action(client, rejected_invoice_id, "reject", reason="Incorrect bill-to account")
    commit_ar_invoice_action(client, rejected_invoice_id, "void", reason="Reissued under a corrected invoice")
    commit_ar_invoice_action(client, void_invoice_id, "void", reason="Duplicate draft")

    invoices = {invoice["ar_invoice_id"]: invoice for invoice in invoice_rows(ar_service)}
    operations = read_workflow_operations(ar_service.workflow_operations_path)
    assert invoices[posting_invoice_id]["status"] == "Posted"
    assert invoices[posting_invoice_id]["open_amount"] == invoices[posting_invoice_id]["total_amount"]
    assert invoices[posting_invoice_id]["payment_status"] == "Unpaid"
    assert invoices[posting_invoice_id]["posted_by"] == "ar.manager@example.com"
    assert invoices[rejected_invoice_id]["status"] == "Voided"
    assert invoices[rejected_invoice_id]["rejection_reason"] == "Incorrect bill-to account"
    assert invoices[void_invoice_id]["status"] == "Voided"
    assert operations[-1]["action"] == "VOID_AR_INVOICE"
    assert any(operation["action"] == "SUBMIT_AR_INVOICE" for operation in operations)
    assert any(operation["action"] == "APPROVE_AR_INVOICE" for operation in operations)
    assert any(operation["action"] == "REJECT_AR_INVOICE" for operation in operations)
    assert any(operation["action"] == "POST_AR_INVOICE" for operation in operations)


def test_posted_invoice_cannot_be_edited(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, customer_id = setup_ar_dependencies(client)
    period_id = commit_period(client, fiscal_period_payload())
    ar_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-015", customer_id))
    commit_ar_invoice_action(client, ar_invoice_id, "submit")
    commit_ar_invoice_action(client, ar_invoice_id, "approve")
    commit_ar_invoice_action(client, ar_invoice_id, "post", posting_date="2026-06-20", period_id=period_id)

    response = client.post(
        f"/api/erp/ar/invoices/{ar_invoice_id}/preview",
        json=update_payload_from_create(ar_invoice_payload("AR-015", customer_id)),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "immutable_status" in error_codes(response.json())


def test_invalid_status_transition_is_rejected(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, customer_id = setup_ar_dependencies(client)
    ar_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-016", customer_id))

    response = client.post(
        f"/api/erp/ar/invoices/{ar_invoice_id}/approve/preview",
        json={"actor": "ar.manager@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "invalid_status_transition" in error_codes(response.json())


def test_open_balance_and_future_receipt_helpers(ar_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ar_service: ARInvoicesService = ar_services["ar_invoices"]
    _account_id, customer_id = setup_ar_dependencies(client)
    period_id = commit_period(client, fiscal_period_payload())
    posted_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-017", customer_id))
    draft_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-018", customer_id))
    commit_ar_invoice_action(client, posted_invoice_id, "submit")
    commit_ar_invoice_action(client, posted_invoice_id, "approve")
    commit_ar_invoice_action(client, posted_invoice_id, "post", posting_date="2026-06-20", period_id=period_id)

    open_balance = ar_service.get_open_invoice_balance(posted_invoice_id)
    customer_balance = ar_service.customer_open_balance(customer_id)
    aging_inputs = ar_service.ar_aging_inputs()

    assert open_balance is not None
    assert open_balance["invoice_number"] == "AR-017"
    assert ar_service.get_open_invoice_balance(draft_invoice_id) is None
    assert customer_balance["open_balance"] == "25"
    assert customer_balance["invoice_count"] == 1
    assert ar_service.is_cash_receipt_application_eligible(posted_invoice_id) is True
    assert ar_service.is_cash_receipt_application_eligible(draft_invoice_id) is False
    assert aging_inputs == [
        {
            "ar_invoice_id": posted_invoice_id,
            "invoice_number": "AR-017",
            "customer_id": customer_id,
            "customer_number": "C-AR",
            "invoice_date": "2026-06-16",
            "due_date": "2026-07-16",
            "total_amount": "25",
            "open_amount": "25",
            "payment_status": "Unpaid",
        }
    ]
