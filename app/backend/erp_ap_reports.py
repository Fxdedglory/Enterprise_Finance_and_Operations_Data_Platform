"""Accounts Payable read-only reporting services."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.backend.erp_ap_invoices import AP_INVOICE_FIELDS, APInvoicesService
from app.backend.erp_payment_runs import (
    PAYMENT_RUN_FIELDS,
    PAYMENT_RUN_LINE_FIELDS,
    PaymentRunsService,
)
from app.backend.erp_vendors import (
    TRANSACTION_ELIGIBLE_STATUSES,
    VENDOR_FIELDS,
    VendorManagementService,
)
from app.backend.erp_workflow import ERP_DATA_ROOT, normalize_timestamp, read_erp_csv

ZERO_MONEY = Decimal("0.00")
AGING_BUCKETS = ["Current", "1-30", "31-60", "61-90", "Over 90"]
NON_POSTED_AP_STATUSES = {
    "Draft",
    "Pending Match",
    "Match Exception",
    "Pending Approval",
    "Approved",
    "Rejected",
    "Voided",
}
PAYMENT_EFFECT_STATUSES = {"Scheduled", "Paid"}


@dataclass(frozen=True)
class APReportFilters:
    as_of_date: str = ""
    vendor_id: str = ""
    vendor_number: str = ""
    vendor_status: str = ""
    currency: str = ""
    aging_bucket: str = ""
    payment_status: str = ""
    include_zero_balance: bool = False
    include_scheduled_payments: bool = True


class APReportsService:
    def __init__(
        self,
        *,
        vendors_path: Path = ERP_DATA_ROOT / "vendors.csv",
        invoices_path: Path = ERP_DATA_ROOT / "ap_invoices.csv",
        invoice_lines_path: Path = ERP_DATA_ROOT / "ap_invoice_lines.csv",
        invoice_matches_path: Path = ERP_DATA_ROOT / "ap_invoice_matches.csv",
        payment_runs_path: Path = ERP_DATA_ROOT / "payment_runs.csv",
        payment_run_lines_path: Path = ERP_DATA_ROOT / "payment_run_lines.csv",
        vendor_management_service: VendorManagementService | None = None,
        ap_invoices_service: APInvoicesService | None = None,
        payment_runs_service: PaymentRunsService | None = None,
    ) -> None:
        self.vendors_path = vendors_path
        self.invoices_path = invoices_path
        self.invoice_lines_path = invoice_lines_path
        self.invoice_matches_path = invoice_matches_path
        self.payment_runs_path = payment_runs_path
        self.payment_run_lines_path = payment_run_lines_path
        self.vendor_management_service = vendor_management_service
        self.ap_invoices_service = ap_invoices_service
        self.payment_runs_service = payment_runs_service

    def build_ap_aging_report(self, filters: APReportFilters | None = None) -> dict[str, Any]:
        active_filters = filters or APReportFilters()
        as_of = self._as_of_date(active_filters)
        self._validate_filters(active_filters, require_valid_bucket=True)

        vendors = self._read_vendors_by_id()
        payment_effects = self._payment_effects_by_invoice(as_of)
        rows = []
        for invoice in self._posted_invoice_rows(active_filters, as_of):
            vendor = vendors.get(invoice["vendor_id"], self._empty_vendor(invoice))
            if not self._vendor_matches_filters(vendor, active_filters):
                continue
            row = self._aging_row(invoice, vendor, as_of, payment_effects, active_filters)
            if active_filters.aging_bucket and row["aging_bucket"].lower() != active_filters.aging_bucket.lower():
                continue
            if not active_filters.include_zero_balance and self._parse_money(row["open_amount"]) <= ZERO_MONEY:
                continue
            rows.append(row)

        rows.sort(key=lambda row: (row["currency"], row["vendor_number"], row["due_date"], row["invoice_number"]))
        totals = self._aging_totals(rows, active_filters, as_of.isoformat())
        return {
            "report": "AP Aging",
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

    def build_vendor_balance_report(self, filters: APReportFilters | None = None) -> dict[str, Any]:
        active_filters = filters or APReportFilters()
        as_of = self._as_of_date(active_filters)
        self._validate_filters(active_filters, require_valid_bucket=False)

        vendors = self._read_vendors_by_id()
        payment_effects = self._payment_effects_by_invoice(as_of)
        grouped: dict[tuple[str, str], dict[str, Any]] = {}
        for invoice in self._posted_invoice_rows(active_filters, as_of):
            vendor = vendors.get(invoice["vendor_id"], self._empty_vendor(invoice))
            if not self._vendor_matches_filters(vendor, active_filters):
                continue
            row = self._aging_row(invoice, vendor, as_of, payment_effects, active_filters)
            open_amount = self._parse_money(row["open_amount"])
            if not active_filters.include_zero_balance and open_amount <= ZERO_MONEY:
                continue
            key = (vendor["vendor_id"], row["currency"])
            grouped_row = grouped.setdefault(key, self._empty_vendor_balance_row(vendor, row["currency"]))
            grouped_row["invoice_count_value"] += 1
            if open_amount > ZERO_MONEY:
                grouped_row["open_invoice_count_value"] += 1
            grouped_row["total_invoice_amount_value"] += self._parse_money(row["total_amount"])
            grouped_row["total_open_amount_value"] += open_amount
            grouped_row["scheduled_payment_amount_value"] += self._parse_money(row["scheduled_amount"])
            grouped_row["paid_amount_value"] += self._parse_money(row["paid_amount"])
            if row["aging_bucket"] == "Current":
                grouped_row["current_amount_value"] += open_amount
            else:
                grouped_row["past_due_amount_value"] += open_amount
            grouped_row["max_days_past_due_value"] = max(
                grouped_row["max_days_past_due_value"],
                int(row["days_past_due"]),
            )
            due_date = row["due_date"]
            if due_date and (not grouped_row["oldest_due_date"] or due_date < grouped_row["oldest_due_date"]):
                grouped_row["oldest_due_date"] = due_date

        rows = [
            self._finalize_vendor_balance_row(row)
            for row in grouped.values()
            if self._include_vendor_balance_row(row, active_filters)
        ]
        rows.sort(key=lambda row: (row["currency"], row["vendor_number"]))
        totals = self._vendor_balance_totals(rows, active_filters, as_of.isoformat())
        return {
            "report": "Vendor Balances",
            "status": "ok",
            "rows": rows,
            "row_count": len(rows),
            **totals["single"],
            "totals_by_currency": totals["by_currency"],
            "multi_currency_behavior": "Totals are grouped by currency; vendor rows are separated by vendor and currency.",
            "generated_at": normalize_timestamp(),
            "as_of_date": as_of.isoformat(),
            "filters_applied": self._filters_applied(active_filters),
        }

    def open_ap_invoice_balances(self, filters: APReportFilters | None = None) -> list[dict[str, Any]]:
        active_filters = filters or APReportFilters()
        return self.build_ap_aging_report(active_filters)["rows"]

    def vendor_open_balance(self, vendor_id_or_number: str, filters: APReportFilters | None = None) -> dict[str, Any]:
        lookup = vendor_id_or_number.strip()
        active_filters = filters or APReportFilters()
        merged_filters = APReportFilters(
            as_of_date=active_filters.as_of_date,
            vendor_id=active_filters.vendor_id or lookup,
            vendor_number=active_filters.vendor_number,
            vendor_status=active_filters.vendor_status,
            currency=active_filters.currency,
            aging_bucket=active_filters.aging_bucket,
            payment_status=active_filters.payment_status,
            include_zero_balance=True,
            include_scheduled_payments=active_filters.include_scheduled_payments,
        )
        rows = self.build_vendor_balance_report(merged_filters)["rows"]
        if not rows and lookup:
            merged_filters = APReportFilters(
                as_of_date=active_filters.as_of_date,
                vendor_id=active_filters.vendor_id,
                vendor_number=active_filters.vendor_number or lookup,
                vendor_status=active_filters.vendor_status,
                currency=active_filters.currency,
                aging_bucket=active_filters.aging_bucket,
                payment_status=active_filters.payment_status,
                include_zero_balance=True,
                include_scheduled_payments=active_filters.include_scheduled_payments,
            )
            rows = self.build_vendor_balance_report(merged_filters)["rows"]
        total_open = sum((self._parse_money(row["total_open_amount"]) for row in rows), ZERO_MONEY)
        return {
            "vendor_id_or_number": vendor_id_or_number,
            "open_balance": self._format_money(total_open),
            "row_count": len(rows),
            "rows": rows,
        }

    def ap_aging_inputs(self, filters: APReportFilters | None = None) -> list[dict[str, Any]]:
        return self.open_ap_invoice_balances(filters)

    def vendor_balance_reporting(self, vendor_id_or_number: str, filters: APReportFilters | None = None) -> dict[str, Any]:
        return self.vendor_open_balance(vendor_id_or_number, filters)

    def _posted_invoice_rows(self, filters: APReportFilters, as_of: date) -> list[dict[str, str]]:
        helper_ids: set[str] = set()
        if self.ap_invoices_service is not None and not filters.include_zero_balance:
            helper_ids = {row["ap_invoice_id"] for row in self.ap_invoices_service.ap_aging_inputs()}

        rows = []
        for invoice in self._read_invoices():
            if invoice["status"] != "Posted":
                continue
            if invoice["status"] in NON_POSTED_AP_STATUSES:
                continue
            if helper_ids and invoice["ap_invoice_id"] not in helper_ids:
                continue
            if filters.currency and invoice["currency"].lower() != filters.currency.lower():
                continue
            if filters.payment_status and invoice["payment_status"].lower() != filters.payment_status.lower():
                continue
            invoice_date = self._parse_date(invoice["invoice_date"])
            if invoice_date and invoice_date > as_of:
                continue
            rows.append(invoice)
        return rows

    def _aging_row(
        self,
        invoice: dict[str, str],
        vendor: dict[str, Any],
        as_of: date,
        payment_effects: dict[str, dict[str, Any]],
        filters: APReportFilters,
    ) -> dict[str, Any]:
        total_amount = self._parse_money(invoice["total_amount"])
        effect = payment_effects.get(invoice["ap_invoice_id"], self._empty_payment_effect())
        paid_amount = effect["paid_amount_value"]
        if invoice["payment_status"] == "Paid" and paid_amount <= ZERO_MONEY:
            paid_amount = total_amount
        open_amount = max(total_amount - paid_amount, ZERO_MONEY)
        scheduled_amount = effect["scheduled_amount_value"] if filters.include_scheduled_payments else ZERO_MONEY
        vendor_status = vendor["status"]
        return {
            "vendor_id": vendor["vendor_id"],
            "vendor_number": vendor["vendor_number"],
            "vendor_name": vendor["vendor_name"],
            "vendor_status": vendor_status,
            "ap_invoice_id": invoice["ap_invoice_id"],
            "invoice_number": invoice["invoice_number"],
            "vendor_invoice_number": invoice["vendor_invoice_number"],
            "invoice_date": invoice["invoice_date"],
            "due_date": invoice["due_date"],
            "payment_terms": invoice["payment_terms"],
            "currency": invoice["currency"],
            "total_amount": self._format_money(total_amount),
            "paid_amount": self._format_money(paid_amount),
            "scheduled_amount": self._format_money(scheduled_amount),
            "open_amount": self._format_money(open_amount),
            "payment_status": invoice["payment_status"],
            "days_past_due": self._days_past_due(invoice["due_date"], as_of),
            "aging_bucket": self._aging_bucket(invoice["due_date"], as_of),
            "last_payment_run_date": effect["last_payment_run_date"],
            "last_payment_reference": effect["last_payment_reference"],
            "on_hold_or_blocked_vendor": vendor_status in {"On Hold", "Blocked"},
        }

    def _empty_vendor_balance_row(self, vendor: dict[str, Any], currency: str) -> dict[str, Any]:
        blocked_or_on_hold = vendor["status"] in {"On Hold", "Blocked"}
        return {
            "vendor_id": vendor["vendor_id"],
            "vendor_number": vendor["vendor_number"],
            "vendor_name": vendor["vendor_name"],
            "vendor_status": vendor["status"],
            "default_currency": vendor["default_currency"],
            "payment_terms": vendor["payment_terms"],
            "currency": currency,
            "invoice_count_value": 0,
            "open_invoice_count_value": 0,
            "total_invoice_amount_value": ZERO_MONEY,
            "total_open_amount_value": ZERO_MONEY,
            "current_amount_value": ZERO_MONEY,
            "past_due_amount_value": ZERO_MONEY,
            "scheduled_payment_amount_value": ZERO_MONEY,
            "paid_amount_value": ZERO_MONEY,
            "oldest_due_date": "",
            "max_days_past_due_value": 0,
            "blocked_or_on_hold": blocked_or_on_hold,
            "payment_eligible": vendor["status"] in TRANSACTION_ELIGIBLE_STATUSES,
        }

    def _finalize_vendor_balance_row(self, row: dict[str, Any]) -> dict[str, Any]:
        return {
            "vendor_id": row["vendor_id"],
            "vendor_number": row["vendor_number"],
            "vendor_name": row["vendor_name"],
            "vendor_status": row["vendor_status"],
            "default_currency": row["default_currency"],
            "payment_terms": row["payment_terms"],
            "currency": row["currency"],
            "open_invoice_count": row["open_invoice_count_value"],
            "invoice_count": row["invoice_count_value"],
            "total_invoice_amount": self._format_money(row["total_invoice_amount_value"]),
            "total_open_amount": self._format_money(row["total_open_amount_value"]),
            "current_amount": self._format_money(row["current_amount_value"]),
            "past_due_amount": self._format_money(row["past_due_amount_value"]),
            "scheduled_payment_amount": self._format_money(row["scheduled_payment_amount_value"]),
            "paid_amount": self._format_money(row["paid_amount_value"]),
            "net_payable_balance": self._format_money(row["total_open_amount_value"]),
            "oldest_due_date": row["oldest_due_date"],
            "max_days_past_due": row["max_days_past_due_value"],
            "blocked_or_on_hold": row["blocked_or_on_hold"],
            "payment_eligible": row["payment_eligible"],
        }

    def _include_vendor_balance_row(self, row: dict[str, Any], filters: APReportFilters) -> bool:
        if filters.include_zero_balance:
            return True
        return row["total_open_amount_value"] > ZERO_MONEY

    def _aging_totals(
        self,
        rows: list[dict[str, Any]],
        filters: APReportFilters,
        as_of_date: str,
    ) -> dict[str, Any]:
        grouped: dict[str, dict[str, Any]] = {}
        for row in rows:
            currency_totals = grouped.setdefault(row["currency"], self._empty_aging_currency_total(row["currency"]))
            open_amount = self._parse_money(row["open_amount"])
            if row["aging_bucket"] == "Current":
                currency_totals["current_amount_value"] += open_amount
            elif row["aging_bucket"] == "1-30":
                currency_totals["bucket_1_30_amount_value"] += open_amount
            elif row["aging_bucket"] == "31-60":
                currency_totals["bucket_31_60_amount_value"] += open_amount
            elif row["aging_bucket"] == "61-90":
                currency_totals["bucket_61_90_amount_value"] += open_amount
            else:
                currency_totals["bucket_over_90_amount_value"] += open_amount
            currency_totals["total_open_amount_value"] += open_amount
            currency_totals["total_scheduled_amount_value"] += self._parse_money(row["scheduled_amount"])
            currency_totals["total_paid_amount_value"] += self._parse_money(row["paid_amount"])
            currency_totals["invoice_ids"].add(row["ap_invoice_id"])
            currency_totals["vendor_ids"].add(row["vendor_id"])
        by_currency = [self._finalize_aging_currency_total(item, as_of_date, filters) for item in grouped.values()]
        by_currency.sort(key=lambda item: item["currency"])
        return {"by_currency": by_currency, "single": self._single_aging_totals(by_currency, filters, as_of_date)}

    def _vendor_balance_totals(
        self,
        rows: list[dict[str, Any]],
        filters: APReportFilters,
        as_of_date: str,
    ) -> dict[str, Any]:
        grouped: dict[str, dict[str, Any]] = {}
        for row in rows:
            currency_totals = grouped.setdefault(row["currency"], self._empty_balance_currency_total(row["currency"]))
            currency_totals["vendor_ids"].add(row["vendor_id"])
            currency_totals["open_invoice_count"] += int(row["open_invoice_count"])
            currency_totals["total_invoice_amount_value"] += self._parse_money(row["total_invoice_amount"])
            currency_totals["total_open_amount_value"] += self._parse_money(row["total_open_amount"])
            currency_totals["total_current_amount_value"] += self._parse_money(row["current_amount"])
            currency_totals["total_past_due_amount_value"] += self._parse_money(row["past_due_amount"])
            currency_totals["total_scheduled_payment_amount_value"] += self._parse_money(
                row["scheduled_payment_amount"]
            )
            currency_totals["total_paid_amount_value"] += self._parse_money(row["paid_amount"])
            currency_totals["total_net_payable_balance_value"] += self._parse_money(row["net_payable_balance"])
            if row["blocked_or_on_hold"]:
                currency_totals["blocked_or_on_hold_vendor_ids"].add(row["vendor_id"])
        by_currency = [self._finalize_balance_currency_total(item, as_of_date, filters) for item in grouped.values()]
        by_currency.sort(key=lambda item: item["currency"])
        return {"by_currency": by_currency, "single": self._single_balance_totals(by_currency, filters, as_of_date)}

    def _empty_aging_currency_total(self, currency: str) -> dict[str, Any]:
        return {
            "currency": currency,
            "current_amount_value": ZERO_MONEY,
            "bucket_1_30_amount_value": ZERO_MONEY,
            "bucket_31_60_amount_value": ZERO_MONEY,
            "bucket_61_90_amount_value": ZERO_MONEY,
            "bucket_over_90_amount_value": ZERO_MONEY,
            "total_open_amount_value": ZERO_MONEY,
            "total_scheduled_amount_value": ZERO_MONEY,
            "total_paid_amount_value": ZERO_MONEY,
            "invoice_ids": set(),
            "vendor_ids": set(),
        }

    def _finalize_aging_currency_total(
        self,
        totals: dict[str, Any],
        as_of_date: str,
        filters: APReportFilters,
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
            "total_scheduled_amount": self._format_money(totals["total_scheduled_amount_value"]),
            "total_paid_amount": self._format_money(totals["total_paid_amount_value"]),
            "invoice_count": len(totals["invoice_ids"]),
            "vendor_count": len(totals["vendor_ids"]),
            "generated_at": "",
            "filters_applied": self._filters_applied(filters),
        }

    def _empty_balance_currency_total(self, currency: str) -> dict[str, Any]:
        return {
            "currency": currency,
            "vendor_ids": set(),
            "open_invoice_count": 0,
            "total_invoice_amount_value": ZERO_MONEY,
            "total_open_amount_value": ZERO_MONEY,
            "total_current_amount_value": ZERO_MONEY,
            "total_past_due_amount_value": ZERO_MONEY,
            "total_scheduled_payment_amount_value": ZERO_MONEY,
            "total_paid_amount_value": ZERO_MONEY,
            "total_net_payable_balance_value": ZERO_MONEY,
            "blocked_or_on_hold_vendor_ids": set(),
        }

    def _finalize_balance_currency_total(
        self,
        totals: dict[str, Any],
        as_of_date: str,
        filters: APReportFilters,
    ) -> dict[str, Any]:
        return {
            "as_of_date": as_of_date,
            "currency": totals["currency"],
            "vendor_count": len(totals["vendor_ids"]),
            "open_invoice_count": totals["open_invoice_count"],
            "total_invoice_amount": self._format_money(totals["total_invoice_amount_value"]),
            "total_open_amount": self._format_money(totals["total_open_amount_value"]),
            "total_current_amount": self._format_money(totals["total_current_amount_value"]),
            "total_past_due_amount": self._format_money(totals["total_past_due_amount_value"]),
            "total_scheduled_payment_amount": self._format_money(
                totals["total_scheduled_payment_amount_value"]
            ),
            "total_paid_amount": self._format_money(totals["total_paid_amount_value"]),
            "total_net_payable_balance": self._format_money(totals["total_net_payable_balance_value"]),
            "blocked_or_on_hold_vendor_count": len(totals["blocked_or_on_hold_vendor_ids"]),
            "generated_at": "",
            "filters_applied": self._filters_applied(filters),
        }

    def _single_aging_totals(
        self,
        by_currency: list[dict[str, Any]],
        filters: APReportFilters,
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
            "total_scheduled_amount": "0.00",
            "total_paid_amount": "0.00",
            "invoice_count": 0,
            "vendor_count": 0,
        }
        if len(by_currency) == 1:
            return by_currency[0] | {"generated_at": "", "filters_applied": self._filters_applied(filters)}
        return empty

    def _single_balance_totals(
        self,
        by_currency: list[dict[str, Any]],
        filters: APReportFilters,
        as_of_date: str,
    ) -> dict[str, Any]:
        empty = {
            "as_of_date": as_of_date,
            "currency": filters.currency or "",
            "vendor_count": 0,
            "open_invoice_count": 0,
            "total_invoice_amount": "0.00",
            "total_open_amount": "0.00",
            "total_current_amount": "0.00",
            "total_past_due_amount": "0.00",
            "total_scheduled_payment_amount": "0.00",
            "total_paid_amount": "0.00",
            "total_net_payable_balance": "0.00",
            "blocked_or_on_hold_vendor_count": 0,
        }
        if len(by_currency) == 1:
            return by_currency[0] | {"generated_at": "", "filters_applied": self._filters_applied(filters)}
        return empty

    def _payment_effects_by_invoice(self, as_of: date) -> dict[str, dict[str, Any]]:
        if self.payment_runs_service is not None:
            self.payment_runs_service.list_cash_management_obligations()
        runs = {
            run["payment_run_id"]: run
            for run in self._read_payment_runs()
            if run["status"] in PAYMENT_EFFECT_STATUSES
            and (not self._parse_date(run["payment_date"]) or self._parse_date(run["payment_date"]) <= as_of)
        }
        effects: dict[str, dict[str, Any]] = {}
        for line in self._read_payment_run_lines():
            run = runs.get(line["payment_run_id"])
            if not run:
                continue
            effect = effects.setdefault(line["ap_invoice_id"], self._empty_payment_effect())
            amount = self._parse_money(line["net_payment_amount"] or line["payment_amount"])
            if run["status"] == "Scheduled":
                effect["scheduled_amount_value"] += amount
            elif run["status"] == "Paid":
                effect["paid_amount_value"] += amount
            payment_date = run["payment_date"]
            if payment_date and payment_date >= effect["last_payment_run_date"]:
                effect["last_payment_run_date"] = payment_date
                effect["last_payment_reference"] = run["payment_reference"]
        return effects

    def _empty_payment_effect(self) -> dict[str, Any]:
        return {
            "scheduled_amount_value": ZERO_MONEY,
            "paid_amount_value": ZERO_MONEY,
            "last_payment_run_date": "",
            "last_payment_reference": "",
        }

    def _read_vendors_by_id(self) -> dict[str, dict[str, Any]]:
        return {vendor["vendor_id"]: vendor for vendor in self._read_vendors()}

    def _read_vendors(self) -> list[dict[str, Any]]:
        return [self._normalize_vendor(row) for row in read_erp_csv(self.vendors_path)]

    def _read_invoices(self) -> list[dict[str, str]]:
        return [{field: str(row.get(field, "")) for field in AP_INVOICE_FIELDS} for row in read_erp_csv(self.invoices_path)]

    def _read_payment_runs(self) -> list[dict[str, str]]:
        return [
            {field: str(row.get(field, "")) for field in PAYMENT_RUN_FIELDS}
            for row in read_erp_csv(self.payment_runs_path)
        ]

    def _read_payment_run_lines(self) -> list[dict[str, str]]:
        return [
            {field: str(row.get(field, "")) for field in PAYMENT_RUN_LINE_FIELDS}
            for row in read_erp_csv(self.payment_run_lines_path)
        ]

    def _normalize_vendor(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = {field: str(row.get(field, "")) for field in VENDOR_FIELDS}
        normalized["default_currency"] = normalized["default_currency"].upper()
        return normalized

    def _empty_vendor(self, source: dict[str, str]) -> dict[str, Any]:
        return {
            "vendor_id": source.get("vendor_id", ""),
            "vendor_number": "",
            "vendor_name": "",
            "status": "",
            "default_currency": source.get("currency", ""),
            "payment_terms": source.get("payment_terms", ""),
        }

    def _vendor_matches_filters(self, vendor: dict[str, Any], filters: APReportFilters) -> bool:
        if filters.vendor_id and vendor["vendor_id"].lower() != filters.vendor_id.lower():
            return False
        if filters.vendor_number and vendor["vendor_number"].lower() != filters.vendor_number.lower():
            return False
        if filters.vendor_status and vendor["status"].lower() != filters.vendor_status.lower():
            return False
        return True

    def _validate_filters(self, filters: APReportFilters, *, require_valid_bucket: bool) -> None:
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

    def _as_of_date(self, filters: APReportFilters) -> date:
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

    def _filters_applied(self, filters: APReportFilters) -> dict[str, Any]:
        applied = {}
        for field in [
            "as_of_date",
            "vendor_id",
            "vendor_number",
            "vendor_status",
            "currency",
            "aging_bucket",
            "payment_status",
        ]:
            value = getattr(filters, field)
            if value:
                applied[field] = value
        if filters.include_zero_balance:
            applied["include_zero_balance"] = True
        if not filters.include_scheduled_payments:
            applied["include_scheduled_payments"] = False
        return applied

    def _parse_date(self, value: Any) -> date | None:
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
