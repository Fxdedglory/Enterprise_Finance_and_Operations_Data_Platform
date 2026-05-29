"""PostgreSQL persistence helpers for the ERP simulator source database."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from scripts.generate_seed_data import generate_seed_data
from scripts.simulator_common import read_csv, row_count, utc_now, write_csv, write_json

SOURCE_NAMESPACES = ("netsuite", "sap_hana")
DDL_PATH = Path(__file__).resolve().parents[1] / "sql" / "source_ddl" / "postgresql_source_database.sql"


def database_url_from_env() -> str:
    return os.getenv("SIMULATOR_DATABASE_URL", "")


def create_database_engine(database_url: str | None = None) -> Engine:
    url = database_url or database_url_from_env()
    if not url:
        raise ValueError("SIMULATOR_DATABASE_URL is required for database-backed persistence.")
    return create_engine(url, pool_pre_ping=True, future=True)


def _require_postgresql(engine: Engine) -> None:
    if engine.dialect.name != "postgresql":
        raise ValueError("The simulator source database DDL currently targets PostgreSQL.")


def initialize_source_database(database_url: str | None = None, ddl_path: Path = DDL_PATH) -> None:
    engine = create_database_engine(database_url)
    _require_postgresql(engine)
    ddl_text = ddl_path.read_text(encoding="utf-8")
    statements = [statement.strip() for statement in ddl_text.split(";") if statement.strip()]
    with engine.begin() as connection:
        for statement in statements:
            connection.exec_driver_sql(statement)


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _parse_bool(value: str | None) -> bool:
    return str(value).lower() == "true"


def _source_record_params(namespace: str, source_table: str, row: dict[str, str]) -> dict[str, Any]:
    return {
        "source_namespace": namespace,
        "source_system": row.get("source_system", ""),
        "source_table": source_table,
        "source_primary_key": row.get("source_primary_key", ""),
        "source_record_hash": row.get("record_hash", ""),
        "ingestion_batch_id": row.get("ingestion_batch_id", ""),
        "extracted_at": _parse_datetime(row.get("extracted_at")),
        "created_at": _parse_datetime(row.get("created_at")),
        "updated_at": _parse_datetime(row.get("updated_at")),
        "is_deleted": _parse_bool(row.get("is_deleted")),
        "deleted_at": _parse_datetime(row.get("deleted_at")),
        "payload": json.dumps(row, sort_keys=True),
    }


def _iter_csv_tables(data_root: Path) -> Iterable[tuple[str, str, Path]]:
    for namespace in SOURCE_NAMESPACES:
        source_dir = data_root / namespace
        if not source_dir.exists():
            continue
        for path in sorted(source_dir.glob("*.csv")):
            yield namespace, path.stem, path


def load_seed_data_to_database(
    data_root: Path,
    *,
    database_url: str | None = None,
    generate_first: bool = False,
    seed: int = 42,
    scale: int = 1,
    truncate: bool = False,
) -> dict[str, Any]:
    if generate_first:
        generate_seed_data(data_root, seed=seed, scale=scale)

    initialize_source_database(database_url)
    engine = create_database_engine(database_url)
    started_at = utc_now()
    table_count = 0
    total_rows = 0
    insert_sql = text(
        """
        insert into simulator_source.source_records (
            source_namespace,
            source_system,
            source_table,
            source_primary_key,
            source_record_hash,
            ingestion_batch_id,
            extracted_at,
            created_at,
            updated_at,
            is_deleted,
            deleted_at,
            payload
        )
        values (
            :source_namespace,
            :source_system,
            :source_table,
            :source_primary_key,
            :source_record_hash,
            :ingestion_batch_id,
            :extracted_at,
            :created_at,
            :updated_at,
            :is_deleted,
            :deleted_at,
            cast(:payload as jsonb)
        )
        on conflict (source_namespace, source_table, source_primary_key)
        do update set
            source_system = excluded.source_system,
            source_record_hash = excluded.source_record_hash,
            ingestion_batch_id = excluded.ingestion_batch_id,
            extracted_at = excluded.extracted_at,
            created_at = excluded.created_at,
            updated_at = excluded.updated_at,
            is_deleted = excluded.is_deleted,
            deleted_at = excluded.deleted_at,
            payload = excluded.payload,
            loaded_at = now()
        """
    )
    with engine.begin() as connection:
        if truncate:
            connection.execute(text("truncate table simulator_source.source_records restart identity"))
        for namespace, source_table, csv_path in _iter_csv_tables(data_root):
            rows = read_csv(csv_path)
            if not rows:
                continue
            connection.execute(
                insert_sql,
                [_source_record_params(namespace, source_table, row) for row in rows],
            )
            table_count += 1
            total_rows += len(rows)
        connection.execute(
            text(
                """
                insert into simulator_source.database_load_runs (
                    source_batch_id,
                    data_root,
                    started_at,
                    finished_at,
                    status,
                    source_table_count,
                    row_count,
                    message
                )
                values (
                    :source_batch_id,
                    :data_root,
                    :started_at,
                    now(),
                    'succeeded',
                    :source_table_count,
                    :row_count,
                    :message
                )
                """
            ),
            {
                "source_batch_id": f"seed-{seed}-{scale}",
                "data_root": str(data_root),
                "started_at": _parse_datetime(started_at),
                "source_table_count": table_count,
                "row_count": total_rows,
                "message": "Loaded generated seed CSV data into PostgreSQL source_records.",
            },
        )
    return {
        "status": "succeeded",
        "data_root": str(data_root),
        "source_table_count": table_count,
        "row_count": total_rows,
    }


def _payload_to_row(payload: Any) -> dict[str, str]:
    if isinstance(payload, str):
        decoded = json.loads(payload)
    else:
        decoded = payload
    return {key: "" if value is None else str(value) for key, value in dict(decoded).items()}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def export_database_source_batches(
    export_root: Path,
    *,
    database_url: str | None = None,
    batch_id: str | None = None,
) -> Path:
    engine = create_database_engine(database_url)
    generated_at = datetime.now(UTC).replace(microsecond=0).isoformat()
    batch_id = batch_id or f"db_batch_{generated_at.replace(':', '').replace('-', '')}"
    batch_root = export_root / batch_id
    table_entries: list[dict[str, Any]] = []

    with engine.connect() as connection:
        source_tables = connection.execute(
            text(
                """
                select source_namespace, source_table
                from simulator_source.source_records
                group by source_namespace, source_table
                order by source_namespace, source_table
                """
            )
        ).mappings()
        for table in source_tables:
            namespace = table["source_namespace"]
            source_table = table["source_table"]
            payload_rows = connection.execute(
                text(
                    """
                    select payload
                    from simulator_source.source_records
                    where source_namespace = :source_namespace
                      and source_table = :source_table
                    order by source_primary_key
                    """
                ),
                {"source_namespace": namespace, "source_table": source_table},
            ).mappings()
            rows = [_payload_to_row(row["payload"]) for row in payload_rows]
            if not rows:
                continue
            target_path = batch_root / namespace / f"{source_table}.csv"
            headers = []
            for payload_row in rows:
                headers.extend(key for key in payload_row if key not in headers)
            write_csv(target_path, rows, headers)
            table_entries.append(
                {
                    "extraction_batch_id": batch_id,
                    "source_system": rows[0].get("source_system", namespace.upper()),
                    "source_table": source_table,
                    "file_path": target_path.as_posix(),
                    "row_count": row_count(target_path),
                    "generated_at": generated_at,
                    "min_updated_at": min((row.get("updated_at", "") for row in rows), default=""),
                    "max_updated_at": max((row.get("updated_at", "") for row in rows), default=""),
                    "schema_version": rows[0].get("schema_version", "1.0"),
                    "checksum_sha256": _sha256(target_path),
                }
            )

    monitoring_dir = batch_root / "monitoring"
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
        "extraction_batch_id": batch_id,
        "generated_at": generated_at,
        "source_systems": list(SOURCE_NAMESPACES),
        "tables": table_entries,
        "total_row_count": sum(entry["row_count"] for entry in table_entries),
    }
    write_json(batch_root / "manifest.json", manifest)
    return batch_root
