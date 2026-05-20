"""dlt helpers for loading enterprise CSV extracts to Snowflake Bronze."""

from __future__ import annotations

import csv
import os
import uuid
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

import dlt
from dotenv import load_dotenv

from pipelines.common.run_logging import PipelineRunLogger

load_dotenv()


def _ensure_dlt_snowflake_env() -> None:
    """Map the platform .env contract into dlt's Snowflake config contract."""
    mappings = {
        "DESTINATION__SNOWFLAKE__CREDENTIALS__HOST": "SNOWFLAKE_ACCOUNT",
        "DESTINATION__SNOWFLAKE__CREDENTIALS__USERNAME": "SNOWFLAKE_USER",
        "DESTINATION__SNOWFLAKE__CREDENTIALS__PASSWORD": "SNOWFLAKE_PASSWORD",
        "DESTINATION__SNOWFLAKE__CREDENTIALS__DATABASE": "SNOWFLAKE_RAW_DATABASE",
        "DESTINATION__SNOWFLAKE__CREDENTIALS__WAREHOUSE": "SNOWFLAKE_WAREHOUSE",
        "DESTINATION__SNOWFLAKE__CREDENTIALS__ROLE": "SNOWFLAKE_ROLE",
    }
    for dlt_key, platform_key in mappings.items():
        if os.getenv(dlt_key):
            continue
        value = os.getenv(platform_key)
        if value:
            os.environ[dlt_key] = value


def _utc_iso() -> str:
    return datetime.now(UTC).replace(tzinfo=None).isoformat()


def validate_files(data_root: Path, table_files: dict[str, str]) -> None:
    missing = [str(data_root / relative_path) for relative_path in table_files.values() if not (data_root / relative_path).exists()]
    if missing:
        formatted = "\n".join(f"- {path}" for path in missing)
        raise FileNotFoundError(f"Missing source extracts:\n{formatted}")


def csv_resource(
    *,
    source_system: str,
    bronze_table_name: str,
    file_path: Path,
    batch_id: str,
) -> Iterable[dict[str, object]]:
    @dlt.resource(name=bronze_table_name, write_disposition="append")
    def _resource() -> Iterable[dict[str, object]]:
        ingested_at = _utc_iso()
        with file_path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            for row_number, row in enumerate(reader, start=1):
                yield {
                    **row,
                    "_source_system": source_system,
                    "_source_file": str(file_path),
                    "_source_row_number": row_number,
                    "_batch_id": batch_id,
                    "_ingested_at": ingested_at,
                }

    return _resource()


def count_csv_rows(path: Path) -> int:
    with path.open(newline="", encoding="utf-8") as handle:
        return max(sum(1 for _ in handle) - 1, 0)


def run_csv_ingestion(
    *,
    source_system: str,
    table_files: dict[str, str],
    pipeline_name: str,
    data_root: Path | None = None,
) -> int:
    data_root = data_root or Path(os.getenv("DATA_ROOT", "data/source"))
    batch_id = str(uuid.uuid4())
    logger = PipelineRunLogger(pipeline_name=pipeline_name, source_system=source_system)
    validate_files(data_root, table_files)
    logger.start()

    resources = []
    expected_rows = 0
    for bronze_table_name, relative_path in table_files.items():
        file_path = data_root / relative_path
        expected_rows += count_csv_rows(file_path)
        resources.append(
            csv_resource(
                source_system=source_system,
                bronze_table_name=bronze_table_name,
                file_path=file_path,
                batch_id=batch_id,
            )
        )

    try:
        _ensure_dlt_snowflake_env()
        pipeline = dlt.pipeline(
            pipeline_name=pipeline_name,
            destination="snowflake",
            dataset_name=os.getenv("SNOWFLAKE_SCHEMA", "BRONZE"),
        )
        load_info = pipeline.run(resources)
        logger.success(
            rows_loaded=expected_rows,
            metadata={
                "batch_id": batch_id,
                "dlt_load_ids": list(load_info.loads_ids) if getattr(load_info, "loads_ids", None) else [],
            },
        )
        return expected_rows
    except Exception as exc:
        logger.failure(exc)
        raise
