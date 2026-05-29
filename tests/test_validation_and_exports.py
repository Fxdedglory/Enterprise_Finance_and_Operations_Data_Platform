from __future__ import annotations

import json
from pathlib import Path

from scripts.export_source_batches import export_source_batches
from scripts.generate_incremental_events import generate_incremental_events
from scripts.generate_seed_data import generate_seed_data
from scripts.validate_erp_data import validate_erp_data


def test_validation_passes_for_generated_seed_data(tmp_path: Path) -> None:
    generate_seed_data(tmp_path, seed=42, scale=1)

    assert validate_erp_data(tmp_path) == []


def test_export_batch_writes_manifest_and_monitoring_files(tmp_path: Path) -> None:
    generate_seed_data(tmp_path, seed=42, scale=1)

    batch_root = export_source_batches(tmp_path, batch_id="test_batch")
    manifest = json.loads((batch_root / "manifest.json").read_text(encoding="utf-8"))

    assert manifest["batch_id"] == "test_batch"
    assert manifest["extraction_batch_id"] == "test_batch"
    assert manifest["total_row_count"] > 0
    assert all(entry["checksum_sha256"] for entry in manifest["tables"])
    assert (batch_root / "monitoring" / "source_freshness.csv").exists()
    assert (batch_root / "monitoring" / "schema_drift_events.csv").exists()


def test_incremental_generation_writes_drift_and_quality_examples(tmp_path: Path) -> None:
    batch_root = generate_incremental_events(tmp_path, "2026-05-28", seed=42)

    assert (batch_root / "netsuite" / "invoices.csv").exists()
    assert (batch_root / "sap_hana" / "inventory_movements.csv").exists()
    assert (batch_root / "manifest.json").exists()
    assert (batch_root / "monitoring" / "schema_drift_events.csv").exists()
    assert (batch_root / "monitoring" / "data_quality_issues.csv").exists()
