"""Inventory Item Master and Warehouse workflow services."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.backend.erp_chart_of_accounts import ChartOfAccountsService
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

ITEM_FIELDS = [
    "item_id",
    "item_number",
    "item_name",
    "item_type",
    "category",
    "uom",
    "track_inventory",
    "standard_cost",
    "valuation_method",
    "default_purchase_account_code",
    "inventory_asset_account_code",
    "cogs_account_code",
    "status",
    "effective_date",
    "retired_date",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

WAREHOUSE_FIELDS = [
    "warehouse_id",
    "warehouse_code",
    "warehouse_name",
    "warehouse_type",
    "site_code",
    "status",
    "manager",
    "address_line1",
    "address_line2",
    "city",
    "state",
    "postal_code",
    "country",
    "allow_negative_stock",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

ITEM_TYPES = {"Inventory", "Non-Inventory", "Service", "Consumable"}
TRACKED_DEFAULT_ITEM_TYPES = {"Inventory", "Consumable"}
VALUATION_METHODS = {"Standard Cost", "Average Cost", "FIFO"}
ITEM_STATUSES = {"Draft", "Active", "Blocked", "Inactive", "Retired"}
WAREHOUSE_TYPES = {"Main", "Distribution", "Production", "Quarantine", "Service", "Virtual"}
WAREHOUSE_STATUSES = {"Draft", "Active", "Blocked", "Inactive", "Retired"}
TRANSACTION_ELIGIBLE_STATUSES = {"Active"}
ALLOWED_STATUS_TRANSITIONS = {
    "Draft": {"Active", "Inactive"},
    "Active": {"Blocked", "Inactive", "Retired"},
    "Blocked": {"Active", "Inactive"},
    "Inactive": {"Retired"},
    "Retired": set(),
}
DEFAULT_ACTOR = "erp.user@example.com"
ITEM_WORKFLOW = "Item Master"
WAREHOUSE_WORKFLOW = "Warehouses"
TRUE_VALUES = {"true", "1", "yes", "y", "on"}
FALSE_VALUES = {"false", "0", "no", "n", "off"}
ZERO_MONEY = Decimal("0.00")


class InventoryItemCreateRequest(BaseModel):
    item_number: str = ""
    item_name: str = ""
    item_type: str = "Inventory"
    category: str = ""
    uom: str = "EA"
    track_inventory: Any = None
    standard_cost: str = "0.00"
    valuation_method: str = "Standard Cost"
    default_purchase_account_code: str = ""
    inventory_asset_account_code: str = ""
    cogs_account_code: str = ""
    status: str = "Draft"
    effective_date: str = Field(default_factory=lambda: date.today().isoformat())
    retired_date: str = ""
    actor: str = DEFAULT_ACTOR


class InventoryItemUpdateRequest(BaseModel):
    item_name: str = ""
    item_type: str = "Inventory"
    category: str = ""
    uom: str = "EA"
    track_inventory: Any = None
    standard_cost: str = "0.00"
    valuation_method: str = "Standard Cost"
    default_purchase_account_code: str = ""
    inventory_asset_account_code: str = ""
    cogs_account_code: str = ""
    effective_date: str = Field(default_factory=lambda: date.today().isoformat())
    retired_date: str = ""
    actor: str = DEFAULT_ACTOR


class InventoryItemStatusRequest(BaseModel):
    status: str
    actor: str = DEFAULT_ACTOR
    retired_date: str = ""


class WarehouseCreateRequest(BaseModel):
    warehouse_code: str = ""
    warehouse_name: str = ""
    warehouse_type: str = "Main"
    site_code: str = ""
    status: str = "Draft"
    manager: str = ""
    address_line1: str = ""
    address_line2: str = ""
    city: str = ""
    state: str = ""
    postal_code: str = ""
    country: str = "US"
    allow_negative_stock: Any = False
    actor: str = DEFAULT_ACTOR


class WarehouseUpdateRequest(BaseModel):
    warehouse_name: str = ""
    warehouse_type: str = "Main"
    site_code: str = ""
    manager: str = ""
    address_line1: str = ""
    address_line2: str = ""
    city: str = ""
    state: str = ""
    postal_code: str = ""
    country: str = "US"
    allow_negative_stock: Any = False
    actor: str = DEFAULT_ACTOR


class WarehouseStatusRequest(BaseModel):
    status: str
    actor: str = DEFAULT_ACTOR


class InventoryItemsService:
    def __init__(
        self,
        *,
        items_path: Path = ERP_DATA_ROOT / "items.csv",
        accounts_service: ChartOfAccountsService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.items_path = items_path
        self.accounts_service = accounts_service or ChartOfAccountsService(
            workflow_operations_path=workflow_operations_path
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_items_file(self) -> None:
        if not self.items_path.exists():
            write_erp_csv(self.items_path, [], ITEM_FIELDS)

    def list_items(self) -> list[dict[str, Any]]:
        self.ensure_items_file()
        return [self._from_csv(row) for row in read_erp_csv(self.items_path)]

    def is_item_transaction_eligible(self, item_id_or_number: str) -> bool:
        item = self._find_item_by_id_or_number(self.list_items(), item_id_or_number)
        return bool(item and item["status"] in TRANSACTION_ELIGIBLE_STATUSES)

    def is_inventory_tracked_item(self, item_id_or_number: str) -> bool:
        item = self._find_item_by_id_or_number(self.list_items(), item_id_or_number)
        return bool(item and item["track_inventory"])

    def standard_cost_for_item(self, item_id_or_number: str) -> str | None:
        item = self._find_item_by_id_or_number(self.list_items(), item_id_or_number)
        if not item:
            return None
        return item["standard_cost"]

    def preview_create(self, request: InventoryItemCreateRequest) -> dict[str, Any]:
        items = self._read_items_without_mutation()
        record = self._new_record(request)
        return self._preview(
            action="CREATE_ITEM",
            record=record,
            request_summary=self._create_request_summary(request, record),
            validation_errors=self._validate_create(record, items),
        )

    def commit_create(
        self,
        request: InventoryItemCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_ITEM")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        items = self.list_items()
        timestamp = normalize_timestamp()
        item = preview["preview"]["item"]
        context = self._context("CREATE_ITEM", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=item["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(item, "created"),
            timestamp=timestamp,
        )
        record = {
            **item,
            "created_at": timestamp,
            "created_by": request.actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": ITEM_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._write_items([*items, record])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"item": self._from_csv(self._to_csv(record))},
        )

    def preview_update(self, item_id: str, request: InventoryItemUpdateRequest) -> dict[str, Any]:
        items = self._read_items_without_mutation()
        current = self._find_item(items, item_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Item not found: {item_id}")
        record = self._updated_record(current, request)
        return self._preview(
            action="UPDATE_ITEM",
            record=record,
            status_before=current["status"],
            request_summary={"item_id": item_id, **request.model_dump(), "track_inventory": record["track_inventory"]},
            validation_errors=self._validate_update(record),
        )

    def commit_update(
        self,
        item_id: str,
        request: InventoryItemUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_ITEM")
        preview = self.preview_update(item_id, request)
        self._raise_for_invalid_preview(preview)

        items = self.list_items()
        current = self._find_item(items, item_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Item not found: {item_id}")
        timestamp = normalize_timestamp()
        item = preview["preview"]["item"]
        context = self._context("UPDATE_ITEM", item_id)
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=item["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(item, "updated"),
            timestamp=timestamp,
        )
        updated = {
            **item,
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": ITEM_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_item(items, item_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"item": self._from_csv(self._to_csv(updated))},
        )

    def preview_status_change(self, item_id: str, request: InventoryItemStatusRequest) -> dict[str, Any]:
        items = self._read_items_without_mutation()
        current = self._find_item(items, item_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Item not found: {item_id}")
        target_status = request.status.strip()
        record = {
            **current,
            "status": target_status,
            "retired_date": request.retired_date.strip()
            or (date.today().isoformat() if target_status == "Retired" else current["retired_date"]),
        }
        return self._preview(
            action="CHANGE_ITEM_STATUS",
            record=record,
            status_before=current["status"],
            request_summary={"item_id": item_id, **request.model_dump()},
            validation_errors=self._validate_status_change(current, target_status),
        )

    def commit_status_change(
        self,
        item_id: str,
        request: InventoryItemStatusRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CHANGE_ITEM_STATUS")
        preview = self.preview_status_change(item_id, request)
        self._raise_for_invalid_preview(preview)

        items = self.list_items()
        current = self._find_item(items, item_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Item not found: {item_id}")
        timestamp = normalize_timestamp()
        item = preview["preview"]["item"]
        context = self._context("CHANGE_ITEM_STATUS", item_id)
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=item["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(item, "status_changed"),
            timestamp=timestamp,
        )
        updated = {
            **item,
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": ITEM_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_item(items, item_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"item": self._from_csv(self._to_csv(updated))},
        )

    def _read_items_without_mutation(self) -> list[dict[str, Any]]:
        if not self.items_path.exists():
            return []
        return [self._from_csv(row) for row in read_erp_csv(self.items_path)]

    def _write_items(self, items: list[dict[str, Any]]) -> None:
        write_erp_csv(self.items_path, [self._to_csv(item) for item in items], ITEM_FIELDS)

    def _replace_item(self, items: list[dict[str, Any]], item_id: str, record: dict[str, Any]) -> None:
        self._write_items([record if item["item_id"] == item_id else item for item in items])

    def _find_item(self, items: list[dict[str, Any]], item_id: str) -> dict[str, Any] | None:
        return next((item for item in items if item["item_id"] == item_id), None)

    def _find_by_number(self, items: list[dict[str, Any]], item_number: str) -> dict[str, Any] | None:
        normalized_number = item_number.strip().lower()
        return next(
            (item for item in items if item["item_number"].lower() == normalized_number),
            None,
        )

    def _find_item_by_id_or_number(self, items: list[dict[str, Any]], item_id_or_number: str) -> dict[str, Any] | None:
        lookup = item_id_or_number.strip().lower()
        if not lookup:
            return None
        return next(
            (
                item
                for item in items
                if item["item_id"].lower() == lookup or item["item_number"].lower() == lookup
            ),
            None,
        )

    def _new_record(self, request: InventoryItemCreateRequest) -> dict[str, Any]:
        item_number = request.item_number.strip()
        item_type = request.item_type.strip() or "Inventory"
        track_inventory = self._normalize_track_inventory(request.track_inventory, item_type)
        return {
            "item_id": self._item_id(item_number),
            "item_number": item_number,
            "item_name": request.item_name.strip(),
            "item_type": item_type,
            "category": request.category.strip(),
            "uom": request.uom.strip().upper(),
            "track_inventory": track_inventory,
            "standard_cost": self._normalize_cost(request.standard_cost),
            "valuation_method": request.valuation_method.strip(),
            "default_purchase_account_code": request.default_purchase_account_code.strip(),
            "inventory_asset_account_code": request.inventory_asset_account_code.strip(),
            "cogs_account_code": request.cogs_account_code.strip(),
            "status": request.status.strip() or "Draft",
            "effective_date": request.effective_date.strip(),
            "retired_date": request.retired_date.strip(),
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": ITEM_WORKFLOW,
            "source_operation_id": "",
            "_track_inventory_valid": self._parse_bool(request.track_inventory) is not None
            or request.track_inventory in (None, ""),
            "_standard_cost_valid": self._parse_money(request.standard_cost) is not None,
        }

    def _updated_record(self, current: dict[str, Any], request: InventoryItemUpdateRequest) -> dict[str, Any]:
        item_type = request.item_type.strip() or "Inventory"
        track_inventory = self._normalize_track_inventory(request.track_inventory, item_type)
        return {
            **current,
            "item_name": request.item_name.strip(),
            "item_type": item_type,
            "category": request.category.strip(),
            "uom": request.uom.strip().upper(),
            "track_inventory": track_inventory,
            "standard_cost": self._normalize_cost(request.standard_cost),
            "valuation_method": request.valuation_method.strip(),
            "default_purchase_account_code": request.default_purchase_account_code.strip(),
            "inventory_asset_account_code": request.inventory_asset_account_code.strip(),
            "cogs_account_code": request.cogs_account_code.strip(),
            "effective_date": request.effective_date.strip(),
            "retired_date": request.retired_date.strip(),
            "_track_inventory_valid": self._parse_bool(request.track_inventory) is not None
            or request.track_inventory in (None, ""),
            "_standard_cost_valid": self._parse_money(request.standard_cost) is not None,
        }

    def _validate_create(self, record: dict[str, Any], items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        errors = self._validate_item(record)
        if record["item_number"] and self._find_by_number(items, record["item_number"]):
            errors.append(
                validation_error(
                    field="item_number",
                    code="duplicate",
                    message="Item number must be unique.",
                    value=record["item_number"],
                )
            )
        return errors

    def _validate_update(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        return self._validate_item(record)

    def _validate_item(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["item_number", "item_name", "item_type", "category", "uom"]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        errors.extend(self._validate_item_type(record["item_type"]))
        errors.extend(self._validate_status(record["status"]))
        errors.extend(self._validate_tracking(record))
        errors.extend(self._validate_cost(record))
        errors.extend(self._validate_dates(record))
        errors.extend(
            self._validate_account_codes(
                [
                    "default_purchase_account_code",
                    "inventory_asset_account_code",
                    "cogs_account_code",
                ],
                record,
            )
        )
        return errors

    def _validate_item_type(self, item_type: str) -> list[dict[str, Any]]:
        if item_type not in ITEM_TYPES:
            return [
                validation_error(
                    field="item_type",
                    code="unsupported_item_type",
                    message="Item type must be Inventory, Non-Inventory, Service, or Consumable.",
                    value=item_type,
                )
            ]
        return []

    def _validate_status(self, status: str) -> list[dict[str, Any]]:
        if status not in ITEM_STATUSES:
            return [
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Active, Blocked, Inactive, or Retired.",
                    value=status,
                )
            ]
        return []

    def _validate_tracking(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        if not record.get("_track_inventory_valid", True):
            errors.append(
                validation_error(
                    field="track_inventory",
                    code="invalid_boolean",
                    message="Track inventory must be boolean-compatible.",
                    value=record.get("track_inventory", ""),
                )
            )
        if record["track_inventory"] and not record.get("valuation_method"):
            errors.append(
                validation_error(
                    field="valuation_method",
                    code="required",
                    message="Valuation method is required for tracked inventory items.",
                )
            )
        if record["valuation_method"] and record["valuation_method"] not in VALUATION_METHODS:
            errors.append(
                validation_error(
                    field="valuation_method",
                    code="unsupported_valuation_method",
                    message="Valuation method must be Standard Cost, Average Cost, or FIFO.",
                    value=record["valuation_method"],
                )
            )
        if record["status"] == "Active" and record["track_inventory"]:
            if not record.get("valuation_method"):
                errors.append(
                    validation_error(
                        field="valuation_method",
                        code="required",
                        message="Active tracked inventory items require a valuation method.",
                    )
                )
            if self._parse_money(record.get("standard_cost", "")) is None:
                errors.append(
                    validation_error(
                        field="standard_cost",
                        code="invalid_amount",
                        message="Active tracked inventory items require a valid standard cost.",
                        value=record.get("standard_cost", ""),
                    )
                )
        return errors

    def _validate_cost(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        if not record.get("_standard_cost_valid", True):
            return [
                validation_error(
                    field="standard_cost",
                    code="invalid_amount",
                    message="Standard cost must be a valid numeric amount.",
                    value=record.get("standard_cost", ""),
                )
            ]
        standard_cost = self._parse_money(record.get("standard_cost", ""))
        if standard_cost is not None and standard_cost < ZERO_MONEY:
            return [
                validation_error(
                    field="standard_cost",
                    code="amount_negative",
                    message="Standard cost must be greater than or equal to zero.",
                    value=record.get("standard_cost", ""),
                )
            ]
        return []

    def _validate_dates(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["effective_date", "retired_date"]:
            value = str(record.get(field, "")).strip()
            if value and not self._parse_date(value):
                errors.append(
                    validation_error(
                        field=field,
                        code="invalid_date",
                        message=f"{field.replace('_', ' ').title()} must use YYYY-MM-DD.",
                        value=value,
                    )
                )
        return errors

    def _validate_account_codes(self, fields: list[str], record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        supplied_fields = [field for field in fields if str(record.get(field, "")).strip()]
        if not supplied_fields:
            return errors
        accounts = {
            account["account_code"].lower(): account
            for account in self.accounts_service._read_accounts_without_mutation()
        }
        for field in supplied_fields:
            account_code = str(record.get(field, "")).strip()
            account = accounts.get(account_code.lower())
            if not account:
                errors.append(
                    validation_error(
                        field=field,
                        code="account_not_found",
                        message="Supplied GL account code must exist.",
                        value=account_code,
                    )
                )
                continue
            if account["status"] != "Active":
                errors.append(
                    validation_error(
                        field=field,
                        code="account_not_active",
                        message="Supplied GL account must be Active.",
                        value=account_code,
                    )
                )
            if not account.get("is_posting_account"):
                errors.append(
                    validation_error(
                        field=field,
                        code="non_posting_account",
                        message="Supplied GL account must be a posting account.",
                        value=account_code,
                    )
                )
        return errors

    def _validate_status_change(self, current: dict[str, Any], target_status: str) -> list[dict[str, Any]]:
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
        if errors:
            return errors
        if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
            message = f"Cannot transition item from {current_status} to {target_status}."
            if current_status == "Inactive" and target_status == "Active":
                message = "Inactive items require a future explicit reactivation workflow before returning to Active."
            if current_status == "Retired":
                message = "Retired items are terminal until a future explicit reactivation workflow is implemented."
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message=message,
                    value=target_status,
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
        public_record = self._public_record(record)
        return build_preview_response(
            context=self._context(action, record["item_id"]),
            request_summary=request_summary,
            preview_payload={
                "item": public_record,
                "status_before": status_before,
                "status_after": public_record["status"],
                "transaction_eligible_after_commit": public_record["status"] in TRANSACTION_ELIGIBLE_STATUSES,
                "inventory_tracked_after_commit": public_record["track_inventory"],
                "standard_cost_after_commit": public_record["standard_cost"],
            },
            impact_summary={
                "records_to_write": 1 if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "inventory_transactions": "future_workflow",
                "valuation": "standard_cost_lookup_only",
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
            workflow=ITEM_WORKFLOW,
            action=action,
            record_type="item",
            record_id=record_id,
        )

    def _item_id(self, item_number: str) -> str:
        safe_number = "".join(ch if ch.isalnum() else "-" for ch in item_number.upper()).strip("-")
        return f"ITEM-{safe_number or 'ITEM'}"

    def _create_request_summary(self, request: InventoryItemCreateRequest, record: dict[str, Any]) -> dict[str, Any]:
        return {**request.model_dump(), "track_inventory": record["track_inventory"]}

    def _result_summary(self, item: dict[str, Any], operation: str) -> dict[str, Any]:
        return {
            "item_number": item["item_number"],
            "item_type": item["item_type"],
            "operation": operation,
            "status_after": item["status"],
            "transaction_eligible": item["status"] in TRANSACTION_ELIGIBLE_STATUSES,
            "track_inventory": item["track_inventory"],
            "standard_cost": item["standard_cost"],
        }

    def _normalize_track_inventory(self, value: Any, item_type: str) -> bool:
        parsed = self._parse_bool(value)
        if parsed is not None:
            return parsed
        return item_type in TRACKED_DEFAULT_ITEM_TYPES

    def _parse_bool(self, value: Any) -> bool | None:
        if isinstance(value, bool):
            return value
        if value is None:
            return None
        normalized = str(value).strip().lower()
        if normalized == "":
            return None
        if normalized in TRUE_VALUES:
            return True
        if normalized in FALSE_VALUES:
            return False
        return None

    def _parse_money(self, value: Any) -> Decimal | None:
        try:
            return Decimal(str(value).strip())
        except (InvalidOperation, ValueError):
            return None

    def _normalize_cost(self, value: Any) -> str:
        parsed = self._parse_money(value)
        if parsed is None:
            return str(value).strip()
        return self._format_money(parsed)

    def _format_money(self, value: Decimal) -> str:
        return f"{value.quantize(Decimal('0.01')):.2f}"

    def _parse_date(self, value: str) -> date | None:
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None

    def _public_record(self, record: dict[str, Any]) -> dict[str, Any]:
        return {field: record.get(field, "") for field in ITEM_FIELDS} | {
            "track_inventory": bool(record.get("track_inventory")),
            "transaction_eligible": record.get("status") in TRANSACTION_ELIGIBLE_STATUSES,
        }

    def _from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = {field: row.get(field, "") for field in ITEM_FIELDS}
        normalized["track_inventory"] = str(normalized["track_inventory"]).lower() == "true"
        normalized["transaction_eligible"] = normalized["status"] in TRANSACTION_ELIGIBLE_STATUSES
        return normalized

    def _to_csv(self, item: dict[str, Any]) -> dict[str, str]:
        return {
            field: (
                "true"
                if item.get(field) is True
                else "false"
                if item.get(field) is False
                else str(item.get(field, ""))
            )
            for field in ITEM_FIELDS
        }


class WarehousesService:
    def __init__(
        self,
        *,
        warehouses_path: Path = ERP_DATA_ROOT / "warehouses.csv",
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.warehouses_path = warehouses_path
        self.workflow_operations_path = workflow_operations_path

    def ensure_warehouses_file(self) -> None:
        if not self.warehouses_path.exists():
            write_erp_csv(self.warehouses_path, [], WAREHOUSE_FIELDS)

    def list_warehouses(self) -> list[dict[str, Any]]:
        self.ensure_warehouses_file()
        return [self._from_csv(row) for row in read_erp_csv(self.warehouses_path)]

    def is_warehouse_transaction_eligible(self, warehouse_id_or_code: str) -> bool:
        warehouse = self._find_warehouse_by_id_or_code(self.list_warehouses(), warehouse_id_or_code)
        return bool(warehouse and warehouse["status"] in TRANSACTION_ELIGIBLE_STATUSES)

    def preview_create(self, request: WarehouseCreateRequest) -> dict[str, Any]:
        warehouses = self._read_warehouses_without_mutation()
        record = self._new_record(request)
        return self._preview(
            action="CREATE_WAREHOUSE",
            record=record,
            request_summary=self._create_request_summary(request, record),
            validation_errors=self._validate_create(record, warehouses),
        )

    def commit_create(
        self,
        request: WarehouseCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_WAREHOUSE")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        warehouses = self.list_warehouses()
        timestamp = normalize_timestamp()
        warehouse = preview["preview"]["warehouse"]
        context = self._context("CREATE_WAREHOUSE", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=warehouse["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(warehouse, "created"),
            timestamp=timestamp,
        )
        record = {
            **warehouse,
            "created_at": timestamp,
            "created_by": request.actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": WAREHOUSE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._write_warehouses([*warehouses, record])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"warehouse": self._from_csv(self._to_csv(record))},
        )

    def preview_update(self, warehouse_id: str, request: WarehouseUpdateRequest) -> dict[str, Any]:
        warehouses = self._read_warehouses_without_mutation()
        current = self._find_warehouse(warehouses, warehouse_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Warehouse not found: {warehouse_id}")
        record = self._updated_record(current, request)
        return self._preview(
            action="UPDATE_WAREHOUSE",
            record=record,
            status_before=current["status"],
            request_summary={
                "warehouse_id": warehouse_id,
                **request.model_dump(),
                "allow_negative_stock": record["allow_negative_stock"],
            },
            validation_errors=self._validate_update(record),
        )

    def commit_update(
        self,
        warehouse_id: str,
        request: WarehouseUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_WAREHOUSE")
        preview = self.preview_update(warehouse_id, request)
        self._raise_for_invalid_preview(preview)

        warehouses = self.list_warehouses()
        current = self._find_warehouse(warehouses, warehouse_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Warehouse not found: {warehouse_id}")
        timestamp = normalize_timestamp()
        warehouse = preview["preview"]["warehouse"]
        context = self._context("UPDATE_WAREHOUSE", warehouse_id)
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=warehouse["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(warehouse, "updated"),
            timestamp=timestamp,
        )
        updated = {
            **warehouse,
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": WAREHOUSE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_warehouse(warehouses, warehouse_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"warehouse": self._from_csv(self._to_csv(updated))},
        )

    def preview_status_change(self, warehouse_id: str, request: WarehouseStatusRequest) -> dict[str, Any]:
        warehouses = self._read_warehouses_without_mutation()
        current = self._find_warehouse(warehouses, warehouse_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Warehouse not found: {warehouse_id}")
        target_status = request.status.strip()
        record = {**current, "status": target_status}
        return self._preview(
            action="CHANGE_WAREHOUSE_STATUS",
            record=record,
            status_before=current["status"],
            request_summary={"warehouse_id": warehouse_id, **request.model_dump()},
            validation_errors=self._validate_status_change(current, target_status),
        )

    def commit_status_change(
        self,
        warehouse_id: str,
        request: WarehouseStatusRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CHANGE_WAREHOUSE_STATUS")
        preview = self.preview_status_change(warehouse_id, request)
        self._raise_for_invalid_preview(preview)

        warehouses = self.list_warehouses()
        current = self._find_warehouse(warehouses, warehouse_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Warehouse not found: {warehouse_id}")
        timestamp = normalize_timestamp()
        warehouse = preview["preview"]["warehouse"]
        context = self._context("CHANGE_WAREHOUSE_STATUS", warehouse_id)
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=warehouse["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(warehouse, "status_changed"),
            timestamp=timestamp,
        )
        updated = {
            **warehouse,
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": WAREHOUSE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_warehouse(warehouses, warehouse_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"warehouse": self._from_csv(self._to_csv(updated))},
        )

    def _read_warehouses_without_mutation(self) -> list[dict[str, Any]]:
        if not self.warehouses_path.exists():
            return []
        return [self._from_csv(row) for row in read_erp_csv(self.warehouses_path)]

    def _write_warehouses(self, warehouses: list[dict[str, Any]]) -> None:
        write_erp_csv(self.warehouses_path, [self._to_csv(warehouse) for warehouse in warehouses], WAREHOUSE_FIELDS)

    def _replace_warehouse(
        self,
        warehouses: list[dict[str, Any]],
        warehouse_id: str,
        record: dict[str, Any],
    ) -> None:
        self._write_warehouses(
            [record if warehouse["warehouse_id"] == warehouse_id else warehouse for warehouse in warehouses]
        )

    def _find_warehouse(self, warehouses: list[dict[str, Any]], warehouse_id: str) -> dict[str, Any] | None:
        return next((warehouse for warehouse in warehouses if warehouse["warehouse_id"] == warehouse_id), None)

    def _find_by_code(self, warehouses: list[dict[str, Any]], warehouse_code: str) -> dict[str, Any] | None:
        normalized_code = warehouse_code.strip().lower()
        return next(
            (warehouse for warehouse in warehouses if warehouse["warehouse_code"].lower() == normalized_code),
            None,
        )

    def _find_warehouse_by_id_or_code(
        self,
        warehouses: list[dict[str, Any]],
        warehouse_id_or_code: str,
    ) -> dict[str, Any] | None:
        lookup = warehouse_id_or_code.strip().lower()
        if not lookup:
            return None
        return next(
            (
                warehouse
                for warehouse in warehouses
                if warehouse["warehouse_id"].lower() == lookup or warehouse["warehouse_code"].lower() == lookup
            ),
            None,
        )

    def _new_record(self, request: WarehouseCreateRequest) -> dict[str, Any]:
        warehouse_code = request.warehouse_code.strip().upper()
        allow_negative_stock = self._parse_bool(request.allow_negative_stock)
        return {
            "warehouse_id": self._warehouse_id(warehouse_code),
            "warehouse_code": warehouse_code,
            "warehouse_name": request.warehouse_name.strip(),
            "warehouse_type": request.warehouse_type.strip() or "Main",
            "site_code": request.site_code.strip().upper(),
            "status": request.status.strip() or "Draft",
            "manager": request.manager.strip(),
            "address_line1": request.address_line1.strip(),
            "address_line2": request.address_line2.strip(),
            "city": request.city.strip(),
            "state": request.state.strip(),
            "postal_code": request.postal_code.strip(),
            "country": request.country.strip().upper(),
            "allow_negative_stock": bool(allow_negative_stock),
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": WAREHOUSE_WORKFLOW,
            "source_operation_id": "",
            "_allow_negative_stock_valid": allow_negative_stock is not None,
        }

    def _updated_record(self, current: dict[str, Any], request: WarehouseUpdateRequest) -> dict[str, Any]:
        allow_negative_stock = self._parse_bool(request.allow_negative_stock)
        return {
            **current,
            "warehouse_name": request.warehouse_name.strip(),
            "warehouse_type": request.warehouse_type.strip() or "Main",
            "site_code": request.site_code.strip().upper(),
            "manager": request.manager.strip(),
            "address_line1": request.address_line1.strip(),
            "address_line2": request.address_line2.strip(),
            "city": request.city.strip(),
            "state": request.state.strip(),
            "postal_code": request.postal_code.strip(),
            "country": request.country.strip().upper(),
            "allow_negative_stock": bool(allow_negative_stock),
            "_allow_negative_stock_valid": allow_negative_stock is not None,
        }

    def _validate_create(self, record: dict[str, Any], warehouses: list[dict[str, Any]]) -> list[dict[str, Any]]:
        errors = self._validate_warehouse(record)
        if record["warehouse_code"] and self._find_by_code(warehouses, record["warehouse_code"]):
            errors.append(
                validation_error(
                    field="warehouse_code",
                    code="duplicate",
                    message="Warehouse code must be unique.",
                    value=record["warehouse_code"],
                )
            )
        return errors

    def _validate_update(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        return self._validate_warehouse(record)

    def _validate_warehouse(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["warehouse_code", "warehouse_name", "warehouse_type", "site_code", "country"]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        if record.get("warehouse_type") not in WAREHOUSE_TYPES:
            errors.append(
                validation_error(
                    field="warehouse_type",
                    code="unsupported_warehouse_type",
                    message="Warehouse type must be Main, Distribution, Production, Quarantine, Service, or Virtual.",
                    value=record.get("warehouse_type", ""),
                )
            )
        errors.extend(self._validate_status(record["status"]))
        if not record.get("_allow_negative_stock_valid", True):
            errors.append(
                validation_error(
                    field="allow_negative_stock",
                    code="invalid_boolean",
                    message="Allow negative stock must be boolean-compatible.",
                    value=record.get("allow_negative_stock", ""),
                )
            )
        return errors

    def _validate_status(self, status: str) -> list[dict[str, Any]]:
        if status not in WAREHOUSE_STATUSES:
            return [
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Active, Blocked, Inactive, or Retired.",
                    value=status,
                )
            ]
        return []

    def _validate_status_change(self, current: dict[str, Any], target_status: str) -> list[dict[str, Any]]:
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
        if errors:
            return errors
        if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
            message = f"Cannot transition warehouse from {current_status} to {target_status}."
            if current_status == "Inactive" and target_status == "Active":
                message = "Inactive warehouses require a future explicit reactivation workflow before returning to Active."
            if current_status == "Retired":
                message = "Retired warehouses are terminal until a future explicit reactivation workflow is implemented."
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message=message,
                    value=target_status,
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
        public_record = self._public_record(record)
        return build_preview_response(
            context=self._context(action, record["warehouse_id"]),
            request_summary=request_summary,
            preview_payload={
                "warehouse": public_record,
                "status_before": status_before,
                "status_after": public_record["status"],
                "transaction_eligible_after_commit": public_record["status"] in TRANSACTION_ELIGIBLE_STATUSES,
            },
            impact_summary={
                "records_to_write": 1 if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "inventory_transactions": "future_workflow",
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
            workflow=WAREHOUSE_WORKFLOW,
            action=action,
            record_type="warehouse",
            record_id=record_id,
        )

    def _warehouse_id(self, warehouse_code: str) -> str:
        safe_code = "".join(ch if ch.isalnum() else "-" for ch in warehouse_code.upper()).strip("-")
        return f"WH-{safe_code or 'WAREHOUSE'}"

    def _create_request_summary(self, request: WarehouseCreateRequest, record: dict[str, Any]) -> dict[str, Any]:
        return {**request.model_dump(), "allow_negative_stock": record["allow_negative_stock"]}

    def _result_summary(self, warehouse: dict[str, Any], operation: str) -> dict[str, Any]:
        return {
            "warehouse_code": warehouse["warehouse_code"],
            "warehouse_type": warehouse["warehouse_type"],
            "operation": operation,
            "status_after": warehouse["status"],
            "transaction_eligible": warehouse["status"] in TRANSACTION_ELIGIBLE_STATUSES,
            "allow_negative_stock": warehouse["allow_negative_stock"],
        }

    def _parse_bool(self, value: Any) -> bool | None:
        if isinstance(value, bool):
            return value
        if value is None:
            return None
        normalized = str(value).strip().lower()
        if normalized in TRUE_VALUES:
            return True
        if normalized in FALSE_VALUES:
            return False
        return None

    def _public_record(self, record: dict[str, Any]) -> dict[str, Any]:
        return {field: record.get(field, "") for field in WAREHOUSE_FIELDS} | {
            "allow_negative_stock": bool(record.get("allow_negative_stock")),
            "transaction_eligible": record.get("status") in TRANSACTION_ELIGIBLE_STATUSES,
        }

    def _from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = {field: row.get(field, "") for field in WAREHOUSE_FIELDS}
        normalized["allow_negative_stock"] = str(normalized["allow_negative_stock"]).lower() == "true"
        normalized["transaction_eligible"] = normalized["status"] in TRANSACTION_ELIGIBLE_STATUSES
        return normalized

    def _to_csv(self, warehouse: dict[str, Any]) -> dict[str, str]:
        return {
            field: (
                "true"
                if warehouse.get(field) is True
                else "false"
                if warehouse.get(field) is False
                else str(warehouse.get(field, ""))
            )
            for field in WAREHOUSE_FIELDS
        }
