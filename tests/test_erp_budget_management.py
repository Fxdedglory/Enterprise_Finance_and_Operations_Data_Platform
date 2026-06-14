from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_budget_management import BudgetManagementService
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS, ChartOfAccountsService
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS, FiscalPeriodsService
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS, JOURNAL_ENTRY_LINE_FIELDS
from app.backend.erp_workflow import (
    read_erp_csv,
    read_workflow_operations,
    write_erp_csv,
    write_erp_json,
)
from app.backend.main import app


@pytest.fixture
def budget_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    data_root = tmp_path / "data" / "erp"
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    accounts_service = ChartOfAccountsService(
        accounts_path=data_root / "chart_of_accounts.csv",
        workflow_operations_path=workflow_operations_path,
    )
    fiscal_periods_service = FiscalPeriodsService(
        periods_path=data_root / "fiscal_periods.csv",
        workflow_operations_path=workflow_operations_path,
    )
    budget_service = BudgetManagementService(
        versions_path=data_root / "budget_versions.csv",
        lines_path=data_root / "budget_lines.csv",
        journal_entries_path=data_root / "journal_entries.csv",
        journal_lines_path=data_root / "journal_entry_lines.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    seed_chart_accounts(accounts_service)
    seed_fiscal_periods(fiscal_periods_service)
    write_erp_json(workflow_operations_path, [])
    monkeypatch.setattr(backend_main, "budget_management_service", budget_service)
    yield {
        "budget_service": budget_service,
        "accounts_service": accounts_service,
        "periods_service": fiscal_periods_service,
        "operations_path": workflow_operations_path,
    }


def role_headers(role: str, user: str = "budget.user@example.com") -> dict[str, str]:
    return {"X-ERP-Role": role, "X-ERP-User": user}


def seed_chart_accounts(service: ChartOfAccountsService) -> None:
    write_erp_csv(
        service.accounts_path,
        [
            chart_account("COA-4000", "4000", "Product Revenue", "Revenue", "Credit", True, "Active"),
            chart_account("COA-5000", "5000", "Operating Expense", "Expense", "Debit", True, "Active"),
            chart_account("COA-9000", "9000", "Header Account", "Expense", "Debit", False, "Active"),
            chart_account("COA-8000", "8000", "Blocked Expense", "Expense", "Debit", True, "Blocked"),
        ],
        CHART_OF_ACCOUNTS_FIELDS,
    )


def chart_account(
    account_id: str,
    account_code: str,
    account_name: str,
    account_type: str,
    normal_balance: str,
    is_posting: bool,
    status: str,
) -> dict[str, Any]:
    return {
        "account_id": account_id,
        "account_code": account_code,
        "account_name": account_name,
        "account_type": account_type,
        "normal_balance": normal_balance,
        "parent_account_code": "",
        "is_posting_account": "true" if is_posting else "false",
        "status": status,
        "effective_date": "2026-01-01",
        "retired_date": "",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def seed_fiscal_periods(service: FiscalPeriodsService) -> None:
    write_erp_csv(
        service.periods_path,
        [
            fiscal_period("PER-2026-01", "2026", "1", "2026-01-01", "2026-01-31"),
            fiscal_period("PER-2026-02", "2026", "2", "2026-02-01", "2026-02-28"),
            fiscal_period("PER-2027-01", "2027", "1", "2027-01-01", "2027-01-31"),
        ],
        FISCAL_PERIOD_FIELDS,
    )


def fiscal_period(
    period_id: str,
    fiscal_year: str,
    period_number: str,
    start_date: str,
    end_date: str,
) -> dict[str, Any]:
    return {
        "period_id": period_id,
        "fiscal_year": fiscal_year,
        "period_number": period_number,
        "period_name": f"{fiscal_year} Period {period_number}",
        "start_date": start_date,
        "end_date": end_date,
        "status": "Open",
        "is_adjustment_period": "false",
        "closed_at": "",
        "closed_by": "",
        "reopened_at": "",
        "reopened_by": "",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def version_payload(code: str = "FY2026-ORIG", **overrides: Any) -> dict[str, Any]:
    payload = {
        "budget_version_code": code,
        "budget_version_name": "FY2026 Original Budget",
        "fiscal_year": "2026",
        "scenario": "Original Budget",
        "currency": "USD",
        "description": "Board approved operating plan",
        "actor": "budget.manager@example.com",
    }
    payload.update(overrides)
    return payload


def line_payload(**overrides: Any) -> dict[str, Any]:
    payload = {
        "budget_version_code": "FY2026-ORIG",
        "period_id": "PER-2026-01",
        "account_code": "5000",
        "department": "FIN",
        "project": "ERP",
        "budget_amount": "100.00",
        "currency": "USD",
        "memo": "Operating expense plan",
        "actor": "budget.manager@example.com",
    }
    payload.update(overrides)
    return payload


def create_version(client: TestClient, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    response = client.post(
        "/api/erp/budget/versions/commit",
        json=payload or version_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()["result_summary"]["budget_version"]


def create_line(client: TestClient, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    response = client.post(
        "/api/erp/budget/lines/commit",
        json=payload or line_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()["result_summary"]["budget_line"]


def commit_version_action(client: TestClient, budget_version_id: str, action: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    response = client.post(
        f"/api/erp/budget/versions/{budget_version_id}/{action}/commit",
        json=payload or {"actor": "controller@example.com", "rejection_reason": "Needs revision"},
        headers={"X-Confirm-Generation": "true", **role_headers("Controller")},
    )
    assert response.status_code == 200, response.text
    return response.json()["result_summary"]["budget_version"]


def seed_journals(service: BudgetManagementService) -> None:
    write_erp_csv(
        service.journal_entries_path,
        [
            journal("JE-POSTED", "JRN-POSTED", "Posted", "PER-2026-01", "2026-01-20"),
            journal("JE-DRAFT", "JRN-DRAFT", "Draft", "PER-2026-01", "2026-01-21"),
            journal("JE-APPROVED", "JRN-APPROVED", "Approved", "PER-2026-01", "2026-01-22"),
            journal("JE-VOIDED", "JRN-VOIDED", "Voided", "PER-2026-01", "2026-01-23"),
        ],
        JOURNAL_ENTRY_FIELDS,
    )
    write_erp_csv(
        service.journal_lines_path,
        [
            journal_line("JL-1", "JE-POSTED", "5000", "FIN", "ERP", "120.00", "0.00"),
            journal_line("JL-2", "JE-POSTED", "4000", "FIN", "ERP", "0.00", "200.00"),
            journal_line("JL-3", "JE-DRAFT", "5000", "FIN", "ERP", "999.00", "0.00"),
            journal_line("JL-4", "JE-APPROVED", "5000", "FIN", "ERP", "888.00", "0.00"),
            journal_line("JL-5", "JE-VOIDED", "5000", "FIN", "ERP", "777.00", "0.00"),
        ],
        JOURNAL_ENTRY_LINE_FIELDS,
    )


def journal(journal_id: str, number: str, status: str, period_id: str, posting_date: str) -> dict[str, Any]:
    return {
        "journal_id": journal_id,
        "journal_number": number,
        "journal_date": posting_date,
        "posting_date": posting_date,
        "period_id": period_id,
        "source": "Manual",
        "description": number,
        "status": status,
        "total_debit": "120.00",
        "total_credit": "120.00",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "submitted_at": "",
        "submitted_by": "",
        "approved_at": "",
        "approved_by": "",
        "rejected_at": "",
        "rejected_by": "",
        "posted_at": "2026-01-20T00:00:00Z" if status == "Posted" else "",
        "posted_by": "controller@example.com" if status == "Posted" else "",
        "voided_at": "",
        "voided_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def journal_line(
    journal_line_id: str,
    journal_id: str,
    account_code: str,
    department: str,
    project: str,
    debit: str,
    credit: str,
) -> dict[str, Any]:
    return {
        "journal_line_id": journal_line_id,
        "journal_id": journal_id,
        "line_number": journal_line_id[-1],
        "account_code": account_code,
        "department": department,
        "project": project,
        "debit": debit,
        "credit": credit,
        "memo": "seed",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def test_budget_version_list_returns_empty_data(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.get("/api/erp/budget/versions")

    assert response.status_code == 200
    assert response.json() == {"budget_versions": [], "count": 0}
    assert read_erp_csv(budget_services["budget_service"].versions_path) == []


def test_budget_version_create_preview_does_not_mutate_data(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/budget/versions/preview", json=version_payload())

    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is True
    assert not budget_services["budget_service"].versions_path.exists()
    assert read_workflow_operations(budget_services["operations_path"]) == []


def test_budget_version_create_commit_requires_confirmation(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/budget/versions/commit", json=version_payload())

    assert response.status_code == 409
    assert read_erp_csv(budget_services["budget_service"].versions_path) == []


def test_budget_version_create_commit_writes_csv_and_audit(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)

    version = create_version(client)

    rows = read_erp_csv(budget_services["budget_service"].versions_path)
    events = read_workflow_operations(budget_services["operations_path"])
    assert rows[0]["budget_version_id"] == version["budget_version_id"]
    assert rows[0]["budget_version_code"] == "FY2026-ORIG"
    assert rows[0]["status"] == "Draft"
    assert events[-1]["workflow"] == "Budget Versions"
    assert events[-1]["record_type"] == "budget_version"
    assert events[-1]["role"] == "System Admin"


def test_budget_version_create_rejects_duplicate_and_bad_currency(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    create_version(client)

    duplicate = client.post(
        "/api/erp/budget/versions/commit",
        json=version_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    bad_currency = client.post(
        "/api/erp/budget/versions/commit",
        json=version_payload("FY2026-BAD", currency="US"),
        headers={"X-Confirm-Generation": "true"},
    )
    normalized = client.post(
        "/api/erp/budget/versions/commit",
        json=version_payload("FY2026-LOWER", currency="usd"),
        headers={"X-Confirm-Generation": "true"},
    )

    assert duplicate.status_code == 422
    assert bad_currency.status_code == 422
    assert normalized.status_code == 200
    assert normalized.json()["result_summary"]["budget_version"]["currency"] == "USD"


def test_budget_version_actions_and_active_uniqueness(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    first = create_version(client)
    create_line(client)

    submitted = commit_version_action(client, first["budget_version_id"], "submit")
    approved = commit_version_action(client, first["budget_version_id"], "approve")
    active = commit_version_action(client, first["budget_version_id"], "activate")
    locked = commit_version_action(client, first["budget_version_id"], "lock")
    archived = commit_version_action(client, first["budget_version_id"], "archive")

    assert submitted["status"] == "Pending Approval"
    assert approved["status"] == "Approved"
    assert active["status"] == "Active"
    assert locked["status"] == "Locked"
    assert archived["status"] == "Archived"
    events = read_workflow_operations(budget_services["operations_path"])
    assert events[-1]["status_after"] == "Archived"

    active_other = create_version(client, version_payload("FY2026-ACTIVE"))
    commit_version_action(client, active_other["budget_version_id"], "submit")
    commit_version_action(client, active_other["budget_version_id"], "approve")
    commit_version_action(client, active_other["budget_version_id"], "activate")
    conflict = create_version(client, version_payload("FY2026-CONFLICT"))
    commit_version_action(client, conflict["budget_version_id"], "submit")
    commit_version_action(client, conflict["budget_version_id"], "approve")

    response = client.post(
        f"/api/erp/budget/versions/{conflict['budget_version_id']}/activate/commit",
        json={"actor": "controller@example.com"},
        headers={"X-Confirm-Generation": "true", **role_headers("Controller")},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["validation"]["errors"][0]["code"] == "active_budget_exists"


def test_locked_and_archived_budget_versions_are_immutable(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    version = create_version(client)
    commit_version_action(client, version["budget_version_id"], "submit")
    commit_version_action(client, version["budget_version_id"], "approve")
    commit_version_action(client, version["budget_version_id"], "activate")
    locked = commit_version_action(client, version["budget_version_id"], "lock")

    update_locked = client.post(
        f"/api/erp/budget/versions/{locked['budget_version_id']}/commit",
        json=version_payload("FY2026-ORIG", budget_version_name="Nope"),
        headers={"X-Confirm-Generation": "true"},
    )
    archived = commit_version_action(client, version["budget_version_id"], "archive")
    update_archived = client.post(
        f"/api/erp/budget/versions/{archived['budget_version_id']}/commit",
        json=version_payload("FY2026-ORIG", budget_version_name="Nope"),
        headers={"X-Confirm-Generation": "true"},
    )

    assert update_locked.status_code == 422
    assert update_archived.status_code == 422


def test_budget_line_list_returns_empty_data(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.get("/api/erp/budget/lines")

    assert response.status_code == 200
    assert response.json() == {"budget_lines": [], "count": 0}
    assert read_erp_csv(budget_services["budget_service"].lines_path) == []


def test_budget_line_create_preview_does_not_mutate_data(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    create_version(client)

    response = client.post("/api/erp/budget/lines/preview", json=line_payload())

    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is True
    assert not budget_services["budget_service"].lines_path.exists()


def test_budget_line_create_commit_requires_confirmation(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    create_version(client)

    response = client.post("/api/erp/budget/lines/commit", json=line_payload())

    assert response.status_code == 409
    assert read_erp_csv(budget_services["budget_service"].lines_path) == []


def test_budget_line_create_commit_writes_csv_and_audit(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    create_version(client)

    line = create_line(client)
    version = budget_services["budget_service"].get_budget_version("FY2026-ORIG")

    rows = read_erp_csv(budget_services["budget_service"].lines_path)
    events = read_workflow_operations(budget_services["operations_path"])
    assert rows[0]["budget_line_id"] == line["budget_line_id"]
    assert rows[0]["account_code"] == "5000"
    assert version["line_count"] == "1"
    assert version["total_budget_amount"] == "100.00"
    assert events[-1]["workflow"] == "Budget Lines"


def test_budget_line_validations(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    create_version(client)

    cases = [
        line_payload(budget_version_code="MISSING"),
        line_payload(period_id="NO-PERIOD"),
        line_payload(period_id="PER-2027-01"),
        line_payload(account_code="NOPE"),
        line_payload(account_code="9000"),
        line_payload(account_code="8000"),
    ]
    for payload in cases:
        response = client.post(
            "/api/erp/budget/lines/commit",
            json=payload,
            headers={"X-Confirm-Generation": "true"},
        )
        assert response.status_code == 422


def test_budget_line_rejects_duplicate_and_non_draft_mutation(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    version = create_version(client)
    line = create_line(client)

    duplicate = client.post(
        "/api/erp/budget/lines/commit",
        json=line_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    commit_version_action(client, version["budget_version_id"], "submit")
    update_non_draft = client.post(
        f"/api/erp/budget/lines/{line['budget_line_id']}/commit",
        json=line_payload(budget_amount="125.00"),
        headers={"X-Confirm-Generation": "true"},
    )

    assert duplicate.status_code == 422
    assert update_non_draft.status_code == 422


def test_budget_vs_actual_empty_report_is_read_only(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    before_events = read_workflow_operations(budget_services["operations_path"])

    response = client.get("/api/erp/reports/budget-vs-actual")

    assert response.status_code == 200
    assert response.json()["rows"] == []
    assert response.json()["row_count"] == 0
    assert read_workflow_operations(budget_services["operations_path"]) == before_events
    assert not budget_services["budget_service"].versions_path.exists()


def test_budget_vs_actual_uses_posted_journals_only_and_calculates_variance(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: BudgetManagementService = budget_services["budget_service"]
    version = create_version(client)
    create_line(client, line_payload(account_code="5000", budget_amount="100.00"))
    create_line(client, line_payload(account_code="4000", budget_amount="150.00"))
    commit_version_action(client, version["budget_version_id"], "submit")
    commit_version_action(client, version["budget_version_id"], "approve")
    commit_version_action(client, version["budget_version_id"], "activate")
    seed_journals(service)
    before_events = read_workflow_operations(budget_services["operations_path"])

    response = client.get(
        "/api/erp/reports/budget-vs-actual",
        params={"fiscal_year": "2026", "period_id": "PER-2026-01", "department": "FIN", "project": "ERP"},
    )

    assert response.status_code == 200
    payload = response.json()
    rows = {row["account_code"]: row for row in payload["rows"]}
    assert rows["5000"]["budget_amount"] == "100.00"
    assert rows["5000"]["actual_amount"] == "120.00"
    assert rows["5000"]["variance_amount"] == "20.00"
    assert rows["5000"]["variance_percent"] == "20.00"
    assert rows["5000"]["variance_status"] == "Unfavorable"
    assert rows["4000"]["actual_amount"] == "200.00"
    assert payload["total_budget_amount"] == "250.00"
    assert payload["total_actual_amount"] == "320.00"
    assert read_workflow_operations(budget_services["operations_path"]) == before_events


def test_budget_vs_actual_filters_and_zero_budget_actual_rows(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: BudgetManagementService = budget_services["budget_service"]
    version = create_version(client)
    create_line(client, line_payload(account_code="5000", budget_amount="100.00", department="FIN", project="ERP"))
    commit_version_action(client, version["budget_version_id"], "submit")
    commit_version_action(client, version["budget_version_id"], "approve")
    commit_version_action(client, version["budget_version_id"], "activate")
    seed_journals(service)

    filtered = client.get(
        "/api/erp/reports/budget-vs-actual",
        params={"account_code": "5000", "department": "FIN", "project": "ERP", "variance_threshold_percent": "10"},
    )
    zero_budget = client.get(
        "/api/erp/reports/budget-vs-actual",
        params={"account_code": "4000", "department": "FIN", "project": "ERP", "include_zero_budget": "true"},
    )

    assert filtered.status_code == 200
    assert filtered.json()["row_count"] == 1
    assert filtered.json()["rows"][0]["account_code"] == "5000"
    assert zero_budget.status_code == 200
    assert zero_budget.json()["rows"][0]["budget_amount"] == "0.00"
    assert zero_budget.json()["rows"][0]["actual_amount"] == "200.00"


def test_budget_rbac_controller_and_auditor_behavior(budget_services: dict[str, Any]) -> None:
    client = TestClient(app)
    accountant_create = client.post(
        "/api/erp/budget/versions/commit",
        json=version_payload(),
        headers={"X-Confirm-Generation": "true", **role_headers("Accountant")},
    )
    assert accountant_create.status_code == 200
    version = accountant_create.json()["result_summary"]["budget_version"]

    auditor_commit = client.post(
        f"/api/erp/budget/versions/{version['budget_version_id']}/submit/commit",
        json={"actor": "auditor@example.com"},
        headers={"X-Confirm-Generation": "true", **role_headers("Auditor")},
    )
    assert auditor_commit.status_code == 403

    controller_submit = client.post(
        f"/api/erp/budget/versions/{version['budget_version_id']}/submit/commit",
        json={"actor": "controller@example.com"},
        headers={"X-Confirm-Generation": "true", **role_headers("Controller")},
    )
    controller_approve = client.post(
        f"/api/erp/budget/versions/{version['budget_version_id']}/approve/commit",
        json={"actor": "controller@example.com"},
        headers={"X-Confirm-Generation": "true", **role_headers("Controller")},
    )

    report = client.get("/api/erp/reports/budget-vs-actual", headers=role_headers("Auditor"))
    unauthorized = client.post(
        "/api/erp/budget/versions/commit",
        json=version_payload("FY2026-NOPE"),
        headers={"X-Confirm-Generation": "true", **role_headers("Unknown Role")},
    )

    assert controller_submit.status_code == 200
    assert controller_approve.status_code == 200
    assert report.status_code == 200
    assert unauthorized.status_code == 403


def test_analytics_taxonomy_includes_budget_workflows() -> None:
    taxonomy_path = Path("data/erp/analytics_event_taxonomy.json")
    payload = taxonomy_path.read_text(encoding="utf-8")

    assert "Planning & Analytics" in payload
    assert "Budget Versions" in payload
    assert "Budget Lines" in payload
    assert "Budget vs Actual" in payload
