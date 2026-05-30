"""Generate a small incremental source batch with update, delete, and drift examples."""

from __future__ import annotations

import argparse
import hashlib
import os
import random
import sys
from datetime import date, timedelta
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.simulator_common import (  # noqa: E402
    METADATA_FIELDS,
    read_csv,
    row_count,
    utc_now,
    with_metadata,
    write_csv,
    write_json,
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _manifest_entry(
    *,
    batch_id: str,
    generated_at: str,
    source_system: str,
    source_table: str,
    path: Path,
) -> dict[str, object]:
    return {
        "extraction_batch_id": batch_id,
        "source_system": source_system,
        "source_table": source_table,
        "file_path": path.as_posix(),
        "row_count": row_count(path),
        "generated_at": generated_at,
        "checksum_sha256": _sha256(path),
    }


def _read_optional_csv(path: Path) -> list[dict[str, str]]:
    return read_csv(path) if path.exists() else []


def generate_incremental_events(
    output_root: Path,
    business_date: str | None = None,
    seed: int = 42,
    export_root: Path | None = None,
    batch_suffix: str | None = None,
    scale: int = 1,
) -> Path:
    rng = random.Random(seed + 2400)
    business_date = business_date or next_incremental_business_date(output_root)
    scale = max(1, min(scale, 250))
    suffix = f"-{batch_suffix.replace(':', '').replace(' ', '_')}" if batch_suffix else ""
    batch_id = f"incremental-{business_date.replace('-', '')}{suffix}"
    batch_root = (export_root or output_root / "exports") / batch_id
    extracted_at = utc_now()
    customers = _read_optional_csv(output_root / "netsuite" / "customers.csv")
    sales_orders = _read_optional_csv(output_root / "netsuite" / "sales_orders.csv")
    plants = _read_optional_csv(output_root / "sap_hana" / "plants.csv")
    storage_locations = _read_optional_csv(output_root / "sap_hana" / "storage_locations.csv")
    materials = _read_optional_csv(output_root / "sap_hana" / "material_master.csv")
    batches = _read_optional_csv(output_root / "sap_hana" / "batches_lots.csv")

    invoice_updates = []
    for idx in range(scale):
        customer = rng.choice(customers) if customers else {"customer_id": "CUST-1001"}
        sales_order = rng.choice(sales_orders) if sales_orders else {"sales_order_id": "SO-100000"}
        subtotal = round(rng.uniform(7500, 32500), 2)
        tax = round(subtotal * 0.03, 2)
        invoice_updates.append(
            {
                "invoice_id": f"INV-LATE-{business_date.replace('-', '')}-{idx + 1:04d}",
                "transaction_id": f"NS-TXN-LATE-{business_date.replace('-', '')}-{idx + 1:04d}",
                "sales_order_id": sales_order["sales_order_id"],
                "customer_id": customer["customer_id"],
                "invoice_number": f"INV-LATE-ADJ-{idx + 1:04d}",
                "invoice_date": business_date,
                "due_date": business_date,
                "invoice_status": "Open",
                "currency": customer.get("currency", "USD") or "USD",
                "subtotal_amount": f"{subtotal:.2f}",
                "tax_amount": f"{tax:.2f}",
                "total_amount": f"{subtotal + tax:.2f}",
                "amount_remaining": f"{subtotal + tax:.2f}",
                "late_arriving_flag": "true",
            }
        )
    invoices = with_metadata(
        invoice_updates,
        source_system="NETSUITE_ERP",
        source_table="invoices",
        primary_key_field="invoice_id",
        batch_id=batch_id,
        extracted_at=extracted_at,
    )
    invoices_path = batch_root / "netsuite" / "invoices.csv"
    write_csv(invoices_path, invoices)

    movement_updates = []
    for idx in range(scale):
        plant = rng.choice(plants) if plants else {"plant_id": "PLT-001"}
        plant_locations = [row for row in storage_locations if row.get("plant_id") == plant["plant_id"]]
        storage = rng.choice(plant_locations or storage_locations) if storage_locations else {"storage_location_id": "PLT-001-BLK"}
        material = rng.choice(materials) if materials else {"material_id": "MAT-ALLO-001"}
        batch_candidates = [row for row in batches if row.get("material_id") == material["material_id"]]
        batch = rng.choice(batch_candidates or batches) if batches else {"batch_id": "BATCH-000001"}
        qty = rng.randint(1, 8)
        movement_updates.append(
            {
                "inventory_movement_id": f"IM-LATE-{business_date.replace('-', '')}-{idx + 1:04d}",
                "movement_document_number": f"MV-LATE-ADJ-{idx + 1:04d}",
                "movement_line_number": "1",
                "movement_type": "343",
                "movement_date": business_date,
                "plant_id": plant["plant_id"],
                "storage_location_id": storage["storage_location_id"],
                "material_id": material["material_id"],
                "batch_id": batch["batch_id"],
                "quantity": str(qty),
                "uom_code": "EA",
                "debit_credit_indicator": "Credit",
                "valuation_amount": f"{qty * rng.uniform(650, 1450):.2f}",
                "currency": plant.get("currency", "USD") or "USD",
                "reference_document_type": "Quality Hold",
                "reference_document_id": f"NC-INCREMENTAL-{idx + 1:04d}",
            }
        )
    movements = with_metadata(
        movement_updates,
        source_system="SAP_HANA_OPERATIONS",
        source_table="inventory_movements",
        primary_key_field="inventory_movement_id",
        batch_id=batch_id,
        extracted_at=extracted_at,
    )
    movements_path = batch_root / "sap_hana" / "inventory_movements.csv"
    write_csv(movements_path, movements)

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
    drift_path = batch_root / "monitoring" / "schema_drift_events.csv"
    write_csv(drift_path, drift_rows, drift_headers)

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
            "source_primary_key": movement_updates[0]["inventory_movement_id"],
            "issue_type": "quality_hold_inventory_move",
            "severity": "medium",
            "detected_at": extracted_at,
            "status": "open",
            "description": "Simulated quality hold transfer for downstream monitoring.",
        }
    ]
    issues_path = batch_root / "monitoring" / "data_quality_issues.csv"
    write_csv(issues_path, issue_rows, quality_headers)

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
    freshness_path = batch_root / "monitoring" / "source_freshness.csv"
    write_csv(freshness_path, freshness_rows, freshness_headers)

    table_entries = [
        _manifest_entry(
            batch_id=batch_id,
            generated_at=extracted_at,
            source_system="NETSUITE_ERP",
            source_table="invoices",
            path=invoices_path,
        ),
        _manifest_entry(
            batch_id=batch_id,
            generated_at=extracted_at,
            source_system="SAP_HANA_OPERATIONS",
            source_table="inventory_movements",
            path=movements_path,
        ),
        _manifest_entry(
            batch_id=batch_id,
            generated_at=extracted_at,
            source_system="SIMULATOR_CONTROL",
            source_table="schema_drift_events",
            path=drift_path,
        ),
        _manifest_entry(
            batch_id=batch_id,
            generated_at=extracted_at,
            source_system="SIMULATOR_CONTROL",
            source_table="data_quality_issues",
            path=issues_path,
        ),
        _manifest_entry(
            batch_id=batch_id,
            generated_at=extracted_at,
            source_system="SIMULATOR_CONTROL",
            source_table="source_freshness",
            path=freshness_path,
        ),
    ]
    manifest = [
        {
            "batch_id": batch_id,
            "extraction_batch_id": batch_id,
            "business_date": business_date,
            "generated_at": extracted_at,
            "source_system_count": "2",
            "row_count": str(len(invoices) + len(movements)),
            "metadata_fields": ",".join(METADATA_FIELDS),
            "incremental_scale": str(scale),
            "watermark_source": "latest source_updated_at/generated_at plus one day",
        }
    ]
    write_csv(batch_root / "manifest.csv", manifest)
    write_json(
        batch_root / "manifest.json",
        {
            "batch_id": batch_id,
            "extraction_batch_id": batch_id,
            "business_date": business_date,
            "generated_at": extracted_at,
            "incremental_scale": scale,
            "watermark_strategy": "uses supplied business_date or next day after latest generated/source_updated watermark",
            "tables": table_entries,
            "total_row_count": sum(int(entry["row_count"]) for entry in table_entries),
        },
    )
    return batch_root


def next_incremental_business_date(output_root: Path) -> str:
    watermarks: list[date] = []
    for path in output_root.glob("*/*.csv"):
        if "exports" in path.parts or path.parent.name == "simulator_control":
            continue
        for row in read_csv(path):
            value = row.get("source_updated_at") or row.get("updated_at") or row.get("generated_at")
            if not value:
                continue
            try:
                watermarks.append(date.fromisoformat(value[:10]))
            except ValueError:
                continue
    latest = max(watermarks, default=date.today())
    return (latest + timedelta(days=1)).isoformat()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--export-root", type=Path, default=None)
    parser.add_argument("--business-date", default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scale", type=int, default=1)
    args = parser.parse_args()

    export_root = args.export_root or Path(
        os.getenv("SIMULATOR_EXPORT_ROOT", str(args.output_root / "exports"))
    )
    batch_root = generate_incremental_events(
        args.output_root,
        args.business_date,
        seed=args.seed,
        export_root=export_root,
        scale=args.scale,
    )
    print(f"incremental batch: {batch_root}")


if __name__ == "__main__":
    main()
