from __future__ import annotations

from fastapi.testclient import TestClient

from app.backend.main import app


def test_health_endpoint_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_status_endpoint_returns_row_count_shape() -> None:
    client = TestClient(app)

    response = client.get("/api/simulator/status")

    assert response.status_code == 200
    payload = response.json()
    assert "row_counts" in payload
    assert "netsuite" in payload["row_counts"]
    assert "sap_hana" in payload["row_counts"]


def test_dashboard_summary_endpoint_returns_operational_sections() -> None:
    client = TestClient(app)

    response = client.get("/api/dashboard/summary")

    assert response.status_code == 200
    payload = response.json()
    assert {"finance", "inventory", "manufacturing", "quality", "vendors", "customers"}.issubset(
        payload["domains"]
    )
    assert "validation" in payload


def test_validation_endpoint_returns_status_shape() -> None:
    client = TestClient(app)

    response = client.get("/api/validation/results")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"passed", "failed"}
    assert "issues" in payload


def test_config_endpoint_does_not_expose_secret_values() -> None:
    client = TestClient(app)

    response = client.get("/api/simulator/config")

    assert response.status_code == 200
    payload = response.json()
    assert "storage_backend" in payload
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
