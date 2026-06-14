from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS
from app.backend.erp_financial_close import FINANCIAL_CLOSE_RUN_FIELDS
from app.backend.erp_financial_statements import FinancialStatementsService
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS, JOURNAL_ENTRY_LINE_FIELDS
from app.backend.erp_workflow import write_erp_csv
from app.backend.main import app


@pytest.fixture
def financial_statement_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    data_root = tmp_path / "data" / "erp"
    paths = {
        "accounts": data_root / "chart_of_accounts.csv",
        "periods": data_root / "fiscal_periods.csv",
        "entries": data_root / "journal_entries.csv",
        "lines": data_root / "journal_entry_lines.csv",
        "close_runs": data_root / "financial_close_runs.csv",
    }
    service = FinancialStatementsService(
        accounts_path=paths["accounts"],
        periods_path=paths["periods"],
        entries_path=paths["entries"],
        lines_path=paths["lines"],
        close_runs_path=paths["close_runs"],
        mapping_path=data_root / "financial_statement_mappings.json",
    )
    monkeypatch.setattr(backend_main, "financial_statements_service", service)
    yield {
        "paths": paths,
        "mapping_path": data_root / "financial_statement_mappings.json",
        "operations_path": tmp_path / "metadata" / "workflow_operations.json",
    }


def account_record(
    account_code: str,
    *,
    account_name: str,
    account_type: str,
    normal_balance: str,
) -> dict[str, str]:
    record = {field: "" for field in CHART_OF_ACCOUNTS_FIELDS}
    record.update(
        {
            "account_id": f"COA-{account_code}",
            "account_code": account_code,
            "account_name": account_name,
            "account_type": account_type,
            "normal_balance": normal_balance,
            "is_posting_account": "true",
            "status": "Active",
            "effective_date": "2026-01-01",
            "created_at": "2026-01-01T00:00:00Z",
            "created_by": "controller@example.com",
            "updated_at": "2026-01-01T00:00:00Z",
            "updated_by": "controller@example.com",
            "source_workflow": "test fixture",
        }
    )
    return record


def period_record(
    period_id: str = "FP-2026-1",
    *,
    fiscal_year: str = "2026",
    period_number: str = "1",
    start_date: str = "2026-01-01",
    end_date: str = "2026-01-31",
    status: str = "Open",
) -> dict[str, str]:
    record = {field: "" for field in FISCAL_PERIOD_FIELDS}
    record.update(
        {
            "period_id": period_id,
            "fiscal_year": fiscal_year,
            "period_number": period_number,
            "period_name": f"FY{fiscal_year} P{period_number}",
            "start_date": start_date,
            "end_date": end_date,
            "status": status,
            "is_adjustment_period": "false",
            "created_at": "2026-01-01T00:00:00Z",
            "created_by": "controller@example.com",
            "updated_at": "2026-01-01T00:00:00Z",
            "updated_by": "controller@example.com",
            "source_workflow": "test fixture",
        }
    )
    return record


def journal_record(
    journal_number: str,
    *,
    status: str = "Posted",
    period_id: str = "FP-2026-1",
    posting_date: str = "2026-01-15",
    amount: str = "100.00",
) -> dict[str, str]:
    journal_id = f"JID-{journal_number}"
    record = {field: "" for field in JOURNAL_ENTRY_FIELDS}
    record.update(
        {
            "journal_id": journal_id,
            "journal_number": journal_number,
            "journal_date": posting_date,
            "posting_date": posting_date,
            "period_id": period_id,
            "source": "Manual",
            "description": f"Seed {journal_number}",
            "status": status,
            "total_debit": amount,
            "total_credit": amount,
            "created_at": "2026-01-05T00:00:00Z",
            "created_by": "creator@example.com",
            "updated_at": "2026-01-06T00:00:00Z",
            "updated_by": "creator@example.com",
            "source_workflow": "test fixture",
        }
    )
    if status in {"Approved", "Posted", "Voided"}:
        record.update({"approved_at": "2026-01-08T00:00:00Z", "approved_by": "approver@example.com"})
    if status == "Posted":
        record.update({"posted_at": "2026-01-09T00:00:00Z", "posted_by": "poster@example.com"})
    if status == "Voided":
        record.update({"voided_at": "2026-01-10T00:00:00Z", "voided_by": "poster@example.com"})
    return record


def line_record(
    journal: dict[str, str],
    line_number: int,
    account_code: str,
    *,
    debit: str = "0.00",
    credit: str = "0.00",
    department: str = "Ops",
    project: str = "ERP",
) -> dict[str, str]:
    record = {field: "" for field in JOURNAL_ENTRY_LINE_FIELDS}
    record.update(
        {
            "journal_line_id": f"{journal['journal_id']}-L{line_number:03d}",
            "journal_id": journal["journal_id"],
            "line_number": str(line_number),
            "account_code": account_code,
            "department": department,
            "project": project,
            "debit": debit,
            "credit": credit,
            "memo": f"{journal['journal_number']} line {line_number}",
            "created_at": journal["created_at"],
            "created_by": journal["created_by"],
            "updated_at": journal["updated_at"],
            "updated_by": journal["updated_by"],
            "source_workflow": "test fixture",
        }
    )
    return record


def close_run_record(period_id: str = "FP-2026-1", *, status: str = "Closed") -> dict[str, str]:
    record = {field: "" for field in FINANCIAL_CLOSE_RUN_FIELDS}
    record.update(
        {
            "close_run_id": "FCLOSE-1",
            "close_run_number": "FC-2026-01",
            "fiscal_year": "2026",
            "period_id": period_id,
            "period_number": "1",
            "period_name": "FY2026 P1",
            "close_type": "Final Close",
            "status": status,
            "readiness_status": "Ready",
            "hard_blocker_count": "0",
            "warning_count": "0",
            "passed_check_count": "10",
            "failed_check_count": "0",
            "generated_at": "2026-02-01T00:00:00Z",
            "generated_by": "controller@example.com",
            "source_workflow": "test fixture",
        }
    )
    return record


def default_accounts() -> list[dict[str, str]]:
    return [
        account_record("1000", account_name="Cash", account_type="Asset", normal_balance="Debit"),
        account_record("2000", account_name="Accrued Liability", account_type="Liability", normal_balance="Credit"),
        account_record("3000", account_name="Owner Equity", account_type="Equity", normal_balance="Credit"),
        account_record("4000", account_name="Service Revenue", account_type="Revenue", normal_balance="Credit"),
        account_record("5000", account_name="Operating Expense", account_type="Expense", normal_balance="Debit"),
    ]


def write_statement_sources(
    paths: dict[str, Path],
    *,
    journals: list[dict[str, str]],
    lines: list[dict[str, str]],
    accounts: list[dict[str, str]] | None = None,
    periods: list[dict[str, str]] | None = None,
    close_runs: list[dict[str, str]] | None = None,
) -> None:
    write_erp_csv(paths["accounts"], accounts or default_accounts(), CHART_OF_ACCOUNTS_FIELDS)
    write_erp_csv(paths["periods"], periods or [period_record()], FISCAL_PERIOD_FIELDS)
    write_erp_csv(paths["entries"], journals, JOURNAL_ENTRY_FIELDS)
    write_erp_csv(paths["lines"], lines, JOURNAL_ENTRY_LINE_FIELDS)
    if close_runs is not None:
        write_erp_csv(paths["close_runs"], close_runs, FINANCIAL_CLOSE_RUN_FIELDS)


def write_cash_flow_mapping(mapping_path: Path, mapping: dict[str, Any]) -> None:
    mapping_path.parent.mkdir(parents=True, exist_ok=True)
    mapping_path.write_text(json.dumps(mapping, indent=2), encoding="utf-8")


def revenue_lines(journal: dict[str, str], *, amount: str = "100.00") -> list[dict[str, str]]:
    return [
        line_record(journal, 1, "1000", debit=amount),
        line_record(journal, 2, "4000", credit=amount),
    ]


def expense_lines(journal: dict[str, str], *, amount: str = "25.00") -> list[dict[str, str]]:
    return [
        line_record(journal, 1, "5000", debit=amount),
        line_record(journal, 2, "1000", credit=amount),
    ]


def get_income_statement(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"/api/erp/reports/income-statement{query}")
    assert response.status_code == 200
    return response.json()


def get_balance_sheet(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"/api/erp/reports/balance-sheet{query}")
    assert response.status_code == 200
    return response.json()


def get_cash_flow_statement(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"/api/erp/reports/cash-flow-statement{query}")
    assert response.status_code == 200
    return response.json()


def row_by_code(payload: dict[str, Any], account_code: str) -> dict[str, Any]:
    return next(row for row in payload["rows"] if row["account_code"] == account_code)


def test_financial_statement_reports_return_empty_results_without_creating_files(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    income = get_income_statement(client)
    balance = get_balance_sheet(client)

    assert income["rows"] == []
    assert income["total_revenue"] == "0.00"
    assert income["net_income"] == "0.00"
    assert balance["rows"] == []
    assert balance["total_assets"] == "0.00"
    assert balance["is_balanced"] is True
    assert all(not path.exists() for path in financial_statement_services["paths"].values())


def test_income_statement_includes_posted_revenue_and_expense_totals(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    revenue = journal_record("JE-REV", amount="1000.00")
    expense = journal_record("JE-EXP", amount="300.00")
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[revenue, expense],
        lines=[*revenue_lines(revenue, amount="1000.00"), *expense_lines(expense, amount="300.00")],
    )

    payload = get_income_statement(client, "?period_id=FP-2026-1")

    assert row_by_code(payload, "4000")["period_amount"] == "1000.00"
    assert row_by_code(payload, "5000")["period_amount"] == "300.00"
    assert payload["total_revenue"] == "1000.00"
    assert payload["total_expense"] == "300.00"
    assert payload["net_income"] == "700.00"
    assert payload["report_basis"] == "posted_journals"


def test_income_statement_excludes_unposted_and_voided_journals_by_default(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    posted = journal_record("JE-POSTED", status="Posted", amount="100.00")
    excluded_statuses = ["Draft", "Pending Approval", "Approved", "Rejected", "Voided"]
    excluded = [
        journal_record(f"JE-{status.replace(' ', '-')}", status=status, amount="50.00")
        for status in excluded_statuses
    ]
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[posted, *excluded],
        lines=[*revenue_lines(posted), *[line for journal in excluded for line in revenue_lines(journal, amount="50.00")]],
    )

    payload = get_income_statement(client)

    assert payload["total_revenue"] == "100.00"
    assert [row["account_code"] for row in payload["rows"]] == ["4000"]


def test_income_statement_period_date_and_ytd_filters(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    january = journal_record("JE-JAN", period_id="FP-2026-1", posting_date="2026-01-20", amount="100.00")
    february = journal_record("JE-FEB", period_id="FP-2026-2", posting_date="2026-02-10", amount="250.00")
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[january, february],
        lines=[*revenue_lines(january), *revenue_lines(february, amount="250.00")],
        periods=[
            period_record("FP-2026-1"),
            period_record("FP-2026-2", period_number="2", start_date="2026-02-01", end_date="2026-02-28"),
        ],
    )

    payload = get_income_statement(client, "?fiscal_year=2026&period_id=FP-2026-2")

    revenue = row_by_code(payload, "4000")
    assert revenue["period_amount"] == "250.00"
    assert revenue["ytd_amount"] == "350.00"
    assert revenue["first_posting_date"] == "2026-01-20"
    assert revenue["last_posting_date"] == "2026-02-10"
    assert payload["filters_applied"]["period_id"] == "FP-2026-2"


def test_balance_sheet_includes_posted_assets_liabilities_equity_and_net_income(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    revenue = journal_record("JE-REV", amount="1000.00")
    expense = journal_record("JE-EXP", amount="300.00")
    equity = journal_record("JE-EQ", amount="500.00")
    liability = journal_record("JE-LIAB", amount="200.00")
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[revenue, expense, equity, liability],
        lines=[
            *revenue_lines(revenue, amount="1000.00"),
            *expense_lines(expense, amount="300.00"),
            line_record(equity, 1, "1000", debit="500.00"),
            line_record(equity, 2, "3000", credit="500.00"),
            line_record(liability, 1, "1000", debit="200.00"),
            line_record(liability, 2, "2000", credit="200.00"),
        ],
    )

    payload = get_balance_sheet(client, "?period_id=FP-2026-1")

    assert row_by_code(payload, "1000")["balance_amount"] == "1400.00"
    assert row_by_code(payload, "2000")["balance_amount"] == "200.00"
    assert row_by_code(payload, "3000")["balance_amount"] == "500.00"
    assert payload["total_assets"] == "1400.00"
    assert payload["total_liabilities"] == "200.00"
    assert payload["total_equity"] == "500.00"
    assert payload["current_period_net_income"] == "700.00"
    assert payload["liabilities_and_equity"] == "1400.00"
    assert payload["accounting_equation_difference"] == "0.00"
    assert payload["is_balanced"] is True


def test_balance_sheet_excludes_unposted_and_voided_journals_by_default(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    posted = journal_record("JE-POSTED", status="Posted", amount="100.00")
    approved = journal_record("JE-APPROVED", status="Approved", amount="50.00")
    voided = journal_record("JE-VOID", status="Voided", amount="75.00")
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[posted, approved, voided],
        lines=[
            *revenue_lines(posted),
            *revenue_lines(approved, amount="50.00"),
            *revenue_lines(voided, amount="75.00"),
        ],
    )

    payload = get_balance_sheet(client)

    assert row_by_code(payload, "1000")["balance_amount"] == "100.00"
    assert payload["current_period_net_income"] == "100.00"
    assert payload["is_balanced"] is True


def test_financial_statement_account_type_department_and_project_filters(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    ops = journal_record("JE-OPS", amount="100.00")
    sales = journal_record("JE-SALES", amount="80.00")
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[ops, sales],
        lines=[
            line_record(ops, 1, "1000", debit="100.00", department="Ops", project="ERP"),
            line_record(ops, 2, "4000", credit="100.00", department="Ops", project="ERP"),
            line_record(sales, 1, "1000", debit="80.00", department="Sales", project="CRM"),
            line_record(sales, 2, "4000", credit="80.00", department="Sales", project="CRM"),
        ],
    )

    income = get_income_statement(client, "?account_type=Revenue&department=Ops&project=ERP")
    balance = get_balance_sheet(client, "?account_type=Asset&department=Sales&project=CRM")

    assert income["total_revenue"] == "100.00"
    assert [row["account_code"] for row in income["rows"]] == ["4000"]
    assert balance["total_assets"] == "80.00"
    assert [row["account_code"] for row in balance["rows"]] == ["1000"]


def test_closed_period_report_basis_is_surfaced(financial_statement_services: dict[str, Any]) -> None:
    client = TestClient(app)
    revenue = journal_record("JE-CLOSED", amount="100.00")
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[revenue],
        lines=revenue_lines(revenue),
        periods=[period_record(status="Closed")],
        close_runs=[close_run_record(status="Closed")],
    )

    income = get_income_statement(client, "?period_id=FP-2026-1")
    balance = get_balance_sheet(client, "?period_id=FP-2026-1")

    assert income["period_status"] == "Closed"
    assert income["close_status"] == "Closed"
    assert income["close_run_number"] == "FC-2026-01"
    assert "Closed-period financials" in income["report_basis_note"]
    assert "retained earnings close is not implemented" in balance["report_basis_note"]


def test_statement_reports_are_read_only_and_do_not_append_audit(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    revenue = journal_record("JE-READONLY", amount="100.00")
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[revenue],
        lines=revenue_lines(revenue),
        close_runs=[close_run_record(status="Closed")],
    )
    before_files = {path: path.read_text(encoding="utf-8") for path in financial_statement_services["paths"].values()}

    get_income_statement(client)
    get_balance_sheet(client)

    after_files = {path: path.read_text(encoding="utf-8") for path in financial_statement_services["paths"].values()}
    assert after_files == before_files
    assert not financial_statement_services["operations_path"].exists()


def test_cash_flow_statement_returns_empty_results_without_creating_files(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    payload = get_cash_flow_statement(client)

    assert payload["rows"] == []
    assert payload["beginning_cash_balance"] == "0.00"
    assert payload["ending_cash_balance"] == "0.00"
    assert payload["net_change_in_cash"] == "0.00"
    assert payload["is_reconciled"] is True
    assert payload["mapping_status"] == "cash_accounts_missing"
    assert all(not path.exists() for path in financial_statement_services["paths"].values())
    assert not financial_statement_services["mapping_path"].exists()
    assert not financial_statement_services["operations_path"].exists()


def test_cash_flow_statement_handles_missing_cash_account_mapping_cleanly(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    accounts = [
        account_record("1100", account_name="Operating Asset", account_type="Asset", normal_balance="Debit"),
        account_record("4000", account_name="Service Revenue", account_type="Revenue", normal_balance="Credit"),
    ]
    write_statement_sources(financial_statement_services["paths"], accounts=accounts, journals=[], lines=[])

    payload = get_cash_flow_statement(client, "?period_id=FP-2026-1")

    assert payload["rows"] == []
    assert payload["mapping_status"] == "cash_accounts_missing"
    assert "No cash accounts were identified" in payload["mapping_message"]


def test_cash_flow_statement_uses_posted_journals_and_excludes_nonposted_statuses(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    posted = journal_record("JE-CF-POSTED", status="Posted", amount="100.00")
    excluded_statuses = ["Draft", "Pending Approval", "Approved", "Rejected", "Voided"]
    excluded = [
        journal_record(f"JE-CF-{status.replace(' ', '-')}", status=status, amount="50.00")
        for status in excluded_statuses
    ]
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[posted, *excluded],
        lines=[
            *revenue_lines(posted, amount="100.00"),
            *[line for journal in excluded for line in revenue_lines(journal, amount="50.00")],
        ],
    )

    payload = get_cash_flow_statement(client, "?period_id=FP-2026-1")

    assert payload["operating_cash_flow"] == "100.00"
    assert payload["net_change_in_cash"] == "100.00"
    assert payload["row_count"] == 1
    assert payload["report_basis"] == "posted_journals"
    assert payload["rows"][0]["journal_number"] == "JE-CF-POSTED"


def test_cash_flow_statement_cash_debit_credit_beginning_ending_and_reconcile(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    beginning = journal_record(
        "JE-CF-BEGIN",
        period_id="FP-2025-12",
        posting_date="2025-12-31",
        amount="500.00",
    )
    revenue = journal_record("JE-CF-REV", posting_date="2026-01-10", amount="100.00")
    expense = journal_record("JE-CF-EXP", posting_date="2026-01-20", amount="40.00")
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[beginning, revenue, expense],
        lines=[
            line_record(beginning, 1, "1000", debit="500.00"),
            line_record(beginning, 2, "3000", credit="500.00"),
            *revenue_lines(revenue, amount="100.00"),
            *expense_lines(expense, amount="40.00"),
        ],
    )

    payload = get_cash_flow_statement(client, "?period_id=FP-2026-1")

    assert payload["beginning_cash_balance"] == "500.00"
    assert payload["operating_cash_flow"] == "60.00"
    assert payload["net_change_in_cash"] == "60.00"
    assert payload["ending_cash_balance"] == "560.00"
    assert payload["calculated_ending_cash_balance"] == "560.00"
    assert payload["cash_reconciliation_difference"] == "0.00"
    assert payload["is_reconciled"] is True
    assert sorted(row["net_cash_flow"] for row in payload["rows"]) == ["-40.00", "100.00"]


def test_cash_flow_statement_classifies_mapped_investing_and_default_financing_activity(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    accounts = [
        *default_accounts(),
        account_record("1500", account_name="Manufacturing Equipment", account_type="Asset", normal_balance="Debit"),
        account_record("2100", account_name="Long Term Debt", account_type="Liability", normal_balance="Credit"),
    ]
    equipment = journal_record("JE-CF-EQUIP", amount="200.00")
    financing = journal_record("JE-CF-FIN", amount="300.00")
    write_statement_sources(
        financial_statement_services["paths"],
        accounts=accounts,
        journals=[equipment, financing],
        lines=[
            line_record(equipment, 1, "1500", debit="200.00"),
            line_record(equipment, 2, "1000", credit="200.00"),
            line_record(financing, 1, "1000", debit="300.00"),
            line_record(financing, 2, "2100", credit="300.00"),
        ],
    )
    write_cash_flow_mapping(
        financial_statement_services["mapping_path"],
        {
            "cash_account_codes": ["1000"],
            "cash_account_patterns": [],
            "operating_account_types": ["Revenue", "Expense"],
            "investing_account_codes": ["1500"],
            "investing_account_patterns": [],
            "financing_account_codes": [],
            "financing_account_patterns": [],
            "non_cash_adjustment_account_codes": [],
            "non_cash_adjustment_account_patterns": [],
        },
    )

    payload = get_cash_flow_statement(client, "?period_id=FP-2026-1")

    assert payload["investing_cash_flow"] == "-200.00"
    assert payload["financing_cash_flow"] == "300.00"
    assert payload["rows"][0]["classification_basis"] == "investing_mapping"
    assert any(row["section"] == "Financing Activities" for row in payload["rows"])


def test_cash_flow_statement_surfaces_unclassified_activity_with_note(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    accounts = [
        *default_accounts(),
        account_record("9000", account_name="Statistical Offset", account_type="Statistical", normal_balance="Credit"),
    ]
    journal = journal_record("JE-CF-UNKNOWN", amount="75.00")
    write_statement_sources(
        financial_statement_services["paths"],
        accounts=accounts,
        journals=[journal],
        lines=[
            line_record(journal, 1, "1000", debit="75.00"),
            line_record(journal, 2, "9000", credit="75.00"),
        ],
    )

    payload = get_cash_flow_statement(client, "?period_id=FP-2026-1")

    assert payload["unclassified_cash_flow"] == "75.00"
    assert payload["rows"][0]["section"] == "Unclassified Cash Activity"
    assert "not mapped" in payload["rows"][0]["classification_note"]


def test_cash_flow_statement_internal_cash_transfer_does_not_inflate_cash_flow(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    accounts = [
        *default_accounts(),
        account_record("1010", account_name="Bank Savings Cash", account_type="Asset", normal_balance="Debit"),
    ]
    transfer = journal_record("JE-CF-TRANSFER", amount="100.00")
    write_statement_sources(
        financial_statement_services["paths"],
        accounts=accounts,
        journals=[transfer],
        lines=[
            line_record(transfer, 1, "1010", debit="100.00"),
            line_record(transfer, 2, "1000", credit="100.00"),
        ],
    )

    payload = get_cash_flow_statement(client, "?period_id=FP-2026-1")

    assert payload["operating_cash_flow"] == "0.00"
    assert payload["investing_cash_flow"] == "0.00"
    assert payload["financing_cash_flow"] == "0.00"
    assert payload["net_change_in_cash"] == "0.00"
    assert payload["is_reconciled"] is True
    assert {row["activity_type"] for row in payload["rows"]} == {"Internal Cash Transfer"}
    assert {row["net_cash_flow"] for row in payload["rows"]} == {"0.00"}


def test_cash_flow_statement_filters_close_basis_read_only_and_no_audit(
    financial_statement_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    matching = journal_record("JE-CF-MATCH", posting_date="2026-01-15", amount="125.00")
    outside_date = journal_record("JE-CF-OUTSIDE", posting_date="2026-01-25", amount="90.00")
    outside_dimension = journal_record("JE-CF-DIM", posting_date="2026-01-16", amount="70.00")
    write_statement_sources(
        financial_statement_services["paths"],
        journals=[matching, outside_date, outside_dimension],
        lines=[
            line_record(matching, 1, "1000", debit="125.00", department="Ops", project="ERP"),
            line_record(matching, 2, "4000", credit="125.00", department="Ops", project="ERP"),
            line_record(outside_date, 1, "1000", debit="90.00", department="Ops", project="ERP"),
            line_record(outside_date, 2, "4000", credit="90.00", department="Ops", project="ERP"),
            line_record(outside_dimension, 1, "1000", debit="70.00", department="Sales", project="CRM"),
            line_record(outside_dimension, 2, "4000", credit="70.00", department="Sales", project="CRM"),
        ],
        periods=[period_record(status="Closed")],
        close_runs=[close_run_record(status="Closed")],
    )
    before_files = {path: path.read_text(encoding="utf-8") for path in financial_statement_services["paths"].values()}

    payload = get_cash_flow_statement(
        client,
        "?fiscal_year=2026&period_id=FP-2026-1&start_date=2026-01-10&end_date=2026-01-20"
        "&department=Ops&project=ERP&cash_account_code=1000",
    )

    after_files = {path: path.read_text(encoding="utf-8") for path in financial_statement_services["paths"].values()}
    assert payload["operating_cash_flow"] == "125.00"
    assert payload["row_count"] == 1
    assert payload["period_status"] == "Closed"
    assert payload["close_status"] == "Closed"
    assert "Closed-period financials" in payload["report_basis_note"]
    assert payload["filters_applied"]["cash_account_code"] == "1000"
    assert after_files == before_files
    assert not financial_statement_services["mapping_path"].exists()
    assert not financial_statement_services["operations_path"].exists()
