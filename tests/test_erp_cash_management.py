from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_cash_management import CashManagementService
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS, ChartOfAccountsService
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS, FiscalPeriodsService
from app.backend.erp_workflow import (
    read_erp_csv,
    read_workflow_operations,
    write_erp_csv,
    write_erp_json,
)
from app.backend.main import app


@pytest.fixture
def cash_services(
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
    service = CashManagementService(
        bank_accounts_path=data_root / "bank_accounts.csv",
        ledger_entries_path=data_root / "cash_ledger_entries.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    seed_chart_accounts(accounts_service)
    seed_fiscal_periods(fiscal_periods_service)
    write_erp_json(workflow_operations_path, [])
    monkeypatch.setattr(backend_main, "cash_management_service", service)
    yield {
        "service": service,
        "accounts_service": accounts_service,
        "fiscal_periods_service": fiscal_periods_service,
        "operations_path": workflow_operations_path,
    }


def role_headers(role: str, user: str = "cash@example.com") -> dict[str, str]:
    return {"X-ERP-Role": role, "X-ERP-User": user}


def seed_chart_accounts(service: ChartOfAccountsService) -> None:
    rows = [
        chart_account("COA-1000", "1000", "Cash", True, "Active"),
        chart_account("COA-2000", "2000", "Clearing", True, "Active"),
        chart_account("COA-9999", "9999", "Summary Cash", False, "Active"),
        chart_account("COA-3000", "3000", "Retired Cash", True, "Retired"),
    ]
    write_erp_csv(service.accounts_path, rows, CHART_OF_ACCOUNTS_FIELDS)


def chart_account(
    account_id: str,
    account_code: str,
    account_name: str,
    is_posting: bool,
    status: str,
) -> dict[str, Any]:
    return {
        "account_id": account_id,
        "account_code": account_code,
        "account_name": account_name,
        "account_type": "Asset",
        "normal_balance": "Debit",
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
    rows = [
        fiscal_period("PER-2026-01", "1", "2026-01-01", "2026-01-31", "Open"),
        fiscal_period("PER-2026-02", "2", "2026-02-01", "2026-02-28", "Closed"),
    ]
    write_erp_csv(service.periods_path, rows, FISCAL_PERIOD_FIELDS)


def fiscal_period(
    period_id: str,
    period_number: str,
    start_date: str,
    end_date: str,
    status: str,
) -> dict[str, Any]:
    return {
        "period_id": period_id,
        "fiscal_year": "2026",
        "period_number": period_number,
        "period_name": f"Period {period_number}",
        "start_date": start_date,
        "end_date": end_date,
        "status": status,
        "is_adjustment_period": "false",
        "closed_at": "2026-03-01T00:00:00Z" if status == "Closed" else "",
        "closed_by": "controller@example.com" if status == "Closed" else "",
        "reopened_at": "",
        "reopened_by": "",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def bank_payload(code: str = "OPERATING", **overrides: Any) -> dict[str, Any]:
    payload = {
        "bank_account_code": code,
        "bank_account_name": "Operating Cash",
        "bank_name": "Contoso Bank",
        "account_type": "Checking",
        "currency": "usd",
        "gl_account_code": "1000",
        "status": "Active",
        "opening_balance": "100.00",
        "opening_balance_date": "2026-01-01",
        "masked_account_number": "****1234",
        "routing_reference": "ROUTE-1",
        "notes": "Primary account",
        "actor": "cash.manager@example.com",
    }
    payload.update(overrides)
    return payload


def ledger_payload(number: str = "CASH-001", **overrides: Any) -> dict[str, Any]:
    payload = {
        "cash_entry_number": number,
        "bank_account_code": "OPERATING",
        "transaction_date": "2026-01-10",
        "posting_date": "2026-01-10",
        "period_id": "PER-2026-01",
        "transaction_type": "Receipt",
        "direction": "Inflow",
        "source_module": "AR",
        "source_document_type": "Manual Receipt",
        "source_document_id": "DOC-1",
        "payment_method": "ACH",
        "payment_reference": "REF-1",
        "currency": "USD",
        "amount": "25.00",
        "debit_account_code": "1000",
        "credit_account_code": "2000",
        "memo": "Receipt",
        "actor": "cash.manager@example.com",
    }
    payload.update(overrides)
    return payload


def commit_bank(client: TestClient, payload: dict[str, Any] | None = None, role: str = "Controller") -> str:
    response = client.post(
        "/api/erp/cash/bank-accounts/commit",
        json=payload or bank_payload(),
        headers={**role_headers(role), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()["record_id"]


def commit_ledger(client: TestClient, payload: dict[str, Any] | None = None, role: str = "Accountant") -> str:
    response = client.post(
        "/api/erp/cash/ledger-entries/commit",
        json=payload or ledger_payload(),
        headers={**role_headers(role), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()["record_id"]


def post_ledger(client: TestClient, entry_id: str, role: str = "Controller") -> None:
    response = client.post(
        f"/api/erp/cash/ledger-entries/{entry_id}/post/commit",
        json={"actor": "controller@example.com", "posting_date": "2026-01-10", "period_id": "PER-2026-01"},
        headers={**role_headers(role), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text


def test_bank_account_list_endpoint_returns_empty_data(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    response = client.get("/api/erp/cash/bank-accounts")

    assert response.status_code == 200
    assert response.json()["bank_accounts"] == []


def test_bank_account_create_preview_does_not_mutate_data(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: CashManagementService = cash_services["service"]
    service.ensure_cash_files()
    before = service.bank_accounts_path.read_text(encoding="utf-8")

    response = client.post("/api/erp/cash/bank-accounts/preview", json=bank_payload())

    assert response.status_code == 200
    assert response.json()["validation"]["valid"]
    assert service.bank_accounts_path.read_text(encoding="utf-8") == before


def test_bank_account_create_commit_requires_confirmation(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/cash/bank-accounts/commit", json=bank_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"


def test_bank_account_create_commit_writes_record_and_audit_event(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: CashManagementService = cash_services["service"]

    bank_id = commit_bank(client)

    rows = read_erp_csv(service.bank_accounts_path)
    operations = read_workflow_operations(cash_services["operations_path"])
    assert rows[0]["bank_account_id"] == bank_id
    assert rows[0]["currency"] == "USD"
    assert operations[0]["domain"] == "Cash Management"
    assert operations[0]["workflow"] == "Bank Accounts"
    assert operations[0]["record_type"] == "bank_account"


def test_bank_account_validation_rejects_duplicates_invalid_currency_and_bad_gl(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_bank(client)

    duplicate = client.post("/api/erp/cash/bank-accounts/preview", json=bank_payload())
    invalid_currency = client.post(
        "/api/erp/cash/bank-accounts/preview",
        json=bank_payload("BADCUR", currency="US"),
    )
    invalid_gl = client.post(
        "/api/erp/cash/bank-accounts/preview",
        json=bank_payload("BADGL", gl_account_code="NOPE"),
    )
    nonposting_gl = client.post(
        "/api/erp/cash/bank-accounts/preview",
        json=bank_payload("NONPOST", gl_account_code="9999"),
    )

    assert {error["code"] for error in duplicate.json()["validation"]["errors"]} >= {"duplicate"}
    assert {error["code"] for error in invalid_currency.json()["validation"]["errors"]} >= {"invalid_currency"}
    assert {error["code"] for error in invalid_gl.json()["validation"]["errors"]} >= {"not_found"}
    assert {error["code"] for error in nonposting_gl.json()["validation"]["errors"]} >= {"not_active_posting_account"}


def test_closed_bank_account_cannot_be_used_for_posting(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    bank_id = commit_bank(client)
    close_response = client.post(
        f"/api/erp/cash/bank-accounts/{bank_id}/status/commit",
        json={"status": "Closed", "actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert close_response.status_code == 200
    entry_id = commit_ledger(client)

    post_response = client.post(
        f"/api/erp/cash/ledger-entries/{entry_id}/post/preview",
        json={"actor": "controller@example.com", "posting_date": "2026-01-10", "period_id": "PER-2026-01"},
    )

    assert post_response.status_code == 200
    assert {error["code"] for error in post_response.json()["validation"]["errors"]} >= {"bank_account_not_active"}


def test_cash_ledger_list_endpoint_returns_empty_data(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    response = client.get("/api/erp/cash/ledger-entries")

    assert response.status_code == 200
    assert response.json()["cash_ledger_entries"] == []


def test_cash_ledger_create_preview_does_not_mutate_data(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: CashManagementService = cash_services["service"]
    commit_bank(client)
    service.ensure_cash_files()
    before = service.ledger_entries_path.read_text(encoding="utf-8")

    response = client.post("/api/erp/cash/ledger-entries/preview", json=ledger_payload())

    assert response.status_code == 200
    assert response.json()["validation"]["valid"]
    assert service.ledger_entries_path.read_text(encoding="utf-8") == before


def test_cash_ledger_create_commit_requires_confirmation(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_bank(client)

    response = client.post("/api/erp/cash/ledger-entries/commit", json=ledger_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"


def test_cash_ledger_create_commit_writes_record_and_audit_event(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: CashManagementService = cash_services["service"]
    commit_bank(client)

    entry_id = commit_ledger(client)

    rows = read_erp_csv(service.ledger_entries_path)
    operations = read_workflow_operations(cash_services["operations_path"])
    assert rows[0]["cash_ledger_entry_id"] == entry_id
    assert rows[0]["status"] == "Draft"
    assert operations[-1]["workflow"] == "Cash Ledger"
    assert operations[-1]["record_type"] == "cash_ledger_entry"


def test_cash_ledger_duplicate_entry_number_is_rejected(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_bank(client)
    commit_ledger(client)

    response = client.post("/api/erp/cash/ledger-entries/preview", json=ledger_payload())

    assert response.status_code == 200
    assert {error["code"] for error in response.json()["validation"]["errors"]} >= {"duplicate"}


def test_cash_ledger_posting_requires_open_period_and_closed_period_rejects(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_bank(client)
    entry_id = commit_ledger(client)

    missing_period = client.post(
        f"/api/erp/cash/ledger-entries/{entry_id}/post/preview",
        json={"actor": "controller@example.com", "posting_date": "2026-01-10", "period_id": ""},
    )
    closed_period = client.post(
        f"/api/erp/cash/ledger-entries/{entry_id}/post/preview",
        json={"actor": "controller@example.com", "posting_date": "2026-02-10", "period_id": "PER-2026-02"},
    )

    assert {error["code"] for error in missing_period.json()["validation"]["errors"]} >= {"required"}
    assert {error["code"] for error in closed_period.json()["validation"]["errors"]} >= {"posting_period_not_open"}


def test_receipt_disbursement_draft_and_voided_entries_affect_cash_position_correctly(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_bank(client)
    receipt_id = commit_ledger(client, ledger_payload("CASH-REC", amount="25.00", direction="Inflow", transaction_type="Receipt"))
    draft_id = commit_ledger(client, ledger_payload("CASH-DRAFT", amount="99.00", direction="Inflow", transaction_type="Receipt"))
    disbursement_id = commit_ledger(
        client,
        ledger_payload("CASH-DISB", amount="40.00", direction="Outflow", transaction_type="Disbursement"),
    )
    post_ledger(client, receipt_id)
    post_ledger(client, disbursement_id)

    report = client.get("/api/erp/reports/cash-position?include_zero_balance=true").json()

    assert draft_id
    assert report["total_cash_balance"] == "85.00"
    assert report["rows"][0]["inflow_amount"] == "25.00"
    assert report["rows"][0]["outflow_amount"] == "40.00"

    void_response = client.post(
        f"/api/erp/cash/ledger-entries/{receipt_id}/void/commit",
        json={"actor": "controller@example.com", "void_reason": "Duplicate receipt"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert void_response.status_code == 200
    after_void = client.get("/api/erp/reports/cash-position?include_zero_balance=true").json()
    assert after_void["total_cash_balance"] == "60.00"


def test_posted_cash_ledger_entry_cannot_be_posted_again(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_bank(client)
    entry_id = commit_ledger(client)
    post_ledger(client, entry_id)

    response = client.post(
        f"/api/erp/cash/ledger-entries/{entry_id}/post/preview",
        json={"actor": "controller@example.com", "posting_date": "2026-01-10", "period_id": "PER-2026-01"},
    )

    assert response.status_code == 200
    assert {error["code"] for error in response.json()["validation"]["errors"]} >= {"immutable"}


def test_cash_position_report_empty_and_read_only(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: CashManagementService = cash_services["service"]
    service.ensure_cash_files()
    before_bank = service.bank_accounts_path.read_text(encoding="utf-8")
    before_ledger = service.ledger_entries_path.read_text(encoding="utf-8")
    before_operations = read_workflow_operations(cash_services["operations_path"])

    response = client.get("/api/erp/reports/cash-position")

    assert response.status_code == 200
    assert response.json()["account_count"] == 0
    assert service.bank_accounts_path.read_text(encoding="utf-8") == before_bank
    assert service.ledger_entries_path.read_text(encoding="utf-8") == before_ledger
    assert read_workflow_operations(cash_services["operations_path"]) == before_operations


def test_cash_management_helpers_return_expected_surfaces(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    service: CashManagementService = cash_services["service"]
    commit_bank(client)
    inactive_id = commit_bank(client, bank_payload("SAVINGS", status="Draft", opening_balance="0.00", opening_balance_date=""))
    client.post(
        f"/api/erp/cash/bank-accounts/{inactive_id}/status/commit",
        json={"status": "Inactive", "actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    receipt_id = commit_ledger(client)
    post_ledger(client, receipt_id)

    active_accounts = service.active_bank_accounts()
    balances = service.cash_balance_by_bank_account()
    readiness = service.cash_close_readiness()

    assert [account["bank_account_code"] for account in active_accounts] == ["OPERATING"]
    assert balances[0]["cash_balance"] == "125.00"
    assert readiness["status"] == "Warnings"
    assert readiness["unreconciled_activity_count"] == 1


def test_cash_management_rbac_allows_auditor_read_controller_post_and_denies_unauthorized(
    cash_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_bank(client)
    entry_id = commit_ledger(client)

    read_response = client.get("/api/erp/reports/cash-position", headers=role_headers("Auditor"))
    auditor_commit = client.post(
        "/api/erp/cash/ledger-entries/commit",
        json=ledger_payload("CASH-AUD"),
        headers={**role_headers("Auditor"), "X-Confirm-Generation": "true"},
    )
    unauthorized_post = client.post(
        f"/api/erp/cash/ledger-entries/{entry_id}/post/commit",
        json={"actor": "ap@example.com", "posting_date": "2026-01-10", "period_id": "PER-2026-01"},
        headers={**role_headers("AP Specialist"), "X-Confirm-Generation": "true"},
    )
    controller_post = client.post(
        f"/api/erp/cash/ledger-entries/{entry_id}/post/commit",
        json={"actor": "controller@example.com", "posting_date": "2026-01-10", "period_id": "PER-2026-01"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )

    assert read_response.status_code == 200
    assert auditor_commit.status_code == 403
    assert auditor_commit.json()["detail"]["permission"] == "cash.workflow.commit"
    assert unauthorized_post.status_code == 403
    assert unauthorized_post.json()["detail"]["permission"] == "cash.post"
    assert controller_post.status_code == 200
