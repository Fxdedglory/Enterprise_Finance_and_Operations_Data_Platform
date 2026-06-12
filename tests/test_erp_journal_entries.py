from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_journal_entries import JournalEntriesService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations
from app.backend.main import app


@pytest.fixture
def journal_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    accounts_service = ChartOfAccountsService(
        accounts_path=tmp_path / "data" / "erp" / "chart_of_accounts.csv",
        workflow_operations_path=workflow_operations_path,
    )
    fiscal_periods_service = FiscalPeriodsService(
        periods_path=tmp_path / "data" / "erp" / "fiscal_periods.csv",
        workflow_operations_path=workflow_operations_path,
    )
    journal_entries_service = JournalEntriesService(
        entries_path=tmp_path / "data" / "erp" / "journal_entries.csv",
        lines_path=tmp_path / "data" / "erp" / "journal_entry_lines.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "journal_entries_service", journal_entries_service)
    yield {
        "accounts": accounts_service,
        "periods": fiscal_periods_service,
        "journals": journal_entries_service,
        "operations_path": workflow_operations_path,
    }


def account_payload(account_code: str, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "account_code": account_code,
        "account_name": f"Account {account_code}",
        "account_type": "Asset",
        "normal_balance": "Debit",
        "parent_account_code": "",
        "is_posting_account": True,
        "status": "Active",
        "effective_date": "2026-01-01",
        "retired_date": "",
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def period_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "fiscal_year": "2026",
        "period_number": "1",
        "period_name": "FY2026 P1",
        "start_date": "2026-01-01",
        "end_date": "2026-01-31",
        "status": "Open",
        "is_adjustment_period": False,
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def journal_payload(journal_number: str = "JE-001", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "journal_number": journal_number,
        "journal_date": "2026-01-15",
        "posting_date": "2026-01-15",
        "period_id": "FP-2026-1",
        "source": "Manual",
        "description": "Manual accrual entry",
        "actor": "controller@example.com",
        "lines": [
            {
                "account_code": "1000",
                "department": "Finance",
                "project": "",
                "debit": "100.00",
                "credit": "0.00",
                "memo": "Debit line",
            },
            {
                "account_code": "4000",
                "department": "Finance",
                "project": "",
                "debit": "0.00",
                "credit": "100.00",
                "memo": "Credit line",
            },
        ],
    }
    payload.update(overrides)
    return payload


def update_payload(**overrides: object) -> dict[str, object]:
    payload = journal_payload()
    payload.pop("journal_number")
    payload.update(overrides)
    return payload


def commit_account(client: TestClient, payload: dict[str, object]) -> None:
    response = client.post(
        "/api/erp/gl/chart-of-accounts/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def commit_period(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/gl/fiscal-periods/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_period_status(client: TestClient, period_id: str, status: str) -> None:
    response = client.post(
        f"/api/erp/gl/fiscal-periods/{period_id}/status/commit",
        json={"status": status, "actor": "controller@example.com", "reopen": False},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def seed_foundation(client: TestClient) -> str:
    commit_account(client, account_payload("1000", account_name="Cash Operating"))
    commit_account(
        client,
        account_payload(
            "4000",
            account_name="Service Revenue",
            account_type="Revenue",
            normal_balance="Credit",
        ),
    )
    commit_account(
        client,
        account_payload(
            "2000",
            account_name="Blocked Clearing",
            account_type="Liability",
            normal_balance="Credit",
            status="Blocked",
        ),
    )
    commit_account(
        client,
        account_payload(
            "9999",
            account_name="Reporting Summary",
            is_posting_account=False,
        ),
    )
    return commit_period(client, period_payload())


def commit_journal(client: TestClient, payload: dict[str, object]) -> dict[str, object]:
    response = client.post(
        "/api/erp/gl/journal-entries/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def commit_journal_action(client: TestClient, journal_id: str, action: str) -> dict[str, object]:
    response = client.post(
        f"/api/erp/gl/journal-entries/{journal_id}/{action}/commit",
        json={"actor": "controller@example.com", "reason": ""},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def journal_rows(service: JournalEntriesService) -> list[dict[str, str]]:
    return read_erp_csv(service.entries_path)


def line_rows(service: JournalEntriesService) -> list[dict[str, str]]:
    return read_erp_csv(service.lines_path)


def error_codes(payload: dict[str, Any]) -> set[str]:
    return {str(error["code"]) for error in payload["validation"]["errors"]}


def test_journal_create_preview_does_not_mutate_data(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    service: JournalEntriesService = journal_services["journals"]
    operations_before = read_workflow_operations(service.workflow_operations_path)

    response = client.post("/api/erp/gl/journal-entries/preview", json=journal_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not service.entries_path.exists()
    assert not service.lines_path.exists()
    assert read_workflow_operations(service.workflow_operations_path) == operations_before


def test_journal_create_commit_requires_confirm_generation_header(
    journal_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_foundation(client)
    service: JournalEntriesService = journal_services["journals"]

    response = client.post("/api/erp/gl/journal-entries/commit", json=journal_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert journal_rows(service) == []
    assert line_rows(service) == []


def test_journal_create_commit_writes_header_lines_and_audit_event(
    journal_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_foundation(client)
    service: JournalEntriesService = journal_services["journals"]

    response_payload = commit_journal(client, journal_payload("JE-002"))

    rows = journal_rows(service)
    lines = line_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["journal_number"] == "JE-002"
    assert rows[0]["status"] == "Draft"
    assert rows[0]["total_debit"] == "100.00"
    assert rows[0]["source_workflow"] == "Journal Entries"
    assert len(lines) == 2
    assert {line["account_code"] for line in lines} == {"1000", "4000"}
    assert operations[-1]["module"] == "ERP"
    assert operations[-1]["domain"] == "General Ledger"
    assert operations[-1]["workflow"] == "Journal Entries"
    assert operations[-1]["action"] == "CREATE_JOURNAL"
    assert operations[-1]["record_type"] == "journal_entry"
    assert operations[-1]["record_id"] == response_payload["record_id"]
    assert operations[-1]["confirm_generation"] is True
    assert rows[0]["source_operation_id"] == operations[-1]["operation_id"]


def test_unbalanced_journal_is_rejected(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)

    response = client.post(
        "/api/erp/gl/journal-entries/preview",
        json=journal_payload(
            "JE-003",
            lines=[
                {"account_code": "1000", "debit": "100.00", "credit": "0.00"},
                {"account_code": "4000", "debit": "0.00", "credit": "90.00"},
            ],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "unbalanced" in error_codes(response.json())


def test_duplicate_journal_number_is_rejected(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    service: JournalEntriesService = journal_services["journals"]
    commit_journal(client, journal_payload("JE-004"))

    response = client.post("/api/erp/gl/journal-entries/preview", json=journal_payload("JE-004"))

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "duplicate" in error_codes(response.json())
    assert len(journal_rows(service)) == 1


def test_invalid_account_code_is_rejected(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)

    response = client.post(
        "/api/erp/gl/journal-entries/preview",
        json=journal_payload(
            "JE-005",
            lines=[
                {"account_code": "NOPE", "debit": "100.00", "credit": "0.00"},
                {"account_code": "4000", "debit": "0.00", "credit": "100.00"},
            ],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "not_found" in error_codes(response.json())


def test_blocked_account_is_rejected(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)

    response = client.post(
        "/api/erp/gl/journal-entries/preview",
        json=journal_payload(
            "JE-006",
            lines=[
                {"account_code": "2000", "debit": "100.00", "credit": "0.00"},
                {"account_code": "4000", "debit": "0.00", "credit": "100.00"},
            ],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "blocked_or_retired_account" in error_codes(response.json())


def test_non_posting_account_is_rejected(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)

    response = client.post(
        "/api/erp/gl/journal-entries/preview",
        json=journal_payload(
            "JE-007",
            lines=[
                {"account_code": "9999", "debit": "100.00", "credit": "0.00"},
                {"account_code": "4000", "debit": "0.00", "credit": "100.00"},
            ],
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "non_posting_account" in error_codes(response.json())


def test_closed_fiscal_period_blocks_posting(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    period_id = seed_foundation(client)
    commit_response = commit_journal(client, journal_payload("JE-008"))
    journal_id = str(commit_response["record_id"])
    commit_journal_action(client, journal_id, "submit")
    commit_journal_action(client, journal_id, "approve")
    commit_period_status(client, period_id, "Soft Closed")
    commit_period_status(client, period_id, "Closed")

    response = client.post(
        f"/api/erp/gl/journal-entries/{journal_id}/post/preview",
        json={"actor": "controller@example.com", "reason": ""},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "posting_period_not_open" in error_codes(response.json())


def test_submit_preview_does_not_mutate_data(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    service: JournalEntriesService = journal_services["journals"]
    commit_response = commit_journal(client, journal_payload("JE-009"))
    journal_id = str(commit_response["record_id"])
    before = service.entries_path.read_text(encoding="utf-8")
    operations_before = read_workflow_operations(service.workflow_operations_path)

    response = client.post(
        f"/api/erp/gl/journal-entries/{journal_id}/submit/preview",
        json={"actor": "controller@example.com", "reason": ""},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert service.entries_path.read_text(encoding="utf-8") == before
    assert read_workflow_operations(service.workflow_operations_path) == operations_before


def test_submit_commit_updates_status_and_audit_event(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    service: JournalEntriesService = journal_services["journals"]
    commit_response = commit_journal(client, journal_payload("JE-010"))
    journal_id = str(commit_response["record_id"])

    response = commit_journal_action(client, journal_id, "submit")

    rows = journal_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert response["status"] == "committed"
    assert rows[0]["status"] == "Pending Approval"
    assert operations[-1]["action"] == "SUBMIT_JOURNAL"
    assert operations[-1]["status_before"] == "Draft"
    assert operations[-1]["status_after"] == "Pending Approval"


def test_approve_commit_updates_status_and_audit_event(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    service: JournalEntriesService = journal_services["journals"]
    commit_response = commit_journal(client, journal_payload("JE-011"))
    journal_id = str(commit_response["record_id"])
    commit_journal_action(client, journal_id, "submit")

    commit_journal_action(client, journal_id, "approve")

    rows = journal_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert rows[0]["status"] == "Approved"
    assert operations[-1]["action"] == "APPROVE_JOURNAL"
    assert operations[-1]["status_before"] == "Pending Approval"
    assert operations[-1]["status_after"] == "Approved"


def test_reject_commit_updates_status_and_audit_event(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    service: JournalEntriesService = journal_services["journals"]
    commit_response = commit_journal(client, journal_payload("JE-012"))
    journal_id = str(commit_response["record_id"])
    commit_journal_action(client, journal_id, "submit")

    commit_journal_action(client, journal_id, "reject")

    rows = journal_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert rows[0]["status"] == "Rejected"
    assert operations[-1]["action"] == "REJECT_JOURNAL"
    assert operations[-1]["status_before"] == "Pending Approval"
    assert operations[-1]["status_after"] == "Rejected"


def test_post_commit_updates_status_and_audit_event(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    service: JournalEntriesService = journal_services["journals"]
    commit_response = commit_journal(client, journal_payload("JE-013"))
    journal_id = str(commit_response["record_id"])
    commit_journal_action(client, journal_id, "submit")
    commit_journal_action(client, journal_id, "approve")

    commit_journal_action(client, journal_id, "post")

    rows = journal_rows(service)
    operations = read_workflow_operations(service.workflow_operations_path)
    assert rows[0]["status"] == "Posted"
    assert operations[-1]["action"] == "POST_JOURNAL"
    assert operations[-1]["status_before"] == "Approved"
    assert operations[-1]["status_after"] == "Posted"


def test_posted_journal_cannot_be_edited(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    commit_response = commit_journal(client, journal_payload("JE-014"))
    journal_id = str(commit_response["record_id"])
    commit_journal_action(client, journal_id, "submit")
    commit_journal_action(client, journal_id, "approve")
    commit_journal_action(client, journal_id, "post")

    response = client.post(
        f"/api/erp/gl/journal-entries/{journal_id}/preview",
        json=update_payload(description="Attempted edit after posting"),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "journal_not_editable" in error_codes(response.json())


def test_invalid_status_transition_is_rejected(journal_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    service: JournalEntriesService = journal_services["journals"]
    commit_response = commit_journal(client, journal_payload("JE-015"))
    journal_id = str(commit_response["record_id"])

    response = client.post(
        f"/api/erp/gl/journal-entries/{journal_id}/approve/preview",
        json={"actor": "controller@example.com", "reason": ""},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "validation_failed"
    assert "invalid_transition" in error_codes(response.json())
    assert journal_rows(service)[0]["status"] == "Draft"
