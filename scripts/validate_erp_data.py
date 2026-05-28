"""Validate generated ERP simulator source data."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.simulator_common import METADATA_FIELDS, read_csv  # noqa: E402

EXPECTED_TABLES = {
    "netsuite": [
        "subsidiaries",
        "accounting_periods",
        "chart_of_accounts",
        "departments",
        "classes",
        "locations",
        "customers",
        "vendors",
        "items",
        "transactions",
        "transaction_lines",
        "journal_entries",
        "journal_entry_lines",
        "sales_orders",
        "sales_order_lines",
        "invoices",
        "invoice_lines",
        "payments",
        "purchase_orders",
        "purchase_order_lines",
        "vendor_bills",
        "vendor_bill_lines",
        "budget_versions",
        "forecast_versions",
        "budget_actuals",
        "fiscal_close_status",
    ],
    "sap_hana": [
        "plants",
        "storage_locations",
        "material_master",
        "units_of_measure",
        "batches_lots",
        "work_centers",
        "routings",
        "routing_operations",
        "production_orders",
        "production_order_operations",
        "goods_receipts",
        "goods_issues",
        "inventory_movements",
        "inspection_lots",
        "quality_results",
        "nonconformance_events",
        "cost_centers",
        "profit_centers",
        "material_cost_records",
        "site_operations_status",
    ],
}

RELATIONSHIPS = [
    ("netsuite", "transaction_lines", "transaction_id", "transactions", "transaction_id"),
    ("netsuite", "sales_order_lines", "sales_order_id", "sales_orders", "sales_order_id"),
    ("netsuite", "invoice_lines", "invoice_id", "invoices", "invoice_id"),
    ("netsuite", "payments", "invoice_id", "invoices", "invoice_id"),
    ("netsuite", "purchase_order_lines", "purchase_order_id", "purchase_orders", "purchase_order_id"),
    ("netsuite", "vendor_bill_lines", "vendor_bill_id", "vendor_bills", "vendor_bill_id"),
    ("sap_hana", "storage_locations", "plant_id", "plants", "plant_id"),
    ("sap_hana", "batches_lots", "material_id", "material_master", "material_id"),
    ("sap_hana", "production_orders", "material_id", "material_master", "material_id"),
    ("sap_hana", "production_order_operations", "production_order_id", "production_orders", "production_order_id"),
    ("sap_hana", "inventory_movements", "material_id", "material_master", "material_id"),
    ("sap_hana", "quality_results", "inspection_lot_id", "inspection_lots", "inspection_lot_id"),
]


def _load_table(output_root: Path, source: str, table: str) -> list[dict[str, str]]:
    return read_csv(output_root / source / f"{table}.csv")


def validate_erp_data(output_root: Path) -> list[str]:
    issues: list[str] = []
    loaded: dict[tuple[str, str], list[dict[str, str]]] = {}

    for source, tables in EXPECTED_TABLES.items():
        for table in tables:
            path = output_root / source / f"{table}.csv"
            if not path.exists():
                issues.append(f"missing table: {source}.{table}")
                continue
            rows = read_csv(path)
            loaded[(source, table)] = rows
            if not rows:
                issues.append(f"empty table: {source}.{table}")
                continue
            missing_metadata = [field for field in METADATA_FIELDS if field not in rows[0]]
            if missing_metadata:
                issues.append(f"{source}.{table} missing metadata fields: {missing_metadata}")

    for source, child_table, child_field, parent_table, parent_field in RELATIONSHIPS:
        child_rows = loaded.get((source, child_table), [])
        parent_rows = loaded.get((source, parent_table), [])
        if not child_rows or not parent_rows:
            continue
        parent_keys = {row[parent_field] for row in parent_rows}
        bad_keys = sorted(
            {
                row.get(child_field, "")
                for row in child_rows
                if row.get(child_field, "") and row.get(child_field, "") not in parent_keys
            }
        )
        if bad_keys:
            issues.append(
                f"{source}.{child_table}.{child_field} has orphaned keys: {bad_keys[:5]}"
            )

    invoices = loaded.get(("netsuite", "invoices"), [])
    for row in invoices:
        total = float(row["total_amount"])
        if total < 0:
            issues.append(f"negative invoice amount: {row['invoice_id']}")
        if row["due_date"] < row["invoice_date"]:
            issues.append(f"invoice due date before invoice date: {row['invoice_id']}")

    production_orders = loaded.get(("sap_hana", "production_orders"), [])
    for row in production_orders:
        planned = max(float(row["planned_quantity"]), 1)
        actual = float(row["actual_good_quantity"])
        if actual / planned < 0.65:
            issues.append(f"production yield below threshold: {row['production_order_id']}")

    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path("data/synthetic"))
    args = parser.parse_args()

    issues = validate_erp_data(args.output_root)
    if issues:
        print("ERP simulator validation failed:")
        for issue in issues:
            print(f"- {issue}")
        raise SystemExit(1)

    print("ERP simulator validation passed.")


if __name__ == "__main__":
    main()
