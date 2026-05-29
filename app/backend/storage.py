"""Source data storage seams for the ERP simulator API.

The simulator currently uses CSV and JSON files because that keeps local demos
portable and cheap. The protocol below gives the API a narrow surface that can
later be implemented with PostgreSQL or Azure SQL without changing endpoint
handlers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from sqlalchemy import Engine, create_engine, text

from scripts.simulator_common import read_csv, row_count, safe_entity_name


class SourceStore(Protocol):
    def row_counts(self, source: str) -> dict[str, int]: ...

    def read_table(self, source: str, table: str, limit: int | None = None) -> list[dict[str, str]]: ...

    def table_exists(self, source: str, table: str) -> bool: ...

    def table_path(self, source: str, table: str) -> Path: ...

    def health_check(self) -> dict[str, Any]: ...


class CsvSourceStore:
    def __init__(self, data_root: Path) -> None:
        self.data_root = data_root

    def table_path(self, source: str, table: str) -> Path:
        return self.data_root / safe_entity_name(source) / f"{safe_entity_name(table)}.csv"

    def table_exists(self, source: str, table: str) -> bool:
        return self.table_path(source, table).exists()

    def row_counts(self, source: str) -> dict[str, int]:
        source_path = self.data_root / safe_entity_name(source)
        if not source_path.exists():
            return {}
        return {path.stem: row_count(path) for path in sorted(source_path.glob("*.csv"))}

    def read_table(self, source: str, table: str, limit: int | None = None) -> list[dict[str, str]]:
        path = self.table_path(source, table)
        if not path.exists():
            return []
        rows = read_csv(path)
        return rows[:limit] if limit else rows

    def health_check(self) -> dict[str, Any]:
        return {
            "status": "ok",
            "backend": "csv",
            "data_root_exists": self.data_root.exists(),
            "data_root": str(self.data_root),
        }


class DatabaseSourceStore:
    """PostgreSQL-backed source store using simulator_source.source_records."""

    def __init__(
        self,
        database_url: str,
        *,
        engine: Engine | None = None,
        source_schema: str = "simulator_source",
    ) -> None:
        self.database_url = database_url
        if not engine and not database_url:
            raise ValueError("SIMULATOR_DATABASE_URL is required for database-backed storage.")
        self.engine = engine or create_engine(database_url, pool_pre_ping=True, future=True)
        self.source_schema = source_schema

    @property
    def _table_ref(self) -> str:
        return "source_records" if not self.source_schema else f"{self.source_schema}.source_records"

    @staticmethod
    def _normalize_payload(payload: object) -> dict[str, str]:
        if isinstance(payload, str):
            import json

            payload = json.loads(payload)
        return {key: "" if value is None else str(value) for key, value in dict(payload).items()}

    def table_path(self, source: str, table: str) -> Path:
        raise NotImplementedError("Database-backed source tables are not local file paths.")

    def table_exists(self, source: str, table: str) -> bool:
        source_name = safe_entity_name(source)
        table_name = safe_entity_name(table)
        query = text(
            f"""
            select 1
            from {self._table_ref}
            where source_namespace = :source_namespace
              and source_table = :source_table
            limit 1
            """
        )
        with self.engine.connect() as connection:
            return connection.execute(
                query,
                {"source_namespace": source_name, "source_table": table_name},
            ).first() is not None

    def row_counts(self, source: str) -> dict[str, int]:
        source_name = safe_entity_name(source)
        query = text(
            f"""
            select source_table, count(*) as row_count
            from {self._table_ref}
            where source_namespace = :source_namespace
            group by source_table
            order by source_table
            """
        )
        with self.engine.connect() as connection:
            rows = connection.execute(query, {"source_namespace": source_name}).mappings()
            return {row["source_table"]: int(row["row_count"]) for row in rows}

    def read_table(self, source: str, table: str, limit: int | None = None) -> list[dict[str, str]]:
        source_name = safe_entity_name(source)
        table_name = safe_entity_name(table)
        query = text(
            f"""
            select payload
            from {self._table_ref}
            where source_namespace = :source_namespace
              and source_table = :source_table
            order by source_primary_key
            limit :limit
            """
        )
        with self.engine.connect() as connection:
            rows = connection.execute(
                query,
                {
                    "source_namespace": source_name,
                    "source_table": table_name,
                    "limit": limit or 100000,
                },
            ).mappings()
            return [self._normalize_payload(row["payload"]) for row in rows]

    def health_check(self) -> dict[str, Any]:
        try:
            with self.engine.connect() as connection:
                connection.execute(text("select 1"))
            return {
                "status": "ok",
                "backend": self.engine.dialect.name,
                "database_configured": True,
            }
        except Exception as exc:
            return {
                "status": "failed",
                "backend": "database",
                "database_configured": bool(self.database_url),
                "message": str(exc),
            }


def create_source_store(storage_backend: str, data_root: Path, database_url: str = "") -> SourceStore:
    if storage_backend == "csv":
        return CsvSourceStore(data_root)
    if storage_backend in {"postgres", "postgresql"}:
        return DatabaseSourceStore(database_url)
    if storage_backend == "azure_sql":
        raise ValueError("Azure SQL storage is documented as a future option; PostgreSQL is implemented first.")
    raise ValueError(f"Unsupported SIMULATOR_STORAGE_BACKEND: {storage_backend}")
