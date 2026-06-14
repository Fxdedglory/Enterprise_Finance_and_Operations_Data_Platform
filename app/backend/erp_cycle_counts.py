"""Inventory Cycle Counts workflow service."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_inventory import InventoryItemsService, WarehousesService
from app.backend.erp_inventory_transactions import (
    InventoryTransactionActionRequest,
    InventoryTransactionCreateRequest,
    InventoryTransactionLineRequest,
    InventoryTransactionsService,
)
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

CYCLE_COUNT_FIELDS = [
    "cycle_count_id",
    "count_number",
    "count_type",
    "warehouse_id",
    "warehouse_code",
    "count_date",
    "status",
    "variance_threshold_quantity",
    "variance_threshold_value",
    "total_line_count",
    "total_system_quantity",
    "total_counted_quantity",
    "total_variance_quantity",
    "total_variance_value",
    "adjustment_transaction_id",
    "notes",
    "started_at",
    "started_by",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "rejection_reason",
    "posted_at",
    "posted_by",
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

CYCLE_COUNT_LINE_FIELDS = [
    "cycle_count_line_id",
    "cycle_count_id",
    "line_number",
    "item_id",
    "item_number",
    "item_name",
    "warehouse_id",
    "warehouse_code",
    "system_quantity",
    "counted_quantity",
    "variance_quantity",
    "unit_cost",
    "variance_value",
    "variance_reason_code",
    "memo",
    "adjustment_transaction_line_id",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

COUNT_TYPES = {"Cycle", "Full", "Spot", "ABC"}
COUNT_STATUSES = {
    "Draft",
    "Counting",
    "Pending Review",
    "Approved",
    "Posted",
    "Rejected",
    "Canceled",
}
TERMINAL_STATUSES = {"Posted", "Canceled"}
DEFAULT_ACTOR = "inventory.manager@example.com"
WORKFLOW_NAME = "Cycle Counts"
ZERO_QUANTITY = Decimal("0")
ZERO_MONEY = Decimal("0.00")


class CycleCountLineRequest(BaseModel):
    item_id: str = ""
    item_number: str = ""
    counted_quantity: str = ""
    variance_reason_code: str = ""
    memo: str = ""


class CycleCountCreateRequest(BaseModel):
    count_number: str = ""
    count_type: str = "Cycle"
    warehouse_id: str = ""
    warehouse_code: str = ""
    count_date: str = Field(default_factory=lambda: date.today().isoformat())
    variance_threshold_quantity: str = "0"
    variance_threshold_value: str = "0.00"
    notes: str = ""
    lines: list[CycleCountLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class CycleCountUpdateRequest(BaseModel):
    count_type: str = "Cycle"
    warehouse_id: str = ""
    warehouse_code: str = ""
    count_date: str = Field(default_factory=lambda: date.today().isoformat())
    variance_threshold_quantity: str = "0"
    variance_threshold_value: str = "0.00"
    notes: str = ""
    lines: list[CycleCountLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class CycleCountResultsLineRequest(BaseModel):
    cycle_count_line_id: str = ""
    item_id: str = ""
    item_number: str = ""
    counted_quantity: str = ""
    variance_reason_code: str = ""
    memo: str = ""


class CycleCountResultsRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    lines: list[CycleCountResultsLineRequest] = Field(default_factory=list)


class CycleCountActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    reason: str = ""


class CycleCountsService:
    def __init__(
        self,
        *,
        cycle_counts_path: Path = ERP_DATA_ROOT / "cycle_counts.csv",
        cycle_count_lines_path: Path = ERP_DATA_ROOT / "cycle_count_lines.csv",
        items_service: InventoryItemsService | None = None,
        warehouses_service: WarehousesService | None = None,
        inventory_transactions_service: InventoryTransactionsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.cycle_counts_path = cycle_counts_path
        self.cycle_count_lines_path = cycle_count_lines_path
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=cycle_counts_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.items_service = items_service or InventoryItemsService(
            workflow_operations_path=workflow_operations_path
        )
        self.warehouses_service = warehouses_service or WarehousesService(
            workflow_operations_path=workflow_operations_path
        )
        self.inventory_transactions_service = inventory_transactions_service or InventoryTransactionsService(
            items_service=self.items_service,
            warehouses_service=self.warehouses_service,
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_cycle_count_files(self) -> None:
        if not self.cycle_counts_path.exists():
            write_erp_csv(self.cycle_counts_path, [], CYCLE_COUNT_FIELDS)
        if not self.cycle_count_lines_path.exists():
            write_erp_csv(self.cycle_count_lines_path, [], CYCLE_COUNT_LINE_FIELDS)

    def list_cycle_counts(self) -> list[dict[str, Any]]:
        self.ensure_cycle_count_files()
        headers = [self._from_header_csv(row) for row in read_erp_csv(self.cycle_counts_path)]
        lines = [self._from_line_csv(row) for row in read_erp_csv(self.cycle_count_lines_path)]
        variance_counts: dict[str, int] = {}
        for line in lines:
            variance = self._parse_decimal(line["variance_quantity"]) or ZERO_QUANTITY
            if variance != ZERO_QUANTITY:
                variance_counts[line["cycle_count_id"]] = variance_counts.get(line["cycle_count_id"], 0) + 1
        return [
            {
                **header,
                "line_count": int(header["total_line_count"] or 0),
                "variance_line_count": variance_counts.get(header["cycle_count_id"], 0),
            }
            for header in headers
        ]

    def get_cycle_count_detail(self, cycle_count_id: str) -> dict[str, Any]:
        headers = self._read_headers_without_mutation()
        header = self._find_header(headers, cycle_count_id)
        if not header:
            raise HTTPException(status_code=404, detail=f"Cycle count not found: {cycle_count_id}")
        lines = [
            line
            for line in self._read_lines_without_mutation()
            if line["cycle_count_id"] == cycle_count_id
        ]
        return {"cycle_count": header, "lines": sorted(lines, key=lambda line: int(line["line_number"] or 0))}

    def preview_create(self, request: CycleCountCreateRequest) -> dict[str, Any]:
        headers = self._read_headers_without_mutation()
        record = self._new_record(request)
        return self._preview(
            action="CREATE_CYCLE_COUNT",
            record=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_create(record, headers),
        )

    def commit_create(
        self,
        request: CycleCountCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_CYCLE_COUNT")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)
        record = {
            "header": preview["preview"]["cycle_count"],
            "lines": preview["preview"]["lines"],
        }
        return self._commit_record(
            action="CREATE_CYCLE_COUNT",
            record=record,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            confirmed=confirmed,
            preview=preview,
            operation="created",
        )

    def preview_update(
        self,
        cycle_count_id: str,
        request: CycleCountUpdateRequest,
    ) -> dict[str, Any]:
        detail = self.get_cycle_count_detail(cycle_count_id)
        record = self._updated_record(detail["cycle_count"], request)
        return self._preview(
            action="UPDATE_CYCLE_COUNT",
            record=record,
            status_before=detail["cycle_count"]["status"],
            request_summary={"cycle_count_id": cycle_count_id, **request.model_dump()},
            validation_errors=self._validate_update(record, detail["cycle_count"]),
        )

    def commit_update(
        self,
        cycle_count_id: str,
        request: CycleCountUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_CYCLE_COUNT")
        preview = self.preview_update(cycle_count_id, request)
        self._raise_for_invalid_preview(preview)
        current = self.get_cycle_count_detail(cycle_count_id)
        record = {
            "header": preview["preview"]["cycle_count"],
            "lines": preview["preview"]["lines"],
        }
        return self._commit_record(
            action="UPDATE_CYCLE_COUNT",
            record=record,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["cycle_count"]["status"],
            confirmed=confirmed,
            preview=preview,
            operation="updated",
            current_detail=current,
        )

    def preview_start(self, cycle_count_id: str, request: CycleCountActionRequest) -> dict[str, Any]:
        detail = self.get_cycle_count_detail(cycle_count_id)
        record = self._action_record(
            detail,
            status_after="Counting",
            refresh_system_quantities=True,
        )
        return self._preview(
            action="START_CYCLE_COUNT",
            record=record,
            status_before=detail["cycle_count"]["status"],
            request_summary={"cycle_count_id": cycle_count_id, **request.model_dump()},
            validation_errors=self._validate_start(record, detail["cycle_count"]),
        )

    def commit_start(
        self,
        cycle_count_id: str,
        request: CycleCountActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="START_CYCLE_COUNT")
        preview = self.preview_start(cycle_count_id, request)
        self._raise_for_invalid_preview(preview)
        current = self.get_cycle_count_detail(cycle_count_id)
        timestamp = normalize_timestamp()
        record = {
            "header": {
                **preview["preview"]["cycle_count"],
                "started_at": timestamp,
                "started_by": request.actor or DEFAULT_ACTOR,
            },
            "lines": preview["preview"]["lines"],
        }
        return self._commit_record(
            action="START_CYCLE_COUNT",
            record=record,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["cycle_count"]["status"],
            confirmed=confirmed,
            preview=preview,
            operation="started",
            current_detail=current,
            timestamp=timestamp,
        )

    def preview_results(
        self,
        cycle_count_id: str,
        request: CycleCountResultsRequest,
    ) -> dict[str, Any]:
        detail = self.get_cycle_count_detail(cycle_count_id)
        record = self._results_record(detail, request)
        return self._preview(
            action="ENTER_CYCLE_COUNT_RESULTS",
            record=record,
            status_before=detail["cycle_count"]["status"],
            request_summary={"cycle_count_id": cycle_count_id, **request.model_dump()},
            validation_errors=self._validate_results(record, detail["cycle_count"]),
        )

    def commit_results(
        self,
        cycle_count_id: str,
        request: CycleCountResultsRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="ENTER_CYCLE_COUNT_RESULTS")
        preview = self.preview_results(cycle_count_id, request)
        self._raise_for_invalid_preview(preview)
        current = self.get_cycle_count_detail(cycle_count_id)
        record = {
            "header": preview["preview"]["cycle_count"],
            "lines": preview["preview"]["lines"],
        }
        return self._commit_record(
            action="ENTER_CYCLE_COUNT_RESULTS",
            record=record,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["cycle_count"]["status"],
            confirmed=confirmed,
            preview=preview,
            operation="results_entered",
            current_detail=current,
        )

    def preview_submit(self, cycle_count_id: str, request: CycleCountActionRequest) -> dict[str, Any]:
        detail = self.get_cycle_count_detail(cycle_count_id)
        record = self._action_record(detail, status_after="Pending Review")
        return self._preview(
            action="SUBMIT_CYCLE_COUNT",
            record=record,
            status_before=detail["cycle_count"]["status"],
            request_summary={"cycle_count_id": cycle_count_id, **request.model_dump()},
            validation_errors=self._validate_submit(record, detail["cycle_count"]),
        )

    def commit_submit(
        self,
        cycle_count_id: str,
        request: CycleCountActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="SUBMIT_CYCLE_COUNT")
        preview = self.preview_submit(cycle_count_id, request)
        self._raise_for_invalid_preview(preview)
        current = self.get_cycle_count_detail(cycle_count_id)
        timestamp = normalize_timestamp()
        record = {
            "header": {
                **preview["preview"]["cycle_count"],
                "submitted_at": timestamp,
                "submitted_by": request.actor or DEFAULT_ACTOR,
            },
            "lines": preview["preview"]["lines"],
        }
        return self._commit_record(
            action="SUBMIT_CYCLE_COUNT",
            record=record,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["cycle_count"]["status"],
            confirmed=confirmed,
            preview=preview,
            operation="submitted",
            current_detail=current,
            timestamp=timestamp,
        )

    def preview_approve(self, cycle_count_id: str, request: CycleCountActionRequest) -> dict[str, Any]:
        detail = self.get_cycle_count_detail(cycle_count_id)
        record = self._action_record(detail, status_after="Approved")
        return self._preview(
            action="APPROVE_CYCLE_COUNT",
            record=record,
            status_before=detail["cycle_count"]["status"],
            request_summary={"cycle_count_id": cycle_count_id, **request.model_dump()},
            validation_errors=self._validate_approve(record, detail["cycle_count"]),
        )

    def commit_approve(
        self,
        cycle_count_id: str,
        request: CycleCountActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="APPROVE_CYCLE_COUNT")
        preview = self.preview_approve(cycle_count_id, request)
        self._raise_for_invalid_preview(preview)
        current = self.get_cycle_count_detail(cycle_count_id)
        timestamp = normalize_timestamp()
        record = {
            "header": {
                **preview["preview"]["cycle_count"],
                "approved_at": timestamp,
                "approved_by": request.actor or DEFAULT_ACTOR,
            },
            "lines": preview["preview"]["lines"],
        }
        return self._commit_record(
            action="APPROVE_CYCLE_COUNT",
            record=record,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["cycle_count"]["status"],
            confirmed=confirmed,
            preview=preview,
            operation="approved",
            current_detail=current,
            timestamp=timestamp,
        )

    def preview_reject(self, cycle_count_id: str, request: CycleCountActionRequest) -> dict[str, Any]:
        detail = self.get_cycle_count_detail(cycle_count_id)
        record = {
            **self._action_record(detail, status_after="Rejected"),
            "header": {
                **detail["cycle_count"],
                "status": "Rejected",
                "rejection_reason": request.reason.strip(),
            },
        }
        record["header"].update(self._totals(record["lines"]))
        return self._preview(
            action="REJECT_CYCLE_COUNT",
            record=record,
            status_before=detail["cycle_count"]["status"],
            request_summary={"cycle_count_id": cycle_count_id, **request.model_dump()},
            validation_errors=self._validate_reject(record, detail["cycle_count"], request),
        )

    def commit_reject(
        self,
        cycle_count_id: str,
        request: CycleCountActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="REJECT_CYCLE_COUNT")
        preview = self.preview_reject(cycle_count_id, request)
        self._raise_for_invalid_preview(preview)
        current = self.get_cycle_count_detail(cycle_count_id)
        timestamp = normalize_timestamp()
        record = {
            "header": {
                **preview["preview"]["cycle_count"],
                "rejected_at": timestamp,
                "rejected_by": request.actor or DEFAULT_ACTOR,
                "rejection_reason": request.reason.strip(),
            },
            "lines": preview["preview"]["lines"],
        }
        return self._commit_record(
            action="REJECT_CYCLE_COUNT",
            record=record,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["cycle_count"]["status"],
            confirmed=confirmed,
            preview=preview,
            operation="rejected",
            current_detail=current,
            timestamp=timestamp,
        )

    def preview_cancel(self, cycle_count_id: str, request: CycleCountActionRequest) -> dict[str, Any]:
        detail = self.get_cycle_count_detail(cycle_count_id)
        record = {
            **self._action_record(detail, status_after="Canceled"),
            "header": {
                **detail["cycle_count"],
                "status": "Canceled",
                "cancel_reason": request.reason.strip(),
            },
        }
        record["header"].update(self._totals(record["lines"]))
        return self._preview(
            action="CANCEL_CYCLE_COUNT",
            record=record,
            status_before=detail["cycle_count"]["status"],
            request_summary={"cycle_count_id": cycle_count_id, **request.model_dump()},
            validation_errors=self._validate_cancel(record, detail["cycle_count"]),
        )

    def commit_cancel(
        self,
        cycle_count_id: str,
        request: CycleCountActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CANCEL_CYCLE_COUNT")
        preview = self.preview_cancel(cycle_count_id, request)
        self._raise_for_invalid_preview(preview)
        current = self.get_cycle_count_detail(cycle_count_id)
        timestamp = normalize_timestamp()
        record = {
            "header": {
                **preview["preview"]["cycle_count"],
                "canceled_at": timestamp,
                "canceled_by": request.actor or DEFAULT_ACTOR,
                "cancel_reason": request.reason.strip(),
            },
            "lines": preview["preview"]["lines"],
        }
        return self._commit_record(
            action="CANCEL_CYCLE_COUNT",
            record=record,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["cycle_count"]["status"],
            confirmed=confirmed,
            preview=preview,
            operation="canceled",
            current_detail=current,
            timestamp=timestamp,
        )

    def preview_post_adjustments(
        self,
        cycle_count_id: str,
        request: CycleCountActionRequest,
    ) -> dict[str, Any]:
        detail = self.get_cycle_count_detail(cycle_count_id)
        record = self._action_record(detail, status_after="Posted")
        return self._preview(
            action="POST_CYCLE_COUNT_ADJUSTMENTS",
            record=record,
            status_before=detail["cycle_count"]["status"],
            request_summary={"cycle_count_id": cycle_count_id, **request.model_dump()},
            validation_errors=self._validate_post_adjustments(record, detail["cycle_count"]),
        )

    def commit_post_adjustments(
        self,
        cycle_count_id: str,
        request: CycleCountActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(
            confirmation_header,
            action="POST_CYCLE_COUNT_ADJUSTMENTS",
        )
        preview = self.preview_post_adjustments(cycle_count_id, request)
        self._raise_for_invalid_preview(preview)
        current = self.get_cycle_count_detail(cycle_count_id)
        timestamp = normalize_timestamp()
        record = {
            "header": {
                **preview["preview"]["cycle_count"],
                "posted_at": timestamp,
                "posted_by": request.actor or DEFAULT_ACTOR,
            },
            "lines": preview["preview"]["lines"],
        }
        adjustment_id = ""
        if self._variance_lines(record["lines"]):
            adjustment_id, adjustment_line_ids = self._create_posted_adjustment(record, request.actor or DEFAULT_ACTOR)
            record = {
                "header": {
                    **record["header"],
                    "adjustment_transaction_id": adjustment_id,
                },
                "lines": [
                    {
                        **line,
                        "adjustment_transaction_line_id": adjustment_line_ids.get(
                            line["cycle_count_line_id"],
                            line["adjustment_transaction_line_id"],
                        ),
                    }
                    for line in record["lines"]
                ],
            }
        return self._commit_record(
            action="POST_CYCLE_COUNT_ADJUSTMENTS",
            record=record,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["cycle_count"]["status"],
            confirmed=confirmed,
            preview=preview,
            operation="posted",
            current_detail=current,
            timestamp=timestamp,
            adjustment_transaction_id=adjustment_id,
        )

    def cycle_count_variance_history(
        self,
        *,
        item_id_or_number: str = "",
        warehouse_id_or_code: str = "",
    ) -> list[dict[str, Any]]:
        item = self._find_item(item_id_or_number) if item_id_or_number else None
        warehouse = self._find_warehouse(warehouse_id_or_code) if warehouse_id_or_code else None
        headers = {header["cycle_count_id"]: header for header in self._read_headers_without_mutation()}
        history = []
        for line in self._read_lines_without_mutation():
            if item and line["item_id"] != item["item_id"]:
                continue
            if warehouse and line["warehouse_id"] != warehouse["warehouse_id"]:
                continue
            variance = self._parse_decimal(line["variance_quantity"])
            if variance is None or variance == ZERO_QUANTITY:
                continue
            header = headers.get(line["cycle_count_id"])
            if header:
                history.append({"cycle_count": header, "line": line})
        return sorted(
            history,
            key=lambda row: (
                row["cycle_count"]["count_date"],
                row["cycle_count"]["count_number"],
                int(row["line"]["line_number"] or 0),
            ),
        )

    def open_cycle_count_summary(self) -> list[dict[str, Any]]:
        return [
            {
                "cycle_count_id": header["cycle_count_id"],
                "count_number": header["count_number"],
                "warehouse_id": header["warehouse_id"],
                "warehouse_code": header["warehouse_code"],
                "status": header["status"],
                "total_line_count": header["total_line_count"],
                "total_variance_quantity": header["total_variance_quantity"],
                "total_variance_value": header["total_variance_value"],
            }
            for header in self.list_cycle_counts()
            if header["status"] in {"Draft", "Counting", "Pending Review", "Approved", "Rejected"}
        ]

    def posted_adjustment_linkage_summary(self) -> list[dict[str, Any]]:
        return [
            {
                "cycle_count_id": header["cycle_count_id"],
                "count_number": header["count_number"],
                "adjustment_transaction_id": header["adjustment_transaction_id"],
                "posted_at": header["posted_at"],
                "posted_by": header["posted_by"],
            }
            for header in self.list_cycle_counts()
            if header["status"] == "Posted" and header["adjustment_transaction_id"]
        ]

    def _commit_record(
        self,
        *,
        action: str,
        record: dict[str, Any],
        actor: str,
        status_before: str,
        confirmed: bool,
        preview: dict[str, Any],
        operation: str,
        current_detail: dict[str, Any] | None = None,
        timestamp: str | None = None,
        adjustment_transaction_id: str = "",
    ) -> dict[str, Any]:
        timestamp = timestamp or normalize_timestamp()
        header = record["header"]
        lines = record["lines"]
        context = self._context(action, header["cycle_count_id"])
        result_summary = self._result_summary(header, lines, operation, adjustment_transaction_id)
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=status_before,
            status_after=header["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        persisted_record = self._persist_record(
            {"header": header, "lines": lines},
            actor=actor,
            audit_event=audit_event,
            timestamp=timestamp,
            current_detail=current_detail,
        )
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "cycle_count": self._from_header_csv(self._to_header_csv(persisted_record["header"])),
                "lines": [self._from_line_csv(self._to_line_csv(line)) for line in persisted_record["lines"]],
                **result_summary,
            },
        )

    def _persist_record(
        self,
        record: dict[str, Any],
        *,
        actor: str,
        audit_event: dict[str, Any],
        timestamp: str,
        current_detail: dict[str, Any] | None,
    ) -> dict[str, Any]:
        headers = self._read_headers_with_file()
        all_lines = self._read_lines_with_file()
        current_header = current_detail["cycle_count"] if current_detail else {}
        old_lines_by_id = {
            line["cycle_count_line_id"]: line
            for line in (current_detail["lines"] if current_detail else [])
        }
        header = {
            **record["header"],
            "created_at": current_header.get("created_at", timestamp),
            "created_by": current_header.get("created_by", actor),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": WORKFLOW_NAME,
            "source_operation_id": audit_event["operation_id"],
        }
        lines = []
        for line in record["lines"]:
            old_line = old_lines_by_id.get(line["cycle_count_line_id"], {})
            lines.append(
                {
                    **line,
                    "created_at": old_line.get("created_at", timestamp),
                    "created_by": old_line.get("created_by", actor),
                    "updated_at": timestamp,
                    "updated_by": actor,
                    "source_workflow": WORKFLOW_NAME,
                    "source_operation_id": audit_event["operation_id"],
                }
            )
        if current_detail:
            self._write_headers(
                [
                    header if existing["cycle_count_id"] == header["cycle_count_id"] else existing
                    for existing in headers
                ]
            )
            self._write_lines(
                [
                    line
                    for line in all_lines
                    if line["cycle_count_id"] != header["cycle_count_id"]
                ]
                + lines
            )
        else:
            self._write_headers([*headers, header])
            self._write_lines([*all_lines, *lines])
        return {"header": header, "lines": lines}

    def _new_record(self, request: CycleCountCreateRequest) -> dict[str, Any]:
        count_number = request.count_number.strip()
        cycle_count_id = self._cycle_count_id(count_number)
        warehouse = self._find_warehouse(request.warehouse_id or request.warehouse_code)
        lines = self._line_records(
            cycle_count_id=cycle_count_id,
            warehouse=warehouse,
            warehouse_id=request.warehouse_id.strip(),
            warehouse_code=request.warehouse_code.strip(),
            line_requests=request.lines,
        )
        header = {
            "cycle_count_id": cycle_count_id,
            "count_number": count_number,
            "count_type": request.count_type.strip() or "Cycle",
            "warehouse_id": warehouse["warehouse_id"] if warehouse else request.warehouse_id.strip(),
            "warehouse_code": warehouse["warehouse_code"] if warehouse else request.warehouse_code.strip(),
            "count_date": request.count_date.strip(),
            "status": "Draft",
            "variance_threshold_quantity": self._normalize_quantity(request.variance_threshold_quantity),
            "variance_threshold_value": self._normalize_money(request.variance_threshold_value),
            "adjustment_transaction_id": "",
            "notes": request.notes.strip(),
            "started_at": "",
            "started_by": "",
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "rejection_reason": "",
            "posted_at": "",
            "posted_by": "",
            "canceled_at": "",
            "canceled_by": "",
            "cancel_reason": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": WORKFLOW_NAME,
            "source_operation_id": "",
            "_warehouse_exists": warehouse is not None,
            "_threshold_quantity_valid": self._parse_decimal(request.variance_threshold_quantity) is not None,
            "_threshold_value_valid": self._parse_money(request.variance_threshold_value) is not None,
        }
        header.update(self._totals(lines))
        return {"header": header, "lines": lines}

    def _updated_record(
        self,
        current: dict[str, Any],
        request: CycleCountUpdateRequest,
    ) -> dict[str, Any]:
        warehouse = self._find_warehouse(request.warehouse_id or request.warehouse_code)
        lines = self._line_records(
            cycle_count_id=current["cycle_count_id"],
            warehouse=warehouse,
            warehouse_id=request.warehouse_id.strip(),
            warehouse_code=request.warehouse_code.strip(),
            line_requests=request.lines,
        )
        header = {
            **current,
            "count_type": request.count_type.strip() or "Cycle",
            "warehouse_id": warehouse["warehouse_id"] if warehouse else request.warehouse_id.strip(),
            "warehouse_code": warehouse["warehouse_code"] if warehouse else request.warehouse_code.strip(),
            "count_date": request.count_date.strip(),
            "variance_threshold_quantity": self._normalize_quantity(request.variance_threshold_quantity),
            "variance_threshold_value": self._normalize_money(request.variance_threshold_value),
            "notes": request.notes.strip(),
            "_warehouse_exists": warehouse is not None,
            "_threshold_quantity_valid": self._parse_decimal(request.variance_threshold_quantity) is not None,
            "_threshold_value_valid": self._parse_money(request.variance_threshold_value) is not None,
        }
        header.update(self._totals(lines))
        return {"header": header, "lines": lines}

    def _action_record(
        self,
        detail: dict[str, Any],
        *,
        status_after: str,
        refresh_system_quantities: bool = False,
    ) -> dict[str, Any]:
        header = {**detail["cycle_count"], "status": status_after}
        lines = detail["lines"]
        if refresh_system_quantities:
            warehouse = self._find_warehouse(header["warehouse_id"] or header["warehouse_code"])
            lines = self._refresh_lines_from_stock(lines, warehouse)
        header.update(self._totals(lines))
        return {"header": header, "lines": lines}

    def _results_record(
        self,
        detail: dict[str, Any],
        request: CycleCountResultsRequest,
    ) -> dict[str, Any]:
        result_requests = self._results_by_key(request.lines)
        lines = []
        for current_line in detail["lines"]:
            result = (
                result_requests.get(current_line["cycle_count_line_id"])
                or result_requests.get(current_line["item_id"])
                or result_requests.get(current_line["item_number"].lower())
            )
            if result:
                counted_quantity = result.counted_quantity.strip()
                variance_reason_code = result.variance_reason_code.strip()
                memo = result.memo.strip()
            else:
                counted_quantity = current_line["counted_quantity"]
                variance_reason_code = current_line["variance_reason_code"]
                memo = current_line["memo"]
            lines.append(
                self._variance_line(
                    {
                        **current_line,
                        "counted_quantity": counted_quantity,
                        "variance_reason_code": variance_reason_code,
                        "memo": memo,
                    }
                )
            )
        header = {**detail["cycle_count"], "status": "Counting"}
        header.update(self._totals(lines))
        return {"header": header, "lines": lines}

    def _line_records(
        self,
        *,
        cycle_count_id: str,
        warehouse: dict[str, Any] | None,
        warehouse_id: str,
        warehouse_code: str,
        line_requests: list[CycleCountLineRequest],
    ) -> list[dict[str, Any]]:
        lines = []
        for index, line_request in enumerate(line_requests, start=1):
            item = self._find_item(line_request.item_id or line_request.item_number)
            system_quantity = self._system_quantity(item, warehouse)
            unit_cost = self._standard_cost(item)
            line = {
                "cycle_count_line_id": f"{cycle_count_id}-L{index:03d}",
                "cycle_count_id": cycle_count_id,
                "line_number": str(index),
                "item_id": item["item_id"] if item else line_request.item_id.strip(),
                "item_number": item["item_number"] if item else line_request.item_number.strip(),
                "item_name": item["item_name"] if item else "",
                "warehouse_id": warehouse["warehouse_id"] if warehouse else warehouse_id,
                "warehouse_code": warehouse["warehouse_code"] if warehouse else warehouse_code,
                "system_quantity": self._format_quantity(system_quantity),
                "counted_quantity": line_request.counted_quantity.strip(),
                "variance_quantity": "",
                "unit_cost": self._format_money(unit_cost),
                "variance_value": "",
                "variance_reason_code": line_request.variance_reason_code.strip(),
                "memo": line_request.memo.strip(),
                "adjustment_transaction_line_id": "",
                "created_at": "",
                "created_by": "",
                "updated_at": "",
                "updated_by": "",
                "source_workflow": WORKFLOW_NAME,
                "source_operation_id": "",
                "_item_exists": item is not None,
                "_counted_quantity_valid": (
                    line_request.counted_quantity.strip() == ""
                    or self._parse_decimal(line_request.counted_quantity) is not None
                ),
            }
            lines.append(self._variance_line(line))
        return lines

    def _refresh_lines_from_stock(
        self,
        lines: list[dict[str, Any]],
        warehouse: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        refreshed = []
        for line in lines:
            item = self._find_item(line["item_id"] or line["item_number"])
            refreshed.append(
                self._variance_line(
                    {
                        **line,
                        "item_id": item["item_id"] if item else line["item_id"],
                        "item_number": item["item_number"] if item else line["item_number"],
                        "item_name": item["item_name"] if item else line["item_name"],
                        "warehouse_id": warehouse["warehouse_id"] if warehouse else line["warehouse_id"],
                        "warehouse_code": warehouse["warehouse_code"] if warehouse else line["warehouse_code"],
                        "system_quantity": self._format_quantity(self._system_quantity(item, warehouse)),
                        "unit_cost": self._format_money(self._standard_cost(item)),
                    }
                )
            )
        return refreshed

    def _variance_line(self, line: dict[str, Any]) -> dict[str, Any]:
        counted = self._parse_decimal(line["counted_quantity"])
        system_quantity = self._parse_decimal(line["system_quantity"]) or ZERO_QUANTITY
        unit_cost = self._parse_money(line["unit_cost"]) or ZERO_MONEY
        if line["counted_quantity"] == "" or counted is None:
            return {
                **line,
                "variance_quantity": "",
                "variance_value": "",
                "_counted_quantity_valid": line["counted_quantity"] == "" or counted is not None,
            }
        variance = counted - system_quantity
        return {
            **line,
            "counted_quantity": self._format_quantity(counted),
            "variance_quantity": self._format_quantity(variance),
            "variance_value": self._format_money(variance * unit_cost),
            "_counted_quantity_valid": True,
        }

    def _validate_create(
        self,
        record: dict[str, Any],
        headers: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_count(record)
        count_number = record["header"]["count_number"]
        if count_number and self._find_by_number(headers, count_number):
            errors.append(
                validation_error(
                    field="count_number",
                    code="duplicate",
                    message="Count number must be unique.",
                    value=count_number,
                )
            )
        return errors

    def _validate_update(
        self,
        record: dict[str, Any],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = []
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_cycle_count",
                    message="Only Draft cycle counts may be edited.",
                    value=current["status"],
                )
            )
        errors.extend(self._validate_count(record))
        return errors

    def _validate_start(self, record: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
        errors = self._validate_transition(current["status"], "Counting", field="status")
        errors.extend(self._validate_count(record))
        return errors

    def _validate_results(self, record: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        if current["status"] != "Counting":
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message="Only Counting cycle counts may accept count results.",
                    value=current["status"],
                )
            )
        errors.extend(self._validate_count(record))
        return errors

    def _validate_submit(self, record: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
        errors = self._validate_transition(current["status"], "Pending Review", field="status")
        errors.extend(self._validate_count(record, require_counted=True))
        return errors

    def _validate_approve(self, record: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
        errors = self._validate_transition(current["status"], "Approved", field="status")
        errors.extend(self._validate_count(record, require_counted=True))
        return errors

    def _validate_reject(
        self,
        record: dict[str, Any],
        current: dict[str, Any],
        request: CycleCountActionRequest,
    ) -> list[dict[str, Any]]:
        errors = self._validate_transition(current["status"], "Rejected", field="status")
        if not request.reason.strip():
            errors.append(
                validation_error(
                    field="reason",
                    code="required",
                    message="Rejection reason is required.",
                )
            )
        errors.extend(
            self.config_resolver_service.validate_active_reason_code(
                request.reason,
                module="Inventory",
                workflow=WORKFLOW_NAME,
                reason_type="Reject",
                field="reason",
            )
        )
        errors.extend(self._validate_count(record, require_counted=True))
        return errors

    def _validate_cancel(self, record: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
        errors = self._validate_transition(current["status"], "Canceled", field="status")
        if record.get("cancel_reason"):
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    record["cancel_reason"],
                    module="Inventory",
                    workflow=WORKFLOW_NAME,
                    reason_type="Cancel",
                    field="reason",
                )
            )
        errors.extend(self._validate_count(record))
        return errors

    def _validate_post_adjustments(self, record: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
        errors = self._validate_transition(current["status"], "Posted", field="status")
        errors.extend(self._validate_count(record, require_counted=True))
        if errors:
            return errors
        adjustment_request = self._adjustment_request(record, actor=DEFAULT_ACTOR)
        if adjustment_request.lines:
            preview = self.inventory_transactions_service.preview_create(adjustment_request)
            if not preview["validation"]["valid"]:
                errors.extend(preview["validation"]["errors"])
        return errors

    def _validate_count(self, record: dict[str, Any], *, require_counted: bool = False) -> list[dict[str, Any]]:
        header = record["header"]
        lines = record["lines"]
        errors = []
        for field in ["count_number", "count_type", "count_date"]:
            if not str(header.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        if not header.get("warehouse_id") and not header.get("warehouse_code"):
            errors.append(
                validation_error(
                    field="warehouse_id",
                    code="required",
                    message="Warehouse ID or warehouse code is required.",
                )
            )
        elif not header.get("_warehouse_exists", self._find_warehouse(header["warehouse_id"] or header["warehouse_code"]) is not None):
            errors.append(
                validation_error(
                    field="warehouse_id",
                    code="warehouse_not_found",
                    message="Cycle count warehouse must exist.",
                    value=header.get("warehouse_id") or header.get("warehouse_code"),
                )
            )
        elif not self.warehouses_service.is_warehouse_transaction_eligible(header["warehouse_id"]):
            errors.append(
                validation_error(
                    field="warehouse_id",
                    code="warehouse_not_transaction_eligible",
                    message="Only Active warehouses may be counted.",
                    value=header["warehouse_id"],
                )
            )
        if header.get("count_type") not in COUNT_TYPES:
            errors.append(
                validation_error(
                    field="count_type",
                    code="unsupported_count_type",
                    message="Count type must be Cycle, Full, Spot, or ABC.",
                    value=header.get("count_type", ""),
                )
            )
        if header.get("status") not in COUNT_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Counting, Pending Review, Approved, Posted, Rejected, or Canceled.",
                    value=header.get("status", ""),
                )
            )
        if self._parse_date(header.get("count_date", "")) is None:
            errors.append(
                validation_error(
                    field="count_date",
                    code="invalid_date",
                    message="Count date must be ISO date formatted.",
                    value=header.get("count_date", ""),
                )
            )
        if not header.get("_threshold_quantity_valid", True):
            errors.append(
                validation_error(
                    field="variance_threshold_quantity",
                    code="invalid_quantity",
                    message="Variance threshold quantity must be numeric.",
                    value=header.get("variance_threshold_quantity", ""),
                )
            )
        if not header.get("_threshold_value_valid", True):
            errors.append(
                validation_error(
                    field="variance_threshold_value",
                    code="invalid_amount",
                    message="Variance threshold value must be numeric.",
                    value=header.get("variance_threshold_value", ""),
                )
            )
        if self._parse_decimal(header.get("variance_threshold_quantity", "")) is not None:
            threshold_quantity = self._parse_decimal(header["variance_threshold_quantity"]) or ZERO_QUANTITY
            if threshold_quantity < ZERO_QUANTITY:
                errors.append(
                    validation_error(
                        field="variance_threshold_quantity",
                        code="quantity_negative",
                        message="Variance threshold quantity cannot be negative.",
                        value=header["variance_threshold_quantity"],
                    )
                )
        if self._parse_money(header.get("variance_threshold_value", "")) is not None:
            threshold_value = self._parse_money(header["variance_threshold_value"]) or ZERO_MONEY
            if threshold_value < ZERO_MONEY:
                errors.append(
                    validation_error(
                        field="variance_threshold_value",
                        code="amount_negative",
                        message="Variance threshold value cannot be negative.",
                        value=header["variance_threshold_value"],
                    )
                )
        if not lines:
            errors.append(
                validation_error(
                    field="lines",
                    code="required",
                    message="At least one cycle count line is required.",
                )
            )
        seen_lines: set[tuple[str, str]] = set()
        for line in lines:
            errors.extend(self._validate_line(line, require_counted=require_counted, seen_lines=seen_lines))
        return errors

    def _validate_line(
        self,
        line: dict[str, Any],
        *,
        require_counted: bool,
        seen_lines: set[tuple[str, str]],
    ) -> list[dict[str, Any]]:
        errors = []
        line_prefix = f"lines[{int(line['line_number']) - 1}]"
        if not line["item_id"] and not line["item_number"]:
            errors.append(
                validation_error(
                    field=f"{line_prefix}.item_id",
                    code="required",
                    message="Item ID or item number is required for each line.",
                )
            )
        elif not line.get("_item_exists", self._find_item(line["item_id"] or line["item_number"]) is not None):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.item_id",
                    code="item_not_found",
                    message="Cycle count item must exist.",
                    value=line["item_id"] or line["item_number"],
                )
            )
        elif not self.items_service.is_item_transaction_eligible(line["item_id"]):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.item_id",
                    code="item_not_transaction_eligible",
                    message="Only Active items may be counted.",
                    value=line["item_id"],
                )
            )
        elif not self.items_service.is_inventory_tracked_item(line["item_id"]):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.item_id",
                    code="non_inventory_tracked_item",
                    message="Cycle counts require inventory-tracked items.",
                    value=line["item_id"],
                )
            )
        line_key = (line["item_id"], line["warehouse_id"])
        if line_key in seen_lines:
            errors.append(
                validation_error(
                    field=f"{line_prefix}.item_id",
                    code="duplicate_item_line",
                    message="Duplicate item lines for the same warehouse are not supported in a cycle count.",
                    value=line["item_id"],
                )
            )
        seen_lines.add(line_key)
        counted = self._parse_decimal(line["counted_quantity"])
        system_quantity = self._parse_decimal(line["system_quantity"])
        unit_cost = self._parse_money(line["unit_cost"])
        variance = self._parse_decimal(line["variance_quantity"])
        variance_value = self._parse_money(line["variance_value"])
        if system_quantity is None:
            errors.append(
                validation_error(
                    field=f"{line_prefix}.system_quantity",
                    code="invalid_quantity",
                    message="System quantity must be numeric.",
                    value=line["system_quantity"],
                )
            )
        if unit_cost is None or unit_cost < ZERO_MONEY:
            errors.append(
                validation_error(
                    field=f"{line_prefix}.unit_cost",
                    code="invalid_amount",
                    message="Unit cost must be a non-negative amount.",
                    value=line["unit_cost"],
                )
            )
        if require_counted and line["counted_quantity"] == "":
            errors.append(
                validation_error(
                    field=f"{line_prefix}.counted_quantity",
                    code="required",
                    message="Counted quantity is required before submit.",
                )
            )
        if line["counted_quantity"] != "" and not line.get("_counted_quantity_valid", counted is not None):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.counted_quantity",
                    code="invalid_quantity",
                    message="Counted quantity must be numeric.",
                    value=line["counted_quantity"],
                )
            )
        elif counted is not None and counted < ZERO_QUANTITY:
            errors.append(
                validation_error(
                    field=f"{line_prefix}.counted_quantity",
                    code="quantity_negative",
                    message="Counted quantity cannot be negative.",
                    value=line["counted_quantity"],
                )
            )
        if counted is not None and system_quantity is not None and unit_cost is not None:
            expected_variance = counted - system_quantity
            expected_value = expected_variance * unit_cost
            if variance != expected_variance:
                errors.append(
                    validation_error(
                        field=f"{line_prefix}.variance_quantity",
                        code="variance_mismatch",
                        message="Variance quantity must equal counted quantity minus system quantity.",
                        value=line["variance_quantity"],
                    )
                )
            if variance_value != expected_value.quantize(Decimal("0.01")):
                errors.append(
                    validation_error(
                        field=f"{line_prefix}.variance_value",
                        code="variance_value_mismatch",
                        message="Variance value must equal variance quantity multiplied by unit cost.",
                        value=line["variance_value"],
                    )
                )
            if expected_variance != ZERO_QUANTITY and not line["variance_reason_code"]:
                errors.append(
                    validation_error(
                        field=f"{line_prefix}.variance_reason_code",
                        code="variance_reason_required",
                        message="Variance reason code is required when variance quantity is not zero.",
                    )
                )
            if expected_variance != ZERO_QUANTITY:
                errors.extend(
                    self.config_resolver_service.validate_active_reason_code(
                        line["variance_reason_code"],
                        module="Inventory",
                        workflow="Cycle Count Variances",
                        reason_type="Variance",
                        field=f"{line_prefix}.variance_reason_code",
                    )
                )
        return errors

    def _validate_transition(self, status_before: str, status_after: str, *, field: str) -> list[dict[str, Any]]:
        allowed = {
            "Draft": {"Counting", "Canceled"},
            "Counting": {"Pending Review", "Canceled"},
            "Pending Review": {"Approved", "Rejected"},
            "Rejected": {"Canceled"},
            "Approved": {"Posted"},
            "Posted": set(),
            "Canceled": set(),
        }
        if status_after not in allowed.get(status_before, set()):
            message = f"Cannot transition cycle count from {status_before} to {status_after}."
            if status_before == "Rejected" and status_after == "Counting":
                message = "Rejected cycle counts require a future explicit recount workflow before returning to Counting."
            if status_before in TERMINAL_STATUSES:
                message = f"{status_before} cycle counts are terminal."
            return [
                validation_error(
                    field=field,
                    code="invalid_transition",
                    message=message,
                    value=status_after,
                )
            ]
        return []

    def _create_posted_adjustment(
        self,
        record: dict[str, Any],
        actor: str,
    ) -> tuple[str, dict[str, str]]:
        adjustment_request = self._adjustment_request(record, actor=actor)
        create_response = self.inventory_transactions_service.commit_create(
            adjustment_request,
            confirmation_header="true",
        )
        adjustment_id = str(create_response["record_id"])
        self.inventory_transactions_service.commit_post(
            adjustment_id,
            InventoryTransactionActionRequest(actor=actor),
            confirmation_header="true",
        )
        detail = self.inventory_transactions_service.get_transaction_detail(adjustment_id)
        variance_lines = self._variance_lines(record["lines"])
        adjustment_line_ids = {}
        for cycle_line, adjustment_line in zip(variance_lines, detail["lines"], strict=False):
            adjustment_line_ids[cycle_line["cycle_count_line_id"]] = adjustment_line["inventory_transaction_line_id"]
        return adjustment_id, adjustment_line_ids

    def _adjustment_request(
        self,
        record: dict[str, Any],
        *,
        actor: str,
    ) -> InventoryTransactionCreateRequest:
        header = record["header"]
        lines = []
        for line in self._variance_lines(record["lines"]):
            variance = self._parse_decimal(line["variance_quantity"]) or ZERO_QUANTITY
            quantity = abs(variance)
            movement_direction = "Increase" if variance > ZERO_QUANTITY else "Decrease"
            lines.append(
                InventoryTransactionLineRequest(
                    item_id=line["item_id"],
                    source_warehouse_id=line["warehouse_id"] if movement_direction == "Decrease" else "",
                    destination_warehouse_id=line["warehouse_id"] if movement_direction == "Increase" else "",
                    quantity=self._format_quantity(quantity),
                    unit_cost=line["unit_cost"],
                    movement_direction=movement_direction,
                    memo=f"Cycle count {header['count_number']} variance: {line['variance_reason_code']}",
                )
            )
        return InventoryTransactionCreateRequest(
            transaction_number=f"CC-ADJ-{header['count_number']}",
            transaction_type="Adjustment",
            transaction_date=header["count_date"],
            source_document_type="Cycle Count",
            source_document_id=header["count_number"],
            reason_code="CYCLE_COUNT",
            memo=f"Cycle count adjustment for {header['count_number']}",
            lines=lines,
            actor=actor,
        )

    def _variance_lines(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            line
            for line in lines
            if (self._parse_decimal(line["variance_quantity"]) or ZERO_QUANTITY) != ZERO_QUANTITY
        ]

    def _adjustment_effect(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "item_id": line["item_id"],
                "item_number": line["item_number"],
                "warehouse_id": line["warehouse_id"],
                "warehouse_code": line["warehouse_code"],
                "quantity_delta": line["variance_quantity"],
                "variance_value": line["variance_value"],
                "movement_direction": (
                    "Increase"
                    if (self._parse_decimal(line["variance_quantity"]) or ZERO_QUANTITY) > ZERO_QUANTITY
                    else "Decrease"
                ),
            }
            for line in self._variance_lines(lines)
        ]

    def _preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        header = self._public_header(record["header"])
        lines = [self._public_line(line) for line in record["lines"]]
        adjustment_effect = self._adjustment_effect(lines)
        return build_preview_response(
            context=self._context(action, header["cycle_count_id"]),
            request_summary=request_summary,
            preview_payload={
                "cycle_count": header,
                "lines": lines,
                "status_before": status_before,
                "status_after": header["status"],
                "adjustment_effect": adjustment_effect,
            },
            impact_summary={
                "records_to_write": 1 + len(lines) if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "system_quantity_source": "posted_inventory_stock_balances",
                "adjustment_transaction": (
                    "will_create_on_post" if action == "POST_CYCLE_COUNT_ADJUSTMENTS" and adjustment_effect else "not_required"
                ),
            },
            validation_errors=validation_errors,
        )

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Inventory",
            workflow=WORKFLOW_NAME,
            action=action,
            record_type="cycle_count",
            record_id=record_id,
        )

    def _result_summary(
        self,
        header: dict[str, Any],
        lines: list[dict[str, Any]],
        operation: str,
        adjustment_transaction_id: str = "",
    ) -> dict[str, Any]:
        return {
            "count_number": header["count_number"],
            "warehouse_id": header["warehouse_id"],
            "warehouse_code": header["warehouse_code"],
            "operation": operation,
            "total_line_count": header["total_line_count"],
            "total_variance_quantity": header["total_variance_quantity"],
            "total_variance_value": header["total_variance_value"],
            "adjustment_transaction_id": adjustment_transaction_id or header["adjustment_transaction_id"],
            "affected_item_ids": sorted({line["item_id"] for line in lines if line["item_id"]}),
        }

    def _read_headers_without_mutation(self) -> list[dict[str, Any]]:
        if not self.cycle_counts_path.exists():
            return []
        return [self._from_header_csv(row) for row in read_erp_csv(self.cycle_counts_path)]

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.cycle_count_lines_path.exists():
            return []
        return [self._from_line_csv(row) for row in read_erp_csv(self.cycle_count_lines_path)]

    def _read_headers_with_file(self) -> list[dict[str, Any]]:
        self.ensure_cycle_count_files()
        return [self._from_header_csv(row) for row in read_erp_csv(self.cycle_counts_path)]

    def _read_lines_with_file(self) -> list[dict[str, Any]]:
        self.ensure_cycle_count_files()
        return [self._from_line_csv(row) for row in read_erp_csv(self.cycle_count_lines_path)]

    def _write_headers(self, headers: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.cycle_counts_path,
            [self._to_header_csv(header) for header in headers],
            CYCLE_COUNT_FIELDS,
        )

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.cycle_count_lines_path,
            [self._to_line_csv(line) for line in lines],
            CYCLE_COUNT_LINE_FIELDS,
        )

    def _find_item(self, item_id_or_number: str) -> dict[str, Any] | None:
        lookup = item_id_or_number.strip().lower()
        if not lookup:
            return None
        return next(
            (
                item
                for item in self.items_service.list_items()
                if item["item_id"].lower() == lookup or item["item_number"].lower() == lookup
            ),
            None,
        )

    def _find_warehouse(self, warehouse_id_or_code: str) -> dict[str, Any] | None:
        lookup = warehouse_id_or_code.strip().lower()
        if not lookup:
            return None
        return next(
            (
                warehouse
                for warehouse in self.warehouses_service.list_warehouses()
                if warehouse["warehouse_id"].lower() == lookup or warehouse["warehouse_code"].lower() == lookup
            ),
            None,
        )

    def _find_header(self, headers: list[dict[str, Any]], cycle_count_id: str) -> dict[str, Any] | None:
        return next((header for header in headers if header["cycle_count_id"] == cycle_count_id), None)

    def _find_by_number(self, headers: list[dict[str, Any]], count_number: str) -> dict[str, Any] | None:
        lookup = count_number.strip().lower()
        return next((header for header in headers if header["count_number"].lower() == lookup), None)

    def _results_by_key(
        self,
        results: list[CycleCountResultsLineRequest],
    ) -> dict[str, CycleCountResultsLineRequest]:
        mapped: dict[str, CycleCountResultsLineRequest] = {}
        for result in results:
            if result.cycle_count_line_id:
                mapped[result.cycle_count_line_id] = result
            if result.item_id:
                mapped[result.item_id] = result
            if result.item_number:
                mapped[result.item_number.lower()] = result
        return mapped

    def _system_quantity(
        self,
        item: dict[str, Any] | None,
        warehouse: dict[str, Any] | None,
    ) -> Decimal:
        if not item or not warehouse:
            return ZERO_QUANTITY
        balance = self.inventory_transactions_service.current_stock_balance(
            item_id_or_number=item["item_id"],
            warehouse_id_or_code=warehouse["warehouse_id"],
        )
        if not balance:
            return ZERO_QUANTITY
        return self._parse_decimal(balance["quantity_on_hand"]) or ZERO_QUANTITY

    def _standard_cost(self, item: dict[str, Any] | None) -> Decimal:
        if not item:
            return ZERO_MONEY
        return self._parse_money(self.items_service.standard_cost_for_item(item["item_id"]) or "0") or ZERO_MONEY

    def _totals(self, lines: list[dict[str, Any]]) -> dict[str, str]:
        system_quantity = sum(
            (self._parse_decimal(line["system_quantity"]) or ZERO_QUANTITY for line in lines),
            ZERO_QUANTITY,
        )
        counted_quantities = [self._parse_decimal(line["counted_quantity"]) for line in lines if line["counted_quantity"] != ""]
        counted_quantity = sum((quantity or ZERO_QUANTITY for quantity in counted_quantities), ZERO_QUANTITY)
        variance_quantity = sum(
            (self._parse_decimal(line["variance_quantity"]) or ZERO_QUANTITY for line in lines),
            ZERO_QUANTITY,
        )
        variance_value = sum(
            (self._parse_money(line["variance_value"]) or ZERO_MONEY for line in lines),
            ZERO_MONEY,
        )
        return {
            "total_line_count": str(len(lines)),
            "total_system_quantity": self._format_quantity(system_quantity),
            "total_counted_quantity": self._format_quantity(counted_quantity) if counted_quantities else "",
            "total_variance_quantity": self._format_quantity(variance_quantity),
            "total_variance_value": self._format_money(variance_value),
        }

    def _cycle_count_id(self, count_number: str) -> str:
        safe_number = "".join(ch if ch.isalnum() else "-" for ch in count_number.upper()).strip("-")
        return f"CYCLE-COUNT-{safe_number or 'COUNT'}"

    def _parse_decimal(self, value: str | Decimal | int | float | None) -> Decimal | None:
        try:
            if value is None or str(value).strip() == "":
                return None
            return Decimal(str(value).strip())
        except (InvalidOperation, ValueError):
            return None

    def _parse_money(self, value: str | Decimal | int | float | None) -> Decimal | None:
        parsed = self._parse_decimal(value)
        if parsed is None:
            return None
        return parsed.quantize(Decimal("0.01"))

    def _parse_date(self, value: str) -> date | None:
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None

    def _normalize_quantity(self, value: str | Decimal | int | float | None) -> str:
        parsed = self._parse_decimal(value)
        if parsed is None:
            return str(value or "").strip()
        return self._format_quantity(parsed)

    def _normalize_money(self, value: str | Decimal | int | float | None) -> str:
        parsed = self._parse_money(value)
        if parsed is None:
            return str(value or "").strip()
        return self._format_money(parsed)

    def _format_quantity(self, value: Decimal) -> str:
        if value == ZERO_QUANTITY:
            return "0"
        return format(value.normalize(), "f")

    def _format_money(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.01")), "f")

    def _public_header(self, header: dict[str, Any]) -> dict[str, Any]:
        return {field: header.get(field, "") for field in CYCLE_COUNT_FIELDS}

    def _public_line(self, line: dict[str, Any]) -> dict[str, Any]:
        return {field: line.get(field, "") for field in CYCLE_COUNT_LINE_FIELDS}

    def _from_header_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in CYCLE_COUNT_FIELDS}

    def _from_line_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in CYCLE_COUNT_LINE_FIELDS}

    def _to_header_csv(self, header: dict[str, Any]) -> dict[str, str]:
        return {field: str(header.get(field, "")) for field in CYCLE_COUNT_FIELDS}

    def _to_line_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in CYCLE_COUNT_LINE_FIELDS}
