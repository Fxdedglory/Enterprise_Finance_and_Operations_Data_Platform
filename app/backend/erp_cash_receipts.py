"""Accounts Receivable cash receipts workflow."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_ar_invoices import ARInvoicesService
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

CASH_RECEIPT_FIELDS = [
    "cash_receipt_id",
    "receipt_number",
    "customer_id",
    "customer_number",
    "receipt_date",
    "posting_date",
    "period_id",
    "payment_method",
    "payment_reference",
    "currency",
    "receipt_amount",
    "applied_amount",
    "unapplied_amount",
    "status",
    "notes",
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

CASH_RECEIPT_APPLICATION_FIELDS = [
    "cash_receipt_application_id",
    "cash_receipt_id",
    "line_number",
    "ar_invoice_id",
    "invoice_number",
    "customer_id",
    "invoice_total_amount",
    "invoice_open_amount_before",
    "application_amount",
    "discount_taken",
    "writeoff_amount",
    "invoice_open_amount_after",
    "invoice_payment_status_before",
    "invoice_payment_status_after",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

SOURCE_WORKFLOW = "Cash Receipts"
DEFAULT_ACTOR = "ar.receipts@example.com"
ZERO_MONEY = Decimal("0.00")
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
CASH_RECEIPT_STATUSES = {"Draft", "Posted", "Voided"}
REFERENCE_REQUIRED_METHODS = {"ACH", "Check", "Wire", "Card", "Credit Card", "Electronic"}
PAYMENT_METHODS = {"ACH", "Check", "Wire", "Card", "Credit Card", "Electronic", "Cash", "Manual"}


class CashReceiptApplicationRequest(BaseModel):
    ar_invoice_id: str
    application_amount: str = ""
    discount_taken: str = "0.00"
    writeoff_amount: str = "0.00"
    memo: str = ""


class CashReceiptCreateRequest(BaseModel):
    receipt_number: str = ""
    customer_id: str = ""
    receipt_date: str = ""
    posting_date: str = ""
    period_id: str = ""
    payment_method: str = "ACH"
    payment_reference: str = ""
    currency: str = "USD"
    receipt_amount: str = "0.00"
    notes: str = ""
    applications: list[CashReceiptApplicationRequest] = []
    actor: str = DEFAULT_ACTOR


class CashReceiptUpdateRequest(BaseModel):
    customer_id: str
    receipt_date: str
    posting_date: str = ""
    period_id: str = ""
    payment_method: str = "ACH"
    payment_reference: str = ""
    currency: str = "USD"
    receipt_amount: str = "0.00"
    notes: str = ""
    applications: list[CashReceiptApplicationRequest] = []
    actor: str = DEFAULT_ACTOR


class CashReceiptApplyRequest(BaseModel):
    applications: list[CashReceiptApplicationRequest] = []
    actor: str = DEFAULT_ACTOR


class CashReceiptActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    posting_date: str = ""
    period_id: str = ""
    void_reason: str = ""


class CashReceiptsService:
    def __init__(
        self,
        *,
        receipts_path: Path = ERP_DATA_ROOT / "cash_receipts.csv",
        applications_path: Path = ERP_DATA_ROOT / "cash_receipt_applications.csv",
        customer_management_service: CustomerManagementService | None = None,
        ar_invoices_service: ARInvoicesService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.receipts_path = receipts_path
        self.applications_path = applications_path
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=receipts_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.customer_management_service = customer_management_service or CustomerManagementService(
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path
        )
        self.ar_invoices_service = ar_invoices_service or ARInvoicesService(
            customer_management_service=self.customer_management_service,
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path,
        )
        self.fiscal_periods_service = fiscal_periods_service or FiscalPeriodsService(
            workflow_operations_path=workflow_operations_path
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_cash_receipt_files(self) -> None:
        if not self.receipts_path.exists():
            write_erp_csv(self.receipts_path, [], CASH_RECEIPT_FIELDS)
        if not self.applications_path.exists():
            write_erp_csv(self.applications_path, [], CASH_RECEIPT_APPLICATION_FIELDS)

    def list_cash_receipts(self) -> list[dict[str, Any]]:
        self.ensure_cash_receipt_files()
        applications_by_receipt = self._applications_by_receipt(self._read_applications_without_mutation())
        receipts = []
        for receipt in self._read_receipts_without_mutation():
            applications = applications_by_receipt.get(receipt["cash_receipt_id"], [])
            receipts.append({**receipt, "application_count": len(applications)})
        return sorted(receipts, key=lambda item: (item["receipt_date"], item["receipt_number"]), reverse=True)

    def get_cash_receipt(self, cash_receipt_id: str) -> dict[str, Any]:
        self.ensure_cash_receipt_files()
        receipt = self._find_receipt(self._read_receipts_without_mutation(), cash_receipt_id)
        if not receipt:
            raise HTTPException(status_code=404, detail=f"Cash receipt not found: {cash_receipt_id}")
        applications = self._applications_for_receipt(
            self._read_applications_without_mutation(),
            receipt["cash_receipt_id"],
        )
        return {**receipt, "applications": applications, "application_count": len(applications)}

    def list_eligible_ar_invoices(self, customer_id: str = "") -> list[dict[str, Any]]:
        customer_lookup = customer_id.strip().lower()
        invoices = []
        for invoice in self.ar_invoices_service.list_ar_invoices():
            if not invoice.get("cash_receipt_eligible"):
                continue
            if customer_lookup and not (
                invoice["customer_id"].lower() == customer_lookup
                or invoice["customer_number"].lower() == customer_lookup
            ):
                continue
            invoices.append(
                {
                    **invoice,
                    "suggested_application_amount": invoice.get("open_amount", "0.00"),
                }
            )
        return sorted(invoices, key=lambda item: (item["due_date"], item["invoice_number"]))

    def customer_cash_receipt_history(self, customer_id_or_number: str) -> dict[str, Any]:
        lookup = customer_id_or_number.strip().lower()
        receipts = [
            receipt
            for receipt in self._read_receipts_without_mutation()
            if receipt["status"] == "Posted"
            and (receipt["customer_id"].lower() == lookup or receipt["customer_number"].lower() == lookup)
        ]
        return {
            "customer_id": receipts[0]["customer_id"] if receipts else customer_id_or_number,
            "customer_number": receipts[0]["customer_number"] if receipts else "",
            "receipt_count": len(receipts),
            "posted_receipt_amount": self._format_decimal(
                sum(
                    (self._parse_decimal(receipt["receipt_amount"]) or ZERO_MONEY for receipt in receipts),
                    ZERO_MONEY,
                )
            ),
            "posted_applied_amount": self._format_decimal(
                sum(
                    (self._parse_decimal(receipt["applied_amount"]) or ZERO_MONEY for receipt in receipts),
                    ZERO_MONEY,
                )
            ),
            "posted_unapplied_amount": self._format_decimal(
                sum(
                    (self._parse_decimal(receipt["unapplied_amount"]) or ZERO_MONEY for receipt in receipts),
                    ZERO_MONEY,
                )
            ),
            "receipts": receipts,
        }

    def unapplied_cash(self, customer_id_or_number: str = "") -> dict[str, Any]:
        lookup = customer_id_or_number.strip().lower()
        receipts = []
        for receipt in self._read_receipts_without_mutation():
            if receipt["status"] != "Posted":
                continue
            if lookup and receipt["customer_id"].lower() != lookup and receipt["customer_number"].lower() != lookup:
                continue
            unapplied = self._parse_decimal(receipt["unapplied_amount"]) or ZERO_MONEY
            if unapplied > ZERO_MONEY:
                receipts.append(receipt)
        return {
            "unapplied_cash_amount": self._format_decimal(
                sum(
                    (self._parse_decimal(receipt["unapplied_amount"]) or ZERO_MONEY for receipt in receipts),
                    ZERO_MONEY,
                )
            ),
            "receipt_count": len(receipts),
            "receipts": receipts,
        }

    def ar_aging_adjusted_open_balances(self) -> list[dict[str, Any]]:
        return self.ar_invoices_service.ar_aging_inputs()

    def customer_balance_reporting(self, customer_id_or_number: str) -> dict[str, Any]:
        open_balance = self.ar_invoices_service.customer_open_balance(customer_id_or_number)
        unapplied = self.unapplied_cash(customer_id_or_number)
        net_balance = (self._parse_decimal(open_balance["open_balance"]) or ZERO_MONEY) - (
            self._parse_decimal(unapplied["unapplied_cash_amount"]) or ZERO_MONEY
        )
        return {
            **open_balance,
            "unapplied_cash_amount": unapplied["unapplied_cash_amount"],
            "net_customer_balance": self._format_decimal(net_balance),
        }

    def preview_create(self, request: CashReceiptCreateRequest) -> dict[str, Any]:
        receipts = self._read_receipts_without_mutation()
        invoices = self._invoice_snapshots([line.ar_invoice_id for line in request.applications])
        receipt, applications = self._new_receipt(request, invoices)
        return self._preview(
            action="CREATE_CASH_RECEIPT",
            receipt=receipt,
            applications=applications,
            request_summary=request.model_dump(),
            validation_errors=self._validate_create(receipt, applications, receipts),
        )

    def commit_create(
        self,
        request: CashReceiptCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_CASH_RECEIPT")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        receipts = self._read_receipts_without_mutation()
        applications = self._read_applications_without_mutation()
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        receipt = preview["preview"]["cash_receipt"]
        preview_applications = preview["preview"]["applications"]
        context = self._context("CREATE_CASH_RECEIPT", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=receipt["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(receipt, preview_applications, action="CREATE_CASH_RECEIPT"),
            timestamp=timestamp,
        )
        record = self._stamp_receipt(
            receipt,
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        stamped_applications = [
            self._stamp_application(
                application,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for application in preview_applications
        ]
        self._write_receipts([*receipts, record])
        self._write_applications([*applications, *stamped_applications])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"cash_receipt": record, "applications": stamped_applications},
        )

    def preview_update(self, cash_receipt_id: str, request: CashReceiptUpdateRequest) -> dict[str, Any]:
        receipts = self._read_receipts_without_mutation()
        current = self._find_receipt(receipts, cash_receipt_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Cash receipt not found: {cash_receipt_id}")
        invoices = self._invoice_snapshots([line.ar_invoice_id for line in request.applications])
        receipt, applications = self._updated_receipt(current, request, invoices)
        return self._preview(
            action="UPDATE_CASH_RECEIPT",
            receipt=receipt,
            applications=applications,
            status_before=current["status"],
            request_summary={"cash_receipt_id": cash_receipt_id, **request.model_dump()},
            validation_errors=self._validate_update(receipt, applications, current),
        )

    def commit_update(
        self,
        cash_receipt_id: str,
        request: CashReceiptUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_CASH_RECEIPT")
        preview = self.preview_update(cash_receipt_id, request)
        self._raise_for_invalid_preview(preview)

        receipts = self._read_receipts_without_mutation()
        current = self._find_receipt(receipts, cash_receipt_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Cash receipt not found: {cash_receipt_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        receipt = preview["preview"]["cash_receipt"]
        preview_applications = preview["preview"]["applications"]
        context = self._context("UPDATE_CASH_RECEIPT", current["cash_receipt_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=receipt["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(receipt, preview_applications, action="UPDATE_CASH_RECEIPT"),
            timestamp=timestamp,
        )
        record = self._stamp_receipt(
            {**receipt, "created_at": current["created_at"], "created_by": current["created_by"]},
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        stamped_applications = [
            self._stamp_application(
                application,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for application in preview_applications
        ]
        self._replace_receipt(receipts, current["cash_receipt_id"], record)
        self._replace_applications(current["cash_receipt_id"], stamped_applications)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"cash_receipt": record, "applications": stamped_applications},
        )

    def preview_apply(self, cash_receipt_id: str, request: CashReceiptApplyRequest) -> dict[str, Any]:
        receipts = self._read_receipts_without_mutation()
        current = self._find_receipt(receipts, cash_receipt_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Cash receipt not found: {cash_receipt_id}")
        invoices = self._invoice_snapshots([line.ar_invoice_id for line in request.applications])
        receipt = {**current}
        applications = self._build_applications(receipt["cash_receipt_id"], receipt["customer_id"], request.applications, invoices)
        receipt = self._receipt_with_totals(receipt, applications)
        return self._preview(
            action="APPLY_CASH_RECEIPT",
            receipt=receipt,
            applications=applications,
            status_before=current["status"],
            request_summary={"cash_receipt_id": cash_receipt_id, **request.model_dump()},
            validation_errors=self._validate_apply(receipt, applications, current),
        )

    def commit_apply(
        self,
        cash_receipt_id: str,
        request: CashReceiptApplyRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="APPLY_CASH_RECEIPT")
        preview = self.preview_apply(cash_receipt_id, request)
        self._raise_for_invalid_preview(preview)

        receipts = self._read_receipts_without_mutation()
        current = self._find_receipt(receipts, cash_receipt_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Cash receipt not found: {cash_receipt_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        receipt = preview["preview"]["cash_receipt"]
        preview_applications = preview["preview"]["applications"]
        context = self._context("APPLY_CASH_RECEIPT", current["cash_receipt_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=receipt["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(receipt, preview_applications, action="APPLY_CASH_RECEIPT"),
            timestamp=timestamp,
        )
        record = self._stamp_receipt(
            {**receipt, "created_at": current["created_at"], "created_by": current["created_by"]},
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        stamped_applications = [
            self._stamp_application(
                application,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for application in preview_applications
        ]
        self._replace_receipt(receipts, current["cash_receipt_id"], record)
        self._replace_applications(current["cash_receipt_id"], stamped_applications)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"cash_receipt": record, "applications": stamped_applications},
        )

    def preview_action(
        self,
        cash_receipt_id: str,
        action_key: str,
        request: CashReceiptActionRequest,
    ) -> dict[str, Any]:
        receipts = self._read_receipts_without_mutation()
        current = self._find_receipt(receipts, cash_receipt_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Cash receipt not found: {cash_receipt_id}")
        current_applications = self._applications_for_receipt(
            self._read_applications_without_mutation(),
            current["cash_receipt_id"],
        )
        action = self._normalize_action(action_key)
        receipt = self._action_receipt(current, action, request)
        applications = current_applications
        if action == "POST_CASH_RECEIPT":
            application_requests = self._application_requests_from_rows(current_applications)
            invoices = self._invoice_snapshots([line.ar_invoice_id for line in application_requests])
            applications = self._build_applications(
                current["cash_receipt_id"],
                current["customer_id"],
                application_requests,
                invoices,
            )
            receipt = self._receipt_with_totals(receipt, applications)
        return self._preview(
            action=action,
            receipt=receipt,
            applications=applications,
            status_before=current["status"],
            request_summary={"cash_receipt_id": cash_receipt_id, "action_key": action_key, **request.model_dump()},
            validation_errors=self._validate_action(current, receipt, applications, action, request),
        )

    def commit_action(
        self,
        cash_receipt_id: str,
        action_key: str,
        request: CashReceiptActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action = self._normalize_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_action(cash_receipt_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        receipts = self._read_receipts_without_mutation()
        current = self._find_receipt(receipts, cash_receipt_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Cash receipt not found: {cash_receipt_id}")
        current_applications = self._applications_for_receipt(
            self._read_applications_without_mutation(),
            current["cash_receipt_id"],
        )
        current_applications_by_id = {
            application["cash_receipt_application_id"]: application for application in current_applications
        }
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        receipt = preview["preview"]["cash_receipt"]
        preview_applications = preview["preview"]["applications"]
        context = self._context(action, current["cash_receipt_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=receipt["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(receipt, preview_applications, action=action),
            timestamp=timestamp,
        )
        record = self._stamp_receipt(
            {**receipt, "created_at": current["created_at"], "created_by": current["created_by"]},
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        stamped_applications = []
        for application in preview_applications:
            current_application = current_applications_by_id.get(application["cash_receipt_application_id"], {})
            stamped_applications.append(
                self._stamp_application(
                    {
                        **application,
                        "created_at": current_application.get("created_at", application.get("created_at", "")),
                        "created_by": current_application.get("created_by", application.get("created_by", "")),
                    },
                    timestamp=timestamp,
                    actor=actor,
                    operation_id=audit_event["operation_id"],
                )
            )
        self._replace_receipt(receipts, current["cash_receipt_id"], record)
        self._replace_applications(current["cash_receipt_id"], stamped_applications)
        invoice_updates = self._invoice_update_map(action, stamped_applications)
        if invoice_updates:
            self.ar_invoices_service.update_invoice_cash_receipt_balances(
                invoice_updates,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                source_workflow=SOURCE_WORKFLOW,
            )
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"cash_receipt": record, "applications": stamped_applications},
        )

    def _read_receipts_without_mutation(self) -> list[dict[str, Any]]:
        if not self.receipts_path.exists():
            return []
        return [self._from_receipt_csv(row) for row in read_erp_csv(self.receipts_path)]

    def _read_applications_without_mutation(self) -> list[dict[str, Any]]:
        if not self.applications_path.exists():
            return []
        return [self._from_application_csv(row) for row in read_erp_csv(self.applications_path)]

    def _write_receipts(self, receipts: list[dict[str, Any]]) -> None:
        write_erp_csv(self.receipts_path, [self._to_receipt_csv(receipt) for receipt in receipts], CASH_RECEIPT_FIELDS)

    def _write_applications(self, applications: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.applications_path,
            [self._to_application_csv(application) for application in applications],
            CASH_RECEIPT_APPLICATION_FIELDS,
        )

    def _replace_receipt(self, receipts: list[dict[str, Any]], cash_receipt_id: str, record: dict[str, Any]) -> None:
        self._write_receipts([record if receipt["cash_receipt_id"] == cash_receipt_id else receipt for receipt in receipts])

    def _replace_applications(
        self,
        cash_receipt_id: str,
        replacement_applications: list[dict[str, Any]],
    ) -> None:
        existing = [
            application
            for application in self._read_applications_without_mutation()
            if application["cash_receipt_id"] != cash_receipt_id
        ]
        self._write_applications([*existing, *replacement_applications])

    def _new_receipt(
        self,
        request: CashReceiptCreateRequest,
        invoices: dict[str, dict[str, Any]],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        receipt_number = request.receipt_number.strip()
        customer = self._find_customer(request.customer_id.strip())
        cash_receipt_id = self._receipt_id(receipt_number)
        applications = self._build_applications(
            cash_receipt_id,
            request.customer_id.strip(),
            request.applications,
            invoices,
        )
        receipt = {
            "cash_receipt_id": cash_receipt_id,
            "receipt_number": receipt_number,
            "customer_id": request.customer_id.strip(),
            "customer_number": customer.get("customer_number", "") if customer else "",
            "receipt_date": request.receipt_date.strip(),
            "posting_date": request.posting_date.strip(),
            "period_id": request.period_id.strip(),
            "payment_method": request.payment_method.strip(),
            "payment_reference": request.payment_reference.strip(),
            "currency": request.currency.strip().upper(),
            "receipt_amount": self._normalize_decimal(request.receipt_amount),
            "applied_amount": "0.00",
            "unapplied_amount": "0.00",
            "status": "Draft",
            "notes": request.notes.strip(),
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
            "_receipt_amount_valid": self._parse_decimal(request.receipt_amount) is not None,
        }
        return self._receipt_with_totals(receipt, applications), applications

    def _updated_receipt(
        self,
        current: dict[str, Any],
        request: CashReceiptUpdateRequest,
        invoices: dict[str, dict[str, Any]],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        customer = self._find_customer(request.customer_id.strip())
        applications = self._build_applications(
            current["cash_receipt_id"],
            request.customer_id.strip(),
            request.applications,
            invoices,
        )
        receipt = {
            **current,
            "customer_id": request.customer_id.strip(),
            "customer_number": customer.get("customer_number", "") if customer else "",
            "receipt_date": request.receipt_date.strip(),
            "posting_date": request.posting_date.strip(),
            "period_id": request.period_id.strip(),
            "payment_method": request.payment_method.strip(),
            "payment_reference": request.payment_reference.strip(),
            "currency": request.currency.strip().upper(),
            "receipt_amount": self._normalize_decimal(request.receipt_amount),
            "notes": request.notes.strip(),
            "_receipt_amount_valid": self._parse_decimal(request.receipt_amount) is not None,
        }
        return self._receipt_with_totals(receipt, applications), applications

    def _build_applications(
        self,
        cash_receipt_id: str,
        customer_id: str,
        line_requests: list[CashReceiptApplicationRequest],
        invoices: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        applications = []
        for index, request in enumerate(line_requests, start=1):
            requested_invoice_id = request.ar_invoice_id.strip()
            invoice = invoices.get(requested_invoice_id) or invoices.get(requested_invoice_id.lower(), {})
            invoice_id = invoice.get("ar_invoice_id", requested_invoice_id)
            open_before = self._parse_decimal(invoice.get("open_amount", "")) or ZERO_MONEY
            application_amount = self._parse_decimal(request.application_amount)
            discount_taken = self._parse_decimal(request.discount_taken)
            writeoff_amount = self._parse_decimal(request.writeoff_amount)
            reduction = (application_amount or ZERO_MONEY) + (discount_taken or ZERO_MONEY) + (
                writeoff_amount or ZERO_MONEY
            )
            open_after = open_before - reduction
            payment_status_after = invoice.get("payment_status", "")
            if reduction > ZERO_MONEY:
                payment_status_after = "Paid" if open_after <= ZERO_MONEY else "Partially Paid"
            applications.append(
                {
                    "cash_receipt_application_id": self._application_id(cash_receipt_id, index),
                    "cash_receipt_id": cash_receipt_id,
                    "line_number": str(index),
                    "ar_invoice_id": invoice_id,
                    "invoice_number": invoice.get("invoice_number", ""),
                    "customer_id": invoice.get("customer_id", customer_id),
                    "invoice_total_amount": self._normalize_decimal(invoice.get("total_amount", "0.00")),
                    "invoice_open_amount_before": self._format_decimal(open_before),
                    "application_amount": self._format_decimal(application_amount or ZERO_MONEY),
                    "discount_taken": self._format_decimal(discount_taken or ZERO_MONEY),
                    "writeoff_amount": self._format_decimal(writeoff_amount or ZERO_MONEY),
                    "invoice_open_amount_after": self._format_decimal(open_after),
                    "invoice_payment_status_before": invoice.get("payment_status", ""),
                    "invoice_payment_status_after": payment_status_after,
                    "memo": request.memo.strip(),
                    "created_at": "",
                    "created_by": "",
                    "updated_at": "",
                    "updated_by": "",
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                    "_requested_ar_invoice_id": requested_invoice_id,
                    "_invoice_status": invoice.get("status", ""),
                    "_invoice_currency": invoice.get("currency", ""),
                    "_application_amount_valid": application_amount is not None,
                    "_discount_taken_valid": discount_taken is not None,
                    "_writeoff_amount_valid": writeoff_amount is not None,
                }
            )
        return applications

    def _receipt_with_totals(
        self,
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
    ) -> dict[str, Any]:
        receipt_amount = self._parse_decimal(receipt.get("receipt_amount", "")) or ZERO_MONEY
        applied_amount = sum(
            (
                self._parse_decimal(application.get("application_amount", "")) or ZERO_MONEY
                for application in applications
            ),
            ZERO_MONEY,
        )
        return {
            **receipt,
            "applied_amount": self._format_decimal(applied_amount),
            "unapplied_amount": self._format_decimal(receipt_amount - applied_amount),
        }

    def _action_receipt(
        self,
        current: dict[str, Any],
        action: str,
        request: CashReceiptActionRequest,
    ) -> dict[str, Any]:
        receipt = {**current}
        actor = request.actor or DEFAULT_ACTOR
        if action == "POST_CASH_RECEIPT":
            receipt["status"] = "Posted"
            receipt["posting_date"] = request.posting_date.strip() or current["posting_date"]
            receipt["period_id"] = request.period_id.strip() or current["period_id"]
            receipt["posted_by"] = actor
        elif action == "VOID_CASH_RECEIPT":
            receipt["status"] = "Voided"
            receipt["voided_by"] = actor
            receipt["void_reason"] = request.void_reason.strip()
        return receipt

    def _validate_create(
        self,
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
        receipts: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_receipt(receipt, applications)
        if receipt["receipt_number"] and self._find_by_number(receipts, receipt["receipt_number"]):
            errors.append(
                validation_error(
                    field="receipt_number",
                    code="duplicate",
                    message="Receipt number must be unique.",
                    value=receipt["receipt_number"],
                )
            )
        return errors

    def _validate_update(
        self,
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = []
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Only Draft cash receipts may be edited.",
                    value=current["status"],
                )
            )
        errors.extend(self._validate_receipt(receipt, applications))
        return errors

    def _validate_apply(
        self,
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = []
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Only Draft cash receipts may receive application edits.",
                    value=current["status"],
                )
            )
        errors.extend(self._validate_receipt(receipt, applications))
        return errors

    def _validate_action(
        self,
        current: dict[str, Any],
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
        action: str,
        request: CashReceiptActionRequest,
    ) -> list[dict[str, Any]]:
        errors = []
        allowed_statuses = {
            "POST_CASH_RECEIPT": {"Draft"},
            "VOID_CASH_RECEIPT": {"Posted"},
        }
        if current["status"] not in allowed_statuses.get(action, set()):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_status_transition",
                    message="Cash receipt status transition is not supported.",
                    value=f"{current['status']} -> {receipt['status']}",
                )
            )
        if current["status"] == "Voided":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Voided cash receipts are immutable.",
                    value=current["status"],
                )
            )
        if action == "POST_CASH_RECEIPT":
            errors.extend(self._validate_receipt(receipt, applications, posting=True))
            errors.extend(self._validate_open_posting_period(receipt))
        if action == "VOID_CASH_RECEIPT":
            if not request.void_reason.strip():
                errors.append(
                    validation_error(
                        field="void_reason",
                        code="required",
                        message="Void reason is required.",
                    )
                )
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.void_reason,
                    module="Accounts Receivable",
                    workflow=SOURCE_WORKFLOW,
                    reason_type="Void",
                    field="void_reason",
                )
            )
            errors.extend(self._validate_void_reversal(applications))
        return errors

    def _validate_receipt(
        self,
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
        *,
        posting: bool = False,
    ) -> list[dict[str, Any]]:
        errors = []
        for field in ["receipt_number", "customer_id", "receipt_date", "payment_method", "currency"]:
            if not str(receipt.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        if posting:
            for field in ["posting_date", "period_id"]:
                if not str(receipt.get(field, "")).strip():
                    errors.append(
                        validation_error(
                            field=field,
                            code="required",
                            message=f"{field.replace('_', ' ').title()} is required for posting.",
                        )
                    )
        errors.extend(self._validate_dates(receipt))
        errors.extend(self._validate_customer(receipt.get("customer_id", "")))
        errors.extend(self._validate_payment_fields(receipt))
        errors.extend(self._validate_currency(receipt.get("currency", "")))
        errors.extend(self._validate_amounts(receipt, applications))
        errors.extend(self._validate_applications(receipt, applications))
        return errors

    def _validate_dates(self, receipt: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["receipt_date", "posting_date"]:
            if receipt.get(field) and not self._parse_date(receipt.get(field, "")):
                errors.append(
                    validation_error(
                        field=field,
                        code="invalid_date",
                        message=f"{field.replace('_', ' ').title()} must use YYYY-MM-DD.",
                        value=receipt.get(field, ""),
                    )
                )
        return errors

    def _validate_customer(self, customer_id: str) -> list[dict[str, Any]]:
        if not customer_id:
            return []
        customer = self._find_customer(customer_id)
        if not customer:
            return [
                validation_error(
                    field="customer_id",
                    code="customer_not_found",
                    message="Customer must exist before cash receipt entry.",
                    value=customer_id,
                )
            ]
        if customer["status"] != "Active":
            return [
                validation_error(
                    field="customer_id",
                    code="customer_not_active",
                    message="Customer must be Active before cash receipt entry.",
                    value=customer["status"],
                )
            ]
        return []

    def _validate_payment_fields(self, receipt: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        payment_method = receipt.get("payment_method", "")
        if payment_method and payment_method not in PAYMENT_METHODS:
            errors.append(
                validation_error(
                    field="payment_method",
                    code="unsupported_payment_method",
                    message="Payment method is not supported for cash receipts.",
                    value=payment_method,
                )
            )
        if payment_method in REFERENCE_REQUIRED_METHODS and not receipt.get("payment_reference", "").strip():
            errors.append(
                validation_error(
                    field="payment_reference",
                    code="required",
                    message="Payment reference is required for this payment method.",
                    value=payment_method,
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

    def _validate_amounts(
        self,
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        receipt_amount = self._parse_decimal(receipt.get("receipt_amount", ""))
        applied_amount = self._parse_decimal(receipt.get("applied_amount", ""))
        unapplied_amount = self._parse_decimal(receipt.get("unapplied_amount", ""))
        if not receipt.get("_receipt_amount_valid", True) or receipt_amount is None or receipt_amount <= ZERO_MONEY:
            errors.append(
                validation_error(
                    field="receipt_amount",
                    code="amount_positive",
                    message="Receipt amount must be greater than zero.",
                    value=receipt.get("receipt_amount", ""),
                )
            )
        expected_applied = sum(
            (
                self._parse_decimal(application.get("application_amount", "")) or ZERO_MONEY
                for application in applications
            ),
            ZERO_MONEY,
        )
        if applied_amount != expected_applied:
            errors.append(
                validation_error(
                    field="applied_amount",
                    code="applied_amount_mismatch",
                    message="Applied amount must equal the sum of application amounts.",
                    value=receipt.get("applied_amount", ""),
                )
            )
        expected_unapplied = (receipt_amount or ZERO_MONEY) - expected_applied
        if unapplied_amount != expected_unapplied:
            errors.append(
                validation_error(
                    field="unapplied_amount",
                    code="unapplied_amount_mismatch",
                    message="Unapplied amount must equal receipt amount minus applied cash.",
                    value=receipt.get("unapplied_amount", ""),
                )
            )
        if unapplied_amount is not None and unapplied_amount < ZERO_MONEY:
            errors.append(
                validation_error(
                    field="unapplied_amount",
                    code="application_exceeds_receipt",
                    message="Cash applications cannot exceed the receipt amount.",
                    value=receipt.get("unapplied_amount", ""),
                )
            )
        return errors

    def _validate_applications(
        self,
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        seen_invoice_ids: set[str] = set()
        for application in applications:
            field_prefix = f"applications[{application['line_number']}]"
            invoice_id = application.get("ar_invoice_id", "")
            if not application.get("_requested_ar_invoice_id", invoice_id):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ar_invoice_id",
                        code="required",
                        message="AR invoice is required for application lines.",
                    )
                )
                continue
            if not application.get("invoice_number"):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ar_invoice_id",
                        code="invoice_not_found",
                        message="AR invoice must exist before cash application.",
                        value=application.get("_requested_ar_invoice_id", invoice_id),
                    )
                )
                continue
            if invoice_id in seen_invoice_ids:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ar_invoice_id",
                        code="duplicate_invoice",
                        message="An AR invoice may appear only once on a cash receipt.",
                        value=invoice_id,
                    )
                )
            seen_invoice_ids.add(invoice_id)
            if application.get("_invoice_status") != "Posted":
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ar_invoice_id",
                        code="invoice_not_posted",
                        message="Only Posted AR invoices may receive cash applications.",
                        value=application.get("_invoice_status", ""),
                    )
                )
            if application.get("customer_id") != receipt.get("customer_id"):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.customer_id",
                        code="customer_mismatch",
                        message="Cash receipt applications must use invoices for the same customer.",
                        value=application.get("customer_id", ""),
                    )
                )
            if application.get("_invoice_currency") and application.get("_invoice_currency") != receipt.get("currency"):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.currency",
                        code="currency_mismatch",
                        message="Invoice currency must match receipt currency.",
                        value=application.get("_invoice_currency", ""),
                    )
                )
            errors.extend(self._validate_application_amounts(application, field_prefix))
        return errors

    def _validate_application_amounts(
        self,
        application: dict[str, Any],
        field_prefix: str,
    ) -> list[dict[str, Any]]:
        errors = []
        open_before = self._parse_decimal(application.get("invoice_open_amount_before", "")) or ZERO_MONEY
        application_amount = self._parse_decimal(application.get("application_amount", ""))
        discount_taken = self._parse_decimal(application.get("discount_taken", ""))
        writeoff_amount = self._parse_decimal(application.get("writeoff_amount", ""))
        if (
            not application.get("_application_amount_valid", True)
            or application_amount is None
            or application_amount <= ZERO_MONEY
        ):
            errors.append(
                validation_error(
                    field=f"{field_prefix}.application_amount",
                    code="amount_positive",
                    message="Application amount must be greater than zero.",
                    value=application.get("application_amount", ""),
                )
            )
        elif application_amount > open_before:
            errors.append(
                validation_error(
                    field=f"{field_prefix}.application_amount",
                    code="amount_exceeds_open_invoice",
                    message="Application amount cannot exceed the invoice open amount.",
                    value=application.get("application_amount", ""),
                )
            )
        for field, amount, valid_key in [
            ("discount_taken", discount_taken, "_discount_taken_valid"),
            ("writeoff_amount", writeoff_amount, "_writeoff_amount_valid"),
        ]:
            if not application.get(valid_key, True) or amount is None or amount < ZERO_MONEY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.{field}",
                        code="invalid_amount",
                        message=f"{field.replace('_', ' ').title()} must be greater than or equal to zero.",
                        value=application.get(field, ""),
                    )
                )
        reduction = (application_amount or ZERO_MONEY) + (discount_taken or ZERO_MONEY) + (
            writeoff_amount or ZERO_MONEY
        )
        expected_after = open_before - reduction
        if reduction > open_before:
            errors.append(
                validation_error(
                    field=f"{field_prefix}.application_amount",
                    code="amount_exceeds_open_invoice",
                    message="Application, discount, and writeoff cannot exceed the invoice open amount.",
                    value=self._format_decimal(reduction),
                )
            )
        if self._parse_decimal(application.get("invoice_open_amount_after", "")) != expected_after:
            errors.append(
                validation_error(
                    field=f"{field_prefix}.invoice_open_amount_after",
                    code="open_amount_mismatch",
                    message="Invoice open amount after application must equal open amount before minus reductions.",
                    value=application.get("invoice_open_amount_after", ""),
                )
            )
        return errors

    def _validate_open_posting_period(self, receipt: dict[str, Any]) -> list[dict[str, Any]]:
        if not receipt.get("posting_date") or not receipt.get("period_id"):
            return []
        open_period = self.fiscal_periods_service.get_open_posting_period(receipt["posting_date"])
        if not open_period:
            return [
                validation_error(
                    field="posting_date",
                    code="period_not_open",
                    message="Posting date must fall in an Open fiscal period.",
                    value=receipt["posting_date"],
                )
            ]
        if receipt["period_id"] != open_period["period_id"]:
            return [
                validation_error(
                    field="period_id",
                    code="period_mismatch",
                    message="Period ID must match the Open fiscal period for the posting date.",
                    value=receipt["period_id"],
                )
            ]
        return []

    def _validate_void_reversal(self, applications: list[dict[str, Any]]) -> list[dict[str, Any]]:
        errors = []
        invoice_snapshots = self._invoice_snapshots([application["ar_invoice_id"] for application in applications])
        for application in applications:
            field_prefix = f"applications[{application['line_number']}]"
            invoice = invoice_snapshots.get(application["ar_invoice_id"])
            if not invoice:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ar_invoice_id",
                        code="invoice_not_found",
                        message="AR invoice must exist before cash receipt void reversal.",
                        value=application["ar_invoice_id"],
                    )
                )
                continue
            if invoice.get("status") != "Posted":
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ar_invoice_id",
                        code="invoice_not_posted",
                        message="Only Posted AR invoices can be reversed during receipt void.",
                        value=invoice.get("status", ""),
                    )
                )
            current_open = self._parse_decimal(invoice.get("open_amount", "")) or ZERO_MONEY
            expected_open = self._parse_decimal(application.get("invoice_open_amount_after", "")) or ZERO_MONEY
            if current_open != expected_open:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.invoice_open_amount_after",
                        code="unsafe_void_reversal",
                        message="Invoice balance has changed since posting; automatic receipt void is not safe.",
                        value=invoice.get("open_amount", ""),
                    )
                )
        return errors

    def _preview(
        self,
        *,
        action: str,
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        invoice_balance_updates = self._invoice_balance_updates(action, applications)
        return build_preview_response(
            context=self._context(action, receipt["cash_receipt_id"]),
            request_summary=request_summary,
            preview_payload={
                "cash_receipt": self._public_receipt(receipt),
                "applications": [self._public_application(application) for application in applications],
                "status_before": status_before,
                "status_after": receipt["status"],
                "invoice_balance_updates": invoice_balance_updates,
                "accounting_impact": self._accounting_impact(receipt, applications),
                "application_rule": "applied_amount sums cash applications only; discounts and writeoffs reduce invoice balance but not receipt cash.",
            },
            impact_summary={
                "records_to_write": 1 + len(applications) if not validation_errors else 0,
                "invoice_balance_updates": len(invoice_balance_updates) if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "gl_journal": "near_term_follow_up",
                "bank_reconciliation": "future_integration",
            },
            validation_errors=validation_errors,
        )

    def _accounting_impact(
        self,
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
    ) -> dict[str, Any]:
        total_reductions = sum(
            (
                (self._parse_decimal(application.get("application_amount", "")) or ZERO_MONEY)
                + (self._parse_decimal(application.get("discount_taken", "")) or ZERO_MONEY)
                + (self._parse_decimal(application.get("writeoff_amount", "")) or ZERO_MONEY)
                for application in applications
            )
            ,
            ZERO_MONEY,
        )
        return {
            "posting_date": receipt.get("posting_date", ""),
            "period_id": receipt.get("period_id", ""),
            "cash_debit": receipt.get("receipt_amount", "0"),
            "accounts_receivable_reduction": self._format_decimal(total_reductions),
            "applied_cash": receipt.get("applied_amount", "0"),
            "unapplied_cash": receipt.get("unapplied_amount", "0"),
            "currency": receipt.get("currency", ""),
            "journal_creation": "not_implemented",
            "bank_reconciliation": "not_implemented",
        }

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _normalize_action(self, action_key: str) -> str:
        normalized = action_key.strip().lower().replace("_", "-")
        actions = {
            "post": "POST_CASH_RECEIPT",
            "void": "VOID_CASH_RECEIPT",
        }
        if normalized not in actions:
            raise HTTPException(status_code=404, detail=f"Unsupported cash receipt action: {action_key}")
        return actions[normalized]

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Accounts Receivable",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="cash_receipt",
            record_id=record_id,
        )

    def _stamp_receipt(
        self,
        receipt: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_receipt(receipt),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        if receipt["status"] == "Posted" and not record["posted_at"]:
            record["posted_at"] = timestamp
        if receipt["status"] == "Voided" and not record["voided_at"]:
            record["voided_at"] = timestamp
        return record

    def _stamp_application(
        self,
        application: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_application(application),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        return record

    def _result_summary(
        self,
        receipt: dict[str, Any],
        applications: list[dict[str, Any]],
        *,
        action: str,
    ) -> dict[str, Any]:
        return {
            "receipt_number": receipt["receipt_number"],
            "customer_id": receipt["customer_id"],
            "customer_number": receipt["customer_number"],
            "receipt_amount": receipt["receipt_amount"],
            "applied_amount": receipt["applied_amount"],
            "unapplied_amount": receipt["unapplied_amount"],
            "affected_invoice_ids": [application["ar_invoice_id"] for application in applications],
            "invoice_balance_updates": self._invoice_balance_updates(action, applications),
            "posting_date": receipt["posting_date"],
            "period_id": receipt["period_id"],
        }

    def _invoice_balance_updates(
        self,
        action: str,
        applications: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        if action not in {"POST_CASH_RECEIPT", "VOID_CASH_RECEIPT"}:
            return []
        updates = []
        for application in applications:
            if action == "POST_CASH_RECEIPT":
                open_before = application["invoice_open_amount_before"]
                open_after = application["invoice_open_amount_after"]
                status_before = application["invoice_payment_status_before"]
                status_after = application["invoice_payment_status_after"]
            else:
                open_before = application["invoice_open_amount_after"]
                open_after = application["invoice_open_amount_before"]
                status_before = application["invoice_payment_status_after"]
                status_after = application["invoice_payment_status_before"]
            updates.append(
                {
                    "ar_invoice_id": application["ar_invoice_id"],
                    "invoice_number": application["invoice_number"],
                    "open_amount_before": open_before,
                    "open_amount_after": open_after,
                    "payment_status_before": status_before,
                    "payment_status_after": status_after,
                }
            )
        return updates

    def _invoice_update_map(self, action: str, applications: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
        if action == "POST_CASH_RECEIPT":
            return {
                application["ar_invoice_id"]: {
                    "open_amount": application["invoice_open_amount_after"],
                    "payment_status": application["invoice_payment_status_after"],
                }
                for application in applications
            }
        if action == "VOID_CASH_RECEIPT":
            return {
                application["ar_invoice_id"]: {
                    "open_amount": application["invoice_open_amount_before"],
                    "payment_status": application["invoice_payment_status_before"],
                }
                for application in applications
            }
        return {}

    def _invoice_snapshots(self, invoice_ids: list[str]) -> dict[str, dict[str, Any]]:
        requested = {invoice_id.strip().lower() for invoice_id in invoice_ids if invoice_id.strip()}
        snapshots: dict[str, dict[str, Any]] = {}
        if not requested:
            return snapshots
        for invoice in self.ar_invoices_service.list_ar_invoices():
            keys = {invoice["ar_invoice_id"].lower(), invoice["invoice_number"].lower()}
            if not keys.intersection(requested):
                continue
            public_invoice = {
                key: value
                for key, value in invoice.items()
                if key
                in {
                    "ar_invoice_id",
                    "invoice_number",
                    "customer_id",
                    "customer_number",
                    "status",
                    "payment_status",
                    "currency",
                    "total_amount",
                    "open_amount",
                    "invoice_date",
                    "due_date",
                }
            }
            snapshots[invoice["ar_invoice_id"]] = public_invoice
            snapshots[invoice["invoice_number"]] = public_invoice
            snapshots[invoice["ar_invoice_id"].lower()] = public_invoice
            snapshots[invoice["invoice_number"].lower()] = public_invoice
        return snapshots

    def _application_requests_from_rows(
        self,
        applications: list[dict[str, Any]],
    ) -> list[CashReceiptApplicationRequest]:
        return [
            CashReceiptApplicationRequest(
                ar_invoice_id=application["ar_invoice_id"],
                application_amount=application["application_amount"],
                discount_taken=application["discount_taken"],
                writeoff_amount=application["writeoff_amount"],
                memo=application["memo"],
            )
            for application in applications
        ]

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

    def _find_receipt(self, receipts: list[dict[str, Any]], cash_receipt_id: str) -> dict[str, Any] | None:
        lookup = cash_receipt_id.strip().lower()
        return next(
            (
                receipt
                for receipt in receipts
                if receipt["cash_receipt_id"].lower() == lookup or receipt["receipt_number"].lower() == lookup
            ),
            None,
        )

    def _find_by_number(self, receipts: list[dict[str, Any]], receipt_number: str) -> dict[str, Any] | None:
        normalized = receipt_number.strip().lower()
        return next((receipt for receipt in receipts if receipt["receipt_number"].lower() == normalized), None)

    def _applications_by_receipt(
        self,
        applications: list[dict[str, Any]],
    ) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for application in applications:
            grouped.setdefault(application["cash_receipt_id"], []).append(application)
        return {receipt_id: self._sort_applications(items) for receipt_id, items in grouped.items()}

    def _applications_for_receipt(
        self,
        applications: list[dict[str, Any]],
        cash_receipt_id: str,
    ) -> list[dict[str, Any]]:
        return self._sort_applications(
            [application for application in applications if application["cash_receipt_id"] == cash_receipt_id]
        )

    def _sort_applications(self, applications: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return sorted(applications, key=lambda application: int(str(application.get("line_number") or "0")))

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

    def _normalize_decimal(self, value: Any) -> str:
        amount = self._parse_decimal(value)
        return self._format_decimal(amount or ZERO_MONEY)

    def _format_decimal(self, value: Decimal) -> str:
        text = format(value.normalize(), "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return text or "0"

    def _receipt_id(self, receipt_number: str) -> str:
        safe_part = "".join(ch if ch.isalnum() else "-" for ch in receipt_number.upper()).strip("-")
        return f"CR-{safe_part or 'RECEIPT'}"

    def _application_id(self, cash_receipt_id: str, line_number: int) -> str:
        return f"{cash_receipt_id}-A{line_number:03d}"

    def _public_receipt(self, receipt: dict[str, Any]) -> dict[str, Any]:
        return {field: receipt.get(field, "") for field in CASH_RECEIPT_FIELDS}

    def _public_application(self, application: dict[str, Any]) -> dict[str, Any]:
        return {field: application.get(field, "") for field in CASH_RECEIPT_APPLICATION_FIELDS}

    def _from_receipt_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in CASH_RECEIPT_FIELDS}

    def _from_application_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in CASH_RECEIPT_APPLICATION_FIELDS}

    def _to_receipt_csv(self, receipt: dict[str, Any]) -> dict[str, str]:
        return {field: str(receipt.get(field, "")) for field in CASH_RECEIPT_FIELDS}

    def _to_application_csv(self, application: dict[str, Any]) -> dict[str, str]:
        return {field: str(application.get(field, "")) for field in CASH_RECEIPT_APPLICATION_FIELDS}
