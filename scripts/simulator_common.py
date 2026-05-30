"""Shared helpers for the ERP simulator generators and validators."""

from __future__ import annotations

import csv
import hashlib
import json
import os
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

BASE_DATE = date(2026, 5, 1)

METADATA_FIELDS = [
    "source_system",
    "source_table",
    "source_primary_key",
    "source_record_id",
    "created_at",
    "updated_at",
    "source_created_at",
    "source_updated_at",
    "is_deleted",
    "deleted_at",
    "ingestion_batch_id",
    "extraction_batch_id",
    "generated_at",
    "extracted_at",
    "schema_version",
    "record_hash",
]

SITES = [
    {
        "site_id": "SITE-ALACHUA",
        "site_name": "Alachua Regenerative Medicine Campus",
        "city": "Alachua",
        "state_region": "Florida",
        "country": "United States",
        "currency": "USD",
        "timezone": "America/New_York",
    },
    {
        "site_id": "SITE-WLAF",
        "site_name": "West Lafayette Biologics Facility",
        "city": "West Lafayette",
        "state_region": "Indiana",
        "country": "United States",
        "currency": "USD",
        "timezone": "America/Indiana/Indianapolis",
    },
    {
        "site_id": "SITE-EP",
        "site_name": "Eden Prairie Distribution and QA",
        "city": "Eden Prairie",
        "state_region": "Minnesota",
        "country": "United States",
        "currency": "USD",
        "timezone": "America/Chicago",
    },
    {
        "site_id": "SITE-GLENCOE",
        "site_name": "Glencoe Processing Annex",
        "city": "Glencoe",
        "state_region": "Minnesota",
        "country": "United States",
        "currency": "USD",
        "timezone": "America/Chicago",
    },
    {
        "site_id": "SITE-NEUNK",
        "site_name": "Neunkirchen Precision Manufacturing",
        "city": "Neunkirchen",
        "state_region": "Saarland",
        "country": "Germany",
        "currency": "EUR",
        "timezone": "Europe/Berlin",
    },
    {
        "site_id": "SITE-GLASGOW",
        "site_name": "Glasgow Advanced Materials Site",
        "city": "Glasgow",
        "state_region": "Scotland",
        "country": "United Kingdom",
        "currency": "GBP",
        "timezone": "Europe/London",
    },
    {
        "site_id": "SITE-MARTON",
        "site_name": "Marton Biomaterials Site",
        "city": "Marton",
        "state_region": "Manawatu-Whanganui",
        "country": "New Zealand",
        "currency": "NZD",
        "timezone": "Pacific/Auckland",
    },
]


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def day(offset: int) -> str:
    return (BASE_DATE + timedelta(days=offset)).isoformat()


def timestamp(offset: int, hour: int = 8, minute: int = 0) -> str:
    value = datetime.combine(BASE_DATE + timedelta(days=offset), datetime.min.time())
    return value.replace(hour=hour, minute=minute).isoformat()


def stable_hash(payload: dict[str, object]) -> str:
    encoded = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:24]


def add_metadata(
    row: dict[str, object],
    *,
    source_system: str,
    source_table: str,
    primary_key_field: str,
    batch_id: str,
    extracted_at: str,
    schema_version: str = "1.0",
) -> dict[str, object]:
    if primary_key_field not in row:
        raise KeyError(f"{primary_key_field} missing from {source_table}")

    core_row = dict(row)
    enriched = dict(row)
    enriched.setdefault("created_at", timestamp(-30, 8))
    enriched.setdefault("updated_at", timestamp(-1, 16))
    enriched.setdefault("is_deleted", "false")
    enriched.setdefault("deleted_at", "")
    enriched["source_system"] = source_system
    enriched["source_table"] = source_table
    enriched["source_primary_key"] = str(row[primary_key_field])
    enriched.setdefault("source_record_id", str(row[primary_key_field]))
    enriched.setdefault("source_created_at", enriched["created_at"])
    enriched.setdefault("source_updated_at", enriched["updated_at"])
    enriched["ingestion_batch_id"] = batch_id
    enriched.setdefault("extraction_batch_id", batch_id)
    enriched.setdefault("generated_at", extracted_at)
    enriched["extracted_at"] = extracted_at
    enriched["schema_version"] = schema_version
    enriched["record_hash"] = stable_hash(core_row)
    return enriched


def with_metadata(
    rows: Iterable[dict[str, object]],
    *,
    source_system: str,
    source_table: str,
    primary_key_field: str,
    batch_id: str,
    extracted_at: str,
) -> list[dict[str, object]]:
    return [
        add_metadata(
            row,
            source_system=source_system,
            source_table=source_table,
            primary_key_field=primary_key_field,
            batch_id=batch_id,
            extracted_at=extracted_at,
        )
        for row in rows
    ]


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if rows:
        headers = fieldnames or list(rows[0].keys())
    elif fieldnames:
        headers = fieldnames
    else:
        raise ValueError(f"No rows or fieldnames supplied for {path}")

    temp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temp_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    temp_path.replace(path)


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temp_path.replace(path)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def row_count(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(newline="", encoding="utf-8") as handle:
        return max(sum(1 for _ in handle) - 1, 0)


def safe_entity_name(value: str) -> str:
    cleaned = value.replace("-", "_").lower()
    if not cleaned.replace("_", "").isalnum():
        raise ValueError(f"Unsafe entity name: {value}")
    return cleaned
