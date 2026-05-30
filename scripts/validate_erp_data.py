"""Validate generated ERP simulator source data."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.simulator_common import METADATA_FIELDS, SITES, read_csv  # noqa: E402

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
    ("netsuite", "transactions", "subsidiary_id", "subsidiaries", "subsidiary_id"),
    ("netsuite", "transactions", "accounting_period_id", "accounting_periods", "accounting_period_id"),
    ("netsuite", "transaction_lines", "account_id", "chart_of_accounts", "account_id"),
    ("netsuite", "sales_order_lines", "sales_order_id", "sales_orders", "sales_order_id"),
    ("netsuite", "sales_order_lines", "item_id", "items", "item_id"),
    ("netsuite", "sales_orders", "customer_id", "customers", "customer_id"),
    ("netsuite", "invoices", "sales_order_id", "sales_orders", "sales_order_id"),
    ("netsuite", "invoices", "customer_id", "customers", "customer_id"),
    ("netsuite", "invoice_lines", "invoice_id", "invoices", "invoice_id"),
    ("netsuite", "invoice_lines", "item_id", "items", "item_id"),
    ("netsuite", "payments", "invoice_id", "invoices", "invoice_id"),
    ("netsuite", "purchase_orders", "vendor_id", "vendors", "vendor_id"),
    ("netsuite", "purchase_order_lines", "purchase_order_id", "purchase_orders", "purchase_order_id"),
    ("netsuite", "purchase_order_lines", "item_id", "items", "item_id"),
    ("netsuite", "vendor_bills", "purchase_order_id", "purchase_orders", "purchase_order_id"),
    ("netsuite", "vendor_bills", "vendor_id", "vendors", "vendor_id"),
    ("netsuite", "vendor_bill_lines", "vendor_bill_id", "vendor_bills", "vendor_bill_id"),
    ("netsuite", "vendor_bill_lines", "item_id", "items", "item_id"),
    ("sap_hana", "storage_locations", "plant_id", "plants", "plant_id"),
    ("sap_hana", "batches_lots", "material_id", "material_master", "material_id"),
    ("sap_hana", "batches_lots", "plant_id", "plants", "plant_id"),
    ("sap_hana", "work_centers", "plant_id", "plants", "plant_id"),
    ("sap_hana", "routings", "material_id", "material_master", "material_id"),
    ("sap_hana", "routings", "plant_id", "plants", "plant_id"),
    ("sap_hana", "routing_operations", "routing_id", "routings", "routing_id"),
    ("sap_hana", "production_orders", "material_id", "material_master", "material_id"),
    ("sap_hana", "production_orders", "batch_id", "batches_lots", "batch_id"),
    ("sap_hana", "production_orders", "routing_id", "routings", "routing_id"),
    ("sap_hana", "production_orders", "cost_center_id", "cost_centers", "cost_center_id"),
    ("sap_hana", "production_orders", "profit_center_id", "profit_centers", "profit_center_id"),
    ("sap_hana", "production_order_operations", "production_order_id", "production_orders", "production_order_id"),
    ("sap_hana", "production_order_operations", "routing_operation_id", "routing_operations", "routing_operation_id"),
    ("sap_hana", "goods_receipts", "production_order_id", "production_orders", "production_order_id"),
    ("sap_hana", "goods_issues", "production_order_id", "production_orders", "production_order_id"),
    ("sap_hana", "inventory_movements", "material_id", "material_master", "material_id"),
    ("sap_hana", "inventory_movements", "batch_id", "batches_lots", "batch_id"),
    ("sap_hana", "inventory_movements", "plant_id", "plants", "plant_id"),
    ("sap_hana", "inspection_lots", "batch_id", "batches_lots", "batch_id"),
    ("sap_hana", "quality_results", "inspection_lot_id", "inspection_lots", "inspection_lot_id"),
    ("sap_hana", "nonconformance_events", "inspection_lot_id", "inspection_lots", "inspection_lot_id"),
    ("sap_hana", "nonconformance_events", "production_order_id", "production_orders", "production_order_id"),
]


def _load_table(output_root: Path, source: str, table: str) -> list[dict[str, str]]:
    return read_csv(output_root / source / f"{table}.csv")


def validate_erp_data(
    output_root: Path,
    *,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[str]:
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
            seen_source_records: set[str] = set()
            duplicate_source_records: set[str] = set()
            for row in rows:
                source_record_id = row.get("source_record_id") or row.get("source_primary_key")
                if not source_record_id:
                    issues.append(f"{source}.{table} row missing source_record_id/source_primary_key")
                    continue
                if source_record_id in seen_source_records:
                    duplicate_source_records.add(source_record_id)
                seen_source_records.add(source_record_id)
                for field in ["source_created_at", "source_updated_at"]:
                    if field in row and row[field]:
                        if start_date and row[field][:10] < start_date:
                            issues.append(f"{source}.{table}.{field} before configured range: {source_record_id}")
                        if end_date and row[field][:10] > end_date:
                            issues.append(f"{source}.{table}.{field} after configured range: {source_record_id}")
            if duplicate_source_records:
                issues.append(
                    f"{source}.{table} duplicate source_record_id values: {sorted(duplicate_source_records)[:5]}"
                )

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
    invoice_lines = loaded.get(("netsuite", "invoice_lines"), [])
    transaction_lines = loaded.get(("netsuite", "transaction_lines"), [])
    sap_materials = {row["material_id"] for row in loaded.get(("sap_hana", "material_master"), [])}
    sap_batches = {row["batch_id"] for row in loaded.get(("sap_hana", "batches_lots"), [])}
    sap_plants = {row["plant_id"] for row in loaded.get(("sap_hana", "plants"), [])}
    conformed_sites = {row["site_id"] for row in SITES}
    netsuite_locations = loaded.get(("netsuite", "locations"), [])
    sap_plant_rows = loaded.get(("sap_hana", "plants"), [])

    netsuite_site_ids = {row["site_id"] for row in netsuite_locations}
    netsuite_location_ids = {row["location_id"] for row in netsuite_locations}
    sap_site_ids = {row["site_id"] for row in sap_plant_rows}
    if netsuite_site_ids != conformed_sites:
        issues.append(
            "NetSuite locations do not match conformed site ids: "
            f"missing={sorted(conformed_sites - netsuite_site_ids)} extra={sorted(netsuite_site_ids - conformed_sites)}"
        )
    if sap_site_ids != conformed_sites:
        issues.append(
            "SAP plants do not match conformed site ids: "
            f"missing={sorted(conformed_sites - sap_site_ids)} extra={sorted(sap_site_ids - conformed_sites)}"
        )

    invoice_line_totals: dict[str, float] = {}
    for line in invoice_lines:
        invoice_line_totals[line["invoice_id"]] = invoice_line_totals.get(line["invoice_id"], 0.0) + float(
            line["extended_amount"]
        )

    for row in invoices:
        total = float(row["total_amount"])
        subtotal = float(row["subtotal_amount"])
        tax = float(row["tax_amount"])
        if total < 0:
            issues.append(f"negative invoice amount: {row['invoice_id']}")
        if row["due_date"] < row["invoice_date"]:
            issues.append(f"invoice due date before invoice date: {row['invoice_id']}")
        if round(subtotal + tax, 2) != round(total, 2):
            issues.append(f"invoice total does not equal subtotal plus tax: {row['invoice_id']}")
        if round(invoice_line_totals.get(row["invoice_id"], 0.0), 2) != round(subtotal, 2):
            issues.append(f"invoice line subtotal mismatch: {row['invoice_id']}")

    for row in loaded.get(("netsuite", "sales_order_lines"), []) + invoice_lines:
        material_id = row.get("material_id", "")
        batch_id = row.get("batch_id", "")
        plant_id = row.get("fulfillment_plant_id", "")
        location_id = row.get("line_location_id") or row.get("location_id", "")
        if material_id and material_id not in sap_materials:
            issues.append(f"NetSuite line references missing SAP material: {material_id}")
        if batch_id and batch_id not in sap_batches:
            issues.append(f"NetSuite line references missing SAP batch: {batch_id}")
        if plant_id and plant_id not in sap_plants:
            issues.append(f"NetSuite line references missing SAP plant: {plant_id}")
        if location_id and location_id not in netsuite_location_ids:
            issues.append(f"NetSuite line references missing NetSuite location: {location_id}")

    lines_by_transaction: dict[str, list[dict[str, str]]] = {}
    for line in transaction_lines:
        lines_by_transaction.setdefault(line["transaction_id"], []).append(line)
    for transaction_id, lines in lines_by_transaction.items():
        debits = round(sum(float(line["debit_amount"]) for line in lines), 2)
        credits = round(sum(float(line["credit_amount"]) for line in lines), 2)
        if debits != credits:
            issues.append(f"unbalanced GL transaction {transaction_id}: debits {debits} credits {credits}")

    vendor_bill_lines = loaded.get(("netsuite", "vendor_bill_lines"), [])
    vendor_bill_line_totals: dict[str, float] = {}
    for line in vendor_bill_lines:
        vendor_bill_line_totals[line["vendor_bill_id"]] = vendor_bill_line_totals.get(
            line["vendor_bill_id"],
            0.0,
        ) + float(line["extended_cost"])
    for row in loaded.get(("netsuite", "vendor_bills"), []):
        if round(vendor_bill_line_totals.get(row["vendor_bill_id"], 0.0), 2) != round(
            float(row["subtotal_amount"]),
            2,
        ):
            issues.append(f"vendor bill line subtotal mismatch: {row['vendor_bill_id']}")

    production_orders = loaded.get(("sap_hana", "production_orders"), [])
    production_by_id = {row["production_order_id"]: row for row in production_orders}
    storage_locations = {
        row["storage_location_id"]: row for row in loaded.get(("sap_hana", "storage_locations"), [])
    }
    for row in production_orders:
        planned = max(float(row["planned_quantity"]), 1)
        actual = float(row["actual_good_quantity"])
        if actual / planned < 0.65:
            issues.append(f"production yield below threshold: {row['production_order_id']}")
        if row["planned_finish_date"] < row["planned_start_date"]:
            issues.append(f"production order finish before start: {row['production_order_id']}")
        if row["order_status"] in {"Technically Complete", "Closed"} and not row["actual_finish_at"]:
            issues.append(f"completed production order missing actual finish: {row['production_order_id']}")
        if float(row["scrap_quantity"]) + actual > planned:
            issues.append(f"production quantities exceed planned quantity: {row['production_order_id']}")

    operations_by_order: dict[str, list[dict[str, str]]] = {}
    for row in loaded.get(("sap_hana", "production_order_operations"), []):
        operations_by_order.setdefault(row["production_order_id"], []).append(row)
        if row["planned_finish_at"] < row["planned_start_at"]:
            issues.append(f"operation finish before start: {row['production_order_operation_id']}")
    for order_id, production_order in production_by_id.items():
        operations = operations_by_order.get(order_id, [])
        if len(operations) < 3:
            issues.append(f"production order has incomplete operation set: {order_id}")
        if production_order["order_status"] in {"Technically Complete", "Closed"} and any(
            operation["operation_status"] != "Complete" for operation in operations
        ):
            issues.append(f"completed production order has incomplete operations: {order_id}")

    goods_receipts_by_order: dict[str, float] = {}
    for row in loaded.get(("sap_hana", "goods_receipts"), []):
        goods_receipts_by_order[row["production_order_id"]] = goods_receipts_by_order.get(
            row["production_order_id"],
            0.0,
        ) + float(row["quantity"])
    for order_id, production_order in production_by_id.items():
        if production_order["order_status"] in {"Technically Complete", "Closed"} and round(
            goods_receipts_by_order.get(order_id, 0.0),
            2,
        ) != round(float(production_order["actual_good_quantity"]), 2):
            issues.append(f"goods receipt quantity mismatch for production order: {order_id}")

    movement_reference_orders = set()
    for row in loaded.get(("sap_hana", "inventory_movements"), []):
        if float(row["quantity"]) <= 0:
            issues.append(f"non-positive inventory movement quantity: {row['inventory_movement_id']}")
        storage_location = storage_locations.get(row["storage_location_id"])
        if storage_location and storage_location["plant_id"] != row["plant_id"]:
            issues.append(f"inventory movement plant/storage mismatch: {row['inventory_movement_id']}")
        if row["reference_document_type"] == "Production Order":
            if row["reference_document_id"] not in production_by_id:
                issues.append(f"inventory movement references missing production order: {row['inventory_movement_id']}")
            movement_reference_orders.add(row["reference_document_id"])
    for order_id in production_by_id:
        if order_id not in movement_reference_orders:
            issues.append(f"production order has no inventory movement: {order_id}")

    inspection_lots = loaded.get(("sap_hana", "inspection_lots"), [])
    lots_with_results = {row["inspection_lot_id"] for row in loaded.get(("sap_hana", "quality_results"), [])}
    lots_with_nonconformance = {
        row["inspection_lot_id"] for row in loaded.get(("sap_hana", "nonconformance_events"), [])
    }
    for row in inspection_lots:
        if row["inspection_lot_id"] not in lots_with_results:
            issues.append(f"inspection lot has no quality result: {row['inspection_lot_id']}")
        if row["usage_decision"] != "Accepted" and row["inspection_lot_id"] not in lots_with_nonconformance:
            issues.append(f"non-accepted inspection lot missing nonconformance: {row['inspection_lot_id']}")

    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--start-date", default=None)
    parser.add_argument("--end-date", default=None)
    args = parser.parse_args()

    issues = validate_erp_data(args.output_root, start_date=args.start_date, end_date=args.end_date)
    if issues:
        print("ERP simulator validation failed:")
        for issue in issues:
            print(f"- {issue}")
        raise SystemExit(1)

    print("ERP simulator validation passed.")


if __name__ == "__main__":
    main()
