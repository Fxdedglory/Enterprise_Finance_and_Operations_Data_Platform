"""Shared ERP workflow primitives for preview, commit, and audit events."""

from __future__ import annotations

import contextvars
import csv
import hashlib
import json
import os
import re
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any

from fastapi import Header, HTTPException

CONFIRM_GENERATION_HEADER = "X-Confirm-Generation"
REPO_ROOT = Path(__file__).resolve().parents[2]
ERP_DATA_ROOT = REPO_ROOT / "data" / "erp"
WORKFLOW_OPERATIONS_PATH = REPO_ROOT / "metadata" / "workflow_operations.json"
_AUDIT_AUTHORIZATION_CONTEXT: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "erp_audit_authorization_context",
    default=None,
)


@dataclass(frozen=True)
class WorkflowContext:
    module: str
    domain: str
    workflow: str
    action: str
    record_type: str
    record_id: str


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_json_safe(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, datetime):
        return normalize_timestamp(value)
    if value is None or isinstance(value, str | int | float | bool):
        return value
    return str(value)


def _canonical_json(payload: Any) -> str:
    return json.dumps(_json_safe(payload), sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def normalize_timestamp(value: datetime | str | None = None) -> str:
    if value is None:
        timestamp = datetime.now(UTC)
    elif isinstance(value, str):
        try:
            timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return value
    else:
        timestamp = value

    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    return timestamp.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _operation_timestamp_token(value: datetime | str | None = None) -> str:
    normalized = normalize_timestamp(value)
    try:
        timestamp = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError:
        timestamp = datetime.now(UTC)
    return timestamp.astimezone(UTC).strftime("%Y%m%dT%H%M%S%fZ")


def _safe_token(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug or "operation"


def generate_operation_id(context: WorkflowContext, timestamp: datetime | str | None = None) -> str:
    parts = [context.module, context.domain, context.action, _operation_timestamp_token(timestamp)]
    return f"{_safe_token('_'.join(parts))}_{uuid.uuid4().hex[:12]}"


def build_preview_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


def set_audit_authorization_context(
    context: dict[str, Any] | None,
) -> Any:
    return _AUDIT_AUTHORIZATION_CONTEXT.set(_json_safe(context or {}))


def reset_audit_authorization_context(handle: Any) -> None:
    _AUDIT_AUTHORIZATION_CONTEXT.reset(handle)


def validation_error(
    *,
    field: str,
    message: str,
    code: str = "invalid",
    severity: str = "error",
    value: Any | None = None,
) -> dict[str, Any]:
    error = {
        "field": field,
        "code": code,
        "message": message,
        "severity": severity,
    }
    if value is not None:
        error["value"] = _json_safe(value)
    return error


def build_validation_result(errors: Iterable[dict[str, Any]] | None = None) -> dict[str, Any]:
    normalized_errors = [_json_safe(error) for error in (errors or [])]
    return {
        "valid": not normalized_errors,
        "error_count": len(normalized_errors),
        "errors": normalized_errors,
    }


def build_preview_response(
    *,
    context: WorkflowContext,
    request_summary: dict[str, Any],
    preview_payload: dict[str, Any],
    impact_summary: dict[str, Any] | None = None,
    validation_errors: Iterable[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    validation = build_validation_result(validation_errors)
    impact = _json_safe(impact_summary or {})
    request = _json_safe(request_summary)
    preview = _json_safe(preview_payload)
    preview_hash = build_preview_hash(
        {
            "context": context.__dict__,
            "request_summary": request,
            "preview_payload": preview,
            "impact_summary": impact,
            "validation": validation,
        }
    )
    return {
        "status": "preview_ready" if validation["valid"] else "validation_failed",
        "module": context.module,
        "domain": context.domain,
        "workflow": context.workflow,
        "action": context.action,
        "record_type": context.record_type,
        "record_id": context.record_id,
        "preview_hash": preview_hash,
        "validation": validation,
        "request_summary": request,
        "preview": preview,
        "impact_summary": impact,
    }


def enforce_confirm_generation_header(
    header_value: str | None,
    *,
    action: str = "erp_workflow_commit",
) -> bool:
    if str(header_value or "").strip().lower() == "true":
        return True
    raise HTTPException(
        status_code=409,
        detail={
            "status": "confirmation_required",
            "action": action,
            "required_header": CONFIRM_GENERATION_HEADER,
            "message": f"Commit requires {CONFIRM_GENERATION_HEADER}: true.",
        },
    )


def require_confirm_generation_header(
    x_confirm_generation: Annotated[
        str | None,
        Header(alias=CONFIRM_GENERATION_HEADER),
    ] = None,
) -> bool:
    return enforce_confirm_generation_header(x_confirm_generation)


def create_audit_event(
    *,
    context: WorkflowContext,
    actor: str,
    status_before: str,
    status_after: str,
    confirm_generation: bool,
    preview_hash: str,
    request_summary: dict[str, Any],
    result_summary: dict[str, Any],
    timestamp: datetime | str | None = None,
    operation_id: str | None = None,
) -> dict[str, Any]:
    normalized_timestamp = normalize_timestamp(timestamp)
    event = {
        "operation_id": operation_id or generate_operation_id(context, normalized_timestamp),
        "module": context.module,
        "domain": context.domain,
        "workflow": context.workflow,
        "action": context.action,
        "record_type": context.record_type,
        "record_id": context.record_id,
        "status_before": status_before,
        "status_after": status_after,
        "actor": actor,
        "timestamp": normalized_timestamp,
        "confirm_generation": confirm_generation,
        "preview_hash": preview_hash,
        "request_summary": _json_safe(request_summary),
        "result_summary": _json_safe(result_summary),
    }
    authorization_context = _AUDIT_AUTHORIZATION_CONTEXT.get() or {}
    if authorization_context:
        event.update(
            {
                "role": authorization_context.get("role", ""),
                "permission_checked": authorization_context.get("permission_checked", ""),
                "authorization_result": authorization_context.get("authorization_result", ""),
            }
        )
    return event


def build_commit_response(
    *,
    context: WorkflowContext,
    audit_event: dict[str, Any],
    result_summary: dict[str, Any],
) -> dict[str, Any]:
    return {
        "status": "committed",
        "operation_id": audit_event["operation_id"],
        "module": context.module,
        "domain": context.domain,
        "workflow": context.workflow,
        "action": context.action,
        "record_type": context.record_type,
        "record_id": context.record_id,
        "audit_event": _json_safe(audit_event),
        "result_summary": _json_safe(result_summary),
    }


def ensure_erp_foundation(
    *,
    erp_data_root: Path = ERP_DATA_ROOT,
    workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
) -> None:
    erp_data_root.mkdir(parents=True, exist_ok=True)
    workflow_operations_path.parent.mkdir(parents=True, exist_ok=True)
    if not workflow_operations_path.exists():
        write_erp_json(workflow_operations_path, [])


def read_erp_json(path: Path, default: Any | None = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_erp_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp_path.write_text(json.dumps(_json_safe(payload), indent=2) + "\n", encoding="utf-8")
    temp_path.replace(path)


def read_workflow_operations(path: Path = WORKFLOW_OPERATIONS_PATH) -> list[dict[str, Any]]:
    ensure_erp_foundation(workflow_operations_path=path)
    payload = read_erp_json(path, default=[])
    if not isinstance(payload, list):
        raise ValueError(f"{path} must contain a JSON array of workflow operation events.")
    return payload


def append_audit_event(
    event: dict[str, Any],
    *,
    workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
) -> dict[str, Any]:
    operations = read_workflow_operations(workflow_operations_path)
    operations.append(_json_safe(event))
    write_erp_json(workflow_operations_path, operations)
    return event


def commit_workflow_operation(
    *,
    context: WorkflowContext,
    confirmation_header: str | None,
    actor: str,
    status_before: str,
    status_after: str,
    preview_hash: str,
    request_summary: dict[str, Any],
    result_summary: dict[str, Any],
    workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
) -> dict[str, Any]:
    confirmed = enforce_confirm_generation_header(confirmation_header, action=context.action)
    audit_event = create_audit_event(
        context=context,
        actor=actor,
        status_before=status_before,
        status_after=status_after,
        confirm_generation=confirmed,
        preview_hash=preview_hash,
        request_summary=request_summary,
        result_summary=result_summary,
    )
    append_audit_event(audit_event, workflow_operations_path=workflow_operations_path)
    return build_commit_response(
        context=context,
        audit_event=audit_event,
        result_summary=result_summary,
    )


def read_erp_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_erp_csv(
    path: Path,
    rows: list[dict[str, Any]],
    fieldnames: list[str] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    headers = fieldnames or (list(rows[0].keys()) if rows else [])
    if not headers:
        raise ValueError("fieldnames are required when writing an empty ERP CSV.")
    temp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temp_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(_json_safe(rows))
    temp_path.replace(path)


def append_erp_csv_record(
    path: Path,
    record: dict[str, Any],
    fieldnames: list[str] | None = None,
) -> None:
    rows = read_erp_csv(path)
    headers = fieldnames
    if headers is None and path.exists():
        with path.open(newline="", encoding="utf-8") as handle:
            headers = list(csv.DictReader(handle).fieldnames or [])
    headers = headers or list(record.keys())
    write_erp_csv(path, [*rows, _json_safe(record)], headers)
