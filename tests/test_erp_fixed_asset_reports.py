from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_depreciation import (
    DEPRECIATION_SCHEDULE_FIELDS,
    DEPRECIATION_SCHEDULE_LINE_FIELDS,
    FixedAssetsDepreciationService,
)
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_fixed_asset_lifecycle import (
    FIXED_ASSET_DISPOSAL_FIELDS,
    FIXED_ASSET_TRANSFER_FIELDS,
    FixedAssetDisposalsService,
    FixedAssetTransfersService,
)
from app.backend.erp_fixed_asset_reports import FixedAssetReportsService
from app.backend.erp_fixed_assets import FIXED_ASSET_FIELDS, FixedAssetsService
from app.backend.erp_workflow import read_workflow_operations, write_erp_csv
from app.backend.main import app


@pytest.fixture
def fixed_asset_report_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    data_root = tmp_path / "data" / "erp"
    accounts_service = ChartOfAccountsService(
        accounts_path=data_root / "chart_of_accounts.csv",
        workflow_operations_path=workflow_operations_path,
    )
    fiscal_periods_service = FiscalPeriodsService(
        periods_path=data_root / "fiscal_periods.csv",
        workflow_operations_path=workflow_operations_path,
    )
    fixed_assets_service = FixedAssetsService(
        assets_path=data_root / "fixed_assets.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    depreciation_service = FixedAssetsDepreciationService(
        schedules_path=data_root / "depreciation_schedules.csv",
        lines_path=data_root / "depreciation_schedule_lines.csv",
        fixed_assets_service=fixed_assets_service,
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    transfers_service = FixedAssetTransfersService(
        transfers_path=data_root / "fixed_asset_transfers.csv",
        fixed_assets_service=fixed_assets_service,
        workflow_operations_path=workflow_operations_path,
    )
    disposals_service = FixedAssetDisposalsService(
        disposals_path=data_root / "fixed_asset_disposals.csv",
        fixed_assets_service=fixed_assets_service,
        depreciation_service=depreciation_service,
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    reports_service = FixedAssetReportsService(
        fixed_assets_service=fixed_assets_service,
        depreciation_service=depreciation_service,
        transfers_service=transfers_service,
        disposals_service=disposals_service,
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "fixed_assets_service", fixed_assets_service)
    monkeypatch.setattr(backend_main, "fixed_assets_depreciation_service", depreciation_service)
    monkeypatch.setattr(backend_main, "fixed_asset_transfers_service", transfers_service)
    monkeypatch.setattr(backend_main, "fixed_asset_disposals_service", disposals_service)
    monkeypatch.setattr(backend_main, "fixed_asset_reports_service", reports_service)
    yield {
        "assets": fixed_assets_service,
        "depreciation": depreciation_service,
        "transfers": transfers_service,
        "disposals": disposals_service,
        "reports": reports_service,
        "operations_path": workflow_operations_path,
    }


def asset_record(asset_number: str, **overrides: object) -> dict[str, str]:
    record = {field: "" for field in FIXED_ASSET_FIELDS}
    record.update(
        {
            "asset_id": f"ASSET-{asset_number}",
            "asset_number": asset_number,
            "asset_name": f"{asset_number} Asset",
            "asset_category": "Manufacturing Equipment",
            "asset_type": "Equipment",
            "acquisition_date": "2026-01-01",
            "placed_in_service_date": "2026-01-01",
            "posting_date": "2026-01-01",
            "period_id": "FP-2026-1",
            "acquisition_cost": "1200.00",
            "salvage_value": "0.00",
            "depreciable_basis": "1200.00",
            "useful_life_months": "12",
            "depreciation_method": "Straight Line",
            "depreciation_start_date": "2026-01-01",
            "accumulated_depreciation": "0.00",
            "net_book_value": "1200.00",
            "capitalization_status": "Capitalized",
            "status": "Active",
            "location": "SEA",
            "department": "Manufacturing",
            "custodian": "asset.owner@example.com",
            "vendor_id": "V-100",
            "ap_invoice_id": "API-100",
            "po_id": "PO-100",
        }
    )
    record.update({key: str(value) for key, value in overrides.items()})
    return record


def schedule_record(asset: dict[str, str], posted_amount: str = "100.00") -> dict[str, str]:
    record = {field: "" for field in DEPRECIATION_SCHEDULE_FIELDS}
    record.update(
        {
            "depreciation_schedule_id": f"DEP-{asset['asset_number']}",
            "schedule_number": f"DEP-{asset['asset_number']}",
            "asset_id": asset["asset_id"],
            "asset_number": asset["asset_number"],
            "asset_name": asset["asset_name"],
            "depreciation_method": asset["depreciation_method"],
            "depreciation_start_date": asset["depreciation_start_date"],
            "useful_life_months": asset["useful_life_months"],
            "acquisition_cost": asset["acquisition_cost"],
            "salvage_value": asset["salvage_value"],
            "depreciable_basis": asset["depreciable_basis"],
            "prior_accumulated_depreciation": "0.00",
            "scheduled_depreciation_amount": posted_amount,
            "posted_depreciation_amount": posted_amount,
            "remaining_depreciation_amount": str(1200 - float(posted_amount)),
            "net_book_value_before": asset["net_book_value"],
            "net_book_value_after": str(1200 - float(posted_amount)),
            "status": "Posted",
            "approval_status": "Approved",
            "posting_date": "2026-02-28",
            "period_id": "FP-2026-2",
            "posted_at": "2026-02-28T00:00:00Z",
            "posted_by": "fixed.assets@example.com",
        }
    )
    return record


def schedule_line_record(asset: dict[str, str], line_number: int, amount: str = "100.00") -> dict[str, str]:
    line_date = f"2026-{line_number:02d}-01"
    record = {field: "" for field in DEPRECIATION_SCHEDULE_LINE_FIELDS}
    record.update(
        {
            "depreciation_schedule_line_id": f"DEP-{asset['asset_number']}-L{line_number:03d}",
            "depreciation_schedule_id": f"DEP-{asset['asset_number']}",
            "asset_id": asset["asset_id"],
            "asset_number": asset["asset_number"],
            "line_number": str(line_number),
            "fiscal_year": "2026",
            "period_id": f"FP-2026-{line_number}",
            "period_number": str(line_number),
            "period_name": f"FY2026 P{line_number}",
            "depreciation_date": line_date,
            "depreciation_amount": amount,
            "accumulated_depreciation_after": str(line_number * float(amount)),
            "net_book_value_after": str(1200 - line_number * float(amount)),
            "status": "Posted",
            "posted_at": "2026-02-28T00:00:00Z",
            "posted_by": "fixed.assets@example.com",
        }
    )
    return record


def transfer_record(asset: dict[str, str], **overrides: object) -> dict[str, str]:
    record = {field: "" for field in FIXED_ASSET_TRANSFER_FIELDS}
    record.update(
        {
            "fixed_asset_transfer_id": f"FAT-{asset['asset_number']}",
            "transfer_number": f"FAT-{asset['asset_number']}",
            "asset_id": asset["asset_id"],
            "asset_number": asset["asset_number"],
            "asset_name": asset["asset_name"],
            "transfer_date": "2026-03-15",
            "status": "Posted",
            "approval_status": "Approved",
            "from_location": "SEA",
            "to_location": "DAL",
            "from_department": "Manufacturing",
            "to_department": "Operations",
            "from_custodian": "asset.owner@example.com",
            "to_custodian": "new.owner@example.com",
            "posted_at": "2026-03-15T00:00:00Z",
            "posted_by": "fixed.assets@example.com",
        }
    )
    record.update({key: str(value) for key, value in overrides.items()})
    return record


def disposal_record(asset: dict[str, str], **overrides: object) -> dict[str, str]:
    record = {field: "" for field in FIXED_ASSET_DISPOSAL_FIELDS}
    record.update(
        {
            "fixed_asset_disposal_id": f"FAD-{asset['asset_number']}",
            "disposal_number": f"FAD-{asset['asset_number']}",
            "asset_id": asset["asset_id"],
            "asset_number": asset["asset_number"],
            "asset_name": asset["asset_name"],
            "disposal_date": "2026-04-15",
            "posting_date": "2026-04-15",
            "period_id": "FP-2026-4",
            "disposal_method": "Sale",
            "status": "Posted",
            "approval_status": "Approved",
            "acquisition_cost": asset["acquisition_cost"],
            "accumulated_depreciation": asset["accumulated_depreciation"],
            "net_book_value_before_disposal": "900.00",
            "disposal_proceeds": "1000.00",
            "disposal_costs": "25.00",
            "gain_loss_amount": "75.00",
            "journal_id": "",
            "buyer_or_recipient": "Buyer LLC",
            "reference_number": "SALE-1",
            "posted_at": "2026-04-15T00:00:00Z",
            "posted_by": "fixed.assets@example.com",
        }
    )
    record.update({key: str(value) for key, value in overrides.items()})
    return record


def write_assets(service: FixedAssetsService, assets: list[dict[str, str]]) -> None:
    write_erp_csv(service.assets_path, assets, FIXED_ASSET_FIELDS)


def write_schedules(service: FixedAssetsDepreciationService, schedules: list[dict[str, str]]) -> None:
    write_erp_csv(service.schedules_path, schedules, DEPRECIATION_SCHEDULE_FIELDS)


def write_schedule_lines(service: FixedAssetsDepreciationService, lines: list[dict[str, str]]) -> None:
    write_erp_csv(service.lines_path, lines, DEPRECIATION_SCHEDULE_LINE_FIELDS)


def write_transfers(service: FixedAssetTransfersService, transfers: list[dict[str, str]]) -> None:
    write_erp_csv(service.transfers_path, transfers, FIXED_ASSET_TRANSFER_FIELDS)


def write_disposals(service: FixedAssetDisposalsService, disposals: list[dict[str, str]]) -> None:
    write_erp_csv(service.disposals_path, disposals, FIXED_ASSET_DISPOSAL_FIELDS)


def get_report(path: str) -> dict[str, Any]:
    response = TestClient(app).get(path)
    assert response.status_code == 200
    return response.json()


def test_fixed_asset_report_endpoints_return_empty_results_without_mutation(
    fixed_asset_report_services: dict[str, Any],
) -> None:
    assets_service: FixedAssetsService = fixed_asset_report_services["assets"]
    depreciation_service: FixedAssetsDepreciationService = fixed_asset_report_services["depreciation"]
    transfers_service: FixedAssetTransfersService = fixed_asset_report_services["transfers"]
    disposals_service: FixedAssetDisposalsService = fixed_asset_report_services["disposals"]

    register = get_report("/api/erp/reports/fixed-asset-register")
    forecast = get_report("/api/erp/reports/depreciation-forecast")
    disposals = get_report("/api/erp/reports/fixed-asset-disposals")

    assert register["rows"] == []
    assert forecast["rows"] == []
    assert disposals["rows"] == []
    assert register["asset_count"] == 0
    assert forecast["forecast_line_count"] == 0
    assert disposals["disposal_count"] == 0
    assert not assets_service.assets_path.exists()
    assert not depreciation_service.schedules_path.exists()
    assert not depreciation_service.lines_path.exists()
    assert not transfers_service.transfers_path.exists()
    assert not disposals_service.disposals_path.exists()


def test_asset_register_includes_active_capitalized_assets_and_totals(
    fixed_asset_report_services: dict[str, Any],
) -> None:
    assets_service: FixedAssetsService = fixed_asset_report_services["assets"]
    write_assets(
        assets_service,
        [
            asset_record("FA-REP-100", acquisition_cost="1200.00", net_book_value="1200.00"),
            asset_record("FA-REP-200", acquisition_cost="800.00", net_book_value="800.00"),
        ],
    )

    report = get_report("/api/erp/reports/fixed-asset-register")

    assert [row["asset_number"] for row in report["rows"]] == ["FA-REP-100", "FA-REP-200"]
    assert report["asset_count"] == 2
    assert report["active_asset_count"] == 2
    assert report["total_acquisition_cost"] == "2000.00"
    assert report["total_net_book_value"] == "2000.00"


def test_asset_register_excludes_disposed_assets_by_default_and_includes_when_requested(
    fixed_asset_report_services: dict[str, Any],
) -> None:
    assets_service: FixedAssetsService = fixed_asset_report_services["assets"]
    disposals_service: FixedAssetDisposalsService = fixed_asset_report_services["disposals"]
    active_asset = asset_record("FA-REP-ACTIVE")
    disposed_asset = asset_record(
        "FA-REP-DISP",
        status="Disposed",
        net_book_value="0.00",
        disposed_at="2026-04-15T00:00:00Z",
        disposed_by="fixed.assets@example.com",
    )
    write_assets(assets_service, [active_asset, disposed_asset])
    write_disposals(disposals_service, [disposal_record(disposed_asset)])

    default_report = get_report("/api/erp/reports/fixed-asset-register")
    included_report = get_report("/api/erp/reports/fixed-asset-register?include_disposed=true")

    assert [row["asset_number"] for row in default_report["rows"]] == ["FA-REP-ACTIVE"]
    assert {row["asset_number"] for row in included_report["rows"]} == {"FA-REP-ACTIVE", "FA-REP-DISP"}
    assert included_report["disposed_asset_count"] == 1
    assert included_report["rows"][1]["disposal_method"] == "Sale"


def test_asset_register_reflects_posted_depreciation_and_latest_transfer(
    fixed_asset_report_services: dict[str, Any],
) -> None:
    assets_service: FixedAssetsService = fixed_asset_report_services["assets"]
    depreciation_service: FixedAssetsDepreciationService = fixed_asset_report_services["depreciation"]
    transfers_service: FixedAssetTransfersService = fixed_asset_report_services["transfers"]
    asset = asset_record(
        "FA-REP-XFER",
        location="DAL",
        department="Operations",
        custodian="new.owner@example.com",
    )
    write_assets(assets_service, [asset])
    write_schedules(depreciation_service, [schedule_record(asset, "100.00")])
    write_schedule_lines(depreciation_service, [schedule_line_record(asset, 1, "100.00")])
    write_transfers(transfers_service, [transfer_record(asset)])

    report = get_report("/api/erp/reports/fixed-asset-register")
    row = report["rows"][0]

    assert row["accumulated_depreciation"] == "100.00"
    assert row["net_book_value"] == "1100.00"
    assert row["location"] == "DAL"
    assert row["department"] == "Operations"
    assert row["custodian"] == "new.owner@example.com"
    assert row["last_transfer_date"] == "2026-03-15"
    assert report["total_accumulated_depreciation"] == "100.00"


def test_asset_register_filters_work(fixed_asset_report_services: dict[str, Any]) -> None:
    assets_service: FixedAssetsService = fixed_asset_report_services["assets"]
    write_assets(
        assets_service,
        [
            asset_record("FA-FILTER-A", asset_category="Vehicles", asset_type="Vehicle", department="Logistics", location="DAL"),
            asset_record("FA-FILTER-B", asset_category="Technology", asset_type="Software", department="IT", location="SEA"),
        ],
    )

    number_report = get_report("/api/erp/reports/fixed-asset-register?asset_number=FA-FILTER-A")
    category_report = get_report("/api/erp/reports/fixed-asset-register?asset_category=Technology")
    department_location_report = get_report(
        "/api/erp/reports/fixed-asset-register?department=Logistics&location=DAL"
    )

    assert [row["asset_number"] for row in number_report["rows"]] == ["FA-FILTER-A"]
    assert [row["asset_number"] for row in category_report["rows"]] == ["FA-FILTER-B"]
    assert [row["asset_number"] for row in department_location_report["rows"]] == ["FA-FILTER-A"]


def test_depreciation_forecast_excludes_non_depreciable_disposed_and_retired_assets(
    fixed_asset_report_services: dict[str, Any],
) -> None:
    assets_service: FixedAssetsService = fixed_asset_report_services["assets"]
    write_assets(
        assets_service,
        [
            asset_record("FA-FCST-A"),
            asset_record("FA-FCST-NONE", depreciation_method="None", useful_life_months=""),
            asset_record("FA-FCST-DISP", status="Disposed", net_book_value="0.00"),
            asset_record("FA-FCST-RET", status="Retired"),
        ],
    )

    report = get_report("/api/erp/reports/depreciation-forecast")

    assert {row["asset_number"] for row in report["rows"]} == {"FA-FCST-A"}
    assert report["asset_count"] == 1


def test_depreciation_forecast_calculates_remaining_and_amounts(
    fixed_asset_report_services: dict[str, Any],
) -> None:
    assets_service: FixedAssetsService = fixed_asset_report_services["assets"]
    depreciation_service: FixedAssetsDepreciationService = fixed_asset_report_services["depreciation"]
    asset = asset_record("FA-FCST-CALC")
    write_assets(assets_service, [asset])
    write_schedules(depreciation_service, [schedule_record(asset, "200.00")])
    write_schedule_lines(
        depreciation_service,
        [schedule_line_record(asset, 1, "100.00"), schedule_line_record(asset, 2, "100.00")],
    )

    report = get_report("/api/erp/reports/depreciation-forecast")
    first_row = report["rows"][0]

    assert report["forecast_line_count"] == 10
    assert report["asset_count"] == 1
    assert report["total_remaining_depreciable_amount"] == "1000.00"
    assert report["total_forecast_depreciation_amount"] == "1000.00"
    assert first_row["remaining_depreciable_amount"] == "1000.00"
    assert first_row["forecast_depreciation_amount"] == "100.00"
    assert first_row["projected_accumulated_depreciation"] == "300.00"
    assert first_row["forecast_date"] == "2026-03-01"


def test_depreciation_forecast_filters_and_report_gets_do_not_mutate_or_audit(
    fixed_asset_report_services: dict[str, Any],
) -> None:
    assets_service: FixedAssetsService = fixed_asset_report_services["assets"]
    depreciation_service: FixedAssetsDepreciationService = fixed_asset_report_services["depreciation"]
    operations_path: Path = fixed_asset_report_services["operations_path"]
    asset = asset_record("FA-FCST-FILTER", asset_category="Vehicles", department="Logistics", location="DAL")
    write_assets(assets_service, [asset])
    write_schedules(depreciation_service, [schedule_record(asset, "100.00")])
    write_schedule_lines(depreciation_service, [schedule_line_record(asset, 1, "100.00")])
    read_workflow_operations(operations_path)
    before_files = {
        path: path.read_text(encoding="utf-8")
        for path in [assets_service.assets_path, depreciation_service.schedules_path, depreciation_service.lines_path]
    }
    before_operations = read_workflow_operations(operations_path)

    report = get_report(
        "/api/erp/reports/depreciation-forecast"
        "?asset_number=FA-FCST-FILTER&asset_category=Vehicles&department=Logistics&location=DAL"
    )

    assert report["asset_count"] == 1
    assert report["filters_applied"]["asset_number"] == "FA-FCST-FILTER"
    assert before_files == {
        path: path.read_text(encoding="utf-8")
        for path in [assets_service.assets_path, depreciation_service.schedules_path, depreciation_service.lines_path]
    }
    assert read_workflow_operations(operations_path) == before_operations


def test_disposal_register_includes_posted_and_filters_non_posted_records(
    fixed_asset_report_services: dict[str, Any],
) -> None:
    assets_service: FixedAssetsService = fixed_asset_report_services["assets"]
    disposals_service: FixedAssetDisposalsService = fixed_asset_report_services["disposals"]
    posted_asset = asset_record("FA-DISP-POSTED", status="Disposed", net_book_value="0.00")
    draft_asset = asset_record("FA-DISP-DRAFT")
    write_assets(assets_service, [posted_asset, draft_asset])
    write_disposals(
        disposals_service,
        [
            disposal_record(posted_asset),
            disposal_record(
                draft_asset,
                fixed_asset_disposal_id="FAD-DRAFT",
                disposal_number="FAD-DRAFT",
                status="Draft",
                approval_status="Draft",
                posted_at="",
                posted_by="",
            ),
        ],
    )

    report = get_report("/api/erp/reports/fixed-asset-disposals")
    posted_report = get_report("/api/erp/reports/fixed-asset-disposals?status=Posted")
    draft_report = get_report("/api/erp/reports/fixed-asset-disposals?approval_status=Draft")

    assert report["disposal_count"] == 2
    assert report["posted_disposal_count"] == 1
    assert [row["status"] for row in posted_report["rows"]] == ["Posted"]
    assert [row["approval_status"] for row in draft_report["rows"]] == ["Draft"]


def test_disposal_register_totals_and_filters_work(
    fixed_asset_report_services: dict[str, Any],
) -> None:
    assets_service: FixedAssetsService = fixed_asset_report_services["assets"]
    disposals_service: FixedAssetDisposalsService = fixed_asset_report_services["disposals"]
    sale_asset = asset_record("FA-DISP-SALE", asset_category="Vehicles", location="DAL")
    scrap_asset = asset_record("FA-DISP-SCRAP", asset_category="Technology", location="SEA")
    write_assets(assets_service, [sale_asset, scrap_asset])
    write_disposals(
        disposals_service,
        [
            disposal_record(sale_asset, gain_loss_amount="75.00", disposal_method="Sale"),
            disposal_record(
                scrap_asset,
                fixed_asset_disposal_id="FAD-SCRAP",
                disposal_number="FAD-SCRAP",
                disposal_method="Scrap",
                disposal_date="2026-05-10",
                posting_date="2026-05-10",
                gain_loss_amount="-900.00",
            ),
        ],
    )

    report = get_report("/api/erp/reports/fixed-asset-disposals")
    sale_report = get_report(
        "/api/erp/reports/fixed-asset-disposals?disposal_method=Sale&asset_category=Vehicles&start_date=2026-04-01&end_date=2026-04-30"
    )
    location_report = get_report("/api/erp/reports/fixed-asset-disposals?location=SEA")

    assert report["total_gain_loss_amount"] == "-825.00"
    assert report["total_disposal_proceeds"] == "2000.00"
    assert [row["asset_number"] for row in sale_report["rows"]] == ["FA-DISP-SALE"]
    assert [row["asset_number"] for row in location_report["rows"]] == ["FA-DISP-SCRAP"]
