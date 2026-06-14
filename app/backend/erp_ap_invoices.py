"""Accounts Payable invoice workflow with PO/receipt matching."""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_purchase_orders import PurchaseOrdersService
from app.backend.erp_receiving import ReceivingService
from app.backend.erp_vendors import VendorManagementService
from app.backend.erp_workflow import (
    ERP_DATA_ROOT,
    WORKFLOW_OPERATIONS_PATH,
    WorkflowContext,
    append_audit_event,
    build_commit_response,
    build_preview_response,
    create_audit_event,
    enforce_confirm_generation_header,
    normalize_timestamp,
    read_erp_csv,
    validation_error,
    write_erp_csv,
)

AP_INVOICE_FIELDS = [
    "ap_invoice_id",
    "invoice_number",
    "vendor_id",
    "vendor_invoice_number",
    "invoice_type",
    "po_id",
    "receipt_id",
    "invoice_date",
    "due_date",
    "posting_date",
    "period_id",
    "payment_terms",
    "currency",
    "subtotal_amount",
    "tax_amount",
    "shipping_amount",
    "total_amount",
    "status",
    "match_status",
    "approval_status",
    "payment_status",
    "hold_reason",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "rejection_reason",
    "posted_at",
    "posted_by",
    "voided_at",
    "voided_by",
    "void_reason",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

AP_INVOICE_LINE_FIELDS = [
    "ap_invoice_line_id",
    "ap_invoice_id",
    "po_line_id",
    "receipt_line_id",
    "line_number",
    "item_description",
    "category",
    "quantity_invoiced",
    "unit_price",
    "line_amount",
    "gl_account_code",
    "department",
    "project",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

AP_INVOICE_MATCH_FIELDS = [
    "match_id",
    "ap_invoice_id",
    "po_id",
    "receipt_id",
    "po_line_id",
    "receipt_line_id",
    "quantity_ordered",
    "quantity_received",
    "quantity_previously_invoiced",
    "quantity_invoiced",
    "unit_price_po",
    "unit_price_invoice",
    "amount_matched",
    "quantity_variance",
    "price_variance",
    "match_status",
    "created_at",
    "created_by",
    "source_workflow",
    "source_operation_id",
]

SOURCE_WORKFLOW = "AP Invoices"
NUMBERING_SEQUENCE_CODE = "AP_INVOICE"
DEFAULT_ACTOR = "ap.user@example.com"
ZERO_MONEY = Decimal("0.00")
ZERO_QUANTITY = Decimal("0")
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
INVOICE_TYPES = {"Non-PO", "PO-Backed"}
AP_INVOICE_STATUSES = {
    "Draft",
    "Pending Match",
    "Match Exception",
    "Pending Approval",
    "Approved",
    "Posted",
    "Rejected",
    "Voided",
    "Payment Scheduled",
    "Paid",
}
MATCH_STATUSES = {"Not Required", "Pending Match", "Matched", "Match Exception"}
PAYMENT_STATUSES = {"Not Scheduled", "Payment Scheduled", "Paid"}
IMMUTABLE_STATUSES = {"Posted", "Voided", "Payment Scheduled", "Paid"}
PAYMENT_ELIGIBLE_STATUSES = {"Posted"}


class APInvoiceLineRequest(BaseModel):
    po_line_id: str = ""
    receipt_line_id: str = ""
    item_description: str = ""
    category: str = "Services"
    quantity_invoiced: str = "1"
    unit_price: str = "0.00"
    line_amount: str = ""
    gl_account_code: str = ""
    department: str = ""
    project: str = ""
    memo: str = ""


class APInvoiceCreateRequest(BaseModel):
    invoice_number: str = ""
    vendor_id: str
    vendor_invoice_number: str
    invoice_type: str
    po_id: str = ""
    receipt_id: str = ""
    invoice_date: str
    due_date: str
    posting_date: str = ""
    period_id: str = ""
    payment_terms: str = "Net 30"
    currency: str = "USD"
    tax_code: str = ""
    tax_amount: str = "0.00"
    shipping_amount: str = "0.00"
    hold_reason: str = ""
    lines: list[APInvoiceLineRequest]
    actor: str = DEFAULT_ACTOR


class APInvoiceUpdateRequest(BaseModel):
    vendor_id: str
    vendor_invoice_number: str
    invoice_type: str
    po_id: str = ""
    receipt_id: str = ""
    invoice_date: str
    due_date: str
    posting_date: str = ""
    period_id: str = ""
    payment_terms: str = "Net 30"
    currency: str = "USD"
    tax_code: str = ""
    tax_amount: str = "0.00"
    shipping_amount: str = "0.00"
    hold_reason: str = ""
    lines: list[APInvoiceLineRequest]
    actor: str = DEFAULT_ACTOR


class APInvoiceActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    reason: str = ""
    posting_date: str = ""
    period_id: str = ""


class APInvoicesService:
    def __init__(
        self,
        *,
        invoices_path: Path = ERP_DATA_ROOT / "ap_invoices.csv",
        lines_path: Path = ERP_DATA_ROOT / "ap_invoice_lines.csv",
        matches_path: Path = ERP_DATA_ROOT / "ap_invoice_matches.csv",
        vendor_management_service: VendorManagementService | None = None,
        purchase_orders_service: PurchaseOrdersService | None = None,
        receiving_service: ReceivingService | None = None,
        accounts_service: ChartOfAccountsService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.invoices_path = invoices_path
        self.lines_path = lines_path
        self.matches_path = matches_path
        self.vendor_management_service = vendor_management_service or VendorManagementService(
            workflow_operations_path=workflow_operations_path
        )
        self.purchase_orders_service = purchase_orders_service or PurchaseOrdersService(
            vendor_management_service=self.vendor_management_service,
            workflow_operations_path=workflow_operations_path,
        )
        self.receiving_service = receiving_service or ReceivingService(
            purchase_orders_service=self.purchase_orders_service,
            workflow_operations_path=workflow_operations_path,
        )
        self.accounts_service = accounts_service or ChartOfAccountsService(
            workflow_operations_path=workflow_operations_path
        )
        self.fiscal_periods_service = fiscal_periods_service or FiscalPeriodsService(
            workflow_operations_path=workflow_operations_path
        )
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=invoices_path.parent,
            accounts_path=self.accounts_service.accounts_path,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_ap_invoice_files(self) -> None:
        if not self.invoices_path.exists():
            write_erp_csv(self.invoices_path, [], AP_INVOICE_FIELDS)
        if not self.lines_path.exists():
            write_erp_csv(self.lines_path, [], AP_INVOICE_LINE_FIELDS)
        if not self.matches_path.exists():
            write_erp_csv(self.matches_path, [], AP_INVOICE_MATCH_FIELDS)

    def list_ap_invoices(self) -> list[dict[str, Any]]:
        self.ensure_ap_invoice_files()
        lines_by_invoice = self._lines_by_invoice(self._read_lines_without_mutation())
        invoices = []
        for invoice in self._read_invoices_without_mutation():
            lines = lines_by_invoice.get(invoice["ap_invoice_id"], [])
            invoices.append(
                {
                    **invoice,
                    "line_count": len(lines),
                    "payment_eligible": self._is_payment_eligible_record(invoice),
                }
            )
        return sorted(invoices, key=lambda item: (item["invoice_date"], item["invoice_number"]))

    def get_ap_invoice(self, ap_invoice_id: str) -> dict[str, Any]:
        self.ensure_ap_invoice_files()
        invoice = self._find_invoice(self._read_invoices_without_mutation(), ap_invoice_id)
        if not invoice:
            raise HTTPException(status_code=404, detail=f"AP invoice not found: {ap_invoice_id}")
        lines = self._lines_for_invoice(self._read_lines_without_mutation(), invoice["ap_invoice_id"])
        matches = self._matches_for_invoice(self._read_matches_without_mutation(), invoice["ap_invoice_id"])
        return {
            **invoice,
            "lines": lines,
            "matches": matches,
            "line_count": len(lines),
            "payment_eligible": self._is_payment_eligible_record(invoice),
        }

    def is_invoice_payment_eligible(self, ap_invoice_id_or_number: str) -> bool:
        invoice = self._find_by_id_or_number(self._read_invoices_without_mutation(), ap_invoice_id_or_number)
        return bool(invoice and self._is_payment_eligible_record(invoice))

    def get_invoice_payment_snapshot(self, ap_invoice_id: str) -> dict[str, Any] | None:
        invoice = self._find_invoice(self._read_invoices_without_mutation(), ap_invoice_id)
        if not invoice:
            return None
        return {
            **self._public_invoice(invoice),
            "payment_eligible": self._is_payment_eligible_record(invoice),
        }

    def list_payment_candidate_invoices(self) -> list[dict[str, Any]]:
        invoices = []
        for invoice in self._read_invoices_without_mutation():
            if self._is_payment_eligible_record(invoice):
                invoices.append(
                    {
                        **self._public_invoice(invoice),
                        "payment_eligible": True,
                    }
                )
        return sorted(invoices, key=lambda item: (item["due_date"], item["invoice_number"]))

    def get_open_ap_invoice_balance(self, ap_invoice_id_or_number: str) -> dict[str, Any] | None:
        invoice = self._find_by_id_or_number(
            self._read_invoices_without_mutation(),
            ap_invoice_id_or_number,
        )
        if not invoice or not self._is_open_ap_invoice_record(invoice):
            return None
        return self._ap_open_balance_row(invoice)

    def vendor_open_balance(self, vendor_id_or_number: str) -> dict[str, Any]:
        lookup = vendor_id_or_number.strip().lower()
        open_invoices = [
            invoice
            for invoice in self._read_invoices_without_mutation()
            if self._is_open_ap_invoice_record(invoice) and (not lookup or invoice["vendor_id"].lower() == lookup)
        ]
        total = sum(
            (self._parse_decimal(invoice["total_amount"]) or ZERO_MONEY for invoice in open_invoices),
            ZERO_MONEY,
        )
        return {
            "vendor_id": open_invoices[0]["vendor_id"] if open_invoices else vendor_id_or_number,
            "open_balance": self._format_decimal(total),
            "invoice_count": len(open_invoices),
            "invoices": [self._ap_open_balance_row(invoice) for invoice in open_invoices],
        }

    def ap_aging_inputs(self) -> list[dict[str, Any]]:
        return [
            self._ap_open_balance_row(invoice)
            for invoice in self._read_invoices_without_mutation()
            if self._is_open_ap_invoice_record(invoice)
        ]

    def vendor_balance_reporting(self, vendor_id_or_number: str) -> dict[str, Any]:
        return self.vendor_open_balance(vendor_id_or_number)

    def update_invoice_payment_statuses(
        self,
        updates: dict[str, str],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        source_workflow: str,
    ) -> list[dict[str, Any]]:
        invoices = self._read_invoices_without_mutation()
        updated_records = []
        next_invoices = []
        for invoice in invoices:
            if invoice["ap_invoice_id"] in updates:
                updated = {
                    **invoice,
                    "payment_status": updates[invoice["ap_invoice_id"]],
                    "updated_at": timestamp,
                    "updated_by": actor,
                    "source_workflow": source_workflow,
                    "source_operation_id": operation_id,
                }
                updated_records.append(self._public_invoice(updated))
                next_invoices.append(updated)
            else:
                next_invoices.append(invoice)
        self._write_invoices(next_invoices)
        return updated_records

    def preview_create(self, request: APInvoiceCreateRequest) -> dict[str, Any]:
        invoices = self._read_invoices_without_mutation()
        record, lines = self._new_invoice(request)
        match_context = self._match_context(record, lines)
        matches = self._build_matches(record, lines, match_context, final_match=False)
        return self._preview(
            action="CREATE_AP_INVOICE",
            record=record,
            lines=lines,
            matches=matches,
            request_summary=self._create_request_summary(request),
            validation_errors=self._validate_create(record, lines, invoices, match_context),
        )

    def commit_create(
        self,
        request: APInvoiceCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_AP_INVOICE")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        invoices = self._read_invoices_without_mutation()
        lines = self._read_lines_without_mutation()
        matches = self._read_matches_without_mutation()
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        invoice = preview["preview"]["invoice"]
        preview_lines = preview["preview"]["lines"]
        preview_matches = preview["preview"]["matches"]
        context = self._context("CREATE_AP_INVOICE", preview["record_id"])
        result_summary = {
            **self._result_summary(invoice),
            **self._configuration_result_summary(preview),
        }
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=invoice["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        record = self._stamp_invoice(
            invoice,
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        stamped_lines = [
            self._stamp_line(
                line,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for line in preview_lines
        ]
        stamped_matches = [
            self._stamp_match(
                match,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
            )
            for match in preview_matches
        ]
        self._write_invoices([*invoices, record])
        self._write_lines([*lines, *stamped_lines])
        self._write_matches([*matches, *stamped_matches])
        numbering = self._consume_numbering_sequence(preview, actor, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "ap_invoice": record,
                "lines": stamped_lines,
                "matches": stamped_matches,
                "numbering_sequence": numbering,
            },
        )

    def preview_update(self, ap_invoice_id: str, request: APInvoiceUpdateRequest) -> dict[str, Any]:
        invoices = self._read_invoices_without_mutation()
        current = self._find_invoice(invoices, ap_invoice_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"AP invoice not found: {ap_invoice_id}")
        record, lines = self._updated_invoice(current, request)
        match_context = self._match_context(record, lines, exclude_invoice_id=current["ap_invoice_id"])
        matches = self._build_matches(record, lines, match_context, final_match=False)
        return self._preview(
            action="UPDATE_AP_INVOICE",
            record=record,
            lines=lines,
            matches=matches,
            status_before=current["status"],
            request_summary={"ap_invoice_id": ap_invoice_id, **request.model_dump()},
            validation_errors=self._validate_update(record, lines, invoices, current, match_context),
        )

    def commit_update(
        self,
        ap_invoice_id: str,
        request: APInvoiceUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_AP_INVOICE")
        preview = self.preview_update(ap_invoice_id, request)
        self._raise_for_invalid_preview(preview)

        invoices = self._read_invoices_without_mutation()
        current = self._find_invoice(invoices, ap_invoice_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"AP invoice not found: {ap_invoice_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        invoice = preview["preview"]["invoice"]
        context = self._context("UPDATE_AP_INVOICE", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=invoice["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(invoice),
            timestamp=timestamp,
        )
        record = self._stamp_invoice(
            {
                **invoice,
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        stamped_lines = [
            self._stamp_line(
                line,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for line in preview["preview"]["lines"]
        ]
        stamped_matches = [
            self._stamp_match(
                match,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
            )
            for match in preview["preview"]["matches"]
        ]
        self._replace_invoice(invoices, current["ap_invoice_id"], record)
        self._replace_invoice_lines(current["ap_invoice_id"], stamped_lines)
        self._replace_invoice_matches(current["ap_invoice_id"], stamped_matches)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"ap_invoice": record, "lines": stamped_lines, "matches": stamped_matches},
        )

    def preview_action(
        self,
        ap_invoice_id: str,
        action_key: str,
        request: APInvoiceActionRequest,
    ) -> dict[str, Any]:
        invoices = self._read_invoices_without_mutation()
        current = self._find_invoice(invoices, ap_invoice_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"AP invoice not found: {ap_invoice_id}")
        current_lines = self._lines_for_invoice(self._read_lines_without_mutation(), current["ap_invoice_id"])
        action = self._normalize_action(action_key)
        record = self._action_record(current, action, request)
        match_context = self._match_context(record, current_lines, exclude_invoice_id=current["ap_invoice_id"])
        final_match = action == "MATCH_AP_INVOICE"
        matches = self._build_matches(record, current_lines, match_context, final_match=final_match)
        if action == "MATCH_AP_INVOICE":
            match_exception = any(match["match_status"] == "Match Exception" for match in matches)
            record = {
                **record,
                "status": "Match Exception" if match_exception else "Pending Approval",
                "match_status": "Match Exception" if match_exception else "Matched",
                "approval_status": "Not Submitted" if match_exception else "Pending Approval",
            }
        return self._preview(
            action=action,
            record=record,
            lines=current_lines,
            matches=matches,
            status_before=current["status"],
            request_summary={"ap_invoice_id": ap_invoice_id, "action_key": action_key, **request.model_dump()},
            validation_errors=self._validate_action(current, record, action, request, current_lines, match_context),
        )

    def commit_action(
        self,
        ap_invoice_id: str,
        action_key: str,
        request: APInvoiceActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action = self._normalize_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_action(ap_invoice_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        invoices = self._read_invoices_without_mutation()
        current = self._find_invoice(invoices, ap_invoice_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"AP invoice not found: {ap_invoice_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        invoice = preview["preview"]["invoice"]
        context = self._context(action, current["ap_invoice_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=invoice["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(invoice),
            timestamp=timestamp,
        )
        record = self._stamp_invoice(
            {
                **invoice,
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        self._replace_invoice(invoices, current["ap_invoice_id"], record)
        stamped_matches = []
        if action == "MATCH_AP_INVOICE":
            stamped_matches = [
                self._stamp_match(
                    match,
                    timestamp=timestamp,
                    actor=actor,
                    operation_id=audit_event["operation_id"],
                )
                for match in preview["preview"]["matches"]
            ]
            self._replace_invoice_matches(current["ap_invoice_id"], stamped_matches)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"ap_invoice": record, "matches": stamped_matches},
        )

    def _read_invoices_without_mutation(self) -> list[dict[str, Any]]:
        if not self.invoices_path.exists():
            return []
        return [self._from_invoice_csv(row) for row in read_erp_csv(self.invoices_path)]

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.lines_path.exists():
            return []
        return [self._from_line_csv(row) for row in read_erp_csv(self.lines_path)]

    def _read_matches_without_mutation(self) -> list[dict[str, Any]]:
        if not self.matches_path.exists():
            return []
        return [self._from_match_csv(row) for row in read_erp_csv(self.matches_path)]

    def _write_invoices(self, invoices: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.invoices_path,
            [self._to_invoice_csv(invoice) for invoice in invoices],
            AP_INVOICE_FIELDS,
        )

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.lines_path,
            [self._to_line_csv(line) for line in lines],
            AP_INVOICE_LINE_FIELDS,
        )

    def _write_matches(self, matches: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.matches_path,
            [self._to_match_csv(match) for match in matches],
            AP_INVOICE_MATCH_FIELDS,
        )

    def _replace_invoice(self, invoices: list[dict[str, Any]], ap_invoice_id: str, record: dict[str, Any]) -> None:
        self._write_invoices(
            [record if invoice["ap_invoice_id"] == ap_invoice_id else invoice for invoice in invoices]
        )

    def _replace_invoice_lines(self, ap_invoice_id: str, replacement_lines: list[dict[str, Any]]) -> None:
        existing = [line for line in self._read_lines_without_mutation() if line["ap_invoice_id"] != ap_invoice_id]
        self._write_lines([*existing, *replacement_lines])

    def _replace_invoice_matches(self, ap_invoice_id: str, replacement_matches: list[dict[str, Any]]) -> None:
        existing = [
            match for match in self._read_matches_without_mutation() if match["ap_invoice_id"] != ap_invoice_id
        ]
        self._write_matches([*existing, *replacement_matches])

    def _new_invoice(self, request: APInvoiceCreateRequest) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.invoice_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="Accounts Payable",
            document_type="AP Invoice",
        )
        invoice_number = numbering["document_number"]
        ap_invoice_id = self._invoice_id(invoice_number)
        invoice_type = request.invoice_type.strip()
        match_status = "Pending Match" if invoice_type == "PO-Backed" else "Not Required"
        lines = self._build_lines(ap_invoice_id, request.lines)
        record = {
            "ap_invoice_id": ap_invoice_id,
            "invoice_number": invoice_number,
            "vendor_id": request.vendor_id.strip(),
            "vendor_invoice_number": request.vendor_invoice_number.strip(),
            "invoice_type": invoice_type,
            "po_id": request.po_id.strip(),
            "receipt_id": request.receipt_id.strip(),
            "invoice_date": request.invoice_date.strip(),
            "due_date": request.due_date.strip(),
            "posting_date": request.posting_date.strip(),
            "period_id": request.period_id.strip(),
            "payment_terms": request.payment_terms.strip(),
            "currency": request.currency.strip().upper(),
            "subtotal_amount": "0.00",
            "tax_amount": self._format_decimal(self._parse_decimal(request.tax_amount) or ZERO_MONEY),
            "shipping_amount": self._format_decimal(self._parse_decimal(request.shipping_amount) or ZERO_MONEY),
            "total_amount": "0.00",
            "status": "Draft",
            "match_status": match_status,
            "approval_status": "Not Submitted",
            "payment_status": "Not Scheduled",
            "hold_reason": request.hold_reason.strip(),
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "rejection_reason": "",
            "posted_at": "",
            "posted_by": "",
            "voided_at": "",
            "voided_by": "",
            "void_reason": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }
        record = self._record_with_totals(record, lines)
        record["_tax_code"] = request.tax_code.strip()
        record["_tax_calculation"] = self.config_resolver_service.tax_calculation_preview(
            record["_tax_code"],
            record["subtotal_amount"],
            supplied_tax_amount=record["tax_amount"],
        )
        record["_payment_terms_metadata"] = self.config_resolver_service.payment_terms_metadata(
            record["payment_terms"],
            document_date=record["invoice_date"],
            due_date=record["due_date"],
        )
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        return record, lines

    def _updated_invoice(
        self,
        current: dict[str, Any],
        request: APInvoiceUpdateRequest,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        invoice_type = request.invoice_type.strip()
        match_status = "Pending Match" if invoice_type == "PO-Backed" else "Not Required"
        lines = self._build_lines(current["ap_invoice_id"], request.lines)
        record = {
            **current,
            "vendor_id": request.vendor_id.strip(),
            "vendor_invoice_number": request.vendor_invoice_number.strip(),
            "invoice_type": invoice_type,
            "po_id": request.po_id.strip(),
            "receipt_id": request.receipt_id.strip(),
            "invoice_date": request.invoice_date.strip(),
            "due_date": request.due_date.strip(),
            "posting_date": request.posting_date.strip(),
            "period_id": request.period_id.strip(),
            "payment_terms": request.payment_terms.strip(),
            "currency": request.currency.strip().upper(),
            "tax_amount": self._format_decimal(self._parse_decimal(request.tax_amount) or ZERO_MONEY),
            "shipping_amount": self._format_decimal(self._parse_decimal(request.shipping_amount) or ZERO_MONEY),
            "match_status": match_status,
            "hold_reason": request.hold_reason.strip(),
        }
        record = self._record_with_totals(record, lines)
        record["_tax_code"] = request.tax_code.strip()
        record["_tax_calculation"] = self.config_resolver_service.tax_calculation_preview(
            record["_tax_code"],
            record["subtotal_amount"],
            supplied_tax_amount=record["tax_amount"],
        )
        record["_payment_terms_metadata"] = self.config_resolver_service.payment_terms_metadata(
            record["payment_terms"],
            document_date=record["invoice_date"],
            due_date=record["due_date"],
        )
        return record, lines

    def _build_lines(
        self,
        ap_invoice_id: str,
        line_requests: list[APInvoiceLineRequest],
    ) -> list[dict[str, Any]]:
        lines = []
        for index, request in enumerate(line_requests, start=1):
            quantity = self._parse_decimal(request.quantity_invoiced)
            unit_price = self._parse_decimal(request.unit_price)
            line_amount = self._parse_decimal(request.line_amount)
            computed_line_amount = (quantity or ZERO_QUANTITY) * (unit_price or ZERO_MONEY)
            if str(request.line_amount).strip() == "":
                line_amount = computed_line_amount
            lines.append(
                {
                    "ap_invoice_line_id": self._line_id(ap_invoice_id, index),
                    "ap_invoice_id": ap_invoice_id,
                    "po_line_id": request.po_line_id.strip(),
                    "receipt_line_id": request.receipt_line_id.strip(),
                    "line_number": str(index),
                    "item_description": request.item_description.strip(),
                    "category": request.category.strip(),
                    "quantity_invoiced": self._format_decimal(quantity or ZERO_QUANTITY),
                    "unit_price": self._format_decimal(unit_price or ZERO_MONEY),
                    "line_amount": self._format_decimal(line_amount or ZERO_MONEY),
                    "gl_account_code": request.gl_account_code.strip(),
                    "department": request.department.strip(),
                    "project": request.project.strip(),
                    "memo": request.memo.strip(),
                    "created_at": "",
                    "created_by": "",
                    "updated_at": "",
                    "updated_by": "",
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                    "_quantity_valid": quantity is not None,
                    "_unit_price_valid": unit_price is not None,
                    "_line_amount_valid": line_amount is not None,
                    "_computed_line_amount": self._format_decimal(computed_line_amount),
                }
            )
        return lines

    def _record_with_totals(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> dict[str, Any]:
        subtotal = sum((self._parse_decimal(line.get("line_amount", "")) or ZERO_MONEY) for line in lines)
        tax = self._parse_decimal(record.get("tax_amount", "")) or ZERO_MONEY
        shipping = self._parse_decimal(record.get("shipping_amount", "")) or ZERO_MONEY
        return {
            **record,
            "subtotal_amount": self._format_decimal(subtotal),
            "total_amount": self._format_decimal(subtotal + tax + shipping),
        }

    def _action_record(
        self,
        current: dict[str, Any],
        action: str,
        request: APInvoiceActionRequest,
    ) -> dict[str, Any]:
        record = {**current}
        actor = request.actor or DEFAULT_ACTOR
        if action == "SUBMIT_AP_INVOICE":
            if current["invoice_type"] == "PO-Backed":
                record["status"] = "Pending Match"
                record["match_status"] = "Pending Match"
                record["approval_status"] = "Not Submitted"
            else:
                record["status"] = "Pending Approval"
                record["match_status"] = "Not Required"
                record["approval_status"] = "Pending Approval"
            record["submitted_by"] = actor
        elif action == "APPROVE_AP_INVOICE":
            record["status"] = "Approved"
            record["approval_status"] = "Approved"
            record["approved_by"] = actor
        elif action == "REJECT_AP_INVOICE":
            record["status"] = "Rejected"
            record["approval_status"] = "Rejected"
            record["rejected_by"] = actor
            record["rejection_reason"] = request.reason.strip()
        elif action == "POST_AP_INVOICE":
            record["status"] = "Posted"
            record["approval_status"] = "Posted"
            record["payment_status"] = "Not Scheduled"
            record["posting_date"] = request.posting_date.strip() or current["posting_date"]
            record["period_id"] = request.period_id.strip() or current["period_id"]
            record["posted_by"] = actor
        elif action == "VOID_AP_INVOICE":
            record["status"] = "Voided"
            record["approval_status"] = "Voided"
            record["voided_by"] = actor
            record["void_reason"] = request.reason.strip()
        elif action == "MATCH_AP_INVOICE":
            record["match_status"] = "Pending Match"
        return record

    def _match_context(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        *,
        exclude_invoice_id: str = "",
    ) -> dict[str, Any]:
        po_snapshot = None
        receipt_backed_quantities = {"lines": []}
        if record.get("po_id"):
            try:
                po_snapshot = self.purchase_orders_service.get_receiving_snapshot(record["po_id"])
                receipt_backed_quantities = self.receiving_service.get_receipt_backed_po_quantities(record["po_id"])
            except HTTPException:
                po_snapshot = None
        po_lines_by_id = {
            line["po_line_id"]: line
            for line in (po_snapshot.get("lines", []) if po_snapshot else [])
        }
        received_by_line = {
            line["po_line_id"]: self._parse_decimal(line.get("quantity_received", "")) or ZERO_QUANTITY
            for line in receipt_backed_quantities.get("lines", [])
        }
        receipt_line_by_po_line = self._receipt_line_lookup(record.get("receipt_id", ""))
        previously_invoiced = self._previously_invoiced_by_po_line(exclude_invoice_id=exclude_invoice_id)
        current_invoice_by_line: dict[str, Decimal] = defaultdict(lambda: ZERO_QUANTITY)
        for line in lines:
            if line.get("po_line_id"):
                current_invoice_by_line[line["po_line_id"]] += (
                    self._parse_decimal(line.get("quantity_invoiced", "")) or ZERO_QUANTITY
                )
        return {
            "po_snapshot": po_snapshot,
            "po_lines_by_id": po_lines_by_id,
            "received_by_line": received_by_line,
            "receipt_line_by_po_line": receipt_line_by_po_line,
            "previously_invoiced": previously_invoiced,
            "current_invoice_by_line": current_invoice_by_line,
        }

    def _receipt_line_lookup(self, receipt_id: str) -> dict[str, dict[str, Any]]:
        if not receipt_id:
            return {}
        try:
            receipt = self.receiving_service.get_receipt(receipt_id)
        except HTTPException:
            return {}
        return {line["po_line_id"]: line for line in receipt.get("lines", [])}

    def _previously_invoiced_by_po_line(self, *, exclude_invoice_id: str = "") -> dict[str, Decimal]:
        active_invoice_ids = {
            invoice["ap_invoice_id"]
            for invoice in self._read_invoices_without_mutation()
            if invoice["ap_invoice_id"] != exclude_invoice_id and invoice["status"] not in {"Rejected", "Voided"}
        }
        totals: dict[str, Decimal] = defaultdict(lambda: ZERO_QUANTITY)
        for line in self._read_lines_without_mutation():
            if line["ap_invoice_id"] not in active_invoice_ids or not line.get("po_line_id"):
                continue
            totals[line["po_line_id"]] += self._parse_decimal(line.get("quantity_invoiced", "")) or ZERO_QUANTITY
        return totals

    def _build_matches(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        match_context: dict[str, Any],
        *,
        final_match: bool,
    ) -> list[dict[str, Any]]:
        if record.get("invoice_type") != "PO-Backed":
            return []
        matches = []
        for index, line in enumerate(lines, start=1):
            po_line = match_context["po_lines_by_id"].get(line["po_line_id"], {})
            receipt_line = match_context["receipt_line_by_po_line"].get(line["po_line_id"], {})
            ordered = self._parse_decimal(po_line.get("quantity_ordered", "")) or ZERO_QUANTITY
            received = match_context["received_by_line"].get(line["po_line_id"], ZERO_QUANTITY)
            previously_invoiced = match_context["previously_invoiced"].get(line["po_line_id"], ZERO_QUANTITY)
            quantity = self._parse_decimal(line.get("quantity_invoiced", "")) or ZERO_QUANTITY
            unit_price_po = self._parse_decimal(po_line.get("unit_price", "")) or ZERO_MONEY
            unit_price_invoice = self._parse_decimal(line.get("unit_price", "")) or ZERO_MONEY
            quantity_variance = received - previously_invoiced - quantity
            price_variance = unit_price_invoice - unit_price_po
            match_status = "Pending Match"
            if final_match:
                match_status = (
                    "Matched"
                    if quantity_variance >= ZERO_QUANTITY and price_variance == ZERO_MONEY and po_line
                    else "Match Exception"
                )
            matches.append(
                {
                    "match_id": self._match_id(record["ap_invoice_id"], index),
                    "ap_invoice_id": record["ap_invoice_id"],
                    "po_id": record.get("po_id", ""),
                    "receipt_id": record.get("receipt_id", ""),
                    "po_line_id": line.get("po_line_id", ""),
                    "receipt_line_id": line.get("receipt_line_id") or receipt_line.get("receipt_line_id", ""),
                    "quantity_ordered": self._format_decimal(ordered),
                    "quantity_received": self._format_decimal(received),
                    "quantity_previously_invoiced": self._format_decimal(previously_invoiced),
                    "quantity_invoiced": self._format_decimal(quantity),
                    "unit_price_po": self._format_decimal(unit_price_po),
                    "unit_price_invoice": self._format_decimal(unit_price_invoice),
                    "amount_matched": line.get("line_amount", "0"),
                    "quantity_variance": self._format_decimal(quantity_variance),
                    "price_variance": self._format_decimal(price_variance),
                    "match_status": match_status,
                    "created_at": "",
                    "created_by": "",
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                }
            )
        return matches

    def _match_has_exception(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        match_context: dict[str, Any],
    ) -> bool:
        matches = self._build_matches(record, lines, match_context, final_match=True)
        return any(match["match_status"] == "Match Exception" for match in matches)

    def _validate_create(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        invoices: list[dict[str, Any]],
        match_context: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = self._validate_invoice(record, lines, match_context)
        if record["invoice_number"] and self._find_by_number(invoices, record["invoice_number"]):
            errors.append(
                validation_error(
                    field="invoice_number",
                    code="duplicate",
                    message="Invoice number must be unique.",
                    value=record["invoice_number"],
                )
            )
        if record["vendor_id"] and record["vendor_invoice_number"] and self._find_vendor_invoice_number(
            invoices,
            record["vendor_id"],
            record["vendor_invoice_number"],
        ):
            errors.append(
                validation_error(
                    field="vendor_invoice_number",
                    code="duplicate_vendor_invoice",
                    message="Vendor invoice number must be unique per vendor.",
                    value=record["vendor_invoice_number"],
                )
            )
        return errors

    def _validate_update(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        invoices: list[dict[str, Any]],
        current: dict[str, Any],
        match_context: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = []
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Only Draft AP invoices may be edited.",
                    value=current["status"],
                )
            )
        errors.extend(self._validate_invoice(record, lines, match_context))
        duplicate_vendor_invoice = self._find_vendor_invoice_number(
            invoices,
            record["vendor_id"],
            record["vendor_invoice_number"],
        )
        if duplicate_vendor_invoice and duplicate_vendor_invoice["ap_invoice_id"] != current["ap_invoice_id"]:
            errors.append(
                validation_error(
                    field="vendor_invoice_number",
                    code="duplicate_vendor_invoice",
                    message="Vendor invoice number must be unique per vendor.",
                    value=record["vendor_invoice_number"],
                )
            )
        return errors

    def _validate_invoice(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        match_context: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = []
        errors.extend(self._validate_required_fields(record))
        errors.extend(self._validate_status_fields(record))
        errors.extend(self._validate_dates(record))
        errors.extend(self._validate_currency(record.get("currency", "")))
        errors.extend(self.config_resolver_service.validate_active_payment_terms(record.get("payment_terms", "")))
        errors.extend(self.config_resolver_service.validate_active_tax_code(record.get("_tax_code", "")))
        errors.extend(self._validate_vendor(record.get("vendor_id", "")))
        errors.extend(self._validate_amounts(record, lines))
        errors.extend(self._validate_lines(record, lines))
        if record.get("invoice_type") == "PO-Backed":
            errors.extend(self._validate_po_backed_invoice(record, lines, match_context))
        elif record.get("invoice_type") == "Non-PO":
            errors.extend(self._validate_non_po_invoice(lines))
        return errors

    def _validate_required_fields(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in [
            "invoice_number",
            "vendor_id",
            "vendor_invoice_number",
            "invoice_type",
            "invoice_date",
            "due_date",
            "currency",
        ]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        if record.get("invoice_type") not in INVOICE_TYPES:
            errors.append(
                validation_error(
                    field="invoice_type",
                    code="unsupported_invoice_type",
                    message="Invoice type must be Non-PO or PO-Backed.",
                    value=record.get("invoice_type", ""),
                )
            )
        return errors

    def _validate_status_fields(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        if record.get("status") not in AP_INVOICE_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="AP invoice status is not supported.",
                    value=record.get("status", ""),
                )
            )
        if record.get("match_status") not in MATCH_STATUSES:
            errors.append(
                validation_error(
                    field="match_status",
                    code="unsupported_match_status",
                    message="AP invoice match status is not supported.",
                    value=record.get("match_status", ""),
                )
            )
        if record.get("payment_status") not in PAYMENT_STATUSES:
            errors.append(
                validation_error(
                    field="payment_status",
                    code="unsupported_payment_status",
                    message="AP invoice payment status is not supported.",
                    value=record.get("payment_status", ""),
                )
            )
        return errors

    def _validate_dates(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        invoice_date = self._parse_date(record.get("invoice_date", ""))
        due_date = self._parse_date(record.get("due_date", ""))
        if record.get("invoice_date") and not invoice_date:
            errors.append(
                validation_error(
                    field="invoice_date",
                    code="invalid_date",
                    message="Invoice date must use YYYY-MM-DD.",
                    value=record.get("invoice_date", ""),
                )
            )
        if record.get("due_date") and not due_date:
            errors.append(
                validation_error(
                    field="due_date",
                    code="invalid_date",
                    message="Due date must use YYYY-MM-DD.",
                    value=record.get("due_date", ""),
                )
            )
        if invoice_date and due_date and due_date < invoice_date:
            errors.append(
                validation_error(
                    field="due_date",
                    code="invalid_due_date",
                    message="Due date cannot be before invoice date.",
                    value=record.get("due_date", ""),
                )
            )
        return errors

    def _validate_currency(self, currency: str) -> list[dict[str, Any]]:
        if currency and not CURRENCY_PATTERN.match(currency):
            return [
                validation_error(
                    field="currency",
                    code="invalid_currency",
                    message="Currency must be a three-letter uppercase code.",
                    value=currency,
                )
            ]
        return self.config_resolver_service.validate_active_currency(currency)

    def _validate_vendor(self, vendor_id: str) -> list[dict[str, Any]]:
        if not vendor_id:
            return []
        if not self.vendor_management_service.is_vendor_transaction_eligible(vendor_id):
            return [
                validation_error(
                    field="vendor_id",
                    code="vendor_not_transaction_eligible",
                    message="Vendor must be Active before AP invoice entry.",
                    value=vendor_id,
                )
            ]
        return []

    def _validate_amounts(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        tax = self._parse_decimal(record.get("tax_amount", ""))
        shipping = self._parse_decimal(record.get("shipping_amount", ""))
        if tax is None or tax < ZERO_MONEY:
            errors.append(
                validation_error(
                    field="tax_amount",
                    code="invalid_amount",
                    message="Tax amount must be greater than or equal to zero.",
                    value=record.get("tax_amount", ""),
                )
            )
        if shipping is None or shipping < ZERO_MONEY:
            errors.append(
                validation_error(
                    field="shipping_amount",
                    code="invalid_amount",
                    message="Shipping amount must be greater than or equal to zero.",
                    value=record.get("shipping_amount", ""),
                )
            )
        subtotal = sum((self._parse_decimal(line.get("line_amount", "")) or ZERO_MONEY) for line in lines)
        if self._parse_decimal(record.get("subtotal_amount", "")) != subtotal:
            errors.append(
                validation_error(
                    field="subtotal_amount",
                    code="subtotal_mismatch",
                    message="Subtotal amount must equal the sum of invoice line amounts.",
                    value=record.get("subtotal_amount", ""),
                )
            )
        expected_total = subtotal + (tax or ZERO_MONEY) + (shipping or ZERO_MONEY)
        if self._parse_decimal(record.get("total_amount", "")) != expected_total:
            errors.append(
                validation_error(
                    field="total_amount",
                    code="total_mismatch",
                    message="Total amount must equal subtotal plus tax and shipping.",
                    value=record.get("total_amount", ""),
                )
            )
        return errors

    def _validate_lines(self, record: dict[str, Any], lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        errors = []
        if not lines:
            errors.append(
                validation_error(
                    field="lines",
                    code="minimum_lines",
                    message="At least one AP invoice line is required.",
                    value=0,
                )
            )
        for line in lines:
            field_prefix = f"lines[{line['line_number']}]"
            quantity = self._parse_decimal(line.get("quantity_invoiced", ""))
            unit_price = self._parse_decimal(line.get("unit_price", ""))
            line_amount = self._parse_decimal(line.get("line_amount", ""))
            computed_line_amount = quantity * unit_price if quantity is not None and unit_price is not None else None
            if not line.get("_quantity_valid", True) or quantity is None or quantity <= ZERO_QUANTITY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_invoiced",
                        code="quantity_positive",
                        message="Quantity invoiced must be greater than zero.",
                        value=line.get("quantity_invoiced", ""),
                    )
                )
            if not line.get("_unit_price_valid", True) or unit_price is None or unit_price < ZERO_MONEY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.unit_price",
                        code="invalid_unit_price",
                        message="Unit price must be greater than or equal to zero.",
                        value=line.get("unit_price", ""),
                    )
                )
            if not line.get("_line_amount_valid", True) or line_amount is None:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.line_amount",
                        code="invalid_line_amount",
                        message="Line amount must be numeric.",
                        value=line.get("line_amount", ""),
                    )
                )
            elif computed_line_amount is not None and line_amount != computed_line_amount:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.line_amount",
                        code="line_amount_mismatch",
                        message="Line amount must equal quantity invoiced multiplied by unit price.",
                        value=line.get("line_amount", ""),
                    )
                )
            if line.get("gl_account_code"):
                errors.extend(self._validate_line_account(f"{field_prefix}.gl_account_code", line["gl_account_code"]))
            if record.get("invoice_type") == "PO-Backed" and not line.get("po_line_id"):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.po_line_id",
                        code="required",
                        message="PO-backed invoice lines must reference PO lines.",
                    )
                )
        return errors

    def _validate_non_po_invoice(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        errors = []
        for line in lines:
            if not line.get("gl_account_code"):
                errors.append(
                    validation_error(
                        field=f"lines[{line['line_number']}].gl_account_code",
                        code="required_gl_account",
                        message="Non-PO invoice lines require a GL distribution account.",
                    )
                )
        return errors

    def _validate_po_backed_invoice(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        match_context: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = []
        po_snapshot = match_context["po_snapshot"]
        if not record.get("po_id"):
            return [
                validation_error(
                    field="po_id",
                    code="required",
                    message="PO-backed invoices require a purchase order.",
                )
            ]
        if not po_snapshot:
            return [
                validation_error(
                    field="po_id",
                    code="po_not_found",
                    message="Purchase order must exist before AP invoice matching.",
                    value=record.get("po_id", ""),
                )
            ]
        if not self.purchase_orders_service.is_purchase_order_invoice_matching_eligible(po_snapshot["po_id"]):
            errors.append(
                validation_error(
                    field="po_id",
                    code="po_not_invoice_matching_eligible",
                    message="Purchase order must be Issued, Partially Received, or Received before AP invoice matching.",
                    value=po_snapshot["status"],
                )
            )
        if po_snapshot.get("vendor_id") != record.get("vendor_id"):
            errors.append(
                validation_error(
                    field="vendor_id",
                    code="po_vendor_mismatch",
                    message="AP invoice vendor must match the purchase order vendor.",
                    value=record.get("vendor_id", ""),
                )
            )
        for line in lines:
            field_prefix = f"lines[{line['line_number']}]"
            po_line = match_context["po_lines_by_id"].get(line.get("po_line_id", ""))
            if line.get("po_line_id") and not po_line:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.po_line_id",
                        code="po_line_not_found",
                        message="PO-backed invoice line must reference a PO line on the selected PO.",
                        value=line.get("po_line_id", ""),
                    )
                )
                continue
            quantity_invoiced = self._parse_decimal(line.get("quantity_invoiced", "")) or ZERO_QUANTITY
            received = match_context["received_by_line"].get(line.get("po_line_id", ""), ZERO_QUANTITY)
            previously_invoiced = match_context["previously_invoiced"].get(line.get("po_line_id", ""), ZERO_QUANTITY)
            current_invoice_total = match_context["current_invoice_by_line"].get(line.get("po_line_id", ""), ZERO_QUANTITY)
            if quantity_invoiced > received:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_invoiced",
                        code="quantity_exceeds_received",
                        message="PO-backed invoice quantity cannot exceed received quantity.",
                        value=line.get("quantity_invoiced", ""),
                    )
                )
            if previously_invoiced + current_invoice_total > received:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_invoiced",
                        code="quantity_exceeds_uninvoiced_received",
                        message="AP invoice quantity cannot exceed remaining uninvoiced receipt quantity.",
                        value=line.get("quantity_invoiced", ""),
                    )
                )
        return errors

    def _validate_line_account(self, field: str, account_code: str) -> list[dict[str, Any]]:
        accounts = self.accounts_service.list_accounts()
        account = next((item for item in accounts if item["account_code"] == account_code), None)
        if not account:
            return [
                validation_error(
                    field=field,
                    code="account_not_found",
                    message="GL account code must exist.",
                    value=account_code,
                )
            ]
        if account["status"] != "Active" or not account["is_posting_account"]:
            return [
                validation_error(
                    field=field,
                    code="account_not_posting",
                    message="GL account must be an Active posting account.",
                    value=account_code,
                )
            ]
        return []

    def _validate_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        action: str,
        request: APInvoiceActionRequest,
        lines: list[dict[str, Any]],
        match_context: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = []
        allowed_statuses = {
            "SUBMIT_AP_INVOICE": {"Draft"},
            "MATCH_AP_INVOICE": {"Pending Match", "Match Exception"},
            "APPROVE_AP_INVOICE": {"Pending Approval"},
            "REJECT_AP_INVOICE": {"Pending Approval", "Pending Match", "Match Exception"},
            "POST_AP_INVOICE": {"Approved"},
            "VOID_AP_INVOICE": {"Draft", "Rejected"},
        }
        if current["status"] not in allowed_statuses.get(action, set()):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_status_transition",
                    message="AP invoice status transition is not supported.",
                    value=f"{current['status']} -> {record['status']}",
                )
            )
        if current["status"] in IMMUTABLE_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Posted, voided, scheduled, and paid invoices are immutable.",
                    value=current["status"],
                )
            )
        if action == "MATCH_AP_INVOICE":
            if current["invoice_type"] != "PO-Backed":
                errors.append(
                    validation_error(
                        field="invoice_type",
                        code="match_not_required",
                        message="Only PO-backed invoices require matching.",
                        value=current["invoice_type"],
                    )
                )
            errors.extend(self._validate_po_backed_invoice(record, lines, match_context))
        if action in {"REJECT_AP_INVOICE", "VOID_AP_INVOICE"} and not request.reason.strip():
            errors.append(
                validation_error(
                    field="reason",
                    code="required",
                    message="Reason is required for reject and void actions.",
                )
            )
        if action in {"REJECT_AP_INVOICE", "VOID_AP_INVOICE"}:
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.reason,
                    module="Accounts Payable",
                    workflow=SOURCE_WORKFLOW,
                    reason_type="Reject" if action == "REJECT_AP_INVOICE" else "Void",
                    field="reason",
                )
            )
        if action == "APPROVE_AP_INVOICE" and current["match_status"] == "Match Exception":
            errors.append(
                validation_error(
                    field="match_status",
                    code="match_exception",
                    message="Match Exception invoices cannot be approved.",
                    value=current["match_status"],
                )
            )
        if action == "POST_AP_INVOICE":
            errors.extend(self._validate_posting(record, request))
        return errors

    def _validate_posting(
        self,
        record: dict[str, Any],
        request: APInvoiceActionRequest,
    ) -> list[dict[str, Any]]:
        posting_date = request.posting_date.strip() or record.get("posting_date", "")
        period_id = request.period_id.strip() or record.get("period_id", "")
        errors = []
        if not posting_date:
            errors.append(
                validation_error(
                    field="posting_date",
                    code="required",
                    message="Posting date is required before posting an AP invoice.",
                )
            )
        if not period_id:
            errors.append(
                validation_error(
                    field="period_id",
                    code="required",
                    message="Fiscal period is required before posting an AP invoice.",
                )
            )
        if posting_date:
            open_period = self.fiscal_periods_service.get_open_posting_period(posting_date)
            if not open_period:
                errors.append(
                    validation_error(
                        field="posting_date",
                        code="posting_period_not_open",
                        message="Posting date must resolve to an Open fiscal period.",
                        value=posting_date,
                    )
                )
            elif period_id and open_period["period_id"] != period_id:
                errors.append(
                    validation_error(
                        field="period_id",
                        code="period_mismatch",
                        message="Fiscal period must match the open period for the posting date.",
                        value=period_id,
                    )
                )
        return errors

    def _preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        matches: list[dict[str, Any]],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        return build_preview_response(
            context=self._context(action, record["ap_invoice_id"]),
            request_summary=request_summary,
            preview_payload={
                "invoice": self._public_invoice(record),
                "lines": [self._public_line(line) for line in lines],
                "matches": [self._public_match(match) for match in matches],
                "status_before": status_before,
                "status_after": record["status"],
                "accounting_impact": self._accounting_impact(record, lines),
                "numbering_sequence": record.get("_numbering_sequence", {}),
                "payment_terms_metadata": record.get("_payment_terms_metadata", {}),
                "tax_code_applied": record.get("_tax_calculation", {}),
                "tax_calculation_basis": record.get("_tax_calculation", {}).get("calculation_basis", "manual_tax_amount"),
                "approval_rule_applied": self.config_resolver_service.approval_rule_applied(
                    module="Accounts Payable",
                    workflow=SOURCE_WORKFLOW,
                    amount=record.get("total_amount", "0.00"),
                    currency=record.get("currency", ""),
                ),
            },
            impact_summary={
                "records_to_write": 1 + len(lines) + len(matches) if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "gl_journal": "near_term_follow_up",
            },
            validation_errors=validation_errors,
        )

    def _accounting_impact(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> dict[str, Any]:
        distributions = []
        for line in lines:
            distributions.append(
                {
                    "account_code": line.get("gl_account_code", "") or "PO Accrual Clearing",
                    "debit": line.get("line_amount", "0"),
                    "memo": line.get("memo", ""),
                }
            )
        if self._parse_decimal(record.get("tax_amount", "")) and self._parse_decimal(record["tax_amount"]) > ZERO_MONEY:
            distributions.append({"account_code": "Tax Payable/Recoverable", "debit": record["tax_amount"], "memo": "Tax"})
        if self._parse_decimal(record.get("shipping_amount", "")) and self._parse_decimal(record["shipping_amount"]) > ZERO_MONEY:
            distributions.append({"account_code": "Freight Expense", "debit": record["shipping_amount"], "memo": "Shipping"})
        return {
            "debits": distributions,
            "credit": {
                "account_code": "Accounts Payable",
                "credit": record.get("total_amount", "0"),
            },
            "journal_creation": "not_implemented",
        }

    def _consume_numbering_sequence(
        self,
        preview: dict[str, Any],
        actor: str,
        operation_id: str,
    ) -> dict[str, Any]:
        numbering = preview["preview"].get("numbering_sequence", {})
        if numbering.get("source") != "sequence":
            return {"consumed": False, "source": numbering.get("source", "manual")}
        return self.config_resolver_service.consume_next_document_number_on_commit(
            sequence_code=numbering.get("sequence_code", NUMBERING_SEQUENCE_CODE),
            expected_document_number=numbering.get("document_number", ""),
            actor=actor,
            operation_id=operation_id,
            source_workflow=SOURCE_WORKFLOW,
        )

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _normalize_action(self, action_key: str) -> str:
        normalized = action_key.strip().lower()
        actions = {
            "submit": "SUBMIT_AP_INVOICE",
            "match": "MATCH_AP_INVOICE",
            "approve": "APPROVE_AP_INVOICE",
            "reject": "REJECT_AP_INVOICE",
            "post": "POST_AP_INVOICE",
            "void": "VOID_AP_INVOICE",
        }
        if normalized not in actions:
            raise HTTPException(status_code=404, detail=f"Unsupported AP invoice action: {action_key}")
        return actions[normalized]

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Accounts Payable",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="ap_invoice",
            record_id=record_id,
        )

    def _stamp_invoice(
        self,
        invoice: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_invoice(invoice),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        if invoice["status"] == "Pending Match" and not record["submitted_at"]:
            record["submitted_at"] = timestamp
        if invoice["status"] == "Pending Approval" and not record["submitted_at"]:
            record["submitted_at"] = timestamp
        if invoice["status"] == "Approved" and not record["approved_at"]:
            record["approved_at"] = timestamp
        if invoice["status"] == "Rejected" and not record["rejected_at"]:
            record["rejected_at"] = timestamp
        if invoice["status"] == "Posted" and not record["posted_at"]:
            record["posted_at"] = timestamp
        if invoice["status"] == "Voided" and not record["voided_at"]:
            record["voided_at"] = timestamp
        return record

    def _stamp_line(
        self,
        line: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_line(line),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        return record

    def _stamp_match(
        self,
        match: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
    ) -> dict[str, Any]:
        return {
            **self._public_match(match),
            "created_at": timestamp,
            "created_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }

    def _result_summary(self, invoice: dict[str, Any]) -> dict[str, Any]:
        return {
            "vendor_id": invoice["vendor_id"],
            "vendor_invoice_number": invoice["vendor_invoice_number"],
            "invoice_type": invoice["invoice_type"],
            "total_amount": invoice["total_amount"],
            "match_status": invoice["match_status"],
            "approval_status": invoice["approval_status"],
            "payment_status": invoice["payment_status"],
            "po_id": invoice["po_id"],
            "receipt_id": invoice["receipt_id"],
        }

    @staticmethod
    def _configuration_result_summary(preview: dict[str, Any]) -> dict[str, Any]:
        metadata = preview["preview"]
        return {
            "numbering_sequence_code": metadata.get("numbering_sequence", {}).get("sequence_code", ""),
            "generated_document_number": metadata.get("numbering_sequence", {}).get("document_number", ""),
            "payment_terms_source": metadata.get("payment_terms_metadata", {}).get("source", ""),
            "tax_code_applied": metadata.get("tax_code_applied", {}).get("tax_code", ""),
            "approval_rule_applied": metadata.get("approval_rule_applied", {}).get("rule_code", ""),
        }

    def _is_payment_eligible_record(self, invoice: dict[str, Any]) -> bool:
        return (
            invoice.get("status") in PAYMENT_ELIGIBLE_STATUSES
            and invoice.get("payment_status") not in {"Payment Scheduled", "Paid"}
            and not invoice.get("hold_reason", "").strip()
        )

    def _is_open_ap_invoice_record(self, invoice: dict[str, Any]) -> bool:
        return invoice.get("status") == "Posted" and invoice.get("payment_status") != "Paid"

    def _ap_open_balance_row(self, invoice: dict[str, Any]) -> dict[str, Any]:
        return {
            "ap_invoice_id": invoice["ap_invoice_id"],
            "invoice_number": invoice["invoice_number"],
            "vendor_id": invoice["vendor_id"],
            "vendor_invoice_number": invoice["vendor_invoice_number"],
            "invoice_date": invoice["invoice_date"],
            "due_date": invoice["due_date"],
            "payment_terms": invoice["payment_terms"],
            "currency": invoice["currency"],
            "total_amount": invoice["total_amount"],
            "open_amount": invoice["total_amount"],
            "payment_status": invoice["payment_status"],
            "payment_eligible": self._is_payment_eligible_record(invoice),
        }

    def _find_invoice(self, invoices: list[dict[str, Any]], ap_invoice_id: str) -> dict[str, Any] | None:
        return next((invoice for invoice in invoices if invoice["ap_invoice_id"] == ap_invoice_id), None)

    def _find_by_number(self, invoices: list[dict[str, Any]], invoice_number: str) -> dict[str, Any] | None:
        normalized = invoice_number.strip().lower()
        return next((invoice for invoice in invoices if invoice["invoice_number"].lower() == normalized), None)

    def _find_by_id_or_number(
        self,
        invoices: list[dict[str, Any]],
        ap_invoice_id_or_number: str,
    ) -> dict[str, Any] | None:
        normalized = ap_invoice_id_or_number.strip().lower()
        return next(
            (
                invoice
                for invoice in invoices
                if invoice["ap_invoice_id"].lower() == normalized
                or invoice["invoice_number"].lower() == normalized
            ),
            None,
        )

    def _find_vendor_invoice_number(
        self,
        invoices: list[dict[str, Any]],
        vendor_id: str,
        vendor_invoice_number: str,
    ) -> dict[str, Any] | None:
        normalized = vendor_invoice_number.strip().lower()
        return next(
            (
                invoice
                for invoice in invoices
                if invoice["vendor_id"] == vendor_id
                and invoice["vendor_invoice_number"].lower() == normalized
            ),
            None,
        )

    def _lines_by_invoice(self, lines: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for line in lines:
            grouped.setdefault(line["ap_invoice_id"], []).append(line)
        return {invoice_id: self._sort_lines(items) for invoice_id, items in grouped.items()}

    def _lines_for_invoice(self, lines: list[dict[str, Any]], ap_invoice_id: str) -> list[dict[str, Any]]:
        return self._sort_lines([line for line in lines if line["ap_invoice_id"] == ap_invoice_id])

    def _matches_for_invoice(self, matches: list[dict[str, Any]], ap_invoice_id: str) -> list[dict[str, Any]]:
        return sorted(
            [match for match in matches if match["ap_invoice_id"] == ap_invoice_id],
            key=lambda match: match["match_id"],
        )

    def _sort_lines(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return sorted(lines, key=lambda line: int(str(line.get("line_number") or "0")))

    def _parse_decimal(self, value: Any) -> Decimal | None:
        try:
            return Decimal(str(value or "0"))
        except (InvalidOperation, ValueError):
            return None

    def _parse_date(self, value: Any) -> date | None:
        try:
            return date.fromisoformat(str(value or ""))
        except ValueError:
            return None

    def _format_decimal(self, value: Decimal) -> str:
        text = format(value.normalize(), "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return text or "0"

    def _invoice_id(self, invoice_number: str) -> str:
        safe_part = "".join(ch if ch.isalnum() else "-" for ch in invoice_number.upper()).strip("-")
        return f"APINV-{safe_part or 'INVOICE'}"

    def _line_id(self, ap_invoice_id: str, line_number: int) -> str:
        return f"{ap_invoice_id}-L{line_number:03d}"

    def _match_id(self, ap_invoice_id: str, match_number: int) -> str:
        return f"{ap_invoice_id}-M{match_number:03d}"

    def _create_request_summary(self, request: APInvoiceCreateRequest) -> dict[str, Any]:
        return request.model_dump()

    def _public_invoice(self, invoice: dict[str, Any]) -> dict[str, Any]:
        return {field: invoice.get(field, "") for field in AP_INVOICE_FIELDS}

    def _public_line(self, line: dict[str, Any]) -> dict[str, Any]:
        return {field: line.get(field, "") for field in AP_INVOICE_LINE_FIELDS}

    def _public_match(self, match: dict[str, Any]) -> dict[str, Any]:
        return {field: match.get(field, "") for field in AP_INVOICE_MATCH_FIELDS}

    def _from_invoice_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in AP_INVOICE_FIELDS}

    def _from_line_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in AP_INVOICE_LINE_FIELDS}

    def _from_match_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in AP_INVOICE_MATCH_FIELDS}

    def _to_invoice_csv(self, invoice: dict[str, Any]) -> dict[str, str]:
        return {field: str(invoice.get(field, "")) for field in AP_INVOICE_FIELDS}

    def _to_line_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in AP_INVOICE_LINE_FIELDS}

    def _to_match_csv(self, match: dict[str, Any]) -> dict[str, str]:
        return {field: str(match.get(field, "")) for field in AP_INVOICE_MATCH_FIELDS}
