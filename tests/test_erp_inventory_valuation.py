from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_cycle_counts import CycleCountsService
from app.backend.erp_inventory import ITEM_FIELDS, InventoryItemsService, WarehousesService
from app.backend.erp_inventory_transactions import InventoryTransactionsService
from app.backend.erp_inventory_valuation import InventoryValuationService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations, write_erp_csv
from app.backend.main import app


@pytest.fixture
def inventory_valuation_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    data_root = tmp_path / "data" / "erp"
    items_path = data_root / "items.csv"
    warehouses_path = data_root / "warehouses.csv"
    transactions_path = data_root / "inventory_transactions.csv"
    transaction_lines_path = data_root / "inventory_transaction_lines.csv"
    cycle_counts_path = data_root / "cycle_counts.csv"
    cycle_count_lines_path = data_root / "cycle_count_lines.csv"
    items_service = InventoryItemsService(
        items_path=items_path,
        workflow_operations_path=workflow_operations_path,
    )
    warehouses_service = WarehousesService(
        warehouses_path=warehouses_path,
        workflow_operations_path=workflow_operations_path,
    )
    transactions_service = InventoryTransactionsService(
        transactions_path=transactions_path,
        transaction_lines_path=transaction_lines_path,
        items_service=items_service,
        warehouses_service=warehouses_service,
        workflow_operations_path=workflow_operations_path,
    )
    cycle_counts_service = CycleCountsService(
        cycle_counts_path=cycle_counts_path,
        cycle_count_lines_path=cycle_count_lines_path,
        items_service=items_service,
        warehouses_service=warehouses_service,
        inventory_transactions_service=transactions_service,
        workflow_operations_path=workflow_operations_path,
    )
    valuation_service = InventoryValuationService(
        items_path=items_path,
        warehouses_path=warehouses_path,
        transactions_path=transactions_path,
        transaction_lines_path=transaction_lines_path,
        cycle_counts_path=cycle_counts_path,
        cycle_count_lines_path=cycle_count_lines_path,
    )
    monkeypatch.setattr(backend_main, "inventory_items_service", items_service)
    monkeypatch.setattr(backend_main, "warehouses_service", warehouses_service)
    monkeypatch.setattr(backend_main, "inventory_transactions_service", transactions_service)
    monkeypatch.setattr(backend_main, "cycle_counts_service", cycle_counts_service)
    monkeypatch.setattr(backend_main, "inventory_valuation_service", valuation_service)
    yield {
        "items": items_service,
        "warehouses": warehouses_service,
        "transactions": transactions_service,
        "cycle_counts": cycle_counts_service,
        "valuation": valuation_service,
        "operations_path": workflow_operations_path,
        "paths": [
            items_path,
            warehouses_path,
            transactions_path,
            transaction_lines_path,
            cycle_counts_path,
            cycle_count_lines_path,
        ],
    }


def item_payload(item_number: str = "ITEM-VAL-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "item_number": item_number,
        "item_name": f"{item_number} Component",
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


def warehouse_payload(warehouse_code: str = "MAIN-VAL", **overrides: object) -> dict[str, object]:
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
        "memo": "Inventory valuation test line",
    }


def transaction_payload(
    transaction_number: str,
    *,
    transaction_type: str = "Receipt",
    transaction_date: str = "2026-06-13",
    source_document_type: str = "Manual",
    source_document_id: str = "",
    reason_code: str = "",
    lines: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "transaction_number": transaction_number,
        "transaction_type": transaction_type,
        "transaction_date": transaction_date,
        "source_document_type": source_document_type,
        "source_document_id": source_document_id,
        "reason_code": reason_code,
        "memo": "Inventory valuation test transaction",
        "actor": "inventory.manager@example.com",
        "lines": lines or [],
    }


def cycle_count_payload(
    count_number: str,
    *,
    warehouse_id: str,
    lines: list[dict[str, object]],
) -> dict[str, object]:
    return {
        "count_number": count_number,
        "count_type": "Cycle",
        "warehouse_id": warehouse_id,
        "warehouse_code": "",
        "count_date": "2026-06-13",
        "variance_threshold_quantity": "0",
        "variance_threshold_value": "0.00",
        "notes": "Inventory valuation count",
        "actor": "inventory.manager@example.com",
        "lines": lines,
    }


def cycle_count_line_payload(item_id: str, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "item_id": item_id,
        "item_number": "",
        "counted_quantity": "",
        "variance_reason_code": "",
        "memo": "",
    }
    payload.update(overrides)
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
        json={"actor": "inventory.manager@example.com", "void_reason": "Valuation correction"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def commit_cycle_count(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/inventory/cycle-counts/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def cycle_count_action(client: TestClient, cycle_count_id: str, action: str, payload: dict[str, object]) -> None:
    response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/{action}/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def seed_item_and_warehouse(
    client: TestClient,
    *,
    item_number: str = "ITEM-VAL-A",
    warehouse_code: str = "MAIN-VAL-A",
    item_overrides: dict[str, object] | None = None,
) -> tuple[str, str]:
    item_id = commit_item(client, item_payload(item_number, **(item_overrides or {})))
    warehouse_id = commit_warehouse(client, warehouse_payload(warehouse_code))
    return item_id, warehouse_id


def seed_posted_receipt(
    client: TestClient,
    *,
    item_id: str,
    warehouse_id: str,
    transaction_number: str,
    transaction_date: str = "2026-06-13",
    quantity: str = "10",
) -> str:
    transaction_id = commit_transaction(
        client,
        transaction_payload(
            transaction_number,
            transaction_date=transaction_date,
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


def get_valuation(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"/api/erp/reports/inventory-valuation{query}")
    assert response.status_code == 200
    return response.json()


def row_by_warehouse(report: dict[str, Any], warehouse_code: str) -> dict[str, Any]:
    return next(row for row in report["rows"] if row["warehouse_code"] == warehouse_code)


def test_inventory_valuation_empty_data_returns_200_without_mutation(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    report = get_valuation(client)

    assert report["report"] == "Inventory Valuation"
    assert report["rows"] == []
    assert report["total_inventory_value"] == "0.00"
    assert all(not path.exists() for path in inventory_valuation_services["paths"])
    assert not inventory_valuation_services["operations_path"].exists()


def test_inventory_valuation_excludes_draft_transactions(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    commit_transaction(
        client,
        transaction_payload(
            "ITX-VAL-DRAFT",
            lines=[line_payload(item_id=item_id, destination_warehouse_id=warehouse_id, quantity="7")],
        ),
    )

    report = get_valuation(client)

    assert report["rows"] == []
    assert report["total_quantity_on_hand"] == "0"


def test_inventory_valuation_excludes_voided_transactions(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    transaction_id = seed_posted_receipt(
        client,
        item_id=item_id,
        warehouse_id=warehouse_id,
        transaction_number="ITX-VAL-VOID",
        quantity="7",
    )

    void_transaction(client, transaction_id)
    report = get_valuation(client)

    assert report["rows"] == []
    assert report["total_inventory_value"] == "0.00"


def test_inventory_valuation_includes_posted_receipt_and_totals(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    seed_posted_receipt(
        client,
        item_id=item_id,
        warehouse_id=warehouse_id,
        transaction_number="ITX-VAL-RECEIPT",
        quantity="4",
    )

    report = get_valuation(client)
    row = report["rows"][0]

    assert row["quantity_on_hand"] == "4"
    assert row["unit_cost"] == "12.50"
    assert row["inventory_value"] == "50.00"
    assert row["last_transaction_number"] == "ITX-VAL-RECEIPT"
    assert report["total_quantity_on_hand"] == "4"
    assert report["total_inventory_value"] == "50.00"
    assert report["item_count"] == 1
    assert report["warehouse_count"] == 1
    assert report["valuation_method_basis"] == "Standard Cost"


def test_inventory_valuation_issue_decreases_quantity_and_value(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    seed_posted_receipt(
        client,
        item_id=item_id,
        warehouse_id=warehouse_id,
        transaction_number="ITX-VAL-ISSUE-SEED",
        quantity="10",
    )
    issue_id = commit_transaction(
        client,
        transaction_payload(
            "ITX-VAL-ISSUE",
            transaction_type="Issue",
            lines=[line_payload(item_id=item_id, source_warehouse_id=warehouse_id, quantity="4")],
        ),
    )
    post_transaction(client, issue_id)

    report = get_valuation(client)
    row = report["rows"][0]

    assert row["quantity_on_hand"] == "6"
    assert row["inventory_value"] == "75.00"
    assert report["total_inventory_value"] == "75.00"


def test_inventory_valuation_transfer_moves_quantity_between_warehouses(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, source_warehouse_id = seed_item_and_warehouse(client, warehouse_code="MAIN-VAL-XFER")
    destination_warehouse_id = commit_warehouse(client, warehouse_payload("WEST-VAL-XFER"))
    seed_posted_receipt(
        client,
        item_id=item_id,
        warehouse_id=source_warehouse_id,
        transaction_number="ITX-VAL-XFER-SEED",
        quantity="10",
    )
    transfer_id = commit_transaction(
        client,
        transaction_payload(
            "ITX-VAL-XFER",
            transaction_type="Transfer",
            lines=[
                line_payload(
                    item_id=item_id,
                    source_warehouse_id=source_warehouse_id,
                    destination_warehouse_id=destination_warehouse_id,
                    quantity="3",
                )
            ],
        ),
    )
    post_transaction(client, transfer_id)

    report = get_valuation(client)

    assert report["row_count"] == 2
    assert row_by_warehouse(report, "MAIN-VAL-XFER")["quantity_on_hand"] == "7"
    assert row_by_warehouse(report, "WEST-VAL-XFER")["quantity_on_hand"] == "3"
    assert report["total_quantity_on_hand"] == "10"
    assert report["total_inventory_value"] == "125.00"


def test_inventory_valuation_adjustment_changes_quantity(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    seed_posted_receipt(
        client,
        item_id=item_id,
        warehouse_id=warehouse_id,
        transaction_number="ITX-VAL-ADJ-SEED",
        quantity="10",
    )
    adjustment_id = commit_transaction(
        client,
        transaction_payload(
            "ITX-VAL-ADJ",
            transaction_type="Adjustment",
            reason_code="COUNT_VARIANCE",
            lines=[
                line_payload(
                    item_id=item_id,
                    source_warehouse_id=warehouse_id,
                    quantity="2",
                    movement_direction="Decrease",
                )
            ],
        ),
    )
    post_transaction(client, adjustment_id)

    report = get_valuation(client)

    assert report["rows"][0]["quantity_on_hand"] == "8"
    assert report["rows"][0]["inventory_value"] == "100.00"


def test_inventory_valuation_cycle_count_adjustment_transactions_are_reflected(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    seed_posted_receipt(
        client,
        item_id=item_id,
        warehouse_id=warehouse_id,
        transaction_number="ITX-VAL-CC-SEED",
        quantity="10",
    )
    cycle_count_id = commit_cycle_count(
        client,
        cycle_count_payload(
            "CC-VAL-POST",
            warehouse_id=warehouse_id,
            lines=[cycle_count_line_payload(item_id)],
        ),
    )
    cycle_count_action(client, cycle_count_id, "start", {"actor": "inventory.manager@example.com"})
    cycle_count_action(
        client,
        cycle_count_id,
        "results",
        {
            "actor": "inventory.manager@example.com",
            "lines": [
                {
                    "item_id": item_id,
                    "counted_quantity": "12",
                    "variance_reason_code": "FOUND",
                }
            ],
        },
    )
    cycle_count_action(client, cycle_count_id, "submit", {"actor": "inventory.manager@example.com"})
    cycle_count_action(client, cycle_count_id, "approve", {"actor": "inventory.controller@example.com"})
    cycle_count_action(client, cycle_count_id, "post-adjustments", {"actor": "inventory.controller@example.com"})

    report = get_valuation(client)
    row = report["rows"][0]

    assert row["quantity_on_hand"] == "12"
    assert row["inventory_value"] == "150.00"
    assert "Cycle Count adjustments" in row["valuation_note"]


def test_inventory_valuation_filters_item_warehouse_category_and_as_of_date(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_a, main_warehouse = seed_item_and_warehouse(
        client,
        item_number="ITEM-VAL-FILTER-A",
        warehouse_code="MAIN-VAL-FILTER",
    )
    item_b = commit_item(client, item_payload("ITEM-VAL-FILTER-B", category="Raw Materials"))
    quarantine_warehouse = commit_warehouse(client, warehouse_payload("QUAR-VAL-FILTER"))
    seed_posted_receipt(
        client,
        item_id=item_a,
        warehouse_id=main_warehouse,
        transaction_number="ITX-VAL-FILTER-OLD",
        transaction_date="2026-06-01",
        quantity="5",
    )
    seed_posted_receipt(
        client,
        item_id=item_a,
        warehouse_id=main_warehouse,
        transaction_number="ITX-VAL-FILTER-NEW",
        transaction_date="2026-06-10",
        quantity="5",
    )
    seed_posted_receipt(
        client,
        item_id=item_a,
        warehouse_id=quarantine_warehouse,
        transaction_number="ITX-VAL-FILTER-WH",
        transaction_date="2026-06-01",
        quantity="2",
    )
    seed_posted_receipt(
        client,
        item_id=item_b,
        warehouse_id=main_warehouse,
        transaction_number="ITX-VAL-FILTER-CAT",
        transaction_date="2026-06-01",
        quantity="9",
    )

    report = get_valuation(
        client,
        "?item_number=ITEM-VAL-FILTER-A&warehouse_code=MAIN-VAL-FILTER"
        "&category=Finished%20Goods&as_of_date=2026-06-05",
    )

    assert report["row_count"] == 1
    assert report["rows"][0]["item_number"] == "ITEM-VAL-FILTER-A"
    assert report["rows"][0]["warehouse_code"] == "MAIN-VAL-FILTER"
    assert report["rows"][0]["quantity_on_hand"] == "5"
    assert report["total_inventory_value"] == "62.50"
    assert report["filters_applied"]["as_of_date"] == "2026-06-05"


def test_inventory_valuation_include_zero_quantity_adds_tracked_item_rows(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_item_and_warehouse(client)

    default_report = get_valuation(client)
    zero_report = get_valuation(client, "?include_zero_quantity=true")

    assert default_report["rows"] == []
    assert zero_report["row_count"] == 1
    assert zero_report["rows"][0]["quantity_on_hand"] == "0"
    assert zero_report["rows"][0]["inventory_value"] == "0.00"
    assert zero_report["filters_applied"]["include_zero_quantity"] is True


def test_inventory_valuation_missing_standard_cost_is_surfaced_without_crashing(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    items_service: InventoryItemsService = inventory_valuation_services["items"]
    item_id, warehouse_id = seed_item_and_warehouse(client)
    seed_posted_receipt(
        client,
        item_id=item_id,
        warehouse_id=warehouse_id,
        transaction_number="ITX-VAL-MISSING-COST",
        quantity="3",
    )
    item_rows = read_erp_csv(items_service.items_path)
    item_rows[0]["standard_cost"] = ""
    write_erp_csv(items_service.items_path, item_rows, ITEM_FIELDS)

    report = get_valuation(client)
    row = report["rows"][0]

    assert row["has_missing_cost"] is True
    assert row["unit_cost"] == "0.00"
    assert row["inventory_value"] == "0.00"
    assert report["missing_cost_count"] == 1
    assert "Missing standard cost" in row["valuation_note"]


def test_inventory_valuation_get_does_not_mutate_csv_or_append_audit(
    inventory_valuation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_and_warehouse(client)
    seed_posted_receipt(
        client,
        item_id=item_id,
        warehouse_id=warehouse_id,
        transaction_number="ITX-VAL-READONLY",
        quantity="6",
    )
    existing_paths = [path for path in inventory_valuation_services["paths"] if path.exists()]
    before_files = {path: path.read_text(encoding="utf-8") for path in existing_paths}
    before_operations = read_workflow_operations(inventory_valuation_services["operations_path"])

    report = get_valuation(client)

    after_files = {path: path.read_text(encoding="utf-8") for path in existing_paths}
    after_operations = read_workflow_operations(inventory_valuation_services["operations_path"])
    assert report["row_count"] == 1
    assert after_files == before_files
    assert after_operations == before_operations
