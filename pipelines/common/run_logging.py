"""Operational run logging for ingestion pipelines.

The logger is intentionally usable before Snowflake is available: every run is
written to a JSONL file, then optionally mirrored into Snowflake observability
tables when credentials are configured.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


@dataclass
class PipelineRunLogger:
    pipeline_name: str
    source_system: str
    target_database: str = field(default_factory=lambda: os.getenv("SNOWFLAKE_DATABASE", "RAW_DB"))
    target_schema: str = field(default_factory=lambda: os.getenv("SNOWFLAKE_SCHEMA", "BRONZE"))
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    started_at: datetime = field(default_factory=utc_now)

    def _log_dir(self) -> Path:
        return Path(os.getenv("PLATFORM_LOG_DIR", "logs"))

    def _append_jsonl(self, file_name: str, payload: dict[str, Any]) -> None:
        log_dir = self._log_dir()
        log_dir.mkdir(parents=True, exist_ok=True)
        with (log_dir / file_name).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, default=str) + "\n")

    def start(self) -> None:
        self._write_history(run_status="STARTED", rows_loaded=0, completed_at=None, error_message=None)

    def success(self, rows_loaded: int, metadata: dict[str, Any] | None = None) -> None:
        self._write_history(
            run_status="SUCCEEDED",
            rows_loaded=rows_loaded,
            completed_at=utc_now(),
            error_message=None,
            metadata=metadata,
        )

    def failure(self, error: Exception) -> None:
        self._write_history(
            run_status="FAILED",
            rows_loaded=0,
            completed_at=utc_now(),
            error_message=str(error),
        )
        self.alert("CRITICAL", "PIPELINE_FAILURE", str(error))

    def alert(self, severity: str, alert_type: str, message: str) -> None:
        payload = {
            "alert_id": str(uuid.uuid4()),
            "pipeline_run_id": self.run_id,
            "pipeline_name": self.pipeline_name,
            "alert_severity": severity,
            "alert_type": alert_type,
            "alert_message": message,
            "created_at": utc_now(),
            "acknowledged_at": None,
        }
        self._append_jsonl("pipeline_alerts.jsonl", payload)
        self._insert_snowflake("pipeline_alerts", payload)

    def _write_history(
        self,
        run_status: str,
        rows_loaded: int,
        completed_at: datetime | None,
        error_message: str | None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        payload = {
            "pipeline_run_id": self.run_id,
            "pipeline_name": self.pipeline_name,
            "source_system": self.source_system,
            "run_status": run_status,
            "started_at": self.started_at,
            "completed_at": completed_at,
            "rows_loaded": rows_loaded,
            "target_database": self.target_database,
            "target_schema": self.target_schema,
            "error_message": error_message,
            "metadata": metadata or {},
        }
        self._append_jsonl("pipeline_run_history.jsonl", payload)
        self._insert_snowflake("pipeline_run_history", payload)

    def _insert_snowflake(self, table_name: str, payload: dict[str, Any]) -> None:
        required = ["SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PASSWORD"]
        if not all(os.getenv(key) for key in required):
            return
        try:
            import snowflake.connector

            conn = snowflake.connector.connect(
                account=os.environ["SNOWFLAKE_ACCOUNT"],
                user=os.environ["SNOWFLAKE_USER"],
                password=os.environ["SNOWFLAKE_PASSWORD"],
                role=os.getenv("SNOWFLAKE_ROLE", "DATA_ENGINEER"),
                warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "INGEST_WH"),
                database=os.getenv("SNOWFLAKE_CORE_DATABASE", "CORE_DB"),
                schema="OBSERVABILITY",
            )
            columns = list(payload.keys())
            placeholders = ", ".join(["%s"] * len(columns))
            column_sql = ", ".join(columns)
            values = [json.dumps(value, default=str) if isinstance(value, dict) else value for value in payload.values()]
            with conn.cursor() as cur:
                cur.execute(f"insert into {table_name} ({column_sql}) values ({placeholders})", values)
            conn.close()
        except Exception as exc:  # Observability writes should never fail the pipeline itself.
            self._append_jsonl("observability_write_errors.jsonl", {"error": str(exc), "table_name": table_name})

