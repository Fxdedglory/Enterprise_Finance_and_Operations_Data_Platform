from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_ap_invoices import AP_INVOICE_FIELDS
from app.backend.erp_ar_invoices import AR_INVOICE_FIELDS
from app.backend.erp_cash_receipts import CASH_RECEIPT_FIELDS
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS, ChartOfAccountsService
from app.backend.erp_cycle_counts import CYCLE_COUNT_FIELDS
from app.backend.erp_depreciation import DEPRECIATION_SCHEDULE_FIELDS
from app.backend.erp_financial_close import (
    FinancialCloseService,
)
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS, FiscalPeriodsService
from app.backend.erp_fixed_asset_lifecycle import (
    FIXED_ASSET_DISPOSAL_FIELDS,
    FIXED_ASSET_TRANSFER_FIELDS,
)
from app.backend.erp_fixed_assets import FIXED_ASSET_FIELDS
from app.backend.erp_inventory_transactions import TRANSACTION_HEADER_FIELDS
from app.backend.erp_inventory_valuation import InventoryValuationService
from app.backend.erp_journal_entries import (
    JOURNAL_ENTRY_FIELDS,
    JOURNAL_ENTRY_LINE_FIELDS,
    JournalEntriesService,
)
from app.backend.erp_payment_runs import PAYMENT_RUN_FIELDS
from app.backend.erp_trial_balance import TrialBalanceService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations, write_erp_csv
from app.backend.main import app


class EmptyFixedAssetReportsService:
    def build_depreciation_forecast_report(self, filters: object | None = None) -> dict[str, Any]:
        return {
            "report": "Depreciation Forecast",
            "status": "ok",
            "rows": [],
            "row_count": 0,
            "forecast_line_count": 0,
            "asset_count": 0,
            "total_remaining_depreciable_amount": "0.00",
            "total_forecast_depreciation_amount": "0.00",
        }


@pytest.fixture
def financial_close_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    data_root = tmp_path / "data" / "erp"
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    paths = {
        "accounts": data_root / "chart_of_accounts.csv",
        "periods": data_root / "fiscal_periods.csv",
        "journals": data_root / "journal_entries.csv",
        "journal_lines": data_root / "journal_entry_lines.csv",
        "runs": data_root / "financial_close_runs.csv",
        "checks": data_root / "financial_close_check_results.csv",
        "ap_invoices": data_root / "ap_invoices.csv",
        "payment_runs": data_root / "payment_runs.csv",
        "ar_invoices": data_root / "ar_invoices.csv",
        "cash_receipts": data_root / "cash_receipts.csv",
        "inventory_transactions": data_root / "inventory_transactions.csv",
        "inventory_transaction_lines": data_root / "inventory_transaction_lines.csv",
        "items": data_root / "items.csv",
        "warehouses": data_root / "warehouses.csv",
        "cycle_counts": data_root / "cycle_counts.csv",
        "cycle_count_lines": data_root / "cycle_count_lines.csv",
        "depreciation_schedules": data_root / "depreciation_schedules.csv",
        "fixed_asset_transfers": data_root / "fixed_asset_transfers.csv",
        "fixed_asset_disposals": data_root / "fixed_asset_disposals.csv",
        "fixed_assets": data_root / "fixed_assets.csv",
    }
    fiscal_periods_service = FiscalPeriodsService(
        periods_path=paths["periods"],
        workflow_operations_path=workflow_operations_path,
    )
    accounts_service = ChartOfAccountsService(
        accounts_path=paths["accounts"],
        workflow_operations_path=workflow_operations_path,
    )
    journal_entries_service = JournalEntriesService(
        entries_path=paths["journals"],
        lines_path=paths["journal_lines"],
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    trial_balance_service = TrialBalanceService(
        accounts_path=paths["accounts"],
        periods_path=paths["periods"],
        entries_path=paths["journals"],
        lines_path=paths["journal_lines"],
    )
    inventory_valuation_service = InventoryValuationService(
        items_path=paths["items"],
        warehouses_path=paths["warehouses"],
        transactions_path=paths["inventory_transactions"],
        transaction_lines_path=paths["inventory_transaction_lines"],
        cycle_counts_path=paths["cycle_counts"],
        cycle_count_lines_path=paths["cycle_count_lines"],
    )
    financial_close_service = FinancialCloseService(
        runs_path=paths["runs"],
        check_results_path=paths["checks"],
        journal_entries_path=paths["journals"],
        ap_invoices_path=paths["ap_invoices"],
        payment_runs_path=paths["payment_runs"],
        ar_invoices_path=paths["ar_invoices"],
        cash_receipts_path=paths["cash_receipts"],
        inventory_transactions_path=paths["inventory_transactions"],
        cycle_counts_path=paths["cycle_counts"],
        depreciation_schedules_path=paths["depreciation_schedules"],
        fixed_asset_transfers_path=paths["fixed_asset_transfers"],
        fixed_asset_disposals_path=paths["fixed_asset_disposals"],
        fixed_assets_path=paths["fixed_assets"],
        fiscal_periods_service=fiscal_periods_service,
        trial_balance_service=trial_balance_service,
        inventory_valuation_service=inventory_valuation_service,
        fixed_asset_reports_service=EmptyFixedAssetReportsService(),
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "financial_close_service", financial_close_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "journal_entries_service", journal_entries_service)
    yield {
        "paths": paths,
        "operations_path": workflow_operations_path,
        "service": financial_close_service,
    }


def period_record(*, status: str = "Open") -> dict[str, str]:
    record = {field: "" for field in FISCAL_PERIOD_FIELDS}
    record.update(
        {
            "period_id": "FP-2026-1",
            "fiscal_year": "2026",
            "period_number": "1",
            "period_name": "FY2026 P1",
            "start_date": "2026-01-01",
            "end_date": "2026-01-31",
            "status": status,
            "is_adjustment_period": "false",
            "created_at": "2026-01-01T00:00:00+00:00",
            "created_by": "controller@example.com",
            "updated_at": "2026-01-01T00:00:00+00:00",
            "updated_by": "controller@example.com",
        }
    )
    return record


def account_record(account_code: str, *, account_type: str = "Asset", normal_balance: str = "Debit") -> dict[str, str]:
    record = {field: "" for field in CHART_OF_ACCOUNTS_FIELDS}
    record.update(
        {
            "account_id": f"COA-{account_code}",
            "account_code": account_code,
            "account_name": f"Account {account_code}",
            "account_type": account_type,
            "normal_balance": normal_balance,
            "is_posting_account": "true",
            "status": "Active",
        }
    )
    return record


def journal_record(journal_number: str, *, status: str = "Posted", amount: str = "100.00") -> dict[str, str]:
    record = {field: "" for field in JOURNAL_ENTRY_FIELDS}
    record.update(
        {
            "journal_id": f"JID-{journal_number}",
            "journal_number": journal_number,
            "journal_date": "2026-01-15",
            "posting_date": "2026-01-15",
            "period_id": "FP-2026-1",
            "source": "Manual",
            "description": journal_number,
            "status": status,
            "total_debit": amount,
            "total_credit": amount if status != "Unbalanced" else "0.00",
            "created_by": "controller@example.com",
            "approved_by": "approver@example.com" if status in {"Approved", "Posted"} else "",
            "posted_by": "poster@example.com" if status == "Posted" else "",
        }
    )
    return record


def journal_line(journal: dict[str, str], line_number: int, account_code: str, *, debit: str, credit: str) -> dict[str, str]:
    record = {field: "" for field in JOURNAL_ENTRY_LINE_FIELDS}
    record.update(
        {
            "journal_line_id": f"{journal['journal_id']}-L{line_number:03d}",
            "journal_id": journal["journal_id"],
            "line_number": str(line_number),
            "account_code": account_code,
            "debit": debit,
            "credit": credit,
            "department": "Finance",
            "project": "Close",
        }
    )
    return record


def balanced_lines(journal: dict[str, str], *, amount: str = "100.00") -> list[dict[str, str]]:
    return [
        journal_line(journal, 1, "1000", debit=amount, credit="0.00"),
        journal_line(journal, 2, "4000", debit="0.00", credit=amount),
    ]


def seed_period_and_accounts(paths: dict[str, Path], *, period_status: str = "Open") -> None:
    write_erp_csv(paths["periods"], [period_record(status=period_status)], FISCAL_PERIOD_FIELDS)
    write_erp_csv(
        paths["accounts"],
        [
            account_record("1000"),
            account_record("4000", account_type="Revenue", normal_balance="Credit"),
        ],
        CHART_OF_ACCOUNTS_FIELDS,
    )


def write_journal_fixture(paths: dict[str, Path], journal: dict[str, str], lines: list[dict[str, str]]) -> None:
    write_erp_csv(paths["journals"], [journal], JOURNAL_ENTRY_FIELDS)
    write_erp_csv(paths["journal_lines"], lines, JOURNAL_ENTRY_LINE_FIELDS)


def readiness_payload(close_run_number: str = "FC-2026-01") -> dict[str, str]:
    return {
        "close_run_number": close_run_number,
        "fiscal_year": "2026",
        "period_id": "FP-2026-1",
        "actor": "controller@example.com",
        "notes": "Month-end close",
    }


def get_check(payload: dict[str, Any], code: str) -> dict[str, Any]:
    return next(check for check in payload["preview"]["check_results"] if check["check_code"] == code)


def preview_readiness(client: TestClient, close_run_number: str = "FC-2026-01") -> dict[str, Any]:
    response = client.post("/api/erp/financial-close/readiness/preview", json=readiness_payload(close_run_number))
    assert response.status_code == 200
    return response.json()


def commit_readiness(client: TestClient, close_run_number: str = "FC-2026-01") -> dict[str, Any]:
    response = client.post(
        "/api/erp/financial-close/readiness/commit",
        json=readiness_payload(close_run_number),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def ap_invoice_record(
    invoice_number: str,
    *,
    status: str,
    match_status: str = "Not Required",
    amount: str = "100.00",
) -> dict[str, str]:
    record = {field: "" for field in AP_INVOICE_FIELDS}
    record.update(
        {
            "ap_invoice_id": f"APINV-{invoice_number}",
            "invoice_number": invoice_number,
            "invoice_date": "2026-01-10",
            "due_date": "2026-01-31",
            "posting_date": "2026-01-15",
            "period_id": "FP-2026-1",
            "currency": "USD",
            "total_amount": amount,
            "status": status,
            "match_status": match_status,
            "approval_status": status,
            "payment_status": "Not Scheduled",
        }
    )
    return record


def payment_run_record(status: str = "Scheduled") -> dict[str, str]:
    record = {field: "" for field in PAYMENT_RUN_FIELDS}
    record.update(
        {
            "payment_run_id": "PAYRUN-1",
            "payment_run_number": "PAY-1",
            "payment_date": "2026-01-20",
            "currency": "USD",
            "status": status,
            "total_invoice_count": "1",
            "total_payment_amount": "100.00",
        }
    )
    return record


def ar_invoice_record(invoice_number: str, *, status: str, open_amount: str = "0.00") -> dict[str, str]:
    record = {field: "" for field in AR_INVOICE_FIELDS}
    record.update(
        {
            "ar_invoice_id": f"ARINV-{invoice_number}",
            "invoice_number": invoice_number,
            "invoice_date": "2026-01-10",
            "due_date": "2026-01-31",
            "posting_date": "2026-01-15",
            "period_id": "FP-2026-1",
            "currency": "USD",
            "total_amount": "100.00",
            "open_amount": open_amount,
            "status": status,
            "approval_status": status,
            "payment_status": "Unpaid",
        }
    )
    return record


def cash_receipt_record(status: str = "Draft") -> dict[str, str]:
    record = {field: "" for field in CASH_RECEIPT_FIELDS}
    record.update(
        {
            "cash_receipt_id": "CASH-1",
            "receipt_number": "CR-1",
            "receipt_date": "2026-01-12",
            "posting_date": "2026-01-12",
            "period_id": "FP-2026-1",
            "currency": "USD",
            "receipt_amount": "25.00",
            "status": status,
        }
    )
    return record


def inventory_transaction_record(status: str = "Draft") -> dict[str, str]:
    record = {field: "" for field in TRANSACTION_HEADER_FIELDS}
    record.update(
        {
            "inventory_transaction_id": "INVTXN-1",
            "transaction_number": "INV-1",
            "transaction_date": "2026-01-11",
            "status": status,
            "total_cost": "10.00",
        }
    )
    return record


def cycle_count_record(status: str = "Approved") -> dict[str, str]:
    record = {field: "" for field in CYCLE_COUNT_FIELDS}
    record.update(
        {
            "cycle_count_id": "COUNT-1",
            "count_number": "CC-1",
            "count_date": "2026-01-12",
            "status": status,
            "total_variance_value": "5.00",
        }
    )
    return record


def depreciation_schedule_record(status: str = "Approved") -> dict[str, str]:
    record = {field: "" for field in DEPRECIATION_SCHEDULE_FIELDS}
    record.update(
        {
            "depreciation_schedule_id": "DEPSCH-1",
            "schedule_number": "DEP-1",
            "posting_date": "2026-01-20",
            "period_id": "FP-2026-1",
            "status": status,
            "approval_status": status,
            "scheduled_depreciation_amount": "100.00",
        }
    )
    return record


def fixed_asset_transfer_record(status: str = "Approved") -> dict[str, str]:
    record = {field: "" for field in FIXED_ASSET_TRANSFER_FIELDS}
    record.update(
        {
            "fixed_asset_transfer_id": "FATR-1",
            "transfer_number": "TR-1",
            "transfer_date": "2026-01-21",
            "status": status,
            "approval_status": status,
        }
    )
    return record


def fixed_asset_disposal_record(status: str = "Approved") -> dict[str, str]:
    record = {field: "" for field in FIXED_ASSET_DISPOSAL_FIELDS}
    record.update(
        {
            "fixed_asset_disposal_id": "FADISP-1",
            "disposal_number": "DISP-1",
            "posting_date": "2026-01-21",
            "period_id": "FP-2026-1",
            "status": status,
            "approval_status": status,
            "net_book_value_before_disposal": "50.00",
        }
    )
    return record


def fixed_asset_record(*, status: str = "Active", disposed_at: str = "") -> dict[str, str]:
    record = {field: "" for field in FIXED_ASSET_FIELDS}
    record.update(
        {
            "asset_id": "FA-1",
            "asset_number": "FA-1",
            "asset_name": "Asset",
            "status": status,
            "capitalization_status": "Capitalized",
            "disposed_at": disposed_at,
        }
    )
    return record


def test_close_dashboard_endpoint_returns_empty_data(financial_close_services: dict[str, Any]) -> None:
    response = TestClient(app).get("/api/erp/financial-close/dashboard")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["runs"] == []
    assert payload["latest_results"] == []


def test_readiness_preview_does_not_mutate_data(financial_close_services: dict[str, Any]) -> None:
    client = TestClient(app)
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    before = {path: path.read_text(encoding="utf-8") for path in [paths["periods"], paths["runs"], paths["checks"]]}

    payload = preview_readiness(client)

    after = {path: path.read_text(encoding="utf-8") for path in [paths["periods"], paths["runs"], paths["checks"]]}
    assert payload["status"] == "preview_ready"
    assert after == before


def test_readiness_commit_requires_confirmation_header(financial_close_services: dict[str, Any]) -> None:
    seed_period_and_accounts(financial_close_services["paths"])

    response = TestClient(app).post("/api/erp/financial-close/readiness/commit", json=readiness_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"


def test_readiness_commit_writes_run_checks_and_audit(financial_close_services: dict[str, Any]) -> None:
    client = TestClient(app)
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)

    payload = commit_readiness(client)
    runs = list(read_erp_csv(paths["runs"]))
    checks = list(read_erp_csv(paths["checks"]))
    operations = read_workflow_operations(financial_close_services["operations_path"])

    assert payload["status"] == "committed"
    assert len(runs) == 1
    assert len(checks) > 1
    assert runs[0]["readiness_status"] == "Ready"
    assert any(event["domain"] == "Financial Close" for event in operations)


def test_balanced_trial_balance_passes_gl_balance_check(financial_close_services: dict[str, Any]) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    journal = journal_record("JE-BAL")
    write_journal_fixture(paths, journal, balanced_lines(journal))

    payload = preview_readiness(TestClient(app))

    assert get_check(payload, "GL_TRIAL_BALANCE_BALANCED")["severity"] == "Pass"
    assert payload["preview"]["run"]["readiness_status"] == "Ready"


def test_unbalanced_gl_source_data_creates_blocker(financial_close_services: dict[str, Any]) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    journal = journal_record("JE-UNBAL")
    write_journal_fixture(paths, journal, [journal_line(journal, 1, "1000", debit="100.00", credit="0.00")])

    payload = preview_readiness(TestClient(app))

    assert get_check(payload, "GL_TRIAL_BALANCE_BALANCED")["severity"] == "Hard Blocker"
    assert payload["preview"]["run"]["readiness_status"] == "Blocked"


@pytest.mark.parametrize(
    ("status", "check_code"),
    [
        ("Pending Approval", "GL_PENDING_APPROVAL_JOURNALS"),
        ("Approved", "GL_APPROVED_UNPOSTED_JOURNALS"),
    ],
)
def test_unposted_gl_journals_create_blockers(
    financial_close_services: dict[str, Any],
    status: str,
    check_code: str,
) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    journal = journal_record(f"JE-{status}", status=status)
    write_journal_fixture(paths, journal, balanced_lines(journal))

    payload = preview_readiness(TestClient(app))

    assert get_check(payload, check_code)["severity"] == "Hard Blocker"


@pytest.mark.parametrize(
    ("invoice", "check_code"),
    [
        (ap_invoice_record("MATCH", status="Pending Match", match_status="Pending Match"), "AP_MATCH_BLOCKERS"),
        (ap_invoice_record("EXC", status="Match Exception", match_status="Match Exception"), "AP_MATCH_BLOCKERS"),
        (ap_invoice_record("APP", status="Approved", match_status="Matched"), "AP_APPROVED_UNPOSTED_INVOICES"),
        (ap_invoice_record("PEND", status="Pending Approval", match_status="Matched"), "AP_PENDING_APPROVAL_INVOICES"),
    ],
)
def test_ap_readiness_blockers(
    financial_close_services: dict[str, Any],
    invoice: dict[str, str],
    check_code: str,
) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    write_erp_csv(paths["ap_invoices"], [invoice], AP_INVOICE_FIELDS)

    payload = preview_readiness(TestClient(app))

    assert get_check(payload, check_code)["severity"] == "Hard Blocker"


def test_scheduled_unpaid_payment_runs_create_warning(financial_close_services: dict[str, Any]) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    write_erp_csv(paths["payment_runs"], [payment_run_record()], PAYMENT_RUN_FIELDS)

    payload = preview_readiness(TestClient(app))

    assert get_check(payload, "AP_SCHEDULED_UNPAID_PAYMENT_RUNS")["severity"] == "Warning"
    assert payload["preview"]["run"]["readiness_status"] == "Ready"


@pytest.mark.parametrize(
    ("writer", "check_code"),
    [
        (lambda paths: write_erp_csv(paths["ar_invoices"], [ar_invoice_record("APP", status="Approved")], AR_INVOICE_FIELDS), "AR_APPROVED_UNPOSTED_INVOICES"),
        (lambda paths: write_erp_csv(paths["ar_invoices"], [ar_invoice_record("PEND", status="Pending Approval")], AR_INVOICE_FIELDS), "AR_PENDING_APPROVAL_INVOICES"),
        (lambda paths: write_erp_csv(paths["cash_receipts"], [cash_receipt_record()], CASH_RECEIPT_FIELDS), "AR_DRAFT_CASH_RECEIPTS"),
    ],
)
def test_ar_readiness_blockers(
    financial_close_services: dict[str, Any],
    writer: Any,
    check_code: str,
) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    writer(paths)

    payload = preview_readiness(TestClient(app))

    assert get_check(payload, check_code)["severity"] == "Hard Blocker"


@pytest.mark.parametrize(
    ("writer", "check_code"),
    [
        (lambda paths: write_erp_csv(paths["inventory_transactions"], [inventory_transaction_record()], TRANSACTION_HEADER_FIELDS), "INV_DRAFT_TRANSACTIONS"),
        (lambda paths: write_erp_csv(paths["cycle_counts"], [cycle_count_record("Approved")], CYCLE_COUNT_FIELDS), "INV_UNPOSTED_CYCLE_COUNTS"),
        (lambda paths: write_erp_csv(paths["cycle_counts"], [cycle_count_record("Pending Review")], CYCLE_COUNT_FIELDS), "INV_UNPOSTED_CYCLE_COUNTS"),
    ],
)
def test_inventory_readiness_blockers(
    financial_close_services: dict[str, Any],
    writer: Any,
    check_code: str,
) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    writer(paths)

    payload = preview_readiness(TestClient(app))

    assert get_check(payload, check_code)["severity"] == "Hard Blocker"
    assert get_check(payload, "INV_VALUATION_CLEAN")["severity"] == "Pass"


@pytest.mark.parametrize(
    ("writer", "check_code"),
    [
        (lambda paths: write_erp_csv(paths["depreciation_schedules"], [depreciation_schedule_record()], DEPRECIATION_SCHEDULE_FIELDS), "FA_APPROVED_UNPOSTED_DEPRECIATION"),
        (lambda paths: write_erp_csv(paths["fixed_asset_transfers"], [fixed_asset_transfer_record()], FIXED_ASSET_TRANSFER_FIELDS), "FA_APPROVED_UNPOSTED_TRANSFERS"),
        (lambda paths: write_erp_csv(paths["fixed_asset_disposals"], [fixed_asset_disposal_record()], FIXED_ASSET_DISPOSAL_FIELDS), "FA_APPROVED_UNPOSTED_DISPOSALS"),
        (lambda paths: write_erp_csv(paths["fixed_assets"], [fixed_asset_record(disposed_at="2026-01-15T00:00:00+00:00")], FIXED_ASSET_FIELDS), "FA_DISPOSED_ASSET_STATUS"),
    ],
)
def test_fixed_asset_readiness_blockers(
    financial_close_services: dict[str, Any],
    writer: Any,
    check_code: str,
) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    writer(paths)

    payload = preview_readiness(TestClient(app))

    assert get_check(payload, check_code)["severity"] == "Hard Blocker"


def test_readiness_status_blocked_when_hard_blockers_exist(financial_close_services: dict[str, Any]) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    journal = journal_record("JE-PEND", status="Pending Approval")
    write_journal_fixture(paths, journal, balanced_lines(journal))

    commit_readiness(TestClient(app))

    runs = list(read_erp_csv(paths["runs"]))
    assert runs[0]["readiness_status"] == "Blocked"


def test_soft_close_preview_does_not_mutate_and_commit_updates_period(
    financial_close_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    before = paths["periods"].read_text(encoding="utf-8")

    preview = client.post("/api/erp/financial-close/soft-close/preview", json=readiness_payload("FC-SOFT"))
    assert preview.status_code == 200
    assert paths["periods"].read_text(encoding="utf-8") == before

    commit = client.post(
        "/api/erp/financial-close/soft-close/commit",
        json=readiness_payload("FC-SOFT"),
        headers={"X-Confirm-Generation": "true"},
    )

    assert commit.status_code == 200
    assert list(read_erp_csv(paths["periods"]))[0]["status"] == "Soft Closed"
    operations = read_workflow_operations(financial_close_services["operations_path"])
    assert any(event["domain"] == "Financial Close" and event["action"] == "SOFT_CLOSE_PERIOD" for event in operations)


def test_final_close_preview_does_not_mutate_and_commit_updates_period(
    financial_close_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths, period_status="Soft Closed")
    before = paths["periods"].read_text(encoding="utf-8")

    preview = client.post("/api/erp/financial-close/final-close/preview", json=readiness_payload("FC-FINAL"))
    assert preview.status_code == 200
    assert paths["periods"].read_text(encoding="utf-8") == before

    commit = client.post(
        "/api/erp/financial-close/final-close/commit",
        json=readiness_payload("FC-FINAL"),
        headers={"X-Confirm-Generation": "true"},
    )

    assert commit.status_code == 200
    assert list(read_erp_csv(paths["periods"]))[0]["status"] == "Closed"
    operations = read_workflow_operations(financial_close_services["operations_path"])
    assert any(event["domain"] == "Financial Close" and event["action"] == "FINAL_CLOSE_PERIOD" for event in operations)


def test_final_close_is_blocked_when_hard_blockers_exist(financial_close_services: dict[str, Any]) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths, period_status="Soft Closed")
    journal = journal_record("JE-APP", status="Approved")
    write_journal_fixture(paths, journal, balanced_lines(journal))

    response = TestClient(app).post("/api/erp/financial-close/final-close/preview", json=readiness_payload("FC-BLOCK"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert any(error["code"] == "hard_blockers_present" for error in payload["validation"]["errors"])


def test_closed_period_posting_guard_rejects_future_postings(financial_close_services: dict[str, Any]) -> None:
    client = TestClient(app)
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths, period_status="Soft Closed")
    response = client.post(
        "/api/erp/financial-close/final-close/commit",
        json=readiness_payload("FC-CLOSED"),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200

    journal = journal_record("JE-TO-POST", status="Approved")
    write_journal_fixture(paths, journal, balanced_lines(journal))
    post_preview = client.post(
        f"/api/erp/gl/journal-entries/{journal['journal_id']}/post/preview",
        json={"actor": "controller@example.com", "reason": ""},
    )

    assert post_preview.status_code == 200
    assert post_preview.json()["status"] == "validation_failed"
    assert "posting_period_not_open" in {error["code"] for error in post_preview.json()["validation"]["errors"]}


def test_invalid_close_status_transition_is_rejected(financial_close_services: dict[str, Any]) -> None:
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)

    response = TestClient(app).post("/api/erp/financial-close/final-close/preview", json=readiness_payload("FC-BAD"))

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert any(error["code"] == "invalid_status_transition" for error in response.json()["validation"]["errors"])


def test_financial_close_evidence_helper_returns_expected_summaries(
    financial_close_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths)
    commit_readiness(client, "FC-EVIDENCE")
    run = list(read_erp_csv(paths["runs"]))[0]

    evidence = financial_close_services["service"].financial_close_evidence_helper(run["close_run_id"])
    subledger_summary = financial_close_services["service"].subledger_close_summary_helper("2026", "FP-2026-1")

    assert evidence
    assert any(row["module"] == "General Ledger" for row in evidence)
    assert any(row["module"] == "General Ledger" for row in subledger_summary)
