"""Shared generation controls for CLI runners and the backend API."""

from __future__ import annotations

import csv
import json
import os
import shutil
import time
import traceback
import uuid
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from scripts.generate_incremental_events import generate_incremental_events
from scripts.generate_seed_data import generate_seed_data
from scripts.simulator_common import read_csv, row_count, utc_now, write_csv, write_json
from scripts.validate_erp_data import validate_erp_data

RUN_FIELDS = [
    "generation_run_id",
    "generation_type",
    "status",
    "seed",
    "scale",
    "business_date",
    "started_at",
    "finished_at",
    "duration_seconds",
    "row_count",
    "validation_status",
    "validation_issue_count",
    "output_root",
    "export_root",
    "batch_path",
    "message",
]

def control_dir(output_root: Path) -> Path:
    return output_root / "simulator_control"


def run_history_path(output_root: Path) -> Path:
    return control_dir(output_root) / "generation_runs.csv"


def status_path(output_root: Path) -> Path:
    return control_dir(output_root) / "generator_status.json"


def validation_result_path(output_root: Path) -> Path:
    return control_dir(output_root) / "latest_validation_result.json"


def log_path(output_root: Path) -> Path:
    return control_dir(output_root) / "generation_cycles.jsonl"


def stop_file_path(output_root: Path) -> Path:
    return control_dir(output_root) / "STOP_CONTINUOUS"


def _run_id(prefix: str) -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{prefix}-{timestamp}-{uuid.uuid4().hex[:8]}"


def _elapsed_seconds(started_at_monotonic: float) -> str:
    return f"{time.monotonic() - started_at_monotonic:.3f}"


def _row_count_from_counts(counts: dict[str, dict[str, int]]) -> int:
    return sum(sum(system_counts.values()) for system_counts in counts.values())


def _count_batch_rows(batch_root: Path) -> int:
    return sum(row_count(path) for path in batch_root.glob("**/*.csv") if path.name != "manifest.csv")


def _read_csv_with_headers(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return list(reader), list(reader.fieldnames or [])


def _append_log(output_root: Path, event: dict[str, Any]) -> None:
    control_dir(output_root).mkdir(parents=True, exist_ok=True)
    payload = {"logged_at": utc_now(), **event}
    with log_path(output_root).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, sort_keys=True) + "\n")


def read_generation_logs(output_root: Path, limit: int = 50) -> list[dict[str, Any]]:
    path = log_path(output_root)
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                rows.append({"logged_at": "", "event": "invalid_log_line", "message": line.strip()})
    return list(reversed(rows))[:limit]


def read_generation_runs(output_root: Path, limit: int = 20) -> list[dict[str, str]]:
    path = run_history_path(output_root)
    if not path.exists():
        return []
    rows = read_csv(path)
    return rows[:limit]


def record_generation_run(output_root: Path, run: dict[str, Any], limit: int = 500) -> dict[str, str]:
    existing = read_generation_runs(output_root, limit=limit - 1)
    normalized = {field: str(run.get(field, "")) for field in RUN_FIELDS}
    write_csv(run_history_path(output_root), [normalized, *existing], RUN_FIELDS)
    return normalized


def read_latest_validation_result(output_root: Path) -> dict[str, Any]:
    path = validation_result_path(output_root)
    if not path.exists():
        return {
            "status": "unknown",
            "issue_count": 0,
            "checked_at": "",
            "issues": [],
        }
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {
            "status": "failed",
            "issue_count": 1,
            "checked_at": utc_now(),
            "issues": ["latest validation result is not valid JSON"],
        }


def write_generation_status(output_root: Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = get_generation_status(output_root)
    updated = {
        **current,
        **payload,
        "updated_at": utc_now(),
        "output_root": str(output_root),
    }
    write_json(status_path(output_root), updated)
    return updated


def get_generation_status(output_root: Path) -> dict[str, Any]:
    path = status_path(output_root)
    latest_run = read_generation_runs(output_root, limit=1)
    latest_validation = read_latest_validation_result(output_root)
    default = {
        "status": "idle",
        "is_running": False,
        "mode": "manual",
        "current_run_id": "",
        "last_run": latest_run[0] if latest_run else None,
        "last_validation": latest_validation,
        "updated_at": "",
        "output_root": str(output_root),
        "stop_file": str(stop_file_path(output_root)),
        "message": "No generation cycle is currently running.",
    }
    if not path.exists():
        return default
    try:
        status = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {**default, "status": "attention", "message": "generator_status.json is invalid"}
    return {
        **default,
        **status,
        "last_run": latest_run[0] if latest_run else status.get("last_run"),
        "last_validation": latest_validation,
    }


def run_validation_cycle(output_root: Path) -> dict[str, Any]:
    checked_at = utc_now()
    issues = validate_erp_data(output_root) if output_root.exists() else ["data root does not exist"]
    result = {
        "status": "passed" if not issues else "failed",
        "issue_count": len(issues),
        "checked_at": checked_at,
        "issues": issues,
    }
    write_json(validation_result_path(output_root), result)
    _append_log(
        output_root,
        {
            "event": "validation_completed",
            "status": result["status"],
            "issue_count": result["issue_count"],
        },
    )
    write_generation_status(
        output_root,
        {
            "last_validation": result,
            "message": f"Validation {result['status']} with {result['issue_count']} issue(s).",
        },
    )
    return result


def _publish_generated_files(staging_root: Path, output_root: Path) -> None:
    for source_dir in ["netsuite", "sap_hana"]:
        source_path = staging_root / source_dir
        target_path = output_root / source_dir
        target_path.mkdir(parents=True, exist_ok=True)
        for file_path in source_path.glob("*.csv"):
            rows, headers = _read_csv_with_headers(file_path)
            write_csv(target_path / file_path.name, rows, headers)

    staging_control = staging_root / "simulator_control"
    target_control = control_dir(output_root)
    for file_name in ["sites.csv"]:
        source_file = staging_control / file_name
        if source_file.exists():
            rows, headers = _read_csv_with_headers(source_file)
            write_csv(target_control / file_name, rows, headers)

    seed_manifest_path = staging_control / "seed_manifest.json"
    if seed_manifest_path.exists():
        write_json(target_control / "seed_manifest.json", json.loads(seed_manifest_path.read_text(encoding="utf-8")))


def _failed_run(
    output_root: Path,
    run: dict[str, Any],
    started_at_monotonic: float,
    exc: Exception,
) -> dict[str, str]:
    run.update(
        {
            "status": "failed",
            "finished_at": utc_now(),
            "duration_seconds": _elapsed_seconds(started_at_monotonic),
            "validation_status": "not_run",
            "validation_issue_count": "",
            "message": str(exc),
        }
    )
    _append_log(
        output_root,
        {
            "event": "generation_failed",
            "generation_run_id": run["generation_run_id"],
            "generation_type": run["generation_type"],
            "status": "failed",
            "message": str(exc),
            "traceback": traceback.format_exc(),
        },
    )
    normalized = record_generation_run(output_root, run)
    write_generation_status(
        output_root,
        {
            "status": "failed",
            "is_running": False,
            "current_run_id": "",
            "last_run": normalized,
            "message": str(exc),
        },
    )
    return normalized


def run_seed_cycle(
    output_root: Path,
    *,
    seed: int = 42,
    scale: int = 1,
    export_root: Path | None = None,
    validate: bool = True,
) -> dict[str, str]:
    started_at_monotonic = time.monotonic()
    run = {
        "generation_run_id": _run_id("seed"),
        "generation_type": "seed",
        "status": "running",
        "seed": seed,
        "scale": scale,
        "business_date": "",
        "started_at": utc_now(),
        "finished_at": "",
        "duration_seconds": "",
        "row_count": "",
        "validation_status": "not_run",
        "validation_issue_count": "",
        "output_root": str(output_root),
        "export_root": str(export_root or output_root / "exports"),
        "batch_path": "",
        "message": "Seed generation started.",
    }
    staging_root = control_dir(output_root) / "staging" / run["generation_run_id"]
    write_generation_status(
        output_root,
        {
            "status": "running",
            "is_running": True,
            "mode": "manual",
            "current_run_id": run["generation_run_id"],
            "message": "Seed generation is running.",
        },
    )
    _append_log(output_root, {"event": "seed_started", **run})

    try:
        counts = generate_seed_data(staging_root, seed=seed, scale=scale)
        staging_validation = run_validation_cycle(staging_root) if validate else {"status": "skipped", "issue_count": 0}
        if staging_validation["status"] == "failed":
            raise RuntimeError(
                f"Staged seed validation failed with {staging_validation['issue_count']} issue(s)."
            )
        _publish_generated_files(staging_root, output_root)
        write_json(
            control_dir(output_root) / "seed_manifest.json",
            {
                "generation_run_id": run["generation_run_id"],
                "generated_at": utc_now(),
                "seed": seed,
                "scale": scale,
                "source_systems": counts,
            },
        )
        validation = run_validation_cycle(output_root) if validate else staging_validation
        run.update(
            {
                "status": "succeeded" if validation["status"] != "failed" else "failed",
                "finished_at": utc_now(),
                "duration_seconds": _elapsed_seconds(started_at_monotonic),
                "row_count": str(_row_count_from_counts(counts)),
                "validation_status": validation["status"],
                "validation_issue_count": str(validation["issue_count"]),
                "message": "Seed generation completed.",
            }
        )
        normalized = record_generation_run(output_root, run)
        _append_log(output_root, {"event": "seed_completed", **normalized})
        write_generation_status(
            output_root,
            {
                "status": "idle" if normalized["status"] == "succeeded" else "failed",
                "is_running": False,
                "current_run_id": "",
                "last_run": normalized,
                "message": normalized["message"],
            },
        )
        if normalized["status"] == "succeeded":
            shutil.rmtree(staging_root, ignore_errors=True)
        return normalized
    except Exception as exc:
        return _failed_run(output_root, run, started_at_monotonic, exc)


def run_incremental_cycle(
    output_root: Path,
    *,
    business_date: str | None = None,
    seed: int = 42,
    export_root: Path | None = None,
    batch_suffix: str | None = None,
    validate: bool = True,
    mode: str = "manual",
) -> dict[str, str]:
    started_at_monotonic = time.monotonic()
    business_date = business_date or date.today().isoformat()
    run = {
        "generation_run_id": _run_id("incremental"),
        "generation_type": "incremental",
        "status": "running",
        "seed": seed,
        "scale": "",
        "business_date": business_date,
        "started_at": utc_now(),
        "finished_at": "",
        "duration_seconds": "",
        "row_count": "",
        "validation_status": "not_run",
        "validation_issue_count": "",
        "output_root": str(output_root),
        "export_root": str(export_root or output_root / "exports"),
        "batch_path": "",
        "message": "Incremental generation started.",
    }
    write_generation_status(
        output_root,
        {
            "status": "running",
            "is_running": True,
            "mode": mode,
            "current_run_id": run["generation_run_id"],
            "message": "Incremental generation is running.",
        },
    )
    _append_log(output_root, {"event": "incremental_started", **run})

    try:
        suffix = batch_suffix or run["generation_run_id"].removeprefix("incremental-")
        batch_root = generate_incremental_events(
            output_root,
            business_date=business_date,
            seed=seed,
            export_root=export_root,
            batch_suffix=suffix,
        )
        validation = run_validation_cycle(output_root) if validate else {"status": "skipped", "issue_count": 0}
        run.update(
            {
                "status": "succeeded" if validation["status"] != "failed" else "failed",
                "finished_at": utc_now(),
                "duration_seconds": _elapsed_seconds(started_at_monotonic),
                "row_count": str(_count_batch_rows(batch_root)),
                "validation_status": validation["status"],
                "validation_issue_count": str(validation["issue_count"]),
                "batch_path": str(batch_root),
                "message": "Incremental generation completed.",
            }
        )
        normalized = record_generation_run(output_root, run)
        _append_log(output_root, {"event": "incremental_completed", **normalized})
        write_generation_status(
            output_root,
            {
                "status": "idle" if normalized["status"] == "succeeded" else "failed",
                "is_running": False,
                "current_run_id": "",
                "last_run": normalized,
                "message": normalized["message"],
            },
        )
        return normalized
    except Exception as exc:
        return _failed_run(output_root, run, started_at_monotonic, exc)


def request_continuous_stop(output_root: Path) -> dict[str, Any]:
    stop_path = stop_file_path(output_root)
    stop_path.parent.mkdir(parents=True, exist_ok=True)
    stop_path.write_text(f"stop requested at {utc_now()}{os.linesep}", encoding="utf-8")
    _append_log(output_root, {"event": "continuous_stop_requested", "stop_file": str(stop_path)})
    return write_generation_status(
        output_root,
        {
            "status": "stop_requested",
            "is_running": False,
            "mode": "continuous",
            "message": "Continuous runner stop requested. The local process will stop after its current sleep/cycle.",
        },
    )
