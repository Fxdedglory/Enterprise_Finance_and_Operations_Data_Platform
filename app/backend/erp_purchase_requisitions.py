"""Procurement Purchase Requisitions workflow service."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.backend.erp_chart_of_accounts import ChartOfAccountsService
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

REQUISITION_FIELDS = [
    "requisition_id",
    "requisition_number",
    "requester",
    "department",
    "cost_center",
    "requested_date",
    "needed_by_date",
    "preferred_vendor_id",
    "business_justification",
    "status",
    "approval_status",
    "total_amount",
    "currency",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "rejection_reason",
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

REQUISITION_LINE_FIELDS = [
    "requisition_line_id",
    "requisition_id",
    "line_number",
    "item_description",
    "category",
    "quantity",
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

REQUISITION_STATUSES = {
    "Draft",
    "Pending Approval",
    "Approved",
    "Rejected",
    "Converted to PO",
    "Canceled",
}
ALLOWED_STATUS_TRANSITIONS = {
    "Draft": {"Pending Approval", "Canceled"},
    "Pending Approval": {"Approved", "Rejected"},
    "Approved": set(),
    "Rejected": {"Canceled"},
    "Converted to PO": set(),
    "Canceled": set(),
}
STATUS_ACTIONS = {
    "submit": ("SUBMIT_REQUISITION", "Pending Approval"),
    "approve": ("APPROVE_REQUISITION", "Approved"),
    "reject": ("REJECT_REQUISITION", "Rejected"),
    "cancel": ("CANCEL_REQUISITION", "Canceled"),
}
APPROVAL_THRESHOLD_AMOUNT = Decimal("5000.00")
DEFAULT_ACTOR = "erp.user@example.com"
SOURCE_WORKFLOW = "Purchase Requisitions"
NUMBERING_SEQUENCE_CODE = "PURCHASE_REQUISITION"
ZERO_MONEY = Decimal("0.00")
ZERO_QUANTITY = Decimal("0")
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")


class PurchaseRequisitionLineRequest(BaseModel):
    item_description: str = ""
    category: str = ""
    quantity: str | int | float = ""
    unit_price: str | int | float = ""
    line_amount: str | int | float = ""
    gl_account_code: str = ""
    department: str = ""
    project: str = ""
    memo: str = ""


class PurchaseRequisitionCreateRequest(BaseModel):
    requisition_number: str = ""
    requester: str = ""
    department: str = ""
    cost_center: str = ""
    requested_date: str = Field(default_factory=lambda: date.today().isoformat())
    needed_by_date: str = Field(default_factory=lambda: date.today().isoformat())
    preferred_vendor_id: str = ""
    business_justification: str = ""
    currency: str = "USD"
    lines: list[PurchaseRequisitionLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class PurchaseRequisitionUpdateRequest(BaseModel):
    requester: str = ""
    department: str = ""
    cost_center: str = ""
    requested_date: str = Field(default_factory=lambda: date.today().isoformat())
    needed_by_date: str = Field(default_factory=lambda: date.today().isoformat())
    preferred_vendor_id: str = ""
    business_justification: str = ""
    currency: str = "USD"
    lines: list[PurchaseRequisitionLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class PurchaseRequisitionActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    reason: str = ""


class PurchaseRequisitionsService:
    def __init__(
        self,
        *,
        requisitions_path: Path = ERP_DATA_ROOT / "requisitions.csv",
        lines_path: Path = ERP_DATA_ROOT / "requisition_lines.csv",
        accounts_service: ChartOfAccountsService | None = None,
        vendor_management_service: VendorManagementService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.requisitions_path = requisitions_path
        self.lines_path = lines_path
        self.accounts_service = accounts_service or ChartOfAccountsService()
        self.vendor_management_service = vendor_management_service or VendorManagementService()
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=requisitions_path.parent,
            accounts_path=self.accounts_service.accounts_path,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_requisition_files(self) -> None:
        if not self.requisitions_path.exists():
            write_erp_csv(self.requisitions_path, [], REQUISITION_FIELDS)
        if not self.lines_path.exists():
            write_erp_csv(self.lines_path, [], REQUISITION_LINE_FIELDS)

    def list_requisitions(self) -> list[dict[str, Any]]:
        self.ensure_requisition_files()
        lines_by_requisition = self._lines_by_requisition(self._read_lines_without_mutation())
        requisitions = []
        for requisition in self._read_requisitions_without_mutation():
            lines = lines_by_requisition.get(requisition["requisition_id"], [])
            requisitions.append(
                {
                    **requisition,
                    "line_count": len(lines),
                    "po_conversion_eligible": self._is_po_conversion_eligible_record(requisition),
                }
            )
        return sorted(requisitions, key=lambda item: (item["requested_date"], item["requisition_number"]))

    def get_requisition(self, requisition_id: str) -> dict[str, Any]:
        self.ensure_requisition_files()
        requisition = self._find_requisition(self._read_requisitions_without_mutation(), requisition_id)
        if not requisition:
            raise HTTPException(status_code=404, detail=f"Purchase requisition not found: {requisition_id}")
        lines = self._lines_for_requisition(self._read_lines_without_mutation(), requisition_id)
        return {
            **requisition,
            "lines": lines,
            "line_count": len(lines),
            "po_conversion_eligible": self._is_po_conversion_eligible_record(requisition),
        }

    def is_requisition_po_conversion_eligible(self, requisition_id_or_number: str) -> bool:
        lookup = requisition_id_or_number.strip().lower()
        if not lookup:
            return False
        requisition = next(
            (
                item
                for item in self.list_requisitions()
                if item["requisition_id"].lower() == lookup or item["requisition_number"].lower() == lookup
            ),
            None,
        )
        return bool(requisition and self._is_po_conversion_eligible_record(requisition))

    def mark_requisition_converted_to_po(
        self,
        requisition_id_or_number: str,
        *,
        actor: str,
        timestamp: str | None = None,
        operation_id: str = "",
    ) -> dict[str, Any]:
        requisitions = self._read_requisitions_without_mutation()
        current = self._find_by_id_or_number(requisitions, requisition_id_or_number)
        if not current:
            raise HTTPException(
                status_code=404,
                detail=f"Purchase requisition not found: {requisition_id_or_number}",
            )
        if not self._is_po_conversion_eligible_record(current):
            raise HTTPException(
                status_code=422,
                detail={
                    "valid": False,
                    "error_count": 1,
                    "errors": [
                        validation_error(
                            field="source_requisition_id",
                            code="source_requisition_not_eligible",
                            message="Source requisition must be Approved before PO conversion.",
                            value=requisition_id_or_number,
                        )
                    ],
                },
            )
        normalized_timestamp = normalize_timestamp(timestamp)
        updated = self._stamp_requisition(
            {
                **current,
                "status": "Converted to PO",
                "approval_status": "Converted to PO",
            },
            timestamp=normalized_timestamp,
            actor=actor or DEFAULT_ACTOR,
            operation_id=operation_id,
        )
        self._replace_requisition(requisitions, current["requisition_id"], updated)
        return updated

    def preview_create(self, request: PurchaseRequisitionCreateRequest) -> dict[str, Any]:
        requisitions = self._read_requisitions_without_mutation()
        record, lines = self._new_requisition(request)
        return self._preview(
            action="CREATE_REQUISITION",
            record=record,
            lines=lines,
            request_summary=self._create_request_summary(request),
            validation_errors=self._validate_create(record, lines, requisitions),
        )

    def commit_create(
        self,
        request: PurchaseRequisitionCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_REQUISITION")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context("CREATE_REQUISITION", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=preview["preview"]["requisition"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                "requisition_number": preview["preview"]["requisition"]["requisition_number"],
                "operation": "created",
                "line_count": len(preview["preview"]["lines"]),
                "total_amount": preview["preview"]["requisition"]["total_amount"],
                "approval_required": preview["preview"]["approval_required"],
                "approval_rule_applied": preview["preview"]["approval_rule_applied"].get("rule_code", ""),
                "numbering_sequence_code": preview["preview"].get("numbering_sequence", {}).get("sequence_code", ""),
                "generated_document_number": preview["preview"].get("numbering_sequence", {}).get("document_number", ""),
            },
            timestamp=timestamp,
        )
        record = self._stamp_requisition(
            preview["preview"]["requisition"],
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        lines = [
            self._stamp_line(
                line,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for line in preview["preview"]["lines"]
        ]
        self._write_requisitions([*self._read_requisitions_without_mutation(), record])
        self._write_lines([*self._read_lines_without_mutation(), *lines])
        numbering = self._consume_numbering_sequence(preview, actor, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"requisition": record, "lines": lines, "numbering_sequence": numbering},
        )

    def preview_update(
        self,
        requisition_id: str,
        request: PurchaseRequisitionUpdateRequest,
    ) -> dict[str, Any]:
        requisitions = self._read_requisitions_without_mutation()
        current = self._find_requisition(requisitions, requisition_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Purchase requisition not found: {requisition_id}")
        record, lines = self._updated_requisition(current, request)
        return self._preview(
            action="UPDATE_REQUISITION",
            record=record,
            lines=lines,
            status_before=current["status"],
            request_summary={"requisition_id": requisition_id, **request.model_dump()},
            validation_errors=self._validate_update(record, lines, current),
        )

    def commit_update(
        self,
        requisition_id: str,
        request: PurchaseRequisitionUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_REQUISITION")
        preview = self.preview_update(requisition_id, request)
        self._raise_for_invalid_preview(preview)

        requisitions = self._read_requisitions_without_mutation()
        current = self._find_requisition(requisitions, requisition_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Purchase requisition not found: {requisition_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context("UPDATE_REQUISITION", requisition_id)
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=preview["preview"]["requisition"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                "requisition_number": current["requisition_number"],
                "operation": "updated",
                "line_count": len(preview["preview"]["lines"]),
                "total_amount": preview["preview"]["requisition"]["total_amount"],
                "approval_required": preview["preview"]["approval_required"],
            },
            timestamp=timestamp,
        )
        updated = self._stamp_requisition(
            {
                **preview["preview"]["requisition"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        updated_lines = [
            self._stamp_line(
                line,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for line in preview["preview"]["lines"]
        ]
        self._replace_requisition(requisitions, requisition_id, updated)
        self._replace_lines_for_requisition(self._read_lines_without_mutation(), requisition_id, updated_lines)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"requisition": updated, "lines": updated_lines},
        )

    def preview_action(
        self,
        requisition_id: str,
        action_key: str,
        request: PurchaseRequisitionActionRequest,
    ) -> dict[str, Any]:
        action, target_status = self._resolve_action(action_key)
        requisitions = self._read_requisitions_without_mutation()
        current = self._find_requisition(requisitions, requisition_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Purchase requisition not found: {requisition_id}")
        lines = self._lines_for_requisition(self._read_lines_without_mutation(), requisition_id)
        record = self._action_preview_record(current, action_key, target_status, request)
        return self._preview(
            action=action,
            record=record,
            lines=lines,
            status_before=current["status"],
            request_summary={"requisition_id": requisition_id, "action": action_key, **request.model_dump()},
            validation_errors=self._validate_action(current, record, lines, action_key, request),
        )

    def commit_action(
        self,
        requisition_id: str,
        action_key: str,
        request: PurchaseRequisitionActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action, _target_status = self._resolve_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_action(requisition_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        requisitions = self._read_requisitions_without_mutation()
        current = self._find_requisition(requisitions, requisition_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Purchase requisition not found: {requisition_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(action, requisition_id)
        updated = self._stamp_requisition(
            self._stamp_action_fields(preview["preview"]["requisition"], action_key, timestamp, actor, request.reason),
            timestamp=timestamp,
            actor=actor,
            operation_id="",
        )
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=updated["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                "requisition_number": current["requisition_number"],
                "operation": action_key,
                "status_after": updated["status"],
                "po_conversion_eligible": self._is_po_conversion_eligible_record(updated),
            },
            timestamp=timestamp,
        )
        updated["source_operation_id"] = audit_event["operation_id"]
        self._replace_requisition(requisitions, requisition_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"requisition": updated},
        )

    def _read_requisitions_without_mutation(self) -> list[dict[str, Any]]:
        if not self.requisitions_path.exists():
            return []
        return [self._from_requisition_csv(row) for row in read_erp_csv(self.requisitions_path)]

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.lines_path.exists():
            return []
        return [self._from_line_csv(row) for row in read_erp_csv(self.lines_path)]

    def _write_requisitions(self, requisitions: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.requisitions_path,
            [self._to_requisition_csv(requisition) for requisition in requisitions],
            REQUISITION_FIELDS,
        )

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.lines_path,
            [self._to_line_csv(line) for line in lines],
            REQUISITION_LINE_FIELDS,
        )

    def _replace_requisition(
        self,
        requisitions: list[dict[str, Any]],
        requisition_id: str,
        record: dict[str, Any],
    ) -> None:
        self._write_requisitions(
            [record if requisition["requisition_id"] == requisition_id else requisition for requisition in requisitions]
        )

    def _replace_lines_for_requisition(
        self,
        lines: list[dict[str, Any]],
        requisition_id: str,
        records: list[dict[str, Any]],
    ) -> None:
        self._write_lines([line for line in lines if line["requisition_id"] != requisition_id] + records)

    def _new_requisition(
        self,
        request: PurchaseRequisitionCreateRequest,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.requisition_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="Procurement",
            document_type="Purchase Requisition",
        )
        requisition_number = numbering["document_number"]
        requisition_id = self._requisition_id(requisition_number)
        lines = self._build_lines(requisition_id, request.lines)
        record = self._blank_requisition(
            requisition_id=requisition_id,
            requisition_number=requisition_number,
            requester=request.requester.strip(),
            department=request.department.strip(),
            cost_center=request.cost_center.strip(),
            requested_date=request.requested_date.strip(),
            needed_by_date=request.needed_by_date.strip(),
            preferred_vendor_id=request.preferred_vendor_id.strip(),
            business_justification=request.business_justification.strip(),
            status="Draft",
            approval_status="Not Submitted",
            total_amount=self._format_money(self._line_total(lines)),
            currency=request.currency.strip().upper(),
        )
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        record["_currency_validation"] = self.config_resolver_service.currency_validation_metadata(record["currency"])
        return record, lines

    def _updated_requisition(
        self,
        current: dict[str, Any],
        request: PurchaseRequisitionUpdateRequest,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        lines = self._build_lines(current["requisition_id"], request.lines)
        record = {
            **current,
            "requester": request.requester.strip(),
            "department": request.department.strip(),
            "cost_center": request.cost_center.strip(),
            "requested_date": request.requested_date.strip(),
            "needed_by_date": request.needed_by_date.strip(),
            "preferred_vendor_id": request.preferred_vendor_id.strip(),
            "business_justification": request.business_justification.strip(),
            "total_amount": self._format_money(self._line_total(lines)),
            "currency": request.currency.strip().upper(),
        }
        return record, lines

    def _blank_requisition(
        self,
        *,
        requisition_id: str,
        requisition_number: str,
        requester: str,
        department: str,
        cost_center: str,
        requested_date: str,
        needed_by_date: str,
        preferred_vendor_id: str,
        business_justification: str,
        status: str,
        approval_status: str,
        total_amount: str,
        currency: str,
    ) -> dict[str, Any]:
        return {
            "requisition_id": requisition_id,
            "requisition_number": requisition_number,
            "requester": requester,
            "department": department,
            "cost_center": cost_center,
            "requested_date": requested_date,
            "needed_by_date": needed_by_date,
            "preferred_vendor_id": preferred_vendor_id,
            "business_justification": business_justification,
            "status": status,
            "approval_status": approval_status,
            "total_amount": total_amount,
            "currency": currency,
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "rejection_reason": "",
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

    def _build_lines(
        self,
        requisition_id: str,
        line_requests: list[PurchaseRequisitionLineRequest],
    ) -> list[dict[str, Any]]:
        lines = []
        for index, request in enumerate(line_requests, start=1):
            quantity = self._parse_decimal(request.quantity)
            unit_price = self._parse_money(request.unit_price)
            normalized_quantity = quantity if quantity is not None else ZERO_QUANTITY
            normalized_unit_price = unit_price if unit_price is not None else ZERO_MONEY
            computed_line_amount = (normalized_quantity * normalized_unit_price).quantize(ZERO_MONEY)
            supplied_line_amount = str(request.line_amount).strip()
            supplied_amount = self._parse_money(supplied_line_amount) if supplied_line_amount else computed_line_amount
            lines.append(
                {
                    "requisition_line_id": self._line_id(requisition_id, index),
                    "requisition_id": requisition_id,
                    "line_number": str(index),
                    "item_description": request.item_description.strip(),
                    "category": request.category.strip(),
                    "quantity": self._format_decimal(normalized_quantity),
                    "unit_price": self._format_money(normalized_unit_price),
                    "line_amount": self._format_money(computed_line_amount),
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
                    "_line_amount_valid": supplied_amount is not None,
                    "_line_amount_matches": supplied_amount == computed_line_amount,
                    "_line_amount_supplied": bool(supplied_line_amount),
                }
            )
        return lines

    def _validate_create(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        requisitions: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_requisition(record, lines)
        if record["requisition_number"] and self._find_by_number(requisitions, record["requisition_number"]):
            errors.append(
                validation_error(
                    field="requisition_number",
                    code="duplicate",
                    message="Requisition number must be unique.",
                    value=record["requisition_number"],
                )
            )
        return errors

    def _validate_update(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = self._validate_requisition(record, lines)
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="requisition_not_editable",
                    message="Only Draft purchase requisitions may be edited. Rejected requisition resubmission is a future workflow.",
                    value=current["status"],
                )
            )
        return errors

    def _validate_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        action_key: str,
        request: PurchaseRequisitionActionRequest,
    ) -> list[dict[str, Any]]:
        target_status = record["status"]
        errors = self._validate_status(target_status)
        current_status = current["status"]
        if target_status == current_status:
            errors.append(
                validation_error(
                    field="status",
                    code="no_change",
                    message="Target status must differ from current status.",
                    value=target_status,
                )
            )
        if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
            message = f"Cannot transition requisition from {current_status} to {target_status}."
            if current_status == "Approved" and target_status == "Converted to PO":
                message = "Approved requisitions convert to PO only through the Purchase Orders conversion commit."
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message=message,
                    value=target_status,
                )
            )
        if current_status in {"Converted to PO", "Canceled"}:
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_requisition",
                    message="Converted to PO and Canceled requisitions are immutable.",
                    value=current_status,
                )
            )
        if action_key == "submit":
            errors.extend(self._validate_requisition(current, lines))
        if action_key in {"reject", "cancel"} and not request.reason.strip():
            errors.append(
                validation_error(
                    field="reason",
                    code="required",
                    message="Reason is required for reject and cancel actions.",
                )
            )
        return errors

    def _validate_requisition(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        for field in ["requisition_number", "requester", "requested_date", "needed_by_date", "business_justification", "currency"]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        if not str(record.get("department", "")).strip() and not str(record.get("cost_center", "")).strip():
            errors.append(
                validation_error(
                    field="department",
                    code="department_or_cost_center_required",
                    message="Department or cost center is required.",
                )
            )
        errors.extend(self._validate_status(record["status"]))
        errors.extend(self._validate_dates(record))
        errors.extend(self._validate_currency(record["currency"]))
        errors.extend(self._validate_vendor(record["preferred_vendor_id"]))
        errors.extend(self._validate_lines(lines))
        line_total = self._line_total(lines)
        record_total = self._parse_money(record.get("total_amount", ""))
        if record_total is None or record_total != line_total:
            errors.append(
                validation_error(
                    field="total_amount",
                    code="total_mismatch",
                    message="Requisition total amount must equal the sum of line amounts.",
                    value=record.get("total_amount", ""),
                )
            )
        return errors

    def _validate_status(self, status: str) -> list[dict[str, Any]]:
        if status not in REQUISITION_STATUSES:
            return [
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Pending Approval, Approved, Rejected, Converted to PO, or Canceled.",
                    value=status,
                )
            ]
        return []

    def _validate_dates(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        requested_date = self._parse_date(record.get("requested_date", ""))
        needed_by_date = self._parse_date(record.get("needed_by_date", ""))
        if record.get("requested_date") and not requested_date:
            errors.append(
                validation_error(
                    field="requested_date",
                    code="invalid_date",
                    message="Requested date must use YYYY-MM-DD.",
                    value=record.get("requested_date", ""),
                )
            )
        if record.get("needed_by_date") and not needed_by_date:
            errors.append(
                validation_error(
                    field="needed_by_date",
                    code="invalid_date",
                    message="Needed by date must use YYYY-MM-DD.",
                    value=record.get("needed_by_date", ""),
                )
            )
        if requested_date and needed_by_date and needed_by_date < requested_date:
            errors.append(
                validation_error(
                    field="needed_by_date",
                    code="date_order",
                    message="Needed by date cannot be before requested date.",
                    value=record.get("needed_by_date", ""),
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

    def _validate_vendor(self, preferred_vendor_id: str) -> list[dict[str, Any]]:
        lookup = preferred_vendor_id.strip()
        if not lookup:
            return []
        vendor = self._find_vendor_snapshot(lookup)
        if not vendor:
            return [
                validation_error(
                    field="preferred_vendor_id",
                    code="not_found",
                    message="Preferred vendor must reference an existing vendor.",
                    value=lookup,
                )
            ]
        if not self.vendor_management_service.is_vendor_transaction_eligible(lookup):
            return [
                validation_error(
                    field="preferred_vendor_id",
                    code="vendor_not_eligible",
                    message="Preferred vendor must be Active to be used on a requisition.",
                    value=lookup,
                )
            ]
        return []

    def _validate_lines(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        errors = []
        if not lines:
            errors.append(
                validation_error(
                    field="lines",
                    code="minimum_lines",
                    message="At least one requisition line is required.",
                    value=0,
                )
            )
        accounts = self._account_snapshot()
        for line in lines:
            line_number = line["line_number"]
            field_prefix = f"lines[{line_number}]"
            if not line.get("_quantity_valid", True):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity",
                        code="invalid_quantity",
                        message="Quantity must be a valid numeric value.",
                        value=line.get("quantity", ""),
                    )
                )
            quantity = self._parse_decimal(line.get("quantity", "")) or ZERO_QUANTITY
            if quantity <= ZERO_QUANTITY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity",
                        code="quantity_positive",
                        message="Quantity must be greater than zero.",
                        value=line.get("quantity", ""),
                    )
                )
            if not line.get("_unit_price_valid", True):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.unit_price",
                        code="invalid_amount",
                        message="Unit price must be a valid numeric amount.",
                        value=line.get("unit_price", ""),
                    )
                )
            unit_price = self._parse_money(line.get("unit_price", "")) or ZERO_MONEY
            if unit_price < ZERO_MONEY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.unit_price",
                        code="negative_amount",
                        message="Unit price must be greater than or equal to zero.",
                        value=line.get("unit_price", ""),
                    )
                )
            if not line.get("_line_amount_valid", True):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.line_amount",
                        code="invalid_amount",
                        message="Line amount must be a valid numeric amount when supplied.",
                    )
                )
            if line.get("_line_amount_supplied", False) and not line.get("_line_amount_matches", True):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.line_amount",
                        code="line_amount_mismatch",
                        message="Line amount must equal quantity multiplied by unit price.",
                        value=line.get("line_amount", ""),
                    )
                )
            account_code = str(line.get("gl_account_code", "")).strip()
            if account_code:
                errors.extend(self._validate_line_account(field_prefix, account_code, accounts))
        return errors

    def _validate_line_account(
        self,
        field_prefix: str,
        account_code: str,
        accounts: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        account = accounts.get(account_code.lower())
        if not account:
            return [
                validation_error(
                    field=f"{field_prefix}.gl_account_code",
                    code="not_found",
                    message="GL account code must exist in Chart of Accounts when supplied.",
                    value=account_code,
                )
            ]
        errors = []
        if account["status"] != "Active":
            errors.append(
                validation_error(
                    field=f"{field_prefix}.gl_account_code",
                    code="account_not_active",
                    message="GL account code must be Active when supplied.",
                    value=account_code,
                )
            )
        if not account.get("is_posting_account"):
            errors.append(
                validation_error(
                    field=f"{field_prefix}.gl_account_code",
                    code="non_posting_account",
                    message="GL account code must reference a posting account when supplied.",
                    value=account_code,
                )
            )
        return errors

    def _preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        public_lines = [self._public_line(line) for line in lines]
        total_amount = self._line_total(public_lines)
        return build_preview_response(
            context=self._context(action, record["requisition_id"]),
            request_summary=request_summary,
            preview_payload={
                "requisition": record,
                "lines": public_lines,
                "status_before": status_before,
                "status_after": record["status"],
                "approval_required": total_amount > APPROVAL_THRESHOLD_AMOUNT,
                "approval_threshold": self._format_money(APPROVAL_THRESHOLD_AMOUNT),
                "approval_rule_applied": self.config_resolver_service.approval_rule_applied(
                    module="Procurement",
                    workflow=SOURCE_WORKFLOW,
                    amount=record.get("total_amount", "0.00"),
                    currency=record.get("currency", ""),
                ),
                "numbering_sequence": record.get("_numbering_sequence", {}),
                "currency_validation": record.get("_currency_validation", {}),
                "po_conversion_eligible_after_commit": self._is_po_conversion_eligible_record(record),
            },
            impact_summary={
                "records_to_write": 1 + len(public_lines) if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "approval_rule": "resolver_metadata_available",
            },
            validation_errors=validation_errors,
        )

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

    def _resolve_action(self, action_key: str) -> tuple[str, str]:
        action = STATUS_ACTIONS.get(action_key)
        if not action:
            raise HTTPException(status_code=404, detail=f"Unsupported requisition action: {action_key}")
        return action

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Procurement",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="purchase_requisition",
            record_id=record_id,
        )

    def _stamp_requisition(
        self,
        record: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        next_record = {
            **record,
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            next_record["created_at"] = timestamp
            next_record["created_by"] = actor
        return next_record

    def _stamp_line(
        self,
        line: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        next_line = {
            **self._public_line(line),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            next_line["created_at"] = timestamp
            next_line["created_by"] = actor
        return next_line

    def _action_preview_record(
        self,
        current: dict[str, Any],
        action_key: str,
        target_status: str,
        request: PurchaseRequisitionActionRequest,
    ) -> dict[str, Any]:
        record = {
            **current,
            "status": target_status,
            "approval_status": self._approval_status_for_status(target_status),
        }
        if action_key == "reject":
            record["rejection_reason"] = request.reason.strip()
        if action_key == "cancel":
            record["cancel_reason"] = request.reason.strip()
        return record

    def _stamp_action_fields(
        self,
        record: dict[str, Any],
        action_key: str,
        timestamp: str,
        actor: str,
        reason: str,
    ) -> dict[str, Any]:
        stamped = {**record, "approval_status": self._approval_status_for_status(record["status"])}
        if action_key == "submit":
            stamped["submitted_at"] = timestamp
            stamped["submitted_by"] = actor
        if action_key == "approve":
            stamped["approved_at"] = timestamp
            stamped["approved_by"] = actor
        if action_key == "reject":
            stamped["rejected_at"] = timestamp
            stamped["rejected_by"] = actor
            stamped["rejection_reason"] = reason.strip()
        if action_key == "cancel":
            stamped["canceled_at"] = timestamp
            stamped["canceled_by"] = actor
            stamped["cancel_reason"] = reason.strip()
        return stamped

    def _approval_status_for_status(self, status: str) -> str:
        return {
            "Draft": "Not Submitted",
            "Pending Approval": "Pending Approval",
            "Approved": "Approved",
            "Rejected": "Rejected",
            "Converted to PO": "Converted to PO",
            "Canceled": "Canceled",
        }.get(status, status)

    def _find_requisition(
        self,
        requisitions: list[dict[str, Any]],
        requisition_id: str,
    ) -> dict[str, Any] | None:
        return next((requisition for requisition in requisitions if requisition["requisition_id"] == requisition_id), None)

    def _find_by_number(
        self,
        requisitions: list[dict[str, Any]],
        requisition_number: str,
    ) -> dict[str, Any] | None:
        normalized = requisition_number.strip().lower()
        return next(
            (requisition for requisition in requisitions if requisition["requisition_number"].lower() == normalized),
            None,
        )

    def _find_by_id_or_number(
        self,
        requisitions: list[dict[str, Any]],
        requisition_id_or_number: str,
    ) -> dict[str, Any] | None:
        normalized = requisition_id_or_number.strip().lower()
        return next(
            (
                requisition
                for requisition in requisitions
                if requisition["requisition_id"].lower() == normalized
                or requisition["requisition_number"].lower() == normalized
            ),
            None,
        )

    def _lines_by_requisition(self, lines: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for line in lines:
            grouped.setdefault(line["requisition_id"], []).append(line)
        return {requisition_id: self._sort_lines(items) for requisition_id, items in grouped.items()}

    def _lines_for_requisition(
        self,
        lines: list[dict[str, Any]],
        requisition_id: str,
    ) -> list[dict[str, Any]]:
        return self._sort_lines([line for line in lines if line["requisition_id"] == requisition_id])

    def _sort_lines(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return sorted(lines, key=lambda line: int(str(line.get("line_number") or "0")))

    def _line_total(self, lines: list[dict[str, Any]]) -> Decimal:
        total = ZERO_MONEY
        for line in lines:
            total += self._parse_money(line.get("line_amount", "")) or ZERO_MONEY
        return total.quantize(ZERO_MONEY)

    def _parse_money(self, value: Any) -> Decimal | None:
        try:
            return Decimal(str(value or "0")).quantize(ZERO_MONEY)
        except (InvalidOperation, ValueError):
            return None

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

    def _format_money(self, value: Decimal) -> str:
        return f"{value.quantize(ZERO_MONEY):.2f}"

    def _format_decimal(self, value: Decimal) -> str:
        text = format(value.normalize(), "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return text or "0"

    def _requisition_id(self, requisition_number: str) -> str:
        safe_part = "".join(ch if ch.isalnum() else "-" for ch in requisition_number.upper()).strip("-")
        return f"REQ-{safe_part or 'REQUISITION'}"

    def _line_id(self, requisition_id: str, line_number: int) -> str:
        return f"{requisition_id}-L{line_number:03d}"

    def _is_po_conversion_eligible_record(self, requisition: dict[str, Any]) -> bool:
        return requisition["status"] == "Approved"

    def _find_vendor_snapshot(self, lookup: str) -> dict[str, Any] | None:
        vendors_path = self.vendor_management_service.vendors_path
        if not vendors_path.exists():
            return None
        normalized = lookup.strip().lower()
        return next(
            (
                vendor
                for vendor in self.vendor_management_service._read_vendors_without_mutation()
                if vendor["vendor_id"].lower() == normalized or vendor["vendor_number"].lower() == normalized
            ),
            None,
        )

    def _account_snapshot(self) -> dict[str, dict[str, Any]]:
        accounts_path = self.accounts_service.accounts_path
        if not accounts_path.exists():
            return {}
        return {
            str(account.get("account_code", "")).lower(): account
            for account in self.accounts_service._read_accounts_without_mutation()
        }

    def _create_request_summary(self, request: PurchaseRequisitionCreateRequest) -> dict[str, Any]:
        summary = request.model_dump()
        summary["currency"] = request.currency.strip().upper()
        return summary

    def _public_line(self, line: dict[str, Any]) -> dict[str, Any]:
        return {field: line.get(field, "") for field in REQUISITION_LINE_FIELDS}

    def _from_requisition_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in REQUISITION_FIELDS}

    def _from_line_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in REQUISITION_LINE_FIELDS}

    def _to_requisition_csv(self, requisition: dict[str, Any]) -> dict[str, str]:
        return {field: str(requisition.get(field, "")) for field in REQUISITION_FIELDS}

    def _to_line_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in REQUISITION_LINE_FIELDS}
