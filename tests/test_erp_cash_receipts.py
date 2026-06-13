from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_ar_invoices import ARInvoicesService
from app.backend.erp_cash_receipts import CashReceiptsService
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_customers import CustomerManagementService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def cash_receipt_services(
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
    cash_receipts_service = CashReceiptsService(
        receipts_path=tmp_path / "data" / "erp" / "cash_receipts.csv",
        applications_path=tmp_path / "data" / "erp" / "cash_receipt_applications.csv",
        customer_management_service=customer_management_service,
        ar_invoices_service=ar_invoices_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "customer_management_service", customer_management_service)
    monkeypatch.setattr(backend_main, "ar_invoices_service", ar_invoices_service)
    monkeypatch.setattr(backend_main, "cash_receipts_service", cash_receipts_service)
    yield {
        "accounts": accounts_service,
        "fiscal_periods": fiscal_periods_service,
        "customers": customer_management_service,
        "ar_invoices": ar_invoices_service,
        "cash_receipts": cash_receipts_service,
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


def ar_invoice_payload(
    invoice_number: str,
    customer_id: str,
    account_code: str = "4000",
    amount: str = "100.00",
    **overrides: object,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "invoice_number": invoice_number,
        "customer_id": customer_id,
        "invoice_date": "2026-06-16",
        "due_date": "2026-07-16",
        "posting_date": "",
        "period_id": "",
        "payment_terms": "Net 30",
        "currency": "USD",
        "tax_amount": "0.00",
        "shipping_amount": "0.00",
        "discount_amount": "0.00",
        "credit_hold_override": False,
        "credit_hold_override_reason": "",
        "notes": "Customer invoice test",
        "actor": "ar.clerk@example.com",
        "lines": [
            {
                "item_description": "Subscription services",
                "category": "Services",
                "quantity": "1",
                "unit_price": amount,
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


def cash_receipt_payload(
    receipt_number: str,
    customer_id: str,
    ar_invoice_id: str | None = None,
    *,
    receipt_amount: str = "100.00",
    application_amount: str = "100.00",
    discount_taken: str = "0.00",
    writeoff_amount: str = "0.00",
    **overrides: object,
) -> dict[str, object]:
    applications: list[dict[str, object]] = []
    if ar_invoice_id:
        applications.append(
            {
                "ar_invoice_id": ar_invoice_id,
                "application_amount": application_amount,
                "discount_taken": discount_taken,
                "writeoff_amount": writeoff_amount,
                "memo": "Cash applied to invoice",
            }
        )
    payload: dict[str, object] = {
        "receipt_number": receipt_number,
        "customer_id": customer_id,
        "receipt_date": "2026-06-18",
        "posting_date": "",
        "period_id": "",
        "payment_method": "ACH",
        "payment_reference": f"ACH-{receipt_number}",
        "currency": "USD",
        "receipt_amount": receipt_amount,
        "notes": "Receipt test",
        "applications": applications,
        "actor": "cash.applications@example.com",
    }
    payload.update(overrides)
    return payload


def update_receipt_payload(create_payload: dict[str, object]) -> dict[str, object]:
    return {key: value for key, value in create_payload.items() if key != "receipt_number"}


def error_codes(payload: dict[str, Any]) -> set[str]:
    errors = payload.get("validation", payload.get("detail", {})).get("errors", [])
    return {str(error["code"]) for error in errors}


def receipt_rows(service: CashReceiptsService) -> list[dict[str, str]]:
    return read_erp_csv(service.receipts_path)


def application_rows(service: CashReceiptsService) -> list[dict[str, str]]:
    return read_erp_csv(service.applications_path)


def invoice_rows(service: ARInvoicesService) -> list[dict[str, str]]:
    return read_erp_csv(service.invoices_path)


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


def commit_cash_receipt(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/ar/cash-receipts/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_cash_receipt_action(
    client: TestClient,
    cash_receipt_id: str,
    action: str,
    **payload: object,
) -> dict[str, Any]:
    body = {
        "actor": "cash.applications@example.com",
        "posting_date": "",
        "period_id": "",
        "void_reason": "",
    }
    body.update(payload)
    response = client.post(
        f"/api/erp/ar/cash-receipts/{cash_receipt_id}/{action}/commit",
        json=body,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def setup_dependencies(client: TestClient) -> tuple[str, str, str]:
    account_id = commit_account(client, account_payload())
    period_id = commit_period(client, fiscal_period_payload())
    customer_id = commit_customer(client, customer_payload())
    return account_id, period_id, customer_id


def create_posted_ar_invoice(
    client: TestClient,
    invoice_number: str,
    customer_id: str,
    period_id: str,
    *,
    amount: str = "100.00",
) -> str:
    invoice_id = commit_ar_invoice(
        client,
        ar_invoice_payload(invoice_number, customer_id, amount=amount),
    )
    commit_ar_invoice_action(client, invoice_id, "submit")
    commit_ar_invoice_action(client, invoice_id, "approve")
    commit_ar_invoice_action(
        client,
        invoice_id,
        "post",
        posting_date="2026-06-18",
        period_id=period_id,
    )
    return invoice_id


def test_eligible_invoice_endpoint_lists_posted_open_invoices(
    cash_receipt_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    _account_id, period_id, customer_id = setup_dependencies(client)
    posted_invoice_id = create_posted_ar_invoice(client, "AR-CR-001", customer_id, period_id)
    commit_ar_invoice(client, ar_invoice_payload("AR-CR-DRAFT", customer_id))

    response = client.get(f"/api/erp/ar/cash-receipts/eligible-invoices?customer_id={customer_id}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 1
    assert payload["eligible_ar_invoices"][0]["ar_invoice_id"] == posted_invoice_id


def test_cash_receipt_create_preview_does_not_mutate_receipts_or_invoices(
    cash_receipt_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    receipt_service: CashReceiptsService = cash_receipt_services["cash_receipts"]
    ar_service: ARInvoicesService = cash_receipt_services["ar_invoices"]
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-002", customer_id, period_id)
    invoice_rows_before = invoice_rows(ar_service)
    operations_before = read_workflow_operations(receipt_service.workflow_operations_path)

    response = client.post(
        "/api/erp/ar/cash-receipts/preview",
        json=cash_receipt_payload("CR-002", customer_id, invoice_id, application_amount="40.00"),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert receipt_rows(receipt_service) == []
    assert application_rows(receipt_service) == []
    assert invoice_rows(ar_service) == invoice_rows_before
    assert read_workflow_operations(receipt_service.workflow_operations_path) == operations_before


def test_cash_receipt_create_commit_requires_confirm_generation_header(
    cash_receipt_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    receipt_service: CashReceiptsService = cash_receipt_services["cash_receipts"]
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-003", customer_id, period_id)

    response = client.post(
        "/api/erp/ar/cash-receipts/commit",
        json=cash_receipt_payload("CR-003", customer_id, invoice_id),
    )

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert receipt_rows(receipt_service) == []
    assert application_rows(receipt_service) == []


def test_cash_receipt_create_commit_writes_draft_and_audit_without_invoice_update(
    cash_receipt_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    receipt_service: CashReceiptsService = cash_receipt_services["cash_receipts"]
    ar_service: ARInvoicesService = cash_receipt_services["ar_invoices"]
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-004", customer_id, period_id)

    receipt_id = commit_cash_receipt(
        client,
        cash_receipt_payload("CR-004", customer_id, invoice_id, application_amount="25.00"),
    )

    receipts = receipt_rows(receipt_service)
    applications = application_rows(receipt_service)
    operations = read_workflow_operations(receipt_service.workflow_operations_path)
    invoice = next(row for row in invoice_rows(ar_service) if row["ar_invoice_id"] == invoice_id)
    assert receipts[0]["cash_receipt_id"] == receipt_id
    assert receipts[0]["status"] == "Draft"
    assert receipts[0]["applied_amount"] == "25"
    assert receipts[0]["unapplied_amount"] == "75"
    assert applications[0]["ar_invoice_id"] == invoice_id
    assert invoice["open_amount"] == "100"
    assert invoice["payment_status"] == "Unpaid"
    assert operations[-1]["action"] == "CREATE_CASH_RECEIPT"


def test_duplicate_receipt_number_is_rejected(cash_receipt_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-005", customer_id, period_id)
    commit_cash_receipt(client, cash_receipt_payload("CR-005", customer_id, invoice_id))

    response = client.post(
        "/api/erp/ar/cash-receipts/preview",
        json=cash_receipt_payload("CR-005", customer_id, invoice_id),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "duplicate" in error_codes(response.json())


def test_missing_customer_id_uses_standard_validation_shape(
    cash_receipt_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    setup_dependencies(client)

    response = client.post(
        "/api/erp/ar/cash-receipts/preview",
        json=cash_receipt_payload("CR-MISSING-CUSTOMER", "", None),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "customer_id"
    assert "required" in error_codes(payload)


def test_inactive_customer_is_rejected(cash_receipt_services: dict[str, Any]) -> None:
    client = TestClient(app)
    setup_dependencies(client)
    inactive_customer_id = commit_customer(client, customer_payload("C-INACTIVE", status="Draft"))

    response = client.post(
        "/api/erp/ar/cash-receipts/preview",
        json=cash_receipt_payload("CR-INACTIVE", inactive_customer_id, None),
    )

    assert response.status_code == 200
    assert "customer_not_active" in error_codes(response.json())


def test_receipt_amount_must_be_positive(cash_receipt_services: dict[str, Any]) -> None:
    client = TestClient(app)
    setup_dependencies(client)
    customer_id = commit_customer(client, customer_payload("C-AMOUNT"))

    response = client.post(
        "/api/erp/ar/cash-receipts/preview",
        json=cash_receipt_payload("CR-ZERO", customer_id, None, receipt_amount="0.00"),
    )

    assert response.status_code == 200
    assert "amount_positive" in error_codes(response.json())


def test_application_requires_same_customer(cash_receipt_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, period_id, customer_id = setup_dependencies(client)
    other_customer_id = commit_customer(client, customer_payload("C-OTHER"))
    other_invoice_id = create_posted_ar_invoice(client, "AR-OTHER", other_customer_id, period_id)

    response = client.post(
        "/api/erp/ar/cash-receipts/preview",
        json=cash_receipt_payload("CR-CUST-MISMATCH", customer_id, other_invoice_id),
    )

    assert response.status_code == 200
    assert "customer_mismatch" in error_codes(response.json())


def test_non_posted_invoice_is_rejected(cash_receipt_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, _period_id, customer_id = setup_dependencies(client)
    draft_invoice_id = commit_ar_invoice(client, ar_invoice_payload("AR-DRAFT-CR", customer_id))

    response = client.post(
        "/api/erp/ar/cash-receipts/preview",
        json=cash_receipt_payload("CR-DRAFT-INVOICE", customer_id, draft_invoice_id),
    )

    assert response.status_code == 200
    assert "invoice_not_posted" in error_codes(response.json())


def test_application_amount_cannot_exceed_invoice_open_amount(
    cash_receipt_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-006", customer_id, period_id)

    response = client.post(
        "/api/erp/ar/cash-receipts/preview",
        json=cash_receipt_payload(
            "CR-006",
            customer_id,
            invoice_id,
            receipt_amount="150.00",
            application_amount="125.00",
        ),
    )

    assert response.status_code == 200
    assert "amount_exceeds_open_invoice" in error_codes(response.json())


def test_post_preview_does_not_mutate_receipt_or_invoice(
    cash_receipt_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    receipt_service: CashReceiptsService = cash_receipt_services["cash_receipts"]
    ar_service: ARInvoicesService = cash_receipt_services["ar_invoices"]
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-007", customer_id, period_id)
    receipt_id = commit_cash_receipt(
        client,
        cash_receipt_payload("CR-007", customer_id, invoice_id, application_amount="40.00"),
    )
    receipts_before = receipt_rows(receipt_service)
    applications_before = application_rows(receipt_service)
    invoices_before = invoice_rows(ar_service)

    response = client.post(
        f"/api/erp/ar/cash-receipts/{receipt_id}/post/preview",
        json={
            "actor": "cash.applications@example.com",
            "posting_date": "2026-06-18",
            "period_id": period_id,
            "void_reason": "",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert receipt_rows(receipt_service) == receipts_before
    assert application_rows(receipt_service) == applications_before
    assert invoice_rows(ar_service) == invoices_before


def test_post_commit_partially_applies_cash_and_appends_audit(
    cash_receipt_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    receipt_service: CashReceiptsService = cash_receipt_services["cash_receipts"]
    ar_service: ARInvoicesService = cash_receipt_services["ar_invoices"]
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-008", customer_id, period_id)
    receipt_id = commit_cash_receipt(
        client,
        cash_receipt_payload("CR-008", customer_id, invoice_id, application_amount="40.00"),
    )

    commit_cash_receipt_action(
        client,
        receipt_id,
        "post",
        posting_date="2026-06-18",
        period_id=period_id,
    )

    receipt = receipt_rows(receipt_service)[0]
    application = application_rows(receipt_service)[0]
    invoice = next(row for row in invoice_rows(ar_service) if row["ar_invoice_id"] == invoice_id)
    operations = read_workflow_operations(receipt_service.workflow_operations_path)
    assert receipt["status"] == "Posted"
    assert invoice["open_amount"] == "60"
    assert invoice["payment_status"] == "Partially Paid"
    assert application["invoice_open_amount_before"] == "100"
    assert application["invoice_open_amount_after"] == "60"
    assert operations[-1]["action"] == "POST_CASH_RECEIPT"
    assert operations[-1]["result_summary"]["affected_invoice_ids"] == [invoice_id]


def test_post_commit_fully_applies_cash_and_marks_invoice_paid(
    cash_receipt_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    ar_service: ARInvoicesService = cash_receipt_services["ar_invoices"]
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-009", customer_id, period_id)
    receipt_id = commit_cash_receipt(client, cash_receipt_payload("CR-009", customer_id, invoice_id))

    commit_cash_receipt_action(
        client,
        receipt_id,
        "post",
        posting_date="2026-06-18",
        period_id=period_id,
    )

    invoice = next(row for row in invoice_rows(ar_service) if row["ar_invoice_id"] == invoice_id)
    assert invoice["open_amount"] == "0"
    assert invoice["payment_status"] == "Paid"


def test_unapplied_cash_is_allowed_and_reported(cash_receipt_services: dict[str, Any]) -> None:
    client = TestClient(app)
    receipt_service: CashReceiptsService = cash_receipt_services["cash_receipts"]
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-010", customer_id, period_id)
    receipt_id = commit_cash_receipt(
        client,
        cash_receipt_payload(
            "CR-010",
            customer_id,
            invoice_id,
            receipt_amount="150.00",
            application_amount="100.00",
        ),
    )

    commit_cash_receipt_action(
        client,
        receipt_id,
        "post",
        posting_date="2026-06-18",
        period_id=period_id,
    )

    receipt = receipt_rows(receipt_service)[0]
    unapplied = receipt_service.unapplied_cash(customer_id)
    balance = receipt_service.customer_balance_reporting(customer_id)
    assert receipt["applied_amount"] == "100"
    assert receipt["unapplied_amount"] == "50"
    assert unapplied["unapplied_cash_amount"] == "50"
    assert balance["net_customer_balance"] == "-50"


def test_post_requires_open_period(cash_receipt_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-011", customer_id, period_id)
    receipt_id = commit_cash_receipt(client, cash_receipt_payload("CR-011", customer_id, invoice_id))

    response = client.post(
        f"/api/erp/ar/cash-receipts/{receipt_id}/post/preview",
        json={
            "actor": "cash.applications@example.com",
            "posting_date": "2026-07-01",
            "period_id": period_id,
            "void_reason": "",
        },
    )

    assert response.status_code == 200
    assert "period_not_open" in error_codes(response.json())


def test_posted_receipt_is_immutable_except_void(cash_receipt_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-012", customer_id, period_id)
    receipt_id = commit_cash_receipt(client, cash_receipt_payload("CR-012", customer_id, invoice_id))
    commit_cash_receipt_action(
        client,
        receipt_id,
        "post",
        posting_date="2026-06-18",
        period_id=period_id,
    )

    response = client.post(
        f"/api/erp/ar/cash-receipts/{receipt_id}/preview",
        json=update_receipt_payload(cash_receipt_payload("CR-012", customer_id, invoice_id)),
    )

    assert response.status_code == 200
    assert "immutable_status" in error_codes(response.json())


def test_void_commit_restores_invoice_balance_and_appends_audit(
    cash_receipt_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    receipt_service: CashReceiptsService = cash_receipt_services["cash_receipts"]
    ar_service: ARInvoicesService = cash_receipt_services["ar_invoices"]
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-013", customer_id, period_id)
    receipt_id = commit_cash_receipt(
        client,
        cash_receipt_payload("CR-013", customer_id, invoice_id, application_amount="40.00"),
    )
    commit_cash_receipt_action(
        client,
        receipt_id,
        "post",
        posting_date="2026-06-18",
        period_id=period_id,
    )

    commit_cash_receipt_action(
        client,
        receipt_id,
        "void",
        void_reason="Customer payment returned",
    )

    receipt = receipt_rows(receipt_service)[0]
    invoice = next(row for row in invoice_rows(ar_service) if row["ar_invoice_id"] == invoice_id)
    operations = read_workflow_operations(receipt_service.workflow_operations_path)
    assert receipt["status"] == "Voided"
    assert receipt["void_reason"] == "Customer payment returned"
    assert invoice["open_amount"] == "100"
    assert invoice["payment_status"] == "Unpaid"
    assert operations[-1]["action"] == "VOID_CASH_RECEIPT"


def test_invalid_status_transition_is_rejected(cash_receipt_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, period_id, customer_id = setup_dependencies(client)
    invoice_id = create_posted_ar_invoice(client, "AR-CR-014", customer_id, period_id)
    receipt_id = commit_cash_receipt(client, cash_receipt_payload("CR-014", customer_id, invoice_id))

    response = client.post(
        f"/api/erp/ar/cash-receipts/{receipt_id}/void/preview",
        json={
            "actor": "cash.applications@example.com",
            "posting_date": "",
            "period_id": "",
            "void_reason": "Not yet posted",
        },
    )

    assert response.status_code == 200
    assert "invalid_status_transition" in error_codes(response.json())
