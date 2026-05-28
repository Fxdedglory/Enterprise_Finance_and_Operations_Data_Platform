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
