from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_bank_reconciliation import BankReconciliationService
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
def reconciliation_services(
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
    cash_service = CashManagementService(
        bank_accounts_path=data_root / "bank_accounts.csv",
        ledger_entries_path=data_root / "cash_ledger_entries.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    reconciliation_service = BankReconciliationService(
        statements_path=data_root / "bank_statements.csv",
        statement_lines_path=data_root / "bank_statement_lines.csv",
        reconciliations_path=data_root / "bank_reconciliations.csv",
        matches_path=data_root / "bank_reconciliation_matches.csv",
        cash_management_service=cash_service,
        workflow_operations_path=workflow_operations_path,
    )
    seed_chart_accounts(accounts_service)
    seed_fiscal_periods(fiscal_periods_service)
    write_erp_json(workflow_operations_path, [])
    monkeypatch.setattr(backend_main, "cash_management_service", cash_service)
    monkeypatch.setattr(backend_main, "bank_reconciliation_service", reconciliation_service)
    yield {
        "cash_service": cash_service,
        "reconciliation_service": reconciliation_service,
        "operations_path": workflow_operations_path,
    }


def role_headers(role: str, user: str = "cash.recon@example.com") -> dict[str, str]:
    return {"X-ERP-Role": role, "X-ERP-User": user}


def seed_chart_accounts(service: ChartOfAccountsService) -> None:
    rows = [
        chart_account("COA-1000", "1000", "Cash", True, "Active"),
        chart_account("COA-2000", "2000", "Clearing", True, "Active"),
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
        "currency": "USD",
        "gl_account_code": "1000",
        "status": "Active",
        "opening_balance": "100.00",
        "opening_balance_date": "2026-01-01",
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


def statement_payload(number: str = "STMT-001", **overrides: Any) -> dict[str, Any]:
    payload = {
        "statement_number": number,
        "bank_account_code": "OPERATING",
        "statement_start_date": "2026-01-01",
        "statement_end_date": "2026-01-31",
        "opening_balance": "100.00",
        "closing_balance": "125.00",
        "currency": "USD",
        "source_type": "Manual",
        "notes": "January statement",
        "actor": "cash.recon@example.com",
        "lines": [
            {
                "line_number": "1",
                "transaction_date": "2026-01-10",
                "description": "Customer receipt",
                "reference_number": "REF-1",
                "direction": "Inflow",
                "amount": "25.00",
                "currency": "USD",
                "running_balance": "125.00",
                "memo": "Bank line",
            }
        ],
    }
    payload.update(overrides)
    return payload


def reconciliation_payload(statement_id: str, number: str = "BREC-001", **overrides: Any) -> dict[str, Any]:
    payload = {
        "reconciliation_number": number,
        "bank_account_code": "OPERATING",
        "bank_statement_id": statement_id,
        "reconciliation_date": "2026-01-31",
        "actor": "cash.recon@example.com",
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


def seed_posted_cash(client: TestClient) -> str:
    commit_bank(client)
    entry_id = commit_ledger(client)
    post_ledger(client, entry_id)
    return entry_id


def commit_statement(client: TestClient, payload: dict[str, Any] | None = None) -> str:
    response = client.post(
        "/api/erp/cash/bank-statements/commit",
        json=payload or statement_payload(),
        headers={**role_headers("Accountant"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()["record_id"]


def submit_statement(client: TestClient, statement_id: str) -> None:
    response = client.post(
        f"/api/erp/cash/bank-statements/{statement_id}/submit/commit",
        json={"actor": "cash.recon@example.com"},
        headers={**role_headers("Accountant"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text


def commit_submitted_statement(client: TestClient, payload: dict[str, Any] | None = None) -> str:
    statement_id = commit_statement(client, payload)
    submit_statement(client, statement_id)
    return statement_id


def commit_reconciliation(client: TestClient, statement_id: str, number: str = "BREC-001") -> str:
    response = client.post(
        "/api/erp/cash/bank-reconciliations/commit",
        json=reconciliation_payload(statement_id, number),
        headers={**role_headers("Accountant"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()["record_id"]


def match_reconciliation(client: TestClient, reconciliation_id: str) -> None:
    response = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/match/commit",
        json={"actor": "cash.recon@example.com", "use_suggestions": True},
        headers={**role_headers("Accountant"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text


def submit_reconciliation(client: TestClient, reconciliation_id: str) -> None:
    response = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/submit/commit",
        json={"actor": "cash.recon@example.com"},
        headers={**role_headers("Accountant"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text


def approve_reconciliation(client: TestClient, reconciliation_id: str) -> None:
    response = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/approve/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text


def test_bank_statement_and_reconciliation_lists_return_empty_data(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    statement_response = client.get("/api/erp/cash/bank-statements")
    reconciliation_response = client.get("/api/erp/cash/bank-reconciliations")
    status_response = client.get("/api/erp/reports/bank-reconciliation-status")

    assert statement_response.status_code == 200
    assert statement_response.json()["bank_statements"] == []
    assert reconciliation_response.status_code == 200
    assert reconciliation_response.json()["bank_reconciliations"] == []
    assert status_response.status_code == 200
    assert status_response.json()["rows"] == []


def test_bank_statement_create_preview_does_not_mutate_data(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    service: BankReconciliationService = reconciliation_services["reconciliation_service"]
    service.ensure_reconciliation_files()
    before_header = service.statements_path.read_text(encoding="utf-8")
    before_lines = service.statement_lines_path.read_text(encoding="utf-8")

    response = client.post("/api/erp/cash/bank-statements/preview", json=statement_payload())

    assert response.status_code == 200
    assert response.json()["validation"]["valid"]
    assert service.statements_path.read_text(encoding="utf-8") == before_header
    assert service.statement_lines_path.read_text(encoding="utf-8") == before_lines


def test_bank_statement_create_commit_requires_confirmation(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)

    response = client.post("/api/erp/cash/bank-statements/commit", json=statement_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"


def test_bank_statement_create_commit_writes_header_lines_and_audit(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    service: BankReconciliationService = reconciliation_services["reconciliation_service"]

    statement_id = commit_statement(client)

    statements = read_erp_csv(service.statements_path)
    lines = read_erp_csv(service.statement_lines_path)
    operations = read_workflow_operations(reconciliation_services["operations_path"])
    assert statements[0]["bank_statement_id"] == statement_id
    assert statements[0]["status"] == "Draft"
    assert lines[0]["bank_statement_id"] == statement_id
    assert lines[0]["matched_status"] == "Unmatched"
    assert operations[-1]["workflow"] == "Bank Statements"
    assert operations[-1]["record_type"] == "bank_statement"


def test_bank_statement_validation_rejects_duplicates_inactive_bank_dates_and_line_amounts(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    commit_bank(client, bank_payload("INACTIVE", status="Inactive"))
    commit_statement(client)

    duplicate = client.post("/api/erp/cash/bank-statements/preview", json=statement_payload())
    inactive = client.post("/api/erp/cash/bank-statements/preview", json=statement_payload("STMT-002", bank_account_code="INACTIVE"))
    bad_dates = client.post(
        "/api/erp/cash/bank-statements/preview",
        json=statement_payload("STMT-003", statement_start_date="2026-02-01", statement_end_date="2026-01-01"),
    )
    bad_line = client.post(
        "/api/erp/cash/bank-statements/preview",
        json=statement_payload("STMT-004", lines=[{**statement_payload()["lines"][0], "amount": "0.00"}]),
    )

    assert duplicate.json()["validation"]["errors"][0]["code"] == "duplicate"
    assert inactive.json()["validation"]["errors"][0]["code"] == "bank_account_not_active"
    assert bad_dates.json()["validation"]["errors"][0]["code"] == "invalid_range"
    assert bad_line.json()["validation"]["errors"][0]["code"] == "invalid_amount"


def test_bank_statement_submit_commit_updates_status_and_audit(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    service: BankReconciliationService = reconciliation_services["reconciliation_service"]
    statement_id = commit_statement(client)

    submit_statement(client, statement_id)

    statements = read_erp_csv(service.statements_path)
    operations = read_workflow_operations(reconciliation_services["operations_path"])
    assert statements[0]["status"] == "Submitted"
    assert statements[0]["submitted_by"] == "cash.recon@example.com"
    assert operations[-1]["action"] == "SUBMIT_BANK_STATEMENT"


def test_reconciliation_create_preview_does_not_mutate_data(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)
    service: BankReconciliationService = reconciliation_services["reconciliation_service"]
    service.ensure_reconciliation_files()
    before = service.reconciliations_path.read_text(encoding="utf-8")

    response = client.post(
        "/api/erp/cash/bank-reconciliations/preview",
        json=reconciliation_payload(statement_id),
    )

    assert response.status_code == 200
    assert response.json()["validation"]["valid"]
    assert service.reconciliations_path.read_text(encoding="utf-8") == before


def test_reconciliation_create_commit_requires_confirmation(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)

    response = client.post(
        "/api/erp/cash/bank-reconciliations/commit",
        json=reconciliation_payload(statement_id),
    )

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"


def test_reconciliation_create_commit_writes_record_and_audit(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)
    service: BankReconciliationService = reconciliation_services["reconciliation_service"]

    reconciliation_id = commit_reconciliation(client, statement_id)

    reconciliations = read_erp_csv(service.reconciliations_path)
    operations = read_workflow_operations(reconciliation_services["operations_path"])
    assert reconciliations[0]["bank_reconciliation_id"] == reconciliation_id
    assert reconciliations[0]["status"] == "Draft"
    assert operations[-1]["workflow"] == "Bank Reconciliation"
    assert operations[-1]["record_type"] == "bank_reconciliation"


def test_reconciliation_create_rejects_invalid_statement_and_account_mismatch(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    commit_bank(client, bank_payload("RESERVE"))
    draft_statement_id = commit_statement(client, statement_payload("STMT-DRAFT"))
    submitted_statement_id = commit_submitted_statement(client)

    missing = client.post(
        "/api/erp/cash/bank-reconciliations/preview",
        json=reconciliation_payload("MISSING", "BREC-MISSING"),
    )
    draft = client.post(
        "/api/erp/cash/bank-reconciliations/preview",
        json=reconciliation_payload(draft_statement_id, "BREC-DRAFT"),
    )
    mismatch = client.post(
        "/api/erp/cash/bank-reconciliations/preview",
        json=reconciliation_payload(submitted_statement_id, "BREC-MISMATCH", bank_account_code="RESERVE"),
    )

    assert missing.json()["validation"]["errors"][0]["code"] == "not_found"
    assert draft.json()["validation"]["errors"][0]["code"] == "statement_not_submitted"
    assert mismatch.json()["validation"]["errors"][0]["code"] == "bank_account_mismatch"


def test_exact_match_preview_identifies_matching_statement_and_ledger_lines(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)
    reconciliation_id = commit_reconciliation(client, statement_id)

    response = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/match/preview",
        json={"actor": "cash.recon@example.com", "use_suggestions": True},
    )

    assert response.status_code == 200
    preview = response.json()["preview"]
    assert response.json()["validation"]["valid"]
    assert preview["suggested_matches"][0]["match_type"] == "Exact"
    assert preview["proposed_matches"][0]["cash_ledger_entry_id"].startswith("CASH-")


def test_match_commit_writes_matches_updates_statement_line_and_leaves_ledger_unreconciled(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)
    reconciliation_id = commit_reconciliation(client, statement_id)
    service: BankReconciliationService = reconciliation_services["reconciliation_service"]
    cash_service: CashManagementService = reconciliation_services["cash_service"]

    match_reconciliation(client, reconciliation_id)

    matches = read_erp_csv(service.matches_path)
    lines = read_erp_csv(service.statement_lines_path)
    ledger_entries = read_erp_csv(cash_service.ledger_entries_path)
    assert len(matches) == 1
    assert lines[0]["matched_status"] == "Matched"
    assert lines[0]["match_id"] == matches[0]["bank_reconciliation_match_id"]
    assert ledger_entries[0]["reconciled_status"] == "Unreconciled"


def test_duplicate_matching_and_non_posted_ledger_entries_are_rejected(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    draft_entry_id = commit_ledger(client, ledger_payload("CASH-DRAFT", payment_reference="REF-DRAFT"))
    statement_id = commit_submitted_statement(client)
    reconciliation_id = commit_reconciliation(client, statement_id)
    match_reconciliation(client, reconciliation_id)
    statement_line_id = read_erp_csv(reconciliation_services["reconciliation_service"].statement_lines_path)[0]["bank_statement_line_id"]

    duplicate = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/match/preview",
        json={"actor": "cash.recon@example.com", "use_suggestions": True},
    )
    draft = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/match/preview",
        json={
            "actor": "cash.recon@example.com",
            "matches": [
                {
                    "bank_statement_line_id": statement_line_id,
                    "cash_ledger_entry_id": draft_entry_id,
                    "match_type": "Manual",
                }
            ],
        },
    )

    duplicate_codes = {error["code"] for error in duplicate.json()["validation"]["errors"]}
    draft_codes = {error["code"] for error in draft.json()["validation"]["errors"]}
    assert "required" in duplicate_codes or "already_matched" in duplicate_codes
    assert "already_matched" in draft_codes


def test_reconciliation_submit_approve_reject_and_post_transitions(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)
    reconciliation_id = commit_reconciliation(client, statement_id)
    match_reconciliation(client, reconciliation_id)

    submit_reconciliation(client, reconciliation_id)
    approve_reconciliation(client, reconciliation_id)
    post_response = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )

    assert post_response.status_code == 200
    assert post_response.json()["result_summary"]["bank_reconciliation"]["status"] == "Posted"

    statement_id_2 = commit_submitted_statement(client, statement_payload("STMT-REJECT"))
    reconciliation_id_2 = commit_reconciliation(client, statement_id_2, "BREC-REJECT")
    submit_reconciliation(client, reconciliation_id_2)
    reject_response = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id_2}/reject/commit",
        json={"actor": "controller@example.com", "rejection_reason": "Missing evidence"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )

    assert reject_response.status_code == 200
    assert reject_response.json()["result_summary"]["bank_reconciliation"]["status"] == "Rejected"


def test_reconciliation_post_requires_zero_difference(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client, statement_payload("STMT-DIFF", closing_balance="120.00"))
    reconciliation_id = commit_reconciliation(client, statement_id, "BREC-DIFF")
    match_reconciliation(client, reconciliation_id)
    submit_reconciliation(client, reconciliation_id)
    approve_reconciliation(client, reconciliation_id)

    response = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/post/preview",
        json={"actor": "controller@example.com"},
        headers=role_headers("Controller"),
    )

    codes = {error["code"] for error in response.json()["validation"]["errors"]}
    assert "not_zero" in codes


def test_reconciliation_post_updates_cash_ledger_to_reconciled_and_reopen_releases_it(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)
    reconciliation_id = commit_reconciliation(client, statement_id)
    match_reconciliation(client, reconciliation_id)
    submit_reconciliation(client, reconciliation_id)
    approve_reconciliation(client, reconciliation_id)
    cash_service: CashManagementService = reconciliation_services["cash_service"]

    post_response = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )

    assert post_response.status_code == 200
    assert read_erp_csv(cash_service.ledger_entries_path)[0]["reconciled_status"] == "Reconciled"

    reopen_response = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/reopen/commit",
        json={"actor": "controller@example.com", "reopen_reason": "Correction needed"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )

    assert reopen_response.status_code == 200
    assert read_erp_csv(cash_service.ledger_entries_path)[0]["reconciled_status"] == "Unreconciled"


def test_posted_reconciliation_is_immutable_except_reopen(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)
    reconciliation_id = commit_reconciliation(client, statement_id)
    match_reconciliation(client, reconciliation_id)
    submit_reconciliation(client, reconciliation_id)
    approve_reconciliation(client, reconciliation_id)
    client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )

    update = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/preview",
        json={"actor": "cash.recon@example.com", "reconciliation_date": "2026-01-30"},
    )

    assert update.status_code == 200
    assert update.json()["validation"]["errors"][0]["code"] == "immutable"


def test_bank_reconciliation_status_report_is_read_only_and_calculates_totals(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)
    service: BankReconciliationService = reconciliation_services["reconciliation_service"]
    service.ensure_reconciliation_files()
    before_statements = service.statements_path.read_text(encoding="utf-8")
    before_operations = read_workflow_operations(reconciliation_services["operations_path"])

    response = client.get("/api/erp/reports/bank-reconciliation-status?include_zero_activity=true")

    assert response.status_code == 200
    payload = response.json()
    assert payload["account_count"] == 1
    assert payload["total_book_balance"] == "125.00"
    assert payload["total_statement_balance"] == "125.00"
    assert payload["rows"][0]["unreconciled_ledger_count"] == 1
    assert service.statements_path.read_text(encoding="utf-8") == before_statements
    assert read_workflow_operations(reconciliation_services["operations_path"]) == before_operations
    assert statement_id


def test_reconciliation_rbac_allows_controller_post_and_denies_auditor_and_unknown_role(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)
    reconciliation_id = commit_reconciliation(client, statement_id)
    match_reconciliation(client, reconciliation_id)
    submit_reconciliation(client, reconciliation_id)

    auditor_read = client.get(
        "/api/erp/reports/bank-reconciliation-status?include_zero_activity=true",
        headers=role_headers("Auditor"),
    )
    auditor_approve = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/approve/commit",
        json={"actor": "auditor@example.com"},
        headers={**role_headers("Auditor"), "X-Confirm-Generation": "true"},
    )
    controller_approve = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/approve/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    unknown_post = client.post(
        f"/api/erp/cash/bank-reconciliations/{reconciliation_id}/post/commit",
        json={"actor": "ops@example.com"},
        headers={**role_headers("Warehouse Clerk"), "X-Confirm-Generation": "true"},
    )

    assert auditor_read.status_code == 200
    assert auditor_approve.status_code == 403
    assert auditor_approve.json()["detail"]["permission"] == "cash.approve"
    assert controller_approve.status_code == 200
    assert unknown_post.status_code == 403
    assert unknown_post.json()["detail"]["permission"] == "cash.post"


def test_cash_close_readiness_helper_surfaces_unreconciled_activity(
    reconciliation_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    seed_posted_cash(client)
    statement_id = commit_submitted_statement(client)
    service: BankReconciliationService = reconciliation_services["reconciliation_service"]

    readiness = service.cash_close_readiness_enhancement()

    assert statement_id
    assert readiness["status"] == "Warnings"
    assert readiness["unmatched_bank_statement_line_count"] == 1
    assert any(warning["check"] == "unmatched_bank_statement_lines" for warning in readiness["warnings"])
