"""Inventory Valuation report service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.backend.erp_cycle_counts import CYCLE_COUNT_FIELDS, CYCLE_COUNT_LINE_FIELDS
from app.backend.erp_inventory import ITEM_FIELDS, WAREHOUSE_FIELDS
from app.backend.erp_inventory_transactions import (
    TRANSACTION_HEADER_FIELDS,
    TRANSACTION_LINE_FIELDS,
)
from app.backend.erp_workflow import ERP_DATA_ROOT, normalize_timestamp, read_erp_csv

ZERO_QUANTITY = Decimal("0")
ZERO_MONEY = Decimal("0.00")
STANDARD_COST_BASIS = "Standard Cost"


@dataclass(frozen=True)
class InventoryValuationFilters:
    as_of_date: str = ""
    item_id: str = ""
    item_number: str = ""
    warehouse_id: str = ""
    warehouse_code: str = ""
    category: str = ""
    item_type: str = ""
    valuation_method: str = ""
    include_zero_quantity: bool = False


class InventoryValuationService:
    def __init__(
        self,
        *,
        items_path: Path = ERP_DATA_ROOT / "items.csv",
        warehouses_path: Path = ERP_DATA_ROOT / "warehouses.csv",
        transactions_path: Path = ERP_DATA_ROOT / "inventory_transactions.csv",
        transaction_lines_path: Path = ERP_DATA_ROOT / "inventory_transaction_lines.csv",
        cycle_counts_path: Path = ERP_DATA_ROOT / "cycle_counts.csv",
        cycle_count_lines_path: Path = ERP_DATA_ROOT / "cycle_count_lines.csv",
    ) -> None:
        self.items_path = items_path
        self.warehouses_path = warehouses_path
        self.transactions_path = transactions_path
        self.transaction_lines_path = transaction_lines_path
        self.cycle_counts_path = cycle_counts_path
        self.cycle_count_lines_path = cycle_count_lines_path

    def build_report(self, filters: InventoryValuationFilters | None = None) -> dict[str, Any]:
        active_filters = filters or InventoryValuationFilters()
        self._validate_filters(active_filters)

        items = self._read_items()
        warehouses = self._read_warehouses()
        headers = self._read_headers()
        lines = self._read_lines()
        self._read_cycle_count_references()

        item_by_id = {item["item_id"]: item for item in items}
        item_by_number = {item["item_number"].lower(): item for item in items}
        warehouse_by_id = {warehouse["warehouse_id"]: warehouse for warehouse in warehouses}
        warehouse_by_code = {warehouse["warehouse_code"].lower(): warehouse for warehouse in warehouses}
        posted_headers = {
            header["inventory_transaction_id"]: header
            for header in headers
            if header["status"] == "Posted" and self._header_matches_filters(header, active_filters)
        }

        grouped: dict[tuple[str, str], dict[str, Any]] = {}
        for line in lines:
            header = posted_headers.get(line["inventory_transaction_id"])
            if not header:
                continue
            item = self._resolve_item(line, item_by_id, item_by_number)
            if not item or not self._item_matches_filters(item, active_filters):
                continue
            for effect in self._line_stock_effect(header, line, item, warehouse_by_id, warehouse_by_code):
                warehouse = effect["warehouse"]
                if not warehouse or not self._warehouse_matches_filters(warehouse, active_filters):
                    continue
                key = (item["item_id"], warehouse["warehouse_id"])
                row = grouped.setdefault(key, self._empty_row(item, warehouse))
                row["quantity_on_hand_value"] += effect["quantity_delta"]
                row["has_cycle_count_effect"] = row["has_cycle_count_effect"] or effect["cycle_count_effect"]
                self._capture_last_transaction(row, header)

        if active_filters.include_zero_quantity:
            self._add_zero_quantity_rows(grouped, items, warehouses, active_filters)

        rows = [
            self._finalize_row(row)
            for row in grouped.values()
            if active_filters.include_zero_quantity or row["quantity_on_hand_value"] != ZERO_QUANTITY
        ]
        rows.sort(key=lambda row: (row["item_number"], row["warehouse_code"]))
        totals = self._totals(rows)
        return {
            "report": "Inventory Valuation",
            "status": "ok",
            "rows": rows,
            "total_quantity_on_hand": totals["total_quantity_on_hand"],
            "total_inventory_value": totals["total_inventory_value"],
            "row_count": len(rows),
            "item_count": len({row["item_id"] for row in rows}),
            "warehouse_count": len({row["warehouse_id"] for row in rows}),
            "missing_cost_count": sum(1 for row in rows if row["has_missing_cost"]),
            "generated_at": normalize_timestamp(),
            "as_of_date": active_filters.as_of_date,
            "filters_applied": self._filters_applied(active_filters),
            "valuation_method_basis": STANDARD_COST_BASIS,
        }

    def _read_items(self) -> list[dict[str, Any]]:
        return [self._normalize_item(row) for row in read_erp_csv(self.items_path)]

    def _read_warehouses(self) -> list[dict[str, Any]]:
        return [self._normalize_warehouse(row) for row in read_erp_csv(self.warehouses_path)]

    def _read_headers(self) -> list[dict[str, str]]:
        return [self._normalize(row, TRANSACTION_HEADER_FIELDS) for row in read_erp_csv(self.transactions_path)]

    def _read_lines(self) -> list[dict[str, str]]:
        return [self._normalize(row, TRANSACTION_LINE_FIELDS) for row in read_erp_csv(self.transaction_lines_path)]

    def _read_cycle_count_references(self) -> None:
        # Read-only touchpoint for future variance drill-through. Quantity impact is already captured
        # through posted adjustment transactions created by the Cycle Counts workflow.
        for row in read_erp_csv(self.cycle_counts_path):
            self._normalize(row, CYCLE_COUNT_FIELDS)
        for row in read_erp_csv(self.cycle_count_lines_path):
            self._normalize(row, CYCLE_COUNT_LINE_FIELDS)

    def _validate_filters(self, filters: InventoryValuationFilters) -> None:
        if filters.as_of_date and self._parse_date(filters.as_of_date) is None:
            raise HTTPException(
                status_code=422,
                detail={
                    "field": "as_of_date",
                    "code": "invalid_date",
                    "message": "As Of Date must use YYYY-MM-DD.",
                },
            )

    def _header_matches_filters(self, header: dict[str, str], filters: InventoryValuationFilters) -> bool:
        as_of_date = self._parse_date(filters.as_of_date)
        if as_of_date:
            transaction_date = self._parse_date(header["transaction_date"])
            if transaction_date is None or transaction_date > as_of_date:
                return False
        return True

    def _item_matches_filters(self, item: dict[str, Any], filters: InventoryValuationFilters) -> bool:
        if not item["track_inventory"]:
            return False
        if filters.item_id and item["item_id"].lower() != filters.item_id.lower():
            return False
        if filters.item_number and item["item_number"].lower() != filters.item_number.lower():
            return False
        if filters.category and item["category"].lower() != filters.category.lower():
            return False
        if filters.item_type and item["item_type"].lower() != filters.item_type.lower():
            return False
        if filters.valuation_method and item["valuation_method"].lower() != filters.valuation_method.lower():
            return False
        return True

    def _warehouse_matches_filters(self, warehouse: dict[str, Any], filters: InventoryValuationFilters) -> bool:
        if filters.warehouse_id and warehouse["warehouse_id"].lower() != filters.warehouse_id.lower():
            return False
        if filters.warehouse_code and warehouse["warehouse_code"].lower() != filters.warehouse_code.lower():
            return False
        return True

    def _resolve_item(
        self,
        line: dict[str, str],
        item_by_id: dict[str, dict[str, Any]],
        item_by_number: dict[str, dict[str, Any]],
    ) -> dict[str, Any] | None:
        return item_by_id.get(line["item_id"]) or item_by_number.get(line["item_number"].lower())

    def _resolve_warehouse(
        self,
        warehouse_id_or_code: str,
        warehouse_by_id: dict[str, dict[str, Any]],
        warehouse_by_code: dict[str, dict[str, Any]],
    ) -> dict[str, Any] | None:
        if not warehouse_id_or_code:
            return None
        return warehouse_by_id.get(warehouse_id_or_code) or warehouse_by_code.get(warehouse_id_or_code.lower())

    def _line_stock_effect(
        self,
        header: dict[str, str],
        line: dict[str, str],
        item: dict[str, Any],
        warehouse_by_id: dict[str, dict[str, Any]],
        warehouse_by_code: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        quantity = self._parse_decimal(line["quantity"]) or ZERO_QUANTITY
        cycle_count_effect = header["source_document_type"].lower() == "cycle count"
        effects: list[dict[str, Any]] = []

        def add_effect(warehouse_id_or_code: str, quantity_delta: Decimal) -> None:
            warehouse = self._resolve_warehouse(warehouse_id_or_code, warehouse_by_id, warehouse_by_code)
            effects.append(
                {
                    "item": item,
                    "warehouse": warehouse,
                    "quantity_delta": quantity_delta,
                    "cycle_count_effect": cycle_count_effect,
                }
            )

        if header["transaction_type"] == "Receipt":
            add_effect(line["destination_warehouse_id"] or line["destination_warehouse_code"], quantity)
        elif header["transaction_type"] == "Issue":
            add_effect(line["source_warehouse_id"] or line["source_warehouse_code"], -quantity)
        elif header["transaction_type"] == "Transfer":
            add_effect(line["source_warehouse_id"] or line["source_warehouse_code"], -quantity)
            add_effect(line["destination_warehouse_id"] or line["destination_warehouse_code"], quantity)
        elif header["transaction_type"] == "Adjustment" and line["movement_direction"] == "Decrease":
            add_effect(line["source_warehouse_id"] or line["source_warehouse_code"], -quantity)
        elif header["transaction_type"] == "Adjustment":
            add_effect(line["destination_warehouse_id"] or line["destination_warehouse_code"], quantity)
        return effects

    def _add_zero_quantity_rows(
        self,
        grouped: dict[tuple[str, str], dict[str, Any]],
        items: list[dict[str, Any]],
        warehouses: list[dict[str, Any]],
        filters: InventoryValuationFilters,
    ) -> None:
        matching_items = [item for item in items if self._item_matches_filters(item, filters)]
        matching_warehouses = [warehouse for warehouse in warehouses if self._warehouse_matches_filters(warehouse, filters)]
        for item in matching_items:
            for warehouse in matching_warehouses:
                grouped.setdefault((item["item_id"], warehouse["warehouse_id"]), self._empty_row(item, warehouse))

    def _empty_row(self, item: dict[str, Any], warehouse: dict[str, Any]) -> dict[str, Any]:
        return {
            "item": item,
            "warehouse": warehouse,
            "quantity_on_hand_value": ZERO_QUANTITY,
            "last_transaction_date": "",
            "last_transaction_number": "",
            "has_cycle_count_effect": False,
        }

    def _capture_last_transaction(self, row: dict[str, Any], header: dict[str, str]) -> None:
        current_key = (row["last_transaction_date"], row["last_transaction_number"])
        candidate_key = (header["transaction_date"], header["transaction_number"])
        if candidate_key > current_key:
            row["last_transaction_date"] = header["transaction_date"]
            row["last_transaction_number"] = header["transaction_number"]

    def _finalize_row(self, row: dict[str, Any]) -> dict[str, Any]:
        item = row["item"]
        warehouse = row["warehouse"]
        quantity: Decimal = row["quantity_on_hand_value"]
        unit_cost = self._parse_money(item.get("standard_cost", ""))
        has_missing_cost = unit_cost is None
        valuation_cost = unit_cost or ZERO_MONEY
        inventory_value = quantity * valuation_cost
        return {
            "item_id": item["item_id"],
            "item_number": item["item_number"],
            "item_name": item["item_name"],
            "item_type": item["item_type"],
            "category": item["category"],
            "uom": item["uom"],
            "valuation_method": item["valuation_method"],
            "warehouse_id": warehouse["warehouse_id"],
            "warehouse_code": warehouse["warehouse_code"],
            "warehouse_name": warehouse["warehouse_name"],
            "quantity_on_hand": self._format_quantity(quantity),
            "unit_cost": self._format_money(valuation_cost),
            "inventory_value": self._format_money(inventory_value),
            "last_transaction_date": row["last_transaction_date"],
            "last_transaction_number": row["last_transaction_number"],
            "has_missing_cost": has_missing_cost,
            "valuation_note": self._valuation_note(item, has_missing_cost, row["has_cycle_count_effect"]),
        }

    def _valuation_note(self, item: dict[str, Any], has_missing_cost: bool, has_cycle_count_effect: bool) -> str:
        notes = []
        if has_missing_cost:
            notes.append("Missing standard cost; valued at 0.00 until Item Master is corrected.")
        elif item["valuation_method"] and item["valuation_method"] != STANDARD_COST_BASIS:
            notes.append("Standard Cost report basis; Average Cost and FIFO operational costing are future work.")
        else:
            notes.append("Standard Cost valuation.")
        if has_cycle_count_effect:
            notes.append("Cycle Count adjustments are reflected through posted inventory adjustment transactions.")
        return " ".join(notes)

    def _totals(self, rows: list[dict[str, Any]]) -> dict[str, str]:
        total_quantity = sum((self._parse_decimal(row["quantity_on_hand"]) or ZERO_QUANTITY for row in rows), ZERO_QUANTITY)
        total_value = sum((self._parse_money(row["inventory_value"]) or ZERO_MONEY for row in rows), ZERO_MONEY)
        return {
            "total_quantity_on_hand": self._format_quantity(total_quantity),
            "total_inventory_value": self._format_money(total_value),
        }

    def _filters_applied(self, filters: InventoryValuationFilters) -> dict[str, Any]:
        applied = {}
        for field in [
            "as_of_date",
            "item_id",
            "item_number",
            "warehouse_id",
            "warehouse_code",
            "category",
            "item_type",
            "valuation_method",
        ]:
            value = getattr(filters, field)
            if value:
                applied[field] = value
        if filters.include_zero_quantity:
            applied["include_zero_quantity"] = True
        return applied

    def _normalize_item(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = self._normalize(row, ITEM_FIELDS)
        normalized["track_inventory"] = normalized["track_inventory"].lower() == "true"
        return normalized

    def _normalize_warehouse(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = self._normalize(row, WAREHOUSE_FIELDS)
        normalized["allow_negative_stock"] = normalized["allow_negative_stock"].lower() == "true"
        return normalized

    def _normalize(self, row: dict[str, str], fields: list[str]) -> dict[str, str]:
        return {field: str(row.get(field, "")) for field in fields}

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
        return parsed.quantize(ZERO_MONEY)

    def _format_quantity(self, value: Decimal) -> str:
        if value == ZERO_QUANTITY:
            return "0"
        return format(value.normalize(), "f")

    def _format_money(self, value: Decimal) -> str:
        return format(value.quantize(ZERO_MONEY), "f")

    def _parse_date(self, value: str) -> date | None:
        if not value:
            return None
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
