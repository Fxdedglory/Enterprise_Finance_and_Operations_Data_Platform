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
from app.backend.erp_fixed_assets import FixedAssetsService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def depreciation_services(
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
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "fixed_assets_service", fixed_assets_service)
    monkeypatch.setattr(backend_main, "fixed_assets_depreciation_service", depreciation_service)
    yield {
        "accounts": accounts_service,
        "periods": fiscal_periods_service,
        "fixed_assets": fixed_assets_service,
        "depreciation": depreciation_service,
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


def asset_payload(asset_number: str = "FA-DEP-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "asset_number": asset_number,
        "asset_name": "Depreciable Robot",
        "asset_category": "Manufacturing Equipment",
        "asset_type": "Equipment",
        "description": "Automated production asset",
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
        "serial_number": "SN-DEP-100",
        "manufacturer": "Contoso",
        "model": "BOT-12",
        "asset_account_code": "1600",
        "accumulated_depreciation_account_code": "1700",
        "depreciation_expense_account_code": "6100",
        "gain_loss_account_code": "",
        "notes": "Depreciation test asset",
        "actor": "fixed.assets@example.com",
    }
    payload.update(overrides)
    return payload


def schedule_payload(schedule_number: str = "DEP-100", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "schedule_number": schedule_number,
        "asset_id": "",
        "asset_number": "FA-DEP-100",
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


def seed_accounts_and_period(client: TestClient) -> None:
    commit_account(client, account_payload("1600", account_name="Fixed Asset Cost"))
    commit_account(client, account_payload("1700", account_name="Accumulated Depreciation"))
    commit_account(
        client,
        account_payload(
            "6100",
            account_name="Depreciation Expense",
            account_type="Expense",
        ),
    )
    commit_period(client)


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


def seed_depreciable_asset(client: TestClient, asset_number: str = "FA-DEP-100", **overrides: object) -> str:
    seed_accounts_and_period(client)
    asset_id = commit_asset(client, asset_payload(asset_number, **overrides))
    capitalize_asset(client, asset_id)
    return asset_id


def commit_schedule(client: TestClient, payload: dict[str, object] | None = None) -> str:
    response = client.post(
        "/api/erp/fa/depreciation-schedules/commit",
        json=payload or schedule_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_action(client: TestClient, schedule_id: str, action: str, payload: dict[str, object] | None = None) -> None:
    response = client.post(
        f"/api/erp/fa/depreciation-schedules/{schedule_id}/{action}/commit",
        json=payload or {"actor": "fixed.assets@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def schedule_rows(service: FixedAssetsDepreciationService) -> list[dict[str, str]]:
    return read_erp_csv(service.schedules_path)


def line_rows(service: FixedAssetsDepreciationService) -> list[dict[str, str]]:
    return read_erp_csv(service.lines_path)


def asset_rows(service: FixedAssetsService) -> list[dict[str, str]]:
    return read_erp_csv(service.assets_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    errors = payload.get("validation", payload.get("detail", {})).get("errors", [])
    return {str(error["code"]) for error in errors}


def test_depreciation_schedule_generation_preview_does_not_mutate_data(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsDepreciationService = depreciation_services["depreciation"]
    seed_depreciable_asset(client)

    response = client.post("/api/erp/fa/depreciation-schedules/preview", json=schedule_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not service.schedules_path.exists()
    assert not service.lines_path.exists()
    assert read_workflow_operations(service.workflow_operations_path)[-1]["workflow"] == "Asset Register and Acquisition"


def test_depreciation_schedule_generation_commit_requires_confirm_generation_header(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsDepreciationService = depreciation_services["depreciation"]
    seed_depreciable_asset(client)

    response = client.post("/api/erp/fa/depreciation-schedules/commit", json=schedule_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert schedule_rows(service) == []
    assert line_rows(service) == []


def test_depreciation_schedule_generation_commit_writes_records_and_audit(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsDepreciationService = depreciation_services["depreciation"]
    seed_depreciable_asset(client)

    schedule_id = commit_schedule(client)

    schedules = schedule_rows(service)
    lines = line_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert schedules[0]["depreciation_schedule_id"] == schedule_id
    assert schedules[0]["status"] == "Draft"
    assert schedules[0]["scheduled_depreciation_amount"] == "1200.00"
    assert schedules[0]["remaining_depreciation_amount"] == "0.00"
    assert len(lines) == 12
    assert lines[0]["depreciation_amount"] == "100.00"
    assert lines[-1]["accumulated_depreciation_after"] == "1200.00"
    assert operations[-1]["workflow"] == "Depreciation"
    assert operations[-1]["action"] == "GENERATE_DEPRECIATION_SCHEDULE"
    assert operations[-1]["record_type"] == "depreciation_schedule"
    assert operations[-1]["confirm_generation"] is True


def test_depreciation_generation_rejects_duplicate_and_invalid_assets(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_depreciable_asset(client)
    commit_schedule(client)

    duplicate = client.post("/api/erp/fa/depreciation-schedules/preview", json=schedule_payload())
    invalid_asset = client.post(
        "/api/erp/fa/depreciation-schedules/preview",
        json=schedule_payload("DEP-101", asset_number="MISSING-ASSET"),
    )

    assert duplicate.status_code == 200
    assert "duplicate" in error_codes(duplicate.json())
    assert invalid_asset.status_code == 200
    assert "asset_not_found" in error_codes(invalid_asset.json())


def test_depreciation_generation_rejects_draft_noncapitalized_and_nondepreciable_assets(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_accounts_and_period(client)
    draft_id = commit_asset(client, asset_payload("FA-DRAFT"))
    nondepreciable_id = commit_asset(
        client,
        asset_payload(
            "FA-NONE",
            depreciation_method="None",
            useful_life_months="",
            accumulated_depreciation_account_code="1700",
            depreciation_expense_account_code="6100",
        ),
    )
    capitalize_asset(client, nondepreciable_id)

    draft_response = client.post(
        "/api/erp/fa/depreciation-schedules/preview",
        json=schedule_payload("DEP-DRAFT", asset_id=draft_id, asset_number=""),
    )
    nondepreciable_response = client.post(
        "/api/erp/fa/depreciation-schedules/preview",
        json=schedule_payload("DEP-NONE", asset_id=nondepreciable_id, asset_number=""),
    )

    assert draft_response.status_code == 200
    assert {"asset_not_active", "asset_not_capitalized"} <= error_codes(draft_response.json())
    assert nondepreciable_response.status_code == 200
    assert {"asset_not_depreciable", "unsupported_depreciation_method"} <= error_codes(nondepreciable_response.json())


def test_depreciation_generation_rejects_invalid_amounts_life_and_start_date(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsService = depreciation_services["fixed_assets"]
    seed_depreciable_asset(client, "FA-BAD")
    assets = service._read_assets_without_mutation()
    broken = {
        **assets[0],
        "useful_life_months": "0",
        "salvage_value": "1300.00",
        "depreciable_basis": "1.00",
    }
    service._write_assets([broken])

    invalid_numbers = client.post(
        "/api/erp/fa/depreciation-schedules/preview",
        json=schedule_payload("DEP-BAD", asset_id=broken["asset_id"], asset_number=""),
    )

    assert invalid_numbers.status_code == 200
    assert {"invalid_useful_life", "salvage_exceeds_cost", "basis_mismatch"} <= error_codes(invalid_numbers.json())

    service._write_assets(assets)
    before_service_date = client.post(
        "/api/erp/fa/depreciation-schedules/preview",
        json=schedule_payload("DEP-BEFORE", asset_number="FA-BAD", depreciation_start_date="2026-05-01"),
    )

    assert before_service_date.status_code == 200
    assert "before_placed_in_service" in error_codes(before_service_date.json())


def test_straight_line_monthly_and_final_rounding(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_depreciable_asset(
        client,
        "FA-ROUND",
        acquisition_cost="1000.00",
        salvage_value="0.00",
        useful_life_months="3",
    )

    response = client.post(
        "/api/erp/fa/depreciation-schedules/preview",
        json=schedule_payload("DEP-ROUND", asset_number="FA-ROUND"),
    )

    lines = response.json()["preview"]["lines"]
    assert response.status_code == 200
    assert [line["depreciation_amount"] for line in lines] == ["333.33", "333.33", "333.34"]
    assert response.json()["preview"]["schedule"]["scheduled_depreciation_amount"] == "1000.00"
    assert response.json()["preview"]["schedule"]["net_book_value_after"] == "0.00"


def test_schedule_submit_preview_does_not_mutate_and_commit_updates_status(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsDepreciationService = depreciation_services["depreciation"]
    seed_depreciable_asset(client)
    schedule_id = commit_schedule(client)
    before = service.schedules_path.read_text(encoding="utf-8")

    preview = client.post(
        f"/api/erp/fa/depreciation-schedules/{schedule_id}/submit/preview",
        json={"actor": "fixed.assets@example.com"},
    )
    assert service.schedules_path.read_text(encoding="utf-8") == before
    commit_action(client, schedule_id, "submit")

    schedules = schedule_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert preview.status_code == 200
    assert service.schedules_path.read_text(encoding="utf-8") != before
    assert preview.json()["preview"]["schedule"]["status"] == "Pending Approval"
    assert schedules[0]["status"] == "Pending Approval"
    assert schedules[0]["approval_status"] == "Pending Approval"
    assert operations[-1]["action"] == "SUBMIT_DEPRECIATION_SCHEDULE"


def test_approve_and_reject_commits_update_status_and_audit(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsDepreciationService = depreciation_services["depreciation"]
    seed_depreciable_asset(client)
    approved_id = commit_schedule(client, schedule_payload("DEP-APPROVE"))
    rejected_id = commit_schedule(client, schedule_payload("DEP-REJECT"))
    commit_action(client, approved_id, "submit")
    commit_action(client, rejected_id, "submit")

    commit_action(client, approved_id, "approve")
    commit_action(client, rejected_id, "reject", {"actor": "fixed.assets@example.com", "reason": "Needs review"})

    schedules = {row["schedule_number"]: row for row in schedule_rows(service)}
    operations = read_workflow_operations(service.workflow_operations_path)
    assert schedules["DEP-APPROVE"]["status"] == "Approved"
    assert schedules["DEP-APPROVE"]["approval_status"] == "Approved"
    assert schedules["DEP-REJECT"]["status"] == "Rejected"
    assert schedules["DEP-REJECT"]["approval_status"] == "Rejected"
    assert schedules["DEP-REJECT"]["rejection_reason"] == "Needs review"
    assert operations[-2]["action"] == "APPROVE_DEPRECIATION_SCHEDULE"
    assert operations[-1]["action"] == "REJECT_DEPRECIATION_SCHEDULE"


def test_depreciation_posting_requires_open_period(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_depreciable_asset(client)
    schedule_id = commit_schedule(client)
    commit_action(client, schedule_id, "submit")
    commit_action(client, schedule_id, "approve")

    response = client.post(
        f"/api/erp/fa/depreciation-schedules/{schedule_id}/post/preview",
        json={
            "actor": "fixed.assets@example.com",
            "posting_date": "2026-07-01",
            "period_id": "FP-2026-7",
        },
    )

    assert response.status_code == 200
    assert "posting_period_not_open" in error_codes(response.json())


def test_posting_commit_updates_schedule_lines_asset_book_value_and_audit(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    schedule_service: FixedAssetsDepreciationService = depreciation_services["depreciation"]
    asset_service: FixedAssetsService = depreciation_services["fixed_assets"]
    seed_depreciable_asset(client)
    schedule_id = commit_schedule(client)
    commit_action(client, schedule_id, "submit")
    commit_action(client, schedule_id, "approve")

    commit_action(
        client,
        schedule_id,
        "post",
        {
            "actor": "fixed.assets@example.com",
            "posting_date": "2026-06-13",
            "period_id": "FP-2026-6",
        },
    )

    schedules = schedule_rows(schedule_service)
    lines = line_rows(schedule_service)
    assets = asset_rows(asset_service)
    operations = read_workflow_operations(schedule_service.workflow_operations_path)
    assert schedules[0]["status"] == "Posted"
    assert schedules[0]["posted_depreciation_amount"] == "1200.00"
    assert all(line["status"] == "Posted" for line in lines)
    assert assets[0]["accumulated_depreciation"] == "1200.00"
    assert assets[0]["net_book_value"] == "0.00"
    assert operations[-1]["action"] == "POST_DEPRECIATION_SCHEDULE"
    assert operations[-1]["result_summary"]["posted_depreciation_amount"] == "1200.00"


def test_posted_schedule_is_immutable_and_invalid_transition_rejected(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_depreciable_asset(client)
    schedule_id = commit_schedule(client)
    commit_action(client, schedule_id, "submit")
    commit_action(client, schedule_id, "approve")
    commit_action(
        client,
        schedule_id,
        "post",
        {
            "actor": "fixed.assets@example.com",
            "posting_date": "2026-06-13",
            "period_id": "FP-2026-6",
        },
    )

    update = client.post(
        f"/api/erp/fa/depreciation-schedules/{schedule_id}/preview",
        json={"actor": "fixed.assets@example.com", "depreciation_start_date": "2026-06-01", "notes": "Nope"},
    )
    resubmit = client.post(
        f"/api/erp/fa/depreciation-schedules/{schedule_id}/submit/preview",
        json={"actor": "fixed.assets@example.com"},
    )

    assert update.status_code == 200
    assert "immutable_status" in error_codes(update.json())
    assert resubmit.status_code == 200
    assert {"invalid_status_transition", "terminal_status"} <= error_codes(resubmit.json())


def test_depreciation_helper_surfaces(
    depreciation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: FixedAssetsDepreciationService = depreciation_services["depreciation"]
    asset_id = seed_depreciable_asset(client)
    forecast = service.depreciation_forecast(asset_id, months=2)
    schedule_id = commit_schedule(client)
    commit_action(client, schedule_id, "submit")
    commit_action(client, schedule_id, "approve")
    readiness = service.fixed_asset_close_readiness()

    assert len(forecast) == 2
    assert forecast[0]["depreciation_amount"] == "100.00"
    assert readiness["ready"] is False
    assert readiness["unposted_approved_count"] == 1

    commit_action(
        client,
        schedule_id,
        "post",
        {
            "actor": "fixed.assets@example.com",
            "posting_date": "2026-06-13",
            "period_id": "FP-2026-6",
        },
    )
    posted = service.posted_depreciation_by_asset(asset_id)
    book_value = service.fixed_asset_net_book_value(asset_id)
    readiness_after = service.fixed_asset_close_readiness()

    assert posted[0]["posted_depreciation_amount"] == "1200.00"
    assert book_value is not None
    assert book_value["net_book_value"] == "0.00"
    assert readiness_after["ready"] is True
