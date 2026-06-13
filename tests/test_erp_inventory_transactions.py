from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_inventory import InventoryItemsService, WarehousesService
from app.backend.erp_inventory_transactions import InventoryTransactionsService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def inventory_transaction_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    items_service = InventoryItemsService(
        items_path=tmp_path / "data" / "erp" / "items.csv",
        workflow_operations_path=workflow_operations_path,
    )
    warehouses_service = WarehousesService(
        warehouses_path=tmp_path / "data" / "erp" / "warehouses.csv",
        workflow_operations_path=workflow_operations_path,
    )
    transactions_service = InventoryTransactionsService(
        transactions_path=tmp_path / "data" / "erp" / "inventory_transactions.csv",
        transaction_lines_path=tmp_path / "data" / "erp" / "inventory_transaction_lines.csv",
        items_service=items_service,
        warehouses_service=warehouses_service,
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "inventory_items_service", items_service)
    monkeypatch.setattr(backend_main, "warehouses_service", warehouses_service)
    monkeypatch.setattr(backend_main, "inventory_transactions_service", transactions_service)
    yield {
        "items": items_service,
        "warehouses": warehouses_service,
        "transactions": transactions_service,
        "operations_path": workflow_operations_path,
    }


def item_payload(item_number: str = "ITEM-TXN-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "item_number": item_number,
        "item_name": "Tracked Component",
        "item_type": "Inventory",
        "category": "Finished Goods",
        "uom": "EA",
        "track_inventory": True,
        "standard_cost": "12.50",
        "valuation_method": "Standard Cost",
        "status": "Active",
        "effective_date": "2026-06-13",
        "retired_date": "",
        "actor": "inventory.manager@example.com",
    }
    payload.update(overrides)
    return payload


def warehouse_payload(warehouse_code: str = "MAIN-TXN", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "warehouse_code": warehouse_code,
        "warehouse_name": f"{warehouse_code} Warehouse",
        "warehouse_type": "Main",
        "site_code": "SEA",
        "status": "Active",
        "manager": "warehouse.manager@example.com",
        "country": "US",
        "allow_negative_stock": False,
        "actor": "warehouse.manager@example.com",
    }
    payload.update(overrides)
    return payload


def line_payload(
    *,
    item_id: str = "",
    item_number: str = "",
    source_warehouse_id: str = "",
    source_warehouse_code: str = "",
    destination_warehouse_id: str = "",
    destination_warehouse_code: str = "",
    quantity: str = "2",
    unit_cost: str = "",
    total_cost: str = "",
    movement_direction: str = "",
) -> dict[str, object]:
    return {
        "item_id": item_id,
        "item_number": item_number,
        "source_warehouse_id": source_warehouse_id,
        "source_warehouse_code": source_warehouse_code,
        "destination_warehouse_id": destination_warehouse_id,
        "destination_warehouse_code": destination_warehouse_code,
        "quantity": quantity,
        "unit_cost": unit_cost,
        "total_cost": total_cost,
        "movement_direction": movement_direction,
        "memo": "Test line",
    }


def transaction_payload(
    transaction_number: str = "ITX-100",
    *,
    transaction_type: str = "Receipt",
    lines: list[dict[str, object]] | None = None,
    reason_code: str = "",
) -> dict[str, object]:
    return {
        "transaction_number": transaction_number,
        "transaction_type": transaction_type,
        "transaction_date": "2026-06-13",
        "source_document_type": "Manual",
        "source_document_id": "",
        "reason_code": reason_code,
        "memo": "Inventory test transaction",
        "actor": "inventory.manager@example.com",
        "lines": lines or [],
    }


def update_payload(
    *,
    transaction_type: str = "Receipt",
    lines: list[dict[str, object]] | None = None,
    reason_code: str = "",
) -> dict[str, object]:
    payload = transaction_payload(
        "ignored-on-update",
        transaction_type=transaction_type,
        lines=lines,
        reason_code=reason_code,
    )
    payload.pop("transaction_number")
    return payload


def commit_item(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/inventory/items/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_warehouse(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/inventory/warehouses/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_transaction(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/inventory/transactions/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def post_transaction(client: TestClient, inventory_transaction_id: str) -> None:
    response = client.post(
        f"/api/erp/inventory/transactions/{inventory_transaction_id}/post/commit",
        json={"actor": "inventory.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def void_transaction(client: TestClient, inventory_transaction_id: str) -> None:
    response = client.post(
        f"/api/erp/inventory/transactions/{inventory_transaction_id}/void/commit",
        json={"actor": "inventory.manager@example.com", "void_reason": "Correction"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def transaction_rows(service: InventoryTransactionsService) -> list[dict[str, str]]:
    return read_erp_csv(service.transactions_path)


def transaction_line_rows(service: InventoryTransactionsService) -> list[dict[str, str]]:
    return read_erp_csv(service.transaction_lines_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    errors = payload.get("validation", payload.get("detail", {})).get("errors", [])
    return {str(error["code"]) for error in errors}


def seed_item_and_warehouse(client: TestClient) -> tuple[str, str]:
    item_id = commit_item(client, item_payload("ITEM-TXN-A"))
    warehouse_id = commit_warehouse(client, warehouse_payload("MAIN-TXN-A"))
    return item_id, warehouse_id


def seed_posted_receipt(
    client: TestClient,
    *,
    item_id: str,
    warehouse_id: str,
    transaction_number: str = "ITX-RECEIPT-SEED",
    quantity: str = "10",
) -> str:
    transaction_id = commit_transaction(
        client,
        transaction_payload(
            transaction_number,
            lines=[
                line_payload(
                    item_id=item_id,
                    destination_warehouse_id=warehouse_id,
                    quantity=quantity,
                )
            ],
        ),
    )
    post_transaction(client, transaction_id)
    return transaction_id


def test_inventory_transaction_create_preview_does_not_mutate_data(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    transactions_service: InventoryTransactionsService = inventory_transaction_services["transactions"]
    item_id, warehouse_id = seed_item_and_warehouse(client)

    response = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            lines=[line_payload(item_id=item_id, destination_warehouse_id=warehouse_id)],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not transactions_service.transactions_path.exists()
    assert not transactions_service.transaction_lines_path.exists()


def test_inventory_transaction_create_commit_requires_confirm_generation_header(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    transactions_service: InventoryTransactionsService = inventory_transaction_services["transactions"]
    item_id, warehouse_id = seed_item_and_warehouse(client)

    response = client.post(
        "/api/erp/inventory/transactions/commit",
        json=transaction_payload(
            lines=[line_payload(item_id=item_id, destination_warehouse_id=warehouse_id)],
        ),
    )

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert transaction_rows(transactions_service) == []
    assert transaction_line_rows(transactions_service) == []


def test_inventory_transaction_create_commit_writes_header_lines_and_audit_event(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    transactions_service: InventoryTransactionsService = inventory_transaction_services["transactions"]
    item_id, warehouse_id = seed_item_and_warehouse(client)

    transaction_id = commit_transaction(
        client,
        transaction_payload(
            "ITX-101",
            lines=[line_payload(item_id=item_id, destination_warehouse_id=warehouse_id, quantity="3")],
        ),
    )

    rows = transaction_rows(transactions_service)
    line_rows = transaction_line_rows(transactions_service)
    operations = read_workflow_operations(transactions_service.workflow_operations_path)
    assert len(rows) == 1
    assert len(line_rows) == 1
    assert rows[0]["inventory_transaction_id"] == transaction_id
    assert rows[0]["transaction_number"] == "ITX-101"
    assert rows[0]["status"] == "Draft"
    assert rows[0]["total_quantity"] == "3"
    assert rows[0]["total_cost"] == "37.50"
    assert line_rows[0]["inventory_transaction_id"] == transaction_id
    assert line_rows[0]["unit_cost"] == "12.50"
    assert line_rows[0]["total_cost"] == "37.50"
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Inventory"
    assert operations[-1]["workflow"] == "Inventory Transactions"
    assert operations[-1]["action"] == "CREATE_INVENTORY_TRANSACTION"
    assert operations[-1]["record_type"] == "inventory_transaction"
    assert operations[-1]["record_id"] == transaction_id
    assert operations[-1]["result_summary"]["affected_item_ids"] == [item_id]
    assert operations[-1]["result_summary"]["affected_warehouse_ids"] == [warehouse_id]


def test_inventory_transaction_duplicate_number_is_rejected(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    payload = transaction_payload(
        "ITX-102",
        lines=[line_payload(item_id=item_id, destination_warehouse_id=warehouse_id)],
    )
    commit_transaction(client, payload)

    response = client.post("/api/erp/inventory/transactions/preview", json=payload)

    assert response.status_code == 200
    assert "duplicate" in error_codes(response.json())


def test_inventory_transaction_rejects_invalid_ineligible_and_nontracked_items(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    _, warehouse_id = seed_item_and_warehouse(client)
    blocked_item_id = commit_item(client, item_payload("ITEM-TXN-BLOCKED"))
    inactive_item_id = commit_item(client, item_payload("ITEM-TXN-INACTIVE"))
    retired_item_id = commit_item(client, item_payload("ITEM-TXN-RETIRED"))
    service_item_id = commit_item(
        client,
        item_payload(
            "ITEM-TXN-SERVICE",
            item_type="Service",
            track_inventory=False,
            valuation_method="",
        ),
    )
    for item_id, status in [
        (blocked_item_id, "Blocked"),
        (inactive_item_id, "Inactive"),
        (retired_item_id, "Retired"),
    ]:
        response = client.post(
            f"/api/erp/inventory/items/{item_id}/status/commit",
            json={"status": status, "actor": "inventory.manager@example.com"},
            headers={"X-Confirm-Generation": "true"},
        )
        assert response.status_code == 200

    invalid = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-BAD-ITEM",
            lines=[line_payload(item_id="missing-item", destination_warehouse_id=warehouse_id)],
        ),
    )
    blocked = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-BLOCKED-ITEM",
            lines=[line_payload(item_id=blocked_item_id, destination_warehouse_id=warehouse_id)],
        ),
    )
    inactive = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-INACTIVE-ITEM",
            lines=[line_payload(item_id=inactive_item_id, destination_warehouse_id=warehouse_id)],
        ),
    )
    retired = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-RETIRED-ITEM",
            lines=[line_payload(item_id=retired_item_id, destination_warehouse_id=warehouse_id)],
        ),
    )
    nontracked = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-NONTRACKED-ITEM",
            lines=[line_payload(item_id=service_item_id, destination_warehouse_id=warehouse_id)],
        ),
    )

    assert "item_not_found" in error_codes(invalid.json())
    assert "item_not_transaction_eligible" in error_codes(blocked.json())
    assert "item_not_transaction_eligible" in error_codes(inactive.json())
    assert "item_not_transaction_eligible" in error_codes(retired.json())
    assert "non_inventory_tracked_item" in error_codes(nontracked.json())


def test_inventory_transaction_rejects_invalid_and_ineligible_warehouses(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, _ = seed_item_and_warehouse(client)
    blocked_warehouse_id = commit_warehouse(client, warehouse_payload("WH-BLOCKED"))
    inactive_warehouse_id = commit_warehouse(client, warehouse_payload("WH-INACTIVE"))
    retired_warehouse_id = commit_warehouse(client, warehouse_payload("WH-RETIRED"))
    for warehouse_id, status in [
        (blocked_warehouse_id, "Blocked"),
        (inactive_warehouse_id, "Inactive"),
        (retired_warehouse_id, "Retired"),
    ]:
        response = client.post(
            f"/api/erp/inventory/warehouses/{warehouse_id}/status/commit",
            json={"status": status, "actor": "warehouse.manager@example.com"},
            headers={"X-Confirm-Generation": "true"},
        )
        assert response.status_code == 200

    invalid = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-BAD-WH",
            lines=[line_payload(item_id=item_id, destination_warehouse_id="missing-warehouse")],
        ),
    )
    blocked = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-BLOCKED-WH",
            lines=[line_payload(item_id=item_id, destination_warehouse_id=blocked_warehouse_id)],
        ),
    )
    inactive = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-INACTIVE-WH",
            lines=[line_payload(item_id=item_id, destination_warehouse_id=inactive_warehouse_id)],
        ),
    )
    retired = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-RETIRED-WH",
            lines=[line_payload(item_id=item_id, destination_warehouse_id=retired_warehouse_id)],
        ),
    )

    assert "warehouse_not_found" in error_codes(invalid.json())
    assert "warehouse_not_transaction_eligible" in error_codes(blocked.json())
    assert "warehouse_not_transaction_eligible" in error_codes(inactive.json())
    assert "warehouse_not_transaction_eligible" in error_codes(retired.json())


def test_inventory_transaction_validates_quantity_and_total_cost_calculation(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)

    bad_quantity = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-BAD-QTY",
            lines=[line_payload(item_id=item_id, destination_warehouse_id=warehouse_id, quantity="0")],
        ),
    )
    bad_total = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-BAD-TOTAL",
            lines=[
                line_payload(
                    item_id=item_id,
                    destination_warehouse_id=warehouse_id,
                    quantity="2",
                    unit_cost="12.50",
                    total_cost="10.00",
                )
            ],
        ),
    )
    calculated_total = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-GOOD-TOTAL",
            lines=[line_payload(item_id=item_id, destination_warehouse_id=warehouse_id, quantity="2")],
        ),
    )

    assert "quantity_not_positive" in error_codes(bad_quantity.json())
    assert "amount_mismatch" in error_codes(bad_total.json())
    assert calculated_total.status_code == 200
    assert calculated_total.json()["preview"]["transaction"]["total_cost"] == "25.00"
    assert calculated_total.json()["preview"]["lines"][0]["unit_cost"] == "12.50"
    assert calculated_total.json()["preview"]["lines"][0]["total_cost"] == "25.00"


def test_inventory_transaction_validates_type_specific_warehouse_rules(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    destination_id = commit_warehouse(client, warehouse_payload("DEST-TXN"))

    receipt = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload("ITX-REC-NO-WH", lines=[line_payload(item_id=item_id)]),
    )
    issue = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload("ITX-ISS-NO-WH", transaction_type="Issue", lines=[line_payload(item_id=item_id)]),
    )
    transfer_missing = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-TRN-MISS-WH",
            transaction_type="Transfer",
            lines=[line_payload(item_id=item_id, source_warehouse_id=warehouse_id)],
        ),
    )
    transfer_same = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-TRN-SAME-WH",
            transaction_type="Transfer",
            lines=[
                line_payload(
                    item_id=item_id,
                    source_warehouse_id=warehouse_id,
                    destination_warehouse_id=warehouse_id,
                )
            ],
        ),
    )
    adjustment_missing_reason = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-ADJ-NO-REASON",
            transaction_type="Adjustment",
            lines=[
                line_payload(
                    item_id=item_id,
                    destination_warehouse_id=destination_id,
                    movement_direction="Increase",
                )
            ],
        ),
    )

    assert "required" in error_codes(receipt.json())
    assert "required" in error_codes(issue.json())
    assert "required" in error_codes(transfer_missing.json())
    assert "same_warehouse_transfer" in error_codes(transfer_same.json())
    assert "required" in error_codes(adjustment_missing_reason.json())


def test_inventory_transaction_rejects_insufficient_issue_transfer_and_adjustment(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, source_id = seed_item_and_warehouse(client)
    destination_id = commit_warehouse(client, warehouse_payload("DEST-INSUFF"))

    issue = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-ISS-INSUFF",
            transaction_type="Issue",
            lines=[line_payload(item_id=item_id, source_warehouse_id=source_id)],
        ),
    )
    transfer = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-TRN-INSUFF",
            transaction_type="Transfer",
            lines=[
                line_payload(
                    item_id=item_id,
                    source_warehouse_id=source_id,
                    destination_warehouse_id=destination_id,
                )
            ],
        ),
    )
    adjustment = client.post(
        "/api/erp/inventory/transactions/preview",
        json=transaction_payload(
            "ITX-ADJ-INSUFF",
            transaction_type="Adjustment",
            reason_code="DAMAGE",
            lines=[
                line_payload(
                    item_id=item_id,
                    source_warehouse_id=source_id,
                    movement_direction="Decrease",
                )
            ],
        ),
    )

    assert "insufficient_stock" in error_codes(issue.json())
    assert "insufficient_stock" in error_codes(transfer.json())
    assert "insufficient_stock" in error_codes(adjustment.json())


def test_posted_receipt_increases_stock_balance(inventory_transaction_services: dict[str, Any]) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    transaction_id = seed_posted_receipt(client, item_id=item_id, warehouse_id=warehouse_id, quantity="4")

    balances = client.get("/api/erp/inventory/stock-balances")
    detail = client.get(f"/api/erp/inventory/transactions/{transaction_id}")

    assert balances.status_code == 200
    assert balances.json()["stock_balances"][0]["quantity_on_hand"] == "4"
    assert balances.json()["stock_balances"][0]["inventory_value"] == "50.00"
    assert detail.status_code == 200
    assert detail.json()["transaction"]["status"] == "Posted"
    assert len(detail.json()["lines"]) == 1


def test_posted_issue_decreases_stock_balance(inventory_transaction_services: dict[str, Any]) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    seed_posted_receipt(client, item_id=item_id, warehouse_id=warehouse_id, quantity="10")
    issue_id = commit_transaction(
        client,
        transaction_payload(
            "ITX-ISS-POST",
            transaction_type="Issue",
            lines=[line_payload(item_id=item_id, source_warehouse_id=warehouse_id, quantity="3")],
        ),
    )

    post_transaction(client, issue_id)

    balance = client.get(f"/api/erp/inventory/stock-balances/{item_id}/{warehouse_id}")
    assert balance.status_code == 200
    assert balance.json()["stock_balance"]["quantity_on_hand"] == "7"
    assert balance.json()["stock_balance"]["inventory_value"] == "87.50"


def test_posted_transfer_moves_stock_between_warehouses(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, source_id = seed_item_and_warehouse(client)
    destination_id = commit_warehouse(client, warehouse_payload("DEST-MOVE"))
    seed_posted_receipt(client, item_id=item_id, warehouse_id=source_id, quantity="8")
    transfer_id = commit_transaction(
        client,
        transaction_payload(
            "ITX-TRN-POST",
            transaction_type="Transfer",
            lines=[
                line_payload(
                    item_id=item_id,
                    source_warehouse_id=source_id,
                    destination_warehouse_id=destination_id,
                    quantity="5",
                )
            ],
        ),
    )

    post_transaction(client, transfer_id)

    source_balance = client.get(f"/api/erp/inventory/stock-balances/{item_id}/{source_id}")
    destination_balance = client.get(f"/api/erp/inventory/stock-balances/{item_id}/{destination_id}")
    assert source_balance.json()["stock_balance"]["quantity_on_hand"] == "3"
    assert destination_balance.json()["stock_balance"]["quantity_on_hand"] == "5"


def test_draft_and_voided_transactions_do_not_affect_stock_balance(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    draft_id = commit_transaction(
        client,
        transaction_payload(
            "ITX-DRAFT-NO-BAL",
            lines=[line_payload(item_id=item_id, destination_warehouse_id=warehouse_id, quantity="6")],
        ),
    )
    draft_balance = client.get("/api/erp/inventory/stock-balances")
    post_transaction(client, draft_id)
    posted_balance = client.get("/api/erp/inventory/stock-balances")
    void_preview = client.post(
        f"/api/erp/inventory/transactions/{draft_id}/void/preview",
        json={"actor": "inventory.manager@example.com", "void_reason": "Correction"},
    )
    void_transaction(client, draft_id)
    voided_balance = client.get("/api/erp/inventory/stock-balances")

    assert draft_balance.status_code == 200
    assert draft_balance.json()["stock_balances"] == []
    assert posted_balance.json()["stock_balances"][0]["quantity_on_hand"] == "6"
    assert void_preview.status_code == 200
    assert void_preview.json()["status"] == "preview_ready"
    assert voided_balance.json()["stock_balances"] == []


def test_posted_transaction_is_immutable_and_invalid_transitions_are_rejected(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    transaction_id = seed_posted_receipt(client, item_id=item_id, warehouse_id=warehouse_id, quantity="2")

    update_response = client.post(
        f"/api/erp/inventory/transactions/{transaction_id}/preview",
        json=update_payload(lines=[line_payload(item_id=item_id, destination_warehouse_id=warehouse_id)]),
    )
    post_again = client.post(
        f"/api/erp/inventory/transactions/{transaction_id}/post/preview",
        json={"actor": "inventory.manager@example.com"},
    )
    draft_id = commit_transaction(
        client,
        transaction_payload(
            "ITX-DRAFT-VOID",
            lines=[line_payload(item_id=item_id, destination_warehouse_id=warehouse_id)],
        ),
    )
    void_draft = client.post(
        f"/api/erp/inventory/transactions/{draft_id}/void/preview",
        json={"actor": "inventory.manager@example.com", "void_reason": "Not posted"},
    )

    assert "immutable_transaction" in error_codes(update_response.json())
    assert "invalid_transition" in error_codes(post_again.json())
    assert "invalid_transition" in error_codes(void_draft.json())


def test_stock_balance_endpoint_returns_empty_data_when_no_transactions(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    response = client.get("/api/erp/inventory/stock-balances")

    assert response.status_code == 200
    assert response.json() == {"stock_balances": [], "count": 0}


def test_inventory_valuation_input_helper_uses_standard_cost(
    inventory_transaction_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    transactions_service: InventoryTransactionsService = inventory_transaction_services["transactions"]
    item_id = commit_item(client, item_payload("ITEM-TXN-VAL", standard_cost="20.00"))
    warehouse_id = commit_warehouse(client, warehouse_payload("VAL-WH"))
    seed_posted_receipt(client, item_id=item_id, warehouse_id=warehouse_id, quantity="5")

    summary = transactions_service.inventory_valuation_input_summary()

    assert summary[0]["quantity_on_hand"] == "5"
    assert summary[0]["standard_cost"] == "20.00"
    assert summary[0]["standard_cost_inventory_value"] == "100.00"
    assert summary[0]["valuation_method"] == "Standard Cost"
