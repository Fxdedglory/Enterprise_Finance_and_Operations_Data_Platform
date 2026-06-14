"""Financial statement read-only reporting services."""

from __future__ import annotations

import json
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
CASH_FLOW_SECTIONS = {
    "Operating Activities",
    "Investing Activities",
    "Financing Activities",
    "Unclassified Cash Activity",
}
CASH_FLOW_DEFAULT_MAPPING: dict[str, list[str]] = {
    "cash_account_codes": [],
    "cash_account_patterns": ["cash", "bank", "checking", "savings"],
    "operating_account_types": ["Revenue", "Expense"],
    "working_capital_account_codes": [],
    "working_capital_account_patterns": [
        "accounts receivable",
        "accounts payable",
        "inventory",
        "prepaid",
        "accrued",
    ],
    "investing_account_codes": [],
    "investing_account_patterns": [
        "fixed asset",
        "property",
        "equipment",
        "investment",
    ],
    "financing_account_codes": [],
    "financing_account_patterns": ["debt", "loan", "equity", "capital", "dividend"],
    "non_cash_adjustment_account_codes": [],
    "non_cash_adjustment_account_patterns": ["depreciation", "amortization", "impairment"],
}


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


@dataclass(frozen=True)
class CashFlowStatementFilters:
    fiscal_year: str = ""
    period_id: str = ""
    start_date: str = ""
    end_date: str = ""
    as_of_date: str = ""
    department: str = ""
    project: str = ""
    cash_account_code: str = ""
    section: str = ""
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
        mapping_path: Path = ERP_DATA_ROOT / "financial_statement_mappings.json",
    ) -> None:
        self.accounts_path = accounts_path
        self.periods_path = periods_path
        self.entries_path = entries_path
        self.lines_path = lines_path
        self.close_runs_path = close_runs_path
        self.mapping_path = mapping_path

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

    def build_cash_flow_statement_report(self, filters: CashFlowStatementFilters | None = None) -> dict[str, Any]:
        active_filters = filters or CashFlowStatementFilters()
        self._validate_filters(active_filters)

        accounts = self._read_accounts()
        periods = self._read_periods()
        journals = self._read_journals()
        lines = self._read_lines()
        accounts_by_code = {account["account_code"].lower(): account for account in accounts}
        periods_by_id = {period["period_id"]: period for period in periods}
        journals_by_id = {journal["journal_id"]: journal for journal in journals}
        lines_by_journal = self._lines_by_journal(lines)
        period_context = self._period_context(active_filters, periods)
        start_date, end_date = self._cash_flow_period_window(active_filters, period_context, periods, journals)
        mapping, mapping_basis, mapping_message = self._read_cash_flow_mapping()
        cash_accounts = self._cash_accounts(accounts, mapping)
        if active_filters.cash_account_code:
            selected_code = active_filters.cash_account_code.lower()
            cash_accounts = [account for account in cash_accounts if account["account_code"].lower() == selected_code]
            if not cash_accounts:
                mapping_basis = "cash_account_filter_not_configured"
                mapping_message = (
                    "The selected cash account is not present in the financial statement mapping "
                    "or inferred cash account defaults."
                )
        cash_codes = {account["account_code"].lower() for account in cash_accounts}

        beginning_cash_balance = (
            self._cash_balance(
                lines,
                journals_by_id,
                accounts_by_code,
                cash_codes,
                active_filters,
                before_date=start_date,
            )
            if start_date
            else ZERO
        )
        ending_cash_balance = self._cash_balance(
            lines,
            journals_by_id,
            accounts_by_code,
            cash_codes,
            active_filters,
            through_date=end_date,
        )

        rows: list[dict[str, Any]] = []
        if cash_codes:
            for journal in journals:
                if not self._journal_status_allowed(journal, active_filters):
                    continue
                if not self._journal_matches_cash_flow_window(
                    journal,
                    periods_by_id,
                    active_filters,
                    start_date,
                    end_date,
                ):
                    continue
                journal_lines = lines_by_journal.get(journal["journal_id"], [])
                cash_lines = [
                    line
                    for line in journal_lines
                    if line["account_code"].lower() in cash_codes
                    and self._cash_line_matches_filters(line, active_filters)
                ]
                if not cash_lines:
                    continue
                counterpart_lines = [
                    line
                    for line in journal_lines
                    if line["account_code"].lower() not in cash_codes
                    and (self._parse_money(line.get("debit")) or self._parse_money(line.get("credit")))
                ]
                internal_transfer = not counterpart_lines and self._journal_has_multiple_cash_lines(journal_lines, cash_codes)
                classification = (
                    self._internal_cash_transfer_classification()
                    if internal_transfer
                    else self._classify_cash_flow_counterparts(counterpart_lines, accounts_by_code, mapping)
                )
                if active_filters.section and classification["section"].lower() != active_filters.section.lower():
                    continue
                for cash_line in cash_lines:
                    debit = self._parse_money(cash_line["debit"])
                    credit = self._parse_money(cash_line["credit"])
                    cash_delta = debit - credit
                    if cash_delta == ZERO and not active_filters.include_zero_activity:
                        continue
                    cash_account = accounts_by_code.get(cash_line["account_code"].lower(), {})
                    row = self._cash_flow_row(
                        journal=journal,
                        cash_line=cash_line,
                        cash_account=cash_account,
                        counterpart_lines=counterpart_lines,
                        accounts_by_code=accounts_by_code,
                        classification=classification,
                        cash_delta=ZERO if internal_transfer else cash_delta,
                    )
                    rows.append(row)

        rows.sort(
            key=lambda row: (
                self._cash_flow_section_sort(row["section"]),
                row["posting_date"],
                row["journal_number"],
                row["cash_account_code"],
            )
        )
        totals = self._cash_flow_totals(rows, beginning_cash_balance, ending_cash_balance)
        period_metadata = self._period_metadata(period_context, active_filters)
        mapping_status = "ok" if cash_codes else "cash_accounts_missing"
        if mapping_status != "ok":
            mapping_message = (
                "No cash accounts were identified. Add cash_account_codes to "
                "data/erp/financial_statement_mappings.json or use cash/bank account names. "
                f"{mapping_message}"
            )
        return {
            "report": "Cash Flow Statement",
            "status": "ok",
            "rows": rows,
            **totals,
            "generated_at": normalize_timestamp(),
            "fiscal_year": period_context["fiscal_year"],
            "period_id": active_filters.period_id,
            "start_date": start_date.isoformat() if start_date else "",
            "end_date": end_date.isoformat() if end_date else "",
            "period_status": period_metadata["period_status"],
            "close_status": period_metadata["close_status"],
            "close_run_number": period_metadata["close_run_number"],
            "filters_applied": self._cash_flow_filters_applied(active_filters),
            "report_basis": "posted_journals" if not active_filters.include_unposted else "posted_and_unposted_journals",
            "report_basis_note": self._cash_flow_report_basis_note(
                period_metadata["period_status"],
                active_filters.include_unposted,
            ),
            "mapping_basis": mapping_basis,
            "mapping_status": mapping_status,
            "mapping_message": mapping_message,
            "cash_account_count": len(cash_accounts),
            "cash_account_codes": sorted(account["account_code"] for account in cash_accounts),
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

    def _cash_flow_totals(
        self,
        rows: list[dict[str, Any]],
        beginning_cash_balance: Decimal,
        ending_cash_balance: Decimal,
    ) -> dict[str, Any]:
        operating_cash_flow = self._sum_cash_flow(rows, "Operating Activities")
        investing_cash_flow = self._sum_cash_flow(rows, "Investing Activities")
        financing_cash_flow = self._sum_cash_flow(rows, "Financing Activities")
        unclassified_cash_flow = self._sum_cash_flow(rows, "Unclassified Cash Activity")
        net_change_in_cash = (
            operating_cash_flow
            + investing_cash_flow
            + financing_cash_flow
            + unclassified_cash_flow
        )
        calculated_ending_cash_balance = beginning_cash_balance + net_change_in_cash
        cash_reconciliation_difference = ending_cash_balance - calculated_ending_cash_balance
        return {
            "beginning_cash_balance": self._format_money(beginning_cash_balance),
            "operating_cash_flow": self._format_money(operating_cash_flow),
            "investing_cash_flow": self._format_money(investing_cash_flow),
            "financing_cash_flow": self._format_money(financing_cash_flow),
            "unclassified_cash_flow": self._format_money(unclassified_cash_flow),
            "net_change_in_cash": self._format_money(net_change_in_cash),
            "ending_cash_balance": self._format_money(ending_cash_balance),
            "calculated_ending_cash_balance": self._format_money(calculated_ending_cash_balance),
            "cash_reconciliation_difference": self._format_money(cash_reconciliation_difference),
            "is_reconciled": abs(cash_reconciliation_difference) <= Decimal("0.01"),
            "row_count": len(rows),
        }

    def _sum_cash_flow(self, rows: list[dict[str, Any]], section: str) -> Decimal:
        return sum(
            (self._parse_money(row["net_cash_flow"]) for row in rows if row["section"] == section),
            ZERO,
        )

    def _cash_flow_row(
        self,
        *,
        journal: dict[str, str],
        cash_line: dict[str, str],
        cash_account: dict[str, str],
        counterpart_lines: list[dict[str, str]],
        accounts_by_code: dict[str, dict[str, str]],
        classification: dict[str, str],
        cash_delta: Decimal,
    ) -> dict[str, Any]:
        cash_inflow = cash_delta if cash_delta > ZERO else ZERO
        cash_outflow = -cash_delta if cash_delta < ZERO else ZERO
        counterpart = self._cash_flow_counterpart_summary(counterpart_lines, accounts_by_code)
        return {
            "section": classification["section"],
            "activity_type": classification["activity_type"],
            "account_code": counterpart["account_code"],
            "account_name": counterpart["account_name"],
            "account_type": counterpart["account_type"],
            "cash_account_code": cash_account.get("account_code", cash_line["account_code"]),
            "cash_account_name": cash_account.get("account_name", ""),
            "journal_id": journal["journal_id"],
            "journal_number": journal["journal_number"],
            "posting_date": journal["posting_date"],
            "period_id": journal["period_id"],
            "description": journal["description"] or cash_line.get("memo", ""),
            "cash_inflow": self._format_money(cash_inflow),
            "cash_outflow": self._format_money(cash_outflow),
            "net_cash_flow": self._format_money(cash_delta),
            "classification_basis": classification["classification_basis"],
            "classification_note": classification["classification_note"],
        }

    def _cash_flow_counterpart_summary(
        self,
        counterpart_lines: list[dict[str, str]],
        accounts_by_code: dict[str, dict[str, str]],
    ) -> dict[str, str]:
        accounts = [
            accounts_by_code.get(line["account_code"].lower(), {"account_code": line["account_code"]})
            for line in counterpart_lines
        ]
        unique_codes = sorted({account.get("account_code", "") for account in accounts if account.get("account_code")})
        if not unique_codes:
            return {
                "account_code": "Internal",
                "account_name": "Internal cash transfer",
                "account_type": "Cash",
            }
        if len(unique_codes) == 1:
            account = accounts_by_code.get(unique_codes[0].lower(), {})
            return {
                "account_code": unique_codes[0],
                "account_name": account.get("account_name", ""),
                "account_type": account.get("account_type", ""),
            }
        return {
            "account_code": "Multiple",
            "account_name": "Multiple counterpart accounts",
            "account_type": "Mixed",
        }

    def _cash_balance(
        self,
        lines: list[dict[str, str]],
        journals_by_id: dict[str, dict[str, str]],
        accounts_by_code: dict[str, dict[str, str]],
        cash_codes: set[str],
        filters: CashFlowStatementFilters,
        *,
        before_date: date | None = None,
        through_date: date | None = None,
    ) -> Decimal:
        if not cash_codes:
            return ZERO
        balance = ZERO
        for line in lines:
            if line["account_code"].lower() not in cash_codes:
                continue
            if not self._cash_line_matches_filters(line, filters):
                continue
            journal = journals_by_id.get(line["journal_id"])
            if not journal or not self._journal_status_allowed(journal, filters):
                continue
            posting_date = self._parse_date(journal.get("posting_date", ""))
            if before_date and (posting_date is None or posting_date >= before_date):
                continue
            if through_date and (posting_date is None or posting_date > through_date):
                continue
            if not through_date and not before_date and posting_date is None:
                continue
            if accounts_by_code.get(line["account_code"].lower()) is None:
                continue
            balance += self._parse_money(line["debit"]) - self._parse_money(line["credit"])
        return balance

    def _classify_cash_flow_counterparts(
        self,
        counterpart_lines: list[dict[str, str]],
        accounts_by_code: dict[str, dict[str, str]],
        mapping: dict[str, list[str]],
    ) -> dict[str, str]:
        if not counterpart_lines:
            return {
                "section": "Unclassified Cash Activity",
                "activity_type": "Unclassified Cash Activity",
                "classification_basis": "no_counterpart_account",
                "classification_note": "No non-cash counterpart account was available for classification.",
            }
        classifications = [
            self._classify_cash_flow_account(accounts_by_code.get(line["account_code"].lower(), {}), mapping)
            for line in counterpart_lines
        ]
        sections = {item["section"] for item in classifications}
        if len(sections) == 1 and "Unclassified Cash Activity" not in sections:
            classification = classifications[0]
            return {
                "section": classification["section"],
                "activity_type": classification["activity_type"],
                "classification_basis": classification["classification_basis"],
                "classification_note": classification["classification_note"],
            }
        if len(sections) == 1:
            return classifications[0]
        return {
            "section": "Unclassified Cash Activity",
            "activity_type": "Mixed Counterpart Cash Activity",
            "classification_basis": "mixed_counterpart_classification",
            "classification_note": (
                "Counterpart accounts map to multiple cash flow sections; explicit mapping is required "
                "for statement classification."
            ),
        }

    def _classify_cash_flow_account(
        self,
        account: dict[str, str],
        mapping: dict[str, list[str]],
    ) -> dict[str, str]:
        if not account:
            return {
                "section": "Unclassified Cash Activity",
                "activity_type": "Unmapped Account Activity",
                "classification_basis": "missing_account",
                "classification_note": "The counterpart account code is not present in Chart of Accounts.",
            }
        account_type = self._normalize_account_type(account.get("account_type", ""))
        if self._account_in_mapping(account, mapping, "non_cash_adjustment_account_codes", "non_cash_adjustment_account_patterns"):
            return {
                "section": "Operating Activities",
                "activity_type": "Non-Cash Adjustment Activity",
                "classification_basis": "non_cash_adjustment_mapping",
                "classification_note": "Mapped non-cash adjustment accounts default to Operating Activities.",
            }
        if self._account_in_mapping(account, mapping, "investing_account_codes", "investing_account_patterns"):
            return {
                "section": "Investing Activities",
                "activity_type": "Investing Cash Activity",
                "classification_basis": "investing_mapping",
                "classification_note": "Counterpart account matched the investing account mapping.",
            }
        if self._account_in_mapping(account, mapping, "financing_account_codes", "financing_account_patterns"):
            return {
                "section": "Financing Activities",
                "activity_type": "Financing Cash Activity",
                "classification_basis": "financing_mapping",
                "classification_note": "Counterpart account matched the financing account mapping.",
            }
        if self._account_in_mapping(account, mapping, "working_capital_account_codes", "working_capital_account_patterns"):
            return {
                "section": "Operating Activities",
                "activity_type": "Working Capital Cash Activity",
                "classification_basis": "working_capital_default",
                "classification_note": "Working-capital counterpart activity defaults to Operating Activities.",
            }
        operating_types = {self._normalize_account_type(value) for value in self._mapping_values(mapping, "operating_account_types")}
        if account_type in operating_types:
            return {
                "section": "Operating Activities",
                "activity_type": "Operating Cash Activity",
                "classification_basis": "account_type_default",
                "classification_note": "Revenue and Expense counterpart activity defaults to Operating Activities.",
            }
        if account_type == "Asset":
            return {
                "section": "Investing Activities",
                "activity_type": "Investing Cash Activity",
                "classification_basis": "asset_default",
                "classification_note": "Asset counterpart activity defaults to Investing Activities unless mapped otherwise.",
            }
        if account_type in {"Liability", "Equity"}:
            return {
                "section": "Financing Activities",
                "activity_type": "Financing Cash Activity",
                "classification_basis": "liability_equity_default",
                "classification_note": "Liability and Equity counterpart activity defaults to Financing Activities unless mapped otherwise.",
            }
        return {
            "section": "Unclassified Cash Activity",
            "activity_type": "Unclassified Cash Activity",
            "classification_basis": "account_type_unmapped",
            "classification_note": "Counterpart account type is not mapped to a cash flow section.",
        }

    def _internal_cash_transfer_classification(self) -> dict[str, str]:
        return {
            "section": "Unclassified Cash Activity",
            "activity_type": "Internal Cash Transfer",
            "classification_basis": "cash_to_cash_transfer",
            "classification_note": "Internal cash-to-cash transfer excluded from net cash flow totals.",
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

    def _journal_matches_cash_flow_window(
        self,
        journal: dict[str, str],
        periods_by_id: dict[str, dict[str, str]],
        filters: CashFlowStatementFilters,
        start_date: date | None,
        end_date: date | None,
    ) -> bool:
        if filters.period_id and journal["period_id"].lower() != filters.period_id.lower():
            return False
        if filters.fiscal_year:
            period = periods_by_id.get(journal["period_id"])
            if period and period["fiscal_year"] != filters.fiscal_year:
                return False
        return self._posting_date_in_range(journal, start_date, end_date)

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

    def _cash_line_matches_filters(self, line: dict[str, str], filters: CashFlowStatementFilters) -> bool:
        if filters.cash_account_code and line["account_code"].lower() != filters.cash_account_code.lower():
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

    def _cash_flow_period_window(
        self,
        filters: CashFlowStatementFilters,
        period_context: dict[str, Any],
        periods: list[dict[str, str]],
        journals: list[dict[str, str]],
    ) -> tuple[date | None, date | None]:
        period = period_context["period"]
        start = self._parse_date(filters.start_date)
        end = self._parse_date(filters.end_date) or self._parse_date(filters.as_of_date)
        if period and not start:
            start = self._parse_date(period["start_date"])
        if period and not end:
            end = self._parse_date(period["end_date"])
        fiscal_year = period_context["fiscal_year"]
        if fiscal_year and not start:
            start = self._calendar_year_start(fiscal_year)
        if fiscal_year and not end:
            fiscal_period_ends = [
                self._parse_date(period["end_date"])
                for period in periods
                if period["fiscal_year"] == fiscal_year
            ]
            fiscal_period_ends = [item for item in fiscal_period_ends if item is not None]
            end = max(fiscal_period_ends) if fiscal_period_ends else self._calendar_year_end(fiscal_year)
        if not end:
            posting_dates = [
                self._parse_date(journal["posting_date"])
                for journal in journals
                if self._journal_status_allowed(journal, filters)
            ]
            posting_dates = [item for item in posting_dates if item is not None]
            end = max(posting_dates) if posting_dates else None
        return start, end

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

    def _cash_flow_report_basis_note(self, period_status: str, include_unposted: bool) -> str:
        note = self._report_basis_note(period_status, include_unposted)
        return (
            f"{note} Cash Flow Statement uses cash-account activity and classifies counterpart "
            "accounts with configurable mappings and safe defaults. Internal cash-to-cash transfers "
            "are surfaced with zero report net cash flow."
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
        section = getattr(filters, "section", "")
        if section and section not in CASH_FLOW_SECTIONS:
            raise HTTPException(
                status_code=422,
                detail={
                    "field": "section",
                    "code": "invalid_section",
                    "message": "Section must be Operating Activities, Investing Activities, Financing Activities, or Unclassified Cash Activity.",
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

    def _cash_flow_filters_applied(self, filters: CashFlowStatementFilters) -> dict[str, Any]:
        applied = {}
        for field in [
            "fiscal_year",
            "period_id",
            "start_date",
            "end_date",
            "as_of_date",
            "department",
            "project",
            "cash_account_code",
            "section",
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

    def _read_cash_flow_mapping(self) -> tuple[dict[str, list[str]], str, str]:
        mapping = {key: list(values) for key, values in CASH_FLOW_DEFAULT_MAPPING.items()}
        if not self.mapping_path.exists():
            return (
                mapping,
                "safe_defaults_without_mapping_file",
                (
                    "financial_statement_mappings.json is not present; cash accounts and sections "
                    "are inferred from Chart of Accounts names, types, and safe defaults."
                ),
            )
        try:
            raw_mapping = json.loads(self.mapping_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return (
                mapping,
                "safe_defaults_invalid_mapping_file",
                (
                    "financial_statement_mappings.json could not be parsed; cash accounts and sections "
                    "are inferred from safe defaults."
                ),
            )
        if not isinstance(raw_mapping, dict):
            return (
                mapping,
                "safe_defaults_invalid_mapping_file",
                (
                    "financial_statement_mappings.json must contain an object; cash accounts and "
                    "sections are inferred from safe defaults."
                ),
            )
        for key in mapping:
            values = raw_mapping.get(key)
            if isinstance(values, list):
                mapping[key] = [str(value).strip() for value in values if str(value).strip()]
        return (
            mapping,
            "financial_statement_mappings_json_with_safe_defaults",
            (
                "Cash Flow Statement uses data/erp/financial_statement_mappings.json plus safe "
                "account-type defaults. Detailed GAAP classification requires explicit account mapping."
            ),
        )

    def _cash_accounts(
        self,
        accounts: list[dict[str, str]],
        mapping: dict[str, list[str]],
    ) -> list[dict[str, str]]:
        explicit_codes = {value.lower() for value in self._mapping_values(mapping, "cash_account_codes")}
        patterns = self._mapping_values(mapping, "cash_account_patterns")
        return [
            account
            for account in accounts
            if account["account_code"].lower() in explicit_codes
            or self._matches_account_patterns(account, patterns)
        ]

    def _account_in_mapping(
        self,
        account: dict[str, str],
        mapping: dict[str, list[str]],
        code_key: str,
        pattern_key: str,
    ) -> bool:
        explicit_codes = {value.lower() for value in self._mapping_values(mapping, code_key)}
        if account.get("account_code", "").lower() in explicit_codes:
            return True
        return self._matches_account_patterns(account, self._mapping_values(mapping, pattern_key))

    def _mapping_values(self, mapping: dict[str, list[str]], key: str) -> list[str]:
        return [str(value).strip() for value in mapping.get(key, []) if str(value).strip()]

    def _matches_account_patterns(self, account: dict[str, str], patterns: list[str]) -> bool:
        haystack = " ".join(
            [
                account.get("account_code", ""),
                account.get("account_name", ""),
                account.get("account_type", ""),
            ]
        ).lower()
        return any(pattern.lower() in haystack for pattern in patterns)

    def _journal_has_multiple_cash_lines(
        self,
        lines: list[dict[str, str]],
        cash_codes: set[str],
    ) -> bool:
        cash_line_count = sum(
            1
            for line in lines
            if line["account_code"].lower() in cash_codes
            and (self._parse_money(line.get("debit")) or self._parse_money(line.get("credit")))
        )
        return cash_line_count > 1

    def _lines_by_journal(self, lines: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
        grouped: dict[str, list[dict[str, str]]] = {}
        for line in lines:
            grouped.setdefault(line["journal_id"], []).append(line)
        return grouped

    def _income_section_sort(self, section: str) -> int:
        return {"Revenue": 1, "Cost of Goods Sold": 2, "Expense": 3}.get(section, 99)

    def _balance_section_sort(self, section: str) -> int:
        return {"Assets": 1, "Liabilities": 2, "Equity": 3}.get(section, 99)

    def _cash_flow_section_sort(self, section: str) -> int:
        return {
            "Operating Activities": 1,
            "Investing Activities": 2,
            "Financing Activities": 3,
            "Unclassified Cash Activity": 4,
        }.get(section, 99)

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

    def _calendar_year_end(self, fiscal_year: str) -> date | None:
        try:
            return date(int(fiscal_year), 12, 31)
        except ValueError:
            return None

    def _parse_money(self, value: Any) -> Decimal:
        try:
            return Decimal(str(value or "0")).quantize(ZERO)
        except (InvalidOperation, ValueError):
            return ZERO

    def _format_money(self, value: Decimal) -> str:
        return f"{value.quantize(ZERO):.2f}"
