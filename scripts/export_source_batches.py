"""Export current source-shaped simulator files into a batch folder."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.simulator_common import read_csv, row_count, write_csv  # noqa: E402

SOURCE_DIRS = ["netsuite", "sap_hana"]


def _watermarks(path: Path) -> tuple[str, str]:
    rows = read_csv(path)
    values = [row.get("updated_at", "") for row in rows if row.get("updated_at")]
    if not values:
        return "", ""
    return min(values), max(values)


def export_source_batches(
    output_root: Path,
    batch_id: str | None = None,
    export_root: Path | None = None,
) -> Path:
    generated_at = datetime.now(UTC).replace(microsecond=0).isoformat()
    batch_id = batch_id or f"batch_{generated_at.replace(':', '').replace('-', '')}"
    batch_root = (export_root or output_root / "exports") / batch_id
    batch_root.mkdir(parents=True, exist_ok=True)

    table_entries = []
    for source_dir in SOURCE_DIRS:
        source_path = output_root / source_dir
        if not source_path.exists():
            continue
        target_path = batch_root / source_dir
        target_path.mkdir(parents=True, exist_ok=True)
        for file_path in sorted(source_path.glob("*.csv")):
            shutil.copy2(file_path, target_path / file_path.name)
            min_updated_at, max_updated_at = _watermarks(file_path)
            table_entries.append(
                {
                    "source_system": "NETSUITE_ERP"
                    if source_dir == "netsuite"
                    else "SAP_HANA_OPERATIONS",
                    "source_table": file_path.stem,
                    "file_path": str((target_path / file_path.name).as_posix()),
                    "row_count": row_count(file_path),
                    "min_updated_at": min_updated_at,
                    "max_updated_at": max_updated_at,
                    "schema_version": "1.0",
                }
            )

    monitoring_dir = batch_root / "monitoring"
    monitoring_dir.mkdir(parents=True, exist_ok=True)
    freshness_rows = [
        {
            "source_system": entry["source_system"],
            "source_table": entry["source_table"],
            "max_updated_at": entry["max_updated_at"],
            "extracted_at": generated_at,
            "status": "fresh" if entry["row_count"] > 0 else "empty",
        }
        for entry in table_entries
    ]
    write_csv(
        monitoring_dir / "source_freshness.csv",
        freshness_rows,
        ["source_system", "source_table", "max_updated_at", "extracted_at", "status"],
    )
    write_csv(
        monitoring_dir / "schema_drift_events.csv",
        [],
        [
            "schema_drift_event_id",
            "source_system",
            "source_table",
            "field_name",
            "drift_type",
            "detected_at",
            "effective_batch_id",
            "severity",
            "description",
        ],
    )
    write_csv(
        monitoring_dir / "data_quality_issues.csv",
        [],
        [
            "data_quality_issue_id",
            "source_system",
            "source_table",
            "source_primary_key",
            "issue_type",
            "severity",
            "detected_at",
            "status",
            "description",
        ],
    )

    manifest = {
        "batch_id": batch_id,
        "generated_at": generated_at,
        "source_systems": SOURCE_DIRS,
        "tables": table_entries,
        "total_row_count": sum(entry["row_count"] for entry in table_entries),
    }
    (batch_root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return batch_root


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--export-root", type=Path, default=None)
    parser.add_argument("--batch-id")
    args = parser.parse_args()

    export_root = args.export_root or Path(
        os.getenv("SIMULATOR_EXPORT_ROOT", str(args.output_root / "exports"))
    )
    batch_root = export_source_batches(args.output_root, batch_id=args.batch_id, export_root=export_root)
    print(f"export batch: {batch_root}")


if __name__ == "__main__":
    main()
