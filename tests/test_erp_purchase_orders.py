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
from app.backend.erp_vendors import VendorManagementService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def purchase_order_services(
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
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "vendor_management_service", vendor_management_service)
    monkeypatch.setattr(backend_main, "purchase_requisitions_service", purchase_requisitions_service)
    monkeypatch.setattr(backend_main, "purchase_orders_service", purchase_orders_service)
    yield {
        "accounts": accounts_service,
        "vendors": vendor_management_service,
        "requisitions": purchase_requisitions_service,
        "purchase_orders": purchase_orders_service,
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


def vendor_payload(vendor_number: str = "V-PO", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "vendor_number": vendor_number,
        "vendor_name": "PO Supplier",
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


def requisition_payload(requisition_number: str = "PR-PO-001", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "requisition_number": requisition_number,
        "requester": "Jordan Buyer",
        "department": "Operations",
        "cost_center": "",
        "requested_date": "2026-06-12",
        "needed_by_date": "2026-06-20",
        "preferred_vendor_id": "",
        "business_justification": "Replace critical lab supplies for production readiness.",
        "currency": "USD",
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
            }
        ],
    }
    payload.update(overrides)
    return payload


def po_payload(po_number: str = "PO-001", vendor_id: str = "VEND-V-PO", **overrides: object) -> dict[str, object]:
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
        "currency": "usd",
        "tax_amount": "0.00",
        "shipping_amount": "0.00",
        "notes": "Production support purchase.",
        "actor": "buyer@example.com",
        "lines": [
            {
                "item_description": "Sterile tubing set",
                "category": "Supplies",
                "quantity_ordered": "2",
                "quantity_received": "0",
                "unit_price": "15.25",
                "line_amount": "30.50",
                "gl_account_code": "",
                "department": "Operations",
                "project": "",
                "memo": "Production support",
            }
        ],
    }
    payload.update(overrides)
    return payload


def po_update_payload(**overrides: object) -> dict[str, object]:
    payload = po_payload()
    payload.pop("po_number")
    payload.pop("source_requisition_id")
    payload.update(overrides)
    return payload


def po_from_requisition_payload(
    requisition_id: str,
    vendor_id: str = "VEND-V-PO",
    po_number: str = "PO-FROM-REQ",
    **overrides: object,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "po_number": po_number,
        "source_requisition_id": requisition_id,
        "vendor_id": vendor_id,
        "buyer": "",
        "order_date": "2026-06-12",
        "expected_delivery_date": "2026-06-20",
        "payment_terms": "Net 30",
        "currency": "",
        "tax_amount": "0.00",
        "shipping_amount": "0.00",
        "notes": "",
        "actor": "buyer@example.com",
    }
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


def commit_requisition_action(client: TestClient, requisition_id: str, action: str) -> dict[str, object]:
    response = client.post(
        f"/api/erp/procurement/requisitions/{requisition_id}/{action}/commit",
        json={"actor": "procurement.manager@example.com", "reason": ""},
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


def commit_po_from_requisition(client: TestClient, payload: dict[str, object]) -> dict[str, object]:
    response = client.post(
        "/api/erp/procurement/purchase-orders/from-requisition/commit",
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


def approved_requisition(client: TestClient, requisition_number: str = "PR-PO-100") -> str:
    response = commit_requisition(client, requisition_payload(requisition_number))
    requisition_id = str(response["record_id"])
    commit_requisition_action(client, requisition_id, "submit")
    commit_requisition_action(client, requisition_id, "approve")
    return requisition_id


def po_rows(service: PurchaseOrdersService) -> list[dict[str, str]]:
    return read_erp_csv(service.orders_path)


def po_line_rows(service: PurchaseOrdersService) -> list[dict[str, str]]:
    return read_erp_csv(service.lines_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    return {str(error["code"]) for error in payload["validation"]["errors"]}


def test_po_create_preview_does_not_mutate_data(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: PurchaseOrdersService = purchase_order_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    operations_before = read_workflow_operations(service.workflow_operations_path)

    response = client.post("/api/erp/procurement/purchase-orders/preview", json=po_payload(vendor_id=vendor_id))

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not service.orders_path.exists()
    assert not service.lines_path.exists()
    assert read_workflow_operations(service.workflow_operations_path) == operations_before


def test_po_create_commit_requires_confirm_generation_header(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: PurchaseOrdersService = purchase_order_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])

    response = client.post("/api/erp/procurement/purchase-orders/commit", json=po_payload(vendor_id=vendor_id))

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert po_rows(service) == []
    assert po_line_rows(service) == []


def test_po_create_commit_writes_header_lines_and_audit_event(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: PurchaseOrdersService = purchase_order_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])

    response_payload = commit_po(client, po_payload("PO-010", vendor_id=vendor_id))

    rows = po_rows(service)
    lines = po_line_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["po_number"] == "PO-010"
    assert rows[0]["status"] == "Draft"
    assert rows[0]["approval_status"] == "Not Submitted"
    assert rows[0]["subtotal_amount"] == "30.50"
    assert rows[0]["total_amount"] == "30.50"
    assert rows[0]["currency"] == "USD"
    assert len(lines) == 1
    assert lines[0]["quantity_received"] == "0"
    assert lines[0]["line_amount"] == "30.50"
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Procurement"
    assert operations[-1]["workflow"] == "Purchase Orders"
    assert operations[-1]["action"] == "CREATE_PURCHASE_ORDER"
    assert operations[-1]["record_type"] == "purchase_order"
    assert operations[-1]["record_id"] == response_payload["record_id"]
    assert operations[-1]["confirm_generation"] is True


def test_duplicate_po_number_is_rejected(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: PurchaseOrdersService = purchase_order_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    commit_po(client, po_payload("PO-020", vendor_id=vendor_id))

    response = client.post("/api/erp/procurement/purchase-orders/preview", json=po_payload("PO-020", vendor_id=vendor_id))

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "duplicate" in error_codes(response.json())
    assert len(po_rows(service)) == 1


def test_inactive_on_hold_or_blocked_vendor_is_rejected(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    statuses = ["Inactive", "On Hold", "Blocked"]
    vendor_ids = [
        str(commit_vendor(client, vendor_payload(f"V-PO-{status.replace(' ', '-')}", status=status))["record_id"])
        for status in statuses
    ]

    for index, vendor_id in enumerate(vendor_ids, start=1):
        response = client.post(
            "/api/erp/procurement/purchase-orders/preview",
            json=po_payload(f"PO-VENDOR-{index}", vendor_id=vendor_id),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "validation_failed"
        assert "vendor_not_eligible" in error_codes(response.json())


def test_invalid_expected_delivery_date_is_rejected(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])

    response = client.post(
        "/api/erp/procurement/purchase-orders/preview",
        json=po_payload(vendor_id=vendor_id, order_date="2026-06-20", expected_delivery_date="2026-06-12"),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "date_order" in error_codes(response.json())


def test_line_quantity_less_than_or_equal_to_zero_is_rejected(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])

    response = client.post(
        "/api/erp/procurement/purchase-orders/preview",
        json=po_payload(
            vendor_id=vendor_id,
            lines=[
                {
                    "item_description": "Invalid quantity",
                    "quantity_ordered": "0",
                    "quantity_received": "0",
                    "unit_price": "20.00",
                    "line_amount": "0.00",
                }
            ],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "quantity_positive" in error_codes(response.json())


def test_line_amount_and_total_amount_calculate_correctly(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])

    response = client.post(
        "/api/erp/procurement/purchase-orders/preview",
        json=po_payload(
            "PO-030",
            vendor_id=vendor_id,
            tax_amount="1.50",
            shipping_amount="2.00",
            lines=[
                {
                    "item_description": "Computed line",
                    "quantity_ordered": "3",
                    "quantity_received": "0",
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
    assert payload["preview"]["purchase_order"]["subtotal_amount"] == "33.30"
    assert payload["preview"]["purchase_order"]["total_amount"] == "36.80"


def test_invalid_gl_account_code_is_rejected_when_supplied(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])

    response = client.post(
        "/api/erp/procurement/purchase-orders/preview",
        json=po_payload(
            vendor_id=vendor_id,
            lines=[
                {
                    "item_description": "GL checked line",
                    "quantity_ordered": "1",
                    "quantity_received": "0",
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


def test_non_posting_account_is_rejected_when_supplied(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    commit_account(client, account_payload("9999", is_posting_account=False))

    response = client.post(
        "/api/erp/procurement/purchase-orders/preview",
        json=po_payload(
            vendor_id=vendor_id,
            lines=[
                {
                    "item_description": "Non-posting checked line",
                    "quantity_ordered": "1",
                    "quantity_received": "0",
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


def test_approved_requisition_can_convert_to_po(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    requisition_id = approved_requisition(client)

    response = client.post(
        "/api/erp/procurement/purchase-orders/from-requisition/preview",
        json=po_from_requisition_payload(requisition_id, vendor_id=vendor_id),
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["status"] == "preview_ready"
    assert payload["preview"]["purchase_order"]["source_requisition_id"] == requisition_id
    assert payload["preview"]["lines"][0]["source_requisition_line_id"]


def test_non_approved_requisition_cannot_convert_to_po(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    requisition_id = str(commit_requisition(client, requisition_payload("PR-PO-DRAFT"))["record_id"])

    response = client.post(
        "/api/erp/procurement/purchase-orders/from-requisition/preview",
        json=po_from_requisition_payload(requisition_id, vendor_id=vendor_id),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "source_requisition_not_eligible" in error_codes(response.json())


def test_conversion_preview_does_not_mutate_po_or_requisition_csv(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: PurchaseOrdersService = purchase_order_services["purchase_orders"]
    requisitions_service: PurchaseRequisitionsService = purchase_order_services["requisitions"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    requisition_id = approved_requisition(client)
    requisitions_before = requisitions_service.requisitions_path.read_text(encoding="utf-8")
    lines_before = requisitions_service.lines_path.read_text(encoding="utf-8")
    operations_before = read_workflow_operations(service.workflow_operations_path)

    response = client.post(
        "/api/erp/procurement/purchase-orders/from-requisition/preview",
        json=po_from_requisition_payload(requisition_id, vendor_id=vendor_id),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not service.orders_path.exists()
    assert not service.lines_path.exists()
    assert requisitions_service.requisitions_path.read_text(encoding="utf-8") == requisitions_before
    assert requisitions_service.lines_path.read_text(encoding="utf-8") == lines_before
    assert read_workflow_operations(service.workflow_operations_path) == operations_before


def test_conversion_commit_creates_po_records_and_updates_requisition_status(
    purchase_order_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: PurchaseOrdersService = purchase_order_services["purchase_orders"]
    requisitions_service: PurchaseRequisitionsService = purchase_order_services["requisitions"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    requisition_id = approved_requisition(client, "PR-PO-CONVERT")

    commit_po_from_requisition(
        client,
        po_from_requisition_payload(requisition_id, vendor_id=vendor_id, po_number="PO-CONVERT"),
    )

    rows = po_rows(service)
    lines = po_line_rows(service)
    requisition_rows = read_erp_csv(requisitions_service.requisitions_path)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["po_number"] == "PO-CONVERT"
    assert rows[0]["source_requisition_id"] == requisition_id
    assert len(lines) == 1
    assert requisition_rows[0]["status"] == "Converted to PO"
    assert operations[-1]["action"] == "CREATE_PURCHASE_ORDER_FROM_REQUISITION"
    assert operations[-1]["result_summary"]["source_requisition_status_after"] == "Converted to PO"


def test_submit_approve_reject_issue_cancel_commits_update_status_and_audit(
    purchase_order_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: PurchaseOrdersService = purchase_order_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])

    issue_response = commit_po(client, po_payload("PO-ACTION-ISSUE", vendor_id=vendor_id))
    issue_po_id = str(issue_response["record_id"])
    commit_po_action(client, issue_po_id, "submit")
    assert po_rows(service)[0]["status"] == "Pending Approval"
    commit_po_action(client, issue_po_id, "approve")
    assert po_rows(service)[0]["status"] == "Approved"
    commit_po_action(client, issue_po_id, "issue")
    assert po_rows(service)[0]["status"] == "Issued"

    reject_response = commit_po(client, po_payload("PO-ACTION-REJECT", vendor_id=vendor_id))
    reject_po_id = str(reject_response["record_id"])
    commit_po_action(client, reject_po_id, "submit")
    commit_po_action(client, reject_po_id, "reject", reason="Budget unavailable")
    rejected = next(row for row in po_rows(service) if row["po_id"] == reject_po_id)
    assert rejected["status"] == "Rejected"
    assert rejected["rejection_reason"] == "Budget unavailable"

    cancel_response = commit_po(client, po_payload("PO-ACTION-CANCEL", vendor_id=vendor_id))
    cancel_po_id = str(cancel_response["record_id"])
    commit_po_action(client, cancel_po_id, "cancel", reason="Request no longer needed")
    canceled = next(row for row in po_rows(service) if row["po_id"] == cancel_po_id)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert canceled["status"] == "Canceled"
    assert canceled["cancel_reason"] == "Request no longer needed"
    assert operations[-1]["action"] == "CANCEL_PURCHASE_ORDER"
    assert operations[-1]["status_after"] == "Canceled"


def test_invalid_status_transition_is_rejected(purchase_order_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: PurchaseOrdersService = purchase_order_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    commit_response = commit_po(client, po_payload("PO-INVALID-TRANSITION", vendor_id=vendor_id))
    po_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/procurement/purchase-orders/{po_id}/approve/preview",
        json={"actor": "procurement.manager@example.com", "reason": ""},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "invalid_transition" in error_codes(response.json())
    assert po_rows(service)[0]["status"] == "Draft"


def test_purchase_order_receiving_and_invoice_matching_eligibility_helpers(
    purchase_order_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: PurchaseOrdersService = purchase_order_services["purchase_orders"]
    vendor_id = str(commit_vendor(client, vendor_payload())["record_id"])
    commit_response = commit_po(client, po_payload("PO-ELIGIBLE", vendor_id=vendor_id))
    po_id = str(commit_response["record_id"])

    assert service.is_purchase_order_receiving_eligible(po_id) is False
    assert service.is_purchase_order_invoice_matching_eligible(po_id) is False
    commit_po_action(client, po_id, "submit")
    commit_po_action(client, po_id, "approve")
    assert service.is_purchase_order_receiving_eligible(po_id) is False
    commit_po_action(client, po_id, "issue")
    assert service.is_purchase_order_receiving_eligible(po_id) is True
    assert service.is_purchase_order_invoice_matching_eligible("PO-ELIGIBLE") is True

    issued = service._read_orders_without_mutation()[0]
    service._replace_order(service._read_orders_without_mutation(), po_id, {**issued, "status": "Partially Received"})
    assert service.is_purchase_order_receiving_eligible(po_id) is True
    assert service.is_purchase_order_invoice_matching_eligible(po_id) is True
    partially_received = service._read_orders_without_mutation()[0]
    service._replace_order(service._read_orders_without_mutation(), po_id, {**partially_received, "status": "Received"})
    assert service.is_purchase_order_receiving_eligible(po_id) is False
    assert service.is_purchase_order_invoice_matching_eligible(po_id) is True
    received = service._read_orders_without_mutation()[0]
    service._replace_order(service._read_orders_without_mutation(), po_id, {**received, "status": "Closed"})
    assert service.is_purchase_order_invoice_matching_eligible(po_id) is False
