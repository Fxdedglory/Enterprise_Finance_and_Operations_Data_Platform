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
from app.backend.erp_purchase_orders import PurchaseOrdersService
from app.backend.erp_purchase_requisitions import PurchaseRequisitionsService
from app.backend.erp_receiving import ReceivingService
from app.backend.erp_vendors import VendorManagementService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def ap_services(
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
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "vendor_management_service", vendor_management_service)
    monkeypatch.setattr(backend_main, "purchase_requisitions_service", purchase_requisitions_service)
    monkeypatch.setattr(backend_main, "purchase_orders_service", purchase_orders_service)
    monkeypatch.setattr(backend_main, "receiving_service", receiving_service)
    monkeypatch.setattr(backend_main, "ap_invoices_service", ap_invoices_service)
    yield {
        "accounts": accounts_service,
        "fiscal_periods": fiscal_periods_service,
        "vendors": vendor_management_service,
        "purchase_orders": purchase_orders_service,
        "receiving": receiving_service,
        "ap_invoices": ap_invoices_service,
        "operations_path": workflow_operations_path,
    }


def account_payload(account_code: str = "6000", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "account_code": account_code,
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


def vendor_payload(vendor_number: str = "V-AP", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "vendor_number": vendor_number,
        "vendor_name": "AP Supplier",
        "vendor_type": "Supplier",
        "tax_id": "12-3456789",
        "payment_terms": "Net 30",
        "default_currency": "USD",
        "status": "Active",
        "address_line1": "100 Invoice Way",
        "address_line2": "",
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98101",
        "country": "US",
        "contact_name": "Alex Supplier",
        "contact_email": "supplier@example.com",
        "contact_phone": "555-0188",
        "banking_reference": "",
        "actor": "ap.manager@example.com",
    }
    payload.update(overrides)
    return payload


def po_payload(
    po_number: str,
    vendor_id: str,
    quantity: str = "10",
    unit_price: str = "15.25",
) -> dict[str, object]:
    return {
        "po_number": po_number,
        "source_requisition_id": "",
        "vendor_id": vendor_id,
        "buyer": "Jordan Buyer",
        "department": "Operations",
        "cost_center": "",
        "order_date": "2026-06-12",
        "expected_delivery_date": "2026-06-20",
        "payment_terms": "Net 30",
        "currency": "USD",
        "tax_amount": "0.00",
        "shipping_amount": "0.00",
        "notes": "AP matching test PO.",
        "actor": "buyer@example.com",
        "lines": [
            {
                "item_description": "Sterile tubing set",
                "category": "Supplies",
                "quantity_ordered": quantity,
                "quantity_received": "0",
                "unit_price": unit_price,
                "line_amount": str(float(quantity) * float(unit_price)),
                "gl_account_code": "",
                "department": "Operations",
                "project": "",
                "memo": "Production support",
            }
        ],
    }


def receipt_payload(receipt_number: str, po_id: str, po_line_id: str, quantity: str = "4") -> dict[str, object]:
    return {
        "receipt_number": receipt_number,
        "po_id": po_id,
        "received_date": "2026-06-15",
        "receiver": "warehouse.receiver@example.com",
        "packing_slip_number": "PS-100",
        "carrier": "UPS",
        "tracking_number": "1Z999",
        "notes": "Dock receipt",
        "actor": "warehouse.receiver@example.com",
        "lines": [
            {
                "po_line_id": po_line_id,
                "quantity_received": quantity,
                "quantity_accepted": quantity,
                "quantity_rejected": "0",
                "rejection_reason": "",
                "memo": "Accepted at dock",
            }
        ],
    }


def non_po_invoice_payload(
    invoice_number: str,
    vendor_id: str,
    account_code: str = "6000",
    **overrides: object,
) -> dict[str, object]:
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
        "currency": "usd",
        "tax_amount": "1.00",
        "shipping_amount": "2.00",
        "hold_reason": "",
        "actor": "ap.clerk@example.com",
        "lines": [
            {
                "item_description": "Consulting services",
                "category": "Services",
                "quantity_invoiced": "2",
                "unit_price": "12.50",
                "line_amount": "",
                "gl_account_code": account_code,
                "department": "Finance",
                "project": "",
                "memo": "Monthly services",
            }
        ],
    }
    payload.update(overrides)
    return payload


def po_invoice_payload(
    invoice_number: str,
    vendor_id: str,
    po_id: str,
    po_line_id: str,
    receipt_id: str = "",
    quantity: str = "4",
    unit_price: str = "15.25",
    **overrides: object,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "invoice_number": invoice_number,
        "vendor_id": vendor_id,
        "vendor_invoice_number": f"SUP-{invoice_number}",
        "invoice_type": "PO-Backed",
        "po_id": po_id,
        "receipt_id": receipt_id,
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
                "po_line_id": po_line_id,
                "receipt_line_id": "",
                "item_description": "Sterile tubing set",
                "category": "Supplies",
                "quantity_invoiced": quantity,
                "unit_price": unit_price,
                "line_amount": "",
                "gl_account_code": "",
                "department": "Operations",
                "project": "",
                "memo": "Matched to receipt",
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


def commit_vendor(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/ap/vendors/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_po(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/procurement/purchase-orders/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_po_action(client: TestClient, po_id: str, action: str, reason: str = "") -> None:
    response = client.post(
        f"/api/erp/procurement/purchase-orders/{po_id}/{action}/commit",
        json={"actor": "procurement.manager@example.com", "reason": reason},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def commit_receipt(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/procurement/receipts/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_ap_invoice(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/ap/invoices/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_invoice_action(
    client: TestClient,
    ap_invoice_id: str,
    action: str,
    **payload: object,
) -> dict[str, Any]:
    body = {"actor": "ap.manager@example.com", "reason": "", "posting_date": "", "period_id": ""}
    body.update(payload)
    response = client.post(
        f"/api/erp/ap/invoices/{ap_invoice_id}/{action}/commit",
        json=body,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def issue_po_with_receipt(
    client: TestClient,
    po_service: PurchaseOrdersService,
    receiving_service: ReceivingService,
    vendor_id: str,
    *,
    po_number: str = "PO-AP-001",
    received_quantity: str = "4",
) -> tuple[str, str, str]:
    po_id = commit_po(client, po_payload(po_number, vendor_id))
    commit_po_action(client, po_id, "submit")
    commit_po_action(client, po_id, "approve")
    commit_po_action(client, po_id, "issue")
    po_line_id = next(line["po_line_id"] for line in po_line_rows(po_service) if line["po_id"] == po_id)
    receipt_id = commit_receipt(client, receipt_payload(f"RCV-{po_number}", po_id, po_line_id, received_quantity))
    assert receipt_rows(receiving_service)[0]["receipt_id"] == receipt_id
    return po_id, po_line_id, receipt_id


def invoice_rows(service: APInvoicesService) -> list[dict[str, str]]:
    return read_erp_csv(service.invoices_path)


def invoice_line_rows(service: APInvoicesService) -> list[dict[str, str]]:
    return read_erp_csv(service.lines_path)


def invoice_match_rows(service: APInvoicesService) -> list[dict[str, str]]:
    return read_erp_csv(service.matches_path)


def po_line_rows(service: PurchaseOrdersService) -> list[dict[str, str]]:
    return read_erp_csv(service.lines_path)


def receipt_rows(service: ReceivingService) -> list[dict[str, str]]:
    return read_erp_csv(service.receipts_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    errors = payload.get("validation", payload.get("detail", {})).get("errors", [])
    return {str(error["code"]) for error in errors}


def setup_non_po_dependencies(client: TestClient) -> tuple[str, str]:
    account_id = commit_account(client, account_payload())
    vendor_id = commit_vendor(client, vendor_payload())
    return account_id, vendor_id


def test_ap_invoice_create_preview_does_not_mutate_data(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = ap_services["ap_invoices"]
    _account_id, vendor_id = setup_non_po_dependencies(client)
    operations_before = read_workflow_operations(ap_service.workflow_operations_path)

    response = client.post(
        "/api/erp/ap/invoices/preview",
        json=non_po_invoice_payload("AP-001", vendor_id),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not ap_service.invoices_path.exists()
    assert not ap_service.lines_path.exists()
    assert read_workflow_operations(ap_service.workflow_operations_path) == operations_before


def test_ap_invoice_create_commit_requires_confirm_generation_header(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = ap_services["ap_invoices"]
    _account_id, vendor_id = setup_non_po_dependencies(client)

    response = client.post(
        "/api/erp/ap/invoices/commit",
        json=non_po_invoice_payload("AP-002", vendor_id),
    )

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert invoice_rows(ap_service) == []
    assert invoice_line_rows(ap_service) == []


def test_ap_invoice_create_commit_writes_records_calculates_amounts_and_appends_audit(
    ap_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = ap_services["ap_invoices"]
    _account_id, vendor_id = setup_non_po_dependencies(client)

    ap_invoice_id = commit_ap_invoice(client, non_po_invoice_payload("AP-003", vendor_id))

    invoices = invoice_rows(ap_service)
    lines = invoice_line_rows(ap_service)
    operations = read_workflow_operations(ap_service.workflow_operations_path)
    assert len(invoices) == 1
    assert invoices[0]["ap_invoice_id"] == ap_invoice_id
    assert invoices[0]["subtotal_amount"] == "25"
    assert invoices[0]["total_amount"] == "28"
    assert invoices[0]["currency"] == "USD"
    assert len(lines) == 1
    assert lines[0]["line_amount"] == "25"
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Accounts Payable"
    assert operations[-1]["workflow"] == "AP Invoices"
    assert operations[-1]["action"] == "CREATE_AP_INVOICE"
    assert operations[-1]["record_type"] == "ap_invoice"
    assert operations[-1]["record_id"] == ap_invoice_id


def test_duplicate_invoice_numbers_are_rejected(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, vendor_id = setup_non_po_dependencies(client)
    commit_ap_invoice(client, non_po_invoice_payload("AP-004", vendor_id, vendor_invoice_number="SUP-A"))

    duplicate_invoice = client.post(
        "/api/erp/ap/invoices/preview",
        json=non_po_invoice_payload("AP-004", vendor_id, vendor_invoice_number="SUP-B"),
    )
    duplicate_vendor_invoice = client.post(
        "/api/erp/ap/invoices/preview",
        json=non_po_invoice_payload("AP-005", vendor_id, vendor_invoice_number="SUP-A"),
    )

    assert duplicate_invoice.status_code == 200
    assert duplicate_invoice.json()["status"] == "validation_failed"
    assert "duplicate" in error_codes(duplicate_invoice.json())
    assert duplicate_vendor_invoice.status_code == 200
    assert duplicate_vendor_invoice.json()["status"] == "validation_failed"
    assert "duplicate_vendor_invoice" in error_codes(duplicate_vendor_invoice.json())


def test_inactive_on_hold_or_blocked_vendor_is_rejected(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_account(client, account_payload())
    for index, status in enumerate(["Inactive", "On Hold", "Blocked"], start=1):
        vendor_id = commit_vendor(client, vendor_payload(f"V-AP-{index}", status=status))
        response = client.post(
            "/api/erp/ap/invoices/preview",
            json=non_po_invoice_payload(f"AP-VENDOR-{index}", vendor_id),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "validation_failed"
        assert "vendor_not_transaction_eligible" in error_codes(response.json())


def test_invalid_due_date_currency_and_line_quantity_are_rejected(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, vendor_id = setup_non_po_dependencies(client)

    response = client.post(
        "/api/erp/ap/invoices/preview",
        json=non_po_invoice_payload(
            "AP-006",
            vendor_id,
            currency="US",
            due_date="2026-06-01",
            lines=[
                {
                    "item_description": "Bad line",
                    "category": "Services",
                    "quantity_invoiced": "0",
                    "unit_price": "12.50",
                    "line_amount": "0",
                    "gl_account_code": "6000",
                }
            ],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    codes = error_codes(response.json())
    assert "invalid_due_date" in codes
    assert "invalid_currency" in codes
    assert "quantity_positive" in codes


def test_invalid_and_nonposting_gl_accounts_are_rejected(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, vendor_id = setup_non_po_dependencies(client)
    commit_account(client, account_payload("6100", is_posting_account=False))

    invalid_response = client.post(
        "/api/erp/ap/invoices/preview",
        json=non_po_invoice_payload("AP-007", vendor_id, account_code="9999"),
    )
    nonposting_response = client.post(
        "/api/erp/ap/invoices/preview",
        json=non_po_invoice_payload("AP-008", vendor_id, account_code="6100"),
    )

    assert invalid_response.status_code == 200
    assert "account_not_found" in error_codes(invalid_response.json())
    assert nonposting_response.status_code == 200
    assert "account_not_posting" in error_codes(nonposting_response.json())


def test_non_po_invoice_can_submit_without_matching(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = ap_services["ap_invoices"]
    _account_id, vendor_id = setup_non_po_dependencies(client)
    ap_invoice_id = commit_ap_invoice(client, non_po_invoice_payload("AP-009", vendor_id))

    commit_invoice_action(client, ap_invoice_id, "submit")

    invoice = invoice_rows(ap_service)[0]
    assert invoice["status"] == "Pending Approval"
    assert invoice["match_status"] == "Not Required"


def test_po_backed_invoice_requires_eligible_po_and_matching_vendor(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    po_service: PurchaseOrdersService = ap_services["purchase_orders"]
    vendor_id = commit_vendor(client, vendor_payload("V-PO-A"))
    other_vendor_id = commit_vendor(client, vendor_payload("V-PO-B"))
    draft_po_id = commit_po(client, po_payload("PO-AP-DRAFT", vendor_id))
    po_line_id = next(line["po_line_id"] for line in po_line_rows(po_service) if line["po_id"] == draft_po_id)

    ineligible_response = client.post(
        "/api/erp/ap/invoices/preview",
        json=po_invoice_payload("AP-010", vendor_id, draft_po_id, po_line_id),
    )
    mismatch_response = client.post(
        "/api/erp/ap/invoices/preview",
        json=po_invoice_payload("AP-011", other_vendor_id, draft_po_id, po_line_id),
    )
    missing_po_response = client.post(
        "/api/erp/ap/invoices/preview",
        json=po_invoice_payload("AP-011-MISSING", vendor_id, "PO-NOT-FOUND", po_line_id),
    )

    assert ineligible_response.status_code == 200
    assert "po_not_invoice_matching_eligible" in error_codes(ineligible_response.json())
    assert mismatch_response.status_code == 200
    assert "po_vendor_mismatch" in error_codes(mismatch_response.json())
    assert missing_po_response.status_code == 200
    assert "po_not_found" in error_codes(missing_po_response.json())


def test_po_backed_invoice_rejects_quantities_above_received(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    po_service: PurchaseOrdersService = ap_services["purchase_orders"]
    receiving_service: ReceivingService = ap_services["receiving"]
    vendor_id = commit_vendor(client, vendor_payload())
    po_id, po_line_id, receipt_id = issue_po_with_receipt(
        client,
        po_service,
        receiving_service,
        vendor_id,
        po_number="PO-AP-QTY",
        received_quantity="4",
    )

    response = client.post(
        "/api/erp/ap/invoices/preview",
        json=po_invoice_payload("AP-012", vendor_id, po_id, po_line_id, receipt_id, quantity="5"),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    codes = error_codes(response.json())
    assert "quantity_exceeds_received" in codes
    assert "quantity_exceeds_uninvoiced_received" in codes


def test_po_backed_matching_preview_does_not_mutate_data(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = ap_services["ap_invoices"]
    po_service: PurchaseOrdersService = ap_services["purchase_orders"]
    receiving_service: ReceivingService = ap_services["receiving"]
    vendor_id = commit_vendor(client, vendor_payload())
    po_id, po_line_id, receipt_id = issue_po_with_receipt(client, po_service, receiving_service, vendor_id)
    ap_invoice_id = commit_ap_invoice(client, po_invoice_payload("AP-013", vendor_id, po_id, po_line_id, receipt_id))
    commit_invoice_action(client, ap_invoice_id, "submit")
    invoices_before = ap_service.invoices_path.read_text(encoding="utf-8")
    lines_before = ap_service.lines_path.read_text(encoding="utf-8")
    matches_before = ap_service.matches_path.read_text(encoding="utf-8")

    response = client.post(
        f"/api/erp/ap/invoices/{ap_invoice_id}/match/preview",
        json={"actor": "ap.manager@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert response.json()["preview"]["status_after"] == "Pending Approval"
    assert response.json()["preview"]["matches"][0]["match_status"] == "Matched"
    assert ap_service.invoices_path.read_text(encoding="utf-8") == invoices_before
    assert ap_service.lines_path.read_text(encoding="utf-8") == lines_before
    assert ap_service.matches_path.read_text(encoding="utf-8") == matches_before


def test_successful_po_receipt_match_updates_match_status(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = ap_services["ap_invoices"]
    po_service: PurchaseOrdersService = ap_services["purchase_orders"]
    receiving_service: ReceivingService = ap_services["receiving"]
    vendor_id = commit_vendor(client, vendor_payload())
    po_id, po_line_id, receipt_id = issue_po_with_receipt(
        client,
        po_service,
        receiving_service,
        vendor_id,
        po_number="PO-AP-MATCH",
    )
    ap_invoice_id = commit_ap_invoice(client, po_invoice_payload("AP-014", vendor_id, po_id, po_line_id, receipt_id))
    commit_invoice_action(client, ap_invoice_id, "submit")

    commit_invoice_action(client, ap_invoice_id, "match")

    invoice = invoice_rows(ap_service)[0]
    matches = invoice_match_rows(ap_service)
    assert invoice["status"] == "Pending Approval"
    assert invoice["match_status"] == "Matched"
    assert matches[0]["match_status"] == "Matched"
    assert matches[0]["quantity_received"] == "4"
    assert matches[0]["quantity_invoiced"] == "4"


def test_failed_po_receipt_match_sets_match_exception(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = ap_services["ap_invoices"]
    po_service: PurchaseOrdersService = ap_services["purchase_orders"]
    receiving_service: ReceivingService = ap_services["receiving"]
    vendor_id = commit_vendor(client, vendor_payload())
    po_id, po_line_id, receipt_id = issue_po_with_receipt(
        client,
        po_service,
        receiving_service,
        vendor_id,
        po_number="PO-AP-EXCEPTION",
    )
    ap_invoice_id = commit_ap_invoice(
        client,
        po_invoice_payload("AP-015", vendor_id, po_id, po_line_id, receipt_id, unit_price="17.00"),
    )
    commit_invoice_action(client, ap_invoice_id, "submit")

    preview_response = client.post(
        f"/api/erp/ap/invoices/{ap_invoice_id}/match/preview",
        json={"actor": "ap.manager@example.com"},
    )
    commit_invoice_action(client, ap_invoice_id, "match")

    assert preview_response.status_code == 200
    assert preview_response.json()["preview"]["status_after"] == "Match Exception"
    assert preview_response.json()["preview"]["matches"][0]["match_status"] == "Match Exception"
    invoice = invoice_rows(ap_service)[0]
    assert invoice["status"] == "Match Exception"
    assert invoice["match_status"] == "Match Exception"


def test_submit_approve_reject_and_post_actions_update_status_and_audit(
    ap_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = ap_services["ap_invoices"]
    _account_id, vendor_id = setup_non_po_dependencies(client)
    period_id = commit_period(client, fiscal_period_payload())
    posting_invoice_id = commit_ap_invoice(client, non_po_invoice_payload("AP-016", vendor_id))
    rejected_invoice_id = commit_ap_invoice(client, non_po_invoice_payload("AP-017", vendor_id))

    commit_invoice_action(client, posting_invoice_id, "submit")
    commit_invoice_action(client, posting_invoice_id, "approve")
    commit_invoice_action(
        client,
        posting_invoice_id,
        "post",
        posting_date="2026-06-20",
        period_id=period_id,
    )
    commit_invoice_action(client, rejected_invoice_id, "submit")
    commit_invoice_action(client, rejected_invoice_id, "reject", reason="Duplicate vendor invoice")

    invoices = {invoice["ap_invoice_id"]: invoice for invoice in invoice_rows(ap_service)}
    operations = read_workflow_operations(ap_service.workflow_operations_path)
    assert invoices[posting_invoice_id]["status"] == "Posted"
    assert invoices[posting_invoice_id]["approval_status"] == "Posted"
    assert invoices[posting_invoice_id]["posted_by"] == "ap.manager@example.com"
    assert invoices[rejected_invoice_id]["status"] == "Rejected"
    assert invoices[rejected_invoice_id]["rejection_reason"] == "Duplicate vendor invoice"
    assert operations[-1]["action"] == "REJECT_AP_INVOICE"
    assert any(operation["action"] == "POST_AP_INVOICE" for operation in operations)


def test_posted_invoice_cannot_be_edited(ap_services: dict[str, Any]) -> None:
    client = TestClient(app)
    _account_id, vendor_id = setup_non_po_dependencies(client)
    period_id = commit_period(client, fiscal_period_payload())
    ap_invoice_id = commit_ap_invoice(client, non_po_invoice_payload("AP-018", vendor_id))
    commit_invoice_action(client, ap_invoice_id, "submit")
    commit_invoice_action(client, ap_invoice_id, "approve")
    commit_invoice_action(client, ap_invoice_id, "post", posting_date="2026-06-20", period_id=period_id)

    response = client.post(
        f"/api/erp/ap/invoices/{ap_invoice_id}/preview",
        json=update_payload_from_create(non_po_invoice_payload("AP-018", vendor_id)),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "immutable_status" in error_codes(response.json())


def test_payment_eligibility_helper_only_allows_posted_unpaid_unheld_invoices(
    ap_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    ap_service: APInvoicesService = ap_services["ap_invoices"]
    _account_id, vendor_id = setup_non_po_dependencies(client)
    period_id = commit_period(client, fiscal_period_payload())
    ap_invoice_id = commit_ap_invoice(client, non_po_invoice_payload("AP-019", vendor_id))
    commit_invoice_action(client, ap_invoice_id, "submit")
    commit_invoice_action(client, ap_invoice_id, "approve")
    commit_invoice_action(client, ap_invoice_id, "post", posting_date="2026-06-20", period_id=period_id)

    assert ap_service.is_invoice_payment_eligible(ap_invoice_id) is True
    current = ap_service._read_invoices_without_mutation()[0]
    ap_service._replace_invoice(ap_service._read_invoices_without_mutation(), ap_invoice_id, {**current, "payment_status": "Paid"})
    assert ap_service.is_invoice_payment_eligible(ap_invoice_id) is False
    paid = ap_service._read_invoices_without_mutation()[0]
    ap_service._replace_invoice(
        ap_service._read_invoices_without_mutation(),
        ap_invoice_id,
        {**paid, "payment_status": "Not Scheduled", "hold_reason": "Payment hold"},
    )
    assert ap_service.is_invoice_payment_eligible(ap_invoice_id) is False
    held = ap_service._read_invoices_without_mutation()[0]
    ap_service._replace_invoice(
        ap_service._read_invoices_without_mutation(),
        ap_invoice_id,
        {**held, "hold_reason": "", "status": "Voided"},
    )
    assert ap_service.is_invoice_payment_eligible(ap_invoice_id) is False
