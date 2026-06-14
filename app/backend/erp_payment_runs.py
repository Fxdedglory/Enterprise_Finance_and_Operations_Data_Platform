"""Accounts Payable payment run workflow."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_ap_invoices import APInvoicesService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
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

PAYMENT_RUN_FIELDS = [
    "payment_run_id",
    "payment_run_number",
    "payment_date",
    "payment_method",
    "currency",
    "status",
    "total_invoice_count",
    "total_payment_amount",
    "payment_reference",
    "notes",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "rejection_reason",
    "scheduled_at",
    "scheduled_by",
    "paid_at",
    "paid_by",
    "voided_at",
    "voided_by",
    "void_reason",
    "canceled_at",
    "canceled_by",
    "cancel_reason",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

PAYMENT_RUN_LINE_FIELDS = [
    "payment_run_line_id",
    "payment_run_id",
    "line_number",
    "ap_invoice_id",
    "invoice_number",
    "vendor_id",
    "vendor_invoice_number",
    "due_date",
    "invoice_total_amount",
    "payment_amount",
    "discount_amount",
    "net_payment_amount",
    "payment_status_before",
    "payment_status_after",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

SOURCE_WORKFLOW = "Payment Runs"
DEFAULT_ACTOR = "ap.payments@example.com"
ZERO_MONEY = Decimal("0.00")
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
PAYMENT_RUN_STATUSES = {
    "Draft",
    "Pending Approval",
    "Approved",
    "Scheduled",
    "Paid",
    "Rejected",
    "Voided",
    "Canceled",
}
IMMUTABLE_STATUSES = {"Paid", "Voided", "Canceled"}
ACTIVE_PAYMENT_RUN_STATUSES = {"Scheduled", "Paid"}
PAYMENT_METHODS = {"ACH", "Check", "Wire", "Virtual Card", "Manual"}


class PaymentRunLineRequest(BaseModel):
    ap_invoice_id: str
    payment_amount: str = ""
    discount_amount: str = "0.00"
    memo: str = ""


class PaymentRunCreateRequest(BaseModel):
    payment_run_number: str
    payment_date: str
    payment_method: str
    currency: str = "USD"
    payment_reference: str = ""
    notes: str = ""
    lines: list[PaymentRunLineRequest]
    actor: str = DEFAULT_ACTOR


class PaymentRunUpdateRequest(BaseModel):
    payment_date: str
    payment_method: str
    currency: str = "USD"
    payment_reference: str = ""
    notes: str = ""
    lines: list[PaymentRunLineRequest]
    actor: str = DEFAULT_ACTOR


class PaymentRunActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    reason: str = ""
    payment_reference: str = ""


class PaymentRunsService:
    def __init__(
        self,
        *,
        runs_path: Path = ERP_DATA_ROOT / "payment_runs.csv",
        lines_path: Path = ERP_DATA_ROOT / "payment_run_lines.csv",
        ap_invoices_service: APInvoicesService | None = None,
        vendor_management_service: VendorManagementService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.runs_path = runs_path
        self.lines_path = lines_path
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=runs_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.ap_invoices_service = ap_invoices_service or APInvoicesService(
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path
        )
        self.vendor_management_service = vendor_management_service or VendorManagementService(
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_payment_run_files(self) -> None:
        if not self.runs_path.exists():
            write_erp_csv(self.runs_path, [], PAYMENT_RUN_FIELDS)
        if not self.lines_path.exists():
            write_erp_csv(self.lines_path, [], PAYMENT_RUN_LINE_FIELDS)

    def list_payment_runs(self) -> list[dict[str, Any]]:
        self.ensure_payment_run_files()
        lines_by_run = self._lines_by_run(self._read_lines_without_mutation())
        runs = []
        for run in self._read_runs_without_mutation():
            lines = lines_by_run.get(run["payment_run_id"], [])
            runs.append({**run, "line_count": len(lines)})
        return sorted(runs, key=lambda item: (item["payment_date"], item["payment_run_number"]))

    def get_payment_run(self, payment_run_id: str) -> dict[str, Any]:
        self.ensure_payment_run_files()
        run = self._find_run(self._read_runs_without_mutation(), payment_run_id)
        if not run:
            raise HTTPException(status_code=404, detail=f"Payment run not found: {payment_run_id}")
        lines = self._lines_for_run(self._read_lines_without_mutation(), payment_run_id)
        return {**run, "lines": lines, "line_count": len(lines)}

    def list_eligible_invoices(self) -> list[dict[str, Any]]:
        excluded_invoice_ids = self._invoice_ids_in_active_payment_runs()
        invoices = []
        for invoice in self.ap_invoices_service.list_payment_candidate_invoices():
            if invoice["ap_invoice_id"] in excluded_invoice_ids:
                continue
            if not self.vendor_management_service.is_vendor_transaction_eligible(invoice["vendor_id"]):
                continue
            invoices.append(
                {
                    **invoice,
                    "open_amount": invoice["total_amount"],
                    "suggested_payment_amount": invoice["total_amount"],
                }
            )
        return invoices

    def list_cash_management_obligations(self) -> list[dict[str, Any]]:
        runs = {
            run["payment_run_id"]: run
            for run in self._read_runs_without_mutation()
            if run["status"] in ACTIVE_PAYMENT_RUN_STATUSES
        }
        obligations = []
        for line in self._read_lines_without_mutation():
            run = runs.get(line["payment_run_id"])
            if not run:
                continue
            obligations.append(
                {
                    **line,
                    "payment_run_number": run["payment_run_number"],
                    "payment_date": run["payment_date"],
                    "payment_method": run["payment_method"],
                    "payment_reference": run["payment_reference"],
                    "payment_run_status": run["status"],
                }
            )
        return sorted(obligations, key=lambda item: (item["payment_date"], item["payment_run_number"]))

    def scheduled_ap_obligations(self, vendor_id_or_number: str = "") -> list[dict[str, Any]]:
        lookup = vendor_id_or_number.strip().lower()
        obligations = []
        for obligation in self.list_cash_management_obligations():
            if obligation["payment_run_status"] != "Scheduled":
                continue
            if lookup and obligation["vendor_id"].lower() != lookup:
                continue
            obligations.append(
                {
                    **obligation,
                    "scheduled_amount": obligation["net_payment_amount"],
                }
            )
        return obligations

    def preview_create(self, request: PaymentRunCreateRequest) -> dict[str, Any]:
        runs = self._read_runs_without_mutation()
        invoices = self._invoice_snapshots([line.ap_invoice_id for line in request.lines])
        run, lines = self._new_run(request, invoices)
        return self._preview(
            action="CREATE_PAYMENT_RUN",
            run=run,
            lines=lines,
            request_summary=request.model_dump(),
            validation_errors=self._validate_create(run, lines, runs, invoices),
        )

    def commit_create(
        self,
        request: PaymentRunCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_PAYMENT_RUN")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        runs = self._read_runs_without_mutation()
        lines = self._read_lines_without_mutation()
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        run = preview["preview"]["payment_run"]
        preview_lines = preview["preview"]["lines"]
        context = self._context("CREATE_PAYMENT_RUN", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=run["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(run, preview_lines),
            timestamp=timestamp,
        )
        record = self._stamp_run(
            run,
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
        self._write_runs([*runs, record])
        self._write_lines([*lines, *stamped_lines])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"payment_run": record, "lines": stamped_lines},
        )

    def preview_update(self, payment_run_id: str, request: PaymentRunUpdateRequest) -> dict[str, Any]:
        runs = self._read_runs_without_mutation()
        current = self._find_run(runs, payment_run_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Payment run not found: {payment_run_id}")
        invoices = self._invoice_snapshots([line.ap_invoice_id for line in request.lines])
        run, lines = self._updated_run(current, request, invoices)
        return self._preview(
            action="UPDATE_PAYMENT_RUN",
            run=run,
            lines=lines,
            status_before=current["status"],
            request_summary={"payment_run_id": payment_run_id, **request.model_dump()},
            validation_errors=self._validate_update(run, lines, current, invoices),
        )

    def commit_update(
        self,
        payment_run_id: str,
        request: PaymentRunUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_PAYMENT_RUN")
        preview = self.preview_update(payment_run_id, request)
        self._raise_for_invalid_preview(preview)

        runs = self._read_runs_without_mutation()
        current = self._find_run(runs, payment_run_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Payment run not found: {payment_run_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        run = preview["preview"]["payment_run"]
        preview_lines = preview["preview"]["lines"]
        context = self._context("UPDATE_PAYMENT_RUN", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=run["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(run, preview_lines),
            timestamp=timestamp,
        )
        record = self._stamp_run(
            {**run, "created_at": current["created_at"], "created_by": current["created_by"]},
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
            for line in preview_lines
        ]
        self._replace_run(runs, current["payment_run_id"], record)
        self._replace_run_lines(current["payment_run_id"], stamped_lines)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"payment_run": record, "lines": stamped_lines},
        )

    def preview_action(
        self,
        payment_run_id: str,
        action_key: str,
        request: PaymentRunActionRequest,
    ) -> dict[str, Any]:
        runs = self._read_runs_without_mutation()
        current = self._find_run(runs, payment_run_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Payment run not found: {payment_run_id}")
        current_lines = self._lines_for_run(self._read_lines_without_mutation(), payment_run_id)
        invoices = self._invoice_snapshots([line["ap_invoice_id"] for line in current_lines])
        action = self._normalize_action(action_key)
        run = self._action_run(current, action, request)
        lines = self._action_lines(current_lines, action)
        return self._preview(
            action=action,
            run=run,
            lines=lines,
            status_before=current["status"],
            request_summary={"payment_run_id": payment_run_id, "action_key": action_key, **request.model_dump()},
            validation_errors=self._validate_action(current, run, lines, action, request, invoices),
        )

    def commit_action(
        self,
        payment_run_id: str,
        action_key: str,
        request: PaymentRunActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action = self._normalize_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_action(payment_run_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        runs = self._read_runs_without_mutation()
        current = self._find_run(runs, payment_run_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Payment run not found: {payment_run_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        run = preview["preview"]["payment_run"]
        preview_lines = preview["preview"]["lines"]
        context = self._context(action, current["payment_run_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=run["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(run, preview_lines),
            timestamp=timestamp,
        )
        record = self._stamp_run(
            {**run, "created_at": current["created_at"], "created_by": current["created_by"]},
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
            )
            for line in preview_lines
        ]
        self._replace_run(runs, current["payment_run_id"], record)
        self._replace_run_lines(current["payment_run_id"], stamped_lines)
        invoice_updates = self._invoice_status_update_map(action, stamped_lines)
        if invoice_updates:
            self.ap_invoices_service.update_invoice_payment_statuses(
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
            result_summary={"payment_run": record, "lines": stamped_lines},
        )

    def _read_runs_without_mutation(self) -> list[dict[str, Any]]:
        if not self.runs_path.exists():
            return []
        return [self._from_run_csv(row) for row in read_erp_csv(self.runs_path)]

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.lines_path.exists():
            return []
        return [self._from_line_csv(row) for row in read_erp_csv(self.lines_path)]

    def _write_runs(self, runs: list[dict[str, Any]]) -> None:
        write_erp_csv(self.runs_path, [self._to_run_csv(run) for run in runs], PAYMENT_RUN_FIELDS)

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(self.lines_path, [self._to_line_csv(line) for line in lines], PAYMENT_RUN_LINE_FIELDS)

    def _replace_run(self, runs: list[dict[str, Any]], payment_run_id: str, record: dict[str, Any]) -> None:
        self._write_runs([record if run["payment_run_id"] == payment_run_id else run for run in runs])

    def _replace_run_lines(self, payment_run_id: str, replacement_lines: list[dict[str, Any]]) -> None:
        existing = [line for line in self._read_lines_without_mutation() if line["payment_run_id"] != payment_run_id]
        self._write_lines([*existing, *replacement_lines])

    def _new_run(
        self,
        request: PaymentRunCreateRequest,
        invoices: dict[str, dict[str, Any]],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        payment_run_number = request.payment_run_number.strip()
        payment_run_id = self._payment_run_id(payment_run_number)
        lines = self._build_lines(payment_run_id, request.lines, invoices)
        run = {
            "payment_run_id": payment_run_id,
            "payment_run_number": payment_run_number,
            "payment_date": request.payment_date.strip(),
            "payment_method": request.payment_method.strip(),
            "currency": request.currency.strip().upper(),
            "status": "Draft",
            "total_invoice_count": "0",
            "total_payment_amount": "0.00",
            "payment_reference": request.payment_reference.strip(),
            "notes": request.notes.strip(),
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "rejection_reason": "",
            "scheduled_at": "",
            "scheduled_by": "",
            "paid_at": "",
            "paid_by": "",
            "voided_at": "",
            "voided_by": "",
            "void_reason": "",
            "canceled_at": "",
            "canceled_by": "",
            "cancel_reason": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }
        return self._run_with_totals(run, lines), lines

    def _updated_run(
        self,
        current: dict[str, Any],
        request: PaymentRunUpdateRequest,
        invoices: dict[str, dict[str, Any]],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        lines = self._build_lines(current["payment_run_id"], request.lines, invoices)
        run = {
            **current,
            "payment_date": request.payment_date.strip(),
            "payment_method": request.payment_method.strip(),
            "currency": request.currency.strip().upper(),
            "payment_reference": request.payment_reference.strip(),
            "notes": request.notes.strip(),
        }
        return self._run_with_totals(run, lines), lines

    def _build_lines(
        self,
        payment_run_id: str,
        line_requests: list[PaymentRunLineRequest],
        invoices: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        lines = []
        for index, request in enumerate(line_requests, start=1):
            invoice_id = request.ap_invoice_id.strip()
            invoice = invoices.get(invoice_id, {})
            invoice_total = self._parse_decimal(invoice.get("total_amount", "")) or ZERO_MONEY
            payment_amount = self._parse_decimal(request.payment_amount)
            if str(request.payment_amount).strip() == "":
                payment_amount = invoice_total
            discount_amount = self._parse_decimal(request.discount_amount)
            net_payment_amount = (payment_amount or ZERO_MONEY) - (discount_amount or ZERO_MONEY)
            payment_status = invoice.get("payment_status", "")
            lines.append(
                {
                    "payment_run_line_id": self._line_id(payment_run_id, index),
                    "payment_run_id": payment_run_id,
                    "line_number": str(index),
                    "ap_invoice_id": invoice_id,
                    "invoice_number": invoice.get("invoice_number", ""),
                    "vendor_id": invoice.get("vendor_id", ""),
                    "vendor_invoice_number": invoice.get("vendor_invoice_number", ""),
                    "due_date": invoice.get("due_date", ""),
                    "invoice_total_amount": self._format_decimal(invoice_total),
                    "payment_amount": self._format_decimal(payment_amount or ZERO_MONEY),
                    "discount_amount": self._format_decimal(discount_amount or ZERO_MONEY),
                    "net_payment_amount": self._format_decimal(net_payment_amount),
                    "payment_status_before": payment_status,
                    "payment_status_after": payment_status,
                    "memo": request.memo.strip(),
                    "created_at": "",
                    "created_by": "",
                    "updated_at": "",
                    "updated_by": "",
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                    "_payment_amount_valid": payment_amount is not None,
                    "_discount_amount_valid": discount_amount is not None,
                    "_invoice_status": invoice.get("status", ""),
                    "_invoice_currency": invoice.get("currency", ""),
                    "_invoice_hold_reason": invoice.get("hold_reason", ""),
                }
            )
        return lines

    def _run_with_totals(self, run: dict[str, Any], lines: list[dict[str, Any]]) -> dict[str, Any]:
        total = sum(
            (self._parse_decimal(line.get("net_payment_amount", "")) or ZERO_MONEY for line in lines),
            ZERO_MONEY,
        )
        return {
            **run,
            "total_invoice_count": str(len(lines)),
            "total_payment_amount": self._format_decimal(total),
        }

    def _action_run(
        self,
        current: dict[str, Any],
        action: str,
        request: PaymentRunActionRequest,
    ) -> dict[str, Any]:
        run = {**current}
        actor = request.actor or DEFAULT_ACTOR
        if action == "SUBMIT_PAYMENT_RUN":
            run["status"] = "Pending Approval"
            run["submitted_by"] = actor
        elif action == "APPROVE_PAYMENT_RUN":
            run["status"] = "Approved"
            run["approved_by"] = actor
        elif action == "REJECT_PAYMENT_RUN":
            run["status"] = "Rejected"
            run["rejected_by"] = actor
            run["rejection_reason"] = request.reason.strip()
        elif action == "SCHEDULE_PAYMENT_RUN":
            run["status"] = "Scheduled"
            run["scheduled_by"] = actor
        elif action == "MARK_PAYMENT_RUN_PAID":
            run["status"] = "Paid"
            run["paid_by"] = actor
            if request.payment_reference.strip():
                run["payment_reference"] = request.payment_reference.strip()
        elif action == "CANCEL_PAYMENT_RUN":
            run["status"] = "Canceled"
            run["canceled_by"] = actor
            run["cancel_reason"] = request.reason.strip()
        elif action == "VOID_PAYMENT_RUN":
            run["status"] = "Voided"
            run["voided_by"] = actor
            run["void_reason"] = request.reason.strip()
        return run

    def _action_lines(self, lines: list[dict[str, Any]], action: str) -> list[dict[str, Any]]:
        status_after = {
            "SCHEDULE_PAYMENT_RUN": "Payment Scheduled",
            "MARK_PAYMENT_RUN_PAID": "Paid",
            "VOID_PAYMENT_RUN": "Not Scheduled",
        }.get(action)
        if not status_after:
            return [self._public_line(line) for line in lines]
        next_lines = []
        for line in lines:
            status_before = line.get("payment_status_after") or line.get("payment_status_before", "")
            next_lines.append(
                {
                    **self._public_line(line),
                    "payment_status_before": status_before,
                    "payment_status_after": status_after,
                }
            )
        return next_lines

    def _validate_create(
        self,
        run: dict[str, Any],
        lines: list[dict[str, Any]],
        runs: list[dict[str, Any]],
        invoices: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_run(run, lines, invoices, exclude_payment_run_id=run["payment_run_id"])
        if run["payment_run_number"] and self._find_by_number(runs, run["payment_run_number"]):
            errors.append(
                validation_error(
                    field="payment_run_number",
                    code="duplicate",
                    message="Payment run number must be unique.",
                    value=run["payment_run_number"],
                )
            )
        return errors

    def _validate_update(
        self,
        run: dict[str, Any],
        lines: list[dict[str, Any]],
        current: dict[str, Any],
        invoices: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Only Draft payment runs may be edited.",
                    value=current["status"],
                )
            )
        errors.extend(self._validate_run(run, lines, invoices, exclude_payment_run_id=current["payment_run_id"]))
        return errors

    def _validate_run(
        self,
        run: dict[str, Any],
        lines: list[dict[str, Any]],
        invoices: dict[str, dict[str, Any]],
        *,
        exclude_payment_run_id: str,
    ) -> list[dict[str, Any]]:
        errors = []
        errors.extend(self._validate_required_fields(run))
        errors.extend(self._validate_currency(run.get("currency", "")))
        errors.extend(self._validate_payment_date(run.get("payment_date", "")))
        errors.extend(self._validate_lines(run, lines, invoices, exclude_payment_run_id=exclude_payment_run_id))
        return errors

    def _validate_required_fields(self, run: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["payment_run_number", "payment_date", "payment_method", "currency"]:
            if not str(run.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        if run.get("status") not in PAYMENT_RUN_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Payment run status is not supported.",
                    value=run.get("status", ""),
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

    def _validate_payment_date(self, payment_date: str) -> list[dict[str, Any]]:
        if payment_date and not self._parse_date(payment_date):
            return [
                validation_error(
                    field="payment_date",
                    code="invalid_date",
                    message="Payment date must use YYYY-MM-DD.",
                    value=payment_date,
                )
            ]
        return []

    def _validate_lines(
        self,
        run: dict[str, Any],
        lines: list[dict[str, Any]],
        invoices: dict[str, dict[str, Any]],
        *,
        exclude_payment_run_id: str,
    ) -> list[dict[str, Any]]:
        errors = []
        if not lines:
            errors.append(
                validation_error(
                    field="lines",
                    code="minimum_lines",
                    message="At least one eligible AP invoice is required.",
                    value=0,
                )
            )
        duplicate_tracker: set[str] = set()
        active_invoice_ids = self._invoice_ids_in_active_payment_runs(
            exclude_payment_run_id=exclude_payment_run_id
        )
        for line in lines:
            field_prefix = f"lines[{line['line_number']}]"
            invoice_id = line.get("ap_invoice_id", "")
            invoice = invoices.get(invoice_id)
            if not invoice:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ap_invoice_id",
                        code="invoice_not_found",
                        message="AP invoice must exist before payment selection.",
                        value=invoice_id,
                    )
                )
                continue
            if invoice_id in duplicate_tracker:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ap_invoice_id",
                        code="duplicate_invoice",
                        message="AP invoice may appear only once in a payment run.",
                        value=invoice_id,
                    )
                )
            duplicate_tracker.add(invoice_id)
            if invoice_id in active_invoice_ids:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ap_invoice_id",
                        code="invoice_in_payment_run",
                        message="AP invoice is already included in a Scheduled or Paid payment run.",
                        value=invoice_id,
                    )
                )
            if not self.ap_invoices_service.is_invoice_payment_eligible(invoice_id):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ap_invoice_id",
                        code="invoice_not_payment_eligible",
                        message="AP invoice must be Posted, unpaid, and not on hold before payment.",
                        value=invoice_id,
                    )
                )
            if invoice.get("status") != "Posted":
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ap_invoice_id",
                        code="invoice_not_posted",
                        message="Only Posted AP invoices may be selected for payment.",
                        value=invoice.get("status", ""),
                    )
                )
            if invoice.get("payment_status") == "Paid":
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ap_invoice_id",
                        code="invoice_already_paid",
                        message="Paid AP invoices cannot be selected for another payment run.",
                        value=invoice_id,
                    )
                )
            if invoice.get("payment_status") == "Payment Scheduled":
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.ap_invoice_id",
                        code="invoice_already_scheduled",
                        message="Scheduled AP invoices cannot be selected for another payment run.",
                        value=invoice_id,
                    )
                )
            if not self.vendor_management_service.is_vendor_transaction_eligible(invoice.get("vendor_id", "")):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.vendor_id",
                        code="vendor_not_transaction_eligible",
                        message="Vendor must still be Active before payment.",
                        value=invoice.get("vendor_id", ""),
                    )
                )
            if invoice.get("currency") and invoice.get("currency") != run.get("currency"):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.currency",
                        code="currency_mismatch",
                        message="Payment run currency must match each AP invoice currency.",
                        value=invoice.get("currency", ""),
                    )
                )
            errors.extend(self._validate_line_amounts(field_prefix, line, invoice))
        return errors

    def _validate_line_amounts(
        self,
        field_prefix: str,
        line: dict[str, Any],
        invoice: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = []
        payment_amount = self._parse_decimal(line.get("payment_amount", ""))
        discount_amount = self._parse_decimal(line.get("discount_amount", ""))
        invoice_total = self._parse_decimal(invoice.get("total_amount", "")) or ZERO_MONEY
        if not line.get("_payment_amount_valid", True) or payment_amount is None or payment_amount <= ZERO_MONEY:
            errors.append(
                validation_error(
                    field=f"{field_prefix}.payment_amount",
                    code="amount_positive",
                    message="Payment amount must be greater than zero.",
                    value=line.get("payment_amount", ""),
                )
            )
        elif payment_amount > invoice_total:
            errors.append(
                validation_error(
                    field=f"{field_prefix}.payment_amount",
                    code="amount_exceeds_open_invoice",
                    message="Payment amount cannot exceed the open invoice amount.",
                    value=line.get("payment_amount", ""),
                )
            )
        if not line.get("_discount_amount_valid", True) or discount_amount is None or discount_amount < ZERO_MONEY:
            errors.append(
                validation_error(
                    field=f"{field_prefix}.discount_amount",
                    code="invalid_discount",
                    message="Discount amount must be greater than or equal to zero.",
                    value=line.get("discount_amount", ""),
                )
            )
        elif payment_amount is not None and discount_amount > payment_amount:
            errors.append(
                validation_error(
                    field=f"{field_prefix}.discount_amount",
                    code="discount_exceeds_payment",
                    message="Discount amount cannot exceed payment amount.",
                    value=line.get("discount_amount", ""),
                )
            )
        net_payment = (payment_amount or ZERO_MONEY) - (discount_amount or ZERO_MONEY)
        if self._parse_decimal(line.get("net_payment_amount", "")) != net_payment:
            errors.append(
                validation_error(
                    field=f"{field_prefix}.net_payment_amount",
                    code="net_payment_mismatch",
                    message="Net payment amount must equal payment amount minus discount amount.",
                    value=line.get("net_payment_amount", ""),
                )
            )
        return errors

    def _validate_action(
        self,
        current: dict[str, Any],
        run: dict[str, Any],
        lines: list[dict[str, Any]],
        action: str,
        request: PaymentRunActionRequest,
        invoices: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        allowed_statuses = {
            "SUBMIT_PAYMENT_RUN": {"Draft"},
            "APPROVE_PAYMENT_RUN": {"Pending Approval"},
            "REJECT_PAYMENT_RUN": {"Pending Approval"},
            "SCHEDULE_PAYMENT_RUN": {"Approved"},
            "MARK_PAYMENT_RUN_PAID": {"Scheduled"},
            "CANCEL_PAYMENT_RUN": {"Draft", "Rejected", "Approved"},
            "VOID_PAYMENT_RUN": {"Scheduled"},
        }
        if current["status"] not in allowed_statuses.get(action, set()):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_status_transition",
                    message="Payment run status transition is not supported.",
                    value=f"{current['status']} -> {run['status']}",
                )
            )
        if current["status"] in IMMUTABLE_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Paid, voided, and canceled payment runs are immutable.",
                    value=current["status"],
                )
            )
        if action in {"REJECT_PAYMENT_RUN", "CANCEL_PAYMENT_RUN", "VOID_PAYMENT_RUN"} and not request.reason.strip():
            errors.append(
                validation_error(
                    field="reason",
                    code="required",
                    message="Reason is required for reject, cancel, and void actions.",
                )
            )
        reason_types = {
            "REJECT_PAYMENT_RUN": "Reject",
            "CANCEL_PAYMENT_RUN": "Cancel",
            "VOID_PAYMENT_RUN": "Void",
        }
        if action in reason_types:
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.reason,
                    module="Accounts Payable",
                    workflow=SOURCE_WORKFLOW,
                    reason_type=reason_types[action],
                    field="reason",
                )
            )
        if action == "SCHEDULE_PAYMENT_RUN":
            errors.extend(
                self._validate_lines(
                    run,
                    lines,
                    invoices,
                    exclude_payment_run_id=current["payment_run_id"],
                )
            )
        if action == "MARK_PAYMENT_RUN_PAID":
            if not (request.payment_reference.strip() or current.get("payment_reference", "").strip()):
                errors.append(
                    validation_error(
                        field="payment_reference",
                        code="required",
                        message="Payment reference is required before marking a payment run paid.",
                    )
                )
            errors.extend(self._validate_payment_scheduled_invoices(lines, invoices))
        if action == "VOID_PAYMENT_RUN":
            errors.extend(self._validate_payment_scheduled_invoices(lines, invoices))
        return errors

    def _validate_payment_scheduled_invoices(
        self,
        lines: list[dict[str, Any]],
        invoices: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        for line in lines:
            invoice = invoices.get(line["ap_invoice_id"])
            if not invoice:
                errors.append(
                    validation_error(
                        field=f"lines[{line['line_number']}].ap_invoice_id",
                        code="invoice_not_found",
                        message="AP invoice must exist before payment status update.",
                        value=line["ap_invoice_id"],
                    )
                )
                continue
            if invoice.get("status") != "Posted":
                errors.append(
                    validation_error(
                        field=f"lines[{line['line_number']}].ap_invoice_id",
                        code="invoice_not_posted",
                        message="Only Posted AP invoices can be paid or unscheduled.",
                        value=invoice.get("status", ""),
                    )
                )
            if invoice.get("payment_status") != "Payment Scheduled":
                errors.append(
                    validation_error(
                        field=f"lines[{line['line_number']}].payment_status_before",
                        code="invoice_not_scheduled",
                        message="AP invoice must be Payment Scheduled before this action.",
                        value=invoice.get("payment_status", ""),
                    )
                )
        return errors

    def _preview(
        self,
        *,
        action: str,
        run: dict[str, Any],
        lines: list[dict[str, Any]],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        payment_status_updates = [
            {
                "ap_invoice_id": line["ap_invoice_id"],
                "payment_status_before": line["payment_status_before"],
                "payment_status_after": line["payment_status_after"],
            }
            for line in lines
            if line["payment_status_before"] != line["payment_status_after"]
        ]
        return build_preview_response(
            context=self._context(action, run["payment_run_id"]),
            request_summary=request_summary,
            preview_payload={
                "payment_run": self._public_run(run),
                "lines": [self._public_line(line) for line in lines],
                "status_before": status_before,
                "status_after": run["status"],
                "payment_status_updates": payment_status_updates,
                "cash_impact": self._cash_impact(run, lines),
                "approval_rule_applied": self.config_resolver_service.approval_rule_applied(
                    module="Accounts Payable",
                    workflow=SOURCE_WORKFLOW,
                    amount=run.get("total_payment_amount", "0.00"),
                    currency=run.get("currency", ""),
                ),
                "module_setting_applied": self.config_resolver_service.module_setting_applied(
                    "Accounts Payable",
                    "require_payment_reference_for_paid_runs",
                    default=True,
                ),
            },
            impact_summary={
                "records_to_write": 1 + len(lines) if not validation_errors else 0,
                "invoice_status_updates": len(payment_status_updates) if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "gl_journal": "near_term_follow_up",
                "cash_management": "future_integration",
            },
            validation_errors=validation_errors,
        )

    def _cash_impact(self, run: dict[str, Any], lines: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "cash_disbursement": run.get("total_payment_amount", "0"),
            "currency": run.get("currency", ""),
            "payment_method": run.get("payment_method", ""),
            "invoice_count": str(len(lines)),
            "journal_creation": "not_implemented",
            "bank_ledger_posting": "not_implemented",
        }

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _normalize_action(self, action_key: str) -> str:
        normalized = action_key.strip().lower().replace("_", "-")
        actions = {
            "submit": "SUBMIT_PAYMENT_RUN",
            "approve": "APPROVE_PAYMENT_RUN",
            "reject": "REJECT_PAYMENT_RUN",
            "schedule": "SCHEDULE_PAYMENT_RUN",
            "paid": "MARK_PAYMENT_RUN_PAID",
            "mark-paid": "MARK_PAYMENT_RUN_PAID",
            "mark-paid-run": "MARK_PAYMENT_RUN_PAID",
            "cancel": "CANCEL_PAYMENT_RUN",
            "void": "VOID_PAYMENT_RUN",
        }
        if normalized not in actions:
            raise HTTPException(status_code=404, detail=f"Unsupported payment run action: {action_key}")
        return actions[normalized]

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Accounts Payable",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="payment_run",
            record_id=record_id,
        )

    def _stamp_run(
        self,
        run: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_run(run),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        if run["status"] == "Pending Approval" and not record["submitted_at"]:
            record["submitted_at"] = timestamp
        if run["status"] == "Approved" and not record["approved_at"]:
            record["approved_at"] = timestamp
        if run["status"] == "Rejected" and not record["rejected_at"]:
            record["rejected_at"] = timestamp
        if run["status"] == "Scheduled" and not record["scheduled_at"]:
            record["scheduled_at"] = timestamp
        if run["status"] == "Paid" and not record["paid_at"]:
            record["paid_at"] = timestamp
        if run["status"] == "Voided" and not record["voided_at"]:
            record["voided_at"] = timestamp
        if run["status"] == "Canceled" and not record["canceled_at"]:
            record["canceled_at"] = timestamp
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

    def _result_summary(self, run: dict[str, Any], lines: list[dict[str, Any]]) -> dict[str, Any]:
        payment_status_updates = [
            {
                "ap_invoice_id": line["ap_invoice_id"],
                "payment_status_before": line["payment_status_before"],
                "payment_status_after": line["payment_status_after"],
            }
            for line in lines
            if line["payment_status_before"] != line["payment_status_after"]
        ]
        return {
            "payment_run_number": run["payment_run_number"],
            "payment_method": run["payment_method"],
            "payment_date": run["payment_date"],
            "total_invoice_count": run["total_invoice_count"],
            "total_payment_amount": run["total_payment_amount"],
            "affected_invoice_ids": [line["ap_invoice_id"] for line in lines],
            "payment_status_updates": payment_status_updates,
            "module_settings_applied": {
                "require_payment_reference_for_paid_runs": self.config_resolver_service.module_setting_applied(
                    "Accounts Payable",
                    "require_payment_reference_for_paid_runs",
                    default=True,
                ).get("effective_value"),
            },
        }

    def _invoice_status_update_map(self, action: str, lines: list[dict[str, Any]]) -> dict[str, str]:
        if action not in {"SCHEDULE_PAYMENT_RUN", "MARK_PAYMENT_RUN_PAID", "VOID_PAYMENT_RUN"}:
            return {}
        return {
            line["ap_invoice_id"]: line["payment_status_after"]
            for line in lines
            if line["payment_status_before"] != line["payment_status_after"]
        }

    def _invoice_snapshots(self, invoice_ids: list[str]) -> dict[str, dict[str, Any]]:
        snapshots = {}
        for invoice_id in {invoice_id.strip() for invoice_id in invoice_ids if invoice_id.strip()}:
            invoice = self.ap_invoices_service.get_invoice_payment_snapshot(invoice_id)
            if invoice:
                snapshots[invoice_id] = invoice
        return snapshots

    def _invoice_ids_in_active_payment_runs(self, *, exclude_payment_run_id: str = "") -> set[str]:
        active_run_ids = {
            run["payment_run_id"]
            for run in self._read_runs_without_mutation()
            if run["payment_run_id"] != exclude_payment_run_id and run["status"] in ACTIVE_PAYMENT_RUN_STATUSES
        }
        return {
            line["ap_invoice_id"]
            for line in self._read_lines_without_mutation()
            if line["payment_run_id"] in active_run_ids
        }

    def _find_run(self, runs: list[dict[str, Any]], payment_run_id: str) -> dict[str, Any] | None:
        return next((run for run in runs if run["payment_run_id"] == payment_run_id), None)

    def _find_by_number(self, runs: list[dict[str, Any]], payment_run_number: str) -> dict[str, Any] | None:
        normalized = payment_run_number.strip().lower()
        return next((run for run in runs if run["payment_run_number"].lower() == normalized), None)

    def _lines_by_run(self, lines: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for line in lines:
            grouped.setdefault(line["payment_run_id"], []).append(line)
        return {payment_run_id: self._sort_lines(items) for payment_run_id, items in grouped.items()}

    def _lines_for_run(self, lines: list[dict[str, Any]], payment_run_id: str) -> list[dict[str, Any]]:
        return self._sort_lines([line for line in lines if line["payment_run_id"] == payment_run_id])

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

    def _payment_run_id(self, payment_run_number: str) -> str:
        safe_part = "".join(ch if ch.isalnum() else "-" for ch in payment_run_number.upper()).strip("-")
        return f"PAYRUN-{safe_part or 'RUN'}"

    def _line_id(self, payment_run_id: str, line_number: int) -> str:
        return f"{payment_run_id}-L{line_number:03d}"

    def _public_run(self, run: dict[str, Any]) -> dict[str, Any]:
        return {field: run.get(field, "") for field in PAYMENT_RUN_FIELDS}

    def _public_line(self, line: dict[str, Any]) -> dict[str, Any]:
        return {field: line.get(field, "") for field in PAYMENT_RUN_LINE_FIELDS}

    def _from_run_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in PAYMENT_RUN_FIELDS}

    def _from_line_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in PAYMENT_RUN_LINE_FIELDS}

    def _to_run_csv(self, run: dict[str, Any]) -> dict[str, str]:
        return {field: str(run.get(field, "")) for field in PAYMENT_RUN_FIELDS}

    def _to_line_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in PAYMENT_RUN_LINE_FIELDS}
