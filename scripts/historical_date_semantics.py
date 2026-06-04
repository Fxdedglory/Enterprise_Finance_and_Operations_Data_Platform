"""Apply business-date semantics to generated ERP historical seed data."""

from __future__ import annotations

from calendar import monthrange
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from scripts.simulator_common import read_csv, write_csv, write_json


NETSUITE_DATE_FIELDS: dict[str, list[str]] = {
    "sales_orders": ["order_date"],
    "invoices": ["invoice_date"],
    "payments": ["payment_date"],
    "purchase_orders": ["po_date"],
    "vendor_bills": ["bill_date"],
    "transactions": ["transaction_date", "posting_date"],
    "budget_versions": ["approved_at"],
    "forecast_versions": ["submitted_at"],
}

NETSUITE_OFFSET_FIELDS: dict[str, dict[str, int]] = {
    "sales_orders": {"requested_ship_date": 14},
    "invoices": {"due_date": 30},
    "purchase_orders": {"expected_receipt_date": 21},
    "vendor_bills": {"due_date": 30},
}

SAP_DATE_FIELDS: dict[str, list[str]] = {
    "production_orders": ["planned_start_date", "actual_start_at"],
    "production_order_operations": ["planned_start_at", "actual_start_at"],
    "goods_receipts": ["receipt_date"],
    "goods_issues": ["issue_date"],
    "inventory_movements": ["movement_date"],
    "inspection_lots": ["lot_created_at"],
    "quality_results": ["recorded_at"],
    "nonconformance_events": ["detected_at"],
    "site_operations_status": ["status_date"],
    "material_cost_records": ["effective_date"],
    "routings": ["effective_start_date"],
}

SAP_OFFSET_FIELDS: dict[str, dict[str, int]] = {
    "production_orders": {"planned_finish_date": 7, "actual_finish_at": 8},
    "production_order_operations": {"planned_finish_at": 1, "actual_finish_at": 1},
    "inspection_lots": {"usage_decision_at": 3},
    "batches_lots": {"expiration_date": 365},
}

TIMESTAMP_FIELDS = {
    "approved_at",
    "submitted_at",
    "actual_start_at",
    "actual_finish_at",
    "planned_start_at",
    "planned_finish_at",
    "lot_created_at",
    "usage_decision_at",
    "recorded_at",
    "detected_at",
}


def _month_starts(start_date: date, end_date: date) -> list[date]:
    current = date(start_date.year, start_date.month, 1)
    months: list[date] = []
    while current <= end_date:
        months.append(current)
        current = date(current.year + (current.month // 12), (current.month % 12) + 1, 1)
    return months


def _end_of_month(value: date) -> date:
    return date(value.year, value.month, monthrange(value.year, value.month)[1])


def _spread_date(index: int, count: int, start_date: date, end_date: date) -> date:
    if count <= 1:
        return start_date
    total_days = max((end_date - start_date).days, 0)
    return start_date + timedelta(days=round(index * total_days / (count - 1)))


def _format_date(value: date, *, timestamp: bool = False, hour: int = 9) -> str:
    if timestamp:
        return (
            datetime.combine(value, datetime.min.time(), tzinfo=UTC)
            .replace(hour=hour)
            .isoformat()
            .replace("+00:00", "Z")
        )
    return value.isoformat()


def _apply_date_fields(rows: list[dict[str, str]], fields: list[str], start_date: date, end_date: date) -> None:
    count = len(rows)
    for index, row in enumerate(rows):
        business_date = _spread_date(index, count, start_date, end_date)
        for field in fields:
            if field in row:
                row[field] = _format_date(business_date, timestamp=field in TIMESTAMP_FIELDS, hour=8 + index % 8)


def _apply_offset_fields(rows: list[dict[str, str]], offsets: dict[str, int]) -> None:
    for row in rows:
        anchor_value = (
            row.get("transaction_date")
            or row.get("order_date")
            or row.get("invoice_date")
            or row.get("po_date")
            or row.get("bill_date")
            or row.get("planned_start_date")
            or row.get("planned_start_at", "")[:10]
            or row.get("actual_start_at", "")[:10]
            or row.get("lot_created_at", "")[:10]
            or row.get("manufacture_date")
            or row.get("effective_start_date")
        )
        if not anchor_value:
            continue
        anchor = date.fromisoformat(anchor_value[:10])
        for field, days in offsets.items():
            if field in row:
                row[field] = _format_date(anchor + timedelta(days=days), timestamp=field in TIMESTAMP_FIELDS, hour=17)


def _rewrite_accounting_periods(root: Path, start_date: date, end_date: date) -> list[dict[str, str]]:
    path = root / "netsuite" / "accounting_periods.csv"
    existing = read_csv(path)
    template = existing[0] if existing else {}
    periods: list[dict[str, str]] = []
    for month_start in _month_starts(start_date, end_date):
        period_id = f"PER-{month_start.year}-{month_start.month:02d}"
        period_end = min(_end_of_month(month_start), end_date)
        row = {key: "" for key in template}
        row.update(template)
        row.update(
            {
                "accounting_period_id": period_id,
                "fiscal_year": str(month_start.year),
                "period_name": f"{month_start.year}-{month_start.month:02d}",
                "period_start_date": max(month_start, start_date).isoformat(),
                "period_end_date": period_end.isoformat(),
                "period_status": "Closed" if period_end < end_date else "Open",
                "closed_at": _format_date(period_end + timedelta(days=5), timestamp=True, hour=18)
                if period_end < end_date
                else "",
                "source_primary_key": period_id,
                "source_record_id": period_id,
            }
        )
        periods.append(row)
    if periods:
        write_csv(path, periods, list(periods[0].keys()))
    return periods


def _period_id_for(value: str) -> str:
    parsed = date.fromisoformat(value[:10])
    return f"PER-{parsed.year}-{parsed.month:02d}"


def _rewrite_csv(path: Path, fields: list[str], offsets: dict[str, int], start_date: date, end_date: date) -> dict[str, Any]:
    rows = read_csv(path)
    if not rows:
        return {"table": path.stem, "row_count": 0, "fields": fields, "status": "empty"}
    _apply_date_fields(rows, fields, start_date, end_date)
    _apply_offset_fields(rows, offsets)
    for row in rows:
        if "accounting_period_id" in row:
            anchor = row.get("transaction_date") or row.get("invoice_date") or row.get("bill_date")
            if anchor:
                row["accounting_period_id"] = _period_id_for(anchor)
        if "fiscal_period" in row:
            anchor = row.get("movement_date") or row.get("effective_date") or row.get("status_date")
            if anchor:
                row["fiscal_period"] = anchor[:7]
        if "manufacture_date" in row and "created_at" in row:
            row["manufacture_date"] = row["created_at"][:10]
    write_csv(path, rows, list(rows[0].keys()))
    all_fields = [*fields, *offsets.keys()]
    observed = [row[field][:10] for row in rows for field in all_fields if row.get(field)]
    return {
        "table": path.stem,
        "row_count": len(rows),
        "fields": all_fields,
        "earliest_date": min(observed) if observed else None,
        "latest_date": max(observed) if observed else None,
        "status": "updated",
    }


def apply_historical_date_semantics(root: Path, start_date: date, end_date: date, batch_id: str) -> dict[str, Any]:
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date")

    periods = _rewrite_accounting_periods(root, start_date, end_date)
    tables: list[dict[str, Any]] = [
        {
            "table": "accounting_periods",
            "row_count": len(periods),
            "fields": ["period_start_date", "period_end_date"],
            "earliest_date": start_date.isoformat(),
            "latest_date": end_date.isoformat(),
            "status": "updated",
        }
    ]
    for table, fields in NETSUITE_DATE_FIELDS.items():
        tables.append(
            _rewrite_csv(
                root / "netsuite" / f"{table}.csv",
                fields,
                NETSUITE_OFFSET_FIELDS.get(table, {}),
                start_date,
                end_date,
            )
        )
    for table, fields in SAP_DATE_FIELDS.items():
        tables.append(
            _rewrite_csv(
                root / "sap_hana" / f"{table}.csv",
                fields,
                SAP_OFFSET_FIELDS.get(table, {}),
                start_date,
                end_date,
            )
        )

    manifest = {
        "batch_id": batch_id,
        "source_system": "erp",
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "strategy": "business_dates_spread_across_requested_window",
        "tables": tables,
    }
    write_json(root / "simulator_control" / "historical_semantics_manifest.json", manifest)
    return manifest
