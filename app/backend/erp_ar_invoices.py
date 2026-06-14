"""Accounts Receivable invoice workflow service."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_customers import CustomerManagementService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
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

AR_INVOICE_FIELDS = [
    "ar_invoice_id",
    "invoice_number",
    "customer_id",
    "customer_number",
    "invoice_date",
    "due_date",
    "posting_date",
    "period_id",
    "payment_terms",
    "currency",
    "subtotal_amount",
    "tax_amount",
    "shipping_amount",
    "discount_amount",
    "total_amount",
    "open_amount",
    "status",
    "approval_status",
    "payment_status",
    "credit_hold_override",
    "credit_hold_override_reason",
    "notes",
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

AR_INVOICE_LINE_FIELDS = [
    "ar_invoice_line_id",
    "ar_invoice_id",
    "line_number",
    "item_description",
    "category",
    "quantity",
    "unit_price",
    "line_amount",
    "revenue_account_code",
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

AR_INVOICE_DISTRIBUTION_FIELDS = [
    "ar_invoice_distribution_id",
    "ar_invoice_id",
    "distribution_type",
    "line_number",
    "account_code",
    "debit_amount",
    "credit_amount",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

SOURCE_WORKFLOW = "AR Invoices"
NUMBERING_SEQUENCE_CODE = "AR_INVOICE"
DEFAULT_ACTOR = "ar.user@example.com"
ZERO_MONEY = Decimal("0.00")
ZERO_QUANTITY = Decimal("0")
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
AR_INVOICE_STATUSES = {"Draft", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"}
APPROVAL_STATUSES = {"Not Submitted", "Pending Approval", "Approved", "Rejected", "Posted", "Voided"}
PAYMENT_STATUSES = {"Unpaid", "Partially Paid", "Paid"}
IMMUTABLE_STATUSES = {"Posted", "Voided"}
OPEN_BALANCE_PAYMENT_STATUSES = {"Unpaid", "Partially Paid"}


class ARInvoiceLineRequest(BaseModel):
    item_description: str = ""
    category: str = "Services"
    quantity: str = "1"
    unit_price: str = "0.00"
    line_amount: str = ""
    revenue_account_code: str = ""
    department: str = ""
    project: str = ""
    memo: str = ""


class ARInvoiceCreateRequest(BaseModel):
    invoice_number: str = ""
    customer_id: str
    invoice_date: str
    due_date: str
    posting_date: str = ""
    period_id: str = ""
    payment_terms: str = "Net 30"
    currency: str = "USD"
    tax_code: str = ""
    tax_amount: str = "0.00"
    shipping_amount: str = "0.00"
    discount_amount: str = "0.00"
    credit_hold_override: bool = False
    credit_hold_override_reason: str = ""
    notes: str = ""
    lines: list[ARInvoiceLineRequest]
    actor: str = DEFAULT_ACTOR


class ARInvoiceUpdateRequest(BaseModel):
    customer_id: str
    invoice_date: str
    due_date: str
    posting_date: str = ""
    period_id: str = ""
    payment_terms: str = "Net 30"
    currency: str = "USD"
    tax_code: str = ""
    tax_amount: str = "0.00"
    shipping_amount: str = "0.00"
    discount_amount: str = "0.00"
    credit_hold_override: bool = False
    credit_hold_override_reason: str = ""
    notes: str = ""
    lines: list[ARInvoiceLineRequest]
    actor: str = DEFAULT_ACTOR


class ARInvoiceActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    reason: str = ""
    posting_date: str = ""
    period_id: str = ""
    credit_hold_override: bool = False
    credit_hold_override_reason: str = ""


class ARInvoicesService:
    def __init__(
        self,
        *,
        invoices_path: Path = ERP_DATA_ROOT / "ar_invoices.csv",
        lines_path: Path = ERP_DATA_ROOT / "ar_invoice_lines.csv",
        distributions_path: Path = ERP_DATA_ROOT / "ar_invoice_distributions.csv",
        customer_management_service: CustomerManagementService | None = None,
        accounts_service: ChartOfAccountsService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.invoices_path = invoices_path
        self.lines_path = lines_path
        self.distributions_path = distributions_path
        self.customer_management_service = customer_management_service or CustomerManagementService(
            workflow_operations_path=workflow_operations_path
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

    def ensure_ar_invoice_files(self) -> None:
        if not self.invoices_path.exists():
            write_erp_csv(self.invoices_path, [], AR_INVOICE_FIELDS)
        if not self.lines_path.exists():
            write_erp_csv(self.lines_path, [], AR_INVOICE_LINE_FIELDS)
        if not self.distributions_path.exists():
            write_erp_csv(self.distributions_path, [], AR_INVOICE_DISTRIBUTION_FIELDS)

    def list_ar_invoices(self) -> list[dict[str, Any]]:
        self.ensure_ar_invoice_files()
        lines_by_invoice = self._lines_by_invoice(self._read_lines_without_mutation())
        return sorted(
            [
                {
                    **invoice,
                    "line_count": len(lines_by_invoice.get(invoice["ar_invoice_id"], [])),
                    "cash_receipt_eligible": self._is_cash_receipt_eligible_record(invoice),
                }
                for invoice in self._read_invoices_without_mutation()
            ],
            key=lambda item: (item["invoice_date"], item["invoice_number"]),
            reverse=True,
        )

    def get_ar_invoice(self, ar_invoice_id: str) -> dict[str, Any]:
        self.ensure_ar_invoice_files()
        invoice = self._find_invoice(self._read_invoices_without_mutation(), ar_invoice_id)
        if not invoice:
            raise HTTPException(status_code=404, detail=f"AR invoice not found: {ar_invoice_id}")
        lines = self._lines_for_invoice(self._read_lines_without_mutation(), invoice["ar_invoice_id"])
        distributions = self._distributions_for_invoice(
            self._read_distributions_without_mutation(),
            invoice["ar_invoice_id"],
        )
        return {
            **invoice,
            "lines": lines,
            "distributions": distributions,
            "line_count": len(lines),
            "cash_receipt_eligible": self._is_cash_receipt_eligible_record(invoice),
        }

    def get_open_invoice_balance(self, ar_invoice_id_or_number: str) -> dict[str, Any] | None:
        invoice = self._find_by_id_or_number(
            self._read_invoices_without_mutation(),
            ar_invoice_id_or_number,
        )
        if not invoice or not self._is_open_balance_invoice(invoice):
            return None
        return {
            "ar_invoice_id": invoice["ar_invoice_id"],
            "invoice_number": invoice["invoice_number"],
            "customer_id": invoice["customer_id"],
            "customer_number": invoice["customer_number"],
            "invoice_date": invoice["invoice_date"],
            "due_date": invoice["due_date"],
            "total_amount": invoice["total_amount"],
            "open_amount": invoice["open_amount"],
            "payment_status": invoice["payment_status"],
        }

    def customer_open_balance(self, customer_id_or_number: str) -> dict[str, Any]:
        lookup = customer_id_or_number.strip().lower()
        open_invoices = [
            invoice
            for invoice in self._read_invoices_without_mutation()
            if self._is_open_balance_invoice(invoice)
            and (
                invoice["customer_id"].lower() == lookup
                or invoice["customer_number"].lower() == lookup
            )
        ]
        total = sum(
            (self._parse_decimal(invoice["open_amount"]) or ZERO_MONEY for invoice in open_invoices),
            ZERO_MONEY,
        )
        return {
            "customer_id": open_invoices[0]["customer_id"] if open_invoices else customer_id_or_number,
            "customer_number": open_invoices[0]["customer_number"] if open_invoices else "",
            "open_balance": self._format_decimal(total),
            "invoice_count": len(open_invoices),
            "invoices": [self.get_open_invoice_balance(invoice["ar_invoice_id"]) for invoice in open_invoices],
        }

    def is_cash_receipt_application_eligible(self, ar_invoice_id_or_number: str) -> bool:
        invoice = self._find_by_id_or_number(
            self._read_invoices_without_mutation(),
            ar_invoice_id_or_number,
        )
        return bool(invoice and self._is_cash_receipt_eligible_record(invoice))

    def ar_aging_inputs(self) -> list[dict[str, Any]]:
        return [
            {
                "ar_invoice_id": invoice["ar_invoice_id"],
                "invoice_number": invoice["invoice_number"],
                "customer_id": invoice["customer_id"],
                "customer_number": invoice["customer_number"],
                "invoice_date": invoice["invoice_date"],
                "due_date": invoice["due_date"],
                "total_amount": invoice["total_amount"],
                "open_amount": invoice["open_amount"],
                "payment_status": invoice["payment_status"],
            }
            for invoice in self._read_invoices_without_mutation()
            if self._is_open_balance_invoice(invoice)
        ]

    def update_invoice_cash_receipt_balances(
        self,
        updates: dict[str, dict[str, str]],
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
            update = updates.get(invoice["ar_invoice_id"])
            if update:
                updated = {
                    **invoice,
                    "open_amount": update["open_amount"],
                    "payment_status": update["payment_status"],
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

    def preview_create(self, request: ARInvoiceCreateRequest) -> dict[str, Any]:
        invoices = self._read_invoices_without_mutation()
        record, lines = self._new_invoice(request)
        distributions = self._build_distributions(record, lines)
        return self._preview(
            action="CREATE_AR_INVOICE",
            record=record,
            lines=lines,
            distributions=distributions,
            request_summary=self._create_request_summary(request),
            validation_errors=self._validate_create(record, lines, invoices),
        )

    def commit_create(
        self,
        request: ARInvoiceCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_AR_INVOICE")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        invoices = self._read_invoices_without_mutation()
        lines = self._read_lines_without_mutation()
        distributions = self._read_distributions_without_mutation()
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        invoice = preview["preview"]["invoice"]
        preview_lines = preview["preview"]["lines"]
        preview_distributions = preview["preview"]["distributions"]
        context = self._context("CREATE_AR_INVOICE", preview["record_id"])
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
            self._stamp_line(line, timestamp=timestamp, actor=actor, operation_id=audit_event["operation_id"], created=True)
            for line in preview_lines
        ]
        stamped_distributions = [
            self._stamp_distribution(
                distribution,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for distribution in preview_distributions
        ]
        self._write_invoices([*invoices, record])
        self._write_lines([*lines, *stamped_lines])
        self._write_distributions([*distributions, *stamped_distributions])
        numbering = self._consume_numbering_sequence(preview, actor, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "ar_invoice": record,
                "lines": stamped_lines,
                "distributions": stamped_distributions,
                "numbering_sequence": numbering,
            },
        )

    def preview_update(self, ar_invoice_id: str, request: ARInvoiceUpdateRequest) -> dict[str, Any]:
        invoices = self._read_invoices_without_mutation()
        current = self._find_invoice(invoices, ar_invoice_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"AR invoice not found: {ar_invoice_id}")
        record, lines = self._updated_invoice(current, request)
        distributions = self._build_distributions(record, lines)
        return self._preview(
            action="UPDATE_AR_INVOICE",
            record=record,
            lines=lines,
            distributions=distributions,
            status_before=current["status"],
            request_summary={"ar_invoice_id": ar_invoice_id, **request.model_dump()},
            validation_errors=self._validate_update(record, lines, current),
        )

    def commit_update(
        self,
        ar_invoice_id: str,
        request: ARInvoiceUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_AR_INVOICE")
        preview = self.preview_update(ar_invoice_id, request)
        self._raise_for_invalid_preview(preview)

        invoices = self._read_invoices_without_mutation()
        current = self._find_invoice(invoices, ar_invoice_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"AR invoice not found: {ar_invoice_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        invoice = preview["preview"]["invoice"]
        context = self._context("UPDATE_AR_INVOICE", current["ar_invoice_id"])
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
            self._stamp_line(line, timestamp=timestamp, actor=actor, operation_id=audit_event["operation_id"], created=True)
            for line in preview["preview"]["lines"]
        ]
        stamped_distributions = [
            self._stamp_distribution(
                distribution,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for distribution in preview["preview"]["distributions"]
        ]
        self._replace_invoice(invoices, current["ar_invoice_id"], record)
        self._replace_invoice_lines(current["ar_invoice_id"], stamped_lines)
        self._replace_invoice_distributions(current["ar_invoice_id"], stamped_distributions)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "ar_invoice": record,
                "lines": stamped_lines,
                "distributions": stamped_distributions,
            },
        )

    def preview_action(
        self,
        ar_invoice_id: str,
        action_key: str,
        request: ARInvoiceActionRequest,
    ) -> dict[str, Any]:
        invoices = self._read_invoices_without_mutation()
        current = self._find_invoice(invoices, ar_invoice_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"AR invoice not found: {ar_invoice_id}")
        lines = self._lines_for_invoice(self._read_lines_without_mutation(), current["ar_invoice_id"])
        action = self._normalize_action(action_key)
        record = self._action_record(current, action, request)
        record = self._record_with_totals(record, lines)
        distributions = self._build_distributions(record, lines)
        return self._preview(
            action=action,
            record=record,
            lines=lines,
            distributions=distributions,
            status_before=current["status"],
            request_summary={"ar_invoice_id": ar_invoice_id, "action_key": action_key, **request.model_dump()},
            validation_errors=self._validate_action(current, record, action, request, lines),
        )

    def commit_action(
        self,
        ar_invoice_id: str,
        action_key: str,
        request: ARInvoiceActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action = self._normalize_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_action(ar_invoice_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        invoices = self._read_invoices_without_mutation()
        current = self._find_invoice(invoices, ar_invoice_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"AR invoice not found: {ar_invoice_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        invoice = preview["preview"]["invoice"]
        context = self._context(action, current["ar_invoice_id"])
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
        distributions = [
            self._stamp_distribution(
                distribution,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for distribution in preview["preview"]["distributions"]
        ]
        self._replace_invoice(invoices, current["ar_invoice_id"], record)
        self._replace_invoice_distributions(current["ar_invoice_id"], distributions)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"ar_invoice": record, "distributions": distributions},
        )

    def _read_invoices_without_mutation(self) -> list[dict[str, Any]]:
        if not self.invoices_path.exists():
            return []
        return [self._from_invoice_csv(row) for row in read_erp_csv(self.invoices_path)]

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.lines_path.exists():
            return []
        return [self._from_line_csv(row) for row in read_erp_csv(self.lines_path)]

    def _read_distributions_without_mutation(self) -> list[dict[str, Any]]:
        if not self.distributions_path.exists():
            return []
        return [self._from_distribution_csv(row) for row in read_erp_csv(self.distributions_path)]

    def _write_invoices(self, invoices: list[dict[str, Any]]) -> None:
        write_erp_csv(self.invoices_path, [self._to_invoice_csv(invoice) for invoice in invoices], AR_INVOICE_FIELDS)

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(self.lines_path, [self._to_line_csv(line) for line in lines], AR_INVOICE_LINE_FIELDS)

    def _write_distributions(self, distributions: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.distributions_path,
            [self._to_distribution_csv(distribution) for distribution in distributions],
            AR_INVOICE_DISTRIBUTION_FIELDS,
        )

    def _replace_invoice(self, invoices: list[dict[str, Any]], ar_invoice_id: str, record: dict[str, Any]) -> None:
        self._write_invoices(
            [record if invoice["ar_invoice_id"] == ar_invoice_id else invoice for invoice in invoices]
        )

    def _replace_invoice_lines(self, ar_invoice_id: str, replacement_lines: list[dict[str, Any]]) -> None:
        existing = [line for line in self._read_lines_without_mutation() if line["ar_invoice_id"] != ar_invoice_id]
        self._write_lines([*existing, *replacement_lines])

    def _replace_invoice_distributions(
        self,
        ar_invoice_id: str,
        replacement_distributions: list[dict[str, Any]],
    ) -> None:
        existing = [
            distribution
            for distribution in self._read_distributions_without_mutation()
            if distribution["ar_invoice_id"] != ar_invoice_id
        ]
        self._write_distributions([*existing, *replacement_distributions])

    def _new_invoice(self, request: ARInvoiceCreateRequest) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.invoice_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="Accounts Receivable",
            document_type="AR Invoice",
        )
        invoice_number = numbering["document_number"]
        ar_invoice_id = self._invoice_id(invoice_number)
        customer = self._find_customer(request.customer_id.strip())
        lines = self._build_lines(ar_invoice_id, request.lines)
        record = {
            "ar_invoice_id": ar_invoice_id,
            "invoice_number": invoice_number,
            "customer_id": request.customer_id.strip(),
            "customer_number": customer.get("customer_number", "") if customer else "",
            "invoice_date": request.invoice_date.strip(),
            "due_date": request.due_date.strip(),
            "posting_date": request.posting_date.strip(),
            "period_id": request.period_id.strip(),
            "payment_terms": request.payment_terms.strip(),
            "currency": request.currency.strip().upper(),
            "subtotal_amount": "0.00",
            "tax_amount": self._format_decimal(self._parse_decimal(request.tax_amount) or ZERO_MONEY),
            "shipping_amount": self._format_decimal(self._parse_decimal(request.shipping_amount) or ZERO_MONEY),
            "discount_amount": self._format_decimal(self._parse_decimal(request.discount_amount) or ZERO_MONEY),
            "total_amount": "0.00",
            "open_amount": "0.00",
            "status": "Draft",
            "approval_status": "Not Submitted",
            "payment_status": "Unpaid",
            "credit_hold_override": request.credit_hold_override,
            "credit_hold_override_reason": request.credit_hold_override_reason.strip(),
            "notes": request.notes.strip(),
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
        request: ARInvoiceUpdateRequest,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        customer = self._find_customer(request.customer_id.strip())
        lines = self._build_lines(current["ar_invoice_id"], request.lines)
        record = {
            **current,
            "customer_id": request.customer_id.strip(),
            "customer_number": customer.get("customer_number", "") if customer else "",
            "invoice_date": request.invoice_date.strip(),
            "due_date": request.due_date.strip(),
            "posting_date": request.posting_date.strip(),
            "period_id": request.period_id.strip(),
            "payment_terms": request.payment_terms.strip(),
            "currency": request.currency.strip().upper(),
            "tax_amount": self._format_decimal(self._parse_decimal(request.tax_amount) or ZERO_MONEY),
            "shipping_amount": self._format_decimal(self._parse_decimal(request.shipping_amount) or ZERO_MONEY),
            "discount_amount": self._format_decimal(self._parse_decimal(request.discount_amount) or ZERO_MONEY),
            "credit_hold_override": request.credit_hold_override,
            "credit_hold_override_reason": request.credit_hold_override_reason.strip(),
            "notes": request.notes.strip(),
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
        ar_invoice_id: str,
        line_requests: list[ARInvoiceLineRequest],
    ) -> list[dict[str, Any]]:
        lines = []
        for index, request in enumerate(line_requests, start=1):
            quantity = self._parse_decimal(request.quantity)
            unit_price = self._parse_decimal(request.unit_price)
            line_amount = self._parse_decimal(request.line_amount)
            computed_line_amount = (quantity or ZERO_QUANTITY) * (unit_price or ZERO_MONEY)
            if str(request.line_amount).strip() == "":
                line_amount = computed_line_amount
            lines.append(
                {
                    "ar_invoice_line_id": self._line_id(ar_invoice_id, index),
                    "ar_invoice_id": ar_invoice_id,
                    "line_number": str(index),
                    "item_description": request.item_description.strip(),
                    "category": request.category.strip(),
                    "quantity": self._format_decimal(quantity or ZERO_QUANTITY),
                    "unit_price": self._format_decimal(unit_price or ZERO_MONEY),
                    "line_amount": self._format_decimal(line_amount or ZERO_MONEY),
                    "revenue_account_code": request.revenue_account_code.strip(),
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
        discount = self._parse_decimal(record.get("discount_amount", "")) or ZERO_MONEY
        total = subtotal + tax + shipping - discount
        return {
            **record,
            "subtotal_amount": self._format_decimal(subtotal),
            "total_amount": self._format_decimal(total),
            "open_amount": self._format_decimal(total if record.get("status") == "Posted" else ZERO_MONEY),
        }

    def _build_distributions(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        distributions = [
            {
                "ar_invoice_distribution_id": self._distribution_id(record["ar_invoice_id"], 1),
                "ar_invoice_id": record["ar_invoice_id"],
                "distribution_type": "Accounts Receivable",
                "line_number": "0",
                "account_code": "Accounts Receivable",
                "debit_amount": record["total_amount"],
                "credit_amount": "0",
                "memo": f"AR invoice {record['invoice_number']} receivable",
                "created_at": "",
                "created_by": "",
                "updated_at": "",
                "updated_by": "",
                "source_workflow": SOURCE_WORKFLOW,
                "source_operation_id": "",
            }
        ]
        next_index = 2
        for line in lines:
            distributions.append(
                {
                    "ar_invoice_distribution_id": self._distribution_id(record["ar_invoice_id"], next_index),
                    "ar_invoice_id": record["ar_invoice_id"],
                    "distribution_type": "Revenue",
                    "line_number": line["line_number"],
                    "account_code": line.get("revenue_account_code", "") or "Revenue",
                    "debit_amount": "0",
                    "credit_amount": line.get("line_amount", "0"),
                    "memo": line.get("memo", "") or line.get("item_description", ""),
                    "created_at": "",
                    "created_by": "",
                    "updated_at": "",
                    "updated_by": "",
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                }
            )
            next_index += 1
        for distribution_type, amount, account_code in [
            ("Tax", record.get("tax_amount", "0"), "Sales Tax Payable"),
            ("Shipping", record.get("shipping_amount", "0"), "Shipping Revenue"),
        ]:
            if (self._parse_decimal(amount) or ZERO_MONEY) > ZERO_MONEY:
                distributions.append(
                    {
                        "ar_invoice_distribution_id": self._distribution_id(record["ar_invoice_id"], next_index),
                        "ar_invoice_id": record["ar_invoice_id"],
                        "distribution_type": distribution_type,
                        "line_number": "0",
                        "account_code": account_code,
                        "debit_amount": "0",
                        "credit_amount": amount,
                        "memo": f"{distribution_type} on {record['invoice_number']}",
                        "created_at": "",
                        "created_by": "",
                        "updated_at": "",
                        "updated_by": "",
                        "source_workflow": SOURCE_WORKFLOW,
                        "source_operation_id": "",
                    }
                )
                next_index += 1
        if (self._parse_decimal(record.get("discount_amount", "")) or ZERO_MONEY) > ZERO_MONEY:
            distributions.append(
                {
                    "ar_invoice_distribution_id": self._distribution_id(record["ar_invoice_id"], next_index),
                    "ar_invoice_id": record["ar_invoice_id"],
                    "distribution_type": "Discount",
                    "line_number": "0",
                    "account_code": "Sales Discounts",
                    "debit_amount": record["discount_amount"],
                    "credit_amount": "0",
                    "memo": f"Discount on {record['invoice_number']}",
                    "created_at": "",
                    "created_by": "",
                    "updated_at": "",
                    "updated_by": "",
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                }
            )
        return distributions

    def _action_record(
        self,
        current: dict[str, Any],
        action: str,
        request: ARInvoiceActionRequest,
    ) -> dict[str, Any]:
        record = {**current}
        actor = request.actor or DEFAULT_ACTOR
        if action == "SUBMIT_AR_INVOICE":
            record["status"] = "Pending Approval"
            record["approval_status"] = "Pending Approval"
            record["submitted_by"] = actor
        elif action == "APPROVE_AR_INVOICE":
            record["status"] = "Approved"
            record["approval_status"] = "Approved"
            record["approved_by"] = actor
        elif action == "REJECT_AR_INVOICE":
            record["status"] = "Rejected"
            record["approval_status"] = "Rejected"
            record["rejected_by"] = actor
            record["rejection_reason"] = request.reason.strip()
        elif action == "POST_AR_INVOICE":
            record["status"] = "Posted"
            record["approval_status"] = "Posted"
            record["payment_status"] = "Unpaid"
            record["posting_date"] = request.posting_date.strip() or current["posting_date"]
            record["period_id"] = request.period_id.strip() or current["period_id"]
            record["credit_hold_override"] = request.credit_hold_override or current.get("credit_hold_override", False)
            record["credit_hold_override_reason"] = (
                request.credit_hold_override_reason.strip()
                or current.get("credit_hold_override_reason", "")
            )
            record["posted_by"] = actor
        elif action == "VOID_AR_INVOICE":
            record["status"] = "Voided"
            record["approval_status"] = "Voided"
            record["open_amount"] = "0.00"
            record["voided_by"] = actor
            record["void_reason"] = request.reason.strip()
        return record

    def _validate_create(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        invoices: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_invoice(record, lines)
        if record["invoice_number"] and self._find_by_number(invoices, record["invoice_number"]):
            errors.append(
                validation_error(
                    field="invoice_number",
                    code="duplicate",
                    message="Invoice number must be unique.",
                    value=record["invoice_number"],
                )
            )
        return errors

    def _validate_update(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = []
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Only Draft AR invoices may be edited.",
                    value=current["status"],
                )
            )
        errors.extend(self._validate_invoice(record, lines))
        return errors

    def _validate_invoice(self, record: dict[str, Any], lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        errors = []
        errors.extend(self._validate_required_fields(record))
        errors.extend(self._validate_status_fields(record))
        errors.extend(self._validate_dates(record))
        errors.extend(self._validate_currency(record.get("currency", "")))
        errors.extend(self.config_resolver_service.validate_active_payment_terms(record.get("payment_terms", "")))
        errors.extend(self.config_resolver_service.validate_active_tax_code(record.get("_tax_code", "")))
        errors.extend(self._validate_customer(record.get("customer_id", "")))
        errors.extend(self._validate_amounts(record, lines))
        errors.extend(self._validate_lines(lines))
        return errors

    def _validate_required_fields(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in [
            "invoice_number",
            "customer_id",
            "invoice_date",
            "due_date",
            "payment_terms",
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
        return errors

    def _validate_status_fields(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        if record.get("status") not in AR_INVOICE_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="AR invoice status is not supported.",
                    value=record.get("status", ""),
                )
            )
        if record.get("approval_status") not in APPROVAL_STATUSES:
            errors.append(
                validation_error(
                    field="approval_status",
                    code="unsupported_approval_status",
                    message="AR invoice approval status is not supported.",
                    value=record.get("approval_status", ""),
                )
            )
        if record.get("payment_status") not in PAYMENT_STATUSES:
            errors.append(
                validation_error(
                    field="payment_status",
                    code="unsupported_payment_status",
                    message="AR invoice payment status is not supported.",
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
        if not currency or not CURRENCY_PATTERN.match(currency):
            return [
                validation_error(
                    field="currency",
                    code="invalid_currency",
                    message="Currency must be a three-letter ISO currency code.",
                    value=currency,
                )
            ]
        return self.config_resolver_service.validate_active_currency(currency)

    def _validate_customer(self, customer_id: str) -> list[dict[str, Any]]:
        if not customer_id:
            return []
        customer = self._find_customer(customer_id)
        if not customer:
            return [
                validation_error(
                    field="customer_id",
                    code="customer_not_found",
                    message="Customer must exist before AR invoice entry.",
                    value=customer_id,
                )
            ]
        if customer["status"] != "Active" or not self.customer_management_service.is_customer_invoice_eligible(customer_id):
            return [
                validation_error(
                    field="customer_id",
                    code="customer_not_invoice_eligible",
                    message="Customer must be Active before AR invoice entry.",
                    value=customer_id,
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
        discount = self._parse_decimal(record.get("discount_amount", ""))
        for field, amount in [("tax_amount", tax), ("shipping_amount", shipping), ("discount_amount", discount)]:
            if amount is None or amount < ZERO_MONEY:
                errors.append(
                    validation_error(
                        field=field,
                        code="invalid_amount",
                        message=f"{field.replace('_', ' ').title()} must be greater than or equal to zero.",
                        value=record.get(field, ""),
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
        expected_total = subtotal + (tax or ZERO_MONEY) + (shipping or ZERO_MONEY) - (discount or ZERO_MONEY)
        if self._parse_decimal(record.get("total_amount", "")) != expected_total:
            errors.append(
                validation_error(
                    field="total_amount",
                    code="total_mismatch",
                    message="Total amount must equal subtotal plus tax and shipping minus discount.",
                    value=record.get("total_amount", ""),
                )
            )
        expected_open = expected_total if record.get("status") == "Posted" else ZERO_MONEY
        if self._parse_decimal(record.get("open_amount", "")) != expected_open:
            errors.append(
                validation_error(
                    field="open_amount",
                    code="open_amount_mismatch",
                    message="Open amount must equal total amount only after posting.",
                    value=record.get("open_amount", ""),
                )
            )
        return errors

    def _validate_lines(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        errors = []
        if not lines:
            errors.append(
                validation_error(
                    field="lines",
                    code="minimum_lines",
                    message="At least one AR invoice line is required.",
                    value=0,
                )
            )
        for line in lines:
            field_prefix = f"lines[{line['line_number']}]"
            quantity = self._parse_decimal(line.get("quantity", ""))
            unit_price = self._parse_decimal(line.get("unit_price", ""))
            line_amount = self._parse_decimal(line.get("line_amount", ""))
            computed_line_amount = quantity * unit_price if quantity is not None and unit_price is not None else None
            if not line.get("_quantity_valid", True) or quantity is None or quantity <= ZERO_QUANTITY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity",
                        code="quantity_positive",
                        message="Quantity must be greater than zero.",
                        value=line.get("quantity", ""),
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
                        message="Line amount must equal quantity multiplied by unit price.",
                        value=line.get("line_amount", ""),
                    )
                )
            if line.get("revenue_account_code"):
                errors.extend(
                    self._validate_revenue_account(
                        f"{field_prefix}.revenue_account_code",
                        line["revenue_account_code"],
                    )
                )
        return errors

    def _validate_revenue_account(self, field: str, account_code: str) -> list[dict[str, Any]]:
        accounts = self.accounts_service.list_accounts()
        account = next((item for item in accounts if item["account_code"] == account_code), None)
        if not account:
            return [
                validation_error(
                    field=field,
                    code="account_not_found",
                    message="Revenue account code must exist.",
                    value=account_code,
                )
            ]
        if account["status"] != "Active" or not account["is_posting_account"]:
            return [
                validation_error(
                    field=field,
                    code="account_not_posting",
                    message="Revenue account must be an Active posting account.",
                    value=account_code,
                )
            ]
        return []

    def _validate_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        action: str,
        request: ARInvoiceActionRequest,
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        allowed_statuses = {
            "SUBMIT_AR_INVOICE": {"Draft"},
            "APPROVE_AR_INVOICE": {"Pending Approval"},
            "REJECT_AR_INVOICE": {"Pending Approval"},
            "POST_AR_INVOICE": {"Approved"},
            "VOID_AR_INVOICE": {"Draft", "Rejected"},
        }
        if current["status"] not in allowed_statuses.get(action, set()):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_status_transition",
                    message="AR invoice status transition is not supported.",
                    value=f"{current['status']} -> {record['status']}",
                )
            )
        if current["status"] in IMMUTABLE_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Posted and voided AR invoices are immutable.",
                    value=current["status"],
                )
            )
        if action in {"REJECT_AR_INVOICE", "VOID_AR_INVOICE"} and not request.reason.strip():
            errors.append(
                validation_error(
                    field="reason",
                    code="required",
                    message="Reason is required for reject and void actions.",
                )
            )
        if action in {"REJECT_AR_INVOICE", "VOID_AR_INVOICE"}:
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.reason,
                    module="Accounts Receivable",
                    workflow=SOURCE_WORKFLOW,
                    reason_type="Reject" if action == "REJECT_AR_INVOICE" else "Void",
                    field="reason",
                )
            )
        if action == "POST_AR_INVOICE":
            errors.extend(self._validate_posting(record, request))
        errors.extend(self._validate_amounts(record, lines))
        return errors

    def _validate_posting(
        self,
        record: dict[str, Any],
        request: ARInvoiceActionRequest,
    ) -> list[dict[str, Any]]:
        errors = []
        posting_date = request.posting_date.strip() or record.get("posting_date", "")
        period_id = request.period_id.strip() or record.get("period_id", "")
        customer = self._find_customer(record.get("customer_id", ""))
        if not posting_date:
            errors.append(
                validation_error(
                    field="posting_date",
                    code="required",
                    message="Posting date is required before posting an AR invoice.",
                )
            )
        if not period_id:
            errors.append(
                validation_error(
                    field="period_id",
                    code="required",
                    message="Fiscal period is required before posting an AR invoice.",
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
        if not customer:
            errors.append(
                validation_error(
                    field="customer_id",
                    code="customer_not_found",
                    message="Customer must exist before posting an AR invoice.",
                    value=record.get("customer_id", ""),
                )
            )
        elif customer["status"] != "Active":
            if customer["status"] == "Credit Hold" and request.credit_hold_override:
                if not request.credit_hold_override_reason.strip() and not record.get("credit_hold_override_reason", ""):
                    errors.append(
                        validation_error(
                            field="credit_hold_override_reason",
                            code="required",
                            message="Credit hold override requires a reason.",
                        )
                    )
            else:
                errors.append(
                    validation_error(
                        field="customer_id",
                        code="customer_not_invoice_eligible",
                        message="Customer must be Active before AR invoice posting unless a credit hold override is supplied.",
                        value=record.get("customer_id", ""),
                    )
                )
        return errors

    def _preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        distributions: list[dict[str, Any]],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        return build_preview_response(
            context=self._context(action, record["ar_invoice_id"]),
            request_summary=request_summary,
            preview_payload={
                "invoice": self._public_invoice(record),
                "lines": [self._public_line(line) for line in lines],
                "distributions": [self._public_distribution(distribution) for distribution in distributions],
                "status_before": status_before,
                "status_after": record["status"],
                "accounting_impact": self._accounting_impact(record, distributions),
                "open_balance_after_commit": record["open_amount"] if record["status"] == "Posted" else "0.00",
                "numbering_sequence": record.get("_numbering_sequence", {}),
                "payment_terms_metadata": record.get("_payment_terms_metadata", {}),
                "tax_code_applied": record.get("_tax_calculation", {}),
                "tax_calculation_basis": record.get("_tax_calculation", {}).get("calculation_basis", "manual_tax_amount"),
                "module_setting_applied": self.config_resolver_service.module_setting_applied(
                    "Accounts Receivable",
                    "require_credit_hold_override",
                    default=False,
                ),
                "approval_rule_applied": self.config_resolver_service.approval_rule_applied(
                    module="Accounts Receivable",
                    workflow=SOURCE_WORKFLOW,
                    amount=record.get("total_amount", "0.00"),
                    currency=record.get("currency", ""),
                ),
            },
            impact_summary={
                "records_to_write": 1 + len(lines) + len(distributions) if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "gl_journal": "near_term_follow_up",
            },
            validation_errors=validation_errors,
        )

    def _accounting_impact(
        self,
        record: dict[str, Any],
        distributions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            "posting_date": record.get("posting_date", ""),
            "period_id": record.get("period_id", ""),
            "journal_creation": "not_implemented",
            "debits": [
                {
                    "account_code": distribution["account_code"],
                    "amount": distribution["debit_amount"],
                    "memo": distribution["memo"],
                }
                for distribution in distributions
                if (self._parse_decimal(distribution.get("debit_amount", "")) or ZERO_MONEY) > ZERO_MONEY
            ],
            "credits": [
                {
                    "account_code": distribution["account_code"],
                    "amount": distribution["credit_amount"],
                    "memo": distribution["memo"],
                }
                for distribution in distributions
                if (self._parse_decimal(distribution.get("credit_amount", "")) or ZERO_MONEY) > ZERO_MONEY
            ],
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
        actions = {
            "submit": "SUBMIT_AR_INVOICE",
            "approve": "APPROVE_AR_INVOICE",
            "reject": "REJECT_AR_INVOICE",
            "post": "POST_AR_INVOICE",
            "void": "VOID_AR_INVOICE",
        }
        normalized = action_key.strip().lower()
        if normalized not in actions:
            raise HTTPException(status_code=404, detail=f"Unsupported AR invoice action: {action_key}")
        return actions[normalized]

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Accounts Receivable",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="ar_invoice",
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

    def _stamp_distribution(
        self,
        distribution: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_distribution(distribution),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        return record

    def _result_summary(self, invoice: dict[str, Any]) -> dict[str, Any]:
        return {
            "invoice_number": invoice["invoice_number"],
            "customer_id": invoice["customer_id"],
            "customer_number": invoice["customer_number"],
            "total_amount": invoice["total_amount"],
            "open_amount": invoice["open_amount"],
            "approval_status": invoice["approval_status"],
            "payment_status": invoice["payment_status"],
            "posting_date": invoice["posting_date"],
            "period_id": invoice["period_id"],
            "credit_hold_override": invoice["credit_hold_override"],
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
            "module_settings_applied": {
                "require_credit_hold_override": metadata.get("module_setting_applied", {}).get("effective_value", ""),
            },
        }

    def _find_customer(self, customer_id_or_number: str) -> dict[str, Any] | None:
        lookup = customer_id_or_number.strip().lower()
        if not lookup:
            return None
        return next(
            (
                customer
                for customer in self.customer_management_service.list_customers()
                if customer["customer_id"].lower() == lookup or customer["customer_number"].lower() == lookup
            ),
            None,
        )

    def _is_open_balance_invoice(self, invoice: dict[str, Any]) -> bool:
        return (
            invoice.get("status") == "Posted"
            and invoice.get("payment_status") in OPEN_BALANCE_PAYMENT_STATUSES
            and (self._parse_decimal(invoice.get("open_amount", "")) or ZERO_MONEY) > ZERO_MONEY
        )

    def _is_cash_receipt_eligible_record(self, invoice: dict[str, Any]) -> bool:
        return self._is_open_balance_invoice(invoice)

    def _find_invoice(self, invoices: list[dict[str, Any]], ar_invoice_id: str) -> dict[str, Any] | None:
        return next((invoice for invoice in invoices if invoice["ar_invoice_id"] == ar_invoice_id), None)

    def _find_by_number(self, invoices: list[dict[str, Any]], invoice_number: str) -> dict[str, Any] | None:
        normalized = invoice_number.strip().lower()
        return next((invoice for invoice in invoices if invoice["invoice_number"].lower() == normalized), None)

    def _find_by_id_or_number(
        self,
        invoices: list[dict[str, Any]],
        ar_invoice_id_or_number: str,
    ) -> dict[str, Any] | None:
        normalized = ar_invoice_id_or_number.strip().lower()
        return next(
            (
                invoice
                for invoice in invoices
                if invoice["ar_invoice_id"].lower() == normalized
                or invoice["invoice_number"].lower() == normalized
            ),
            None,
        )

    def _lines_by_invoice(self, lines: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for line in lines:
            grouped.setdefault(line["ar_invoice_id"], []).append(line)
        return {invoice_id: self._sort_lines(items) for invoice_id, items in grouped.items()}

    def _lines_for_invoice(self, lines: list[dict[str, Any]], ar_invoice_id: str) -> list[dict[str, Any]]:
        return self._sort_lines([line for line in lines if line["ar_invoice_id"] == ar_invoice_id])

    def _distributions_for_invoice(
        self,
        distributions: list[dict[str, Any]],
        ar_invoice_id: str,
    ) -> list[dict[str, Any]]:
        return sorted(
            [distribution for distribution in distributions if distribution["ar_invoice_id"] == ar_invoice_id],
            key=lambda distribution: distribution["ar_invoice_distribution_id"],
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
        return f"ARINV-{safe_part or 'INVOICE'}"

    def _line_id(self, ar_invoice_id: str, line_number: int) -> str:
        return f"{ar_invoice_id}-L{line_number:03d}"

    def _distribution_id(self, ar_invoice_id: str, distribution_number: int) -> str:
        return f"{ar_invoice_id}-D{distribution_number:03d}"

    def _create_request_summary(self, request: ARInvoiceCreateRequest) -> dict[str, Any]:
        return request.model_dump()

    def _public_invoice(self, invoice: dict[str, Any]) -> dict[str, Any]:
        return {field: invoice.get(field, "") for field in AR_INVOICE_FIELDS}

    def _public_line(self, line: dict[str, Any]) -> dict[str, Any]:
        return {field: line.get(field, "") for field in AR_INVOICE_LINE_FIELDS}

    def _public_distribution(self, distribution: dict[str, Any]) -> dict[str, Any]:
        return {field: distribution.get(field, "") for field in AR_INVOICE_DISTRIBUTION_FIELDS}

    def _from_invoice_csv(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = {field: row.get(field, "") for field in AR_INVOICE_FIELDS}
        normalized["credit_hold_override"] = str(normalized["credit_hold_override"]).strip().lower() == "true"
        return normalized

    def _from_line_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in AR_INVOICE_LINE_FIELDS}

    def _from_distribution_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in AR_INVOICE_DISTRIBUTION_FIELDS}

    def _to_invoice_csv(self, invoice: dict[str, Any]) -> dict[str, str]:
        return {
            field: (
                "true"
                if invoice.get(field) is True
                else "false"
                if invoice.get(field) is False
                else str(invoice.get(field, ""))
            )
            for field in AR_INVOICE_FIELDS
        }

    def _to_line_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in AR_INVOICE_LINE_FIELDS}

    def _to_distribution_csv(self, distribution: dict[str, Any]) -> dict[str, str]:
        return {field: str(distribution.get(field, "")) for field in AR_INVOICE_DISTRIBUTION_FIELDS}
