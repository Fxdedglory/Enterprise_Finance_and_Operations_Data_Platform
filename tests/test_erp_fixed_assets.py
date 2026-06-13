from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_fixed_assets import FixedAssetsService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def fixed_asset_services(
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
    fixed_assets_service = FixedAssetsService(
        assets_path=tmp_path / "data" / "erp" / "fixed_assets.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "fixed_assets_service", fixed_assets_service)
    yield {
        "accounts": accounts_service,
        "periods": fiscal_periods_service,
        "fixed_assets": fixed_assets_service,
        "operations_path": workflow_operations_path,
    }


def account_payload(account_code: str = "1600", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "account_code": account_code,
        "account_name": "Fixed Assets",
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


def period_payload(period_number: str = "6", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "fiscal_year": "2026",
        "period_number": period_number,
        "period_name": f"FY2026 P{period_number}",
        "start_date": "2026-06-01",
        "end_date": "2026-06-30",
        "status": "Open",
        "is_adjustment_period": False,
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def asset_payload(asset_number: str = "FA-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "asset_number": asset_number,
        "asset_name": "Packaging Line",
        "asset_category": "Manufacturing Equipment",
        "asset_type": "Equipment",
        "description": "Acquired production asset",
        "acquisition_date": "2026-06-13",
        "placed_in_service_date": "",
        "posting_date": "",
        "period_id": "",
        "acquisition_cost": "1200.00",
        "salvage_value": "200.00",
        "useful_life_months": "60",
        "depreciation_method": "Straight Line",
        "depreciation_start_date": "",
        "location": "SEA",
        "department": "Manufacturing",
        "custodian": "asset.owner@example.com",
        "vendor_id": "",
        "ap_invoice_id": "",
        "po_id": "",
        "serial_number": "SN-100",
        "manufacturer": "Contoso",
        "model": "PKG-1",
        "asset_account_code": "",
        "accumulated_depreciation_account_code": "",
        "depreciation_expense_account_code": "",
        "gain_loss_account_code": "",
        "notes": "Test asset",
        "actor": "fixed.assets@example.com",
    }
    payload.update(overrides)
    return payload


def update_payload(**overrides: object) -> dict[str, object]:
    payload = asset_payload()
    payload.pop("asset_number")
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


def commit_asset(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/fa/fixed-assets/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def capitalize_asset(
    client: TestClient,
    asset_id: str,
    *,
    period_id: str = "FP-2026-6",
) -> dict[str, Any]:
    response = client.post(
        f"/api/erp/fa/fixed-assets/{asset_id}/capitalize/commit",
        json={
            "actor": "fixed.assets@example.com",
            "placed_in_service_date": "2026-06-13",
            "posting_date": "2026-06-13",
            "period_id": period_id,
        },
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def asset_rows(service: FixedAssetsService) -> list[dict[str, str]]:
    return read_erp_csv(service.assets_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    errors = payload.get("validation", payload.get("detail", {})).get("errors", [])
    return {str(error["code"]) for error in errors}


def test_fixed_asset_create_preview_does_not_mutate_data(fixed_asset_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: FixedAssetsService = fixed_asset_services["fixed_assets"]
    accounts: ChartOfAccountsService = fixed_asset_services["accounts"]

    response = client.post("/api/erp/fa/fixed-assets/preview", json=asset_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not service.assets_path.exists()
    assert not accounts.accounts_path.exists()
    assert read_workflow_operations(service.workflow_operations_path) == []


def test_fixed_asset_create_commit_requires_confirm_generation_header(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsService = fixed_asset_services["fixed_assets"]

    response = client.post("/api/erp/fa/fixed-assets/commit", json=asset_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert asset_rows(service) == []
    assert read_workflow_operations(service.workflow_operations_path) == []


def test_fixed_asset_create_commit_writes_record_and_appends_audit_event(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsService = fixed_asset_services["fixed_assets"]

    asset_id = commit_asset(client, asset_payload("FA-101"))

    rows = asset_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["asset_id"] == asset_id
    assert rows[0]["asset_number"] == "FA-101"
    assert rows[0]["depreciable_basis"] == "1000.00"
    assert rows[0]["accumulated_depreciation"] == "0.00"
    assert rows[0]["net_book_value"] == "1200.00"
    assert rows[0]["capitalization_status"] == "Draft"
    assert rows[0]["status"] == "Draft"
    assert rows[0]["source_workflow"] == "Asset Register and Acquisition"
    assert rows[0]["source_operation_id"] == operations[-1]["operation_id"]
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "Fixed Assets"
    assert operations[-1]["workflow"] == "Asset Register and Acquisition"
    assert operations[-1]["action"] == "CREATE_FIXED_ASSET"
    assert operations[-1]["record_type"] == "fixed_asset"
    assert operations[-1]["record_id"] == asset_id
    assert operations[-1]["confirm_generation"] is True


def test_fixed_asset_create_validation_rejects_duplicate_and_required_fields(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_asset(client, asset_payload("FA-102"))

    duplicate = client.post("/api/erp/fa/fixed-assets/preview", json=asset_payload("FA-102"))
    missing_name = client.post(
        "/api/erp/fa/fixed-assets/preview",
        json=asset_payload("FA-103", asset_name=""),
    )
    missing_category = client.post(
        "/api/erp/fa/fixed-assets/preview",
        json=asset_payload("FA-104", asset_category=""),
    )

    assert duplicate.status_code == 200
    assert "duplicate" in error_codes(duplicate.json())
    assert missing_name.status_code == 200
    assert "required" in error_codes(missing_name.json())
    assert missing_category.status_code == 200
    assert "required" in error_codes(missing_category.json())


def test_fixed_asset_validation_rejects_bad_amounts_and_useful_life(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    negative_cost = client.post(
        "/api/erp/fa/fixed-assets/preview",
        json=asset_payload("FA-105", acquisition_cost="-1.00"),
    )
    salvage_exceeds_cost = client.post(
        "/api/erp/fa/fixed-assets/preview",
        json=asset_payload("FA-106", acquisition_cost="100.00", salvage_value="101.00"),
    )
    missing_useful_life = client.post(
        "/api/erp/fa/fixed-assets/preview",
        json=asset_payload("FA-107", useful_life_months=""),
    )
    nondepreciable = client.post(
        "/api/erp/fa/fixed-assets/preview",
        json=asset_payload("FA-108", depreciation_method="None", useful_life_months=""),
    )

    assert negative_cost.status_code == 200
    assert "negative_amount" in error_codes(negative_cost.json())
    assert salvage_exceeds_cost.status_code == 200
    assert "salvage_exceeds_cost" in error_codes(salvage_exceeds_cost.json())
    assert missing_useful_life.status_code == 200
    assert "required" in error_codes(missing_useful_life.json())
    assert nondepreciable.status_code == 200
    assert nondepreciable.json()["status"] == "preview_ready"


def test_fixed_asset_validation_rejects_invalid_and_nonposting_gl_accounts(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_account(client, account_payload("1601"))
    commit_account(
        client,
        account_payload(
            "1602",
            account_name="Fixed Asset Control",
            is_posting_account=False,
        ),
    )

    invalid_account = client.post(
        "/api/erp/fa/fixed-assets/preview",
        json=asset_payload("FA-109", asset_account_code="9999"),
    )
    nonposting_account = client.post(
        "/api/erp/fa/fixed-assets/preview",
        json=asset_payload("FA-110", asset_account_code="1602"),
    )

    assert invalid_account.status_code == 200
    assert "account_not_found" in error_codes(invalid_account.json())
    assert nonposting_account.status_code == 200
    assert "account_not_posting" in error_codes(nonposting_account.json())


def test_fixed_asset_capitalization_preview_does_not_mutate_data(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsService = fixed_asset_services["fixed_assets"]
    commit_period(client, period_payload())
    asset_id = commit_asset(client, asset_payload("FA-111"))
    before = service.assets_path.read_text(encoding="utf-8")

    response = client.post(
        f"/api/erp/fa/fixed-assets/{asset_id}/capitalize/preview",
        json={
            "actor": "fixed.assets@example.com",
            "placed_in_service_date": "2026-06-13",
            "posting_date": "2026-06-13",
            "period_id": "FP-2026-6",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert service.assets_path.read_text(encoding="utf-8") == before


def test_fixed_asset_capitalization_commit_updates_status_and_audit_event(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsService = fixed_asset_services["fixed_assets"]
    commit_period(client, period_payload())
    asset_id = commit_asset(client, asset_payload("FA-112"))

    response_payload = capitalize_asset(client, asset_id)

    rows = asset_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert response_payload["status"] == "committed"
    assert rows[0]["status"] == "Active"
    assert rows[0]["capitalization_status"] == "Capitalized"
    assert rows[0]["capitalized_at"]
    assert rows[0]["capitalized_by"] == "fixed.assets@example.com"
    assert rows[0]["depreciation_start_date"] == "2026-06-13"
    assert rows[0]["accumulated_depreciation"] == "0.00"
    assert rows[0]["net_book_value"] == "1200.00"
    assert operations[-1]["action"] == "CAPITALIZE_FIXED_ASSET"
    assert operations[-1]["status_before"] == "Draft"
    assert operations[-1]["status_after"] == "Active"
    assert operations[-1]["record_id"] == asset_id
    assert operations[-1]["result_summary"]["capitalization_status"] == "Capitalized"


def test_fixed_asset_capitalization_requires_service_date_and_open_period(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    asset_id = commit_asset(client, asset_payload("FA-113"))
    commit_period(client, period_payload(status="Closed"))

    missing_service_date = client.post(
        f"/api/erp/fa/fixed-assets/{asset_id}/capitalize/preview",
        json={
            "actor": "fixed.assets@example.com",
            "placed_in_service_date": "",
            "posting_date": "2026-06-13",
            "period_id": "FP-2026-6",
        },
    )
    closed_period = client.post(
        f"/api/erp/fa/fixed-assets/{asset_id}/capitalize/preview",
        json={
            "actor": "fixed.assets@example.com",
            "placed_in_service_date": "2026-06-13",
            "posting_date": "2026-06-13",
            "period_id": "FP-2026-6",
        },
    )

    assert missing_service_date.status_code == 200
    assert "required" in error_codes(missing_service_date.json())
    assert closed_period.status_code == 200
    assert "posting_period_not_open" in error_codes(closed_period.json())


def test_fixed_asset_capitalization_rejects_period_mismatch(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    asset_id = commit_asset(client, asset_payload("FA-114"))
    commit_period(client, period_payload("6"))

    response = client.post(
        f"/api/erp/fa/fixed-assets/{asset_id}/capitalize/preview",
        json={
            "actor": "fixed.assets@example.com",
            "placed_in_service_date": "2026-06-13",
            "posting_date": "2026-06-13",
            "period_id": "FP-2026-7",
        },
    )

    assert response.status_code == 200
    assert "period_mismatch" in error_codes(response.json())


def test_fixed_asset_active_retired_and_disposed_assets_are_not_editable(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsService = fixed_asset_services["fixed_assets"]
    commit_period(client, period_payload())
    active_id = commit_asset(client, asset_payload("FA-115"))
    retired_id = commit_asset(client, asset_payload("FA-116", depreciation_method="None", useful_life_months=""))
    disposed_id = commit_asset(client, asset_payload("FA-117", depreciation_method="None", useful_life_months=""))
    capitalize_asset(client, active_id)
    client.post(
        f"/api/erp/fa/fixed-assets/{retired_id}/status/commit",
        json={"status": "Retired", "actor": "fixed.assets@example.com", "retired_date": "2026-06-14"},
        headers={"X-Confirm-Generation": "true"},
    )
    rows = service._read_assets_without_mutation()
    service._write_assets(
        [
            {**row, "status": "Disposed", "disposed_at": "2026-06-14", "disposed_by": "fixed.assets@example.com"}
            if row["asset_id"] == disposed_id
            else row
            for row in rows
        ]
    )

    active_update = client.post(
        f"/api/erp/fa/fixed-assets/{active_id}/preview",
        json=update_payload(asset_name="Active Edit"),
    )
    retired_update = client.post(
        f"/api/erp/fa/fixed-assets/{retired_id}/preview",
        json=update_payload(asset_name="Retired Edit"),
    )
    disposed_update = client.post(
        f"/api/erp/fa/fixed-assets/{disposed_id}/preview",
        json=update_payload(asset_name="Disposed Edit"),
    )

    assert active_update.status_code == 200
    assert "immutable_status" in error_codes(active_update.json())
    assert retired_update.status_code == 200
    assert "terminal_status" in error_codes(retired_update.json())
    assert disposed_update.status_code == 200
    assert "terminal_status" in error_codes(disposed_update.json())


def test_fixed_asset_status_change_preview_does_not_mutate_data(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsService = fixed_asset_services["fixed_assets"]
    asset_id = commit_asset(client, asset_payload("FA-118", depreciation_method="None", useful_life_months=""))
    before = service.assets_path.read_text(encoding="utf-8")

    response = client.post(
        f"/api/erp/fa/fixed-assets/{asset_id}/status/preview",
        json={"status": "Retired", "actor": "fixed.assets@example.com", "retired_date": "2026-06-14"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert service.assets_path.read_text(encoding="utf-8") == before


def test_fixed_asset_status_change_commit_updates_status_and_audit_event(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsService = fixed_asset_services["fixed_assets"]
    commit_period(client, period_payload())
    asset_id = commit_asset(client, asset_payload("FA-119"))
    capitalize_asset(client, asset_id)

    response = client.post(
        f"/api/erp/fa/fixed-assets/{asset_id}/status/commit",
        json={"status": "Impaired", "actor": "fixed.assets@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    rows = asset_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert response.status_code == 200
    assert rows[0]["status"] == "Impaired"
    assert operations[-1]["action"] == "CHANGE_FIXED_ASSET_STATUS"
    assert operations[-1]["status_before"] == "Active"
    assert operations[-1]["status_after"] == "Impaired"
    assert operations[-1]["record_id"] == asset_id


def test_fixed_asset_invalid_status_transition_is_rejected(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsService = fixed_asset_services["fixed_assets"]
    asset_id = commit_asset(client, asset_payload("FA-120"))

    draft_to_active = client.post(
        f"/api/erp/fa/fixed-assets/{asset_id}/status/preview",
        json={"status": "Active", "actor": "fixed.assets@example.com"},
    )
    draft_to_disposed = client.post(
        f"/api/erp/fa/fixed-assets/{asset_id}/status/preview",
        json={"status": "Disposed", "actor": "fixed.assets@example.com"},
    )

    assert draft_to_active.status_code == 200
    assert "invalid_status_transition" in error_codes(draft_to_active.json())
    assert draft_to_disposed.status_code == 200
    assert "future_disposal_workflow" in error_codes(draft_to_disposed.json())
    assert asset_rows(service)[0]["status"] == "Draft"


def test_fixed_asset_helpers_return_depreciation_and_reporting_inputs(
    fixed_asset_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsService = fixed_asset_services["fixed_assets"]
    commit_period(client, period_payload())
    active_id = commit_asset(client, asset_payload("FA-121"))
    retired_id = commit_asset(client, asset_payload("FA-122", depreciation_method="None", useful_life_months=""))
    capitalize_asset(client, active_id)
    client.post(
        f"/api/erp/fa/fixed-assets/{retired_id}/status/commit",
        json={"status": "Retired", "actor": "fixed.assets@example.com", "retired_date": "2026-06-14"},
        headers={"X-Confirm-Generation": "true"},
    )

    active_lookup = service.active_fixed_asset_lookup("FA-121")
    book_value = service.asset_book_value(active_id)
    reporting_inputs = service.asset_register_reporting_inputs()

    assert service.is_depreciable_asset_eligible(active_id) is True
    assert service.is_depreciable_asset_eligible(retired_id) is False
    assert len(active_lookup) == 1
    assert active_lookup[0]["asset_number"] == "FA-121"
    assert book_value
    assert book_value["depreciable_basis"] == "1000.00"
    assert book_value["net_book_value"] == "1200.00"
    assert {row["asset_number"] for row in reporting_inputs} == {"FA-121", "FA-122"}
