"""Generate a small incremental source batch with update, delete, and drift examples."""

from __future__ import annotations

import argparse
import os
import random
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.simulator_common import (  # noqa: E402
    METADATA_FIELDS,
    utc_now,
    with_metadata,
    write_csv,
)


def generate_incremental_events(
    output_root: Path,
    business_date: str,
    seed: int = 42,
    export_root: Path | None = None,
) -> Path:
    rng = random.Random(seed + 2400)
    batch_id = f"incremental-{business_date.replace('-', '')}"
    batch_root = (export_root or output_root / "exports") / batch_id
    extracted_at = utc_now()

    invoice_update = {
        "invoice_id": f"INV-LATE-{rng.randint(1000, 9999)}",
        "transaction_id": f"NS-TXN-LATE-{rng.randint(1000, 9999)}",
        "sales_order_id": "SO-100000",
        "customer_id": "CUST-1001",
        "invoice_number": "INV-LATE-ADJ",
        "invoice_date": business_date,
        "due_date": business_date,
        "invoice_status": "Open",
        "currency": "USD",
        "subtotal_amount": "12500.00",
        "tax_amount": "375.00",
        "total_amount": "12875.00",
        "amount_remaining": "12875.00",
        "late_arriving_flag": "true",
    }
    invoices = with_metadata(
        [invoice_update],
        source_system="NETSUITE_ERP",
        source_table="invoices",
        primary_key_field="invoice_id",
        batch_id=batch_id,
        extracted_at=extracted_at,
    )
    write_csv(batch_root / "netsuite" / "invoices.csv", invoices)

    movement = {
        "inventory_movement_id": f"IM-LATE-{rng.randint(1000, 9999)}",
        "movement_document_number": "MV-LATE-ADJ",
        "movement_line_number": "1",
        "movement_type": "343",
        "movement_date": business_date,
        "plant_id": "PLT-001",
        "storage_location_id": "PLT-001-BLK",
        "material_id": "MAT-ALLO-001",
        "batch_id": "BATCH-000001",
        "quantity": "3",
        "uom_code": "EA",
        "debit_credit_indicator": "Credit",
        "valuation_amount": "2150.00",
        "currency": "USD",
        "reference_document_type": "Quality Hold",
        "reference_document_id": "NC-INCREMENTAL",
    }
    movements = with_metadata(
        [movement],
        source_system="SAP_HANA_OPERATIONS",
        source_table="inventory_movements",
        primary_key_field="inventory_movement_id",
        batch_id=batch_id,
        extracted_at=extracted_at,
    )
    write_csv(batch_root / "sap_hana" / "inventory_movements.csv", movements)

    drift_headers = [
        "schema_drift_event_id",
        "source_system",
        "source_table",
        "field_name",
        "drift_type",
        "detected_at",
        "effective_batch_id",
        "severity",
        "description",
    ]
    drift_rows = [
        {
            "schema_drift_event_id": f"DRIFT-{business_date.replace('-', '')}-001",
            "source_system": "NETSUITE_ERP",
            "source_table": "invoices",
            "field_name": "late_arriving_flag",
            "drift_type": "new_nullable_column",
            "detected_at": extracted_at,
            "effective_batch_id": batch_id,
            "severity": "low",
            "description": "Simulated late-arriving invoice flag added to source export.",
        }
    ]
    write_csv(batch_root / "monitoring" / "schema_drift_events.csv", drift_rows, drift_headers)

    quality_headers = [
        "data_quality_issue_id",
        "source_system",
        "source_table",
        "source_primary_key",
        "issue_type",
        "severity",
        "detected_at",
        "status",
        "description",
    ]
    issue_rows = [
        {
            "data_quality_issue_id": f"DQ-{business_date.replace('-', '')}-001",
            "source_system": "SAP_HANA_OPERATIONS",
            "source_table": "inventory_movements",
            "source_primary_key": movement["inventory_movement_id"],
            "issue_type": "quality_hold_inventory_move",
            "severity": "medium",
            "detected_at": extracted_at,
            "status": "open",
            "description": "Simulated quality hold transfer for downstream monitoring.",
        }
    ]
    write_csv(batch_root / "monitoring" / "data_quality_issues.csv", issue_rows, quality_headers)

    freshness_headers = ["source_system", "source_table", "max_updated_at", "extracted_at", "status"]
    freshness_rows = [
        {
            "source_system": "NETSUITE_ERP",
            "source_table": "invoices",
            "max_updated_at": invoices[0]["updated_at"],
            "extracted_at": extracted_at,
            "status": "fresh",
        },
        {
            "source_system": "SAP_HANA_OPERATIONS",
            "source_table": "inventory_movements",
            "max_updated_at": movements[0]["updated_at"],
            "extracted_at": extracted_at,
            "status": "fresh",
        },
    ]
    write_csv(batch_root / "monitoring" / "source_freshness.csv", freshness_rows, freshness_headers)

    manifest = [
        {
            "batch_id": batch_id,
            "business_date": business_date,
            "generated_at": extracted_at,
            "source_system_count": "2",
            "row_count": str(len(invoices) + len(movements)),
            "metadata_fields": ",".join(METADATA_FIELDS),
        }
    ]
    write_csv(batch_root / "manifest.csv", manifest)
    return batch_root


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--export-root", type=Path, default=None)
    parser.add_argument("--business-date", required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    export_root = args.export_root or Path(
        os.getenv("SIMULATOR_EXPORT_ROOT", str(args.output_root / "exports"))
    )
    batch_root = generate_incremental_events(
        args.output_root,
        args.business_date,
        seed=args.seed,
        export_root=export_root,
    )
    print(f"incremental batch: {batch_root}")


if __name__ == "__main__":
    main()
