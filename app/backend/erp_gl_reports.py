"""General Ledger read-only reporting services."""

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
JOURNAL_STATUSES = ["Draft", "Pending Approval", "Approved", "Rejected", "Posted", "Voided"]


@dataclass(frozen=True)
class GLReportFilters:
    fiscal_year: str = ""
    period_id: str = ""
    start_date: str = ""
    end_date: str = ""
    account_code: str = ""
    account_type: str = ""
    department: str = ""
    project: str = ""
    source: str = ""
    journal_status: str = ""
    journal_number: str = ""
    created_by: str = ""
    approved_by: str = ""
    posted_by: str = ""
    include_unposted: bool = False


class GLReportsService:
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

    def build_gl_detail_report(self, filters: GLReportFilters | None = None) -> dict[str, Any]:
        active_filters = filters or GLReportFilters()
        self._validate_filters(active_filters)

        accounts_by_code = {account["account_code"].lower(): account for account in self._read_accounts()}
        periods_by_id = {period["period_id"]: period for period in self._read_periods()}
        journals = {
            journal["journal_id"]: journal
            for journal in self._read_journals()
            if self._journal_matches_filters(
                journal,
                periods_by_id,
                active_filters,
                date_basis="posting_date",
                posted_only=not active_filters.include_unposted,
            )
        }
        rows = []
        for line in self._read_lines():
            journal = journals.get(line["journal_id"])
            if not journal:
                continue
            account = accounts_by_code.get(line["account_code"].lower(), self._empty_account(line))
            if not self._line_matches_filters(line, account, active_filters):
                continue
            period = periods_by_id.get(journal["period_id"], self._empty_period(journal))
            rows.append(self._gl_detail_row(journal, line, account, period))

        rows.sort(
            key=lambda row: (
                row["posting_date"],
                row["journal_number"],
                int(str(row["line_number"] or "0")),
                row["account_code"],
            )
        )
        totals = self._gl_detail_totals(rows)
        return {
            "report": "GL Detail",
            "status": "ok",
            "rows": rows,
            **totals,
            "generated_at": normalize_timestamp(),
            "filters_applied": self._filters_applied(active_filters),
            "report_basis": "posted_journals"
            if not active_filters.include_unposted
            else "posted_and_unposted_journals",
        }

    def build_journal_register_report(self, filters: GLReportFilters | None = None) -> dict[str, Any]:
        active_filters = filters or GLReportFilters()
        self._validate_filters(active_filters)

        periods_by_id = {period["period_id"]: period for period in self._read_periods()}
        lines_by_journal = self._lines_by_journal(self._read_lines())
        rows = []
        for journal in self._read_journals():
            if not self._journal_matches_filters(
                journal,
                periods_by_id,
                active_filters,
                date_basis="journal_date",
                posted_only=False,
            ):
                continue
            period = periods_by_id.get(journal["period_id"], self._empty_period(journal))
            rows.append(self._journal_register_row(journal, period, lines_by_journal.get(journal["journal_id"], [])))

        rows.sort(key=lambda row: (row["journal_date"], row["journal_number"]))
        totals = self._journal_register_totals(rows)
        return {
            "report": "Journal Register",
            "status": "ok",
            "rows": rows,
            "row_count": len(rows),
            **totals,
            "generated_at": normalize_timestamp(),
            "filters_applied": self._filters_applied(active_filters),
            "report_basis": "journal_date",
        }

    def _gl_detail_row(
        self,
        journal: dict[str, str],
        line: dict[str, str],
        account: dict[str, str],
        period: dict[str, str],
    ) -> dict[str, Any]:
        debit = self._parse_money(line["debit"])
        credit = self._parse_money(line["credit"])
        net = debit - credit
        return {
            "journal_id": journal["journal_id"],
            "journal_number": journal["journal_number"],
            "journal_status": journal["status"],
            "journal_date": journal["journal_date"],
            "posting_date": journal["posting_date"],
            "period_id": journal["period_id"],
            "fiscal_year": period["fiscal_year"],
            "period_number": period["period_number"],
            "account_code": line["account_code"],
            "account_name": account["account_name"],
            "account_type": account["account_type"],
            "normal_balance": account["normal_balance"],
            "line_number": line["line_number"],
            "department": line["department"],
            "project": line["project"],
            "debit": self._format_money(debit),
            "credit": self._format_money(credit),
            "net_debit": self._format_money(net if net > ZERO else ZERO),
            "net_credit": self._format_money(abs(net) if net < ZERO else ZERO),
            "memo": line["memo"],
            "source": journal["source"],
            "description": journal["description"],
            "created_by": journal["created_by"],
            "approved_by": journal["approved_by"],
            "posted_by": journal["posted_by"],
            "posted_at": journal["posted_at"],
        }

    def _journal_register_row(
        self,
        journal: dict[str, str],
        period: dict[str, str],
        lines: list[dict[str, str]],
    ) -> dict[str, Any]:
        return {
            "journal_id": journal["journal_id"],
            "journal_number": journal["journal_number"],
            "journal_date": journal["journal_date"],
            "posting_date": journal["posting_date"],
            "period_id": journal["period_id"],
            "fiscal_year": period["fiscal_year"],
            "period_number": period["period_number"],
            "source": journal["source"],
            "description": journal["description"],
            "status": journal["status"],
            "total_debit": self._format_money(self._parse_money(journal["total_debit"])),
            "total_credit": self._format_money(self._parse_money(journal["total_credit"])),
            "line_count": len(lines),
            "created_at": journal["created_at"],
            "created_by": journal["created_by"],
            "submitted_at": journal["submitted_at"],
            "submitted_by": journal["submitted_by"],
            "approved_at": journal["approved_at"],
            "approved_by": journal["approved_by"],
            "rejected_at": journal["rejected_at"],
            "rejected_by": journal["rejected_by"],
            "posted_at": journal["posted_at"],
            "posted_by": journal["posted_by"],
            "voided_at": journal["voided_at"],
            "voided_by": journal["voided_by"],
        }

    def _gl_detail_totals(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        total_debits = sum((self._parse_money(row["debit"]) for row in rows), ZERO)
        total_credits = sum((self._parse_money(row["credit"]) for row in rows), ZERO)
        total_net_debits = sum((self._parse_money(row["net_debit"]) for row in rows), ZERO)
        total_net_credits = sum((self._parse_money(row["net_credit"]) for row in rows), ZERO)
        return {
            "total_debits": self._format_money(total_debits),
            "total_credits": self._format_money(total_credits),
            "total_net_debits": self._format_money(total_net_debits),
            "total_net_credits": self._format_money(total_net_credits),
            "row_count": len(rows),
            "journal_count": len({row["journal_id"] for row in rows}),
            "account_count": len({row["account_code"] for row in rows}),
            "is_balanced": total_debits == total_credits,
        }

    def _journal_register_totals(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        counts = {status: 0 for status in JOURNAL_STATUSES}
        for row in rows:
            if row["status"] in counts:
                counts[row["status"]] += 1
        return {
            "journal_count": len(rows),
            "line_count": sum(int(row["line_count"]) for row in rows),
            "total_debits": self._format_money(sum((self._parse_money(row["total_debit"]) for row in rows), ZERO)),
            "total_credits": self._format_money(sum((self._parse_money(row["total_credit"]) for row in rows), ZERO)),
            "posted_journal_count": counts["Posted"],
            "draft_journal_count": counts["Draft"],
            "pending_approval_journal_count": counts["Pending Approval"],
            "approved_journal_count": counts["Approved"],
            "rejected_journal_count": counts["Rejected"],
            "voided_journal_count": counts["Voided"],
        }

    def _journal_matches_filters(
        self,
        journal: dict[str, str],
        periods_by_id: dict[str, dict[str, str]],
        filters: GLReportFilters,
        *,
        date_basis: str,
        posted_only: bool,
    ) -> bool:
        if posted_only and journal["status"] != "Posted":
            return False
        if filters.journal_status and journal["status"].lower() != filters.journal_status.lower():
            return False
        if filters.period_id and journal["period_id"].lower() != filters.period_id.lower():
            return False
        period = periods_by_id.get(journal["period_id"])
        if filters.fiscal_year and (not period or period["fiscal_year"] != filters.fiscal_year):
            return False
        if filters.source and journal["source"].lower() != filters.source.lower():
            return False
        if filters.journal_number and journal["journal_number"].lower() != filters.journal_number.lower():
            return False
        if filters.created_by and journal["created_by"].lower() != filters.created_by.lower():
            return False
        if filters.approved_by and journal["approved_by"].lower() != filters.approved_by.lower():
            return False
        if filters.posted_by and journal["posted_by"].lower() != filters.posted_by.lower():
            return False

        journal_date = self._parse_date(journal.get(date_basis, ""))
        start_date = self._parse_date(filters.start_date)
        end_date = self._parse_date(filters.end_date)
        if start_date and (journal_date is None or journal_date < start_date):
            return False
        if end_date and (journal_date is None or journal_date > end_date):
            return False
        return True

    def _line_matches_filters(
        self,
        line: dict[str, str],
        account: dict[str, str],
        filters: GLReportFilters,
    ) -> bool:
        if filters.account_code and line["account_code"].lower() != filters.account_code.lower():
            return False
        if filters.account_type and account["account_type"].lower() != filters.account_type.lower():
            return False
        if filters.department and line["department"].lower() != filters.department.lower():
            return False
        if filters.project and line["project"].lower() != filters.project.lower():
            return False
        return True

    def _validate_filters(self, filters: GLReportFilters) -> None:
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

    def _filters_applied(self, filters: GLReportFilters) -> dict[str, Any]:
        applied = {}
        for field in [
            "fiscal_year",
            "period_id",
            "start_date",
            "end_date",
            "account_code",
            "account_type",
            "department",
            "project",
            "source",
            "journal_status",
            "journal_number",
            "created_by",
            "approved_by",
            "posted_by",
        ]:
            value = getattr(filters, field)
            if value:
                applied[field] = value
        if filters.include_unposted:
            applied["include_unposted"] = True
        return applied

    def _read_accounts(self) -> list[dict[str, str]]:
        return [self._normalize(row, CHART_OF_ACCOUNTS_FIELDS) for row in read_erp_csv(self.accounts_path)]

    def _read_periods(self) -> list[dict[str, str]]:
        return [self._normalize(row, FISCAL_PERIOD_FIELDS) for row in read_erp_csv(self.periods_path)]

    def _read_journals(self) -> list[dict[str, str]]:
        return [self._normalize(row, JOURNAL_ENTRY_FIELDS) for row in read_erp_csv(self.entries_path)]

    def _read_lines(self) -> list[dict[str, str]]:
        return [self._normalize(row, JOURNAL_ENTRY_LINE_FIELDS) for row in read_erp_csv(self.lines_path)]

    def _lines_by_journal(self, lines: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
        grouped: dict[str, list[dict[str, str]]] = {}
        for line in lines:
            grouped.setdefault(line["journal_id"], []).append(line)
        return grouped

    def _empty_account(self, line: dict[str, str]) -> dict[str, str]:
        return {
            "account_code": line.get("account_code", ""),
            "account_name": "",
            "account_type": "",
            "normal_balance": "",
        }

    def _empty_period(self, journal: dict[str, str]) -> dict[str, str]:
        return {
            "period_id": journal.get("period_id", ""),
            "fiscal_year": "",
            "period_number": "",
        }

    def _normalize(self, row: dict[str, str], fields: list[str]) -> dict[str, str]:
        return {field: str(row.get(field, "")) for field in fields}

    def _parse_date(self, value: Any) -> date | None:
        if not value:
            return None
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            return None

    def _parse_money(self, value: Any) -> Decimal:
        try:
            return Decimal(str(value or "0")).quantize(ZERO)
        except (InvalidOperation, ValueError):
            return ZERO

    def _format_money(self, value: Decimal) -> str:
        return format(value.quantize(ZERO), "f")
