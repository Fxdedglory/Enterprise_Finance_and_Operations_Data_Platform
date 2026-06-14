"""Inventory transaction workflow service."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_inventory import InventoryItemsService, WarehousesService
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

TRANSACTION_HEADER_FIELDS = [
    "inventory_transaction_id",
    "transaction_number",
    "transaction_type",
    "transaction_date",
    "source_document_type",
    "source_document_id",
    "status",
    "reason_code",
    "memo",
    "total_quantity",
    "total_cost",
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

TRANSACTION_LINE_FIELDS = [
    "inventory_transaction_line_id",
    "inventory_transaction_id",
    "line_number",
    "item_id",
    "item_number",
    "source_warehouse_id",
    "source_warehouse_code",
    "destination_warehouse_id",
    "destination_warehouse_code",
    "quantity",
    "unit_cost",
    "total_cost",
    "movement_direction",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

TRANSACTION_TYPES = {"Receipt", "Issue", "Transfer", "Adjustment"}
TRANSACTION_STATUSES = {"Draft", "Posted", "Voided"}
ADJUSTMENT_DIRECTIONS = {"Increase", "Decrease"}
DEFAULT_ACTOR = "erp.user@example.com"
WORKFLOW_NAME = "Inventory Transactions"
ZERO_QUANTITY = Decimal("0")
ZERO_MONEY = Decimal("0.00")


class InventoryTransactionLineRequest(BaseModel):
    item_id: str = ""
    item_number: str = ""
    source_warehouse_id: str = ""
    source_warehouse_code: str = ""
    destination_warehouse_id: str = ""
    destination_warehouse_code: str = ""
    quantity: str = "0"
    unit_cost: str = ""
    total_cost: str = ""
    movement_direction: str = ""
    memo: str = ""


class InventoryTransactionCreateRequest(BaseModel):
    transaction_number: str = ""
    transaction_type: str = "Receipt"
    transaction_date: str = Field(default_factory=lambda: date.today().isoformat())
    source_document_type: str = "Manual"
    source_document_id: str = ""
    reason_code: str = ""
    memo: str = ""
    lines: list[InventoryTransactionLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class InventoryTransactionUpdateRequest(BaseModel):
    transaction_type: str = "Receipt"
    transaction_date: str = Field(default_factory=lambda: date.today().isoformat())
    source_document_type: str = "Manual"
    source_document_id: str = ""
    reason_code: str = ""
    memo: str = ""
    lines: list[InventoryTransactionLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class InventoryTransactionActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    void_reason: str = ""


class InventoryTransactionsService:
    def __init__(
        self,
        *,
        transactions_path: Path = ERP_DATA_ROOT / "inventory_transactions.csv",
        transaction_lines_path: Path = ERP_DATA_ROOT / "inventory_transaction_lines.csv",
        items_service: InventoryItemsService | None = None,
        warehouses_service: WarehousesService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.transactions_path = transactions_path
        self.transaction_lines_path = transaction_lines_path
        self.items_service = items_service or InventoryItemsService(
            workflow_operations_path=workflow_operations_path
        )
        self.warehouses_service = warehouses_service or WarehousesService(
            workflow_operations_path=workflow_operations_path
        )
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=transactions_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_transaction_files(self) -> None:
        if not self.transactions_path.exists():
            write_erp_csv(self.transactions_path, [], TRANSACTION_HEADER_FIELDS)
        if not self.transaction_lines_path.exists():
            write_erp_csv(self.transaction_lines_path, [], TRANSACTION_LINE_FIELDS)

    def list_transactions(self) -> list[dict[str, Any]]:
        self.ensure_transaction_files()
        headers = [self._from_header_csv(row) for row in read_erp_csv(self.transactions_path)]
        lines = [self._from_line_csv(row) for row in read_erp_csv(self.transaction_lines_path)]
        line_counts = self._line_counts(lines)
        return [
            {
                **header,
                "line_count": line_counts.get(header["inventory_transaction_id"], 0),
            }
            for header in headers
        ]

    def get_transaction_detail(self, inventory_transaction_id: str) -> dict[str, Any]:
        headers = self._read_headers_without_mutation()
        header = self._find_header(headers, inventory_transaction_id)
        if not header:
            raise HTTPException(status_code=404, detail=f"Inventory transaction not found: {inventory_transaction_id}")
        lines = [
            line
            for line in self._read_lines_without_mutation()
            if line["inventory_transaction_id"] == inventory_transaction_id
        ]
        return {"transaction": header, "lines": sorted(lines, key=lambda line: int(line["line_number"] or 0))}

    def preview_create(self, request: InventoryTransactionCreateRequest) -> dict[str, Any]:
        headers = self._read_headers_without_mutation()
        record = self._new_record(request)
        return self._preview(
            action="CREATE_INVENTORY_TRANSACTION",
            record=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_create(record, headers),
        )

    def commit_create(
        self,
        request: InventoryTransactionCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(
            confirmation_header,
            action="CREATE_INVENTORY_TRANSACTION",
        )
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        headers = self.list_transactions()
        lines = self._read_lines_with_file()
        timestamp = normalize_timestamp()
        transaction = preview["preview"]["transaction"]
        transaction_lines = preview["preview"]["lines"]
        context = self._context("CREATE_INVENTORY_TRANSACTION", transaction["inventory_transaction_id"])
        result_summary = self._result_summary(transaction, transaction_lines, "created")
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=transaction["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        header_record = {
            **transaction,
            "created_at": timestamp,
            "created_by": request.actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": WORKFLOW_NAME,
            "source_operation_id": audit_event["operation_id"],
        }
        line_records = [
            {
                **line,
                "created_at": timestamp,
                "created_by": request.actor or DEFAULT_ACTOR,
                "updated_at": timestamp,
                "updated_by": request.actor or DEFAULT_ACTOR,
                "source_workflow": WORKFLOW_NAME,
                "source_operation_id": audit_event["operation_id"],
            }
            for line in transaction_lines
        ]
        self._write_headers([*headers, header_record])
        self._write_lines([*lines, *line_records])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "transaction": self._from_header_csv(self._to_header_csv(header_record)),
                "lines": [self._from_line_csv(self._to_line_csv(line)) for line in line_records],
                **result_summary,
            },
        )

    def preview_update(
        self,
        inventory_transaction_id: str,
        request: InventoryTransactionUpdateRequest,
    ) -> dict[str, Any]:
        headers = self._read_headers_without_mutation()
        current = self._find_header(headers, inventory_transaction_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Inventory transaction not found: {inventory_transaction_id}")
        record = self._updated_record(current, request)
        errors = self._validate_update(record, current)
        return self._preview(
            action="UPDATE_INVENTORY_TRANSACTION",
            record=record,
            status_before=current["status"],
            request_summary={"inventory_transaction_id": inventory_transaction_id, **request.model_dump()},
            validation_errors=errors,
        )

    def commit_update(
        self,
        inventory_transaction_id: str,
        request: InventoryTransactionUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(
            confirmation_header,
            action="UPDATE_INVENTORY_TRANSACTION",
        )
        preview = self.preview_update(inventory_transaction_id, request)
        self._raise_for_invalid_preview(preview)

        headers = self.list_transactions()
        current = self._find_header(headers, inventory_transaction_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Inventory transaction not found: {inventory_transaction_id}")
        all_lines = self._read_lines_with_file()
        timestamp = normalize_timestamp()
        transaction = preview["preview"]["transaction"]
        transaction_lines = preview["preview"]["lines"]
        context = self._context("UPDATE_INVENTORY_TRANSACTION", inventory_transaction_id)
        result_summary = self._result_summary(transaction, transaction_lines, "updated")
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=transaction["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        updated_header = {
            **transaction,
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": WORKFLOW_NAME,
            "source_operation_id": audit_event["operation_id"],
        }
        updated_lines = [
            {
                **line,
                "created_at": current["created_at"],
                "created_by": current["created_by"],
                "updated_at": timestamp,
                "updated_by": request.actor or DEFAULT_ACTOR,
                "source_workflow": WORKFLOW_NAME,
                "source_operation_id": audit_event["operation_id"],
            }
            for line in transaction_lines
        ]
        self._replace_header(headers, inventory_transaction_id, updated_header)
        self._write_lines(
            [
                line
                for line in all_lines
                if line["inventory_transaction_id"] != inventory_transaction_id
            ]
            + updated_lines
        )
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "transaction": self._from_header_csv(self._to_header_csv(updated_header)),
                "lines": [self._from_line_csv(self._to_line_csv(line)) for line in updated_lines],
                **result_summary,
            },
        )

    def preview_post(
        self,
        inventory_transaction_id: str,
        request: InventoryTransactionActionRequest,
    ) -> dict[str, Any]:
        detail = self.get_transaction_detail(inventory_transaction_id)
        record = {
            "header": {**detail["transaction"], "status": "Posted"},
            "lines": detail["lines"],
        }
        return self._preview(
            action="POST_INVENTORY_TRANSACTION",
            record=record,
            status_before=detail["transaction"]["status"],
            request_summary={"inventory_transaction_id": inventory_transaction_id, **request.model_dump()},
            validation_errors=self._validate_post(detail["transaction"], detail["lines"]),
        )

    def commit_post(
        self,
        inventory_transaction_id: str,
        request: InventoryTransactionActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(
            confirmation_header,
            action="POST_INVENTORY_TRANSACTION",
        )
        preview = self.preview_post(inventory_transaction_id, request)
        self._raise_for_invalid_preview(preview)

        headers = self.list_transactions()
        current = self._find_header(headers, inventory_transaction_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Inventory transaction not found: {inventory_transaction_id}")
        timestamp = normalize_timestamp()
        transaction = {
            **current,
            "status": "Posted",
            "posted_at": timestamp,
            "posted_by": request.actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": WORKFLOW_NAME,
        }
        transaction_lines = [
            line
            for line in self._read_lines_without_mutation()
            if line["inventory_transaction_id"] == inventory_transaction_id
        ]
        context = self._context("POST_INVENTORY_TRANSACTION", inventory_transaction_id)
        result_summary = self._result_summary(transaction, transaction_lines, "posted")
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after="Posted",
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        transaction["source_operation_id"] = audit_event["operation_id"]
        self._replace_header(headers, inventory_transaction_id, transaction)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "transaction": self._from_header_csv(self._to_header_csv(transaction)),
                "stock_balances": self.current_stock_balances(),
                **result_summary,
            },
        )

    def preview_void(
        self,
        inventory_transaction_id: str,
        request: InventoryTransactionActionRequest,
    ) -> dict[str, Any]:
        detail = self.get_transaction_detail(inventory_transaction_id)
        record = {
            "header": {**detail["transaction"], "status": "Voided", "void_reason": request.void_reason.strip()},
            "lines": detail["lines"],
        }
        return self._preview(
            action="VOID_INVENTORY_TRANSACTION",
            record=record,
            status_before=detail["transaction"]["status"],
            request_summary={"inventory_transaction_id": inventory_transaction_id, **request.model_dump()},
            validation_errors=self._validate_void(detail["transaction"], request),
        )

    def commit_void(
        self,
        inventory_transaction_id: str,
        request: InventoryTransactionActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(
            confirmation_header,
            action="VOID_INVENTORY_TRANSACTION",
        )
        preview = self.preview_void(inventory_transaction_id, request)
        self._raise_for_invalid_preview(preview)

        headers = self.list_transactions()
        current = self._find_header(headers, inventory_transaction_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Inventory transaction not found: {inventory_transaction_id}")
        timestamp = normalize_timestamp()
        transaction = {
            **current,
            "status": "Voided",
            "voided_at": timestamp,
            "voided_by": request.actor or DEFAULT_ACTOR,
            "void_reason": request.void_reason.strip(),
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": WORKFLOW_NAME,
        }
        transaction_lines = [
            line
            for line in self._read_lines_without_mutation()
            if line["inventory_transaction_id"] == inventory_transaction_id
        ]
        context = self._context("VOID_INVENTORY_TRANSACTION", inventory_transaction_id)
        result_summary = self._result_summary(transaction, transaction_lines, "voided")
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after="Voided",
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        transaction["source_operation_id"] = audit_event["operation_id"]
        self._replace_header(headers, inventory_transaction_id, transaction)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "transaction": self._from_header_csv(self._to_header_csv(transaction)),
                "stock_balances": self.current_stock_balances(),
                **result_summary,
            },
        )

    def current_stock_balances(self) -> list[dict[str, Any]]:
        headers = self._read_headers_without_mutation()
        lines = self._read_lines_without_mutation()
        posted_headers = {
            header["inventory_transaction_id"]: header
            for header in headers
            if header["status"] == "Posted"
        }
        balances: dict[tuple[str, str], dict[str, Any]] = {}
        for line in lines:
            header = posted_headers.get(line["inventory_transaction_id"])
            if not header:
                continue
            for effect in self._line_stock_effect(header, line):
                key = (effect["item_id"], effect["warehouse_id"])
                current = balances.setdefault(
                    key,
                    {
                        "item_id": effect["item_id"],
                        "item_number": effect["item_number"],
                        "item_name": effect["item_name"],
                        "warehouse_id": effect["warehouse_id"],
                        "warehouse_code": effect["warehouse_code"],
                        "warehouse_name": effect["warehouse_name"],
                        "quantity_on_hand": ZERO_QUANTITY,
                        "inventory_value": ZERO_MONEY,
                        "last_transaction_date": "",
                    },
                )
                current["quantity_on_hand"] += effect["quantity_delta"]
                current["inventory_value"] += effect["cost_delta"]
                if header["transaction_date"] > current["last_transaction_date"]:
                    current["last_transaction_date"] = header["transaction_date"]
        return [
            {
                **balance,
                "quantity_on_hand": self._format_quantity(balance["quantity_on_hand"]),
                "inventory_value": self._format_money(balance["inventory_value"]),
            }
            for balance in sorted(
                balances.values(),
                key=lambda row: (row["item_number"], row["warehouse_code"]),
            )
            if balance["quantity_on_hand"] != ZERO_QUANTITY or balance["inventory_value"] != ZERO_MONEY
        ]

    def current_stock_balance(
        self,
        *,
        item_id_or_number: str,
        warehouse_id_or_code: str,
    ) -> dict[str, Any] | None:
        item = self._find_item(item_id_or_number)
        warehouse = self._find_warehouse(warehouse_id_or_code)
        if not item or not warehouse:
            return None
        for balance in self.current_stock_balances():
            if balance["item_id"] == item["item_id"] and balance["warehouse_id"] == warehouse["warehouse_id"]:
                return balance
        return {
            "item_id": item["item_id"],
            "item_number": item["item_number"],
            "item_name": item["item_name"],
            "warehouse_id": warehouse["warehouse_id"],
            "warehouse_code": warehouse["warehouse_code"],
            "warehouse_name": warehouse["warehouse_name"],
            "quantity_on_hand": "0",
            "inventory_value": "0.00",
            "last_transaction_date": "",
        }

    def check_stock_availability(
        self,
        *,
        item_id_or_number: str,
        warehouse_id_or_code: str,
        quantity: str | Decimal,
    ) -> dict[str, Any]:
        item = self._find_item(item_id_or_number)
        warehouse = self._find_warehouse(warehouse_id_or_code)
        requested_quantity = self._parse_decimal(quantity) or ZERO_QUANTITY
        quantity_on_hand = ZERO_QUANTITY
        if item and warehouse:
            balance = self.current_stock_balance(
                item_id_or_number=item["item_id"],
                warehouse_id_or_code=warehouse["warehouse_id"],
            )
            quantity_on_hand = self._parse_decimal(balance["quantity_on_hand"]) if balance else ZERO_QUANTITY
        allow_negative = bool(warehouse and warehouse.get("allow_negative_stock"))
        return {
            "available": bool(allow_negative or quantity_on_hand >= requested_quantity),
            "item_id": item["item_id"] if item else "",
            "warehouse_id": warehouse["warehouse_id"] if warehouse else "",
            "quantity_on_hand": self._format_quantity(quantity_on_hand),
            "requested_quantity": self._format_quantity(requested_quantity),
            "allow_negative_stock": allow_negative,
        }

    def transaction_history(
        self,
        *,
        item_id_or_number: str = "",
        warehouse_id_or_code: str = "",
    ) -> list[dict[str, Any]]:
        item = self._find_item(item_id_or_number) if item_id_or_number else None
        warehouse = self._find_warehouse(warehouse_id_or_code) if warehouse_id_or_code else None
        details = []
        headers = {header["inventory_transaction_id"]: header for header in self._read_headers_without_mutation()}
        for line in self._read_lines_without_mutation():
            if item and line["item_id"] != item["item_id"]:
                continue
            if warehouse and warehouse["warehouse_id"] not in {
                line["source_warehouse_id"],
                line["destination_warehouse_id"],
            }:
                continue
            header = headers.get(line["inventory_transaction_id"])
            if header:
                details.append({"transaction": header, "line": line})
        return sorted(
            details,
            key=lambda detail: (
                detail["transaction"]["transaction_date"],
                detail["transaction"]["transaction_number"],
                int(detail["line"]["line_number"] or 0),
            ),
        )

    def inventory_valuation_input_summary(self) -> list[dict[str, Any]]:
        balances = self.current_stock_balances()
        summary = []
        for balance in balances:
            standard_cost = self._parse_money(
                self.items_service.standard_cost_for_item(balance["item_id"]) or "0"
            ) or ZERO_MONEY
            quantity = self._parse_decimal(balance["quantity_on_hand"]) or ZERO_QUANTITY
            summary.append(
                {
                    **balance,
                    "standard_cost": self._format_money(standard_cost),
                    "standard_cost_inventory_value": self._format_money(quantity * standard_cost),
                    "valuation_method": "Standard Cost",
                }
            )
        return summary

    def _read_headers_without_mutation(self) -> list[dict[str, Any]]:
        if not self.transactions_path.exists():
            return []
        return [self._from_header_csv(row) for row in read_erp_csv(self.transactions_path)]

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.transaction_lines_path.exists():
            return []
        return [self._from_line_csv(row) for row in read_erp_csv(self.transaction_lines_path)]

    def _read_lines_with_file(self) -> list[dict[str, Any]]:
        self.ensure_transaction_files()
        return [self._from_line_csv(row) for row in read_erp_csv(self.transaction_lines_path)]

    def _write_headers(self, headers: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.transactions_path,
            [self._to_header_csv(header) for header in headers],
            TRANSACTION_HEADER_FIELDS,
        )

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.transaction_lines_path,
            [self._to_line_csv(line) for line in lines],
            TRANSACTION_LINE_FIELDS,
        )

    def _replace_header(
        self,
        headers: list[dict[str, Any]],
        inventory_transaction_id: str,
        record: dict[str, Any],
    ) -> None:
        self._write_headers(
            [
                record if header["inventory_transaction_id"] == inventory_transaction_id else header
                for header in headers
            ]
        )

    def _new_record(self, request: InventoryTransactionCreateRequest) -> dict[str, Any]:
        transaction_number = request.transaction_number.strip()
        inventory_transaction_id = self._transaction_id(transaction_number)
        lines = self._line_records(
            inventory_transaction_id=inventory_transaction_id,
            transaction_type=request.transaction_type.strip() or "Receipt",
            line_requests=request.lines,
        )
        totals = self._totals(lines)
        return {
            "header": {
                "inventory_transaction_id": inventory_transaction_id,
                "transaction_number": transaction_number,
                "transaction_type": request.transaction_type.strip() or "Receipt",
                "transaction_date": request.transaction_date.strip(),
                "source_document_type": request.source_document_type.strip(),
                "source_document_id": request.source_document_id.strip(),
                "status": "Draft",
                "reason_code": request.reason_code.strip(),
                "memo": request.memo.strip(),
                "total_quantity": totals["total_quantity"],
                "total_cost": totals["total_cost"],
                "posted_at": "",
                "posted_by": "",
                "voided_at": "",
                "voided_by": "",
                "void_reason": "",
                "created_at": "",
                "created_by": "",
                "updated_at": "",
                "updated_by": "",
                "source_workflow": WORKFLOW_NAME,
                "source_operation_id": "",
            },
            "lines": lines,
        }

    def _updated_record(
        self,
        current: dict[str, Any],
        request: InventoryTransactionUpdateRequest,
    ) -> dict[str, Any]:
        lines = self._line_records(
            inventory_transaction_id=current["inventory_transaction_id"],
            transaction_type=request.transaction_type.strip() or "Receipt",
            line_requests=request.lines,
        )
        totals = self._totals(lines)
        return {
            "header": {
                **current,
                "transaction_type": request.transaction_type.strip() or "Receipt",
                "transaction_date": request.transaction_date.strip(),
                "source_document_type": request.source_document_type.strip(),
                "source_document_id": request.source_document_id.strip(),
                "reason_code": request.reason_code.strip(),
                "memo": request.memo.strip(),
                "total_quantity": totals["total_quantity"],
                "total_cost": totals["total_cost"],
            },
            "lines": lines,
        }

    def _line_records(
        self,
        *,
        inventory_transaction_id: str,
        transaction_type: str,
        line_requests: list[InventoryTransactionLineRequest],
    ) -> list[dict[str, Any]]:
        lines = []
        for index, line_request in enumerate(line_requests, start=1):
            item = self._find_item(line_request.item_id or line_request.item_number)
            source_warehouse = self._find_warehouse(
                line_request.source_warehouse_id or line_request.source_warehouse_code
            )
            destination_warehouse = self._find_warehouse(
                line_request.destination_warehouse_id or line_request.destination_warehouse_code
            )
            quantity = self._parse_decimal(line_request.quantity)
            unit_cost = self._parse_money(line_request.unit_cost)
            if unit_cost is None and item:
                unit_cost = self._parse_money(self.items_service.standard_cost_for_item(item["item_id"]) or "0")
            total_cost = self._parse_money(line_request.total_cost)
            computed_total = (quantity or ZERO_QUANTITY) * (unit_cost or ZERO_MONEY)
            movement_direction = self._normalize_movement_direction(transaction_type, line_request.movement_direction)
            lines.append(
                {
                    "inventory_transaction_line_id": f"{inventory_transaction_id}-L{index:03d}",
                    "inventory_transaction_id": inventory_transaction_id,
                    "line_number": str(index),
                    "item_id": item["item_id"] if item else line_request.item_id.strip(),
                    "item_number": item["item_number"] if item else line_request.item_number.strip(),
                    "source_warehouse_id": source_warehouse["warehouse_id"] if source_warehouse else line_request.source_warehouse_id.strip(),
                    "source_warehouse_code": source_warehouse["warehouse_code"] if source_warehouse else line_request.source_warehouse_code.strip(),
                    "destination_warehouse_id": destination_warehouse["warehouse_id"] if destination_warehouse else line_request.destination_warehouse_id.strip(),
                    "destination_warehouse_code": destination_warehouse["warehouse_code"] if destination_warehouse else line_request.destination_warehouse_code.strip(),
                    "quantity": self._format_quantity(quantity or ZERO_QUANTITY),
                    "unit_cost": self._format_money(unit_cost or ZERO_MONEY),
                    "total_cost": self._format_money(total_cost if total_cost is not None else computed_total),
                    "movement_direction": movement_direction,
                    "memo": line_request.memo.strip(),
                    "created_at": "",
                    "created_by": "",
                    "updated_at": "",
                    "updated_by": "",
                    "source_workflow": WORKFLOW_NAME,
                    "source_operation_id": "",
                    "_item_exists": item is not None,
                    "_source_warehouse_exists": source_warehouse is not None,
                    "_destination_warehouse_exists": destination_warehouse is not None,
                    "_quantity_valid": quantity is not None,
                    "_unit_cost_valid": line_request.unit_cost.strip() == "" or unit_cost is not None,
                    "_total_cost_valid": line_request.total_cost.strip() == "" or total_cost is not None,
                    "_total_cost_matches": total_cost is None or total_cost == computed_total,
                }
            )
        return lines

    def _validate_create(
        self,
        record: dict[str, Any],
        headers: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_transaction(record)
        transaction_number = record["header"]["transaction_number"]
        if transaction_number and self._find_by_number(headers, transaction_number):
            errors.append(
                validation_error(
                    field="transaction_number",
                    code="duplicate",
                    message="Transaction number must be unique.",
                    value=transaction_number,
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
                    code="immutable_transaction",
                    message="Only Draft inventory transactions may be edited.",
                    value=current["status"],
                )
            )
        errors.extend(self._validate_transaction(record))
        return errors

    def _validate_transaction(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        header = record["header"]
        lines = record["lines"]
        errors = []
        for field in ["transaction_number", "transaction_type", "transaction_date"]:
            if not str(header.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        if header["transaction_type"] not in TRANSACTION_TYPES:
            errors.append(
                validation_error(
                    field="transaction_type",
                    code="unsupported_transaction_type",
                    message="Transaction type must be Receipt, Issue, Transfer, or Adjustment.",
                    value=header["transaction_type"],
                )
            )
        if header["status"] not in TRANSACTION_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Posted, or Voided.",
                    value=header["status"],
                )
            )
        if not lines:
            errors.append(
                validation_error(
                    field="lines",
                    code="required",
                    message="At least one inventory transaction line is required.",
                )
            )
        if header["transaction_type"] == "Adjustment" and not header["reason_code"]:
            errors.append(
                validation_error(
                    field="reason_code",
                    code="required",
                    message="Adjustment transactions require a reason code.",
                )
            )
        if header["transaction_type"] == "Adjustment":
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    header["reason_code"],
                    module="Inventory",
                    workflow=WORKFLOW_NAME,
                    reason_type="Adjustment",
                    field="reason_code",
                )
            )
        for line in lines:
            errors.extend(self._validate_line(header, line))
        if not errors:
            errors.extend(self._validate_stock_availability(header, lines))
        return errors

    def _validate_line(self, header: dict[str, Any], line: dict[str, Any]) -> list[dict[str, Any]]:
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
        elif not self._line_item_exists(line):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.item_id",
                    code="item_not_found",
                    message="Inventory transaction item must exist.",
                    value=line["item_id"] or line["item_number"],
                )
            )
        elif not self.items_service.is_item_transaction_eligible(line["item_id"]):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.item_id",
                    code="item_not_transaction_eligible",
                    message="Only Active items may be used in inventory transactions.",
                    value=line["item_id"],
                )
            )
        elif not self.items_service.is_inventory_tracked_item(line["item_id"]):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.item_id",
                    code="non_inventory_tracked_item",
                    message="Inventory transactions require inventory-tracked items.",
                    value=line["item_id"],
                )
            )
        quantity = self._parse_decimal(line["quantity"])
        if not self._line_quantity_valid(line):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.quantity",
                    code="invalid_quantity",
                    message="Quantity must be numeric.",
                    value=line["quantity"],
                )
            )
        elif quantity is None or quantity <= ZERO_QUANTITY:
            errors.append(
                validation_error(
                    field=f"{line_prefix}.quantity",
                    code="quantity_not_positive",
                    message="Quantity must be greater than zero.",
                    value=line["quantity"],
                )
            )
        unit_cost = self._parse_money(line["unit_cost"])
        if not self._line_unit_cost_valid(line):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.unit_cost",
                    code="invalid_amount",
                    message="Unit cost must be numeric.",
                    value=line["unit_cost"],
                )
            )
        elif unit_cost is None or unit_cost < ZERO_MONEY:
            errors.append(
                validation_error(
                    field=f"{line_prefix}.unit_cost",
                    code="amount_negative",
                    message="Unit cost must be greater than or equal to zero.",
                    value=line["unit_cost"],
                )
            )
        if not self._line_total_cost_valid(line):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.total_cost",
                    code="invalid_amount",
                    message="Total cost must be numeric.",
                    value=line["total_cost"],
                )
            )
        elif not self._line_total_cost_matches(line):
            errors.append(
                validation_error(
                    field=f"{line_prefix}.total_cost",
                    code="amount_mismatch",
                    message="Total cost must equal quantity multiplied by unit cost.",
                    value=line["total_cost"],
                )
            )
        errors.extend(self._validate_warehouse_requirements(header, line, line_prefix))
        return errors

    def _validate_warehouse_requirements(
        self,
        header: dict[str, Any],
        line: dict[str, Any],
        line_prefix: str,
    ) -> list[dict[str, Any]]:
        errors = []
        transaction_type = header["transaction_type"]
        source_required = transaction_type in {"Issue", "Transfer"} or (
            transaction_type == "Adjustment" and line["movement_direction"] == "Decrease"
        )
        destination_required = transaction_type in {"Receipt", "Transfer"} or (
            transaction_type == "Adjustment" and line["movement_direction"] == "Increase"
        )
        if transaction_type == "Adjustment" and line["movement_direction"] not in ADJUSTMENT_DIRECTIONS:
            errors.append(
                validation_error(
                    field=f"{line_prefix}.movement_direction",
                    code="unsupported_movement_direction",
                    message="Adjustment movement direction must be Increase or Decrease.",
                    value=line["movement_direction"],
                )
            )
        if source_required:
            errors.extend(
                self._validate_warehouse_reference(
                    line=line,
                    line_prefix=line_prefix,
                    warehouse_id_field="source_warehouse_id",
                    warehouse_code_field="source_warehouse_code",
                    exists_flag="_source_warehouse_exists",
                )
            )
        if destination_required:
            errors.extend(
                self._validate_warehouse_reference(
                    line=line,
                    line_prefix=line_prefix,
                    warehouse_id_field="destination_warehouse_id",
                    warehouse_code_field="destination_warehouse_code",
                    exists_flag="_destination_warehouse_exists",
                )
            )
        if transaction_type == "Transfer" and line["source_warehouse_id"] and line["source_warehouse_id"] == line["destination_warehouse_id"]:
            errors.append(
                validation_error(
                    field=f"{line_prefix}.destination_warehouse_id",
                    code="same_warehouse_transfer",
                    message="Transfer source and destination warehouses cannot be the same.",
                    value=line["destination_warehouse_id"],
                )
            )
        return errors

    def _validate_warehouse_reference(
        self,
        *,
        line: dict[str, Any],
        line_prefix: str,
        warehouse_id_field: str,
        warehouse_code_field: str,
        exists_flag: str,
    ) -> list[dict[str, Any]]:
        if not line[warehouse_id_field] and not line[warehouse_code_field]:
            return [
                validation_error(
                    field=f"{line_prefix}.{warehouse_id_field}",
                    code="required",
                    message="Warehouse reference is required for this movement.",
                )
            ]
        if not self._line_warehouse_exists(line, warehouse_id_field, warehouse_code_field, exists_flag):
            return [
                validation_error(
                    field=f"{line_prefix}.{warehouse_id_field}",
                    code="warehouse_not_found",
                    message="Inventory transaction warehouse must exist.",
                    value=line[warehouse_id_field] or line[warehouse_code_field],
                )
            ]
        if not self.warehouses_service.is_warehouse_transaction_eligible(line[warehouse_id_field]):
            return [
                validation_error(
                    field=f"{line_prefix}.{warehouse_id_field}",
                    code="warehouse_not_transaction_eligible",
                    message="Only Active warehouses may be used in inventory transactions.",
                    value=line[warehouse_id_field],
                )
            ]
        return []

    def _validate_stock_availability(
        self,
        header: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        for line in lines:
            for demand in self._stock_demands(header, line):
                availability = self.check_stock_availability(
                    item_id_or_number=demand["item_id"],
                    warehouse_id_or_code=demand["warehouse_id"],
                    quantity=demand["quantity"],
                )
                if not availability["available"]:
                    errors.append(
                        validation_error(
                            field=f"lines[{int(line['line_number']) - 1}].quantity",
                            code="insufficient_stock",
                            message="Transaction would reduce stock below zero and the warehouse does not allow negative stock.",
                            value={
                                "item_id": demand["item_id"],
                                "warehouse_id": demand["warehouse_id"],
                                "quantity_on_hand": availability["quantity_on_hand"],
                                "requested_quantity": availability["requested_quantity"],
                            },
                        )
                    )
        return errors

    def _line_item_exists(self, line: dict[str, Any]) -> bool:
        if "_item_exists" in line:
            return bool(line["_item_exists"])
        return self._find_item(line["item_id"] or line["item_number"]) is not None

    def _line_warehouse_exists(
        self,
        line: dict[str, Any],
        warehouse_id_field: str,
        warehouse_code_field: str,
        exists_flag: str,
    ) -> bool:
        if exists_flag in line:
            return bool(line[exists_flag])
        return self._find_warehouse(line[warehouse_id_field] or line[warehouse_code_field]) is not None

    def _line_quantity_valid(self, line: dict[str, Any]) -> bool:
        if "_quantity_valid" in line:
            return bool(line["_quantity_valid"])
        return self._parse_decimal(line["quantity"]) is not None

    def _line_unit_cost_valid(self, line: dict[str, Any]) -> bool:
        if "_unit_cost_valid" in line:
            return bool(line["_unit_cost_valid"])
        return self._parse_money(line["unit_cost"]) is not None

    def _line_total_cost_valid(self, line: dict[str, Any]) -> bool:
        if "_total_cost_valid" in line:
            return bool(line["_total_cost_valid"])
        return self._parse_money(line["total_cost"]) is not None

    def _line_total_cost_matches(self, line: dict[str, Any]) -> bool:
        if "_total_cost_matches" in line:
            return bool(line["_total_cost_matches"])
        quantity = self._parse_decimal(line["quantity"])
        unit_cost = self._parse_money(line["unit_cost"])
        total_cost = self._parse_money(line["total_cost"])
        if quantity is None or unit_cost is None or total_cost is None:
            return False
        return total_cost == quantity * unit_cost

    def _validate_post(
        self,
        header: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        if header["status"] != "Draft":
            return [
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message="Only Draft inventory transactions may be posted.",
                    value=header["status"],
                )
            ]
        return self._validate_transaction({"header": header, "lines": lines})

    def _validate_void(
        self,
        header: dict[str, Any],
        request: InventoryTransactionActionRequest,
    ) -> list[dict[str, Any]]:
        errors = []
        if header["status"] != "Posted":
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message="Only Posted inventory transactions may be voided.",
                    value=header["status"],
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
        errors.extend(
            self.config_resolver_service.validate_active_reason_code(
                request.void_reason,
                module="Inventory",
                workflow=WORKFLOW_NAME,
                reason_type="Void",
                field="void_reason",
            )
        )
        return errors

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
        projected_effect = self._stock_balance_effect(header, lines)
        return build_preview_response(
            context=self._context(action, header["inventory_transaction_id"]),
            request_summary=request_summary,
            preview_payload={
                "transaction": header,
                "lines": lines,
                "status_before": status_before,
                "status_after": header["status"],
                "stock_balance_effect": projected_effect,
                "reason_code_source": self.config_resolver_service.reason_code_source(
                    header.get("reason_code", ""),
                    module="Inventory",
                    workflow=WORKFLOW_NAME,
                    reason_type="Adjustment",
                )
                if header.get("transaction_type") == "Adjustment"
                else {},
                "module_setting_applied": self.config_resolver_service.module_setting_applied(
                    "Inventory",
                    "allow_negative_stock",
                    default="warehouse",
                ),
            },
            impact_summary={
                "records_to_write": 1 + len(lines) if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "stock_balance_effect": projected_effect,
                "stock_balance_timing": "after_post_only",
                "accounting_impact": {
                    "gl_journal_creation": "future_integration",
                    "summary": "Inventory transaction accounting impact is previewed for audit context; no GL journal is created by ERP-06-02.",
                },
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
            record_type="inventory_transaction",
            record_id=record_id,
        )

    def _result_summary(
        self,
        transaction: dict[str, Any],
        lines: list[dict[str, Any]],
        operation: str,
    ) -> dict[str, Any]:
        return {
            "transaction_number": transaction["transaction_number"],
            "transaction_type": transaction["transaction_type"],
            "operation": operation,
            "total_quantity": transaction["total_quantity"],
            "total_cost": transaction["total_cost"],
            "affected_item_ids": sorted({line["item_id"] for line in lines if line["item_id"]}),
            "affected_warehouse_ids": sorted(
                {
                    warehouse_id
                    for line in lines
                    for warehouse_id in [line["source_warehouse_id"], line["destination_warehouse_id"]]
                    if warehouse_id
                }
            ),
            "stock_balance_effect": self._stock_balance_effect(transaction, lines),
            "reason_code_source": self.config_resolver_service.reason_code_source(
                transaction.get("reason_code", ""),
                module="Inventory",
                workflow=WORKFLOW_NAME,
                reason_type="Adjustment",
            ).get("source")
            if transaction.get("transaction_type") == "Adjustment"
            else "",
            "module_settings_applied": {
                "allow_negative_stock": self.config_resolver_service.module_setting_applied(
                    "Inventory",
                    "allow_negative_stock",
                    default="warehouse",
                ).get("effective_value"),
            },
        }

    def _stock_balance_effect(
        self,
        header: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        effects = []
        for line in lines:
            effects.extend(
                {
                    "item_id": effect["item_id"],
                    "item_number": effect["item_number"],
                    "warehouse_id": effect["warehouse_id"],
                    "warehouse_code": effect["warehouse_code"],
                    "quantity_delta": self._format_quantity(effect["quantity_delta"]),
                    "cost_delta": self._format_money(effect["cost_delta"]),
                    "movement_direction": effect["movement_direction"],
                }
                for effect in self._line_stock_effect(header, line)
            )
        return effects

    def _line_stock_effect(
        self,
        header: dict[str, Any],
        line: dict[str, Any],
    ) -> list[dict[str, Any]]:
        quantity = self._parse_decimal(line["quantity"]) or ZERO_QUANTITY
        total_cost = self._parse_money(line["total_cost"]) or ZERO_MONEY
        item = self._find_item(line["item_id"] or line["item_number"]) or {}
        effects = []

        def effect(warehouse_id_or_code: str, quantity_delta: Decimal, cost_delta: Decimal, direction: str) -> None:
            warehouse = self._find_warehouse(warehouse_id_or_code) or {}
            effects.append(
                {
                    "item_id": item.get("item_id", line["item_id"]),
                    "item_number": item.get("item_number", line["item_number"]),
                    "item_name": item.get("item_name", ""),
                    "warehouse_id": warehouse.get("warehouse_id", warehouse_id_or_code),
                    "warehouse_code": warehouse.get("warehouse_code", warehouse_id_or_code),
                    "warehouse_name": warehouse.get("warehouse_name", ""),
                    "quantity_delta": quantity_delta,
                    "cost_delta": cost_delta,
                    "movement_direction": direction,
                }
            )

        if header["transaction_type"] == "Receipt":
            effect(line["destination_warehouse_id"], quantity, total_cost, "Increase")
        elif header["transaction_type"] == "Issue":
            effect(line["source_warehouse_id"], -quantity, -total_cost, "Decrease")
        elif header["transaction_type"] == "Transfer":
            effect(line["source_warehouse_id"], -quantity, -total_cost, "Transfer Out")
            effect(line["destination_warehouse_id"], quantity, total_cost, "Transfer In")
        elif header["transaction_type"] == "Adjustment" and line["movement_direction"] == "Decrease":
            effect(line["source_warehouse_id"], -quantity, -total_cost, "Decrease")
        elif header["transaction_type"] == "Adjustment":
            effect(line["destination_warehouse_id"], quantity, total_cost, "Increase")
        return effects

    def _stock_demands(self, header: dict[str, Any], line: dict[str, Any]) -> list[dict[str, Any]]:
        quantity = self._parse_decimal(line["quantity"]) or ZERO_QUANTITY
        if header["transaction_type"] == "Issue":
            return [{"item_id": line["item_id"], "warehouse_id": line["source_warehouse_id"], "quantity": quantity}]
        if header["transaction_type"] == "Transfer":
            return [{"item_id": line["item_id"], "warehouse_id": line["source_warehouse_id"], "quantity": quantity}]
        if header["transaction_type"] == "Adjustment" and line["movement_direction"] == "Decrease":
            return [{"item_id": line["item_id"], "warehouse_id": line["source_warehouse_id"], "quantity": quantity}]
        return []

    def _totals(self, lines: list[dict[str, Any]]) -> dict[str, str]:
        total_quantity = sum((self._parse_decimal(line["quantity"]) or ZERO_QUANTITY for line in lines), ZERO_QUANTITY)
        total_cost = sum((self._parse_money(line["total_cost"]) or ZERO_MONEY for line in lines), ZERO_MONEY)
        return {
            "total_quantity": self._format_quantity(total_quantity),
            "total_cost": self._format_money(total_cost),
        }

    def _normalize_movement_direction(self, transaction_type: str, movement_direction: str) -> str:
        supplied = movement_direction.strip()
        if transaction_type == "Receipt":
            return "Increase"
        if transaction_type == "Issue":
            return "Decrease"
        if transaction_type == "Transfer":
            return "Transfer"
        return supplied or "Increase"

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

    def _find_header(self, headers: list[dict[str, Any]], inventory_transaction_id: str) -> dict[str, Any] | None:
        return next(
            (header for header in headers if header["inventory_transaction_id"] == inventory_transaction_id),
            None,
        )

    def _find_by_number(self, headers: list[dict[str, Any]], transaction_number: str) -> dict[str, Any] | None:
        lookup = transaction_number.strip().lower()
        return next(
            (header for header in headers if header["transaction_number"].lower() == lookup),
            None,
        )

    def _line_counts(self, lines: list[dict[str, Any]]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for line in lines:
            counts[line["inventory_transaction_id"]] = counts.get(line["inventory_transaction_id"], 0) + 1
        return counts

    def _transaction_id(self, transaction_number: str) -> str:
        safe_number = "".join(ch if ch.isalnum() else "-" for ch in transaction_number.upper()).strip("-")
        return f"INV-TXN-{safe_number or 'TRANSACTION'}"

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

    def _format_quantity(self, value: Decimal) -> str:
        if value == ZERO_QUANTITY:
            return "0"
        return format(value.normalize(), "f")

    def _format_money(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.01")), "f")

    def _public_header(self, header: dict[str, Any]) -> dict[str, Any]:
        return {field: header.get(field, "") for field in TRANSACTION_HEADER_FIELDS}

    def _public_line(self, line: dict[str, Any]) -> dict[str, Any]:
        return {field: line.get(field, "") for field in TRANSACTION_LINE_FIELDS}

    def _from_header_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in TRANSACTION_HEADER_FIELDS}

    def _from_line_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in TRANSACTION_LINE_FIELDS}

    def _to_header_csv(self, header: dict[str, Any]) -> dict[str, str]:
        return {field: str(header.get(field, "")) for field in TRANSACTION_HEADER_FIELDS}

    def _to_line_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in TRANSACTION_LINE_FIELDS}
