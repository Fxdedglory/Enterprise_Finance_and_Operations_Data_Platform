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
