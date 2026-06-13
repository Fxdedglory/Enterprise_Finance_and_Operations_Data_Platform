from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_depreciation import FixedAssetsDepreciationService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_fixed_asset_lifecycle import (
    FixedAssetDisposalsService,
    FixedAssetTransfersService,
)
from app.backend.erp_fixed_assets import FixedAssetsService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def lifecycle_services(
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
    depreciation_service = FixedAssetsDepreciationService(
        schedules_path=tmp_path / "data" / "erp" / "depreciation_schedules.csv",
        lines_path=tmp_path / "data" / "erp" / "depreciation_schedule_lines.csv",
        fixed_assets_service=fixed_assets_service,
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    transfers_service = FixedAssetTransfersService(
        transfers_path=tmp_path / "data" / "erp" / "fixed_asset_transfers.csv",
        fixed_assets_service=fixed_assets_service,
        workflow_operations_path=workflow_operations_path,
    )
    disposals_service = FixedAssetDisposalsService(
        disposals_path=tmp_path / "data" / "erp" / "fixed_asset_disposals.csv",
        fixed_assets_service=fixed_assets_service,
        depreciation_service=depreciation_service,
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "fixed_assets_service", fixed_assets_service)
    monkeypatch.setattr(backend_main, "fixed_assets_depreciation_service", depreciation_service)
    monkeypatch.setattr(backend_main, "fixed_asset_transfers_service", transfers_service)
    monkeypatch.setattr(backend_main, "fixed_asset_disposals_service", disposals_service)
    yield {
        "accounts": accounts_service,
        "periods": fiscal_periods_service,
        "fixed_assets": fixed_assets_service,
        "depreciation": depreciation_service,
        "transfers": transfers_service,
        "disposals": disposals_service,
        "operations_path": workflow_operations_path,
    }


def account_payload(account_code: str, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "account_code": account_code,
        "account_name": f"Account {account_code}",
        "account_type": "Asset",
        "normal_balance": "Debit",
        "parent_account_code": "",
        "is_posting_account": True,
        "status": "Active",
        "effective_date": "2026-06-01",
        "retired_date": "",
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def period_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "fiscal_year": "2026",
        "period_number": "6",
        "period_name": "FY2026 P6",
        "start_date": "2026-06-01",
        "end_date": "2026-06-30",
        "status": "Open",
        "is_adjustment_period": False,
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def asset_payload(asset_number: str = "FA-LIFE-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "asset_number": asset_number,
        "asset_name": "Lifecycle Robot",
        "asset_category": "Manufacturing Equipment",
        "asset_type": "Equipment",
        "description": "Lifecycle test asset",
        "acquisition_date": "2026-06-01",
        "placed_in_service_date": "",
        "posting_date": "",
        "period_id": "",
        "acquisition_cost": "1200.00",
        "salvage_value": "0.00",
        "useful_life_months": "12",
        "depreciation_method": "Straight Line",
        "depreciation_start_date": "",
        "location": "SEA",
        "department": "Manufacturing",
        "custodian": "asset.owner@example.com",
        "vendor_id": "",
        "ap_invoice_id": "",
        "po_id": "",
        "serial_number": f"SN-{asset_number}",
        "manufacturer": "Contoso",
        "model": "BOT-12",
        "asset_account_code": "",
        "accumulated_depreciation_account_code": "",
        "depreciation_expense_account_code": "",
        "gain_loss_account_code": "",
        "notes": "Lifecycle test asset",
        "actor": "fixed.assets@example.com",
    }
    payload.update(overrides)
    return payload


def transfer_payload(transfer_number: str = "FAT-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "transfer_number": transfer_number,
        "asset_id": "",
        "asset_number": "FA-LIFE-100",
        "transfer_date": "2026-06-15",
        "to_location": "DAL",
        "to_department": "Operations",
        "to_custodian": "new.owner@example.com",
        "reason_code": "MOVE",
        "notes": "Move asset",
        "actor": "fixed.assets@example.com",
    }
    payload.update(overrides)
    return payload


def disposal_payload(disposal_number: str = "FAD-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "disposal_number": disposal_number,
        "asset_id": "",
        "asset_number": "FA-LIFE-100",
        "disposal_date": "2026-06-20",
        "posting_date": "2026-06-20",
        "period_id": "FP-2026-6",
        "disposal_method": "Sale",
        "disposal_proceeds": "500.00",
        "disposal_costs": "20.00",
        "asset_account_code": "",
        "accumulated_depreciation_account_code": "",
        "gain_loss_account_code": "",
        "cash_or_receivable_account_code": "",
        "buyer_or_recipient": "Buyer LLC",
        "reference_number": "BILL-SALE-1",
        "notes": "Disposal test",
        "actor": "fixed.assets@example.com",
    }
    payload.update(overrides)
    return payload


def schedule_payload(schedule_number: str = "DEP-LIFE-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "schedule_number": schedule_number,
        "asset_id": "",
        "asset_number": "FA-LIFE-100",
        "depreciation_start_date": "",
        "notes": "Monthly depreciation",
        "actor": "fixed.assets@example.com",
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


def commit_period(client: TestClient, payload: dict[str, object] | None = None) -> str:
    response = client.post(
        "/api/erp/gl/fiscal-periods/commit",
        json=payload or period_payload(),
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


def capitalize_asset(client: TestClient, asset_id: str) -> None:
    response = client.post(
        f"/api/erp/fa/fixed-assets/{asset_id}/capitalize/commit",
        json={
            "actor": "fixed.assets@example.com",
            "placed_in_service_date": "2026-06-01",
            "posting_date": "2026-06-13",
            "period_id": "FP-2026-6",
        },
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def seed_active_asset(client: TestClient, asset_number: str = "FA-LIFE-100", **overrides: object) -> str:
    periods_response = client.get("/api/erp/gl/fiscal-periods")
    assert periods_response.status_code == 200
    if not periods_response.json()["count"]:
        commit_period(client)
    asset_id = commit_asset(client, asset_payload(asset_number, **overrides))
    capitalize_asset(client, asset_id)
    return asset_id


def commit_transfer(client: TestClient, payload: dict[str, object] | None = None) -> str:
    response = client.post(
        "/api/erp/fa/fixed-asset-transfers/commit",
        json=payload or transfer_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_disposal(client: TestClient, payload: dict[str, object] | None = None) -> str:
    response = client.post(
        "/api/erp/fa/fixed-asset-disposals/commit",
        json=payload or disposal_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_transfer_action(
    client: TestClient,
    transfer_id: str,
    action: str,
    payload: dict[str, object] | None = None,
) -> None:
    response = client.post(
        f"/api/erp/fa/fixed-asset-transfers/{transfer_id}/{action}/commit",
        json=payload or {"actor": "fixed.assets@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def commit_disposal_action(
    client: TestClient,
    disposal_id: str,
    action: str,
    payload: dict[str, object] | None = None,
) -> None:
    response = client.post(
        f"/api/erp/fa/fixed-asset-disposals/{disposal_id}/{action}/commit",
        json=payload or {"actor": "fixed.assets@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def commit_schedule(client: TestClient, payload: dict[str, object] | None = None) -> str:
    response = client.post(
        "/api/erp/fa/depreciation-schedules/commit",
        json=payload or schedule_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def transfer_rows(service: FixedAssetTransfersService) -> list[dict[str, str]]:
    return read_erp_csv(service.transfers_path)


def disposal_rows(service: FixedAssetDisposalsService) -> list[dict[str, str]]:
    return read_erp_csv(service.disposals_path)


def asset_rows(service: FixedAssetsService) -> list[dict[str, str]]:
    return read_erp_csv(service.assets_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    errors = payload.get("validation", payload.get("detail", {})).get("errors", [])
    return {str(error["code"]) for error in errors}


def mark_asset_status(service: FixedAssetsService, asset_id: str, status: str) -> None:
    assets = service._read_assets_without_mutation()
    service._write_assets(
        [
            {
                **asset,
                "status": status,
                "disposed_at": "2026-06-20" if status == "Disposed" else asset["disposed_at"],
                "retired_at": "2026-06-20" if status == "Retired" else asset["retired_at"],
            }
            if asset["asset_id"] == asset_id
            else asset
            for asset in assets
        ]
    )


def test_transfer_create_preview_does_not_mutate_data(lifecycle_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: FixedAssetTransfersService = lifecycle_services["transfers"]
    assets_service: FixedAssetsService = lifecycle_services["fixed_assets"]
    seed_active_asset(client)
    before_assets = assets_service.assets_path.read_text(encoding="utf-8")

    response = client.post("/api/erp/fa/fixed-asset-transfers/preview", json=transfer_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not service.transfers_path.exists()
    assert assets_service.assets_path.read_text(encoding="utf-8") == before_assets


def test_transfer_create_commit_requires_confirm_generation_header(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetTransfersService = lifecycle_services["transfers"]
    seed_active_asset(client)

    response = client.post("/api/erp/fa/fixed-asset-transfers/commit", json=transfer_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert transfer_rows(service) == []


def test_transfer_create_commit_writes_csv_record_and_audit_event(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetTransfersService = lifecycle_services["transfers"]
    seed_active_asset(client)

    transfer_id = commit_transfer(client)

    rows = transfer_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert rows[0]["fixed_asset_transfer_id"] == transfer_id
    assert rows[0]["transfer_number"] == "FAT-100"
    assert rows[0]["from_location"] == "SEA"
    assert rows[0]["to_location"] == "DAL"
    assert rows[0]["status"] == "Draft"
    assert rows[0]["source_workflow"] == "Asset Transfers"
    assert rows[0]["source_operation_id"] == operations[-1]["operation_id"]
    assert operations[-1]["workflow"] == "Asset Transfers"
    assert operations[-1]["record_type"] == "fixed_asset_transfer"
    assert operations[-1]["confirm_generation"] is True


def test_transfer_validation_rejects_duplicate_invalid_and_ineligible_assets(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    assets_service: FixedAssetsService = lifecycle_services["fixed_assets"]
    seed_active_asset(client)
    draft_id = commit_asset(client, asset_payload("FA-DRAFT"))
    disposed_id = seed_active_asset(client, "FA-DISPOSED")
    retired_id = seed_active_asset(client, "FA-RETIRED")
    mark_asset_status(assets_service, disposed_id, "Disposed")
    mark_asset_status(assets_service, retired_id, "Retired")
    commit_transfer(client)

    duplicate = client.post("/api/erp/fa/fixed-asset-transfers/preview", json=transfer_payload())
    invalid = client.post(
        "/api/erp/fa/fixed-asset-transfers/preview",
        json=transfer_payload("FAT-BAD", asset_number="MISSING-ASSET"),
    )
    draft = client.post(
        "/api/erp/fa/fixed-asset-transfers/preview",
        json=transfer_payload("FAT-DRAFT", asset_id=draft_id, asset_number=""),
    )
    disposed = client.post(
        "/api/erp/fa/fixed-asset-transfers/preview",
        json=transfer_payload("FAT-DISP", asset_id=disposed_id, asset_number=""),
    )
    retired = client.post(
        "/api/erp/fa/fixed-asset-transfers/preview",
        json=transfer_payload("FAT-RET", asset_id=retired_id, asset_number=""),
    )

    assert "duplicate" in error_codes(duplicate.json())
    assert "asset_not_found" in error_codes(invalid.json())
    assert {"asset_not_active", "asset_not_capitalized"} <= error_codes(draft.json())
    assert "terminal_asset_status" in error_codes(disposed.json())
    assert "terminal_asset_status" in error_codes(retired.json())


def test_transfer_validation_rejects_no_changed_location_department_or_custodian(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_active_asset(client)

    response = client.post(
        "/api/erp/fa/fixed-asset-transfers/preview",
        json=transfer_payload(
            "FAT-NOCHANGE",
            to_location="SEA",
            to_department="Manufacturing",
            to_custodian="asset.owner@example.com",
        ),
    )

    assert response.status_code == 200
    assert "no_transfer_change" in error_codes(response.json())


def test_transfer_submit_approve_reject_post_transitions_update_status_and_audit(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetTransfersService = lifecycle_services["transfers"]
    assets_service: FixedAssetsService = lifecycle_services["fixed_assets"]
    seed_active_asset(client)
    approved_id = commit_transfer(client, transfer_payload("FAT-APPROVE"))
    rejected_id = commit_transfer(client, transfer_payload("FAT-REJECT", to_location="PHX"))

    preview = client.post(
        f"/api/erp/fa/fixed-asset-transfers/{approved_id}/submit/preview",
        json={"actor": "fixed.assets@example.com"},
    )
    before_assets = assets_service.assets_path.read_text(encoding="utf-8")
    commit_transfer_action(client, approved_id, "submit")
    commit_transfer_action(client, approved_id, "approve")
    commit_transfer_action(client, approved_id, "post")
    commit_transfer_action(client, rejected_id, "submit")
    commit_transfer_action(
        client,
        rejected_id,
        "reject",
        {"actor": "fixed.assets@example.com", "reason": "Wrong receiving team"},
    )

    transfers = {row["transfer_number"]: row for row in transfer_rows(service)}
    assets = asset_rows(assets_service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert preview.status_code == 200
    assert before_assets != assets_service.assets_path.read_text(encoding="utf-8")
    assert transfers["FAT-APPROVE"]["status"] == "Posted"
    assert transfers["FAT-APPROVE"]["posted_by"] == "fixed.assets@example.com"
    assert transfers["FAT-REJECT"]["status"] == "Rejected"
    assert transfers["FAT-REJECT"]["rejection_reason"] == "Wrong receiving team"
    assert assets[0]["location"] == "DAL"
    assert assets[0]["department"] == "Operations"
    assert assets[0]["custodian"] == "new.owner@example.com"
    assert [operation["action"] for operation in operations[-5:]] == [
        "SUBMIT_ASSET_TRANSFER",
        "APPROVE_ASSET_TRANSFER",
        "POST_ASSET_TRANSFER",
        "SUBMIT_ASSET_TRANSFER",
        "REJECT_ASSET_TRANSFER",
    ]


def test_posted_transfer_is_immutable(lifecycle_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_active_asset(client)
    transfer_id = commit_transfer(client)
    commit_transfer_action(client, transfer_id, "submit")
    commit_transfer_action(client, transfer_id, "approve")
    commit_transfer_action(client, transfer_id, "post")

    update = client.post(
        f"/api/erp/fa/fixed-asset-transfers/{transfer_id}/preview",
        json={
            "asset_number": "FA-LIFE-100",
            "transfer_date": "2026-06-16",
            "to_location": "PHX",
            "to_department": "Ops",
            "to_custodian": "owner@example.com",
            "reason_code": "MOVE",
            "notes": "",
            "actor": "fixed.assets@example.com",
        },
    )
    void = client.post(
        f"/api/erp/fa/fixed-asset-transfers/{transfer_id}/void/preview",
        json={"actor": "fixed.assets@example.com", "reason": "reverse"},
    )

    assert "terminal_status" in error_codes(update.json())
    assert "terminal_status" in error_codes(void.json())


def test_disposal_create_preview_does_not_mutate_data(lifecycle_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: FixedAssetDisposalsService = lifecycle_services["disposals"]
    assets_service: FixedAssetsService = lifecycle_services["fixed_assets"]
    seed_active_asset(client)
    before_assets = assets_service.assets_path.read_text(encoding="utf-8")

    response = client.post("/api/erp/fa/fixed-asset-disposals/preview", json=disposal_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not service.disposals_path.exists()
    assert assets_service.assets_path.read_text(encoding="utf-8") == before_assets


def test_disposal_create_commit_requires_confirm_generation_header(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetDisposalsService = lifecycle_services["disposals"]
    seed_active_asset(client)

    response = client.post("/api/erp/fa/fixed-asset-disposals/commit", json=disposal_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert disposal_rows(service) == []


def test_disposal_create_commit_writes_csv_record_and_audit_event(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetDisposalsService = lifecycle_services["disposals"]
    seed_active_asset(client)

    disposal_id = commit_disposal(client)

    rows = disposal_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert rows[0]["fixed_asset_disposal_id"] == disposal_id
    assert rows[0]["disposal_number"] == "FAD-100"
    assert rows[0]["net_book_value_before_disposal"] == "1200.00"
    assert rows[0]["gain_loss_amount"] == "-720.00"
    assert rows[0]["status"] == "Draft"
    assert rows[0]["source_workflow"] == "Asset Disposals"
    assert rows[0]["source_operation_id"] == operations[-1]["operation_id"]
    assert operations[-1]["workflow"] == "Asset Disposals"
    assert operations[-1]["record_type"] == "fixed_asset_disposal"
    assert operations[-1]["confirm_generation"] is True


def test_disposal_validation_rejects_duplicate_invalid_and_ineligible_assets(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    assets_service: FixedAssetsService = lifecycle_services["fixed_assets"]
    seed_active_asset(client)
    draft_id = commit_asset(client, asset_payload("FA-DRAFT"))
    disposed_id = seed_active_asset(client, "FA-DISPOSED")
    retired_id = seed_active_asset(client, "FA-RETIRED")
    mark_asset_status(assets_service, disposed_id, "Disposed")
    mark_asset_status(assets_service, retired_id, "Retired")
    commit_disposal(client)

    duplicate = client.post("/api/erp/fa/fixed-asset-disposals/preview", json=disposal_payload())
    invalid = client.post(
        "/api/erp/fa/fixed-asset-disposals/preview",
        json=disposal_payload("FAD-BAD", asset_number="MISSING-ASSET"),
    )
    draft = client.post(
        "/api/erp/fa/fixed-asset-disposals/preview",
        json=disposal_payload("FAD-DRAFT", asset_id=draft_id, asset_number=""),
    )
    disposed = client.post(
        "/api/erp/fa/fixed-asset-disposals/preview",
        json=disposal_payload("FAD-DISP", asset_id=disposed_id, asset_number=""),
    )
    retired = client.post(
        "/api/erp/fa/fixed-asset-disposals/preview",
        json=disposal_payload("FAD-RET", asset_id=retired_id, asset_number=""),
    )

    assert "duplicate" in error_codes(duplicate.json())
    assert "asset_not_found" in error_codes(invalid.json())
    assert {"asset_not_active", "asset_not_capitalized"} <= error_codes(draft.json())
    assert "terminal_asset_status" in error_codes(disposed.json())
    assert "terminal_asset_status" in error_codes(retired.json())


def test_disposal_validation_rejects_invalid_amounts_and_gl_accounts(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_active_asset(client)
    commit_account(client, account_payload("1600", is_posting_account=False))

    negative_proceeds = client.post(
        "/api/erp/fa/fixed-asset-disposals/preview",
        json=disposal_payload("FAD-NEG-P", disposal_proceeds="-1.00"),
    )
    negative_costs = client.post(
        "/api/erp/fa/fixed-asset-disposals/preview",
        json=disposal_payload("FAD-NEG-C", disposal_costs="-1.00"),
    )
    invalid_account = client.post(
        "/api/erp/fa/fixed-asset-disposals/preview",
        json=disposal_payload("FAD-BAD-ACCT", asset_account_code="9999"),
    )
    nonposting = client.post(
        "/api/erp/fa/fixed-asset-disposals/preview",
        json=disposal_payload("FAD-NONPOST", asset_account_code="1600"),
    )

    assert "negative_amount" in error_codes(negative_proceeds.json())
    assert "negative_amount" in error_codes(negative_costs.json())
    assert "account_not_found" in error_codes(invalid_account.json())
    assert "account_not_posting" in error_codes(nonposting.json())


def test_disposal_gain_loss_calculates_correctly(lifecycle_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_active_asset(client)

    response = client.post(
        "/api/erp/fa/fixed-asset-disposals/preview",
        json=disposal_payload("FAD-GAIN", disposal_proceeds="1500.00", disposal_costs="50.00"),
    )

    assert response.status_code == 200
    assert response.json()["preview"]["disposal"]["gain_loss_amount"] == "250.00"


def test_disposal_posting_requires_open_period(lifecycle_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_active_asset(client)
    disposal_id = commit_disposal(
        client,
        disposal_payload("FAD-CLOSED", posting_date="2026-07-01", period_id="FP-2026-7"),
    )
    commit_disposal_action(client, disposal_id, "submit")
    commit_disposal_action(client, disposal_id, "approve")

    response = client.post(
        f"/api/erp/fa/fixed-asset-disposals/{disposal_id}/post/preview",
        json={
            "actor": "fixed.assets@example.com",
            "posting_date": "2026-07-01",
            "period_id": "FP-2026-7",
        },
    )

    assert response.status_code == 200
    assert "posting_period_not_open" in error_codes(response.json())


def test_disposal_posting_blocks_approved_unposted_depreciation(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_account(client, account_payload("1600"))
    commit_account(client, account_payload("1700"))
    commit_account(client, account_payload("6100", account_type="Expense"))
    seed_active_asset(
        client,
        asset_account_code="1600",
        accumulated_depreciation_account_code="1700",
        depreciation_expense_account_code="6100",
    )
    schedule_id = commit_schedule(client)
    response = client.post(
        f"/api/erp/fa/depreciation-schedules/{schedule_id}/submit/commit",
        json={"actor": "fixed.assets@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    response = client.post(
        f"/api/erp/fa/depreciation-schedules/{schedule_id}/approve/commit",
        json={"actor": "fixed.assets@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    disposal_id = commit_disposal(client, disposal_payload("FAD-DEPR-BLOCK"))
    commit_disposal_action(client, disposal_id, "submit")
    commit_disposal_action(client, disposal_id, "approve")

    post_preview = client.post(
        f"/api/erp/fa/fixed-asset-disposals/{disposal_id}/post/preview",
        json={
            "actor": "fixed.assets@example.com",
            "posting_date": "2026-06-20",
            "period_id": "FP-2026-6",
        },
    )

    assert "approved_depreciation_unposted" in error_codes(post_preview.json())


def test_disposal_submit_approve_reject_post_updates_status_asset_and_audit(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetDisposalsService = lifecycle_services["disposals"]
    assets_service: FixedAssetsService = lifecycle_services["fixed_assets"]
    seed_active_asset(client)
    posted_id = commit_disposal(client, disposal_payload("FAD-POST"))
    rejected_id = commit_disposal(client, disposal_payload("FAD-REJECT"))

    commit_disposal_action(client, posted_id, "submit")
    commit_disposal_action(client, posted_id, "approve")
    commit_disposal_action(
        client,
        posted_id,
        "post",
        {"actor": "fixed.assets@example.com", "posting_date": "2026-06-20", "period_id": "FP-2026-6"},
    )
    commit_disposal_action(client, rejected_id, "submit")
    commit_disposal_action(
        client,
        rejected_id,
        "reject",
        {"actor": "fixed.assets@example.com", "reason": "Need certificate"},
    )

    disposals = {row["disposal_number"]: row for row in disposal_rows(service)}
    assets = asset_rows(assets_service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert disposals["FAD-POST"]["status"] == "Posted"
    assert disposals["FAD-POST"]["net_book_value_before_disposal"] == "1200.00"
    assert disposals["FAD-POST"]["gain_loss_amount"] == "-720.00"
    assert disposals["FAD-REJECT"]["status"] == "Rejected"
    assert disposals["FAD-REJECT"]["rejection_reason"] == "Need certificate"
    assert assets[0]["status"] == "Disposed"
    assert assets[0]["accumulated_depreciation"] == "0.00"
    assert assets[0]["net_book_value"] == "0.00"
    assert assets[0]["disposed_by"] == "fixed.assets@example.com"
    assert [operation["action"] for operation in operations[-5:]] == [
        "SUBMIT_ASSET_DISPOSAL",
        "APPROVE_ASSET_DISPOSAL",
        "POST_ASSET_DISPOSAL",
        "SUBMIT_ASSET_DISPOSAL",
        "REJECT_ASSET_DISPOSAL",
    ]


def test_posted_disposal_is_immutable_and_invalid_transition_is_rejected(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_active_asset(client)
    posted_id = commit_disposal(client, disposal_payload("FAD-IMMUTABLE"))
    draft_id = commit_disposal(client, disposal_payload("FAD-DRAFT-ACTION"))
    commit_disposal_action(client, posted_id, "submit")
    commit_disposal_action(client, posted_id, "approve")
    commit_disposal_action(
        client,
        posted_id,
        "post",
        {"actor": "fixed.assets@example.com", "posting_date": "2026-06-20", "period_id": "FP-2026-6"},
    )

    update = client.post(
        f"/api/erp/fa/fixed-asset-disposals/{posted_id}/preview",
        json=disposal_payload("FAD-IMMUTABLE-EDIT"),
    )
    void = client.post(
        f"/api/erp/fa/fixed-asset-disposals/{posted_id}/void/preview",
        json={"actor": "fixed.assets@example.com", "reason": "reverse"},
    )
    invalid_transition = client.post(
        f"/api/erp/fa/fixed-asset-disposals/{draft_id}/approve/preview",
        json={"actor": "fixed.assets@example.com"},
    )

    assert "terminal_status" in error_codes(update.json())
    assert "terminal_status" in error_codes(void.json())
    assert "invalid_status_transition" in error_codes(invalid_transition.json())


def test_lifecycle_helpers_return_history_register_and_close_readiness(
    lifecycle_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    transfers_service: FixedAssetTransfersService = lifecycle_services["transfers"]
    disposals_service: FixedAssetDisposalsService = lifecycle_services["disposals"]
    seed_active_asset(client)
    transfer_id = commit_transfer(client, transfer_payload("FAT-HISTORY"))
    disposal_id = commit_disposal(client, disposal_payload("FAD-HISTORY"))
    commit_transfer_action(client, transfer_id, "submit")
    commit_transfer_action(client, transfer_id, "approve")
    commit_transfer_action(client, transfer_id, "post")
    commit_disposal_action(client, disposal_id, "submit")
    commit_disposal_action(client, disposal_id, "approve")

    transfer_history = transfers_service.fixed_asset_transfer_history("FA-LIFE-100")
    disposal_history = disposals_service.fixed_asset_disposal_history("FA-LIFE-100")
    lifecycle_history = disposals_service.fixed_asset_lifecycle_history(
        "FA-LIFE-100",
        transfers_service=transfers_service,
    )
    readiness = disposals_service.fixed_asset_close_readiness(transfers_service=transfers_service)

    assert transfer_history[0]["transfer_number"] == "FAT-HISTORY"
    assert disposal_history[0]["disposal_number"] == "FAD-HISTORY"
    assert {event["event_type"] for event in lifecycle_history} >= {"acquisition", "transfer"}
    assert readiness["ready"] is False
    assert readiness["pending_transfer_count"] == 0
    assert readiness["pending_disposal_count"] == 1

    commit_disposal_action(
        client,
        disposal_id,
        "post",
        {"actor": "fixed.assets@example.com", "posting_date": "2026-06-20", "period_id": "FP-2026-6"},
    )
    disposed_register = disposals_service.disposed_asset_register()
    assert disposed_register[0]["disposal_number"] == "FAD-HISTORY"
    assert disposed_register[0]["current_net_book_value"] == "0.00"
