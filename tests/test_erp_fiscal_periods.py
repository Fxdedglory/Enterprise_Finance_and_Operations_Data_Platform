from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def fiscal_periods_service(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[FiscalPeriodsService]:
    service = FiscalPeriodsService(
        periods_path=tmp_path / "data" / "erp" / "fiscal_periods.csv",
        workflow_operations_path=tmp_path / "metadata" / "workflow_operations.json",
    )
    monkeypatch.setattr(backend_main, "fiscal_periods_service", service)
    yield service


def create_payload(period_number: str = "1", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "fiscal_year": "2026",
        "period_number": period_number,
        "period_name": f"FY2026 P{period_number}",
        "start_date": "2026-01-01",
        "end_date": "2026-01-31",
        "status": "Future",
        "is_adjustment_period": False,
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def commit_period(
    client: TestClient,
    payload: dict[str, object],
) -> dict[str, object]:
    response = client.post(
        "/api/erp/gl/fiscal-periods/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def commit_status(
    client: TestClient,
    period_id: str,
    status: str,
    *,
    reopen: bool = False,
) -> dict[str, object]:
    response = client.post(
        f"/api/erp/gl/fiscal-periods/{period_id}/status/commit",
        json={"status": status, "actor": "controller@example.com", "reopen": reopen},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def period_rows(service: FiscalPeriodsService) -> list[dict[str, str]]:
    return read_erp_csv(service.periods_path)


def test_fiscal_period_create_preview_does_not_mutate_data(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/gl/fiscal-periods/preview", json=create_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not fiscal_periods_service.periods_path.exists()
    assert read_workflow_operations(fiscal_periods_service.workflow_operations_path) == []


def test_fiscal_period_create_commit_requires_confirm_generation_header(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/gl/fiscal-periods/commit", json=create_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert period_rows(fiscal_periods_service) == []
    assert read_workflow_operations(fiscal_periods_service.workflow_operations_path) == []


def test_fiscal_period_create_commit_writes_csv_record_and_appends_audit_event(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)

    response_payload = commit_period(client, create_payload())

    rows = period_rows(fiscal_periods_service)
    operations = read_workflow_operations(fiscal_periods_service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["period_id"] == "FP-2026-1"
    assert rows[0]["period_name"] == "FY2026 P1"
    assert rows[0]["source_workflow"] == "Fiscal Periods"
    assert rows[0]["source_operation_id"] == operations[0]["operation_id"]
    assert len(operations) == 1
    assert operations[0]["module"] == "ERP"
    assert operations[0]["domain"] == "General Ledger"
    assert operations[0]["workflow"] == "Fiscal Periods"
    assert operations[0]["action"] == "CREATE_PERIOD"
    assert operations[0]["record_type"] == "fiscal_period"
    assert operations[0]["record_id"] == response_payload["record_id"]
    assert operations[0]["confirm_generation"] is True


def test_duplicate_fiscal_year_and_period_number_is_rejected(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)
    commit_period(client, create_payload())

    response = client.post("/api/erp/gl/fiscal-periods/preview", json=create_payload())

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "period_number"
    assert payload["validation"]["errors"][0]["code"] == "duplicate"
    assert len(period_rows(fiscal_periods_service)) == 1


def test_overlapping_fiscal_period_date_ranges_are_rejected(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)
    commit_period(client, create_payload())

    response = client.post(
        "/api/erp/gl/fiscal-periods/preview",
        json=create_payload(
            period_number="2",
            period_name="FY2026 P2",
            start_date="2026-01-15",
            end_date="2026-02-15",
        ),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["code"] == "date_overlap"


def test_invalid_date_range_is_rejected(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/gl/fiscal-periods/preview",
        json=create_payload(start_date="2026-02-01", end_date="2026-01-31"),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "end_date"
    assert payload["validation"]["errors"][0]["code"] == "invalid_range"
    assert not fiscal_periods_service.periods_path.exists()


def test_status_change_preview_does_not_mutate_data(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)
    commit_response = commit_period(client, create_payload())
    period_id = str(commit_response["record_id"])
    before = fiscal_periods_service.periods_path.read_text(encoding="utf-8")

    response = client.post(
        f"/api/erp/gl/fiscal-periods/{period_id}/status/preview",
        json={"status": "Open", "actor": "controller@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert fiscal_periods_service.periods_path.read_text(encoding="utf-8") == before


def test_status_change_commit_updates_status_and_audit_event(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)
    commit_response = commit_period(client, create_payload())
    period_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/gl/fiscal-periods/{period_id}/status/commit",
        json={"status": "Open", "actor": "controller@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    rows = period_rows(fiscal_periods_service)
    operations = read_workflow_operations(fiscal_periods_service.workflow_operations_path)
    assert response.status_code == 200
    assert rows[0]["status"] == "Open"
    assert operations[-1]["action"] == "CHANGE_PERIOD_STATUS"
    assert operations[-1]["status_before"] == "Future"
    assert operations[-1]["status_after"] == "Open"
    assert operations[-1]["record_id"] == period_id


def test_invalid_status_transition_is_rejected(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)
    commit_response = commit_period(client, create_payload())
    period_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/gl/fiscal-periods/{period_id}/status/preview",
        json={"status": "Closed", "actor": "controller@example.com"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "status"
    assert payload["validation"]["errors"][0]["code"] == "invalid_transition"
    assert period_rows(fiscal_periods_service)[0]["status"] == "Future"


def test_closed_period_edit_is_rejected_unless_reopened(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)
    commit_response = commit_period(client, create_payload())
    period_id = str(commit_response["record_id"])
    commit_status(client, period_id, "Open")
    commit_status(client, period_id, "Soft Closed")
    commit_status(client, period_id, "Closed")

    edit_response = client.post(
        f"/api/erp/gl/fiscal-periods/{period_id}/preview",
        json={
            "period_name": "Edited Closed Period",
            "start_date": "2026-01-01",
            "end_date": "2026-01-31",
            "is_adjustment_period": False,
            "actor": "controller@example.com",
        },
    )
    reopen_without_flag_response = client.post(
        f"/api/erp/gl/fiscal-periods/{period_id}/status/preview",
        json={"status": "Open", "actor": "controller@example.com"},
    )
    reopen_response = client.post(
        f"/api/erp/gl/fiscal-periods/{period_id}/status/commit",
        json={"status": "Open", "actor": "controller@example.com", "reopen": True},
        headers={"X-Confirm-Generation": "true"},
    )

    assert edit_response.status_code == 200
    assert edit_response.json()["status"] == "validation_failed"
    assert edit_response.json()["validation"]["errors"][0]["code"] == "closed_period_locked"
    assert reopen_without_flag_response.status_code == 200
    assert reopen_without_flag_response.json()["status"] == "validation_failed"
    assert reopen_without_flag_response.json()["validation"]["errors"][0]["code"] == "explicit_reopen_required"
    assert reopen_response.status_code == 200
    assert period_rows(fiscal_periods_service)[0]["status"] == "Open"
    assert read_workflow_operations(fiscal_periods_service.workflow_operations_path)[-1]["action"] == "REOPEN_PERIOD"


def test_open_period_helper_returns_posting_eligibility(
    fiscal_periods_service: FiscalPeriodsService,
) -> None:
    client = TestClient(app)
    commit_response = commit_period(client, create_payload())
    period_id = str(commit_response["record_id"])

    assert fiscal_periods_service.is_posting_date_open("2026-01-15", fiscal_year="2026") is False

    commit_status(client, period_id, "Open")

    assert fiscal_periods_service.is_posting_date_open("2026-01-15", fiscal_year="2026") is True
    assert fiscal_periods_service.is_posting_date_open("2026-02-15", fiscal_year="2026") is False
    assert fiscal_periods_service.get_open_posting_period("2026-01-15")["period_id"] == period_id
