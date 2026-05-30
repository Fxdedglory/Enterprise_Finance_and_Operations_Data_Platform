"""Export ERP simulator CSV data to a partitioned Parquet lake layout."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.simulator_common import utc_now, write_json  # noqa: E402

REQUIRED_METADATA_COLUMNS = [
    "source_system",
    "source_table",
    "source_record_id",
    "source_created_at",
    "source_updated_at",
    "extraction_batch_id",
    "generated_at",
    "extraction_date",
    "is_deleted",
    "operation_type",
]

SOURCE_DIRS = ["netsuite", "sap_hana"]


def _pyarrow() -> tuple[Any, Any]:
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - dependency guard.
        raise SystemExit("pyarrow is required for Parquet export. Run: pip install -r requirements.txt") from exc
    return pa, pq


def _read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return list(reader), list(reader.fieldnames or [])


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_partition(value: str) -> str:
    return value.replace("\\", "_").replace("/", "_").replace(":", "").replace(" ", "_")


def _infer_extraction_date(rows: list[dict[str, str]], fallback: str) -> str:
    values = [
        row.get("generated_at") or row.get("extracted_at") or row.get("source_updated_at") or row.get("updated_at")
        for row in rows
    ]
    for value in values:
        if value:
            return value[:10]
    return fallback


def _normalize_rows(
    rows: list[dict[str, str]],
    *,
    table_name: str,
    source_system: str,
    extraction_batch_id: str,
    generated_at: str,
    extraction_date: str,
) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    for idx, row in enumerate(rows, start=1):
        item = {key: "" if value is None else str(value) for key, value in row.items()}
        original_source = item.get("source_system", "")
        if original_source and original_source != source_system:
            item.setdefault("source_subsystem", original_source)
        item["source_system"] = source_system
        item["source_table"] = table_name
        item["source_record_id"] = item.get("source_record_id") or item.get("source_primary_key") or f"{table_name}-{idx}"
        item["source_created_at"] = item.get("source_created_at") or item.get("created_at") or generated_at
        item["source_updated_at"] = item.get("source_updated_at") or item.get("updated_at") or generated_at
        item["extraction_batch_id"] = extraction_batch_id
        item["generated_at"] = item.get("generated_at") or generated_at
        item["extraction_date"] = extraction_date
        item["is_deleted"] = item.get("is_deleted") or "false"
        item["operation_type"] = item.get("operation_type") or ("delete" if item["is_deleted"].lower() == "true" else "snapshot")
        normalized.append(item)
    return normalized


def _candidate_csv_files(output_root: Path, export_root: Path | None, batch_id: str | None, input_mode: str) -> list[Path]:
    if input_mode in {"auto", "batch"} and export_root and batch_id:
        batch_root = export_root / batch_id
        if batch_root.exists():
            return [
                path
                for path in sorted(batch_root.glob("**/*.csv"))
                if path.parent.name != "monitoring" and path.name != "manifest.csv"
            ]
        if input_mode == "batch":
            raise FileNotFoundError(f"Export batch not found: {batch_root}")
    return [path for source_dir in SOURCE_DIRS for path in sorted((output_root / source_dir).glob("*.csv"))]


def export_to_parquet_lake(
    *,
    output_root: Path,
    lake_root: Path,
    export_root: Path | None = None,
    batch_id: str | None = None,
    source_system: str = "erp",
    input_mode: str = "auto",
    compression: str = "snappy",
) -> dict[str, Any]:
    pa, pq = _pyarrow()
    generated_at = utc_now()
    extraction_batch_id = batch_id or f"parquet_{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}"
    fallback_date = date.today().isoformat()
    files: list[dict[str, Any]] = []

    for csv_path in _candidate_csv_files(output_root, export_root, batch_id, input_mode):
        table_name = csv_path.stem
        rows, headers = _read_csv(csv_path)
        extraction_date = _infer_extraction_date(rows, fallback_date)
        normalized = _normalize_rows(
            rows,
            table_name=table_name,
            source_system=source_system,
            extraction_batch_id=extraction_batch_id,
            generated_at=generated_at,
            extraction_date=extraction_date,
        )
        fieldnames = list(dict.fromkeys([*headers, *REQUIRED_METADATA_COLUMNS, "source_subsystem"]))
        data = {field: [row.get(field, "") for row in normalized] for field in fieldnames}
        table = pa.table(data)
        parquet_path = (
            lake_root
            / "bronze"
            / f"source_system={_safe_partition(source_system)}"
            / f"source_table={_safe_partition(table_name)}"
            / f"extraction_date={extraction_date}"
            / f"extraction_batch_id={_safe_partition(extraction_batch_id)}"
            / "part-00000.parquet"
        )
        parquet_path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(table, parquet_path, compression=compression)

        schema_path = lake_root / "_schemas" / f"source_system={_safe_partition(source_system)}" / f"source_table={_safe_partition(table_name)}.json"
        write_json(
            schema_path,
            {
                "source_system": source_system,
                "source_table": table_name,
                "fields": [{"name": field.name, "type": str(field.type)} for field in table.schema],
                "generated_at": generated_at,
            },
        )
        files.append(
            {
                "source_table": table_name,
                "source_csv": str(csv_path),
                "parquet_path": str(parquet_path),
                "schema_path": str(schema_path),
                "row_count": table.num_rows,
                "checksum_sha256": _sha256(parquet_path),
                "compression": compression,
                "extraction_date": extraction_date,
            }
        )

    manifest = {
        "source_system": source_system,
        "extraction_batch_id": extraction_batch_id,
        "generated_at": generated_at,
        "lake_root": str(lake_root),
        "layout": "bronze/source_system/source_table/extraction_date/extraction_batch_id",
        "file_count": len(files),
        "row_count": sum(file["row_count"] for file in files),
        "files": files,
        "required_metadata_columns": REQUIRED_METADATA_COLUMNS,
    }
    manifest_path = (
        lake_root
        / "manifests"
        / f"source_system={_safe_partition(source_system)}"
        / f"extraction_date={date.today().isoformat()}"
        / f"{_safe_partition(extraction_batch_id)}.json"
    )
    write_json(manifest_path, manifest)
    manifest["manifest_path"] = str(manifest_path)
    write_json(manifest_path, manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--export-root", type=Path, default=None)
    parser.add_argument("--lake-root", type=Path, required=True)
    parser.add_argument("--batch-id", default=None)
    parser.add_argument("--source-system", default="erp")
    parser.add_argument("--input-mode", choices=["auto", "batch", "source"], default="auto")
    parser.add_argument("--compression", default="snappy")
    args = parser.parse_args()

    manifest = export_to_parquet_lake(
        output_root=args.output_root,
        export_root=args.export_root,
        lake_root=args.lake_root,
        batch_id=args.batch_id,
        source_system=args.source_system,
        input_mode=args.input_mode,
        compression=args.compression,
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
