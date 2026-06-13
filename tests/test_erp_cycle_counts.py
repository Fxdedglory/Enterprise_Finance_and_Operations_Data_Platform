from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_cycle_counts import CycleCountsService
from app.backend.erp_inventory import InventoryItemsService, WarehousesService
from app.backend.erp_inventory_transactions import InventoryTransactionsService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def cycle_count_services(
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
    cycle_counts_service = CycleCountsService(
        cycle_counts_path=tmp_path / "data" / "erp" / "cycle_counts.csv",
        cycle_count_lines_path=tmp_path / "data" / "erp" / "cycle_count_lines.csv",
        items_service=items_service,
        warehouses_service=warehouses_service,
        inventory_transactions_service=transactions_service,
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "inventory_items_service", items_service)
    monkeypatch.setattr(backend_main, "warehouses_service", warehouses_service)
    monkeypatch.setattr(backend_main, "inventory_transactions_service", transactions_service)
    monkeypatch.setattr(backend_main, "cycle_counts_service", cycle_counts_service)
    yield {
        "items": items_service,
        "warehouses": warehouses_service,
        "transactions": transactions_service,
        "cycle_counts": cycle_counts_service,
        "operations_path": workflow_operations_path,
    }


def item_payload(item_number: str = "ITEM-CC-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "item_number": item_number,
        "item_name": "Tracked Counted Item",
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


def warehouse_payload(warehouse_code: str = "MAIN-CC", **overrides: object) -> dict[str, object]:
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


def transaction_line_payload(
    *,
    item_id: str,
    warehouse_id: str,
    quantity: str = "10",
) -> dict[str, object]:
    return {
        "item_id": item_id,
        "destination_warehouse_id": warehouse_id,
        "quantity": quantity,
        "memo": "Cycle count seed stock",
    }


def transaction_payload(
    transaction_number: str = "ITX-CC-SEED",
    *,
    item_id: str,
    warehouse_id: str,
    quantity: str = "10",
) -> dict[str, object]:
    return {
        "transaction_number": transaction_number,
        "transaction_type": "Receipt",
        "transaction_date": "2026-06-13",
        "source_document_type": "Manual",
        "source_document_id": "",
        "reason_code": "",
        "memo": "Inventory seed for cycle count",
        "actor": "inventory.manager@example.com",
        "lines": [transaction_line_payload(item_id=item_id, warehouse_id=warehouse_id, quantity=quantity)],
    }


def cycle_count_payload(
    count_number: str = "CC-100",
    *,
    warehouse_id: str,
    lines: list[dict[str, object]],
    **overrides: object,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "count_number": count_number,
        "count_type": "Cycle",
        "warehouse_id": warehouse_id,
        "warehouse_code": "",
        "count_date": "2026-06-13",
        "variance_threshold_quantity": "0",
        "variance_threshold_value": "0.00",
        "notes": "Monthly aisle count",
        "actor": "inventory.manager@example.com",
        "lines": lines,
    }
    payload.update(overrides)
    return payload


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


def commit_cycle_count(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/inventory/cycle-counts/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def cycle_count_rows(service: CycleCountsService) -> list[dict[str, str]]:
    return read_erp_csv(service.cycle_counts_path)


def cycle_count_line_rows(service: CycleCountsService) -> list[dict[str, str]]:
    return read_erp_csv(service.cycle_count_lines_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    errors = payload.get("validation", payload.get("detail", {})).get("errors", [])
    return {str(error["code"]) for error in errors}


def seed_item_warehouse_and_stock(
    client: TestClient,
    *,
    item_number: str = "ITEM-CC-A",
    warehouse_code: str = "MAIN-CC-A",
    quantity: str = "10",
) -> tuple[str, str]:
    item_id = commit_item(client, item_payload(item_number))
    warehouse_id = commit_warehouse(client, warehouse_payload(warehouse_code))
    transaction_id = commit_transaction(
        client,
        transaction_payload(item_id=item_id, warehouse_id=warehouse_id, quantity=quantity),
    )
    post_transaction(client, transaction_id)
    return item_id, warehouse_id


def start_cycle_count(client: TestClient, cycle_count_id: str) -> None:
    response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/start/commit",
        json={"actor": "inventory.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def enter_results(
    client: TestClient,
    cycle_count_id: str,
    *,
    item_id: str,
    counted_quantity: str,
    reason: str = "FOUND",
) -> None:
    response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/results/commit",
        json={
            "actor": "inventory.manager@example.com",
            "lines": [
                {
                    "item_id": item_id,
                    "counted_quantity": counted_quantity,
                    "variance_reason_code": reason,
                }
            ],
        },
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def submit_cycle_count(client: TestClient, cycle_count_id: str) -> None:
    response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/submit/commit",
        json={"actor": "inventory.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def approve_cycle_count(client: TestClient, cycle_count_id: str) -> None:
    response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/approve/commit",
        json={"actor": "inventory.controller@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def test_cycle_count_create_preview_does_not_mutate_data(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    cycle_counts_service: CycleCountsService = cycle_count_services["cycle_counts"]
    item_id, warehouse_id = seed_item_warehouse_and_stock(client)

    response = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload("CC-PREVIEW", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not cycle_counts_service.cycle_counts_path.exists()
    assert not cycle_counts_service.cycle_count_lines_path.exists()


def test_cycle_count_create_commit_requires_confirm_generation_header(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    cycle_counts_service: CycleCountsService = cycle_count_services["cycle_counts"]
    item_id, warehouse_id = seed_item_warehouse_and_stock(client)

    response = client.post(
        "/api/erp/inventory/cycle-counts/commit",
        json=cycle_count_payload("CC-NO-CONFIRM", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert cycle_count_rows(cycle_counts_service) == []
    assert cycle_count_line_rows(cycle_counts_service) == []


def test_cycle_count_create_commit_writes_header_lines_and_audit_event(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    cycle_counts_service: CycleCountsService = cycle_count_services["cycle_counts"]
    item_id, warehouse_id = seed_item_warehouse_and_stock(client, quantity="8")

    cycle_count_id = commit_cycle_count(
        client,
        cycle_count_payload("CC-101", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )

    rows = cycle_count_rows(cycle_counts_service)
    line_rows = cycle_count_line_rows(cycle_counts_service)
    operations = read_workflow_operations(cycle_counts_service.workflow_operations_path)
    assert len(rows) == 1
    assert len(line_rows) == 1
    assert rows[0]["cycle_count_id"] == cycle_count_id
    assert rows[0]["count_number"] == "CC-101"
    assert rows[0]["status"] == "Draft"
    assert rows[0]["total_system_quantity"] == "8"
    assert line_rows[0]["system_quantity"] == "8"
    assert line_rows[0]["unit_cost"] == "12.50"
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Inventory"
    assert operations[-1]["workflow"] == "Cycle Counts"
    assert operations[-1]["action"] == "CREATE_CYCLE_COUNT"
    assert operations[-1]["record_type"] == "cycle_count"
    assert operations[-1]["record_id"] == cycle_count_id
    assert operations[-1]["result_summary"]["affected_item_ids"] == [item_id]


def test_cycle_count_validation_rejects_duplicate_count_number(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_warehouse_and_stock(client)
    payload = cycle_count_payload("CC-DUP", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)])
    commit_cycle_count(client, payload)

    response = client.post("/api/erp/inventory/cycle-counts/preview", json=payload)

    assert response.status_code == 200
    assert "duplicate" in error_codes(response.json())


def test_cycle_count_validation_rejects_invalid_and_ineligible_warehouses(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_warehouse_and_stock(client)
    blocked_warehouse_id = commit_warehouse(client, warehouse_payload("WH-CC-BLOCKED"))
    inactive_warehouse_id = commit_warehouse(client, warehouse_payload("WH-CC-INACTIVE"))
    retired_warehouse_id = commit_warehouse(client, warehouse_payload("WH-CC-RETIRED"))
    for target_id, status in [
        (blocked_warehouse_id, "Blocked"),
        (inactive_warehouse_id, "Inactive"),
        (retired_warehouse_id, "Retired"),
    ]:
        response = client.post(
            f"/api/erp/inventory/warehouses/{target_id}/status/commit",
            json={"status": status, "actor": "warehouse.manager@example.com"},
            headers={"X-Confirm-Generation": "true"},
        )
        assert response.status_code == 200

    invalid = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload("CC-BAD-WH", warehouse_id="missing", lines=[cycle_count_line_payload(item_id)]),
    )
    blocked = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload("CC-BLOCKED-WH", warehouse_id=blocked_warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )
    inactive = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload("CC-INACTIVE-WH", warehouse_id=inactive_warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )
    retired = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload("CC-RETIRED-WH", warehouse_id=retired_warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )

    assert warehouse_id
    assert "warehouse_not_found" in error_codes(invalid.json())
    assert "warehouse_not_transaction_eligible" in error_codes(blocked.json())
    assert "warehouse_not_transaction_eligible" in error_codes(inactive.json())
    assert "warehouse_not_transaction_eligible" in error_codes(retired.json())


def test_cycle_count_validation_rejects_invalid_ineligible_nontracked_and_duplicate_items(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_warehouse_and_stock(client)
    blocked_item_id = commit_item(client, item_payload("ITEM-CC-BLOCKED"))
    inactive_item_id = commit_item(client, item_payload("ITEM-CC-INACTIVE"))
    retired_item_id = commit_item(client, item_payload("ITEM-CC-RETIRED"))
    service_item_id = commit_item(
        client,
        item_payload(
            "ITEM-CC-SERVICE",
            item_type="Service",
            track_inventory=False,
            valuation_method="",
        ),
    )
    for target_id, status in [
        (blocked_item_id, "Blocked"),
        (inactive_item_id, "Inactive"),
        (retired_item_id, "Retired"),
    ]:
        response = client.post(
            f"/api/erp/inventory/items/{target_id}/status/commit",
            json={"status": status, "actor": "inventory.manager@example.com"},
            headers={"X-Confirm-Generation": "true"},
        )
        assert response.status_code == 200

    invalid = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload("CC-BAD-ITEM", warehouse_id=warehouse_id, lines=[cycle_count_line_payload("missing")]),
    )
    blocked = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload("CC-BLOCKED-ITEM", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(blocked_item_id)]),
    )
    inactive = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload("CC-INACTIVE-ITEM", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(inactive_item_id)]),
    )
    retired = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload("CC-RETIRED-ITEM", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(retired_item_id)]),
    )
    nontracked = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload("CC-SERVICE-ITEM", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(service_item_id)]),
    )
    duplicate = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload(
            "CC-DUP-ITEM",
            warehouse_id=warehouse_id,
            lines=[cycle_count_line_payload(item_id), cycle_count_line_payload(item_id)],
        ),
    )

    assert "item_not_found" in error_codes(invalid.json())
    assert "item_not_transaction_eligible" in error_codes(blocked.json())
    assert "item_not_transaction_eligible" in error_codes(inactive.json())
    assert "item_not_transaction_eligible" in error_codes(retired.json())
    assert "non_inventory_tracked_item" in error_codes(nontracked.json())
    assert "duplicate_item_line" in error_codes(duplicate.json())


def test_cycle_count_variance_validation_and_calculation(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_warehouse_and_stock(client, quantity="10")

    valid = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload(
            "CC-VAR-OK",
            warehouse_id=warehouse_id,
            lines=[cycle_count_line_payload(item_id, counted_quantity="12", variance_reason_code="FOUND")],
        ),
    )
    negative = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload(
            "CC-VAR-NEG",
            warehouse_id=warehouse_id,
            lines=[cycle_count_line_payload(item_id, counted_quantity="-1", variance_reason_code="BAD")],
        ),
    )
    missing_reason = client.post(
        "/api/erp/inventory/cycle-counts/preview",
        json=cycle_count_payload(
            "CC-VAR-NO-REASON",
            warehouse_id=warehouse_id,
            lines=[cycle_count_line_payload(item_id, counted_quantity="9")],
        ),
    )

    line = valid.json()["preview"]["lines"][0]
    assert valid.status_code == 200
    assert valid.json()["status"] == "preview_ready"
    assert line["system_quantity"] == "10"
    assert line["variance_quantity"] == "2"
    assert line["variance_value"] == "25.00"
    assert "quantity_negative" in error_codes(negative.json())
    assert "variance_reason_required" in error_codes(missing_reason.json())


def test_cycle_count_start_and_results_workflows_update_status_variance_and_audit(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    cycle_counts_service: CycleCountsService = cycle_count_services["cycle_counts"]
    item_id, warehouse_id = seed_item_warehouse_and_stock(client, quantity="10")
    cycle_count_id = commit_cycle_count(
        client,
        cycle_count_payload("CC-RESULTS", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )
    before_results = cycle_counts_service.cycle_counts_path.read_text(encoding="utf-8")

    start_response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/start/commit",
        json={"actor": "inventory.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    before_preview = cycle_counts_service.cycle_counts_path.read_text(encoding="utf-8")
    preview_results = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/results/preview",
        json={
            "actor": "inventory.manager@example.com",
            "lines": [
                {
                    "item_id": item_id,
                    "counted_quantity": "7",
                    "variance_reason_code": "DAMAGED",
                }
            ],
        },
    )
    assert cycle_counts_service.cycle_counts_path.read_text(encoding="utf-8") != before_results
    assert cycle_counts_service.cycle_counts_path.read_text(encoding="utf-8") == before_preview
    after_start = cycle_counts_service.cycle_counts_path.read_text(encoding="utf-8")
    commit_results_response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/results/commit",
        json={
            "actor": "inventory.manager@example.com",
            "lines": [
                {
                    "item_id": item_id,
                    "counted_quantity": "7",
                    "variance_reason_code": "DAMAGED",
                }
            ],
        },
        headers={"X-Confirm-Generation": "true"},
    )

    rows = cycle_count_rows(cycle_counts_service)
    line_rows = cycle_count_line_rows(cycle_counts_service)
    operations = read_workflow_operations(cycle_counts_service.workflow_operations_path)
    assert start_response.status_code == 200
    assert preview_results.status_code == 200
    assert cycle_counts_service.cycle_counts_path.read_text(encoding="utf-8") != after_start
    assert commit_results_response.status_code == 200
    assert rows[0]["status"] == "Counting"
    assert line_rows[0]["counted_quantity"] == "7"
    assert line_rows[0]["variance_quantity"] == "-3"
    assert line_rows[0]["variance_value"] == "-37.50"
    assert operations[-2]["action"] == "START_CYCLE_COUNT"
    assert operations[-1]["action"] == "ENTER_CYCLE_COUNT_RESULTS"


def test_cycle_count_submit_rejects_incomplete_and_submit_approve_audit(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    cycle_counts_service: CycleCountsService = cycle_count_services["cycle_counts"]
    item_id, warehouse_id = seed_item_warehouse_and_stock(client, quantity="10")
    cycle_count_id = commit_cycle_count(
        client,
        cycle_count_payload("CC-SUBMIT", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )
    start_cycle_count(client, cycle_count_id)

    incomplete = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/submit/preview",
        json={"actor": "inventory.manager@example.com"},
    )
    enter_results(client, cycle_count_id, item_id=item_id, counted_quantity="10", reason="")
    submit_response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/submit/commit",
        json={"actor": "inventory.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    approve_response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/approve/commit",
        json={"actor": "inventory.controller@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    operations = read_workflow_operations(cycle_counts_service.workflow_operations_path)
    assert "required" in error_codes(incomplete.json())
    assert submit_response.status_code == 200
    assert approve_response.status_code == 200
    assert cycle_count_rows(cycle_counts_service)[0]["status"] == "Approved"
    assert operations[-2]["action"] == "SUBMIT_CYCLE_COUNT"
    assert operations[-2]["status_after"] == "Pending Review"
    assert operations[-1]["action"] == "APPROVE_CYCLE_COUNT"
    assert operations[-1]["status_after"] == "Approved"


def test_cycle_count_reject_commit_updates_status_reason_and_audit(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    cycle_counts_service: CycleCountsService = cycle_count_services["cycle_counts"]
    item_id, warehouse_id = seed_item_warehouse_and_stock(client, quantity="10")
    cycle_count_id = commit_cycle_count(
        client,
        cycle_count_payload("CC-REJECT", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )
    start_cycle_count(client, cycle_count_id)
    enter_results(client, cycle_count_id, item_id=item_id, counted_quantity="11", reason="FOUND")
    submit_cycle_count(client, cycle_count_id)

    missing_reason = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/reject/preview",
        json={"actor": "inventory.controller@example.com"},
    )
    reject_response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/reject/commit",
        json={"actor": "inventory.controller@example.com", "reason": "Recount required"},
        headers={"X-Confirm-Generation": "true"},
    )

    rows = cycle_count_rows(cycle_counts_service)
    operations = read_workflow_operations(cycle_counts_service.workflow_operations_path)
    assert "required" in error_codes(missing_reason.json())
    assert reject_response.status_code == 200
    assert rows[0]["status"] == "Rejected"
    assert rows[0]["rejection_reason"] == "Recount required"
    assert operations[-1]["action"] == "REJECT_CYCLE_COUNT"
    assert operations[-1]["status_after"] == "Rejected"


def test_cycle_count_post_adjustments_creates_adjustment_and_updates_stock(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    cycle_counts_service: CycleCountsService = cycle_count_services["cycle_counts"]
    transactions_service: InventoryTransactionsService = cycle_count_services["transactions"]
    item_id, warehouse_id = seed_item_warehouse_and_stock(client, quantity="10")
    cycle_count_id = commit_cycle_count(
        client,
        cycle_count_payload("CC-POST", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )
    start_cycle_count(client, cycle_count_id)
    enter_results(client, cycle_count_id, item_id=item_id, counted_quantity="12", reason="FOUND")
    submit_cycle_count(client, cycle_count_id)
    approve_cycle_count(client, cycle_count_id)

    post_response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/post-adjustments/commit",
        json={"actor": "inventory.controller@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    rows = cycle_count_rows(cycle_counts_service)
    line_rows = cycle_count_line_rows(cycle_counts_service)
    transaction_rows = read_erp_csv(transactions_service.transactions_path)
    operations = read_workflow_operations(cycle_counts_service.workflow_operations_path)
    balance = client.get(f"/api/erp/inventory/stock-balances/{item_id}/{warehouse_id}")
    assert post_response.status_code == 200
    assert rows[0]["status"] == "Posted"
    assert rows[0]["adjustment_transaction_id"]
    assert line_rows[0]["adjustment_transaction_line_id"]
    assert any(row["transaction_type"] == "Adjustment" and row["status"] == "Posted" for row in transaction_rows)
    assert balance.json()["stock_balance"]["quantity_on_hand"] == "12"
    assert operations[-1]["action"] == "POST_CYCLE_COUNT_ADJUSTMENTS"
    assert operations[-1]["result_summary"]["adjustment_transaction_id"] == rows[0]["adjustment_transaction_id"]


def test_cycle_count_post_zero_variance_posts_without_adjustment_transaction(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    cycle_counts_service: CycleCountsService = cycle_count_services["cycle_counts"]
    transactions_service: InventoryTransactionsService = cycle_count_services["transactions"]
    item_id, warehouse_id = seed_item_warehouse_and_stock(client, quantity="10")
    cycle_count_id = commit_cycle_count(
        client,
        cycle_count_payload("CC-ZERO", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )
    start_cycle_count(client, cycle_count_id)
    enter_results(client, cycle_count_id, item_id=item_id, counted_quantity="10", reason="")
    submit_cycle_count(client, cycle_count_id)
    approve_cycle_count(client, cycle_count_id)

    post_response = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/post-adjustments/commit",
        json={"actor": "inventory.controller@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    rows = cycle_count_rows(cycle_counts_service)
    transaction_rows = read_erp_csv(transactions_service.transactions_path)
    assert post_response.status_code == 200
    assert rows[0]["status"] == "Posted"
    assert rows[0]["adjustment_transaction_id"] == ""
    assert not any(row["transaction_type"] == "Adjustment" for row in transaction_rows)


def test_cycle_count_posted_is_immutable_and_invalid_transition_rejected(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    item_id, warehouse_id = seed_item_warehouse_and_stock(client, quantity="10")
    cycle_count_id = commit_cycle_count(
        client,
        cycle_count_payload("CC-IMMUTABLE", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )

    invalid_submit = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/submit/preview",
        json={"actor": "inventory.manager@example.com"},
    )
    start_cycle_count(client, cycle_count_id)
    enter_results(client, cycle_count_id, item_id=item_id, counted_quantity="10", reason="")
    submit_cycle_count(client, cycle_count_id)
    approve_cycle_count(client, cycle_count_id)
    client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/post-adjustments/commit",
        json={"actor": "inventory.controller@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    update_posted = client.post(
        f"/api/erp/inventory/cycle-counts/{cycle_count_id}/preview",
        json=cycle_count_payload("ignored", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )

    assert "invalid_transition" in error_codes(invalid_submit.json())
    assert "immutable_cycle_count" in error_codes(update_posted.json())


def test_cycle_count_variance_history_helper_returns_expected_results(
    cycle_count_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    cycle_counts_service: CycleCountsService = cycle_count_services["cycle_counts"]
    item_id, warehouse_id = seed_item_warehouse_and_stock(client, quantity="10")
    cycle_count_id = commit_cycle_count(
        client,
        cycle_count_payload("CC-HISTORY", warehouse_id=warehouse_id, lines=[cycle_count_line_payload(item_id)]),
    )
    start_cycle_count(client, cycle_count_id)
    enter_results(client, cycle_count_id, item_id=item_id, counted_quantity="8", reason="DAMAGED")
    submit_cycle_count(client, cycle_count_id)
    approve_cycle_count(client, cycle_count_id)

    history = cycle_counts_service.cycle_count_variance_history(
        item_id_or_number=item_id,
        warehouse_id_or_code=warehouse_id,
    )
    open_summary = cycle_counts_service.open_cycle_count_summary()

    assert len(history) == 1
    assert history[0]["cycle_count"]["count_number"] == "CC-HISTORY"
    assert history[0]["line"]["variance_quantity"] == "-2"
    assert open_summary[0]["cycle_count_id"] == cycle_count_id
