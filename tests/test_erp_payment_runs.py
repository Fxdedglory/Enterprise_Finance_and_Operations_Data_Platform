from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_ap_invoices import APInvoicesService
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_payment_runs import PaymentRunsService
from app.backend.erp_purchase_orders import PurchaseOrdersService
from app.backend.erp_purchase_requisitions import PurchaseRequisitionsService
from app.backend.erp_receiving import ReceivingService
from app.backend.erp_vendors import VendorManagementService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def payment_services(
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
    purchase_orders_service = PurchaseOrdersService(
        orders_path=tmp_path / "data" / "erp" / "purchase_orders.csv",
        lines_path=tmp_path / "data" / "erp" / "purchase_order_lines.csv",
        accounts_service=accounts_service,
        vendor_management_service=vendor_management_service,
        purchase_requisitions_service=purchase_requisitions_service,
        workflow_operations_path=workflow_operations_path,
    )
    receiving_service = ReceivingService(
        receipts_path=tmp_path / "data" / "erp" / "receipts.csv",
        lines_path=tmp_path / "data" / "erp" / "receipt_lines.csv",
        purchase_orders_service=purchase_orders_service,
        workflow_operations_path=workflow_operations_path,
    )
    ap_invoices_service = APInvoicesService(
        invoices_path=tmp_path / "data" / "erp" / "ap_invoices.csv",
        lines_path=tmp_path / "data" / "erp" / "ap_invoice_lines.csv",
        matches_path=tmp_path / "data" / "erp" / "ap_invoice_matches.csv",
        vendor_management_service=vendor_management_service,
        purchase_orders_service=purchase_orders_service,
        receiving_service=receiving_service,
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    payment_runs_service = PaymentRunsService(
        runs_path=tmp_path / "data" / "erp" / "payment_runs.csv",
        lines_path=tmp_path / "data" / "erp" / "payment_run_lines.csv",
        ap_invoices_service=ap_invoices_service,
        vendor_management_service=vendor_management_service,
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "vendor_management_service", vendor_management_service)
    monkeypatch.setattr(backend_main, "purchase_requisitions_service", purchase_requisitions_service)
    monkeypatch.setattr(backend_main, "purchase_orders_service", purchase_orders_service)
    monkeypatch.setattr(backend_main, "receiving_service", receiving_service)
    monkeypatch.setattr(backend_main, "ap_invoices_service", ap_invoices_service)
    monkeypatch.setattr(backend_main, "payment_runs_service", payment_runs_service)
    yield {
        "accounts": accounts_service,
        "fiscal_periods": fiscal_periods_service,
        "vendors": vendor_management_service,
        "ap_invoices": ap_invoices_service,
        "payment_runs": payment_runs_service,
        "operations_path": workflow_operations_path,
    }


def account_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "account_code": "6000",
        "account_name": "Supplies Expense",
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


def vendor_payload(vendor_number: str = "V-PAY", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "vendor_number": vendor_number,
        "vendor_name": "Payment Supplier",
        "vendor_type": "Supplier",
        "tax_id": "12-3456789",
        "payment_terms": "Net 30",
        "default_currency": "USD",
        "status": "Active",
        "address_line1": "100 Payment Way",
        "address_line2": "",
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98101",
        "country": "US",
        "contact_name": "Payable Contact",
        "contact_email": "payable@example.com",
        "contact_phone": "555-0199",
        "banking_reference": "",
        "actor": "ap.manager@example.com",
    }
    payload.update(overrides)
    return payload


def invoice_payload(invoice_number: str, vendor_id: str, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "invoice_number": invoice_number,
        "vendor_id": vendor_id,
        "vendor_invoice_number": f"SUP-{invoice_number}",
        "invoice_type": "Non-PO",
        "po_id": "",
        "receipt_id": "",
        "invoice_date": "2026-06-16",
        "due_date": "2026-07-16",
        "posting_date": "",
        "period_id": "",
        "payment_terms": "Net 30",
        "currency": "USD",
        "tax_amount": "0.00",
        "shipping_amount": "0.00",
        "hold_reason": "",
        "actor": "ap.clerk@example.com",
        "lines": [
            {
                "item_description": "Consulting services",
                "category": "Services",
                "quantity_invoiced": "2",
                "unit_price": "50.00",
                "line_amount": "",
                "gl_account_code": "6000",
                "department": "Finance",
                "project": "",
                "memo": "Monthly services",
            }
        ],
    }
    payload.update(overrides)
    return payload


def payment_run_payload(
    payment_run_number: str,
    invoice_ids: list[str],
    **overrides: object,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "payment_run_number": payment_run_number,
        "payment_date": "2026-06-25",
        "payment_method": "ACH",
        "currency": "USD",
        "payment_reference": "",
        "notes": "Weekly AP disbursement.",
        "actor": "ap.payments@example.com",
        "lines": [
            {
                "ap_invoice_id": invoice_id,
                "payment_amount": "",
                "discount_amount": "0.00",
                "memo": "Scheduled payment",
            }
            for invoice_id in invoice_ids
        ],
    }
    payload.update(overrides)
    return payload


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


def commit_vendor(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/ap/vendors/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_vendor_status(client: TestClient, vendor_id: str, status: str) -> None:
    response = client.post(
        f"/api/erp/ap/vendors/{vendor_id}/status/commit",
        json={"status": status, "actor": "ap.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def commit_invoice(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/ap/invoices/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_invoice_action(client: TestClient, ap_invoice_id: str, action: str, **payload: object) -> None:
    body = {"actor": "ap.manager@example.com", "reason": "", "posting_date": "", "period_id": ""}
    body.update(payload)
    response = client.post(
        f"/api/erp/ap/invoices/{ap_invoice_id}/{action}/commit",
        json=body,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def commit_posted_invoice(
    client: TestClient,
    vendor_id: str,
    period_id: str,
    invoice_number: str,
) -> str:
    invoice_id = commit_invoice(client, invoice_payload(invoice_number, vendor_id))
    commit_invoice_action(client, invoice_id, "submit")
    commit_invoice_action(client, invoice_id, "approve")
    commit_invoice_action(client, invoice_id, "post", posting_date="2026-06-20", period_id=period_id)
    return invoice_id


def commit_payment_run(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/ap/payment-runs/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_payment_run_action(
    client: TestClient,
    payment_run_id: str,
    action: str,
    **payload: object,
) -> dict[str, Any]:
    body = {"actor": "ap.payments@example.com", "reason": "", "payment_reference": ""}
    body.update(payload)
    response = client.post(
        f"/api/erp/ap/payment-runs/{payment_run_id}/{action}/commit",
        json=body,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def setup_payment_dependencies(client: TestClient) -> tuple[str, str]:
    commit_account(client, account_payload())
    period_id = commit_period(client, fiscal_period_payload())
    vendor_id = commit_vendor(client, vendor_payload())
    return vendor_id, period_id


def payment_run_rows(service: PaymentRunsService) -> list[dict[str, str]]:
    return read_erp_csv(service.runs_path)


def payment_run_line_rows(service: PaymentRunsService) -> list[dict[str, str]]:
    return read_erp_csv(service.lines_path)


def invoice_rows(service: APInvoicesService) -> list[dict[str, str]]:
    return read_erp_csv(service.invoices_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    errors = payload.get("validation", payload.get("detail", {})).get("errors", [])
    return {str(error["code"]) for error in errors}


def test_eligible_invoices_endpoint_returns_only_posted_unpaid_invoices(
    payment_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = payment_services["ap_invoices"]
    vendor_id, period_id = setup_payment_dependencies(client)
    eligible_invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-001")
    paid_invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-002")
    draft_invoice_id = commit_invoice(client, invoice_payload("AP-PAY-003", vendor_id))
    ap_service.update_invoice_payment_statuses(
        {paid_invoice_id: "Paid"},
        timestamp="2026-06-25T00:00:00Z",
        actor="test@example.com",
        operation_id="test-op",
        source_workflow="Payment Runs",
    )

    response = client.get("/api/erp/ap/payment-runs/eligible-invoices")

    assert response.status_code == 200
    invoice_ids = {invoice["ap_invoice_id"] for invoice in response.json()["eligible_invoices"]}
    assert eligible_invoice_id in invoice_ids
    assert paid_invoice_id not in invoice_ids
    assert draft_invoice_id not in invoice_ids


def test_payment_run_create_preview_does_not_mutate_data(payment_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = payment_services["ap_invoices"]
    payment_service: PaymentRunsService = payment_services["payment_runs"]
    vendor_id, period_id = setup_payment_dependencies(client)
    invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-004")
    invoice_csv_before = ap_service.invoices_path.read_text(encoding="utf-8")
    operations_before = read_workflow_operations(payment_service.workflow_operations_path)

    response = client.post(
        "/api/erp/ap/payment-runs/preview",
        json=payment_run_payload("PAY-001", [invoice_id]),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not payment_service.runs_path.exists()
    assert not payment_service.lines_path.exists()
    assert ap_service.invoices_path.read_text(encoding="utf-8") == invoice_csv_before
    assert read_workflow_operations(payment_service.workflow_operations_path) == operations_before


def test_payment_run_create_commit_requires_confirm_generation_header(
    payment_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    payment_service: PaymentRunsService = payment_services["payment_runs"]
    vendor_id, period_id = setup_payment_dependencies(client)
    invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-005")

    response = client.post(
        "/api/erp/ap/payment-runs/commit",
        json=payment_run_payload("PAY-002", [invoice_id]),
    )

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert not payment_service.runs_path.exists()
    assert not payment_service.lines_path.exists()


def test_payment_run_create_commit_writes_records_calculates_total_and_appends_audit(
    payment_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    payment_service: PaymentRunsService = payment_services["payment_runs"]
    vendor_id, period_id = setup_payment_dependencies(client)
    invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-006")

    payment_run_id = commit_payment_run(
        client,
        payment_run_payload(
            "PAY-003",
            [invoice_id],
            lines=[
                {
                    "ap_invoice_id": invoice_id,
                    "payment_amount": "100.00",
                    "discount_amount": "5.00",
                    "memo": "Early-pay discount",
                }
            ],
        ),
    )

    runs = payment_run_rows(payment_service)
    lines = payment_run_line_rows(payment_service)
    operations = read_workflow_operations(payment_service.workflow_operations_path)
    assert len(runs) == 1
    assert runs[0]["payment_run_id"] == payment_run_id
    assert runs[0]["status"] == "Draft"
    assert runs[0]["total_invoice_count"] == "1"
    assert runs[0]["total_payment_amount"] == "95"
    assert len(lines) == 1
    assert lines[0]["net_payment_amount"] == "95"
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Accounts Payable"
    assert operations[-1]["workflow"] == "Payment Runs"
    assert operations[-1]["action"] == "CREATE_PAYMENT_RUN"
    assert operations[-1]["record_type"] == "payment_run"
    assert operations[-1]["record_id"] == payment_run_id


def test_payment_run_create_validation_rejects_duplicates_empty_selection_and_bad_amounts(
    payment_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    vendor_id, period_id = setup_payment_dependencies(client)
    invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-007")
    commit_payment_run(client, payment_run_payload("PAY-004", [invoice_id]))

    duplicate = client.post(
        "/api/erp/ap/payment-runs/preview",
        json=payment_run_payload("PAY-004", [invoice_id]),
    )
    empty = client.post(
        "/api/erp/ap/payment-runs/preview",
        json=payment_run_payload("PAY-005", []),
    )
    bad_amounts = client.post(
        "/api/erp/ap/payment-runs/preview",
        json=payment_run_payload(
            "PAY-006",
            [invoice_id],
            currency="US",
            lines=[
                {
                    "ap_invoice_id": invoice_id,
                    "payment_amount": "0",
                    "discount_amount": "0.00",
                    "memo": "Bad amount",
                },
                {
                    "ap_invoice_id": invoice_id,
                    "payment_amount": "101.00",
                    "discount_amount": "0.00",
                    "memo": "Too much",
                },
            ],
        ),
    )

    assert duplicate.status_code == 200
    assert duplicate.json()["status"] == "validation_failed"
    assert "duplicate" in error_codes(duplicate.json())
    assert empty.status_code == 200
    assert "minimum_lines" in error_codes(empty.json())
    assert bad_amounts.status_code == 200
    codes = error_codes(bad_amounts.json())
    assert "invalid_currency" in codes
    assert "amount_positive" in codes
    assert "amount_exceeds_open_invoice" in codes
    assert "duplicate_invoice" in codes


def test_payment_run_rejects_ineligible_invoice_statuses(payment_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor_id, _period_id = setup_payment_dependencies(client)
    draft_invoice_id = commit_invoice(client, invoice_payload("AP-PAY-008", vendor_id))
    pending_invoice_id = commit_invoice(client, invoice_payload("AP-PAY-009", vendor_id))
    commit_invoice_action(client, pending_invoice_id, "submit")
    rejected_invoice_id = commit_invoice(client, invoice_payload("AP-PAY-010", vendor_id))
    commit_invoice_action(client, rejected_invoice_id, "submit")
    commit_invoice_action(client, rejected_invoice_id, "reject", reason="Duplicate")
    voided_invoice_id = commit_invoice(client, invoice_payload("AP-PAY-011", vendor_id))
    commit_invoice_action(client, voided_invoice_id, "void", reason="Entered in error")

    response = client.post(
        "/api/erp/ap/payment-runs/preview",
        json=payment_run_payload(
            "PAY-007",
            [draft_invoice_id, pending_invoice_id, rejected_invoice_id, voided_invoice_id],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    codes = error_codes(response.json())
    assert "invoice_not_payment_eligible" in codes
    assert "invoice_not_posted" in codes


def test_payment_run_rejects_paid_scheduled_and_inactive_vendor_invoices(
    payment_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = payment_services["ap_invoices"]
    vendor_id, period_id = setup_payment_dependencies(client)
    paid_invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-012")
    scheduled_invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-013")
    inactive_vendor_invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-014")
    ap_service.update_invoice_payment_statuses(
        {paid_invoice_id: "Paid"},
        timestamp="2026-06-25T00:00:00Z",
        actor="test@example.com",
        operation_id="test-op-paid",
        source_workflow="Payment Runs",
    )
    scheduled_run_id = commit_payment_run(client, payment_run_payload("PAY-008", [scheduled_invoice_id]))
    commit_payment_run_action(client, scheduled_run_id, "submit")
    commit_payment_run_action(client, scheduled_run_id, "approve")
    commit_payment_run_action(client, scheduled_run_id, "schedule")
    commit_vendor_status(client, vendor_id, "On Hold")

    response = client.post(
        "/api/erp/ap/payment-runs/preview",
        json=payment_run_payload(
            "PAY-009",
            [paid_invoice_id, scheduled_invoice_id, inactive_vendor_invoice_id],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    codes = error_codes(response.json())
    assert "invoice_already_paid" in codes
    assert "invoice_in_payment_run" in codes
    assert "invoice_already_scheduled" in codes
    assert "vendor_not_transaction_eligible" in codes


def test_payment_run_submit_approve_reject_actions_update_status_and_audit(
    payment_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    payment_service: PaymentRunsService = payment_services["payment_runs"]
    vendor_id, period_id = setup_payment_dependencies(client)
    approval_invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-015")
    rejected_invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-016")
    approval_run_id = commit_payment_run(client, payment_run_payload("PAY-010", [approval_invoice_id]))
    rejected_run_id = commit_payment_run(client, payment_run_payload("PAY-011", [rejected_invoice_id]))

    commit_payment_run_action(client, approval_run_id, "submit")
    commit_payment_run_action(client, approval_run_id, "approve")
    commit_payment_run_action(client, rejected_run_id, "submit")
    commit_payment_run_action(client, rejected_run_id, "reject", reason="Cash forecast hold")

    runs = {run["payment_run_id"]: run for run in payment_run_rows(payment_service)}
    operations = read_workflow_operations(payment_service.workflow_operations_path)
    assert runs[approval_run_id]["status"] == "Approved"
    assert runs[approval_run_id]["approved_by"] == "ap.payments@example.com"
    assert runs[rejected_run_id]["status"] == "Rejected"
    assert runs[rejected_run_id]["rejection_reason"] == "Cash forecast hold"
    assert operations[-1]["action"] == "REJECT_PAYMENT_RUN"
    assert any(operation["action"] == "APPROVE_PAYMENT_RUN" for operation in operations)


def test_schedule_commit_updates_invoice_payment_status(payment_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = payment_services["ap_invoices"]
    payment_service: PaymentRunsService = payment_services["payment_runs"]
    vendor_id, period_id = setup_payment_dependencies(client)
    invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-017")
    payment_run_id = commit_payment_run(client, payment_run_payload("PAY-012", [invoice_id]))
    commit_payment_run_action(client, payment_run_id, "submit")
    commit_payment_run_action(client, payment_run_id, "approve")

    response = commit_payment_run_action(client, payment_run_id, "schedule")

    invoice = invoice_rows(ap_service)[0]
    run = payment_run_rows(payment_service)[0]
    line = payment_run_line_rows(payment_service)[0]
    assert response["status"] == "committed"
    assert run["status"] == "Scheduled"
    assert invoice["status"] == "Posted"
    assert invoice["payment_status"] == "Payment Scheduled"
    assert line["payment_status_after"] == "Payment Scheduled"


def test_paid_commit_requires_reference_and_updates_invoice_payment_status(
    payment_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = payment_services["ap_invoices"]
    payment_service: PaymentRunsService = payment_services["payment_runs"]
    vendor_id, period_id = setup_payment_dependencies(client)
    invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-018")
    payment_run_id = commit_payment_run(client, payment_run_payload("PAY-013", [invoice_id]))
    commit_payment_run_action(client, payment_run_id, "submit")
    commit_payment_run_action(client, payment_run_id, "approve")
    commit_payment_run_action(client, payment_run_id, "schedule")

    missing_reference = client.post(
        f"/api/erp/ap/payment-runs/{payment_run_id}/paid/preview",
        json={"actor": "ap.payments@example.com"},
    )
    paid_response = commit_payment_run_action(client, payment_run_id, "paid", payment_reference="ACH-2026-0001")

    assert missing_reference.status_code == 200
    assert "required" in error_codes(missing_reference.json())
    assert paid_response["status"] == "committed"
    invoice = invoice_rows(ap_service)[0]
    run = payment_run_rows(payment_service)[0]
    line = payment_run_line_rows(payment_service)[0]
    assert run["status"] == "Paid"
    assert run["payment_reference"] == "ACH-2026-0001"
    assert invoice["payment_status"] == "Paid"
    assert line["payment_status_before"] == "Payment Scheduled"
    assert line["payment_status_after"] == "Paid"


def test_paid_payment_run_is_immutable_and_invalid_transition_rejected(
    payment_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    vendor_id, period_id = setup_payment_dependencies(client)
    invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-019")
    payment_run_id = commit_payment_run(client, payment_run_payload("PAY-014", [invoice_id]))
    commit_payment_run_action(client, payment_run_id, "submit")
    commit_payment_run_action(client, payment_run_id, "approve")
    commit_payment_run_action(client, payment_run_id, "schedule")
    commit_payment_run_action(client, payment_run_id, "paid", payment_reference="ACH-2026-0002")

    edit_response = client.post(
        f"/api/erp/ap/payment-runs/{payment_run_id}/preview",
        json={
            "payment_date": "2026-06-26",
            "payment_method": "ACH",
            "currency": "USD",
            "payment_reference": "ACH-2026-0002",
            "notes": "Late edit",
            "actor": "ap.payments@example.com",
            "lines": [{"ap_invoice_id": invoice_id, "payment_amount": "100.00", "discount_amount": "0.00"}],
        },
    )
    invalid_action = client.post(
        f"/api/erp/ap/payment-runs/{payment_run_id}/schedule/preview",
        json={"actor": "ap.payments@example.com"},
    )

    assert edit_response.status_code == 200
    assert "immutable_status" in error_codes(edit_response.json())
    assert invalid_action.status_code == 200
    codes = error_codes(invalid_action.json())
    assert "invalid_status_transition" in codes
    assert "immutable_status" in codes


def test_cash_management_helper_returns_scheduled_and_paid_obligations(
    payment_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    payment_service: PaymentRunsService = payment_services["payment_runs"]
    vendor_id, period_id = setup_payment_dependencies(client)
    scheduled_invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-020")
    paid_invoice_id = commit_posted_invoice(client, vendor_id, period_id, "AP-PAY-021")
    scheduled_run_id = commit_payment_run(client, payment_run_payload("PAY-015", [scheduled_invoice_id]))
    paid_run_id = commit_payment_run(client, payment_run_payload("PAY-016", [paid_invoice_id]))
    for payment_run_id in [scheduled_run_id, paid_run_id]:
        commit_payment_run_action(client, payment_run_id, "submit")
        commit_payment_run_action(client, payment_run_id, "approve")
        commit_payment_run_action(client, payment_run_id, "schedule")
    commit_payment_run_action(client, paid_run_id, "paid", payment_reference="ACH-2026-0003")

    obligations = payment_service.list_cash_management_obligations()
    endpoint = client.get("/api/erp/ap/payment-runs/cash-management-obligations")

    assert {obligation["payment_run_status"] for obligation in obligations} == {"Scheduled", "Paid"}
    assert {obligation["ap_invoice_id"] for obligation in obligations} == {scheduled_invoice_id, paid_invoice_id}
    assert endpoint.status_code == 200
    assert endpoint.json()["count"] == 2
