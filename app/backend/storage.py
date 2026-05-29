"""Source data storage seams for the ERP simulator API.

The simulator currently uses CSV and JSON files because that keeps local demos
portable and cheap. The protocol below gives the API a narrow surface that can
later be implemented with PostgreSQL or Azure SQL without changing endpoint
handlers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from scripts.simulator_common import read_csv, row_count, safe_entity_name


class SourceStore(Protocol):
    def row_counts(self, source: str) -> dict[str, int]: ...

    def read_table(self, source: str, table: str, limit: int | None = None) -> list[dict[str, str]]: ...

    def table_path(self, source: str, table: str) -> Path: ...


class CsvSourceStore:
    def __init__(self, data_root: Path) -> None:
        self.data_root = data_root

    def table_path(self, source: str, table: str) -> Path:
        return self.data_root / safe_entity_name(source) / f"{safe_entity_name(table)}.csv"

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


class DatabaseSourceStore:
    """Placeholder for future PostgreSQL/Azure SQL persistence.

    This class intentionally does not connect to a database yet. It documents
    the API seam and prevents accidental half-implementation during the
    file-backed simulator phase.
    """

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def table_path(self, source: str, table: str) -> Path:
        raise NotImplementedError("Database-backed table paths are not file paths.")

    def row_counts(self, source: str) -> dict[str, int]:
        raise NotImplementedError("Database persistence is planned but not implemented.")

    def read_table(self, source: str, table: str, limit: int | None = None) -> list[dict[str, str]]:
        raise NotImplementedError("Database persistence is planned but not implemented.")


def create_source_store(storage_backend: str, data_root: Path, database_url: str = "") -> SourceStore:
    if storage_backend == "csv":
        return CsvSourceStore(data_root)
    if storage_backend in {"postgres", "postgresql", "azure_sql"}:
        return DatabaseSourceStore(database_url)
    raise ValueError(f"Unsupported SIMULATOR_STORAGE_BACKEND: {storage_backend}")
