"""Backend API for operating and monitoring the ERP simulator."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from scripts.export_source_batches import export_source_batches
from scripts.generate_incremental_events import generate_incremental_events
from scripts.generate_seed_data import generate_seed_data
from scripts.simulator_common import read_csv, row_count, safe_entity_name, utc_now
from scripts.validate_erp_data import validate_erp_data

APP_TITLE = "Enterprise ERP Simulator API"


class SeedRequest(BaseModel):
    seed: int = Field(default=42, ge=1)
    scale: int = Field(default=1, ge=1, le=20)


class IncrementalRequest(BaseModel):
    business_date: str = Field(default="2026-05-28")
    seed: int = Field(default=42, ge=1)


class ExportRequest(BaseModel):
    batch_id: str | None = None


def data_root() -> Path:
    return Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic"))


def _csv_rows(source: str, entity: str, limit: int) -> list[dict[str, str]]:
    entity_name = safe_entity_name(entity)
    path = data_root() / source / f"{entity_name}.csv"
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Unknown source entity: {source}.{entity}")
    return read_csv(path)[:limit]


def _source_counts(source: str) -> dict[str, int]:
    source_path = data_root() / source
    if not source_path.exists():
        return {}
    return {path.stem: row_count(path) for path in sorted(source_path.glob("*.csv"))}


def _export_manifests() -> list[dict[str, Any]]:
    export_root = data_root() / "exports"
    manifests = []
    if not export_root.exists():
        return manifests
    for manifest_path in sorted(export_root.glob("*/manifest.json"), reverse=True):
        try:
            manifests.append(json.loads(manifest_path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            manifests.append({"batch_id": manifest_path.parent.name, "status": "invalid_manifest"})
    return manifests


app = FastAPI(title=APP_TITLE, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("SIMULATOR_CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": APP_TITLE, "checked_at": utc_now()}


@app.get("/api/simulator/status")
def simulator_status() -> dict[str, Any]:
    counts = {"netsuite": _source_counts("netsuite"), "sap_hana": _source_counts("sap_hana")}
    return {
        "status": "ready" if any(counts.values()) else "empty",
        "data_root": str(data_root()),
        "row_counts": counts,
        "exports": len(_export_manifests()),
        "checked_at": utc_now(),
    }


@app.get("/api/generation/runs")
def generation_runs(limit: int = Query(default=20, ge=1, le=200)) -> list[dict[str, str]]:
    path = data_root() / "simulator_control" / "generation_runs.csv"
    if not path.exists():
        return []
    return read_csv(path)[:limit]


@app.post("/api/generation/seed")
def run_seed_generation(request: SeedRequest) -> dict[str, Any]:
    counts = generate_seed_data(data_root(), seed=request.seed, scale=request.scale)
    return {"status": "succeeded", "row_counts": counts}


@app.post("/api/generation/incremental")
def run_incremental_generation(request: IncrementalRequest) -> dict[str, str]:
    batch_root = generate_incremental_events(
        data_root(),
        business_date=request.business_date,
        seed=request.seed,
    )
    return {"status": "succeeded", "batch_path": str(batch_root)}


@app.post("/api/generation/continuous/start")
def start_continuous_generation() -> dict[str, str]:
    return {"status": "not_started", "mode": "continuous_fake_activity"}


@app.post("/api/generation/continuous/stop")
def stop_continuous_generation() -> dict[str, str]:
    return {"status": "stopped", "mode": "continuous_fake_activity"}


@app.get("/api/row-counts")
def row_counts() -> dict[str, dict[str, int]]:
    return {"netsuite": _source_counts("netsuite"), "sap_hana": _source_counts("sap_hana")}


@app.get("/api/netsuite/{entity}")
def netsuite_entity(entity: str, limit: int = Query(default=100, ge=1, le=1000)) -> list[dict[str, str]]:
    return _csv_rows("netsuite", entity, limit)


@app.get("/api/sap/{entity}")
def sap_entity(entity: str, limit: int = Query(default=100, ge=1, le=1000)) -> list[dict[str, str]]:
    return _csv_rows("sap_hana", entity, limit)


@app.get("/api/exports/batches")
def export_batches() -> list[dict[str, Any]]:
    return _export_manifests()


@app.post("/api/exports/batches")
def create_export_batch(request: ExportRequest) -> dict[str, str]:
    batch_root = export_source_batches(data_root(), batch_id=request.batch_id)
    return {"status": "succeeded", "batch_path": str(batch_root)}


@app.get("/api/monitoring/source-freshness")
def source_freshness() -> list[dict[str, Any]]:
    latest_manifest = next(iter(_export_manifests()), None)
    if not latest_manifest:
        status = simulator_status()
        return [
            {
                "source_system": source,
                "source_table": table,
                "row_count": count,
                "status": "available" if count else "empty",
                "checked_at": status["checked_at"],
            }
            for source, tables in status["row_counts"].items()
            for table, count in tables.items()
        ]
    return latest_manifest.get("tables", [])


@app.get("/api/monitoring/schema-drift-events")
def schema_drift_events() -> list[dict[str, str]]:
    export_root = data_root() / "exports"
    if not export_root.exists():
        return []
    rows: list[dict[str, str]] = []
    for path in sorted(export_root.glob("*/monitoring/schema_drift_events.csv"), reverse=True):
        rows.extend(read_csv(path))
    return rows


@app.get("/api/monitoring/data-quality-issues")
def data_quality_issues() -> list[dict[str, str]]:
    generated_issues = validate_erp_data(data_root()) if data_root().exists() else []
    return [
        {
            "data_quality_issue_id": f"LOCAL-{idx + 1:03d}",
            "source_system": "SIMULATOR_CONTROL",
            "source_table": "validation",
            "source_primary_key": "",
            "issue_type": "validation",
            "severity": "medium",
            "detected_at": utc_now(),
            "status": "open",
            "description": issue,
        }
        for idx, issue in enumerate(generated_issues)
    ]
