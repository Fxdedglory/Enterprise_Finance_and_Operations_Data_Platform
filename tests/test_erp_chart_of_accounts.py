from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def chart_accounts_service(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[ChartOfAccountsService]:
    service = ChartOfAccountsService(
        accounts_path=tmp_path / "data" / "erp" / "chart_of_accounts.csv",
        workflow_operations_path=tmp_path / "metadata" / "workflow_operations.json",
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", service)
    yield service


def create_payload(account_code: str = "1000", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "account_code": account_code,
        "account_name": "Cash Operating",
        "account_type": "Asset",
        "normal_balance": "Debit",
        "parent_account_code": "",
        "is_posting_account": True,
        "status": "Active",
        "effective_date": "2026-06-12",
        "retired_date": "",
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def commit_account(
    client: TestClient,
    payload: dict[str, object],
) -> dict[str, object]:
    response = client.post(
        "/api/erp/gl/chart-of-accounts/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def account_rows(service: ChartOfAccountsService) -> list[dict[str, str]]:
    return read_erp_csv(service.accounts_path)


def test_account_create_preview_does_not_mutate_data(
    chart_accounts_service: ChartOfAccountsService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/gl/chart-of-accounts/preview", json=create_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not chart_accounts_service.accounts_path.exists()
    assert read_workflow_operations(chart_accounts_service.workflow_operations_path) == []


def test_account_create_commit_requires_confirm_generation_header(
    chart_accounts_service: ChartOfAccountsService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/gl/chart-of-accounts/commit", json=create_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert account_rows(chart_accounts_service) == []
    assert read_workflow_operations(chart_accounts_service.workflow_operations_path) == []


def test_account_create_commit_writes_csv_record_and_appends_audit_event(
    chart_accounts_service: ChartOfAccountsService,
) -> None:
    client = TestClient(app)

    response_payload = commit_account(client, create_payload(account_code="1100"))

    rows = account_rows(chart_accounts_service)
    operations = read_workflow_operations(chart_accounts_service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["account_code"] == "1100"
    assert rows[0]["status"] == "Active"
    assert rows[0]["source_workflow"] == "Chart of Accounts"
    assert rows[0]["source_operation_id"] == operations[0]["operation_id"]
    assert len(operations) == 1
    assert operations[0]["module"] == "ERP"
    assert operations[0]["domain"] == "General Ledger"
    assert operations[0]["workflow"] == "Chart of Accounts"
    assert operations[0]["action"] == "CREATE_ACCOUNT"
    assert operations[0]["record_type"] == "chart_of_account"
    assert operations[0]["record_id"] == response_payload["record_id"]
    assert operations[0]["confirm_generation"] is True


def test_duplicate_account_code_is_rejected(
    chart_accounts_service: ChartOfAccountsService,
) -> None:
    client = TestClient(app)
    commit_account(client, create_payload(account_code="1200"))

    response = client.post("/api/erp/gl/chart-of-accounts/preview", json=create_payload(account_code="1200"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "account_code"
    assert payload["validation"]["errors"][0]["code"] == "duplicate"
    assert len(account_rows(chart_accounts_service)) == 1


def test_invalid_parent_account_code_is_rejected(
    chart_accounts_service: ChartOfAccountsService,
) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/gl/chart-of-accounts/preview",
        json=create_payload(account_code="1300", parent_account_code="9999"),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "parent_account_code"
    assert payload["validation"]["errors"][0]["code"] == "not_found"
    assert not chart_accounts_service.accounts_path.exists()


def test_status_change_preview_does_not_mutate_data(
    chart_accounts_service: ChartOfAccountsService,
) -> None:
    client = TestClient(app)
    commit_response = commit_account(client, create_payload(account_code="1400"))
    account_id = str(commit_response["record_id"])
    before = chart_accounts_service.accounts_path.read_text(encoding="utf-8")

    response = client.post(
        f"/api/erp/gl/chart-of-accounts/{account_id}/status/preview",
        json={"status": "Blocked", "actor": "controller@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert chart_accounts_service.accounts_path.read_text(encoding="utf-8") == before


def test_status_change_commit_updates_status_and_audit_event(
    chart_accounts_service: ChartOfAccountsService,
) -> None:
    client = TestClient(app)
    commit_response = commit_account(client, create_payload(account_code="1500"))
    account_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/gl/chart-of-accounts/{account_id}/status/commit",
        json={"status": "Blocked", "actor": "controller@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    rows = account_rows(chart_accounts_service)
    operations = read_workflow_operations(chart_accounts_service.workflow_operations_path)
    assert response.status_code == 200
    assert rows[0]["status"] == "Blocked"
    assert rows[0]["is_posting_account"] == "false"
    assert operations[-1]["action"] == "CHANGE_ACCOUNT_STATUS"
    assert operations[-1]["status_before"] == "Active"
    assert operations[-1]["status_after"] == "Blocked"
    assert operations[-1]["record_id"] == account_id


def test_invalid_status_transition_is_rejected(
    chart_accounts_service: ChartOfAccountsService,
) -> None:
    client = TestClient(app)
    commit_response = commit_account(client, create_payload(account_code="1600"))
    account_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/gl/chart-of-accounts/{account_id}/status/preview",
        json={"status": "Draft", "actor": "controller@example.com"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "status"
    assert payload["validation"]["errors"][0]["code"] == "invalid_transition"
    assert account_rows(chart_accounts_service)[0]["status"] == "Active"
