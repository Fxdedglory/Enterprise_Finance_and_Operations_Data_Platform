from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_purchase_orders import PurchaseOrdersService
from app.backend.erp_purchase_requisitions import PurchaseRequisitionsService
from app.backend.erp_receiving import ReceivingService
from app.backend.erp_vendors import VendorManagementService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def receiving_services(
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
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "vendor_management_service", vendor_management_service)
    monkeypatch.setattr(backend_main, "purchase_requisitions_service", purchase_requisitions_service)
    monkeypatch.setattr(backend_main, "purchase_orders_service", purchase_orders_service)
    monkeypatch.setattr(backend_main, "receiving_service", receiving_service)
    yield {
        "vendors": vendor_management_service,
        "purchase_orders": purchase_orders_service,
        "receiving": receiving_service,
        "operations_path": workflow_operations_path,
    }


def vendor_payload(vendor_number: str = "V-REC", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "vendor_number": vendor_number,
        "vendor_name": "Receiving Supplier",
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


def po_payload(
    po_number: str = "PO-REC-001",
    vendor_id: str = "VEND-V-REC",
    quantity: str = "10",
    **overrides: object,
) -> dict[str, object]:
    payload: dict[str, object] = {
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
        "notes": "Receiving test PO.",
        "actor": "buyer@example.com",
        "lines": [
            {
                "item_description": "Sterile tubing set",
                "category": "Supplies",
                "quantity_ordered": quantity,
                "quantity_received": "0",
                "unit_price": "15.25",
                "line_amount": str(float(quantity) * 15.25),
                "gl_account_code": "",
                "department": "Operations",
                "project": "",
                "memo": "Production support",
            }
        ],
    }
    payload.update(overrides)
    return payload


def receipt_payload(
    receipt_number: str,
    po_id: str,
    po_line_id: str,
    quantity: str = "4",
    **overrides: object,
) -> dict[str, object]:
    payload: dict[str, object] = {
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
    payload.update(overrides)
    return payload


def commit_vendor(client: TestClient, payload: dict[str, object]) -> dict[str, object]:
    response = client.post(
        "/api/erp/ap/vendors/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def commit_po(client: TestClient, payload: dict[str, object]) -> dict[str, object]:
    response = client.post(
        "/api/erp/procurement/purchase-orders/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def commit_po_action(client: TestClient, po_id: str, action: str, reason: str = "") -> dict[str, object]:
    response = client.post(
        f"/api/erp/procurement/purchase-orders/{po_id}/{action}/commit",
        json={"actor": "procurement.manager@example.com", "reason": reason},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def commit_receipt(client: TestClient, payload: dict[str, object]) -> dict[str, object]:
    response = client.post(
        "/api/erp/procurement/receipts/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def issue_po(
    client: TestClient,
    service: PurchaseOrdersService,
    vendor_id: str,
    po_number: str = "PO-REC-ISSUED",
    quantity: str = "10",
) -> tuple[str, str]:
    response = commit_po(client, po_payload(po_number, vendor_id=vendor_id, quantity=quantity))
    po_id = str(response["record_id"])
    commit_po_action(client, po_id, "submit")
    commit_po_action(client, po_id, "approve")
    commit_po_action(client, po_id, "issue")
    po_line_id = next(line["po_line_id"] for line in po_line_rows(service) if line["po_id"] == po_id)
    return po_id, po_line_id


def receipt_rows(service: ReceivingService) -> list[dict[str, str]]:
    return read_erp_csv(service.receipts_path)


def receipt_line_rows(service: ReceivingService) -> list[dict[str, str]]:
    return read_erp_csv(service.lines_path)


def po_rows(service: PurchaseOrdersService) -> list[dict[str, str]]:
    return read_erp_csv(service.orders_path)


def po_line_rows(service: PurchaseOrdersService) -> list[dict[str, str]]:
    return read_erp_csv(service.lines_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    return {str(error["code"]) for error in payload["validation"]["errors"]}


def test_receipt_create_preview_does_not_mutate_receipt_or_po_data(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)
    receiving_service: ReceivingService = receiving_services["receiving"]
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id)
    po_header_before = po_service.orders_path.read_text(encoding="utf-8")
    po_lines_before = po_service.lines_path.read_text(encoding="utf-8")
    operations_before = read_workflow_operations(receiving_service.workflow_operations_path)

    response = client.post(
        "/api/erp/procurement/receipts/preview",
        json=receipt_payload("RCV-001", po_id, po_line_id),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not receiving_service.receipts_path.exists()
    assert not receiving_service.lines_path.exists()
    assert po_service.orders_path.read_text(encoding="utf-8") == po_header_before
    assert po_service.lines_path.read_text(encoding="utf-8") == po_lines_before
    assert read_workflow_operations(receiving_service.workflow_operations_path) == operations_before


def test_receipt_create_commit_requires_confirm_generation_header(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)
    receiving_service: ReceivingService = receiving_services["receiving"]
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id)

    response = client.post(
        "/api/erp/procurement/receipts/commit",
        json=receipt_payload("RCV-002", po_id, po_line_id),
    )

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert receipt_rows(receiving_service) == []
    assert receipt_line_rows(receiving_service) == []


def test_receipt_create_commit_writes_records_updates_po_and_appends_audit(
    receiving_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    receiving_service: ReceivingService = receiving_services["receiving"]
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id)

    response_payload = commit_receipt(client, receipt_payload("RCV-003", po_id, po_line_id, "4"))

    receipts = receipt_rows(receiving_service)
    lines = receipt_line_rows(receiving_service)
    po_header = po_rows(po_service)[0]
    po_line = po_line_rows(po_service)[0]
    operations = read_workflow_operations(receiving_service.workflow_operations_path)
    assert len(receipts) == 1
    assert receipts[0]["receipt_number"] == "RCV-003"
    assert receipts[0]["status"] == "Posted"
    assert len(lines) == 1
    assert lines[0]["quantity_received"] == "4"
    assert po_header["status"] == "Partially Received"
    assert po_line["quantity_received"] == "4"
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Procurement"
    assert operations[-1]["workflow"] == "Receiving"
    assert operations[-1]["action"] == "CREATE_RECEIPT"
    assert operations[-1]["record_type"] == "receipt"
    assert operations[-1]["record_id"] == response_payload["record_id"]
    assert operations[-1]["result_summary"]["prior_po_status"] == "Issued"
    assert operations[-1]["result_summary"]["new_po_status"] == "Partially Received"


def test_duplicate_receipt_number_is_rejected(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)
    receiving_service: ReceivingService = receiving_services["receiving"]
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id)
    commit_receipt(client, receipt_payload("RCV-004", po_id, po_line_id, "2"))

    response = client.post(
        "/api/erp/procurement/receipts/preview",
        json=receipt_payload("RCV-004", po_id, po_line_id, "2"),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "duplicate" in error_codes(response.json())
    assert len(receipt_rows(receiving_service)) == 1


def test_missing_receiver_is_rejected(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id)

    response = client.post(
        "/api/erp/procurement/receipts/preview",
        json=receipt_payload("RCV-005", po_id, po_line_id, receiver=""),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "required" in error_codes(response.json())


def test_invalid_po_id_is_rejected(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/procurement/receipts/preview",
        json=receipt_payload("RCV-006", "PO-MISSING", "PO-MISSING-L001"),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "not_found" in error_codes(response.json())


def test_non_receiving_po_statuses_are_rejected(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])

    scenarios = []
    draft_response = commit_po(client, po_payload("PO-REC-DRAFT", vendor_id=vendor_id))
    scenarios.append(("Draft", str(draft_response["record_id"])))
    pending_response = commit_po(client, po_payload("PO-REC-PENDING", vendor_id=vendor_id))
    pending_id = str(pending_response["record_id"])
    commit_po_action(client, pending_id, "submit")
    scenarios.append(("Pending Approval", pending_id))
    approved_response = commit_po(client, po_payload("PO-REC-APPROVED", vendor_id=vendor_id))
    approved_id = str(approved_response["record_id"])
    commit_po_action(client, approved_id, "submit")
    commit_po_action(client, approved_id, "approve")
    scenarios.append(("Approved", approved_id))
    rejected_response = commit_po(client, po_payload("PO-REC-REJECTED", vendor_id=vendor_id))
    rejected_id = str(rejected_response["record_id"])
    commit_po_action(client, rejected_id, "submit")
    commit_po_action(client, rejected_id, "reject", reason="Not needed")
    scenarios.append(("Rejected", rejected_id))
    canceled_response = commit_po(client, po_payload("PO-REC-CANCELED", vendor_id=vendor_id))
    canceled_id = str(canceled_response["record_id"])
    commit_po_action(client, canceled_id, "cancel", reason="Canceled")
    scenarios.append(("Canceled", canceled_id))
    closed_id, _line_id = issue_po(client, po_service, vendor_id, "PO-REC-CLOSED")
    closed_order = next(row for row in po_service._read_orders_without_mutation() if row["po_id"] == closed_id)
    po_service._replace_order(po_service._read_orders_without_mutation(), closed_id, {**closed_order, "status": "Closed"})
    scenarios.append(("Closed", closed_id))
    received_id, _received_line_id = issue_po(client, po_service, vendor_id, "PO-REC-RECEIVED")
    received_order = next(row for row in po_service._read_orders_without_mutation() if row["po_id"] == received_id)
    po_service._replace_order(po_service._read_orders_without_mutation(), received_id, {**received_order, "status": "Received"})
    scenarios.append(("Received", received_id))

    for index, (_status, po_id) in enumerate(scenarios, start=1):
        po_line_id = next(line["po_line_id"] for line in po_line_rows(po_service) if line["po_id"] == po_id)
        response = client.post(
            "/api/erp/procurement/receipts/preview",
            json=receipt_payload(f"RCV-STATUS-{index}", po_id, po_line_id, "1"),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "validation_failed"
        assert "po_not_receiving_eligible" in error_codes(response.json())


def test_issued_po_is_eligible_for_receiving(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id)

    response = client.post(
        "/api/erp/procurement/receipts/preview",
        json=receipt_payload("RCV-007", po_id, po_line_id, "1"),
    )

    assert po_service.is_purchase_order_receiving_eligible(po_id) is True
    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"


def test_quantity_received_less_than_or_equal_to_zero_is_rejected(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id)

    response = client.post(
        "/api/erp/procurement/receipts/preview",
        json=receipt_payload("RCV-008", po_id, po_line_id, "0", lines=[
            {
                "po_line_id": po_line_id,
                "quantity_received": "0",
                "quantity_accepted": "0",
                "quantity_rejected": "0",
            }
        ]),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "quantity_positive" in error_codes(response.json())


def test_receiving_more_than_remaining_quantity_is_rejected(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id, quantity="3")

    response = client.post(
        "/api/erp/procurement/receipts/preview",
        json=receipt_payload("RCV-009", po_id, po_line_id, "4"),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "over_receipt" in error_codes(response.json())


def test_partial_and_full_receipts_update_po_status_and_line_quantity(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id, quantity="10")

    commit_receipt(client, receipt_payload("RCV-010", po_id, po_line_id, "4"))
    assert po_rows(po_service)[0]["status"] == "Partially Received"
    assert po_line_rows(po_service)[0]["quantity_received"] == "4"

    commit_receipt(client, receipt_payload("RCV-011", po_id, po_line_id, "6"))
    assert po_rows(po_service)[0]["status"] == "Received"
    assert po_line_rows(po_service)[0]["quantity_received"] == "10"


def test_receipt_backed_matching_helper_returns_received_quantities(receiving_services: dict[str, Any]) -> None:
    client = TestClient(app)
    receiving_service: ReceivingService = receiving_services["receiving"]
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id, quantity="10")
    commit_receipt(client, receipt_payload("RCV-012", po_id, po_line_id, "4"))

    helper_payload = receiving_service.get_receipt_backed_po_quantities(po_id)

    assert helper_payload["po_id"] == po_id
    assert helper_payload["invoice_matching_eligible"] is True
    assert helper_payload["lines"][0]["po_line_id"] == po_line_id
    assert helper_payload["lines"][0]["quantity_received"] == "4"


def test_receipt_void_preview_does_not_mutate_and_commit_reverses_po_quantities(
    receiving_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    receiving_service: ReceivingService = receiving_services["receiving"]
    po_service: PurchaseOrdersService = receiving_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    po_id, po_line_id = issue_po(client, po_service, vendor_id, quantity="10")
    commit_response = commit_receipt(client, receipt_payload("RCV-013", po_id, po_line_id, "4"))
    receipt_id = str(commit_response["record_id"])
    receipts_before = receiving_service.receipts_path.read_text(encoding="utf-8")
    po_header_before = po_service.orders_path.read_text(encoding="utf-8")
    po_lines_before = po_service.lines_path.read_text(encoding="utf-8")

    preview_response = client.post(
        f"/api/erp/procurement/receipts/{receipt_id}/void/preview",
        json={"actor": "warehouse.manager@example.com", "void_reason": "Duplicate receipt"},
    )

    assert preview_response.status_code == 200
    assert preview_response.json()["status"] == "preview_ready"
    assert receiving_service.receipts_path.read_text(encoding="utf-8") == receipts_before
    assert po_service.orders_path.read_text(encoding="utf-8") == po_header_before
    assert po_service.lines_path.read_text(encoding="utf-8") == po_lines_before

    commit_void_response = client.post(
        f"/api/erp/procurement/receipts/{receipt_id}/void/commit",
        json={"actor": "warehouse.manager@example.com", "void_reason": "Duplicate receipt"},
        headers={"X-Confirm-Generation": "true"},
    )

    assert commit_void_response.status_code == 200
    assert receipt_rows(receiving_service)[0]["status"] == "Voided"
    assert receipt_rows(receiving_service)[0]["void_reason"] == "Duplicate receipt"
    assert po_rows(po_service)[0]["status"] == "Issued"
    assert po_line_rows(po_service)[0]["quantity_received"] == "0"
