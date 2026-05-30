from __future__ import annotations

from pathlib import Path

from scripts.export_to_parquet_lake import export_to_parquet_lake
from scripts.generate_seed_data import generate_seed_data
from scripts.validate_parquet_lake import validate_parquet_lake


def test_erp_parquet_lake_export_and_validation(tmp_path: Path) -> None:
    output_root = tmp_path / "synthetic"
    lake_root = tmp_path / "datalake"
    generate_seed_data(output_root, seed=42, profile="demo")

    manifest = export_to_parquet_lake(
        output_root=output_root,
        lake_root=lake_root,
        batch_id="erp_parquet_test",
        source_system="erp",
    )
    validation = validate_parquet_lake(lake_root, source_system="erp", batch_id="erp_parquet_test")

    assert manifest["file_count"] > 0
    assert manifest["row_count"] > 0
    assert validation["status"] == "passed"
    assert validation["checked_row_count"] == manifest["row_count"]
