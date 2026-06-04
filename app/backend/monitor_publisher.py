"""Publish sanitized ERP operational job status into Monitor."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import UTC, datetime
from typing import Any

import httpx


def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _safe_metadata(payload: dict[str, Any]) -> dict[str, Any]:
    blocked = ("password", "secret", "token", "key", "credential", "connection")
    safe: dict[str, Any] = {}
    for key, value in payload.items():
        key_text = str(key)
        value_text = str(value)
        if any(part in key_text.lower() for part in blocked):
            continue
        if any(part in value_text.lower() for part in ("BEGIN RSA", "PRIVATE KEY", "password=")):
            continue
        safe[key_text] = value
    return safe


def _truncate_error(error: str | None) -> str | None:
    if not error:
        return None
    text = str(error)
    return text if len(text) <= 900 else f"{text[:897]}..."


class MonitorPublisher:
    def __init__(self) -> None:
        self.base_url = os.getenv("MONITOR_BASE_URL", "https://teemails.com/Monitor").rstrip("/")
        self.token = os.getenv("MONITOR_API_TOKEN", "")
        self.timeout_seconds = float(os.getenv("MONITOR_TIMEOUT_SECONDS", "20"))
        self.enabled = os.getenv("MONITOR_PUBLISH_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}

    @property
    def configured(self) -> bool:
        return self.enabled and bool(self.token)

    def post(self, path: str, payload: dict[str, Any]) -> None:
        if not self.configured:
            return
        headers = {"Authorization": f"Bearer {self.token}"}
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(f"{self.base_url}{path}", json=payload, headers=headers)
            response.raise_for_status()

    def publish_cycle(self, *, run: dict[str, Any], manifest: dict[str, Any] | None, status: str, error: str | None = None) -> None:
        started_at = str(run.get("started_at") or _now())
        ended_at = str(run.get("finished_at") or _now())
        job_run_id = f"erp-scheduled-{run.get('generation_run_id') or hashlib.sha256(ended_at.encode()).hexdigest()[:16]}"
        rows = int(run.get("row_count") or (manifest or {}).get("total_row_count") or 0)
        if manifest and "row_count" in manifest:
            rows = int(manifest.get("row_count") or rows)
        files = int((manifest or {}).get("file_count") or len((manifest or {}).get("tables") or (manifest or {}).get("files") or []))
        metadata = _safe_metadata(
            {
                "generation_run_id": run.get("generation_run_id"),
                "generation_type": run.get("generation_type"),
                "validation_status": run.get("validation_status"),
                "export_batch_id": (manifest or {}).get("extraction_batch_id") or (manifest or {}).get("batch_id"),
                "scheduler": os.getenv("MONITOR_PUBLISHER_SCHEDULER_NAME", "erp_external_scheduler"),
                "artifact_type": (manifest or {}).get("layout", "source_export"),
            }
        )
        self.post(
            "/api/platform/job-runs",
            {
                "job_run_id": job_run_id,
                "source_system": "erp",
                "job_type": "scheduled_generation_export",
                "external_run_id": str(run.get("generation_run_id") or ""),
                "status": status,
                "started_at": started_at,
                "ended_at": ended_at,
                "duration_seconds": float(run.get("duration_seconds") or 0),
                "rows_processed": rows,
                "files_processed": files,
                "error_count": 1 if error else 0,
                "error_message": _truncate_error(error),
                "metadata_json": metadata,
            },
        )
        self.post(
            "/api/platform/status-events",
            {
                "event_id": f"{job_run_id}-event",
                "event_type": "scheduled_generation_export",
                "source_system": "erp",
                "status": "healthy" if not error else "failed",
                "severity": "info" if not error else "error",
                "message": "ERP scheduled generation/export completed." if not error else "ERP scheduled generation/export failed.",
                "related_resource_id": "azure://app-service/app-teemails-erp-dev",
                "related_job_run_id": job_run_id,
                "event_time": ended_at,
                "metadata_json": metadata,
            },
        )
        self.post(
            "/api/infrastructure/active-edges",
            {
                "active_edge_id": f"{job_run_id}-edge",
                "edge_id": "erp.exports.publishes_to.monitor",
                "source_node_id": "erp",
                "target_node_id": "monitor",
                "job_run_id": job_run_id,
                "state": "completed" if not error else "failed",
                "started_at": started_at,
                "ended_at": ended_at,
                "rows_processed": rows,
                "files_processed": files,
                "error_count": 1 if error else 0,
                "metadata_json": metadata,
            },
        )
