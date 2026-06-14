"""Read-only ERP workflow operation audit log service."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.backend.erp_workflow import WORKFLOW_OPERATIONS_PATH, _json_safe, read_erp_json

AUDIT_FILTER_FIELDS = [
    "module",
    "domain",
    "workflow",
    "action",
    "record_type",
    "record_id",
    "actor",
    "confirm_generation",
    "status_before",
    "status_after",
]

OLDER_EVENT_DEFAULTS = {
    "role": "not_recorded",
    "permission_checked": "not_recorded",
    "authorization_result": "not_recorded",
}


class AuditLogService:
    """Read and filter metadata/workflow_operations.json without appending events."""

    def __init__(self, workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH) -> None:
        self.workflow_operations_path = workflow_operations_path

    def list_events(
        self,
        *,
        filters: dict[str, Any] | None = None,
        limit: int = 250,
    ) -> dict[str, Any]:
        filters = self._clean_filters(filters or {})
        events = self._read_events()
        matching_events = [event for event in events if self._matches(event, filters)]
        matching_events.sort(key=lambda event: event.get("timestamp", ""), reverse=True)
        limited_events = matching_events[: max(1, min(limit, 1000))]
        return {
            "status": "ok",
            "source": str(self.workflow_operations_path),
            "count": len(limited_events),
            "total_count": len(events),
            "filters": filters,
            "events": limited_events,
        }

    def _read_events(self) -> list[dict[str, Any]]:
        payload = read_erp_json(self.workflow_operations_path, default=[])
        if not isinstance(payload, list):
            raise ValueError(f"{self.workflow_operations_path} must contain a JSON array.")
        return [self._normalize_event(event) for event in payload if isinstance(event, dict)]

    def _normalize_event(self, event: dict[str, Any]) -> dict[str, Any]:
        normalized = _json_safe(event)
        for key, value in OLDER_EVENT_DEFAULTS.items():
            normalized.setdefault(key, value)
        normalized.setdefault("confirm_generation", False)
        normalized.setdefault("status_before", "")
        normalized.setdefault("status_after", "")
        return normalized

    def _matches(self, event: dict[str, Any], filters: dict[str, Any]) -> bool:
        for field in AUDIT_FILTER_FIELDS:
            expected = filters.get(field)
            if expected in (None, ""):
                continue
            actual = event.get(field)
            if field == "confirm_generation":
                if _parse_bool(actual) != expected:
                    return False
                continue
            if str(actual or "").lower() != str(expected).lower():
                return False

        start_date = filters.get("start_date")
        end_date = filters.get("end_date")
        if start_date or end_date:
            timestamp = _parse_datetime(event.get("timestamp"))
            if timestamp is None:
                return False
            if start_date and timestamp < start_date:
                return False
            if end_date and timestamp > end_date:
                return False
        return True

    @staticmethod
    def _clean_filters(filters: dict[str, Any]) -> dict[str, Any]:
        clean: dict[str, Any] = {}
        for key, value in filters.items():
            if value in (None, ""):
                continue
            if key == "confirm_generation":
                clean[key] = _parse_bool(value)
            elif key in {"start_date", "end_date"}:
                parsed = _parse_datetime(value)
                if parsed is not None:
                    clean[key] = parsed
            else:
                clean[key] = str(value)
        return clean


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"1", "true", "yes", "y"}


def _parse_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        timestamp = value
    else:
        try:
            timestamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            try:
                timestamp = datetime.fromisoformat(f"{value}T00:00:00+00:00")
            except ValueError:
                return None
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    return timestamp.astimezone(UTC)
