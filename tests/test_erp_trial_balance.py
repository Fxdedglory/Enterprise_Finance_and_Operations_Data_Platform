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
from app.backend.erp_trial_balance import TrialBalanceService
from app.backend.erp_workflow import read_workflow_operations
from app.backend.main import app


@pytest.fixture
def trial_balance_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    accounts_path = tmp_path / "data" / "erp" / "chart_of_accounts.csv"
    periods_path = tmp_path / "data" / "erp" / "fiscal_periods.csv"
    entries_path = tmp_path / "data" / "erp" / "journal_entries.csv"
    lines_path = tmp_path / "data" / "erp" / "journal_entry_lines.csv"
    accounts_service = ChartOfAccountsService(
        accounts_path=accounts_path,
        workflow_operations_path=workflow_operations_path,
    )
    fiscal_periods_service = FiscalPeriodsService(
        periods_path=periods_path,
        workflow_operations_path=workflow_operations_path,
    )
    journal_entries_service = JournalEntriesService(
        entries_path=entries_path,
        lines_path=lines_path,
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    trial_balance_service = TrialBalanceService(
        accounts_path=accounts_path,
        periods_path=periods_path,
        entries_path=entries_path,
        lines_path=lines_path,
    )
    monkeypatch.setattr(backend_main, "chart_accounts_service", accounts_service)
    monkeypatch.setattr(backend_main, "fiscal_periods_service", fiscal_periods_service)
    monkeypatch.setattr(backend_main, "journal_entries_service", journal_entries_service)
    monkeypatch.setattr(backend_main, "trial_balance_service", trial_balance_service)
    yield {
        "accounts": accounts_service,
        "periods": fiscal_periods_service,
        "journals": journal_entries_service,
        "trial_balance": trial_balance_service,
        "operations_path": workflow_operations_path,
        "paths": [accounts_path, periods_path, entries_path, lines_path],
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


def journal_payload(
    journal_number: str,
    *,
    amount: str = "100.00",
    period_id: str = "FP-2026-1",
    posting_date: str = "2026-01-15",
) -> dict[str, object]:
    return {
        "journal_number": journal_number,
        "journal_date": posting_date,
        "posting_date": posting_date,
        "period_id": period_id,
        "source": "Manual",
        "description": f"Trial balance seed {journal_number}",
        "actor": "controller@example.com",
        "lines": [
            {"account_code": "1000", "debit": amount, "credit": "0.00", "memo": "Cash"},
            {"account_code": "4000", "debit": "0.00", "credit": amount, "memo": "Revenue"},
        ],
    }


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


def commit_journal(client: TestClient, payload: dict[str, object]) -> str:
    response = client.post(
        "/api/erp/gl/journal-entries/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return str(response.json()["record_id"])


def commit_journal_action(client: TestClient, journal_id: str, action: str) -> None:
    response = client.post(
        f"/api/erp/gl/journal-entries/{journal_id}/{action}/commit",
        json={"actor": "controller@example.com", "reason": ""},
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200


def seed_foundation(client: TestClient) -> None:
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
    commit_period(client, period_payload())


def create_journal_with_status(
    client: TestClient,
    journal_number: str,
    status: str,
    *,
    amount: str = "100.00",
    period_id: str = "FP-2026-1",
    posting_date: str = "2026-01-15",
) -> str:
    journal_id = commit_journal(
        client,
        journal_payload(
            journal_number,
            amount=amount,
            period_id=period_id,
            posting_date=posting_date,
        ),
    )
    if status == "Draft":
        return journal_id
    if status == "Voided":
        commit_journal_action(client, journal_id, "void")
        return journal_id
    commit_journal_action(client, journal_id, "submit")
    if status == "Pending Approval":
        return journal_id
    if status == "Rejected":
        commit_journal_action(client, journal_id, "reject")
        return journal_id
    commit_journal_action(client, journal_id, "approve")
    if status == "Approved":
        return journal_id
    if status == "Posted":
        commit_journal_action(client, journal_id, "post")
        return journal_id
    raise AssertionError(f"Unsupported test status: {status}")


def row_by_code(payload: dict[str, Any], account_code: str) -> dict[str, Any]:
    return next(row for row in payload["rows"] if row["account_code"] == account_code)


def test_trial_balance_endpoint_returns_empty_report_without_mutating_files(
    trial_balance_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    response = client.get("/api/erp/reports/trial-balance")

    payload = response.json()
    assert response.status_code == 200
    assert payload["rows"] == []
    assert payload["total_debits"] == "0.00"
    assert payload["total_credits"] == "0.00"
    assert payload["is_balanced"] is True
    assert all(not path.exists() for path in trial_balance_services["paths"])


@pytest.mark.parametrize("status", ["Draft", "Pending Approval", "Approved", "Rejected", "Voided"])
def test_trial_balance_excludes_non_posted_journal_statuses(
    trial_balance_services: dict[str, Any],
    status: str,
) -> None:
    client = TestClient(app)
    seed_foundation(client)
    create_journal_with_status(client, f"JE-{status.replace(' ', '-').upper()}", status)

    response = client.get("/api/erp/reports/trial-balance")

    assert response.status_code == 200
    payload = response.json()
    assert payload["rows"] == []
    assert payload["total_debits"] == "0.00"
    assert payload["total_credits"] == "0.00"


def test_trial_balance_includes_posted_journals_and_calculates_totals(
    trial_balance_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_foundation(client)
    create_journal_with_status(client, "JE-POSTED-1", "Posted", amount="100.00")
    create_journal_with_status(client, "JE-POSTED-2", "Posted", amount="25.00")

    response = client.get("/api/erp/reports/trial-balance")

    assert response.status_code == 200
    payload = response.json()
    cash = row_by_code(payload, "1000")
    revenue = row_by_code(payload, "4000")
    assert cash["debit_total"] == "125.00"
    assert cash["credit_total"] == "0.00"
    assert cash["net_debit"] == "125.00"
    assert cash["net_credit"] == "0.00"
    assert cash["activity_count"] == 2
    assert revenue["debit_total"] == "0.00"
    assert revenue["credit_total"] == "125.00"
    assert revenue["net_debit"] == "0.00"
    assert revenue["net_credit"] == "125.00"
    assert revenue["activity_count"] == 2
    assert payload["total_debits"] == "125.00"
    assert payload["total_credits"] == "125.00"
    assert payload["total_net_debits"] == "125.00"
    assert payload["total_net_credits"] == "125.00"
    assert payload["is_balanced"] is True


def test_trial_balance_account_code_filter_works(trial_balance_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    create_journal_with_status(client, "JE-FILTER-ACCOUNT", "Posted", amount="80.00")

    response = client.get("/api/erp/reports/trial-balance?account_code=1000")

    assert response.status_code == 200
    payload = response.json()
    assert [row["account_code"] for row in payload["rows"]] == ["1000"]
    assert payload["total_debits"] == "80.00"
    assert payload["total_credits"] == "0.00"
    assert payload["is_balanced"] is False
    assert payload["filters_applied"] == {"account_code": "1000"}


def test_trial_balance_period_and_date_filters_work(trial_balance_services: dict[str, Any]) -> None:
    client = TestClient(app)
    seed_foundation(client)
    commit_period(
        client,
        period_payload(
            fiscal_year="2027",
            period_number="1",
            period_name="FY2027 P1",
            start_date="2027-01-01",
            end_date="2027-01-31",
        ),
    )
    create_journal_with_status(client, "JE-2026", "Posted", amount="70.00")
    create_journal_with_status(
        client,
        "JE-2027",
        "Posted",
        amount="30.00",
        period_id="FP-2027-1",
        posting_date="2027-01-15",
    )

    period_response = client.get("/api/erp/reports/trial-balance?period_id=FP-2026-1")
    date_response = client.get(
        "/api/erp/reports/trial-balance?start_date=2027-01-01&end_date=2027-01-31"
    )

    assert period_response.status_code == 200
    assert period_response.json()["total_debits"] == "70.00"
    assert period_response.json()["total_credits"] == "70.00"
    assert period_response.json()["filters_applied"] == {"period_id": "FP-2026-1"}
    assert date_response.status_code == 200
    assert date_response.json()["total_debits"] == "30.00"
    assert date_response.json()["total_credits"] == "30.00"
    assert date_response.json()["filters_applied"] == {
        "start_date": "2027-01-01",
        "end_date": "2027-01-31",
    }


def test_trial_balance_get_does_not_mutate_csv_or_append_audit(
    trial_balance_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_foundation(client)
    create_journal_with_status(client, "JE-READONLY", "Posted", amount="55.00")
    before_files = {
        path: path.read_text(encoding="utf-8") for path in trial_balance_services["paths"]
    }
    before_operations = read_workflow_operations(trial_balance_services["operations_path"])

    response = client.get("/api/erp/reports/trial-balance")

    after_files = {
        path: path.read_text(encoding="utf-8") for path in trial_balance_services["paths"]
    }
    after_operations = read_workflow_operations(trial_balance_services["operations_path"])
    assert response.status_code == 200
    assert after_files == before_files
    assert after_operations == before_operations
