from __future__ import annotations

import json
from pathlib import Path

from scripts.generation_service import (
    get_generation_status,
    read_generation_runs,
    run_incremental_cycle,
    run_seed_cycle,
    run_validation_cycle,
)


def test_seed_cycle_records_run_status_and_validation(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    export_root = tmp_path / "exports"

    run = run_seed_cycle(data_root, seed=42, scale=1, export_root=export_root)
    status = get_generation_status(data_root)
    runs = read_generation_runs(data_root)
    validation = run_validation_cycle(data_root)

    assert run["status"] == "succeeded"
    assert run["validation_status"] == "passed"
    assert runs[0]["generation_run_id"] == run["generation_run_id"]
    assert status["last_run"]["generation_run_id"] == run["generation_run_id"]
    assert validation["status"] == "passed"


def test_incremental_cycle_writes_batch_manifest_with_checksums(tmp_path: Path) -> None:
    data_root = tmp_path / "synthetic"
    export_root = tmp_path / "exports"
    run_seed_cycle(data_root, seed=42, scale=1, export_root=export_root)

    run = run_incremental_cycle(
        data_root,
        business_date="2026-05-28",
        seed=42,
        export_root=export_root,
        batch_suffix="test-cycle",
    )
    manifest = json.loads((Path(run["batch_path"]) / "manifest.json").read_text(encoding="utf-8"))

    assert run["status"] == "succeeded"
    assert manifest["extraction_batch_id"].startswith("incremental-20260528")
    assert manifest["tables"]
    assert all(entry["checksum_sha256"] for entry in manifest["tables"])
