from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.adls_smoke import (
    CONFIRMATION_PHRASE,
    create_tiny_adls_smoke_batch,
    run_adls_smoke_upload,
)
from app.backend.config import get_settings
from app.backend.main import app


@pytest.fixture
def temp_simulator_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Path]:
    data_root = tmp_path / "synthetic"
    export_root = tmp_path / "exports"
    monkeypatch.setenv("SIMULATOR_DATA_ROOT", str(data_root))
    monkeypatch.setenv("SIMULATOR_EXPORT_ROOT", str(export_root))
    get_settings.cache_clear()
    yield data_root
    get_settings.cache_clear()


def test_health_endpoint_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "Enterprise ERP Simulator API"
    assert "version" in payload
    assert "storage_backend" in payload


def test_health_endpoint_includes_timing_headers() -> None:
    client = TestClient(app)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.headers["x-request-id"]
    assert float(response.headers["x-response-time-ms"]) >= 0
    assert response.headers["server-timing"].startswith("app;dur=")


def test_standard_monitoring_endpoints_return_required_fields() -> None:
    client = TestClient(app)
    required_fields = {
        "/api/monitoring/health": {"app_name", "environment", "status", "version", "build_sha", "timestamp_utc", "storage_backend"},
        "/api/monitoring/source-freshness": {
            "app_name",
            "source_systems",
            "latest_generated_at",
            "latest_extraction_batch_id",
            "freshness_status",
            "stale_threshold_minutes",
        },
        "/api/monitoring/validation": {
            "app_name",
            "latest_validation_status",
            "latest_validation_at",
            "errors_count",
            "warnings_count",
            "validation_summary",
        },
        "/api/monitoring/export-manifest": {
            "app_name",
            "latest_export_batch_id",
            "latest_export_at",
            "export_file_count",
            "export_row_count",
            "export_status",
        },
        "/api/monitoring/run-history": {"recent_generation_runs", "recent_validation_runs", "recent_export_runs"},
        "/api/monitoring/security-events": {"app_name", "events", "schema_fields"},
        "/api/monitoring/user-access": {"app_name", "events", "schema_fields"},
    }

    for path, fields in required_fields.items():
        response = client.get(path)
        assert response.status_code == 200, path
        payload = response.json()
        assert fields.issubset(payload), path


def test_monitoring_endpoints_do_not_expose_secret_values() -> None:
    client = TestClient(app)
    secret_markers = ["password", "secret_key", "connection_string", "database_url", "smtp_password"]

    for path in [
        "/api/monitoring/health",
        "/api/monitoring/source-freshness",
        "/api/monitoring/validation",
        "/api/monitoring/export-manifest",
        "/api/monitoring/run-history",
        "/api/monitoring/security-events",
        "/api/monitoring/user-access",
    ]:
        response = client.get(path)
        assert response.status_code == 200, path
        body = response.text.lower()
        assert not any(marker in body for marker in secret_markers), path


def test_status_endpoint_returns_row_count_shape() -> None:
    client = TestClient(app)

    response = client.get("/api/simulator/status")

    assert response.status_code == 200
    payload = response.json()
    assert "row_counts" in payload
    assert "netsuite" in payload["row_counts"]
    assert "sap_hana" in payload["row_counts"]
    assert payload["storage_backend"] == "csv"
    assert payload["database_connectivity"]["status"] == "ok"


def test_dashboard_summary_endpoint_returns_operational_sections() -> None:
    client = TestClient(app)

    response = client.get("/api/dashboard/summary")

    assert response.status_code == 200
    payload = response.json()
    assert {"finance", "inventory", "manufacturing", "quality", "vendors", "customers"}.issubset(
        payload["domains"]
    )
    assert "validation" in payload


def test_dashboard_summary_endpoint_uses_short_lived_cache() -> None:
    backend_main._invalidate_dashboard_summary_cache()
    client = TestClient(app)

    first_response = client.get("/api/dashboard/summary")
    second_response = client.get("/api/dashboard/summary")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert first_response.json()["performance"]["cache_status"] == "miss"
    assert second_response.json()["performance"]["cache_status"] == "hit"


def test_validation_endpoint_returns_status_shape() -> None:
    client = TestClient(app)

    response = client.get("/api/validation/results")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"passed", "failed"}
    assert "issues" in payload


def test_adls_smoke_upload_requires_confirmation() -> None:
    response = TestClient(app).post("/api/operations/adls-smoke-upload", json={})

    assert response.status_code == 409
    assert response.json()["detail"]["status"] == "confirmation_required"


def test_adls_smoke_batch_uses_expected_layout(tmp_path: Path) -> None:
    batch = create_tiny_adls_smoke_batch(tmp_path, source_system="erp", batch_id="erp_smoke_test")

    assert batch["row_count"] == 1
    assert set(batch["uploaded_paths"]) == {
        "bronze/source_system=erp/source_table=adls_smoke/"
        "extraction_date=" + batch["extraction_date"] + "/extraction_batch_id=erp_smoke_test/part-00000.parquet",
        "manifests/source_system=erp/extraction_date=" + batch["extraction_date"] + "/erp_smoke_test.json",
        "_schemas/source_system=erp/adls_smoke.json",
    }


def test_adls_smoke_endpoint_returns_schema(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(*, source_system: str) -> dict[str, object]:
        return {
            "source_system": source_system,
            "status": "uploaded",
            "file_count": 3,
            "row_count": 1,
            "uploaded_paths": ["bronze/source_system=erp/source_table=adls_smoke/x.parquet"],
            "batch_id": "erp_smoke_test",
            "auth_mode": "managed_identity",
            "account_name": "stteemailslakewcus",
            "container": "datalake",
            "error": None,
        }

    monkeypatch.setattr(backend_main, "run_adls_smoke_upload", fake_run)
    response = TestClient(app).post(
        "/api/operations/adls-smoke-upload",
        json={"confirm": CONFIRMATION_PHRASE},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["source_system"] == "erp"
    assert payload["auth_mode"] == "managed_identity"
    assert payload["file_count"] == 3
    assert payload["row_count"] == 1


def test_adls_smoke_runner_accepts_fake_uploader(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA_LAKE_ACCOUNT_NAME", "stteemailslakewcus")

    def fake_upload(plan, account_name, container, auth_mode):
        assert account_name == "stteemailslakewcus"
        assert container == "datalake"
        assert auth_mode == "managed_identity"
        return [{"path": item["blob_name"], "status": "uploaded"} for item in plan]

    result = run_adls_smoke_upload(source_system="erp", uploader=fake_upload)

    assert result["status"] == "uploaded"
    assert result["file_count"] == 3
    assert result["row_count"] == 1


def test_config_endpoint_does_not_expose_secret_values() -> None:
    client = TestClient(app)

    response = client.get("/api/simulator/config")

    assert response.status_code == 200
    payload = response.json()
    assert "storage_backend" in payload
    assert "database_connectivity" in payload
    assert "serve_frontend" in payload
    assert "frontend_build_available" in payload
    assert "max_continuous_cycles" in payload
    assert "min_continuous_interval_seconds" in payload
    assert "SIMULATOR_DATABASE_URL" not in payload
    assert "AZURE_STORAGE_CONNECTION_STRING" not in payload


def test_exports_files_endpoint_returns_list() -> None:
    client = TestClient(app)

    response = client.get("/api/exports/files")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_sample_entity_endpoint_returns_rows_when_seeded() -> None:
    client = TestClient(app)

    response = client.get("/api/samples/netsuite/invoices?limit=2")

    assert response.status_code in {200, 404}
    if response.status_code == 200:
        payload = response.json()
        assert payload["entity"] == "invoices"
        assert payload["row_count"] <= 2


def test_generation_status_endpoint_returns_control_shape() -> None:
    client = TestClient(app)

    response = client.get("/api/generation/status")

    assert response.status_code == 200
    payload = response.json()
    assert "status" in payload
    assert "is_running" in payload


def test_generation_logs_endpoint_returns_list() -> None:
    client = TestClient(app)

    response = client.get("/api/generation/logs?limit=5")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_generation_seed_and_validation_api_record_runs(temp_simulator_settings: Path) -> None:
    client = TestClient(app)

    seed_response = client.post("/api/generation/seed", json={"seed": 42, "scale": 1, "confirm": True})
    validation_response = client.post("/api/generation/validation", json={})
    runs_response = client.get("/api/generation/runs?limit=1")

    assert seed_response.status_code == 200
    assert seed_response.json()["status"] == "succeeded"
    assert validation_response.status_code == 200
    assert validation_response.json()["status"] == "passed"
    assert runs_response.status_code == 200
    assert runs_response.json()[0]["generation_type"] == "seed"


def test_mutating_generation_endpoints_require_confirmation(temp_simulator_settings: Path) -> None:
    client = TestClient(app)

    seed_response = client.post("/api/generation/seed", json={"seed": 42, "scale": 1})
    incremental_response = client.post(
        "/api/generation/incremental",
        json={"business_date": "2026-05-28", "seed": 42},
    )
    export_response = client.post("/api/exports/batches", json={})

    assert seed_response.status_code == 409
    assert incremental_response.status_code == 409
    assert export_response.status_code == 409
    assert seed_response.json()["detail"]["status"] == "confirmation_required"


def test_simulator_status_reports_database_mode_configuration_gap(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("SIMULATOR_STORAGE_BACKEND", "postgresql")
    monkeypatch.setenv("SIMULATOR_DATABASE_URL", "")
    monkeypatch.setenv("SIMULATOR_DATA_ROOT", str(tmp_path / "synthetic"))
    get_settings.cache_clear()
    client = TestClient(app)

    response = client.get("/api/simulator/status")

    get_settings.cache_clear()
    assert response.status_code == 200
    payload = response.json()
    assert payload["storage_backend"] == "postgresql"
    assert payload["database_connectivity"]["status"] == "failed"


def test_backend_serves_built_frontend_when_dist_is_configured(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    frontend_dist = tmp_path / "dist"
    assets_dir = frontend_dist / "assets"
    assets_dir.mkdir(parents=True)
    (frontend_dist / "index.html").write_text("<html><body>ERP Admin UI</body></html>", encoding="utf-8")
    (assets_dir / "app.js").write_text("console.log('erp');", encoding="utf-8")
    monkeypatch.setenv("SIMULATOR_FRONTEND_DIST", str(frontend_dist))
    monkeypatch.setenv("SIMULATOR_SERVE_FRONTEND", "true")
    get_settings.cache_clear()
    client = TestClient(app)

    root_response = client.get("/")
    asset_response = client.get("/assets/app.js")
    fallback_response = client.get("/manufacturing/orders")

    get_settings.cache_clear()
    assert root_response.status_code == 200
    assert "ERP Admin UI" in root_response.text
    assert asset_response.status_code == 200
    assert "console.log" in asset_response.text
    assert fallback_response.status_code == 200
    assert "ERP Admin UI" in fallback_response.text
