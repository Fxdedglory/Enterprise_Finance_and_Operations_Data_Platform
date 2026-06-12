"""General Ledger Trial Balance report service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS, JOURNAL_ENTRY_LINE_FIELDS
from app.backend.erp_workflow import ERP_DATA_ROOT, normalize_timestamp, read_erp_csv

ZERO = Decimal("0.00")


@dataclass(frozen=True)
class TrialBalanceFilters:
    fiscal_year: str = ""
    period_id: str = ""
    start_date: str = ""
    end_date: str = ""
    account_code: str = ""
    account_type: str = ""
    include_zero_activity: bool = False


class TrialBalanceService:
    def __init__(
        self,
        *,
        accounts_path: Path = ERP_DATA_ROOT / "chart_of_accounts.csv",
        periods_path: Path = ERP_DATA_ROOT / "fiscal_periods.csv",
        entries_path: Path = ERP_DATA_ROOT / "journal_entries.csv",
        lines_path: Path = ERP_DATA_ROOT / "journal_entry_lines.csv",
    ) -> None:
        self.accounts_path = accounts_path
        self.periods_path = periods_path
        self.entries_path = entries_path
        self.lines_path = lines_path

    def build_report(self, filters: TrialBalanceFilters | None = None) -> dict[str, Any]:
        active_filters = filters or TrialBalanceFilters()
        self._validate_filters(active_filters)

        accounts = self._read_accounts()
        periods = self._read_periods()
        journals = self._read_journals()
        lines = self._read_lines()
        account_by_code = {account["account_code"].lower(): account for account in accounts}
        period_by_id = {period["period_id"]: period for period in periods}

        posted_journals = {
            journal["journal_id"]: journal
            for journal in journals
            if journal["status"] == "Posted"
            and self._journal_matches_filters(journal, period_by_id, active_filters)
        }
        grouped: dict[str, dict[str, Any]] = {}
        for line in lines:
            journal = posted_journals.get(line["journal_id"])
            if not journal:
                continue
            account = account_by_code.get(line["account_code"].lower())
            if not self._line_matches_filters(line, account, active_filters):
                continue
            account_code = line["account_code"]
            row = grouped.setdefault(
                account_code,
                self._empty_row(account_code, account),
            )
            debit = self._parse_money(line.get("debit", ""))
            credit = self._parse_money(line.get("credit", ""))
            row["debit_total_value"] += debit
            row["credit_total_value"] += credit
            row["activity_count"] += 1
            posting_date = journal.get("posting_date", "")
            if posting_date:
                row["posting_dates"].append(posting_date)

        if active_filters.include_zero_activity:
            for account in accounts:
                if not self._account_matches_filters(account, active_filters):
                    continue
                grouped.setdefault(
                    account["account_code"],
                    self._empty_row(account["account_code"], account),
                )

        rows = [self._finalize_row(row) for row in grouped.values()]
        rows.sort(key=lambda row: row["account_code"])
        totals = self._totals(rows)
        return {
            "report": "Trial Balance",
            "status": "ok",
            "rows": rows,
            "row_count": len(rows),
            "total_debits": totals["total_debits"],
            "total_credits": totals["total_credits"],
            "total_net_debits": totals["total_net_debits"],
            "total_net_credits": totals["total_net_credits"],
            "is_balanced": totals["is_balanced"],
            "generated_at": normalize_timestamp(),
            "filters_applied": self._filters_applied(active_filters),
        }

    def _read_accounts(self) -> list[dict[str, str]]:
        return [self._normalize(row, CHART_OF_ACCOUNTS_FIELDS) for row in read_erp_csv(self.accounts_path)]

    def _read_periods(self) -> list[dict[str, str]]:
        return [self._normalize(row, FISCAL_PERIOD_FIELDS) for row in read_erp_csv(self.periods_path)]

    def _read_journals(self) -> list[dict[str, str]]:
        return [self._normalize(row, JOURNAL_ENTRY_FIELDS) for row in read_erp_csv(self.entries_path)]

    def _read_lines(self) -> list[dict[str, str]]:
        return [self._normalize(row, JOURNAL_ENTRY_LINE_FIELDS) for row in read_erp_csv(self.lines_path)]

    def _validate_filters(self, filters: TrialBalanceFilters) -> None:
        for field in ["start_date", "end_date"]:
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

    def _journal_matches_filters(
        self,
        journal: dict[str, str],
        period_by_id: dict[str, dict[str, str]],
        filters: TrialBalanceFilters,
    ) -> bool:
        if filters.period_id and journal["period_id"].lower() != filters.period_id.lower():
            return False
        if filters.fiscal_year:
            period = period_by_id.get(journal["period_id"])
            if not period or period["fiscal_year"] != filters.fiscal_year:
                return False
        posting_date = self._parse_date(journal["posting_date"])
        start_date = self._parse_date(filters.start_date)
        end_date = self._parse_date(filters.end_date)
        if start_date and (posting_date is None or posting_date < start_date):
            return False
        if end_date and (posting_date is None or posting_date > end_date):
            return False
        return True

    def _line_matches_filters(
        self,
        line: dict[str, str],
        account: dict[str, str] | None,
        filters: TrialBalanceFilters,
    ) -> bool:
        if filters.account_code and line["account_code"].lower() != filters.account_code.lower():
            return False
        if filters.account_type:
            if not account or account["account_type"].lower() != filters.account_type.lower():
                return False
        return True

    def _account_matches_filters(
        self,
        account: dict[str, str],
        filters: TrialBalanceFilters,
    ) -> bool:
        if filters.account_code and account["account_code"].lower() != filters.account_code.lower():
            return False
        if filters.account_type and account["account_type"].lower() != filters.account_type.lower():
            return False
        return True

    def _empty_row(self, account_code: str, account: dict[str, str] | None) -> dict[str, Any]:
        return {
            "account_code": account_code,
            "account_name": account.get("account_name", "") if account else "",
            "account_type": account.get("account_type", "") if account else "",
            "normal_balance": account.get("normal_balance", "") if account else "",
            "debit_total_value": ZERO,
            "credit_total_value": ZERO,
            "activity_count": 0,
            "posting_dates": [],
        }

    def _finalize_row(self, row: dict[str, Any]) -> dict[str, Any]:
        debit_total: Decimal = row["debit_total_value"]
        credit_total: Decimal = row["credit_total_value"]
        net = debit_total - credit_total
        posting_dates = sorted(row["posting_dates"])
        return {
            "account_code": row["account_code"],
            "account_name": row["account_name"],
            "account_type": row["account_type"],
            "normal_balance": row["normal_balance"],
            "debit_total": self._format_money(debit_total),
            "credit_total": self._format_money(credit_total),
            "net_debit": self._format_money(net if net > ZERO else ZERO),
            "net_credit": self._format_money(abs(net) if net < ZERO else ZERO),
            "activity_count": row["activity_count"],
            "first_posting_date": posting_dates[0] if posting_dates else "",
            "last_posting_date": posting_dates[-1] if posting_dates else "",
        }

    def _totals(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        total_debits = sum((self._parse_money(row["debit_total"]) for row in rows), ZERO)
        total_credits = sum((self._parse_money(row["credit_total"]) for row in rows), ZERO)
        total_net_debits = sum((self._parse_money(row["net_debit"]) for row in rows), ZERO)
        total_net_credits = sum((self._parse_money(row["net_credit"]) for row in rows), ZERO)
        return {
            "total_debits": self._format_money(total_debits),
            "total_credits": self._format_money(total_credits),
            "total_net_debits": self._format_money(total_net_debits),
            "total_net_credits": self._format_money(total_net_credits),
            "is_balanced": total_debits == total_credits,
        }

    def _filters_applied(self, filters: TrialBalanceFilters) -> dict[str, Any]:
        applied = {}
        for field in [
            "fiscal_year",
            "period_id",
            "start_date",
            "end_date",
            "account_code",
            "account_type",
        ]:
            value = getattr(filters, field)
            if value:
                applied[field] = value
        if filters.include_zero_activity:
            applied["include_zero_activity"] = True
        return applied

    def _normalize(self, row: dict[str, str], fields: list[str]) -> dict[str, str]:
        return {field: str(row.get(field, "")) for field in fields}

    def _parse_money(self, value: Any) -> Decimal:
        try:
            return Decimal(str(value or "0")).quantize(ZERO)
        except (InvalidOperation, ValueError):
            return ZERO

    def _format_money(self, value: Decimal) -> str:
        return f"{value.quantize(ZERO):.2f}"

    def _parse_date(self, value: str) -> date | None:
        if not value:
            return None
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
