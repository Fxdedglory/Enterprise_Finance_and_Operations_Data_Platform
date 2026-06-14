"""Procurement Receiving workflow service."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_purchase_orders import PurchaseOrdersService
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

RECEIPT_FIELDS = [
    "receipt_id",
    "receipt_number",
    "po_id",
    "po_number",
    "vendor_id",
    "received_date",
    "receiver",
    "status",
    "packing_slip_number",
    "carrier",
    "tracking_number",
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

RECEIPT_LINE_FIELDS = [
    "receipt_line_id",
    "receipt_id",
    "po_line_id",
    "po_id",
    "line_number",
    "item_description",
    "quantity_ordered",
    "quantity_previously_received",
    "quantity_received",
    "quantity_accepted",
    "quantity_rejected",
    "rejection_reason",
    "remaining_quantity",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

RECEIPT_STATUSES = {"Posted", "Voided"}
DEFAULT_ACTOR = "erp.user@example.com"
SOURCE_WORKFLOW = "Receiving"
NUMBERING_SEQUENCE_CODE = "RECEIPT"
ZERO_QUANTITY = Decimal("0")


class ReceiptLineRequest(BaseModel):
    po_line_id: str = ""
    quantity_received: str | int | float = ""
    quantity_accepted: str | int | float = ""
    quantity_rejected: str | int | float = "0"
    rejection_reason: str = ""
    memo: str = ""


class ReceiptCreateRequest(BaseModel):
    receipt_number: str = ""
    po_id: str = ""
    received_date: str = Field(default_factory=lambda: date.today().isoformat())
    receiver: str = ""
    packing_slip_number: str = ""
    carrier: str = ""
    tracking_number: str = ""
    notes: str = ""
    lines: list[ReceiptLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class ReceiptVoidRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    void_reason: str = ""


class ReceivingService:
    def __init__(
        self,
        *,
        receipts_path: Path = ERP_DATA_ROOT / "receipts.csv",
        lines_path: Path = ERP_DATA_ROOT / "receipt_lines.csv",
        purchase_orders_service: PurchaseOrdersService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.receipts_path = receipts_path
        self.lines_path = lines_path
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=receipts_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.purchase_orders_service = purchase_orders_service or PurchaseOrdersService(
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_receipt_files(self) -> None:
        if not self.receipts_path.exists():
            write_erp_csv(self.receipts_path, [], RECEIPT_FIELDS)
        if not self.lines_path.exists():
            write_erp_csv(self.lines_path, [], RECEIPT_LINE_FIELDS)

    def list_receipts(self) -> list[dict[str, Any]]:
        self.ensure_receipt_files()
        lines_by_receipt = self._lines_by_receipt(self._read_lines_without_mutation())
        receipts = []
        for receipt in self._read_receipts_without_mutation():
            lines = lines_by_receipt.get(receipt["receipt_id"], [])
            receipts.append(
                {
                    **receipt,
                    "line_count": len(lines),
                    "total_quantity_received": self._format_decimal(self._line_total(lines)),
                }
            )
        return sorted(receipts, key=lambda item: (item["received_date"], item["receipt_number"]))

    def get_receipt(self, receipt_id: str) -> dict[str, Any]:
        self.ensure_receipt_files()
        receipt = self._find_receipt(self._read_receipts_without_mutation(), receipt_id)
        if not receipt:
            raise HTTPException(status_code=404, detail=f"Receipt not found: {receipt_id}")
        lines = self._lines_for_receipt(self._read_lines_without_mutation(), receipt["receipt_id"])
        return {
            **receipt,
            "lines": lines,
            "line_count": len(lines),
            "total_quantity_received": self._format_decimal(self._line_total(lines)),
        }

    def get_receipt_backed_po_quantities(self, po_id_or_number: str) -> dict[str, Any]:
        po_snapshot = self.purchase_orders_service.get_receiving_snapshot(po_id_or_number)
        if not po_snapshot:
            return {
                "po_id": po_id_or_number,
                "po_number": "",
                "invoice_matching_eligible": False,
                "lines": [],
            }
        posted_receipt_ids = {
            receipt["receipt_id"]
            for receipt in self._read_receipts_without_mutation()
            if receipt["po_id"] == po_snapshot["po_id"] and receipt["status"] == "Posted"
        }
        received_by_line: dict[str, Decimal] = {}
        for line in self._read_lines_without_mutation():
            if line["receipt_id"] not in posted_receipt_ids:
                continue
            received_by_line[line["po_line_id"]] = received_by_line.get(line["po_line_id"], ZERO_QUANTITY) + (
                self._parse_decimal(line.get("quantity_received", "")) or ZERO_QUANTITY
            )
        return {
            "po_id": po_snapshot["po_id"],
            "po_number": po_snapshot["po_number"],
            "invoice_matching_eligible": self.purchase_orders_service.is_purchase_order_invoice_matching_eligible(
                po_snapshot["po_id"]
            ),
            "lines": [
                {
                    "po_line_id": line["po_line_id"],
                    "item_description": line["item_description"],
                    "quantity_ordered": line["quantity_ordered"],
                    "quantity_received": self._format_decimal(
                        received_by_line.get(line["po_line_id"], ZERO_QUANTITY)
                    ),
                    "remaining_quantity": line.get("remaining_quantity", "0"),
                }
                for line in po_snapshot["lines"]
            ],
        }

    def preview_create(self, request: ReceiptCreateRequest) -> dict[str, Any]:
        receipts = self._read_receipts_without_mutation()
        po_snapshot = self.purchase_orders_service.get_receiving_snapshot(request.po_id)
        record, lines = self._new_receipt(request, po_snapshot)
        return self._preview(
            action="CREATE_RECEIPT",
            record=record,
            lines=lines,
            request_summary=self._create_request_summary(request),
            validation_errors=self._validate_create(record, lines, receipts, po_snapshot),
            po_snapshot=po_snapshot,
        )

    def commit_create(
        self,
        request: ReceiptCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_RECEIPT")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        receipt = preview["preview"]["receipt"]
        lines = preview["preview"]["lines"]
        context = self._context("CREATE_RECEIPT", preview["record_id"])
        result_summary = self._result_summary(
            receipt,
            lines,
            prior_po_status=preview["preview"]["prior_po_status"],
            new_po_status=preview["preview"]["new_po_status"],
        )
        result_summary["numbering_sequence_code"] = preview["preview"].get("numbering_sequence", {}).get("sequence_code", "")
        result_summary["generated_document_number"] = preview["preview"].get("numbering_sequence", {}).get("document_number", "")
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=receipt["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        record = self._stamp_receipt(
            {
                **receipt,
                "posted_at": timestamp,
                "posted_by": actor,
            },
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
            for line in lines
        ]
        self._write_receipts([*self._read_receipts_without_mutation(), record])
        self._write_lines([*self._read_lines_without_mutation(), *stamped_lines])
        updated_po = self.purchase_orders_service.apply_receipt_quantity_delta(
            receipt["po_id"],
            self._quantity_deltas(lines),
            actor=actor,
            timestamp=timestamp,
            operation_id=audit_event["operation_id"],
            source_workflow=SOURCE_WORKFLOW,
        )
        numbering = self._consume_numbering_sequence(preview, actor, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"receipt": record, "lines": stamped_lines, "purchase_order": updated_po, "numbering_sequence": numbering},
        )

    def preview_void(self, receipt_id: str, request: ReceiptVoidRequest) -> dict[str, Any]:
        receipts = self._read_receipts_without_mutation()
        current = self._find_receipt(receipts, receipt_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Receipt not found: {receipt_id}")
        lines = self._lines_for_receipt(self._read_lines_without_mutation(), current["receipt_id"])
        po_snapshot = self.purchase_orders_service.get_receiving_snapshot(current["po_id"])
        record = {
            **current,
            "status": "Voided",
            "void_reason": request.void_reason.strip(),
        }
        return self._preview(
            action="VOID_RECEIPT",
            record=record,
            lines=lines,
            request_summary={"receipt_id": receipt_id, **request.model_dump()},
            validation_errors=self._validate_void(current, lines, request, po_snapshot),
            po_snapshot=po_snapshot,
            status_before=current["status"],
            reverse=True,
        )

    def commit_void(
        self,
        receipt_id: str,
        request: ReceiptVoidRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="VOID_RECEIPT")
        preview = self.preview_void(receipt_id, request)
        self._raise_for_invalid_preview(preview)

        receipts = self._read_receipts_without_mutation()
        current = self._find_receipt(receipts, receipt_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Receipt not found: {receipt_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        receipt = preview["preview"]["receipt"]
        lines = preview["preview"]["lines"]
        context = self._context("VOID_RECEIPT", current["receipt_id"])
        result_summary = self._result_summary(
            receipt,
            lines,
            prior_po_status=preview["preview"]["prior_po_status"],
            new_po_status=preview["preview"]["new_po_status"],
        )
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=receipt["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        updated_receipt = self._stamp_receipt(
            {
                **receipt,
                "created_at": current["created_at"],
                "created_by": current["created_by"],
                "voided_at": timestamp,
                "voided_by": actor,
                "void_reason": request.void_reason.strip(),
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        self._replace_receipt(receipts, current["receipt_id"], updated_receipt)
        updated_po = self.purchase_orders_service.apply_receipt_quantity_delta(
            current["po_id"],
            self._quantity_deltas(lines, reverse=True),
            actor=actor,
            timestamp=timestamp,
            operation_id=audit_event["operation_id"],
            source_workflow=SOURCE_WORKFLOW,
        )
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"receipt": updated_receipt, "purchase_order": updated_po},
        )

    def _read_receipts_without_mutation(self) -> list[dict[str, Any]]:
        if not self.receipts_path.exists():
            return []
        return [self._from_receipt_csv(row) for row in read_erp_csv(self.receipts_path)]

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.lines_path.exists():
            return []
        return [self._from_line_csv(row) for row in read_erp_csv(self.lines_path)]

    def _write_receipts(self, receipts: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.receipts_path,
            [self._to_receipt_csv(receipt) for receipt in receipts],
            RECEIPT_FIELDS,
        )

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.lines_path,
            [self._to_line_csv(line) for line in lines],
            RECEIPT_LINE_FIELDS,
        )

    def _replace_receipt(self, receipts: list[dict[str, Any]], receipt_id: str, record: dict[str, Any]) -> None:
        self._write_receipts([record if receipt["receipt_id"] == receipt_id else receipt for receipt in receipts])

    def _new_receipt(
        self,
        request: ReceiptCreateRequest,
        po_snapshot: dict[str, Any] | None,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.receipt_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="Procurement",
            document_type="Receipt",
        )
        receipt_number = numbering["document_number"]
        receipt_id = self._receipt_id(receipt_number)
        po_id = str(po_snapshot.get("po_id", "") if po_snapshot else request.po_id.strip())
        lines = self._build_lines(receipt_id, po_id, request.lines, po_snapshot)
        record = {
            "receipt_id": receipt_id,
            "receipt_number": receipt_number,
            "po_id": po_id,
            "po_number": str(po_snapshot.get("po_number", "") if po_snapshot else ""),
            "vendor_id": str(po_snapshot.get("vendor_id", "") if po_snapshot else ""),
            "received_date": request.received_date.strip(),
            "receiver": request.receiver.strip(),
            "status": "Posted",
            "packing_slip_number": request.packing_slip_number.strip(),
            "carrier": request.carrier.strip(),
            "tracking_number": request.tracking_number.strip(),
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
        }
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        return record, lines

    def _build_lines(
        self,
        receipt_id: str,
        po_id: str,
        line_requests: list[ReceiptLineRequest],
        po_snapshot: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        po_lines_by_id = {
            line["po_line_id"]: line
            for line in (po_snapshot.get("lines", []) if po_snapshot else [])
        }
        lines = []
        for index, request in enumerate(line_requests, start=1):
            po_line = po_lines_by_id.get(request.po_line_id.strip())
            quantity_ordered = self._parse_decimal(po_line.get("quantity_ordered", "") if po_line else "")
            quantity_previously_received = self._parse_decimal(po_line.get("quantity_received", "") if po_line else "")
            quantity_received = self._parse_decimal(request.quantity_received)
            accepted_supplied = str(request.quantity_accepted).strip() != ""
            quantity_accepted = (
                self._parse_decimal(request.quantity_accepted)
                if accepted_supplied
                else quantity_received
            )
            quantity_rejected = self._parse_decimal(request.quantity_rejected)
            remaining_after = (
                (quantity_ordered or ZERO_QUANTITY)
                - (quantity_previously_received or ZERO_QUANTITY)
                - (quantity_received or ZERO_QUANTITY)
            )
            lines.append(
                {
                    "receipt_line_id": self._line_id(receipt_id, index),
                    "receipt_id": receipt_id,
                    "po_line_id": request.po_line_id.strip(),
                    "po_id": po_id,
                    "line_number": str(index),
                    "item_description": str(po_line.get("item_description", "") if po_line else ""),
                    "quantity_ordered": self._format_decimal(quantity_ordered or ZERO_QUANTITY),
                    "quantity_previously_received": self._format_decimal(
                        quantity_previously_received or ZERO_QUANTITY
                    ),
                    "quantity_received": self._format_decimal(quantity_received or ZERO_QUANTITY),
                    "quantity_accepted": self._format_decimal(quantity_accepted or ZERO_QUANTITY),
                    "quantity_rejected": self._format_decimal(quantity_rejected or ZERO_QUANTITY),
                    "rejection_reason": request.rejection_reason.strip(),
                    "remaining_quantity": self._format_decimal(remaining_after),
                    "memo": request.memo.strip(),
                    "created_at": "",
                    "created_by": "",
                    "updated_at": "",
                    "updated_by": "",
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                    "_po_line_found": po_line is not None,
                    "_quantity_received_valid": quantity_received is not None,
                    "_quantity_accepted_valid": quantity_accepted is not None,
                    "_quantity_rejected_valid": quantity_rejected is not None,
                    "_accepted_supplied": accepted_supplied,
                }
            )
        return lines

    def _validate_create(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        receipts: list[dict[str, Any]],
        po_snapshot: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = self._validate_receipt(record, lines, po_snapshot)
        if record["receipt_number"] and self._find_by_number(receipts, record["receipt_number"]):
            errors.append(
                validation_error(
                    field="receipt_number",
                    code="duplicate",
                    message="Receipt number must be unique.",
                    value=record["receipt_number"],
                )
            )
        return errors

    def _validate_receipt(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        po_snapshot: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = []
        for field in ["receipt_number", "po_id", "received_date", "receiver"]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        if record.get("status") not in RECEIPT_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Receipt status must be Posted or Voided.",
                    value=record.get("status", ""),
                )
            )
        if record.get("received_date") and not self._parse_date(record.get("received_date", "")):
            errors.append(
                validation_error(
                    field="received_date",
                    code="invalid_date",
                    message="Received date must use YYYY-MM-DD.",
                    value=record.get("received_date", ""),
                )
            )
        errors.extend(self._validate_po(record, po_snapshot))
        errors.extend(self._validate_lines(lines))
        return errors

    def _validate_po(
        self,
        record: dict[str, Any],
        po_snapshot: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        if not str(record.get("po_id", "")).strip():
            return []
        if not po_snapshot:
            return [
                validation_error(
                    field="po_id",
                    code="not_found",
                    message="Purchase order must exist before receiving.",
                    value=record.get("po_id", ""),
                )
            ]
        if not self.purchase_orders_service.is_purchase_order_receiving_eligible(po_snapshot["po_id"]):
            return [
                validation_error(
                    field="po_id",
                    code="po_not_receiving_eligible",
                    message="Purchase order must be Issued or Partially Received before receiving.",
                    value=po_snapshot["status"],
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
                    message="At least one receipt line is required.",
                    value=0,
                )
            )
        for line in lines:
            field_prefix = f"lines[{line['line_number']}]"
            if not line.get("_po_line_found", False):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.po_line_id",
                        code="not_found",
                        message="Receipt line must reference an existing PO line on the selected PO.",
                        value=line.get("po_line_id", ""),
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
            if quantity_received <= ZERO_QUANTITY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_received",
                        code="quantity_positive",
                        message="Quantity received must be greater than zero.",
                        value=line.get("quantity_received", ""),
                    )
                )
            if not line.get("_quantity_accepted_valid", True):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_accepted",
                        code="invalid_quantity",
                        message="Quantity accepted must be a valid numeric value.",
                        value=line.get("quantity_accepted", ""),
                    )
                )
            if not line.get("_quantity_rejected_valid", True):
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_rejected",
                        code="invalid_quantity",
                        message="Quantity rejected must be a valid numeric value.",
                        value=line.get("quantity_rejected", ""),
                    )
                )
            quantity_accepted = self._parse_decimal(line.get("quantity_accepted", "")) or ZERO_QUANTITY
            quantity_rejected = self._parse_decimal(line.get("quantity_rejected", "")) or ZERO_QUANTITY
            if quantity_accepted < ZERO_QUANTITY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_accepted",
                        code="negative_quantity",
                        message="Quantity accepted must be greater than or equal to zero.",
                        value=line.get("quantity_accepted", ""),
                    )
                )
            if quantity_rejected < ZERO_QUANTITY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_rejected",
                        code="negative_quantity",
                        message="Quantity rejected must be greater than or equal to zero.",
                        value=line.get("quantity_rejected", ""),
                    )
                )
            if quantity_accepted + quantity_rejected != quantity_received:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_accepted",
                        code="accepted_rejected_mismatch",
                        message="Quantity accepted plus quantity rejected must equal quantity received.",
                    )
                )
            remaining_quantity = self._parse_decimal(line.get("remaining_quantity", "")) or ZERO_QUANTITY
            if remaining_quantity < ZERO_QUANTITY:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.quantity_received",
                        code="over_receipt",
                        message="Received quantity cannot exceed the remaining ordered quantity. Over-receipt tolerance is a future ERP Admin configuration.",
                        value=line.get("quantity_received", ""),
                    )
                )
        return errors

    def _validate_void(
        self,
        receipt: dict[str, Any],
        lines: list[dict[str, Any]],
        request: ReceiptVoidRequest,
        po_snapshot: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = []
        if receipt["status"] != "Posted":
            errors.append(
                validation_error(
                    field="status",
                    code="receipt_not_voidable",
                    message="Only Posted receipts may be voided.",
                    value=receipt["status"],
                )
            )
        if not request.void_reason.strip():
            errors.append(
                validation_error(
                    field="void_reason",
                    code="required",
                    message="Void reason is required.",
                )
            )
        if not po_snapshot:
            errors.append(
                validation_error(
                    field="po_id",
                    code="not_found",
                    message="Purchase order must exist before receipt voiding.",
                    value=receipt["po_id"],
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
        po_snapshot: dict[str, Any] | None,
        status_before: str = "",
        reverse: bool = False,
    ) -> dict[str, Any]:
        public_receipt = self._public_receipt(record)
        public_lines = [self._public_line(line) for line in lines]
        prior_po_status = po_snapshot.get("status", "") if po_snapshot else ""
        new_po_status = self._po_status_after_delta(po_snapshot, public_lines, reverse=reverse)
        return build_preview_response(
            context=self._context(action, public_receipt["receipt_id"]),
            request_summary=request_summary,
            preview_payload={
                "receipt": public_receipt,
                "lines": public_lines,
                "status_before": status_before,
                "status_after": public_receipt["status"],
                "prior_po_status": prior_po_status,
                "new_po_status": new_po_status,
                "numbering_sequence": record.get("_numbering_sequence", {}),
            },
            impact_summary={
                "records_to_write": 1 + len(public_lines) if not validation_errors else 0,
                "purchase_order_update": "will_update_received_quantities" if not validation_errors else "not_applicable",
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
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

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Procurement",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="receipt",
            record_id=record_id,
        )

    def _stamp_receipt(
        self,
        record: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        next_record = {
            **self._public_receipt(record),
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

    def _result_summary(
        self,
        receipt: dict[str, Any],
        lines: list[dict[str, Any]],
        *,
        prior_po_status: str,
        new_po_status: str,
    ) -> dict[str, Any]:
        return {
            "po_id": receipt["po_id"],
            "po_number": receipt["po_number"],
            "prior_po_status": prior_po_status,
            "new_po_status": new_po_status,
            "total_quantity_received": self._format_decimal(self._line_total(lines)),
            "affected_po_lines": [
                {
                    "po_line_id": line["po_line_id"],
                    "quantity_received": line["quantity_received"],
                    "remaining_quantity": line["remaining_quantity"],
                }
                for line in lines
            ],
        }

    def _po_status_after_delta(
        self,
        po_snapshot: dict[str, Any] | None,
        lines: list[dict[str, Any]],
        *,
        reverse: bool = False,
    ) -> str:
        if not po_snapshot:
            return ""
        deltas = self._quantity_deltas(lines, reverse=reverse)
        ordered_total = ZERO_QUANTITY
        received_total = ZERO_QUANTITY
        for line in po_snapshot.get("lines", []):
            ordered = self._parse_decimal(line.get("quantity_ordered", "")) or ZERO_QUANTITY
            received = self._parse_decimal(line.get("quantity_received", "")) or ZERO_QUANTITY
            received += deltas.get(line["po_line_id"], ZERO_QUANTITY)
            ordered_total += ordered
            received_total += max(received, ZERO_QUANTITY)
        if ordered_total > ZERO_QUANTITY and received_total >= ordered_total:
            return "Received"
        if received_total > ZERO_QUANTITY:
            return "Partially Received"
        return "Issued"

    def _quantity_deltas(
        self,
        lines: list[dict[str, Any]],
        *,
        reverse: bool = False,
    ) -> dict[str, Decimal]:
        multiplier = Decimal("-1") if reverse else Decimal("1")
        deltas: dict[str, Decimal] = {}
        for line in lines:
            deltas[line["po_line_id"]] = deltas.get(line["po_line_id"], ZERO_QUANTITY) + (
                (self._parse_decimal(line.get("quantity_received", "")) or ZERO_QUANTITY) * multiplier
            )
        return deltas

    def _find_receipt(self, receipts: list[dict[str, Any]], receipt_id: str) -> dict[str, Any] | None:
        return next((receipt for receipt in receipts if receipt["receipt_id"] == receipt_id), None)

    def _find_by_number(
        self,
        receipts: list[dict[str, Any]],
        receipt_number: str,
    ) -> dict[str, Any] | None:
        normalized = receipt_number.strip().lower()
        return next((receipt for receipt in receipts if receipt["receipt_number"].lower() == normalized), None)

    def _lines_by_receipt(self, lines: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for line in lines:
            grouped.setdefault(line["receipt_id"], []).append(line)
        return {receipt_id: self._sort_lines(items) for receipt_id, items in grouped.items()}

    def _lines_for_receipt(self, lines: list[dict[str, Any]], receipt_id: str) -> list[dict[str, Any]]:
        return self._sort_lines([line for line in lines if line["receipt_id"] == receipt_id])

    def _sort_lines(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return sorted(lines, key=lambda line: int(str(line.get("line_number") or "0")))

    def _line_total(self, lines: list[dict[str, Any]]) -> Decimal:
        total = ZERO_QUANTITY
        for line in lines:
            total += self._parse_decimal(line.get("quantity_received", "")) or ZERO_QUANTITY
        return total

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

    def _receipt_id(self, receipt_number: str) -> str:
        safe_part = "".join(ch if ch.isalnum() else "-" for ch in receipt_number.upper()).strip("-")
        return f"RCPT-{safe_part or 'RECEIPT'}"

    def _line_id(self, receipt_id: str, line_number: int) -> str:
        return f"{receipt_id}-L{line_number:03d}"

    def _create_request_summary(self, request: ReceiptCreateRequest) -> dict[str, Any]:
        return request.model_dump()

    def _public_receipt(self, receipt: dict[str, Any]) -> dict[str, Any]:
        return {field: receipt.get(field, "") for field in RECEIPT_FIELDS}

    def _public_line(self, line: dict[str, Any]) -> dict[str, Any]:
        return {field: line.get(field, "") for field in RECEIPT_LINE_FIELDS}

    def _from_receipt_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in RECEIPT_FIELDS}

    def _from_line_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in RECEIPT_LINE_FIELDS}

    def _to_receipt_csv(self, receipt: dict[str, Any]) -> dict[str, str]:
        return {field: str(receipt.get(field, "")) for field in RECEIPT_FIELDS}

    def _to_line_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in RECEIPT_LINE_FIELDS}
