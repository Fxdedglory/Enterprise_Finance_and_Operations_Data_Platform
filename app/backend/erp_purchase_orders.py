"""Procurement Purchase Orders workflow service."""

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
from app.backend.erp_purchase_requisitions import PurchaseRequisitionsService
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

PURCHASE_ORDER_FIELDS = [
    "po_id",
    "po_number",
    "source_requisition_id",
    "vendor_id",
    "buyer",
    "department",
    "cost_center",
    "order_date",
    "expected_delivery_date",
    "payment_terms",
    "currency",
    "status",
    "approval_status",
    "subtotal_amount",
    "tax_amount",
    "shipping_amount",
    "total_amount",
    "notes",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "rejection_reason",
    "issued_at",
    "issued_by",
    "canceled_at",
    "canceled_by",
    "cancel_reason",
    "closed_at",
    "closed_by",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

PURCHASE_ORDER_LINE_FIELDS = [
    "po_line_id",
    "po_id",
    "source_requisition_line_id",
    "line_number",
    "item_description",
    "category",
    "quantity_ordered",
    "quantity_received",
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

PURCHASE_ORDER_STATUSES = {
    "Draft",
    "Pending Approval",
    "Approved",
    "Rejected",
    "Issued",
    "Partially Received",
    "Received",
    "Closed",
    "Canceled",
}
ALLOWED_STATUS_TRANSITIONS = {
    "Draft": {"Pending Approval", "Canceled"},
    "Pending Approval": {"Approved", "Rejected"},
    "Approved": {"Issued", "Canceled"},
    "Rejected": {"Canceled"},
    "Issued": set(),
    "Partially Received": set(),
    "Received": set(),
    "Closed": set(),
    "Canceled": set(),
}
STATUS_ACTIONS = {
    "submit": ("SUBMIT_PURCHASE_ORDER", "Pending Approval"),
    "approve": ("APPROVE_PURCHASE_ORDER", "Approved"),
    "reject": ("REJECT_PURCHASE_ORDER", "Rejected"),
    "issue": ("ISSUE_PURCHASE_ORDER", "Issued"),
    "cancel": ("CANCEL_PURCHASE_ORDER", "Canceled"),
}
DEFAULT_ACTOR = "erp.user@example.com"
SOURCE_WORKFLOW = "Purchase Orders"
NUMBERING_SEQUENCE_CODE = "PURCHASE_ORDER"
ZERO_MONEY = Decimal("0.00")
ZERO_QUANTITY = Decimal("0")
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
INVOICE_MATCHING_ELIGIBLE_STATUSES = {"Issued", "Partially Received", "Received"}
RECEIVING_ELIGIBLE_STATUSES = {"Issued", "Partially Received"}


class PurchaseOrderLineRequest(BaseModel):
    source_requisition_line_id: str = ""
    item_description: str = ""
    category: str = ""
    quantity_ordered: str | int | float = ""
    quantity_received: str | int | float = "0"
    unit_price: str | int | float = ""
    line_amount: str | int | float = ""
    gl_account_code: str = ""
    department: str = ""
    project: str = ""
    memo: str = ""


class PurchaseOrderCreateRequest(BaseModel):
    po_number: str = ""
    source_requisition_id: str = ""
    vendor_id: str = ""
    buyer: str = ""
    department: str = ""
    cost_center: str = ""
    order_date: str = Field(default_factory=lambda: date.today().isoformat())
    expected_delivery_date: str = Field(default_factory=lambda: date.today().isoformat())
    payment_terms: str = ""
    currency: str = "USD"
    tax_code: str = ""
    tax_amount: str | int | float = "0.00"
    shipping_amount: str | int | float = "0.00"
    notes: str = ""
    lines: list[PurchaseOrderLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class PurchaseOrderUpdateRequest(BaseModel):
    vendor_id: str = ""
    buyer: str = ""
    department: str = ""
    cost_center: str = ""
    order_date: str = Field(default_factory=lambda: date.today().isoformat())
    expected_delivery_date: str = Field(default_factory=lambda: date.today().isoformat())
    payment_terms: str = ""
    currency: str = "USD"
    tax_code: str = ""
    tax_amount: str | int | float = "0.00"
    shipping_amount: str | int | float = "0.00"
    notes: str = ""
    lines: list[PurchaseOrderLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class PurchaseOrderFromRequisitionRequest(BaseModel):
    po_number: str = ""
    source_requisition_id: str = ""
    vendor_id: str = ""
    buyer: str = ""
    order_date: str = Field(default_factory=lambda: date.today().isoformat())
    expected_delivery_date: str = Field(default_factory=lambda: date.today().isoformat())
    payment_terms: str = ""
    currency: str = ""
    tax_code: str = ""
    tax_amount: str | int | float = "0.00"
    shipping_amount: str | int | float = "0.00"
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class PurchaseOrderActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    reason: str = ""


class PurchaseOrdersService:
    def __init__(
        self,
        *,
        orders_path: Path = ERP_DATA_ROOT / "purchase_orders.csv",
        lines_path: Path = ERP_DATA_ROOT / "purchase_order_lines.csv",
        accounts_service: ChartOfAccountsService | None = None,
        vendor_management_service: VendorManagementService | None = None,
        purchase_requisitions_service: PurchaseRequisitionsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.orders_path = orders_path
        self.lines_path = lines_path
        self.accounts_service = accounts_service or ChartOfAccountsService()
        self.vendor_management_service = vendor_management_service or VendorManagementService()
        self.purchase_requisitions_service = purchase_requisitions_service or PurchaseRequisitionsService(
            accounts_service=self.accounts_service,
            vendor_management_service=self.vendor_management_service,
            workflow_operations_path=workflow_operations_path,
        )
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=orders_path.parent,
            accounts_path=self.accounts_service.accounts_path,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_purchase_order_files(self) -> None:
        if not self.orders_path.exists():
            write_erp_csv(self.orders_path, [], PURCHASE_ORDER_FIELDS)
        if not self.lines_path.exists():
            write_erp_csv(self.lines_path, [], PURCHASE_ORDER_LINE_FIELDS)

    def list_purchase_orders(self) -> list[dict[str, Any]]:
        self.ensure_purchase_order_files()
        lines_by_order = self._lines_by_order(self._read_lines_without_mutation())
        orders = []
        for order in self._read_orders_without_mutation():
            lines = lines_by_order.get(order["po_id"], [])
            orders.append(self._enriched_order(order, lines))
        return sorted(orders, key=lambda item: (item["order_date"], item["po_number"]))

    def get_purchase_order(self, po_id: str) -> dict[str, Any]:
        self.ensure_purchase_order_files()
        order = self._find_purchase_order(self._read_orders_without_mutation(), po_id)
        if not order:
            raise HTTPException(status_code=404, detail=f"Purchase order not found: {po_id}")
        lines = self._lines_for_order(self._read_lines_without_mutation(), order["po_id"])
        return {**self._enriched_order(order, lines), "lines": self._enriched_lines(lines)}

    def get_receiving_snapshot(self, po_id_or_number: str) -> dict[str, Any] | None:
        order = self._find_by_id_or_number(self._read_orders_without_mutation(), po_id_or_number)
        if not order:
            return None
        lines = self._lines_for_order(self._read_lines_without_mutation(), order["po_id"])
        return {**self._enriched_order(order, lines), "lines": self._enriched_lines(lines)}

    def is_purchase_order_receiving_eligible(self, po_id_or_number: str) -> bool:
        order = self._find_by_id_or_number(self._read_orders_without_mutation(), po_id_or_number)
        return bool(order and self._is_receiving_eligible_record(order))

    def is_purchase_order_invoice_matching_eligible(self, po_id_or_number: str) -> bool:
        order = self._find_by_id_or_number(self._read_orders_without_mutation(), po_id_or_number)
        return bool(order and self._is_invoice_matching_eligible_record(order))

    def apply_receipt_quantity_delta(
        self,
        po_id: str,
        quantity_deltas: dict[str, Decimal],
        *,
        actor: str,
        timestamp: str,
        operation_id: str,
        source_workflow: str,
    ) -> dict[str, Any]:
        orders = self._read_orders_without_mutation()
        order = self._find_purchase_order(orders, po_id)
        if not order:
            raise HTTPException(status_code=404, detail=f"Purchase order not found: {po_id}")
        lines = self._read_lines_without_mutation()
        updated_lines = []
        for line in lines:
            if line["po_id"] != po_id:
                updated_lines.append(line)
                continue
            delta = quantity_deltas.get(line["po_line_id"], ZERO_QUANTITY)
            next_quantity_received = (self._parse_decimal(line.get("quantity_received", "")) or ZERO_QUANTITY) + delta
            if next_quantity_received < ZERO_QUANTITY:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "valid": False,
                        "error_count": 1,
                        "errors": [
                            validation_error(
                                field="quantity_received",
                                code="negative_received_quantity",
                                message="Receipt reversal cannot reduce PO line received quantity below zero.",
                                value=self._format_decimal(next_quantity_received),
                            )
                        ],
                    },
                )
            updated_lines.append(
                {
                    **line,
                    "quantity_received": self._format_decimal(next_quantity_received),
                    "updated_at": timestamp,
                    "updated_by": actor,
                    "source_workflow": source_workflow,
                    "source_operation_id": operation_id,
                }
            )
        po_lines = [line for line in updated_lines if line["po_id"] == po_id]
        next_status = self._receiving_status_for_lines(po_lines)
        updated_order = {
            **order,
            "status": next_status,
            "approval_status": self._approval_status_for_status(next_status),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": source_workflow,
            "source_operation_id": operation_id,
        }
        self._replace_order(orders, po_id, updated_order)
        self._write_lines(updated_lines)
        return {**self._enriched_order(updated_order, po_lines), "lines": self._enriched_lines(po_lines)}

    def preview_create(self, request: PurchaseOrderCreateRequest) -> dict[str, Any]:
        orders = self._read_orders_without_mutation()
        record, lines = self._new_purchase_order(request)
        return self._preview(
            action="CREATE_PURCHASE_ORDER",
            record=record,
            lines=lines,
            request_summary=self._create_request_summary(request),
            validation_errors=self._validate_create(record, lines, orders),
        )

    def commit_create(
        self,
        request: PurchaseOrderCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_PURCHASE_ORDER")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        order = preview["preview"]["purchase_order"]
        context = self._context("CREATE_PURCHASE_ORDER", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=order["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                **self._result_summary(order, preview["preview"]["lines"], "created"),
                **self._configuration_result_summary(preview),
            },
            timestamp=timestamp,
        )
        record = self._stamp_order(
            order,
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
        self._write_orders([*self._read_orders_without_mutation(), record])
        self._write_lines([*self._read_lines_without_mutation(), *lines])
        numbering = self._consume_numbering_sequence(preview, actor, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"purchase_order": record, "lines": lines, "numbering_sequence": numbering},
        )

    def preview_create_from_requisition(
        self,
        request: PurchaseOrderFromRequisitionRequest,
    ) -> dict[str, Any]:
        orders = self._read_orders_without_mutation()
        source_requisition = self._source_requisition_snapshot(request.source_requisition_id)
        record, lines = self._purchase_order_from_requisition(request, source_requisition)
        return self._preview(
            action="CREATE_PURCHASE_ORDER_FROM_REQUISITION",
            record=record,
            lines=lines,
            request_summary=self._create_from_requisition_request_summary(request),
            validation_errors=self._validate_create(record, lines, orders),
        )

    def commit_create_from_requisition(
        self,
        request: PurchaseOrderFromRequisitionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(
            confirmation_header,
            action="CREATE_PURCHASE_ORDER_FROM_REQUISITION",
        )
        preview = self.preview_create_from_requisition(request)
        self._raise_for_invalid_preview(preview)

        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        order = preview["preview"]["purchase_order"]
        context = self._context("CREATE_PURCHASE_ORDER_FROM_REQUISITION", preview["record_id"])
        result_summary = {
            **self._result_summary(order, preview["preview"]["lines"], "created_from_requisition"),
            **self._configuration_result_summary(preview),
            "source_requisition_id": order["source_requisition_id"],
            "source_requisition_status_before": "Approved",
            "source_requisition_status_after": "Converted to PO",
            "source_requisition_audit_impact": "conversion_status_recorded_in_purchase_order_audit",
        }
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=order["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        record = self._stamp_order(
            order,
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
        self._write_orders([*self._read_orders_without_mutation(), record])
        self._write_lines([*self._read_lines_without_mutation(), *lines])
        self.purchase_requisitions_service.mark_requisition_converted_to_po(
            order["source_requisition_id"],
            actor=actor,
            timestamp=timestamp,
            operation_id=audit_event["operation_id"],
        )
        numbering = self._consume_numbering_sequence(preview, actor, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"purchase_order": record, "lines": lines, "numbering_sequence": numbering},
        )

    def preview_update(self, po_id: str, request: PurchaseOrderUpdateRequest) -> dict[str, Any]:
        orders = self._read_orders_without_mutation()
        current = self._find_purchase_order(orders, po_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Purchase order not found: {po_id}")
        record, lines = self._updated_purchase_order(current, request)
        return self._preview(
            action="UPDATE_PURCHASE_ORDER",
            record=record,
            lines=lines,
            status_before=current["status"],
            request_summary={"po_id": current["po_id"], **request.model_dump()},
            validation_errors=self._validate_update(record, lines, orders, current),
        )

    def commit_update(
        self,
        po_id: str,
        request: PurchaseOrderUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_PURCHASE_ORDER")
        preview = self.preview_update(po_id, request)
        self._raise_for_invalid_preview(preview)

        orders = self._read_orders_without_mutation()
        current = self._find_purchase_order(orders, po_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Purchase order not found: {po_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context("UPDATE_PURCHASE_ORDER", current["po_id"])
        order = preview["preview"]["purchase_order"]
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=order["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(order, preview["preview"]["lines"], "updated"),
            timestamp=timestamp,
        )
        updated = self._stamp_order(
            {
                **order,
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
        self._replace_order(orders, current["po_id"], updated)
        self._replace_lines_for_order(self._read_lines_without_mutation(), current["po_id"], updated_lines)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"purchase_order": updated, "lines": updated_lines},
        )

    def preview_action(
        self,
        po_id: str,
        action_key: str,
        request: PurchaseOrderActionRequest,
    ) -> dict[str, Any]:
        action, target_status = self._resolve_action(action_key)
        orders = self._read_orders_without_mutation()
        current = self._find_purchase_order(orders, po_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Purchase order not found: {po_id}")
        lines = self._lines_for_order(self._read_lines_without_mutation(), current["po_id"])
        record = self._action_preview_record(current, action_key, target_status, request)
        return self._preview(
            action=action,
            record=record,
            lines=lines,
            status_before=current["status"],
            request_summary={"po_id": current["po_id"], "action": action_key, **request.model_dump()},
            validation_errors=self._validate_action(current, record, lines, orders, action_key, request),
        )

    def commit_action(
        self,
        po_id: str,
        action_key: str,
        request: PurchaseOrderActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action, _target_status = self._resolve_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_action(po_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        orders = self._read_orders_without_mutation()
        current = self._find_purchase_order(orders, po_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Purchase order not found: {po_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(action, current["po_id"])
        updated = self._stamp_order(
            self._stamp_action_fields(preview["preview"]["purchase_order"], action_key, timestamp, actor, request.reason),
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
            result_summary=self._result_summary(updated, preview["preview"]["lines"], action_key),
            timestamp=timestamp,
        )
        updated["source_operation_id"] = audit_event["operation_id"]
        self._replace_order(orders, current["po_id"], updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"purchase_order": updated},
        )

    def _read_orders_without_mutation(self) -> list[dict[str, Any]]:
        if not self.orders_path.exists():
            return []
        return [self._from_order_csv(row) for row in read_erp_csv(self.orders_path)]

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.lines_path.exists():
            return []
        return [self._from_line_csv(row) for row in read_erp_csv(self.lines_path)]

    def _write_orders(self, orders: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.orders_path,
            [self._to_order_csv(order) for order in orders],
            PURCHASE_ORDER_FIELDS,
        )

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.lines_path,
            [self._to_line_csv(line) for line in lines],
            PURCHASE_ORDER_LINE_FIELDS,
        )

    def _replace_order(self, orders: list[dict[str, Any]], po_id: str, record: dict[str, Any]) -> None:
        self._write_orders([record if order["po_id"] == po_id else order for order in orders])

    def _replace_lines_for_order(self, lines: list[dict[str, Any]], po_id: str, records: list[dict[str, Any]]) -> None:
        self._write_lines([line for line in lines if line["po_id"] != po_id] + records)

    def _new_purchase_order(
        self,
        request: PurchaseOrderCreateRequest,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.po_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="Procurement",
            document_type="Purchase Order",
        )
        po_number = numbering["document_number"]
        po_id = self._purchase_order_id(po_number)
        lines = self._build_lines(po_id, request.lines)
        subtotal = self._line_total(lines)
        tax_amount = self._parse_money(request.tax_amount)
        shipping_amount = self._parse_money(request.shipping_amount)
        total_amount = subtotal + (tax_amount or ZERO_MONEY) + (shipping_amount or ZERO_MONEY)
        record = self._blank_purchase_order(
            po_id=po_id,
            po_number=po_number,
            source_requisition_id=request.source_requisition_id.strip(),
            vendor_id=request.vendor_id.strip(),
            buyer=request.buyer.strip(),
            department=request.department.strip(),
            cost_center=request.cost_center.strip(),
            order_date=request.order_date.strip(),
            expected_delivery_date=request.expected_delivery_date.strip(),
            payment_terms=request.payment_terms.strip(),
            currency=request.currency.strip().upper(),
            status="Draft",
            approval_status="Not Submitted",
            subtotal_amount=self._format_money(subtotal),
            tax_amount=self._format_money(tax_amount or ZERO_MONEY),
            shipping_amount=self._format_money(shipping_amount or ZERO_MONEY),
            total_amount=self._format_money(total_amount),
            notes=request.notes.strip(),
        )
        record["_tax_amount_valid"] = tax_amount is not None
        record["_shipping_amount_valid"] = shipping_amount is not None
        record["_tax_code"] = request.tax_code.strip()
        record["_tax_calculation"] = self.config_resolver_service.tax_calculation_preview(
            record["_tax_code"],
            record["subtotal_amount"],
            supplied_tax_amount=record["tax_amount"],
        )
        record["_payment_terms_metadata"] = self.config_resolver_service.payment_terms_metadata(
            record["payment_terms"],
            document_date=record["order_date"],
        )
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        return record, lines

    def _updated_purchase_order(
        self,
        current: dict[str, Any],
        request: PurchaseOrderUpdateRequest,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        lines = self._build_lines(current["po_id"], request.lines)
        subtotal = self._line_total(lines)
        tax_amount = self._parse_money(request.tax_amount)
        shipping_amount = self._parse_money(request.shipping_amount)
        total_amount = subtotal + (tax_amount or ZERO_MONEY) + (shipping_amount or ZERO_MONEY)
        record = {
            **current,
            "vendor_id": request.vendor_id.strip(),
            "buyer": request.buyer.strip(),
            "department": request.department.strip(),
            "cost_center": request.cost_center.strip(),
            "order_date": request.order_date.strip(),
            "expected_delivery_date": request.expected_delivery_date.strip(),
            "payment_terms": request.payment_terms.strip(),
            "currency": request.currency.strip().upper(),
            "subtotal_amount": self._format_money(subtotal),
            "tax_amount": self._format_money(tax_amount or ZERO_MONEY),
            "shipping_amount": self._format_money(shipping_amount or ZERO_MONEY),
            "total_amount": self._format_money(total_amount),
            "notes": request.notes.strip(),
        }
        record["_tax_amount_valid"] = tax_amount is not None
        record["_shipping_amount_valid"] = shipping_amount is not None
        record["_tax_code"] = request.tax_code.strip()
        record["_tax_calculation"] = self.config_resolver_service.tax_calculation_preview(
            record["_tax_code"],
            record["subtotal_amount"],
            supplied_tax_amount=record["tax_amount"],
        )
        record["_payment_terms_metadata"] = self.config_resolver_service.payment_terms_metadata(
            record["payment_terms"],
            document_date=record["order_date"],
        )
        return record, lines

    def _purchase_order_from_requisition(
        self,
        request: PurchaseOrderFromRequisitionRequest,
        source_requisition: dict[str, Any] | None,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.po_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="Procurement",
            document_type="Purchase Order",
        )
        po_number = numbering["document_number"]
        po_id = self._purchase_order_id(po_number)
        requisition_lines = source_requisition.get("lines", []) if source_requisition else []
        line_requests = [
            PurchaseOrderLineRequest(
                source_requisition_line_id=line.get("requisition_line_id", ""),
                item_description=line.get("item_description", ""),
                category=line.get("category", ""),
                quantity_ordered=line.get("quantity", ""),
                quantity_received="0",
                unit_price=line.get("unit_price", ""),
                line_amount=line.get("line_amount", ""),
                gl_account_code=line.get("gl_account_code", ""),
                department=line.get("department", ""),
                project=line.get("project", ""),
                memo=line.get("memo", ""),
            )
            for line in requisition_lines
        ]
        lines = self._build_lines(po_id, line_requests)
        subtotal = self._line_total(lines)
        tax_amount = self._parse_money(request.tax_amount)
        shipping_amount = self._parse_money(request.shipping_amount)
        total_amount = subtotal + (tax_amount or ZERO_MONEY) + (shipping_amount or ZERO_MONEY)
        source_id = request.source_requisition_id.strip()
        vendor_id = request.vendor_id.strip() or str(source_requisition.get("preferred_vendor_id", "") if source_requisition else "")
        buyer = request.buyer.strip() or str(source_requisition.get("requester", "") if source_requisition else "")
        currency = request.currency.strip().upper() or str(source_requisition.get("currency", "") if source_requisition else "").upper()
        notes = request.notes.strip()
        if not notes and source_requisition:
            notes = f"Converted from requisition {source_requisition.get('requisition_number', source_id)}."
        record = self._blank_purchase_order(
            po_id=po_id,
            po_number=po_number,
            source_requisition_id=source_id,
            vendor_id=vendor_id,
            buyer=buyer,
            department=str(source_requisition.get("department", "") if source_requisition else ""),
            cost_center=str(source_requisition.get("cost_center", "") if source_requisition else ""),
            order_date=request.order_date.strip(),
            expected_delivery_date=request.expected_delivery_date.strip(),
            payment_terms=request.payment_terms.strip(),
            currency=currency,
            status="Draft",
            approval_status="Not Submitted",
            subtotal_amount=self._format_money(subtotal),
            tax_amount=self._format_money(tax_amount or ZERO_MONEY),
            shipping_amount=self._format_money(shipping_amount or ZERO_MONEY),
            total_amount=self._format_money(total_amount),
            notes=notes,
        )
        record["_tax_amount_valid"] = tax_amount is not None
        record["_shipping_amount_valid"] = shipping_amount is not None
        record["_tax_code"] = request.tax_code.strip()
        record["_tax_calculation"] = self.config_resolver_service.tax_calculation_preview(
            record["_tax_code"],
            record["subtotal_amount"],
            supplied_tax_amount=record["tax_amount"],
        )
        record["_payment_terms_metadata"] = self.config_resolver_service.payment_terms_metadata(
            record["payment_terms"],
            document_date=record["order_date"],
        )
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        return record, lines

    def _blank_purchase_order(
        self,
        *,
        po_id: str,
        po_number: str,
        source_requisition_id: str,
        vendor_id: str,
        buyer: str,
        department: str,
        cost_center: str,
        order_date: str,
        expected_delivery_date: str,
        payment_terms: str,
        currency: str,
        status: str,
        approval_status: str,
        subtotal_amount: str,
        tax_amount: str,
        shipping_amount: str,
        total_amount: str,
        notes: str,
    ) -> dict[str, Any]:
        return {
            "po_id": po_id,
            "po_number": po_number,
            "source_requisition_id": source_requisition_id,
            "vendor_id": vendor_id,
            "buyer": buyer,
            "department": department,
            "cost_center": cost_center,
            "order_date": order_date,
            "expected_delivery_date": expected_delivery_date,
            "payment_terms": payment_terms,
            "currency": currency,
            "status": status,
            "approval_status": approval_status,
            "subtotal_amount": subtotal_amount,
            "tax_amount": tax_amount,
            "shipping_amount": shipping_amount,
            "total_amount": total_amount,
            "notes": notes,
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "rejection_reason": "",
            "issued_at": "",
            "issued_by": "",
            "canceled_at": "",
            "canceled_by": "",
            "cancel_reason": "",
            "closed_at": "",
            "closed_by": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }

    def _build_lines(
        self,
        po_id: str,
        line_requests: list[PurchaseOrderLineRequest],
    ) -> list[dict[str, Any]]:
        lines = []
        for index, line_request in enumerate(line_requests, start=1):
            quantity_ordered = self._parse_decimal(line_request.quantity_ordered)
            quantity_received = self._parse_decimal(line_request.quantity_received)
            unit_price = self._parse_money(line_request.unit_price)
            line_amount_supplied = str(line_request.line_amount).strip() != ""
            line_amount = self._parse_money(line_request.line_amount) if line_amount_supplied else None
            calculated_line_amount = ((quantity_ordered or ZERO_QUANTITY) * (unit_price or ZERO_MONEY)).quantize(
                ZERO_MONEY
            )
            effective_line_amount = line_amount if line_amount_supplied and line_amount is not None else calculated_line_amount
            line_amount_matches = line_amount is not None and line_amount == calculated_line_amount
            lines.append(
                {
                    "po_line_id": self._line_id(po_id, index),
                    "po_id": po_id,
                    "source_requisition_line_id": line_request.source_requisition_line_id.strip(),
                    "line_number": str(index),
                    "item_description": line_request.item_description.strip(),
                    "category": line_request.category.strip(),
                    "quantity_ordered": self._format_decimal(quantity_ordered or ZERO_QUANTITY),
                    "quantity_received": self._format_decimal(quantity_received or ZERO_QUANTITY),
                    "unit_price": self._format_money(unit_price or ZERO_MONEY),
                    "line_amount": self._format_money(effective_line_amount),
                    "gl_account_code": line_request.gl_account_code.strip(),
                    "department": line_request.department.strip(),
                    "project": line_request.project.strip(),
                    "memo": line_request.memo.strip(),
                    "created_at": "",
                    "created_by": "",
                    "updated_at": "",
                    "updated_by": "",
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                    "_quantity_ordered_valid": quantity_ordered is not None,
                    "_quantity_received_valid": quantity_received is not None,
                    "_unit_price_valid": unit_price is not None,
                    "_line_amount_valid": not line_amount_supplied or line_amount is not None,
                    "_line_amount_supplied": line_amount_supplied,
                    "_line_amount_matches": not line_amount_supplied or line_amount_matches,
                }
            )
        return lines

    def _validate_create(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        orders: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_purchase_order(record, lines)
        if record["po_number"] and self._find_by_number(orders, record["po_number"]):
            errors.append(
                validation_error(
                    field="po_number",
                    code="duplicate",
                    message="PO number must be unique.",
                    value=record["po_number"],
                )
            )
        return errors

    def _validate_update(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        orders: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = self._validate_purchase_order(record, lines, current=current)
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="purchase_order_not_editable",
                    message="Only Draft purchase orders may be edited. Rejected resubmission and issued revisions are future workflows.",
                    value=current["status"],
                )
            )
        duplicate = self._find_by_number(orders, record["po_number"])
        if duplicate and duplicate["po_id"] != current["po_id"]:
            errors.append(
                validation_error(
                    field="po_number",
                    code="duplicate",
                    message="PO number must be unique.",
                    value=record["po_number"],
                )
            )
        return errors

    def _validate_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        orders: list[dict[str, Any]],
        action_key: str,
        request: PurchaseOrderActionRequest,
    ) -> list[dict[str, Any]]:
        errors = []
        current_status = current["status"]
        target_status = record["status"]
        errors.extend(self._validate_status(target_status))
        if target_status == current_status:
            errors.append(
                validation_error(
                    field="status",
                    code="no_change",
                    message="Target status must differ from current status.",
                    value=target_status,
                )
            )
        if not errors and target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
            message = f"Cannot transition purchase order from {current_status} to {target_status}."
            if current_status == "Rejected" and target_status == "Draft":
                message = "Rejected purchase order resubmission is reserved for a future explicit workflow."
            if current_status == "Issued":
                message = "Issued purchase order receiving and closing are reserved for future Receiving workflows."
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message=message,
                    value=target_status,
                )
            )
        if action_key in {"reject", "cancel"} and not request.reason.strip():
            errors.append(
                validation_error(
                    field="reason",
                    code="required",
                    message="A reason is required for reject and cancel actions.",
                )
            )
        if action_key == "submit":
            errors.extend(self._validate_purchase_order(record, lines, current=current))
        duplicate = self._find_by_number(orders, record["po_number"])
        if duplicate and duplicate["po_id"] != current["po_id"]:
            errors.append(
                validation_error(
                    field="po_number",
                    code="duplicate",
                    message="PO number must be unique.",
                    value=record["po_number"],
                )
            )
        return errors

    def _validate_purchase_order(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        *,
        current: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        errors = []
        required_fields = [
            "po_number",
            "vendor_id",
            "buyer",
            "order_date",
            "expected_delivery_date",
            "payment_terms",
            "currency",
        ]
        for field in required_fields:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').upper() if field == 'po_number' else field.replace('_', ' ').title()} is required.",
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
        errors.extend(self.config_resolver_service.validate_active_payment_terms(record["payment_terms"]))
        errors.extend(self.config_resolver_service.validate_active_tax_code(record.get("_tax_code", "")))
        errors.extend(self._validate_vendor(record["vendor_id"]))
        errors.extend(self._validate_source_requisition(record["source_requisition_id"]))
        errors.extend(self._validate_amounts(record, lines))
        errors.extend(self._validate_lines(lines))
        if current and current["status"] in {"Partially Received", "Received", "Closed", "Canceled"}:
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Partially Received, Received, Closed, and Canceled purchase orders are immutable.",
                    value=current["status"],
                )
            )
        return errors

    def _validate_status(self, status: str) -> list[dict[str, Any]]:
        if status not in PURCHASE_ORDER_STATUSES:
            return [
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Pending Approval, Approved, Rejected, Issued, Partially Received, Received, Closed, or Canceled.",
                    value=status,
                )
            ]
        return []

    def _validate_dates(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        order_date = self._parse_date(record.get("order_date", ""))
        expected_delivery_date = self._parse_date(record.get("expected_delivery_date", ""))
        if record.get("order_date") and not order_date:
            errors.append(
                validation_error(
                    field="order_date",
                    code="invalid_date",
                    message="Order date must use YYYY-MM-DD.",
                    value=record.get("order_date", ""),
                )
            )
        if record.get("expected_delivery_date") and not expected_delivery_date:
            errors.append(
                validation_error(
                    field="expected_delivery_date",
                    code="invalid_date",
                    message="Expected delivery date must use YYYY-MM-DD.",
                    value=record.get("expected_delivery_date", ""),
                )
            )
        if order_date and expected_delivery_date and expected_delivery_date < order_date:
            errors.append(
                validation_error(
                    field="expected_delivery_date",
                    code="date_order",
                    message="Expected delivery date cannot be before order date.",
                    value=record.get("expected_delivery_date", ""),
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

    def _validate_vendor(self, vendor_id: str) -> list[dict[str, Any]]:
        lookup = vendor_id.strip()
        if not lookup:
            return []
        vendor = self._find_vendor_snapshot(lookup)
        if not vendor:
            return [
                validation_error(
                    field="vendor_id",
                    code="not_found",
                    message="Vendor must reference an existing vendor.",
                    value=lookup,
                )
            ]
        if not self.vendor_management_service.is_vendor_transaction_eligible(lookup):
            return [
                validation_error(
                    field="vendor_id",
                    code="vendor_not_eligible",
                    message="Vendor must be Active before it can be used on a purchase order.",
                    value=lookup,
                )
            ]
        return []

    def _validate_source_requisition(self, source_requisition_id: str) -> list[dict[str, Any]]:
        lookup = source_requisition_id.strip()
        if not lookup:
            return []
        source_requisition = self._source_requisition_snapshot(lookup)
        if not source_requisition:
            return [
                validation_error(
                    field="source_requisition_id",
                    code="not_found",
                    message="Source requisition must reference an existing purchase requisition.",
                    value=lookup,
                )
            ]
        if not self.purchase_requisitions_service.is_requisition_po_conversion_eligible(lookup):
            return [
                validation_error(
                    field="source_requisition_id",
                    code="source_requisition_not_eligible",
                    message="Source requisition must be Approved and eligible for PO conversion.",
                    value=lookup,
                )
            ]
        return []

    def _validate_amounts(self, record: dict[str, Any], lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        errors = []
        if not record.get("_tax_amount_valid", True):
            errors.append(
                validation_error(
                    field="tax_amount",
                    code="invalid_amount",
                    message="Tax amount must be a valid numeric amount.",
                    value=record.get("tax_amount", ""),
                )
            )
        if not record.get("_shipping_amount_valid", True):
            errors.append(
                validation_error(
                    field="shipping_amount",
                    code="invalid_amount",
                    message="Shipping amount must be a valid numeric amount.",
                    value=record.get("shipping_amount", ""),
                )
            )
        subtotal = self._parse_money(record.get("subtotal_amount", ""))
        tax_amount = self._parse_money(record.get("tax_amount", ""))
        shipping_amount = self._parse_money(record.get("shipping_amount", ""))
        total_amount = self._parse_money(record.get("total_amount", ""))
        line_total = self._line_total(lines)
        if subtotal is None or subtotal != line_total:
            errors.append(
                validation_error(
                    field="subtotal_amount",
                    code="subtotal_mismatch",
                    message="Subtotal amount must equal the sum of line amounts.",
                    value=record.get("subtotal_amount", ""),
                )
            )
        if (tax_amount or ZERO_MONEY) < ZERO_MONEY:
            errors.append(
                validation_error(
                    field="tax_amount",
                    code="negative_amount",
                    message="Tax amount must be greater than or equal to zero.",
                    value=record.get("tax_amount", ""),
                )
            )
        if (shipping_amount or ZERO_MONEY) < ZERO_MONEY:
            errors.append(
                validation_error(
                    field="shipping_amount",
                    code="negative_amount",
                    message="Shipping amount must be greater than or equal to zero.",
                    value=record.get("shipping_amount", ""),
                )
            )
        expected_total = line_total + (tax_amount or ZERO_MONEY) + (shipping_amount or ZERO_MONEY)
        if total_amount is None or total_amount != expected_total:
            errors.append(
                validation_error(
                    field="total_amount",
                    code="total_mismatch",
                    message="Total amount must equal subtotal plus tax and shipping.",
                    value=record.get("total_amount", ""),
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
                    message="At least one purchase order line is required.",
                    value=0,
                )
            )
        accounts = self._account_snapshot()
        for line in lines:
            line_number = line["line_number"]
            field_prefix = f"lines[{line_number}]"
            if not str(line.get("item_description", "")).strip():
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.item_description",
                        code="required",
                        message="Line item description is required.",
                    )
                )
            if not line.get("_quantity_ordered_valid", True):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_ordered",
                        code="invalid_quantity",
                        message="Quantity ordered must be a valid numeric value.",
                        value=line.get("quantity_ordered", ""),
                    )
                )
            quantity_ordered = self._parse_decimal(line.get("quantity_ordered", "")) or ZERO_QUANTITY
            if quantity_ordered <= ZERO_QUANTITY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_ordered",
                        code="quantity_positive",
                        message="Quantity ordered must be greater than zero.",
                        value=line.get("quantity_ordered", ""),
                    )
                )
            if not line.get("_quantity_received_valid", True):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_received",
                        code="invalid_quantity",
                        message="Quantity received must be a valid numeric value.",
                        value=line.get("quantity_received", ""),
                    )
                )
            quantity_received = self._parse_decimal(line.get("quantity_received", "")) or ZERO_QUANTITY
            if quantity_received != ZERO_QUANTITY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_received",
                        code="quantity_received_not_zero",
                        message="Quantity received initializes to zero before the Receiving workflow is implemented.",
                        value=line.get("quantity_received", ""),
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
                        message="Line amount must equal quantity ordered multiplied by unit price.",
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
        public_order = self._public_order(record)
        public_lines = [self._public_line(line) for line in lines]
        return build_preview_response(
            context=self._context(action, public_order["po_id"]),
            request_summary=request_summary,
            preview_payload={
                "purchase_order": public_order,
                "lines": public_lines,
                "status_before": status_before,
                "status_after": public_order["status"],
                "receiving_eligible_after_commit": self._is_receiving_eligible_record(public_order),
                "invoice_matching_eligible_after_commit": self._is_invoice_matching_eligible_record(public_order),
                "numbering_sequence": record.get("_numbering_sequence", {}),
                "payment_terms_metadata": record.get("_payment_terms_metadata", {}),
                "tax_code_applied": record.get("_tax_calculation", {}),
                "tax_calculation_basis": record.get("_tax_calculation", {}).get("calculation_basis", "manual_tax_amount"),
                "approval_rule_applied": self.config_resolver_service.approval_rule_applied(
                    module="Procurement",
                    workflow=SOURCE_WORKFLOW,
                    amount=public_order.get("total_amount", "0.00"),
                    currency=public_order.get("currency", ""),
                ),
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
            raise HTTPException(status_code=404, detail=f"Unsupported purchase order action: {action_key}")
        return action

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Procurement",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="purchase_order",
            record_id=record_id,
        )

    def _stamp_order(
        self,
        record: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        next_record = {
            **self._public_order(record),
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
        request: PurchaseOrderActionRequest,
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
        if action_key == "issue":
            stamped["issued_at"] = timestamp
            stamped["issued_by"] = actor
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
            "Issued": "Issued",
            "Partially Received": "Issued",
            "Received": "Issued",
            "Closed": "Closed",
            "Canceled": "Canceled",
        }.get(status, status)

    def _result_summary(
        self,
        order: dict[str, Any],
        lines: list[dict[str, Any]],
        operation: str,
    ) -> dict[str, Any]:
        return {
            "po_number": order["po_number"],
            "operation": operation,
            "line_count": len(lines),
            "subtotal_amount": order["subtotal_amount"],
            "total_amount": order["total_amount"],
            "receiving_eligible": self._is_receiving_eligible_record(order),
            "invoice_matching_eligible": self._is_invoice_matching_eligible_record(order),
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

    def _find_purchase_order(
        self,
        orders: list[dict[str, Any]],
        po_id: str,
    ) -> dict[str, Any] | None:
        return next((order for order in orders if order["po_id"] == po_id), None)

    def _find_by_number(
        self,
        orders: list[dict[str, Any]],
        po_number: str,
    ) -> dict[str, Any] | None:
        normalized = po_number.strip().lower()
        return next((order for order in orders if order["po_number"].lower() == normalized), None)

    def _find_by_id_or_number(
        self,
        orders: list[dict[str, Any]],
        po_id_or_number: str,
    ) -> dict[str, Any] | None:
        lookup = po_id_or_number.strip().lower()
        if not lookup:
            return None
        return next(
            (
                order
                for order in orders
                if order["po_id"].lower() == lookup or order["po_number"].lower() == lookup
            ),
            None,
        )

    def _lines_by_order(self, lines: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for line in lines:
            grouped.setdefault(line["po_id"], []).append(line)
        return {po_id: self._sort_lines(items) for po_id, items in grouped.items()}

    def _lines_for_order(self, lines: list[dict[str, Any]], po_id: str) -> list[dict[str, Any]]:
        return self._sort_lines([line for line in lines if line["po_id"] == po_id])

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

    def _purchase_order_id(self, po_number: str) -> str:
        safe_part = "".join(ch if ch.isalnum() else "-" for ch in po_number.upper()).strip("-")
        return f"PO-{safe_part or 'PURCHASE-ORDER'}"

    def _line_id(self, po_id: str, line_number: int) -> str:
        return f"{po_id}-L{line_number:03d}"

    def _is_receiving_eligible_record(self, order: dict[str, Any]) -> bool:
        return order["status"] in RECEIVING_ELIGIBLE_STATUSES

    def _is_invoice_matching_eligible_record(self, order: dict[str, Any]) -> bool:
        return order["status"] in INVOICE_MATCHING_ELIGIBLE_STATUSES

    def _enriched_order(self, order: dict[str, Any], lines: list[dict[str, Any]]) -> dict[str, Any]:
        quantity_ordered_total = ZERO_QUANTITY
        quantity_received_total = ZERO_QUANTITY
        for line in lines:
            quantity_ordered_total += self._parse_decimal(line.get("quantity_ordered", "")) or ZERO_QUANTITY
            quantity_received_total += self._parse_decimal(line.get("quantity_received", "")) or ZERO_QUANTITY
        return {
            **order,
            "line_count": len(lines),
            "quantity_ordered_total": self._format_decimal(quantity_ordered_total),
            "quantity_received_total": self._format_decimal(quantity_received_total),
            "quantity_remaining_total": self._format_decimal(max(quantity_ordered_total - quantity_received_total, ZERO_QUANTITY)),
            "receiving_eligible": self._is_receiving_eligible_record(order),
            "invoice_matching_eligible": self._is_invoice_matching_eligible_record(order),
        }

    def _enriched_lines(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        enriched = []
        for line in lines:
            quantity_ordered = self._parse_decimal(line.get("quantity_ordered", "")) or ZERO_QUANTITY
            quantity_received = self._parse_decimal(line.get("quantity_received", "")) or ZERO_QUANTITY
            enriched.append(
                {
                    **line,
                    "remaining_quantity": self._format_decimal(max(quantity_ordered - quantity_received, ZERO_QUANTITY)),
                }
            )
        return enriched

    def _receiving_status_for_lines(self, lines: list[dict[str, Any]]) -> str:
        if not lines:
            return "Issued"
        ordered_total = ZERO_QUANTITY
        received_total = ZERO_QUANTITY
        for line in lines:
            ordered_total += self._parse_decimal(line.get("quantity_ordered", "")) or ZERO_QUANTITY
            received_total += self._parse_decimal(line.get("quantity_received", "")) or ZERO_QUANTITY
        if ordered_total > ZERO_QUANTITY and received_total >= ordered_total:
            return "Received"
        if received_total > ZERO_QUANTITY:
            return "Partially Received"
        return "Issued"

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

    def _source_requisition_snapshot(self, lookup: str) -> dict[str, Any] | None:
        normalized = lookup.strip().lower()
        if not normalized:
            return None
        requisitions = self.purchase_requisitions_service._read_requisitions_without_mutation()
        match = next(
            (
                requisition
                for requisition in requisitions
                if requisition["requisition_id"].lower() == normalized
                or requisition["requisition_number"].lower() == normalized
            ),
            None,
        )
        if not match:
            return None
        lines = self.purchase_requisitions_service._lines_for_requisition(
            self.purchase_requisitions_service._read_lines_without_mutation(),
            match["requisition_id"],
        )
        return {
            **match,
            "lines": lines,
            "line_count": len(lines),
            "po_conversion_eligible": self.purchase_requisitions_service.is_requisition_po_conversion_eligible(
                match["requisition_id"]
            ),
        }

    def _account_snapshot(self) -> dict[str, dict[str, Any]]:
        accounts_path = self.accounts_service.accounts_path
        if not accounts_path.exists():
            return {}
        return {
            str(account.get("account_code", "")).lower(): account
            for account in self.accounts_service._read_accounts_without_mutation()
        }

    def _create_request_summary(self, request: PurchaseOrderCreateRequest) -> dict[str, Any]:
        summary = request.model_dump()
        summary["currency"] = request.currency.strip().upper()
        return summary

    def _create_from_requisition_request_summary(
        self,
        request: PurchaseOrderFromRequisitionRequest,
    ) -> dict[str, Any]:
        summary = request.model_dump()
        summary["currency"] = request.currency.strip().upper()
        summary["conversion_convention"] = "Approved requisitions create Draft purchase orders."
        return summary

    def _public_order(self, order: dict[str, Any]) -> dict[str, Any]:
        return {field: order.get(field, "") for field in PURCHASE_ORDER_FIELDS}

    def _public_line(self, line: dict[str, Any]) -> dict[str, Any]:
        return {field: line.get(field, "") for field in PURCHASE_ORDER_LINE_FIELDS}

    def _from_order_csv(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = {field: row.get(field, "") for field in PURCHASE_ORDER_FIELDS}
        normalized["receiving_eligible"] = self._is_receiving_eligible_record(normalized)
        normalized["invoice_matching_eligible"] = self._is_invoice_matching_eligible_record(normalized)
        return normalized

    def _from_line_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in PURCHASE_ORDER_LINE_FIELDS}

    def _to_order_csv(self, order: dict[str, Any]) -> dict[str, str]:
        return {field: str(order.get(field, "")) for field in PURCHASE_ORDER_FIELDS}

    def _to_line_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in PURCHASE_ORDER_LINE_FIELDS}
