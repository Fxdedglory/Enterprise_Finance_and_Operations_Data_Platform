from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_inventory import InventoryItemsService, WarehousesService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def inventory_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    accounts_service = ChartOfAccountsService(
        accounts_path=tmp_path / "data" / "erp" / "chart_of_accounts.csv",
        workflow_operations_path=workflow_operations_path,
    )
    items_service = InventoryItemsService(
        items_path=tmp_path / "data" / "erp" / "items.csv",
        accounts_service=accounts_service,
        workflow_operations_path=workflow_operations_path,
    )
    warehouses_service = WarehousesService(
        warehouses_path=tmp_path / "data" / "erp" / "warehouses.csv",
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "inventory_items_service", items_service)
    monkeypatch.setattr(backend_main, "warehouses_service", warehouses_service)
    yield {
        "accounts": accounts_service,
        "items": items_service,
        "warehouses": warehouses_service,
        "operations_path": workflow_operations_path,
    }


def account_payload(account_code: str = "1400", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "account_code": account_code,
        "account_name": "Inventory Asset",
        "account_type": "Asset",
        "normal_balance": "Debit",
        "parent_account_code": "",
        "is_posting_account": True,
        "status": "Active",
        "effective_date": "2026-06-13",
        "retired_date": "",
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def item_payload(item_number: str = "ITEM-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "item_number": item_number,
        "item_name": "Sterile Kit",
        "item_type": "Inventory",
        "category": "Finished Goods",
        "uom": "EA",
        "track_inventory": True,
        "standard_cost": "12.50",
        "valuation_method": "Standard Cost",
        "default_purchase_account_code": "",
        "inventory_asset_account_code": "",
        "cogs_account_code": "",
        "status": "Active",
        "effective_date": "2026-06-13",
        "retired_date": "",
        "actor": "inventory.manager@example.com",
    }
    payload.update(overrides)
    return payload


def warehouse_payload(warehouse_code: str = "MAIN", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "warehouse_code": warehouse_code,
        "warehouse_name": "Main Warehouse",
        "warehouse_type": "Main",
        "site_code": "SEA",
        "status": "Active",
        "manager": "warehouse.manager@example.com",
        "address_line1": "100 Supply Chain Way",
        "address_line2": "",
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98101",
        "country": "US",
        "allow_negative_stock": False,
        "actor": "warehouse.manager@example.com",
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


def item_rows(service: InventoryItemsService) -> list[dict[str, str]]:
    return read_erp_csv(service.items_path)


def warehouse_rows(service: WarehousesService) -> list[dict[str, str]]:
    return read_erp_csv(service.warehouses_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    errors = payload.get("validation", payload.get("detail", {})).get("errors", [])
    return {str(error["code"]) for error in errors}


def test_item_create_preview_does_not_mutate_data(inventory_services: dict[str, Any]) -> None:
    client = TestClient(app)
    items_service: InventoryItemsService = inventory_services["items"]

    response = client.post("/api/erp/inventory/items/preview", json=item_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not items_service.items_path.exists()
    assert read_workflow_operations(items_service.workflow_operations_path) == []


def test_item_create_commit_requires_confirm_generation_header(inventory_services: dict[str, Any]) -> None:
    client = TestClient(app)
    items_service: InventoryItemsService = inventory_services["items"]

    response = client.post("/api/erp/inventory/items/commit", json=item_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert item_rows(items_service) == []
    assert read_workflow_operations(items_service.workflow_operations_path) == []


def test_item_create_commit_writes_record_and_appends_audit_event(
    inventory_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    items_service: InventoryItemsService = inventory_services["items"]

    item_id = commit_item(client, item_payload("ITEM-101"))

    rows = item_rows(items_service)
    operations = read_workflow_operations(items_service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["item_id"] == item_id
    assert rows[0]["item_number"] == "ITEM-101"
    assert rows[0]["track_inventory"] == "true"
    assert rows[0]["standard_cost"] == "12.50"
    assert rows[0]["source_workflow"] == "Item Master"
    assert rows[0]["source_operation_id"] == operations[-1]["operation_id"]
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Inventory"
    assert operations[-1]["workflow"] == "Item Master"
    assert operations[-1]["action"] == "CREATE_ITEM"
    assert operations[-1]["record_type"] == "item"
    assert operations[-1]["record_id"] == item_id
    assert operations[-1]["confirm_generation"] is True


def test_item_validation_rejects_duplicate_missing_name_and_bad_cost(
    inventory_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_item(client, item_payload("ITEM-102"))

    duplicate = client.post("/api/erp/inventory/items/preview", json=item_payload("ITEM-102"))
    missing_name = client.post(
        "/api/erp/inventory/items/preview",
        json=item_payload("ITEM-103", item_name=""),
    )
    bad_cost = client.post(
        "/api/erp/inventory/items/preview",
        json=item_payload("ITEM-104", standard_cost="-1.00"),
    )

    assert duplicate.status_code == 200
    assert "duplicate" in error_codes(duplicate.json())
    assert missing_name.status_code == 200
    assert "required" in error_codes(missing_name.json())
    assert bad_cost.status_code == 200
    assert "amount_negative" in error_codes(bad_cost.json())


def test_item_validation_rejects_invalid_and_nonposting_gl_accounts(
    inventory_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_account(client, account_payload("5000", account_name="COGS", account_type="Expense"))
    commit_account(
        client,
        account_payload(
            "1500",
            account_name="Inventory Summary",
            is_posting_account=False,
        ),
    )

    invalid_account = client.post(
        "/api/erp/inventory/items/preview",
        json=item_payload("ITEM-105", inventory_asset_account_code="9999"),
    )
    nonposting_account = client.post(
        "/api/erp/inventory/items/preview",
        json=item_payload("ITEM-106", cogs_account_code="1500"),
    )

    assert invalid_account.status_code == 200
    assert "account_not_found" in error_codes(invalid_account.json())
    assert nonposting_account.status_code == 200
    assert "non_posting_account" in error_codes(nonposting_account.json())


def test_item_status_change_preview_does_not_mutate_data(inventory_services: dict[str, Any]) -> None:
    client = TestClient(app)
    items_service: InventoryItemsService = inventory_services["items"]
    item_id = commit_item(client, item_payload("ITEM-107"))
    before = items_service.items_path.read_text(encoding="utf-8")

    response = client.post(
        f"/api/erp/inventory/items/{item_id}/status/preview",
        json={"status": "Blocked", "actor": "inventory.manager@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert items_service.items_path.read_text(encoding="utf-8") == before


def test_item_status_change_commit_updates_status_and_audit_event(
    inventory_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    items_service: InventoryItemsService = inventory_services["items"]
    item_id = commit_item(client, item_payload("ITEM-108"))

    response = client.post(
        f"/api/erp/inventory/items/{item_id}/status/commit",
        json={"status": "Blocked", "actor": "inventory.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    rows = item_rows(items_service)
    operations = read_workflow_operations(items_service.workflow_operations_path)
    assert response.status_code == 200
    assert rows[0]["status"] == "Blocked"
    assert operations[-1]["action"] == "CHANGE_ITEM_STATUS"
    assert operations[-1]["status_before"] == "Active"
    assert operations[-1]["status_after"] == "Blocked"
    assert operations[-1]["record_id"] == item_id


def test_item_invalid_status_transition_is_rejected(inventory_services: dict[str, Any]) -> None:
    client = TestClient(app)
    items_service: InventoryItemsService = inventory_services["items"]
    item_id = commit_item(client, item_payload("ITEM-109"))

    response = client.post(
        f"/api/erp/inventory/items/{item_id}/status/preview",
        json={"status": "Draft", "actor": "inventory.manager@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "invalid_transition" in error_codes(response.json())
    assert item_rows(items_service)[0]["status"] == "Active"


def test_item_transaction_helpers_return_expected_values(inventory_services: dict[str, Any]) -> None:
    client = TestClient(app)
    items_service: InventoryItemsService = inventory_services["items"]
    active_item_id = commit_item(client, item_payload("ITEM-110", standard_cost="18.25"))
    blocked_item_id = commit_item(client, item_payload("ITEM-111"))
    client.post(
        f"/api/erp/inventory/items/{blocked_item_id}/status/commit",
        json={"status": "Blocked", "actor": "inventory.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    assert items_service.is_item_transaction_eligible(active_item_id) is True
    assert items_service.is_item_transaction_eligible("ITEM-110") is True
    assert items_service.is_item_transaction_eligible(blocked_item_id) is False
    assert items_service.is_inventory_tracked_item(active_item_id) is True
    assert items_service.standard_cost_for_item(active_item_id) == "18.25"


def test_warehouse_create_preview_does_not_mutate_data(inventory_services: dict[str, Any]) -> None:
    client = TestClient(app)
    warehouses_service: WarehousesService = inventory_services["warehouses"]

    response = client.post("/api/erp/inventory/warehouses/preview", json=warehouse_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not warehouses_service.warehouses_path.exists()
    assert read_workflow_operations(warehouses_service.workflow_operations_path) == []


def test_warehouse_create_commit_requires_confirm_generation_header(
    inventory_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    warehouses_service: WarehousesService = inventory_services["warehouses"]

    response = client.post("/api/erp/inventory/warehouses/commit", json=warehouse_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert warehouse_rows(warehouses_service) == []
    assert read_workflow_operations(warehouses_service.workflow_operations_path) == []


def test_warehouse_create_commit_writes_record_and_appends_audit_event(
    inventory_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    warehouses_service: WarehousesService = inventory_services["warehouses"]

    warehouse_id = commit_warehouse(client, warehouse_payload("MAIN-01"))

    rows = warehouse_rows(warehouses_service)
    operations = read_workflow_operations(warehouses_service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["warehouse_id"] == warehouse_id
    assert rows[0]["warehouse_code"] == "MAIN-01"
    assert rows[0]["allow_negative_stock"] == "false"
    assert rows[0]["source_workflow"] == "Warehouses"
    assert rows[0]["source_operation_id"] == operations[-1]["operation_id"]
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Inventory"
    assert operations[-1]["workflow"] == "Warehouses"
    assert operations[-1]["action"] == "CREATE_WAREHOUSE"
    assert operations[-1]["record_type"] == "warehouse"
    assert operations[-1]["record_id"] == warehouse_id
    assert operations[-1]["confirm_generation"] is True


def test_warehouse_validation_rejects_duplicate_missing_name_and_bad_boolean(
    inventory_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_warehouse(client, warehouse_payload("DIST-01"))

    duplicate = client.post("/api/erp/inventory/warehouses/preview", json=warehouse_payload("DIST-01"))
    missing_name = client.post(
        "/api/erp/inventory/warehouses/preview",
        json=warehouse_payload("DIST-02", warehouse_name=""),
    )
    bad_boolean = client.post(
        "/api/erp/inventory/warehouses/preview",
        json=warehouse_payload("DIST-03", allow_negative_stock="sometimes"),
    )

    assert duplicate.status_code == 200
    assert "duplicate" in error_codes(duplicate.json())
    assert missing_name.status_code == 200
    assert "required" in error_codes(missing_name.json())
    assert bad_boolean.status_code == 200
    assert "invalid_boolean" in error_codes(bad_boolean.json())


def test_warehouse_status_change_preview_does_not_mutate_data(
    inventory_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    warehouses_service: WarehousesService = inventory_services["warehouses"]
    warehouse_id = commit_warehouse(client, warehouse_payload("MAIN-02"))
    before = warehouses_service.warehouses_path.read_text(encoding="utf-8")

    response = client.post(
        f"/api/erp/inventory/warehouses/{warehouse_id}/status/preview",
        json={"status": "Blocked", "actor": "warehouse.manager@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert warehouses_service.warehouses_path.read_text(encoding="utf-8") == before


def test_warehouse_status_change_commit_updates_status_and_audit_event(
    inventory_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    warehouses_service: WarehousesService = inventory_services["warehouses"]
    warehouse_id = commit_warehouse(client, warehouse_payload("MAIN-03"))

    response = client.post(
        f"/api/erp/inventory/warehouses/{warehouse_id}/status/commit",
        json={"status": "Blocked", "actor": "warehouse.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    rows = warehouse_rows(warehouses_service)
    operations = read_workflow_operations(warehouses_service.workflow_operations_path)
    assert response.status_code == 200
    assert rows[0]["status"] == "Blocked"
    assert operations[-1]["action"] == "CHANGE_WAREHOUSE_STATUS"
    assert operations[-1]["status_before"] == "Active"
    assert operations[-1]["status_after"] == "Blocked"
    assert operations[-1]["record_id"] == warehouse_id


def test_warehouse_invalid_status_transition_is_rejected(inventory_services: dict[str, Any]) -> None:
    client = TestClient(app)
    warehouses_service: WarehousesService = inventory_services["warehouses"]
    warehouse_id = commit_warehouse(client, warehouse_payload("MAIN-04"))

    response = client.post(
        f"/api/erp/inventory/warehouses/{warehouse_id}/status/preview",
        json={"status": "Draft", "actor": "warehouse.manager@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "invalid_transition" in error_codes(response.json())
    assert warehouse_rows(warehouses_service)[0]["status"] == "Active"


def test_warehouse_transaction_eligibility_helper_returns_true_only_for_active(
    inventory_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    warehouses_service: WarehousesService = inventory_services["warehouses"]
    active_warehouse_id = commit_warehouse(client, warehouse_payload("MAIN-05"))
    blocked_warehouse_id = commit_warehouse(client, warehouse_payload("MAIN-06"))
    client.post(
        f"/api/erp/inventory/warehouses/{blocked_warehouse_id}/status/commit",
        json={"status": "Blocked", "actor": "warehouse.manager@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    assert warehouses_service.is_warehouse_transaction_eligible(active_warehouse_id) is True
    assert warehouses_service.is_warehouse_transaction_eligible("MAIN-05") is True
    assert warehouses_service.is_warehouse_transaction_eligible(blocked_warehouse_id) is False
