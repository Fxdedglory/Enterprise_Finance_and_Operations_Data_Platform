"""Financial statement read-only reporting services."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS
from app.backend.erp_financial_close import FINANCIAL_CLOSE_RUN_FIELDS
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS, JOURNAL_ENTRY_LINE_FIELDS
from app.backend.erp_workflow import ERP_DATA_ROOT, normalize_timestamp, read_erp_csv

ZERO = Decimal("0.00")
INCOME_SECTIONS = {"Revenue", "Cost of Goods Sold", "Expense"}
BALANCE_SECTIONS = {"Assets", "Liabilities", "Equity"}


@dataclass(frozen=True)
class FinancialStatementFilters:
    fiscal_year: str = ""
    period_id: str = ""
    start_date: str = ""
    end_date: str = ""
    as_of_date: str = ""
    department: str = ""
    project: str = ""
    account_code: str = ""
    account_type: str = ""
    include_zero_activity: bool = False
    include_unposted: bool = False


class FinancialStatementsService:
    def __init__(
        self,
        *,
        accounts_path: Path = ERP_DATA_ROOT / "chart_of_accounts.csv",
        periods_path: Path = ERP_DATA_ROOT / "fiscal_periods.csv",
        entries_path: Path = ERP_DATA_ROOT / "journal_entries.csv",
        lines_path: Path = ERP_DATA_ROOT / "journal_entry_lines.csv",
        close_runs_path: Path = ERP_DATA_ROOT / "financial_close_runs.csv",
    ) -> None:
        self.accounts_path = accounts_path
        self.periods_path = periods_path
        self.entries_path = entries_path
        self.lines_path = lines_path
        self.close_runs_path = close_runs_path

    def build_income_statement_report(self, filters: FinancialStatementFilters | None = None) -> dict[str, Any]:
        active_filters = filters or FinancialStatementFilters()
        self._validate_filters(active_filters)

        accounts = self._read_accounts()
        periods = self._read_periods()
        journals = self._read_journals()
        lines = self._read_lines()
        accounts_by_code = {account["account_code"].lower(): account for account in accounts}
        periods_by_id = {period["period_id"]: period for period in periods}
        journals_by_id = {journal["journal_id"]: journal for journal in journals}
        period_context = self._period_context(active_filters, periods)
        period_start, period_end = self._income_period_window(active_filters, period_context)
        ytd_start, ytd_end = self._ytd_window(active_filters, period_context, periods, period_end)

        grouped: dict[str, dict[str, Any]] = {}
        for line in lines:
            account = accounts_by_code.get(line["account_code"].lower())
            if not account or not self._line_matches_filters(line, account, active_filters):
                continue
            section = self._income_section(account)
            if section not in INCOME_SECTIONS:
                continue
            journal = journals_by_id.get(line["journal_id"])
            if not journal or not self._journal_status_allowed(journal, active_filters):
                continue

            period_match = self._journal_matches_income_period(
                journal,
                periods_by_id,
                active_filters,
                period_start,
                period_end,
            )
            ytd_match = self._journal_matches_ytd(
                journal,
                periods_by_id,
                active_filters,
                ytd_start,
                ytd_end,
                period_context["fiscal_year"],
            )
            if not period_match and not ytd_match:
                continue

            row = grouped.setdefault(line["account_code"], self._empty_income_row(account, section))
            debit = self._parse_money(line["debit"])
            credit = self._parse_money(line["credit"])
            posting_date = journal.get("posting_date", "")
            if period_match:
                row["period_debit_value"] += debit
                row["period_credit_value"] += credit
                row["activity_count"] += 1
                if posting_date:
                    row["posting_dates"].append(posting_date)
            if ytd_match:
                row["ytd_debit_value"] += debit
                row["ytd_credit_value"] += credit
                if posting_date and posting_date not in row["posting_dates"]:
                    row["posting_dates"].append(posting_date)

        if active_filters.include_zero_activity:
            for account in accounts:
                section = self._income_section(account)
                if section in INCOME_SECTIONS and self._account_matches_filters(account, active_filters):
                    grouped.setdefault(account["account_code"], self._empty_income_row(account, section))

        rows = [self._finalize_income_row(row) for row in grouped.values()]
        rows = [row for row in rows if active_filters.include_zero_activity or row["activity_count"] or self._parse_money(row["ytd_amount"]) != ZERO]
        rows.sort(key=lambda row: (self._income_section_sort(row["statement_section"]), row["account_code"]))
        totals = self._income_totals(rows)
        period_metadata = self._period_metadata(period_context, active_filters)
        return {
            "report": "Income Statement",
            "status": "ok",
            "rows": rows,
            **totals,
            "generated_at": normalize_timestamp(),
            "fiscal_year": period_context["fiscal_year"],
            "period_id": active_filters.period_id,
            "period_status": period_metadata["period_status"],
            "close_status": period_metadata["close_status"],
            "close_run_number": period_metadata["close_run_number"],
            "filters_applied": self._filters_applied(active_filters),
            "report_basis": "posted_journals" if not active_filters.include_unposted else "posted_and_unposted_journals",
            "report_basis_note": self._report_basis_note(period_metadata["period_status"], active_filters.include_unposted),
            "account_type_mapping": self._account_type_mapping(),
        }

    def build_balance_sheet_report(self, filters: FinancialStatementFilters | None = None) -> dict[str, Any]:
        active_filters = filters or FinancialStatementFilters()
        self._validate_filters(active_filters)

        accounts = self._read_accounts()
        periods = self._read_periods()
        journals = self._read_journals()
        lines = self._read_lines()
        accounts_by_code = {account["account_code"].lower(): account for account in accounts}
        periods_by_id = {period["period_id"]: period for period in periods}
        journals_by_id = {journal["journal_id"]: journal for journal in journals}
        period_context = self._period_context(active_filters, periods)
        as_of_date = self._balance_cutoff_date(active_filters, period_context, periods, journals)

        grouped: dict[str, dict[str, Any]] = {}
        income_debit = ZERO
        income_credit = ZERO
        income_activity = 0

        for line in lines:
            account = accounts_by_code.get(line["account_code"].lower())
            if not account or not self._line_matches_filters(line, account, active_filters):
                continue
            journal = journals_by_id.get(line["journal_id"])
            if not journal or not self._journal_status_allowed(journal, active_filters):
                continue
            if not self._journal_matches_balance_cutoff(journal, periods_by_id, active_filters, as_of_date):
                continue

            debit = self._parse_money(line["debit"])
            credit = self._parse_money(line["credit"])
            balance_section = self._balance_section(account)
            if balance_section in BALANCE_SECTIONS:
                row = grouped.setdefault(line["account_code"], self._empty_balance_row(account, balance_section))
                row["debit_value"] += debit
                row["credit_value"] += credit
                row["activity_count"] += 1
                posting_date = journal.get("posting_date", "")
                if posting_date:
                    row["posting_dates"].append(posting_date)
                continue

            income_section = self._income_section(account)
            if income_section in INCOME_SECTIONS:
                income_debit += debit
                income_credit += credit
                income_activity += 1

        if active_filters.include_zero_activity:
            for account in accounts:
                section = self._balance_section(account)
                if section in BALANCE_SECTIONS and self._account_matches_filters(account, active_filters):
                    grouped.setdefault(account["account_code"], self._empty_balance_row(account, section))

        rows = [self._finalize_balance_row(row) for row in grouped.values()]
        rows = [row for row in rows if active_filters.include_zero_activity or row["activity_count"] or self._parse_money(row["balance_amount"]) != ZERO]
        rows.sort(key=lambda row: (self._balance_section_sort(row["statement_section"]), row["account_code"]))
        current_period_net_income = self._income_amount(income_debit, income_credit, "Revenue")
        totals = self._balance_totals(rows, current_period_net_income)
        period_metadata = self._period_metadata(period_context, active_filters)
        return {
            "report": "Balance Sheet",
            "status": "ok",
            "rows": rows,
            **totals,
            "current_period_net_income": self._format_money(current_period_net_income),
            "income_activity_count": income_activity,
            "generated_at": normalize_timestamp(),
            "as_of_date": as_of_date.isoformat() if as_of_date else "",
            "fiscal_year": period_context["fiscal_year"],
            "period_id": active_filters.period_id,
            "period_status": period_metadata["period_status"],
            "close_status": period_metadata["close_status"],
            "close_run_number": period_metadata["close_run_number"],
            "filters_applied": self._filters_applied(active_filters),
            "report_basis": "posted_journals" if not active_filters.include_unposted else "posted_and_unposted_journals",
            "report_basis_note": self._balance_report_basis_note(period_metadata["period_status"], active_filters.include_unposted),
            "account_type_mapping": self._account_type_mapping(),
        }

    def _empty_income_row(self, account: dict[str, str], section: str) -> dict[str, Any]:
        return {
            "account_code": account["account_code"],
            "account_name": account["account_name"],
            "account_type": account["account_type"],
            "statement_section": section,
            "period_debit_value": ZERO,
            "period_credit_value": ZERO,
            "ytd_debit_value": ZERO,
            "ytd_credit_value": ZERO,
            "activity_count": 0,
            "posting_dates": [],
        }

    def _empty_balance_row(self, account: dict[str, str], section: str) -> dict[str, Any]:
        return {
            "account_code": account["account_code"],
            "account_name": account["account_name"],
            "account_type": account["account_type"],
            "statement_section": section,
            "normal_balance": account["normal_balance"],
            "debit_value": ZERO,
            "credit_value": ZERO,
            "activity_count": 0,
            "posting_dates": [],
        }

    def _finalize_income_row(self, row: dict[str, Any]) -> dict[str, Any]:
        period_debit: Decimal = row["period_debit_value"]
        period_credit: Decimal = row["period_credit_value"]
        ytd_debit: Decimal = row["ytd_debit_value"]
        ytd_credit: Decimal = row["ytd_credit_value"]
        posting_dates = sorted(row["posting_dates"])
        return {
            "account_code": row["account_code"],
            "account_name": row["account_name"],
            "account_type": row["account_type"],
            "statement_section": row["statement_section"],
            "period_debit": self._format_money(period_debit),
            "period_credit": self._format_money(period_credit),
            "period_amount": self._format_money(self._income_amount(period_debit, period_credit, row["statement_section"])),
            "ytd_debit": self._format_money(ytd_debit),
            "ytd_credit": self._format_money(ytd_credit),
            "ytd_amount": self._format_money(self._income_amount(ytd_debit, ytd_credit, row["statement_section"])),
            "activity_count": row["activity_count"],
            "first_posting_date": posting_dates[0] if posting_dates else "",
            "last_posting_date": posting_dates[-1] if posting_dates else "",
        }

    def _finalize_balance_row(self, row: dict[str, Any]) -> dict[str, Any]:
        debit: Decimal = row["debit_value"]
        credit: Decimal = row["credit_value"]
        balance_amount = self._balance_amount(debit, credit, row["statement_section"])
        posting_dates = sorted(row["posting_dates"])
        return {
            "account_code": row["account_code"],
            "account_name": row["account_name"],
            "account_type": row["account_type"],
            "statement_section": row["statement_section"],
            "debit_balance": self._format_money(debit if debit >= credit else ZERO),
            "credit_balance": self._format_money(credit if credit >= debit else ZERO),
            "balance_amount": self._format_money(balance_amount),
            "normal_balance": row["normal_balance"],
            "activity_count": row["activity_count"],
            "first_posting_date": posting_dates[0] if posting_dates else "",
            "last_posting_date": posting_dates[-1] if posting_dates else "",
        }

    def _income_totals(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        total_revenue = sum(
            (self._parse_money(row["period_amount"]) for row in rows if row["statement_section"] == "Revenue"),
            ZERO,
        )
        cogs = sum(
            (self._parse_money(row["period_amount"]) for row in rows if row["statement_section"] == "Cost of Goods Sold"),
            ZERO,
        )
        total_expense = sum(
            (
                self._parse_money(row["period_amount"])
                for row in rows
                if row["statement_section"] in {"Expense", "Cost of Goods Sold"}
            ),
            ZERO,
        )
        gross_profit_available = cogs != ZERO
        gross_profit = total_revenue - cogs if gross_profit_available else ZERO
        net_income = total_revenue - total_expense
        return {
            "total_revenue": self._format_money(total_revenue),
            "total_expense": self._format_money(total_expense),
            "gross_profit": self._format_money(gross_profit),
            "gross_profit_available": gross_profit_available,
            "gross_profit_note": "" if gross_profit_available else "not_available_without_cost_of_goods_sold_classification",
            "operating_income": self._format_money(ZERO),
            "operating_income_available": False,
            "operating_income_note": "not_available_without_operating_classification",
            "net_income": self._format_money(net_income),
            "row_count": len(rows),
        }

    def _balance_totals(self, rows: list[dict[str, Any]], current_period_net_income: Decimal) -> dict[str, Any]:
        total_assets = sum(
            (self._parse_money(row["balance_amount"]) for row in rows if row["statement_section"] == "Assets"),
            ZERO,
        )
        total_liabilities = sum(
            (self._parse_money(row["balance_amount"]) for row in rows if row["statement_section"] == "Liabilities"),
            ZERO,
        )
        total_equity = sum(
            (self._parse_money(row["balance_amount"]) for row in rows if row["statement_section"] == "Equity"),
            ZERO,
        )
        liabilities_and_equity = total_liabilities + total_equity + current_period_net_income
        difference = total_assets - liabilities_and_equity
        return {
            "total_assets": self._format_money(total_assets),
            "total_liabilities": self._format_money(total_liabilities),
            "total_equity": self._format_money(total_equity),
            "liabilities_and_equity": self._format_money(liabilities_and_equity),
            "accounting_equation_difference": self._format_money(difference),
            "is_balanced": difference == ZERO,
            "row_count": len(rows),
        }

    def _income_amount(self, debit: Decimal, credit: Decimal, section: str) -> Decimal:
        if section == "Revenue":
            return credit - debit
        return debit - credit

    def _balance_amount(self, debit: Decimal, credit: Decimal, section: str) -> Decimal:
        if section == "Assets":
            return debit - credit
        return credit - debit

    def _journal_matches_income_period(
        self,
        journal: dict[str, str],
        periods_by_id: dict[str, dict[str, str]],
        filters: FinancialStatementFilters,
        start_date: date | None,
        end_date: date | None,
    ) -> bool:
        if filters.period_id and journal["period_id"].lower() != filters.period_id.lower():
            return False
        if filters.fiscal_year:
            period = periods_by_id.get(journal["period_id"])
            if not period or period["fiscal_year"] != filters.fiscal_year:
                return False
        return self._posting_date_in_range(journal, start_date, end_date)

    def _journal_matches_ytd(
        self,
        journal: dict[str, str],
        periods_by_id: dict[str, dict[str, str]],
        filters: FinancialStatementFilters,
        start_date: date | None,
        end_date: date | None,
        fiscal_year: str,
    ) -> bool:
        period = periods_by_id.get(journal["period_id"])
        if fiscal_year and (not period or period["fiscal_year"] != fiscal_year):
            return False
        return self._posting_date_in_range(journal, start_date, end_date)

    def _journal_matches_balance_cutoff(
        self,
        journal: dict[str, str],
        periods_by_id: dict[str, dict[str, str]],
        filters: FinancialStatementFilters,
        as_of_date: date | None,
    ) -> bool:
        if filters.start_date:
            start_date = self._parse_date(filters.start_date)
            if not self._posting_date_in_range(journal, start_date, None):
                return False
        return self._posting_date_in_range(journal, None, as_of_date)

    def _posting_date_in_range(self, journal: dict[str, str], start_date: date | None, end_date: date | None) -> bool:
        posting_date = self._parse_date(journal.get("posting_date", ""))
        if start_date and (posting_date is None or posting_date < start_date):
            return False
        if end_date and (posting_date is None or posting_date > end_date):
            return False
        return True

    def _journal_status_allowed(self, journal: dict[str, str], filters: FinancialStatementFilters) -> bool:
        status = journal.get("status", "")
        if status == "Voided":
            return False
        if filters.include_unposted:
            return status in {"Draft", "Pending Approval", "Approved", "Rejected", "Posted"}
        return status == "Posted"

    def _line_matches_filters(
        self,
        line: dict[str, str],
        account: dict[str, str],
        filters: FinancialStatementFilters,
    ) -> bool:
        if filters.account_code and line["account_code"].lower() != filters.account_code.lower():
            return False
        if filters.account_type and self._normalize_account_type(account["account_type"]) != self._normalize_account_type(filters.account_type):
            return False
        if filters.department and line["department"].lower() != filters.department.lower():
            return False
        if filters.project and line["project"].lower() != filters.project.lower():
            return False
        return True

    def _account_matches_filters(self, account: dict[str, str], filters: FinancialStatementFilters) -> bool:
        if filters.account_code and account["account_code"].lower() != filters.account_code.lower():
            return False
        if filters.account_type and self._normalize_account_type(account["account_type"]) != self._normalize_account_type(filters.account_type):
            return False
        return True

    def _period_context(self, filters: FinancialStatementFilters, periods: list[dict[str, str]]) -> dict[str, Any]:
        period = next((item for item in periods if item["period_id"].lower() == filters.period_id.lower()), None) if filters.period_id else None
        fiscal_year = filters.fiscal_year or period.get("fiscal_year", "") if period else filters.fiscal_year
        return {"period": period, "fiscal_year": fiscal_year}

    def _income_period_window(
        self,
        filters: FinancialStatementFilters,
        period_context: dict[str, Any],
    ) -> tuple[date | None, date | None]:
        period = period_context["period"]
        start = self._parse_date(filters.start_date)
        end = self._parse_date(filters.end_date)
        if period and not start:
            start = self._parse_date(period["start_date"])
        if period and not end:
            end = self._parse_date(period["end_date"])
        if not end:
            end = self._parse_date(filters.as_of_date)
        return start, end

    def _ytd_window(
        self,
        filters: FinancialStatementFilters,
        period_context: dict[str, Any],
        periods: list[dict[str, str]],
        period_end: date | None,
    ) -> tuple[date | None, date | None]:
        fiscal_year = period_context["fiscal_year"]
        fiscal_periods = [period for period in periods if fiscal_year and period["fiscal_year"] == fiscal_year]
        start_dates = [self._parse_date(period["start_date"]) for period in fiscal_periods]
        start_dates = [item for item in start_dates if item is not None]
        start = min(start_dates) if start_dates else self._calendar_year_start(fiscal_year)
        end = self._parse_date(filters.end_date) or self._parse_date(filters.as_of_date) or period_end
        return start, end

    def _balance_cutoff_date(
        self,
        filters: FinancialStatementFilters,
        period_context: dict[str, Any],
        periods: list[dict[str, str]],
        journals: list[dict[str, str]],
    ) -> date | None:
        if filters.as_of_date:
            return self._parse_date(filters.as_of_date)
        if filters.end_date:
            return self._parse_date(filters.end_date)
        period = period_context["period"]
        if period:
            return self._parse_date(period["end_date"])
        fiscal_year = period_context["fiscal_year"]
        fiscal_period_ends = [
            self._parse_date(period["end_date"])
            for period in periods
            if fiscal_year and period["fiscal_year"] == fiscal_year
        ]
        fiscal_period_ends = [item for item in fiscal_period_ends if item is not None]
        if fiscal_period_ends:
            return max(fiscal_period_ends)
        posting_dates = [self._parse_date(journal["posting_date"]) for journal in journals if self._journal_status_allowed(journal, filters)]
        posting_dates = [item for item in posting_dates if item is not None]
        return max(posting_dates) if posting_dates else None

    def _period_metadata(self, period_context: dict[str, Any], filters: FinancialStatementFilters) -> dict[str, str]:
        period = period_context["period"]
        latest_close_run = self._latest_close_run(filters.period_id)
        return {
            "period_status": period.get("status", "") if period else "",
            "close_status": latest_close_run.get("status", ""),
            "close_run_number": latest_close_run.get("close_run_number", ""),
        }

    def _latest_close_run(self, period_id: str) -> dict[str, str]:
        if not period_id:
            return {}
        runs = [run for run in self._read_close_runs() if run["period_id"].lower() == period_id.lower()]
        runs.sort(key=lambda run: run.get("generated_at", ""))
        return runs[-1] if runs else {}

    def _report_basis_note(self, period_status: str, include_unposted: bool) -> str:
        basis = "Posted journal entries only" if not include_unposted else "Posted and non-voided unposted journal entries"
        if period_status == "Closed":
            return f"Closed-period financials. {basis} are included."
        if period_status == "Soft Closed":
            return f"Soft Closed period financials. {basis} are included; final close is not required to run this report."
        if period_status == "Open":
            return f"Open-period financials. {basis} are included; values may change until close."
        return f"{basis} are included."

    def _balance_report_basis_note(self, period_status: str, include_unposted: bool) -> str:
        note = self._report_basis_note(period_status, include_unposted)
        return (
            f"{note} Current period net income is surfaced as an equity reconciliation component "
            "because retained earnings close is not implemented."
        )

    def _validate_filters(self, filters: FinancialStatementFilters) -> None:
        for field in ["start_date", "end_date", "as_of_date"]:
            value = getattr(filters, field)
            if value and self._parse_date(value) is None:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "field": field,
                        "code": "invalid_date",
                        "message": f"{field.replace('_', ' ').title()} must use YYYY-MM-DD.",
                    },
                )
        start_date = self._parse_date(filters.start_date)
        end_date = self._parse_date(filters.end_date)
        if start_date and end_date and start_date > end_date:
            raise HTTPException(
                status_code=422,
                detail={
                    "field": "end_date",
                    "code": "invalid_range",
                    "message": "Start date must be before or equal to end date.",
                },
            )

    def _filters_applied(self, filters: FinancialStatementFilters) -> dict[str, Any]:
        applied = {}
        for field in [
            "fiscal_year",
            "period_id",
            "start_date",
            "end_date",
            "as_of_date",
            "department",
            "project",
            "account_code",
            "account_type",
        ]:
            value = getattr(filters, field)
            if value:
                applied[field] = value
        if filters.include_zero_activity:
            applied["include_zero_activity"] = True
        if filters.include_unposted:
            applied["include_unposted"] = True
        return applied

    def _income_section(self, account: dict[str, str]) -> str:
        raw_type = account.get("account_type", "")
        normalized = self._normalize_account_type(raw_type)
        lower = raw_type.lower()
        if "cost of goods" in lower or "cost of sales" in lower or lower.strip() in {"cogs", "costs of goods sold"}:
            return "Cost of Goods Sold"
        if normalized == "Revenue":
            return "Revenue"
        if normalized == "Expense":
            return "Expense"
        return ""

    def _balance_section(self, account: dict[str, str]) -> str:
        normalized = self._normalize_account_type(account.get("account_type", ""))
        if normalized == "Asset":
            return "Assets"
        if normalized == "Liability":
            return "Liabilities"
        if normalized == "Equity":
            return "Equity"
        return ""

    def _normalize_account_type(self, value: str) -> str:
        normalized = value.strip().lower().replace("_", " ").replace("-", " ")
        if normalized in {"revenue", "income", "sales", "sales revenue"}:
            return "Revenue"
        if normalized in {"expense", "expenses", "operating expense", "cost of goods sold", "cost of sales", "cogs"}:
            return "Expense"
        if normalized in {"asset", "assets"}:
            return "Asset"
        if normalized in {"liability", "liabilities"}:
            return "Liability"
        if normalized in {"equity", "owner equity", "owners equity", "shareholder equity", "shareholders equity"}:
            return "Equity"
        return value.strip()

    def _account_type_mapping(self) -> dict[str, str]:
        return {
            "Revenue": "Income Statement revenue",
            "Expense": "Income Statement expense",
            "Asset": "Balance Sheet assets",
            "Liability": "Balance Sheet liabilities",
            "Equity": "Balance Sheet equity",
            "Cost of Goods Sold/COGS": "Income Statement cost of goods sold when present",
        }

    def _income_section_sort(self, section: str) -> int:
        return {"Revenue": 1, "Cost of Goods Sold": 2, "Expense": 3}.get(section, 99)

    def _balance_section_sort(self, section: str) -> int:
        return {"Assets": 1, "Liabilities": 2, "Equity": 3}.get(section, 99)

    def _read_accounts(self) -> list[dict[str, str]]:
        return [self._normalize(row, CHART_OF_ACCOUNTS_FIELDS) for row in read_erp_csv(self.accounts_path)]

    def _read_periods(self) -> list[dict[str, str]]:
        return [self._normalize(row, FISCAL_PERIOD_FIELDS) for row in read_erp_csv(self.periods_path)]

    def _read_journals(self) -> list[dict[str, str]]:
        return [self._normalize(row, JOURNAL_ENTRY_FIELDS) for row in read_erp_csv(self.entries_path)]

    def _read_lines(self) -> list[dict[str, str]]:
        return [self._normalize(row, JOURNAL_ENTRY_LINE_FIELDS) for row in read_erp_csv(self.lines_path)]

    def _read_close_runs(self) -> list[dict[str, str]]:
        return [self._normalize(row, FINANCIAL_CLOSE_RUN_FIELDS) for row in read_erp_csv(self.close_runs_path)]

    def _normalize(self, row: dict[str, str], fields: list[str]) -> dict[str, str]:
        return {field: str(row.get(field, "")) for field in fields}

    def _parse_date(self, value: Any) -> date | None:
        if not value:
            return None
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            return None

    def _calendar_year_start(self, fiscal_year: str) -> date | None:
        try:
            return date(int(fiscal_year), 1, 1)
        except ValueError:
            return None

    def _parse_money(self, value: Any) -> Decimal:
        try:
            return Decimal(str(value or "0")).quantize(ZERO)
        except (InvalidOperation, ValueError):
            return ZERO

    def _format_money(self, value: Decimal) -> str:
        return f"{value.quantize(ZERO):.2f}"
