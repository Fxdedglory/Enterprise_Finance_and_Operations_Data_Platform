from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_budget_management import (
    BUDGET_LINE_FIELDS,
    BUDGET_VERSION_FIELDS,
    BudgetManagementService,
)
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS, ChartOfAccountsService
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS, FiscalPeriodsService
from app.backend.erp_forecast_management import ForecastManagementService
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS, JOURNAL_ENTRY_LINE_FIELDS
from app.backend.erp_workflow import (
    read_erp_csv,
    read_workflow_operations,
    write_erp_csv,
    write_erp_json,
)
from app.backend.main import app


@pytest.fixture
def forecast_services(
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
    forecast_service = ForecastManagementService(
        versions_path=data_root / "forecast_versions.csv",
        lines_path=data_root / "forecast_lines.csv",
        assumptions_path=data_root / "forecast_assumptions.csv",
        journal_entries_path=data_root / "journal_entries.csv",
        journal_lines_path=data_root / "journal_entry_lines.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        budget_management_service=budget_service,
        workflow_operations_path=workflow_operations_path,
    )
    seed_chart_accounts(accounts_service)
    seed_fiscal_periods(fiscal_periods_service)
    write_erp_json(workflow_operations_path, [])
    monkeypatch.setattr(backend_main, "budget_management_service", budget_service)
    monkeypatch.setattr(backend_main, "forecast_management_service", forecast_service)
    yield {
        "budget_service": budget_service,
        "forecast_service": forecast_service,
        "accounts_service": accounts_service,
        "periods_service": fiscal_periods_service,
        "operations_path": workflow_operations_path,
    }


def role_headers(role: str, user: str = "forecast.user@example.com") -> dict[str, str]:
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
        "is_posting_account": is_posting,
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


def version_payload(code: str = "FCST-2026-BASE", **overrides: Any) -> dict[str, Any]:
    payload = {
        "forecast_version_code": code,
        "forecast_version_name": "FY2026 Base Forecast",
        "fiscal_year": "2026",
        "scenario": "Base Forecast",
        "forecast_cycle": "Q1",
        "baseline_budget_version_code": "",
        "currency": "USD",
        "description": "Controlled forecast",
        "actor": "forecast.manager@example.com",
    }
    payload.update(overrides)
    return payload


def line_payload(**overrides: Any) -> dict[str, Any]:
    payload = {
        "forecast_version_code": "FCST-2026-BASE",
        "period_id": "PER-2026-01",
        "account_code": "5000",
        "department": "FIN",
        "project": "ERP",
        "forecast_amount": "110.00",
        "currency": "USD",
        "driver_name": "",
        "driver_value": "",
        "driver_rate": "",
        "assumption_id": "",
        "memo": "Expense forecast",
        "actor": "forecast.manager@example.com",
    }
    payload.update(overrides)
    return payload


def assumption_payload(**overrides: Any) -> dict[str, Any]:
    payload = {
        "forecast_version_code": "FCST-2026-BASE",
        "assumption_code": "RUN-RATE",
        "assumption_name": "Run rate",
        "assumption_type": "Driver",
        "assumption_value": "10.00",
        "assumption_unit": "months",
        "status": "Active",
        "memo": "Current run-rate assumption",
        "actor": "forecast.manager@example.com",
    }
    payload.update(overrides)
    return payload


def create_version(client: TestClient, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    response = client.post(
        "/api/erp/forecast/versions/commit",
        json=payload or version_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()["result_summary"]["forecast_version"]


def create_line(client: TestClient, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    response = client.post(
        "/api/erp/forecast/lines/commit",
        json=payload or line_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()["result_summary"]["forecast_line"]


def create_assumption(client: TestClient, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    response = client.post(
        "/api/erp/forecast/assumptions/commit",
        json=payload or assumption_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()["result_summary"]["forecast_assumption"]


def commit_version_action(
    client: TestClient,
    forecast_version_id: str,
    action: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    response = client.post(
        f"/api/erp/forecast/versions/{forecast_version_id}/{action}/commit",
        json=payload or {"actor": "controller@example.com", "rejection_reason": "Needs revision"},
        headers={"X-Confirm-Generation": "true", **role_headers("Controller")},
    )
    assert response.status_code == 200, response.text
    return response.json()["result_summary"]["forecast_version"]


def seed_budget(service: BudgetManagementService) -> None:
    write_erp_csv(
        service.versions_path,
        [budget_version()],
        BUDGET_VERSION_FIELDS,
    )
    write_erp_csv(
        service.lines_path,
        [
            budget_line("BUDGET-LINE-5000", "5000", "Operating Expense", "Expense", "100.00"),
            budget_line("BUDGET-LINE-4000", "4000", "Product Revenue", "Revenue", "150.00"),
        ],
        BUDGET_LINE_FIELDS,
    )


def budget_version() -> dict[str, Any]:
    return {
        "budget_version_id": "BUDGET-FY2026-ORIG",
        "budget_version_code": "FY2026-ORIG",
        "budget_version_name": "FY2026 Original Budget",
        "fiscal_year": "2026",
        "scenario": "Original Budget",
        "status": "Active",
        "approval_status": "Approved",
        "currency": "USD",
        "description": "Seed active budget",
        "total_budget_amount": "250.00",
        "line_count": "2",
        "submitted_at": "2026-01-01T00:00:00Z",
        "submitted_by": "seed",
        "approved_at": "2026-01-01T00:00:00Z",
        "approved_by": "seed",
        "rejected_at": "",
        "rejected_by": "",
        "rejection_reason": "",
        "activated_at": "2026-01-01T00:00:00Z",
        "activated_by": "seed",
        "locked_at": "",
        "locked_by": "",
        "archived_at": "",
        "archived_by": "",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def budget_line(
    line_id: str,
    account_code: str,
    account_name: str,
    account_type: str,
    amount: str,
) -> dict[str, Any]:
    return {
        "budget_line_id": line_id,
        "budget_version_id": "BUDGET-FY2026-ORIG",
        "budget_version_code": "FY2026-ORIG",
        "fiscal_year": "2026",
        "period_id": "PER-2026-01",
        "period_number": "1",
        "account_code": account_code,
        "account_name": account_name,
        "account_type": account_type,
        "department": "FIN",
        "project": "ERP",
        "budget_amount": amount,
        "currency": "USD",
        "line_status": "Active",
        "memo": "seed",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def seed_journals(service: ForecastManagementService) -> None:
    write_erp_csv(
        service.journal_entries_path,
        [
            journal("JE-POSTED", "JRN-POSTED", "Posted", "PER-2026-01", "2026-01-20"),
            journal("JE-DRAFT", "JRN-DRAFT", "Draft", "PER-2026-01", "2026-01-21"),
            journal("JE-APPROVED", "JRN-APPROVED", "Approved", "PER-2026-01", "2026-01-22"),
            journal("JE-REJECTED", "JRN-REJECTED", "Rejected", "PER-2026-01", "2026-01-23"),
            journal("JE-VOIDED", "JRN-VOIDED", "Voided", "PER-2026-01", "2026-01-24"),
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
            journal_line("JL-5", "JE-REJECTED", "5000", "FIN", "ERP", "777.00", "0.00"),
            journal_line("JL-6", "JE-VOIDED", "5000", "FIN", "ERP", "666.00", "0.00"),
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


def test_forecast_version_list_returns_empty_data(forecast_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.get("/api/erp/forecast/versions")

    assert response.status_code == 200
    assert response.json() == {"forecast_versions": [], "count": 0}
    assert read_erp_csv(forecast_services["forecast_service"].versions_path) == []


def test_forecast_version_create_preview_does_not_mutate_data(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/forecast/versions/preview", json=version_payload())

    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is True
    assert not forecast_services["forecast_service"].versions_path.exists()
    assert read_workflow_operations(forecast_services["operations_path"]) == []


def test_forecast_version_create_commit_requires_confirmation(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/forecast/versions/commit", json=version_payload())

    assert response.status_code == 409
    assert read_erp_csv(forecast_services["forecast_service"].versions_path) == []


def test_forecast_version_create_commit_writes_csv_and_audit(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    version = create_version(client)

    rows = read_erp_csv(forecast_services["forecast_service"].versions_path)
    events = read_workflow_operations(forecast_services["operations_path"])
    assert rows[0]["forecast_version_id"] == version["forecast_version_id"]
    assert rows[0]["forecast_version_code"] == "FCST-2026-BASE"
    assert rows[0]["status"] == "Draft"
    assert events[-1]["workflow"] == "Forecast Versions"
    assert events[-1]["record_type"] == "forecast_version"
    assert events[-1]["role"] == "System Admin"


def test_forecast_version_create_rejects_duplicate_bad_currency_and_bad_baseline(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    create_version(client)

    duplicate = client.post(
        "/api/erp/forecast/versions/commit",
        json=version_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    bad_currency = client.post(
        "/api/erp/forecast/versions/commit",
        json=version_payload("FCST-BAD-CURRENCY", currency="US"),
        headers={"X-Confirm-Generation": "true"},
    )
    normalized = client.post(
        "/api/erp/forecast/versions/commit",
        json=version_payload("FCST-LOWER-CURRENCY", currency="usd"),
        headers={"X-Confirm-Generation": "true"},
    )
    bad_baseline = client.post(
        "/api/erp/forecast/versions/commit",
        json=version_payload("FCST-BAD-BASELINE", baseline_budget_version_code="MISSING"),
        headers={"X-Confirm-Generation": "true"},
    )

    assert duplicate.status_code == 422
    assert bad_currency.status_code == 422
    assert normalized.status_code == 200
    assert normalized.json()["result_summary"]["forecast_version"]["currency"] == "USD"
    assert bad_baseline.status_code == 422


def test_forecast_version_actions_active_uniqueness_and_immutability(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    first = create_version(client)

    submitted = commit_version_action(client, first["forecast_version_id"], "submit")
    approved = commit_version_action(client, first["forecast_version_id"], "approve")
    active = commit_version_action(client, first["forecast_version_id"], "activate")
    locked = commit_version_action(client, first["forecast_version_id"], "lock")
    archived = commit_version_action(client, first["forecast_version_id"], "archive")

    assert submitted["status"] == "Pending Approval"
    assert approved["status"] == "Approved"
    assert active["status"] == "Active"
    assert locked["status"] == "Locked"
    assert archived["status"] == "Archived"
    assert read_workflow_operations(forecast_services["operations_path"])[-1]["status_after"] == "Archived"

    active_other = create_version(client, version_payload("FCST-2026-ACTIVE"))
    commit_version_action(client, active_other["forecast_version_id"], "submit")
    commit_version_action(client, active_other["forecast_version_id"], "approve")
    commit_version_action(client, active_other["forecast_version_id"], "activate")
    conflict = create_version(client, version_payload("FCST-2026-CONFLICT"))
    commit_version_action(client, conflict["forecast_version_id"], "submit")
    commit_version_action(client, conflict["forecast_version_id"], "approve")

    conflict_response = client.post(
        f"/api/erp/forecast/versions/{conflict['forecast_version_id']}/activate/commit",
        json={"actor": "controller@example.com"},
        headers={"X-Confirm-Generation": "true", **role_headers("Controller")},
    )
    update_archived = client.post(
        f"/api/erp/forecast/versions/{archived['forecast_version_id']}/commit",
        json=version_payload("FCST-2026-BASE", forecast_version_name="Nope"),
        headers={"X-Confirm-Generation": "true"},
    )

    assert conflict_response.status_code == 422
    assert conflict_response.json()["detail"]["validation"]["errors"][0]["code"] == "active_forecast_exists"
    assert update_archived.status_code == 422


def test_forecast_line_list_returns_empty_data(forecast_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.get("/api/erp/forecast/lines")

    assert response.status_code == 200
    assert response.json() == {"forecast_lines": [], "count": 0}
    assert read_erp_csv(forecast_services["forecast_service"].lines_path) == []


def test_forecast_line_create_preview_does_not_mutate_data(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    create_version(client)

    response = client.post("/api/erp/forecast/lines/preview", json=line_payload())

    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is True
    assert not forecast_services["forecast_service"].lines_path.exists()


def test_forecast_line_create_commit_requires_confirmation(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    create_version(client)

    response = client.post("/api/erp/forecast/lines/commit", json=line_payload())

    assert response.status_code == 409
    assert read_erp_csv(forecast_services["forecast_service"].lines_path) == []


def test_forecast_line_create_commit_writes_csv_audit_and_driver_amount(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    create_version(client)

    line = create_line(client, line_payload(forecast_amount="0.00", driver_value="10", driver_rate="12.50"))
    version = forecast_services["forecast_service"].get_forecast_version("FCST-2026-BASE")

    rows = read_erp_csv(forecast_services["forecast_service"].lines_path)
    events = read_workflow_operations(forecast_services["operations_path"])
    assert rows[0]["forecast_line_id"] == line["forecast_line_id"]
    assert rows[0]["forecast_amount"] == "125.00"
    assert version["line_count"] == "1"
    assert version["total_forecast_amount"] == "125.00"
    assert events[-1]["workflow"] == "Forecast Lines"


def test_forecast_line_validations(forecast_services: dict[str, Any]) -> None:
    client = TestClient(app)
    create_version(client)

    cases = [
        line_payload(forecast_version_code="MISSING"),
        line_payload(period_id="NO-PERIOD"),
        line_payload(period_id="PER-2027-01"),
        line_payload(account_code="NOPE"),
        line_payload(account_code="9000"),
        line_payload(account_code="8000"),
        line_payload(forecast_amount="13.00", driver_value="2", driver_rate="10"),
    ]
    for payload in cases:
        response = client.post(
            "/api/erp/forecast/lines/commit",
            json=payload,
            headers={"X-Confirm-Generation": "true"},
        )
        assert response.status_code == 422


def test_forecast_line_rejects_duplicate_and_non_draft_mutation(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    version = create_version(client)
    line = create_line(client)

    duplicate = client.post(
        "/api/erp/forecast/lines/commit",
        json=line_payload(),
        headers={"X-Confirm-Generation": "true"},
    )
    commit_version_action(client, version["forecast_version_id"], "submit")
    update_non_draft = client.post(
        f"/api/erp/forecast/lines/{line['forecast_line_id']}/commit",
        json=line_payload(forecast_amount="125.00"),
        headers={"X-Confirm-Generation": "true"},
    )

    assert duplicate.status_code == 422
    assert update_non_draft.status_code == 422


def test_forecast_assumption_workflow_and_validation(forecast_services: dict[str, Any]) -> None:
    client = TestClient(app)
    create_version(client)

    assumption = create_assumption(client)
    line = create_line(client, line_payload(assumption_id=assumption["forecast_assumption_id"]))
    update = client.post(
        f"/api/erp/forecast/assumptions/{assumption['forecast_assumption_id']}/commit",
        json=assumption_payload(assumption_value="12.00", status="Inactive"),
        headers={"X-Confirm-Generation": "true"},
    )
    inactive_line = client.post(
        "/api/erp/forecast/lines/commit",
        json=line_payload(period_id="PER-2026-02", assumption_id=assumption["forecast_assumption_id"]),
        headers={"X-Confirm-Generation": "true"},
    )

    assert line["assumption_id"] == assumption["forecast_assumption_id"]
    assert update.status_code == 200
    assert update.json()["result_summary"]["forecast_assumption"]["status"] == "Inactive"
    assert inactive_line.status_code == 422
    workflows = [event["workflow"] for event in read_workflow_operations(forecast_services["operations_path"])]
    assert "Forecast Lines" in workflows
    assert workflows[-1] == "Forecast Assumptions"


def test_forecast_vs_budget_actual_empty_report_is_read_only(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    before_events = read_workflow_operations(forecast_services["operations_path"])

    response = client.get("/api/erp/reports/forecast-vs-budget-actual")

    assert response.status_code == 200
    assert response.json()["rows"] == []
    assert response.json()["row_count"] == 0
    assert read_workflow_operations(forecast_services["operations_path"]) == before_events
    assert not forecast_services["forecast_service"].versions_path.exists()
    assert not forecast_services["budget_service"].versions_path.exists()


def test_forecast_vs_budget_actual_uses_posted_journals_only_and_calculates_variance(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    forecast_service: ForecastManagementService = forecast_services["forecast_service"]
    seed_budget(forecast_services["budget_service"])
    version = create_version(client, version_payload(baseline_budget_version_code="FY2026-ORIG"))
    create_line(client, line_payload(account_code="5000", forecast_amount="110.00"))
    create_line(client, line_payload(account_code="4000", forecast_amount="210.00"))
    commit_version_action(client, version["forecast_version_id"], "submit")
    commit_version_action(client, version["forecast_version_id"], "approve")
    commit_version_action(client, version["forecast_version_id"], "activate")
    seed_journals(forecast_service)
    before_events = read_workflow_operations(forecast_services["operations_path"])

    response = client.get(
        "/api/erp/reports/forecast-vs-budget-actual",
        params={"fiscal_year": "2026", "period_id": "PER-2026-01", "department": "FIN", "project": "ERP"},
    )

    assert response.status_code == 200
    payload = response.json()
    rows = {row["account_code"]: row for row in payload["rows"]}
    assert rows["5000"]["budget_amount"] == "100.00"
    assert rows["5000"]["forecast_amount"] == "110.00"
    assert rows["5000"]["actual_amount"] == "120.00"
    assert rows["5000"]["forecast_vs_budget_amount"] == "10.00"
    assert rows["5000"]["actual_vs_forecast_amount"] == "10.00"
    assert rows["5000"]["actual_vs_budget_amount"] == "20.00"
    assert rows["5000"]["variance_status"] == "Unfavorable"
    assert rows["4000"]["budget_amount"] == "150.00"
    assert rows["4000"]["forecast_amount"] == "210.00"
    assert rows["4000"]["actual_amount"] == "200.00"
    assert payload["total_budget_amount"] == "250.00"
    assert payload["total_forecast_amount"] == "320.00"
    assert payload["total_actual_amount"] == "320.00"
    assert read_workflow_operations(forecast_services["operations_path"]) == before_events


def test_forecast_vs_budget_actual_filters_and_zero_rows(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_budget(forecast_services["budget_service"])
    version = create_version(client, version_payload(baseline_budget_version_code="FY2026-ORIG"))
    create_line(client, line_payload(account_code="5000", forecast_amount="110.00"))
    commit_version_action(client, version["forecast_version_id"], "submit")
    commit_version_action(client, version["forecast_version_id"], "approve")
    commit_version_action(client, version["forecast_version_id"], "activate")
    seed_journals(forecast_services["forecast_service"])

    filtered = client.get(
        "/api/erp/reports/forecast-vs-budget-actual",
        params={"account_code": "5000", "department": "FIN", "project": "ERP", "variance_threshold_percent": "5"},
    )
    zero_forecast = client.get(
        "/api/erp/reports/forecast-vs-budget-actual",
        params={
            "account_code": "4000",
            "department": "FIN",
            "project": "ERP",
            "include_zero_forecast": "true",
        },
    )

    assert filtered.status_code == 200
    assert filtered.json()["row_count"] == 1
    assert filtered.json()["rows"][0]["account_code"] == "5000"
    assert zero_forecast.status_code == 200
    assert zero_forecast.json()["rows"][0]["forecast_amount"] == "0.00"
    assert zero_forecast.json()["rows"][0]["budget_amount"] == "150.00"
    assert zero_forecast.json()["rows"][0]["actual_amount"] == "200.00"


def test_forecast_rbac_controller_auditor_and_unknown_role(
    forecast_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    accountant_create = client.post(
        "/api/erp/forecast/versions/commit",
        json=version_payload(),
        headers={"X-Confirm-Generation": "true", **role_headers("Accountant")},
    )
    assert accountant_create.status_code == 200
    version = accountant_create.json()["result_summary"]["forecast_version"]

    auditor_commit = client.post(
        f"/api/erp/forecast/versions/{version['forecast_version_id']}/submit/commit",
        json={"actor": "auditor@example.com"},
        headers={"X-Confirm-Generation": "true", **role_headers("Auditor")},
    )
    controller_submit = client.post(
        f"/api/erp/forecast/versions/{version['forecast_version_id']}/submit/commit",
        json={"actor": "controller@example.com"},
        headers={"X-Confirm-Generation": "true", **role_headers("Controller")},
    )
    controller_approve = client.post(
        f"/api/erp/forecast/versions/{version['forecast_version_id']}/approve/commit",
        json={"actor": "controller@example.com"},
        headers={"X-Confirm-Generation": "true", **role_headers("Controller")},
    )
    controller_activate = client.post(
        f"/api/erp/forecast/versions/{version['forecast_version_id']}/activate/commit",
        json={"actor": "controller@example.com"},
        headers={"X-Confirm-Generation": "true", **role_headers("Controller")},
    )
    controller_lock = client.post(
        f"/api/erp/forecast/versions/{version['forecast_version_id']}/lock/commit",
        json={"actor": "controller@example.com"},
        headers={"X-Confirm-Generation": "true", **role_headers("Controller")},
    )
    report = client.get("/api/erp/reports/forecast-vs-budget-actual", headers=role_headers("Auditor"))
    unauthorized = client.post(
        "/api/erp/forecast/versions/commit",
        json=version_payload("FCST-NOPE"),
        headers={"X-Confirm-Generation": "true", **role_headers("Unknown Role")},
    )

    assert auditor_commit.status_code == 403
    assert controller_submit.status_code == 200
    assert controller_approve.status_code == 200
    assert controller_activate.status_code == 200
    assert controller_lock.status_code == 200
    assert report.status_code == 200
    assert unauthorized.status_code == 403


def test_analytics_taxonomy_includes_forecast_workflows() -> None:
    payload = Path("data/erp/analytics_event_taxonomy.json").read_text(encoding="utf-8")

    assert "Planning & Analytics" in payload
    assert "Forecast Versions" in payload
    assert "Forecast Lines" in payload
    assert "Forecast Assumptions" in payload
    assert "Forecast vs Budget/Actual" in payload
