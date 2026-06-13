"""Accounts Receivable read-only reporting services."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.backend.erp_ar_invoices import AR_INVOICE_FIELDS, ARInvoicesService
from app.backend.erp_cash_receipts import CASH_RECEIPT_FIELDS, CashReceiptsService
from app.backend.erp_customers import CUSTOMER_FIELDS, CustomerManagementService
from app.backend.erp_workflow import ERP_DATA_ROOT, normalize_timestamp, read_erp_csv

ZERO_MONEY = Decimal("0.00")
AGING_BUCKETS = ["Current", "1-30", "31-60", "61-90", "Over 90"]
NON_POSTED_AR_STATUSES = {"Draft", "Pending Approval", "Approved", "Rejected", "Voided"}


@dataclass(frozen=True)
class ARReportFilters:
    as_of_date: str = ""
    customer_id: str = ""
    customer_number: str = ""
    customer_status: str = ""
    currency: str = ""
    aging_bucket: str = ""
    include_zero_balance: bool = False
    include_unapplied_cash: bool = False


class ARReportsService:
    def __init__(
        self,
        *,
        customers_path: Path = ERP_DATA_ROOT / "customers.csv",
        invoices_path: Path = ERP_DATA_ROOT / "ar_invoices.csv",
        cash_receipts_path: Path = ERP_DATA_ROOT / "cash_receipts.csv",
        customer_management_service: CustomerManagementService | None = None,
        ar_invoices_service: ARInvoicesService | None = None,
        cash_receipts_service: CashReceiptsService | None = None,
    ) -> None:
        self.customers_path = customers_path
        self.invoices_path = invoices_path
        self.cash_receipts_path = cash_receipts_path
        self.customer_management_service = customer_management_service
        self.ar_invoices_service = ar_invoices_service
        self.cash_receipts_service = cash_receipts_service

    def build_ar_aging_report(self, filters: ARReportFilters | None = None) -> dict[str, Any]:
        active_filters = filters or ARReportFilters()
        as_of = self._as_of_date(active_filters)
        self._validate_filters(active_filters, require_valid_bucket=True)

        customers = self._read_customers_by_id()
        last_receipt_dates = self._last_posted_receipt_dates()
        rows = []
        for invoice in self._posted_invoice_rows(active_filters):
            customer = customers.get(invoice["customer_id"], self._empty_customer(invoice))
            if not self._customer_matches_filters(customer, active_filters):
                continue
            row = self._aging_row(invoice, customer, as_of, last_receipt_dates)
            if active_filters.aging_bucket and row["aging_bucket"].lower() != active_filters.aging_bucket.lower():
                continue
            rows.append(row)

        rows.sort(key=lambda row: (row["currency"], row["customer_number"], row["due_date"], row["invoice_number"]))
        totals = self._aging_totals(rows, active_filters, as_of.isoformat())
        return {
            "report": "AR Aging",
            "status": "ok",
            "rows": rows,
            "row_count": len(rows),
            **totals["single"],
            "totals_by_currency": totals["by_currency"],
            "multi_currency_behavior": "Totals are grouped by currency; top-level totals are populated only when a single currency is present.",
            "generated_at": normalize_timestamp(),
            "as_of_date": as_of.isoformat(),
            "filters_applied": self._filters_applied(active_filters),
        }

    def build_customer_balance_report(self, filters: ARReportFilters | None = None) -> dict[str, Any]:
        active_filters = filters or ARReportFilters()
        as_of = self._as_of_date(active_filters)
        self._validate_filters(active_filters, require_valid_bucket=False)

        customers = self._read_customers_by_id()
        grouped: dict[tuple[str, str], dict[str, Any]] = {}
        for invoice in self._posted_invoice_rows(active_filters):
            customer = customers.get(invoice["customer_id"], self._empty_customer(invoice))
            if not self._customer_matches_filters(customer, active_filters):
                continue
            bucket = self._aging_bucket(invoice["due_date"], as_of)
            key = (customer["customer_id"], invoice["currency"])
            row = grouped.setdefault(key, self._empty_balance_row(customer, invoice["currency"]))
            open_amount = self._parse_money(invoice["open_amount"])
            total_amount = self._parse_money(invoice["total_amount"])
            row["open_invoice_count_value"] += 1
            row["total_invoice_amount_value"] += total_amount
            row["total_open_amount_value"] += open_amount
            if bucket == "Current":
                row["current_amount_value"] += open_amount
            else:
                row["past_due_amount_value"] += open_amount
            days_past_due = self._days_past_due(invoice["due_date"], as_of)
            row["max_days_past_due_value"] = max(row["max_days_past_due_value"], days_past_due)
            due_date = invoice["due_date"]
            if due_date and (not row["oldest_due_date"] or due_date < row["oldest_due_date"]):
                row["oldest_due_date"] = due_date

        if active_filters.include_unapplied_cash:
            for unapplied in self._unapplied_cash_by_customer_currency(active_filters).values():
                customer = customers.get(unapplied["customer_id"], self._empty_customer(unapplied))
                if not self._customer_matches_filters(customer, active_filters):
                    continue
                key = (customer["customer_id"], unapplied["currency"])
                row = grouped.setdefault(key, self._empty_balance_row(customer, unapplied["currency"]))
                row["unapplied_cash_amount_value"] += unapplied["unapplied_cash_amount_value"]

        rows = [
            self._finalize_balance_row(row, active_filters)
            for row in grouped.values()
            if self._include_balance_row(row, active_filters)
        ]
        rows.sort(key=lambda row: (row["currency"], row["customer_number"]))
        totals = self._customer_balance_totals(rows, active_filters, as_of.isoformat())
        return {
            "report": "Customer Balances",
            "status": "ok",
            "rows": rows,
            "row_count": len(rows),
            **totals["single"],
            "totals_by_currency": totals["by_currency"],
            "multi_currency_behavior": "Totals are grouped by currency; customer rows are separated by customer and currency.",
            "generated_at": normalize_timestamp(),
            "as_of_date": as_of.isoformat(),
            "filters_applied": self._filters_applied(active_filters),
        }

    def _posted_invoice_rows(self, filters: ARReportFilters) -> list[dict[str, str]]:
        helper_rows = []
        if self.ar_invoices_service is not None and not filters.include_zero_balance:
            helper_rows = self.ar_invoices_service.ar_aging_inputs()
            helper_ids = {row["ar_invoice_id"] for row in helper_rows}
        else:
            helper_ids = set()

        rows = []
        for invoice in self._read_invoices():
            if invoice["status"] != "Posted":
                continue
            if invoice["status"] in NON_POSTED_AR_STATUSES:
                continue
            if helper_rows and invoice["ar_invoice_id"] not in helper_ids:
                continue
            open_amount = self._parse_money(invoice["open_amount"])
            if not filters.include_zero_balance and open_amount <= ZERO_MONEY:
                continue
            if filters.currency and invoice["currency"].lower() != filters.currency.lower():
                continue
            invoice_date = self._parse_date(invoice["invoice_date"])
            as_of = self._parse_date(filters.as_of_date)
            if as_of and invoice_date and invoice_date > as_of:
                continue
            rows.append(invoice)
        return rows

    def _aging_row(
        self,
        invoice: dict[str, str],
        customer: dict[str, Any],
        as_of: date,
        last_receipt_dates: dict[tuple[str, str], str],
    ) -> dict[str, Any]:
        return {
            "customer_id": customer["customer_id"],
            "customer_number": customer["customer_number"],
            "customer_name": customer["customer_name"],
            "customer_status": customer["status"],
            "invoice_id": invoice["ar_invoice_id"],
            "invoice_number": invoice["invoice_number"],
            "invoice_date": invoice["invoice_date"],
            "due_date": invoice["due_date"],
            "payment_terms": invoice["payment_terms"],
            "currency": invoice["currency"],
            "total_amount": self._format_money(self._parse_money(invoice["total_amount"])),
            "open_amount": self._format_money(self._parse_money(invoice["open_amount"])),
            "payment_status": invoice["payment_status"],
            "days_past_due": self._days_past_due(invoice["due_date"], as_of),
            "aging_bucket": self._aging_bucket(invoice["due_date"], as_of),
            "last_receipt_date": last_receipt_dates.get((invoice["customer_id"], invoice["currency"]), ""),
            "credit_hold": customer["status"] == "Credit Hold",
            "invoice_eligible": customer["status"] == "Active",
        }

    def _empty_balance_row(self, customer: dict[str, Any], currency: str) -> dict[str, Any]:
        return {
            "customer_id": customer["customer_id"],
            "customer_number": customer["customer_number"],
            "customer_name": customer["customer_name"],
            "customer_status": customer["status"],
            "default_currency": customer["default_currency"],
            "currency": currency,
            "credit_limit": self._format_money(self._parse_money(customer.get("credit_limit", "0.00"))),
            "open_invoice_count_value": 0,
            "total_invoice_amount_value": ZERO_MONEY,
            "total_open_amount_value": ZERO_MONEY,
            "current_amount_value": ZERO_MONEY,
            "past_due_amount_value": ZERO_MONEY,
            "unapplied_cash_amount_value": ZERO_MONEY,
            "oldest_due_date": "",
            "max_days_past_due_value": 0,
            "credit_hold": customer["status"] == "Credit Hold",
            "invoice_eligible": customer["status"] == "Active",
        }

    def _finalize_balance_row(self, row: dict[str, Any], filters: ARReportFilters) -> dict[str, Any]:
        unapplied_cash = row["unapplied_cash_amount_value"] if filters.include_unapplied_cash else ZERO_MONEY
        net_balance = row["total_open_amount_value"] - unapplied_cash
        return {
            "customer_id": row["customer_id"],
            "customer_number": row["customer_number"],
            "customer_name": row["customer_name"],
            "customer_status": row["customer_status"],
            "default_currency": row["default_currency"],
            "currency": row["currency"],
            "credit_limit": row["credit_limit"],
            "open_invoice_count": row["open_invoice_count_value"],
            "total_invoice_amount": self._format_money(row["total_invoice_amount_value"]),
            "total_open_amount": self._format_money(row["total_open_amount_value"]),
            "current_amount": self._format_money(row["current_amount_value"]),
            "past_due_amount": self._format_money(row["past_due_amount_value"]),
            "unapplied_cash_amount": self._format_money(unapplied_cash),
            "net_balance": self._format_money(net_balance),
            "oldest_due_date": row["oldest_due_date"],
            "max_days_past_due": row["max_days_past_due_value"],
            "credit_hold": row["credit_hold"],
            "invoice_eligible": row["invoice_eligible"],
        }

    def _include_balance_row(self, row: dict[str, Any], filters: ARReportFilters) -> bool:
        if filters.include_zero_balance:
            return True
        if row["total_open_amount_value"] != ZERO_MONEY:
            return True
        return filters.include_unapplied_cash and row["unapplied_cash_amount_value"] != ZERO_MONEY

    def _aging_totals(
        self,
        rows: list[dict[str, Any]],
        filters: ARReportFilters,
        as_of_date: str,
    ) -> dict[str, Any]:
        grouped = self._empty_aging_totals_by_currency()
        for row in rows:
            currency_totals = grouped.setdefault(row["currency"], self._empty_aging_currency_total(row["currency"]))
            amount = self._parse_money(row["open_amount"])
            if row["aging_bucket"] == "Current":
                currency_totals["current_amount_value"] += amount
            elif row["aging_bucket"] == "1-30":
                currency_totals["bucket_1_30_amount_value"] += amount
            elif row["aging_bucket"] == "31-60":
                currency_totals["bucket_31_60_amount_value"] += amount
            elif row["aging_bucket"] == "61-90":
                currency_totals["bucket_61_90_amount_value"] += amount
            else:
                currency_totals["bucket_over_90_amount_value"] += amount
            currency_totals["total_open_amount_value"] += amount
            currency_totals["invoice_ids"].add(row["invoice_id"])
            currency_totals["customer_ids"].add(row["customer_id"])
        by_currency = [self._finalize_aging_currency_total(item, as_of_date, filters) for item in grouped.values()]
        by_currency.sort(key=lambda item: item["currency"])
        return {"by_currency": by_currency, "single": self._single_aging_totals(by_currency, filters, as_of_date)}

    def _customer_balance_totals(
        self,
        rows: list[dict[str, Any]],
        filters: ARReportFilters,
        as_of_date: str,
    ) -> dict[str, Any]:
        grouped: dict[str, dict[str, Any]] = {}
        for row in rows:
            currency_totals = grouped.setdefault(row["currency"], self._empty_balance_currency_total(row["currency"]))
            currency_totals["customer_ids"].add(row["customer_id"])
            currency_totals["open_invoice_count"] += int(row["open_invoice_count"])
            currency_totals["total_open_amount_value"] += self._parse_money(row["total_open_amount"])
            currency_totals["total_current_amount_value"] += self._parse_money(row["current_amount"])
            currency_totals["total_past_due_amount_value"] += self._parse_money(row["past_due_amount"])
            currency_totals["total_unapplied_cash_amount_value"] += self._parse_money(row["unapplied_cash_amount"])
            currency_totals["total_net_balance_value"] += self._parse_money(row["net_balance"])
            if row["credit_hold"]:
                currency_totals["credit_hold_customer_ids"].add(row["customer_id"])
        by_currency = [self._finalize_balance_currency_total(item, as_of_date, filters) for item in grouped.values()]
        by_currency.sort(key=lambda item: item["currency"])
        return {"by_currency": by_currency, "single": self._single_balance_totals(by_currency, filters, as_of_date)}

    def _empty_aging_totals_by_currency(self) -> dict[str, dict[str, Any]]:
        return {}

    def _empty_aging_currency_total(self, currency: str) -> dict[str, Any]:
        return {
            "currency": currency,
            "current_amount_value": ZERO_MONEY,
            "bucket_1_30_amount_value": ZERO_MONEY,
            "bucket_31_60_amount_value": ZERO_MONEY,
            "bucket_61_90_amount_value": ZERO_MONEY,
            "bucket_over_90_amount_value": ZERO_MONEY,
            "total_open_amount_value": ZERO_MONEY,
            "invoice_ids": set(),
            "customer_ids": set(),
        }

    def _finalize_aging_currency_total(
        self,
        totals: dict[str, Any],
        as_of_date: str,
        filters: ARReportFilters,
    ) -> dict[str, Any]:
        return {
            "as_of_date": as_of_date,
            "currency": totals["currency"],
            "current_amount": self._format_money(totals["current_amount_value"]),
            "bucket_1_30_amount": self._format_money(totals["bucket_1_30_amount_value"]),
            "bucket_31_60_amount": self._format_money(totals["bucket_31_60_amount_value"]),
            "bucket_61_90_amount": self._format_money(totals["bucket_61_90_amount_value"]),
            "bucket_over_90_amount": self._format_money(totals["bucket_over_90_amount_value"]),
            "total_open_amount": self._format_money(totals["total_open_amount_value"]),
            "invoice_count": len(totals["invoice_ids"]),
            "customer_count": len(totals["customer_ids"]),
            "generated_at": "",
            "filters_applied": self._filters_applied(filters),
        }

    def _empty_balance_currency_total(self, currency: str) -> dict[str, Any]:
        return {
            "currency": currency,
            "customer_ids": set(),
            "open_invoice_count": 0,
            "total_open_amount_value": ZERO_MONEY,
            "total_current_amount_value": ZERO_MONEY,
            "total_past_due_amount_value": ZERO_MONEY,
            "total_unapplied_cash_amount_value": ZERO_MONEY,
            "total_net_balance_value": ZERO_MONEY,
            "credit_hold_customer_ids": set(),
        }

    def _finalize_balance_currency_total(
        self,
        totals: dict[str, Any],
        as_of_date: str,
        filters: ARReportFilters,
    ) -> dict[str, Any]:
        return {
            "as_of_date": as_of_date,
            "currency": totals["currency"],
            "customer_count": len(totals["customer_ids"]),
            "open_invoice_count": totals["open_invoice_count"],
            "total_open_amount": self._format_money(totals["total_open_amount_value"]),
            "total_current_amount": self._format_money(totals["total_current_amount_value"]),
            "total_past_due_amount": self._format_money(totals["total_past_due_amount_value"]),
            "total_unapplied_cash_amount": self._format_money(totals["total_unapplied_cash_amount_value"]),
            "total_net_balance": self._format_money(totals["total_net_balance_value"]),
            "credit_hold_customer_count": len(totals["credit_hold_customer_ids"]),
            "generated_at": "",
            "filters_applied": self._filters_applied(filters),
        }

    def _single_aging_totals(
        self,
        by_currency: list[dict[str, Any]],
        filters: ARReportFilters,
        as_of_date: str,
    ) -> dict[str, Any]:
        empty = {
            "as_of_date": as_of_date,
            "currency": filters.currency or "",
            "current_amount": "0.00",
            "bucket_1_30_amount": "0.00",
            "bucket_31_60_amount": "0.00",
            "bucket_61_90_amount": "0.00",
            "bucket_over_90_amount": "0.00",
            "total_open_amount": "0.00",
            "invoice_count": 0,
            "customer_count": 0,
        }
        return by_currency[0] | {"generated_at": "", "filters_applied": self._filters_applied(filters)} if len(by_currency) == 1 else empty

    def _single_balance_totals(
        self,
        by_currency: list[dict[str, Any]],
        filters: ARReportFilters,
        as_of_date: str,
    ) -> dict[str, Any]:
        empty = {
            "as_of_date": as_of_date,
            "currency": filters.currency or "",
            "customer_count": 0,
            "open_invoice_count": 0,
            "total_open_amount": "0.00",
            "total_current_amount": "0.00",
            "total_past_due_amount": "0.00",
            "total_unapplied_cash_amount": "0.00",
            "total_net_balance": "0.00",
            "credit_hold_customer_count": 0,
        }
        return by_currency[0] | {"generated_at": "", "filters_applied": self._filters_applied(filters)} if len(by_currency) == 1 else empty

    def _read_customers_by_id(self) -> dict[str, dict[str, Any]]:
        return {customer["customer_id"]: customer for customer in self._read_customers()}

    def _read_customers(self) -> list[dict[str, Any]]:
        rows = read_erp_csv(self.customers_path)
        return [self._normalize_customer(row) for row in rows]

    def _read_invoices(self) -> list[dict[str, str]]:
        return [{field: str(row.get(field, "")) for field in AR_INVOICE_FIELDS} for row in read_erp_csv(self.invoices_path)]

    def _read_cash_receipts(self) -> list[dict[str, str]]:
        return [
            {field: str(row.get(field, "")) for field in CASH_RECEIPT_FIELDS}
            for row in read_erp_csv(self.cash_receipts_path)
        ]

    def _normalize_customer(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = {field: str(row.get(field, "")) for field in CUSTOMER_FIELDS}
        normalized["default_currency"] = normalized["default_currency"].upper()
        return normalized

    def _empty_customer(self, source: dict[str, str]) -> dict[str, Any]:
        return {
            "customer_id": source.get("customer_id", ""),
            "customer_number": source.get("customer_number", ""),
            "customer_name": "",
            "status": "",
            "default_currency": source.get("currency", ""),
            "credit_limit": "0.00",
        }

    def _last_posted_receipt_dates(self) -> dict[tuple[str, str], str]:
        latest: dict[tuple[str, str], str] = {}
        for receipt in self._read_cash_receipts():
            if receipt["status"] != "Posted":
                continue
            key = (receipt["customer_id"], receipt["currency"])
            if receipt["receipt_date"] and receipt["receipt_date"] > latest.get(key, ""):
                latest[key] = receipt["receipt_date"]
        return latest

    def _unapplied_cash_by_customer_currency(
        self,
        filters: ARReportFilters,
    ) -> dict[tuple[str, str], dict[str, Any]]:
        grouped: dict[tuple[str, str], dict[str, Any]] = {}
        if self.cash_receipts_service is not None:
            self.cash_receipts_service.unapplied_cash(filters.customer_id or filters.customer_number)
        for receipt in self._read_cash_receipts():
            if receipt["status"] != "Posted":
                continue
            if filters.currency and receipt["currency"].lower() != filters.currency.lower():
                continue
            unapplied = self._parse_money(receipt["unapplied_amount"])
            if unapplied <= ZERO_MONEY:
                continue
            key = (receipt["customer_id"], receipt["currency"])
            row = grouped.setdefault(
                key,
                {
                    "customer_id": receipt["customer_id"],
                    "customer_number": receipt["customer_number"],
                    "currency": receipt["currency"],
                    "unapplied_cash_amount_value": ZERO_MONEY,
                },
            )
            row["unapplied_cash_amount_value"] += unapplied
        return grouped

    def _customer_matches_filters(self, customer: dict[str, Any], filters: ARReportFilters) -> bool:
        if filters.customer_id and customer["customer_id"].lower() != filters.customer_id.lower():
            return False
        if filters.customer_number and customer["customer_number"].lower() != filters.customer_number.lower():
            return False
        if filters.customer_status and customer["status"].lower() != filters.customer_status.lower():
            return False
        return True

    def _validate_filters(self, filters: ARReportFilters, *, require_valid_bucket: bool) -> None:
        if filters.as_of_date and self._parse_date(filters.as_of_date) is None:
            raise HTTPException(
                status_code=422,
                detail={
                    "field": "as_of_date",
                    "code": "invalid_date",
                    "message": "As Of Date must use YYYY-MM-DD.",
                },
            )
        if require_valid_bucket and filters.aging_bucket and filters.aging_bucket not in AGING_BUCKETS:
            raise HTTPException(
                status_code=422,
                detail={
                    "field": "aging_bucket",
                    "code": "invalid_aging_bucket",
                    "message": "Aging bucket must be Current, 1-30, 31-60, 61-90, or Over 90.",
                },
            )

    def _as_of_date(self, filters: ARReportFilters) -> date:
        return self._parse_date(filters.as_of_date) or date.today()

    def _days_past_due(self, due_date: str, as_of: date) -> int:
        parsed_due = self._parse_date(due_date)
        if not parsed_due:
            return 0
        return max((as_of - parsed_due).days, 0)

    def _aging_bucket(self, due_date: str, as_of: date) -> str:
        days = self._days_past_due(due_date, as_of)
        if days <= 0:
            return "Current"
        if days <= 30:
            return "1-30"
        if days <= 60:
            return "31-60"
        if days <= 90:
            return "61-90"
        return "Over 90"

    def _filters_applied(self, filters: ARReportFilters) -> dict[str, Any]:
        applied = {}
        for field in [
            "as_of_date",
            "customer_id",
            "customer_number",
            "customer_status",
            "currency",
            "aging_bucket",
        ]:
            value = getattr(filters, field)
            if value:
                applied[field] = value
        if filters.include_zero_balance:
            applied["include_zero_balance"] = True
        if filters.include_unapplied_cash:
            applied["include_unapplied_cash"] = True
        return applied

    def _parse_date(self, value: str) -> date | None:
        if not value:
            return None
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            return None

    def _parse_money(self, value: Any) -> Decimal:
        try:
            return Decimal(str(value or "0")).quantize(ZERO_MONEY)
        except (InvalidOperation, ValueError):
            return ZERO_MONEY

    def _format_money(self, value: Decimal) -> str:
        return format(value.quantize(ZERO_MONEY), "f")
