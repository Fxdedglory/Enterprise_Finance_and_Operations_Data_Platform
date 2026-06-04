"""Run the ERP scheduled generation/export job outside App Service startup."""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.backend.monitor_publisher import MonitorPublisher  # noqa: E402
from scripts.export_source_batches import export_source_batches  # noqa: E402
from scripts.export_to_parquet_lake import export_to_parquet_lake  # noqa: E402
from scripts.generation_service import run_incremental_cycle, run_seed_cycle  # noqa: E402
from scripts.upload_parquet_lake_to_adls import upload_parquet_lake_to_adls  # noqa: E402
from scripts.validate_parquet_lake import validate_parquet_lake  # noqa: E402


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _source_has_data(output_root: Path) -> bool:
    return any(path.is_file() for source in ("netsuite", "sap_hana") for path in (output_root / source).glob("*.csv"))


def _job_batch_id() -> str:
    return os.getenv("ERP_JOB_BATCH_ID") or f"erp_scheduled_{datetime.now(UTC):%Y%m%dT%H%M%SZ}"


def _write_result(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def run_job() -> dict[str, Any]:
    started_monotonic = time.monotonic()
    started_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    output_root = Path(os.getenv("SIMULATOR_DATA_ROOT", "/tmp/erp/data/synthetic"))
    export_root = Path(os.getenv("SIMULATOR_EXPORT_ROOT", str(output_root / "exports")))
    lake_root = Path(os.getenv("ERP_JOB_LAKE_ROOT", "/tmp/erp/lake"))
    batch_id = _job_batch_id()
    business_date = os.getenv("ERP_JOB_BUSINESS_DATE") or date.today().isoformat()
    seed = int(os.getenv("ERP_JOB_SEED", "42"))
    bootstrap_scale = int(os.getenv("ERP_JOB_BOOTSTRAP_SCALE", "1"))
    upload_adls = _bool_env("ERP_JOB_UPLOAD_ADLS", True)
    bootstrap_seed = _bool_env("ERP_JOB_BOOTSTRAP_SEED_IF_EMPTY", True)
    publisher = MonitorPublisher()
    run: dict[str, Any] = {
        "generation_run_id": batch_id,
        "generation_type": "scheduled_generation_export",
        "status": "running",
        "seed": seed,
        "scale": "",
        "business_date": business_date,
        "started_at": started_at,
        "finished_at": "",
        "duration_seconds": "",
        "row_count": 0,
        "validation_status": "not_run",
        "validation_issue_count": "",
        "output_root": str(output_root),
        "export_root": str(export_root),
        "batch_path": "",
        "message": "ERP external scheduled generation/export started.",
    }

    manifest: dict[str, Any] | None = None
    try:
        if bootstrap_seed and not _source_has_data(output_root):
            run_seed_cycle(output_root, seed=seed, scale=bootstrap_scale, export_root=export_root)

        incremental = run_incremental_cycle(
            output_root,
            business_date=business_date,
            seed=seed,
            export_root=export_root,
            batch_suffix=batch_id,
            mode="external_scheduler",
        )
        export_source_batches(output_root, batch_id=batch_id, export_root=export_root)
        manifest = export_to_parquet_lake(
            output_root=output_root,
            export_root=export_root,
            lake_root=lake_root,
            batch_id=batch_id,
            source_system="erp",
            input_mode="batch",
        )
        parquet_validation = validate_parquet_lake(lake_root, source_system="erp", batch_id=batch_id)
        if parquet_validation["status"] != "passed":
            raise RuntimeError(f"Parquet validation failed: {parquet_validation['issues']}")

        upload_result: dict[str, Any] = {"status": "skipped", "file_count": 0}
        if upload_adls:
            upload_result = upload_parquet_lake_to_adls(
                lake_root=lake_root,
                source_system="erp",
                batch_id=batch_id,
                account_name=os.getenv("DATA_LAKE_ACCOUNT_NAME", ""),
                container=os.getenv("DATA_LAKE_CONTAINER", "datalake"),
                auth_mode=os.getenv("DATA_LAKE_AUTH_MODE", "managed_identity"),
            )

        finished_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
        duration = time.monotonic() - started_monotonic
        run.update(
            {
                "status": "succeeded",
                "finished_at": finished_at,
                "duration_seconds": f"{duration:.3f}",
                "row_count": int(manifest.get("row_count") or incremental.get("row_count") or 0),
                "validation_status": incremental.get("validation_status", "unknown"),
                "validation_issue_count": incremental.get("validation_issue_count", "0"),
                "batch_path": incremental.get("batch_path", ""),
                "message": "ERP external scheduled generation/export completed.",
            }
        )
        manifest["upload"] = {
            "status": "uploaded" if upload_adls else "skipped",
            "file_count": upload_result.get("file_count", 0),
            "container": upload_result.get("container"),
            "account_name": upload_result.get("account_name"),
        }
        publisher.publish_cycle(run=run, manifest=manifest, status="completed")
        result = {
            "status": "succeeded",
            "source_system": "erp",
            "job_type": "scheduled_generation_export",
            "batch_id": batch_id,
            "row_count": run["row_count"],
            "file_count": manifest.get("file_count", 0),
            "duration_seconds": run["duration_seconds"],
            "validation_status": run["validation_status"],
            "adls_upload": manifest["upload"],
            "monitor_publish_enabled": publisher.configured,
        }
        _write_result(Path(os.getenv("ERP_JOB_RESULT_PATH", "/tmp/erp/job_result.json")), result)
        return result
    except Exception as exc:
        finished_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
        run.update(
            {
                "status": "failed",
                "finished_at": finished_at,
                "duration_seconds": f"{time.monotonic() - started_monotonic:.3f}",
                "message": str(exc),
            }
        )
        publisher.publish_cycle(run=run, manifest=manifest, status="failed", error=str(exc))
        result = {
            "status": "failed",
            "source_system": "erp",
            "job_type": "scheduled_generation_export",
            "batch_id": batch_id,
            "duration_seconds": run["duration_seconds"],
            "validation_status": run.get("validation_status", "failed"),
            "error": str(exc),
            "monitor_publish_enabled": publisher.configured,
        }
        _write_result(Path(os.getenv("ERP_JOB_RESULT_PATH", "/tmp/erp/job_result.json")), result)
        raise


def main() -> int:
    result = run_job()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
