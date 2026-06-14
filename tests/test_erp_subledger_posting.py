from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_admin_config import AdminConfigService
from app.backend.erp_ap_invoices import AP_INVOICE_FIELDS, AP_INVOICE_LINE_FIELDS
from app.backend.erp_ar_invoices import AR_INVOICE_FIELDS, AR_INVOICE_LINE_FIELDS
from app.backend.erp_cash_management import CASH_LEDGER_ENTRY_FIELDS
from app.backend.erp_cash_receipts import CASH_RECEIPT_FIELDS
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS, ChartOfAccountsService
from app.backend.erp_depreciation import DEPRECIATION_SCHEDULE_FIELDS
from app.backend.erp_financial_close import FinancialCloseService
from app.backend.erp_financial_statements import FinancialStatementsService
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS, FiscalPeriodsService
from app.backend.erp_fixed_assets import FIXED_ASSET_FIELDS
from app.backend.erp_gl_reports import GLReportsService
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS, JOURNAL_ENTRY_LINE_FIELDS
from app.backend.erp_payment_runs import PAYMENT_RUN_FIELDS
from app.backend.erp_subledger_posting import SUBLEDGER_GL_LINK_FIELDS, SubledgerPostingService
from app.backend.erp_trial_balance import TrialBalanceService
from app.backend.erp_workflow import (
    read_erp_csv,
    read_workflow_operations,
    write_erp_csv,
    write_erp_json,
)
from app.backend.main import app


@pytest.fixture
def subledger_services(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[dict[str, Any]]:
    data_root = tmp_path / "data" / "erp"
    operations_path = tmp_path / "metadata" / "workflow_operations.json"
    accounts_service = ChartOfAccountsService(
        accounts_path=data_root / "chart_of_accounts.csv",
        workflow_operations_path=operations_path,
    )
    periods_service = FiscalPeriodsService(
        periods_path=data_root / "fiscal_periods.csv",
        workflow_operations_path=operations_path,
    )
    admin_service = AdminConfigService(
        data_root=data_root,
        accounts_path=accounts_service.accounts_path,
        workflow_operations_path=operations_path,
    )
    service = SubledgerPostingService(
        runs_path=data_root / "subledger_posting_runs.csv",
        run_lines_path=data_root / "subledger_posting_run_lines.csv",
        links_path=data_root / "subledger_gl_links.csv",
        exceptions_path=data_root / "subledger_posting_exceptions.csv",
        journal_entries_path=data_root / "journal_entries.csv",
        journal_lines_path=data_root / "journal_entry_lines.csv",
        ap_invoices_path=data_root / "ap_invoices.csv",
        ap_invoice_lines_path=data_root / "ap_invoice_lines.csv",
        payment_runs_path=data_root / "payment_runs.csv",
        ar_invoices_path=data_root / "ar_invoices.csv",
        ar_invoice_lines_path=data_root / "ar_invoice_lines.csv",
        cash_receipts_path=data_root / "cash_receipts.csv",
        cash_ledger_entries_path=data_root / "cash_ledger_entries.csv",
        depreciation_schedules_path=data_root / "depreciation_schedules.csv",
        fixed_assets_path=data_root / "fixed_assets.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=periods_service,
        admin_config_service=admin_service,
        workflow_operations_path=operations_path,
    )
    trial_balance_service = TrialBalanceService(
        accounts_path=accounts_service.accounts_path,
        periods_path=periods_service.periods_path,
        entries_path=service.journal_entries_path,
        lines_path=service.journal_lines_path,
    )
    gl_reports_service = GLReportsService(
        accounts_path=accounts_service.accounts_path,
        periods_path=periods_service.periods_path,
        entries_path=service.journal_entries_path,
        lines_path=service.journal_lines_path,
    )
    financial_statements_service = FinancialStatementsService(
        accounts_path=accounts_service.accounts_path,
        periods_path=periods_service.periods_path,
        entries_path=service.journal_entries_path,
        lines_path=service.journal_lines_path,
        close_runs_path=data_root / "financial_close_runs.csv",
        mapping_path=data_root / "financial_statement_mappings.json",
    )
    financial_close_service = FinancialCloseService(
        runs_path=data_root / "financial_close_runs.csv",
        check_results_path=data_root / "financial_close_check_results.csv",
        journal_entries_path=service.journal_entries_path,
        ap_invoices_path=service.ap_invoices_path,
        payment_runs_path=service.payment_runs_path,
        ar_invoices_path=service.ar_invoices_path,
        cash_receipts_path=service.cash_receipts_path,
        depreciation_schedules_path=service.depreciation_schedules_path,
        fiscal_periods_service=periods_service,
        trial_balance_service=trial_balance_service,
        subledger_posting_service=service,
        workflow_operations_path=operations_path,
    )
    seed_reference_data(data_root, accounts_service, periods_service)
    seed_source_documents(data_root)
    service.ensure_posting_files()
    write_erp_csv(service.journal_entries_path, [], JOURNAL_ENTRY_FIELDS)
    write_erp_csv(service.journal_lines_path, [], JOURNAL_ENTRY_LINE_FIELDS)
    write_erp_json(operations_path, [])
    monkeypatch.setattr(backend_main, "subledger_posting_service", service)
    monkeypatch.setattr(backend_main, "trial_balance_service", trial_balance_service)
    monkeypatch.setattr(backend_main, "gl_reports_service", gl_reports_service)
    monkeypatch.setattr(backend_main, "financial_statements_service", financial_statements_service)
    monkeypatch.setattr(backend_main, "financial_close_service", financial_close_service)
    yield {
        "data_root": data_root,
        "service": service,
        "accounts_service": accounts_service,
        "periods_service": periods_service,
        "operations_path": operations_path,
    }


def role_headers(role: str, user: str = "subledger.user@example.com") -> dict[str, str]:
    return {"X-ERP-Role": role, "X-ERP-User": user}


def seed_reference_data(data_root: Path, accounts_service: ChartOfAccountsService, periods_service: FiscalPeriodsService) -> None:
    write_erp_csv(
        accounts_service.accounts_path,
        [
            account("COA-1000", "1000", "Operating Cash", "Asset", "Debit"),
            account("COA-1100", "1100", "Accounts Receivable", "Asset", "Debit"),
            account("COA-1500", "1500", "Accumulated Depreciation", "Asset", "Credit"),
            account("COA-2000", "2000", "Accounts Payable", "Liability", "Credit"),
            account("COA-4000", "4000", "Product Revenue", "Revenue", "Credit"),
            account("COA-5000", "5000", "Operating Expense", "Expense", "Debit"),
            account("COA-6000", "6000", "Depreciation Expense", "Expense", "Debit"),
            account("COA-9999", "9999", "Inactive Expense", "Expense", "Debit", status="Blocked"),
        ],
        CHART_OF_ACCOUNTS_FIELDS,
    )
    write_erp_csv(
        periods_service.periods_path,
        [
            period("PER-2026-01", "2026", "1", "2026-01-01", "2026-01-31", "Open"),
            period("PER-2026-02", "2026", "2", "2026-02-01", "2026-02-28", "Closed"),
        ],
        FISCAL_PERIOD_FIELDS,
    )
    write_erp_csv(
        data_root / "posting_rules.csv",
        [
            posting_rule("PR-AP-INV", "AP_INV", "Accounts Payable", "AP Invoice", "", "2000"),
            posting_rule("PR-AP-PAY", "AP_PAY", "Accounts Payable", "AP Payment Run", "2000", "1000"),
            posting_rule("PR-AR-INV", "AR_INV", "Accounts Receivable", "AR Invoice", "1100", ""),
            posting_rule("PR-CASH-REC", "CASH_REC", "Accounts Receivable", "Cash Receipt", "1000", "1100"),
            posting_rule("PR-DEP", "DEP", "Fixed Assets", "Depreciation Schedule", "6000", "1500"),
        ],
        [
            "posting_rule_id",
            "rule_code",
            "module",
            "workflow",
            "debit_account_code",
            "credit_account_code",
            "status",
            "created_at",
            "created_by",
            "updated_at",
            "updated_by",
            "source_workflow",
            "source_operation_id",
        ],
    )


def seed_source_documents(data_root: Path) -> None:
    write_erp_csv(data_root / "ap_invoices.csv", [ap_invoice()], AP_INVOICE_FIELDS)
    write_erp_csv(data_root / "ap_invoice_lines.csv", [ap_invoice_line()], AP_INVOICE_LINE_FIELDS)
    write_erp_csv(data_root / "payment_runs.csv", [payment_run()], PAYMENT_RUN_FIELDS)
    write_erp_csv(data_root / "ar_invoices.csv", [ar_invoice()], AR_INVOICE_FIELDS)
    write_erp_csv(data_root / "ar_invoice_lines.csv", [ar_invoice_line()], AR_INVOICE_LINE_FIELDS)
    write_erp_csv(data_root / "cash_receipts.csv", [cash_receipt()], CASH_RECEIPT_FIELDS)
    write_erp_csv(data_root / "cash_ledger_entries.csv", [cash_ledger_entry()], CASH_LEDGER_ENTRY_FIELDS)
    write_erp_csv(data_root / "fixed_assets.csv", [fixed_asset()], FIXED_ASSET_FIELDS)
    write_erp_csv(data_root / "depreciation_schedules.csv", [depreciation_schedule()], DEPRECIATION_SCHEDULE_FIELDS)


def account(
    account_id: str,
    code: str,
    name: str,
    account_type: str,
    normal_balance: str,
    *,
    status: str = "Active",
    posting: bool = True,
) -> dict[str, Any]:
    return {
        "account_id": account_id,
        "account_code": code,
        "account_name": name,
        "account_type": account_type,
        "normal_balance": normal_balance,
        "parent_account_code": "",
        "is_posting_account": "true" if posting else "false",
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


def period(period_id: str, fiscal_year: str, number: str, start: str, end: str, status: str) -> dict[str, Any]:
    return {
        "period_id": period_id,
        "fiscal_year": fiscal_year,
        "period_number": number,
        "period_name": f"{fiscal_year} Period {number}",
        "start_date": start,
        "end_date": end,
        "status": status,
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


def posting_rule(
    rule_id: str,
    code: str,
    module: str,
    workflow: str,
    debit: str,
    credit: str,
) -> dict[str, Any]:
    return {
        "posting_rule_id": rule_id,
        "rule_code": code,
        "module": module,
        "workflow": workflow,
        "debit_account_code": debit,
        "credit_account_code": credit,
        "status": "Active",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def base_record(fields: list[str]) -> dict[str, str]:
    return {field: "" for field in fields}


def ap_invoice(**overrides: Any) -> dict[str, Any]:
    row = base_record(AP_INVOICE_FIELDS)
    row.update(
        {
            "ap_invoice_id": "APINV-1",
            "invoice_number": "AP-100",
            "invoice_date": "2026-01-10",
            "posting_date": "2026-01-10",
            "period_id": "PER-2026-01",
            "currency": "USD",
            "subtotal_amount": "100.00",
            "tax_amount": "0.00",
            "shipping_amount": "0.00",
            "total_amount": "100.00",
            "status": "Posted",
            "match_status": "Matched",
            "approval_status": "Posted",
            "payment_status": "Not Scheduled",
        }
    )
    row.update(overrides)
    return row


def ap_invoice_line(**overrides: Any) -> dict[str, Any]:
    row = base_record(AP_INVOICE_LINE_FIELDS)
    row.update(
        {
            "ap_invoice_line_id": "APINV-L1",
            "ap_invoice_id": "APINV-1",
            "line_number": "1",
            "item_description": "Consulting",
            "quantity_invoiced": "1",
            "unit_price": "100.00",
            "line_amount": "100.00",
            "gl_account_code": "5000",
            "department": "FIN",
            "project": "ERP",
        }
    )
    row.update(overrides)
    return row


def payment_run(**overrides: Any) -> dict[str, Any]:
    row = base_record(PAYMENT_RUN_FIELDS)
    row.update(
        {
            "payment_run_id": "PAYRUN-1",
            "payment_run_number": "PAY-100",
            "payment_date": "2026-01-15",
            "payment_method": "ACH",
            "currency": "USD",
            "status": "Paid",
            "total_invoice_count": "1",
            "total_payment_amount": "100.00",
        }
    )
    row.update(overrides)
    return row


def ar_invoice(**overrides: Any) -> dict[str, Any]:
    row = base_record(AR_INVOICE_FIELDS)
    row.update(
        {
            "ar_invoice_id": "ARINV-1",
            "invoice_number": "AR-100",
            "invoice_date": "2026-01-11",
            "posting_date": "2026-01-11",
            "period_id": "PER-2026-01",
            "currency": "USD",
            "subtotal_amount": "150.00",
            "tax_amount": "0.00",
            "shipping_amount": "0.00",
            "discount_amount": "0.00",
            "total_amount": "150.00",
            "open_amount": "150.00",
            "status": "Posted",
            "approval_status": "Posted",
            "payment_status": "Unpaid",
        }
    )
    row.update(overrides)
    return row


def ar_invoice_line(**overrides: Any) -> dict[str, Any]:
    row = base_record(AR_INVOICE_LINE_FIELDS)
    row.update(
        {
            "ar_invoice_line_id": "ARINV-L1",
            "ar_invoice_id": "ARINV-1",
            "line_number": "1",
            "item_description": "Subscription",
            "quantity": "1",
            "unit_price": "150.00",
            "line_amount": "150.00",
            "revenue_account_code": "4000",
            "department": "SALES",
            "project": "ERP",
        }
    )
    row.update(overrides)
    return row


def cash_receipt(**overrides: Any) -> dict[str, Any]:
    row = base_record(CASH_RECEIPT_FIELDS)
    row.update(
        {
            "cash_receipt_id": "CASHREC-1",
            "receipt_number": "CR-100",
            "receipt_date": "2026-01-12",
            "posting_date": "2026-01-12",
            "period_id": "PER-2026-01",
            "payment_method": "ACH",
            "currency": "USD",
            "receipt_amount": "150.00",
            "applied_amount": "150.00",
            "unapplied_amount": "0.00",
            "status": "Posted",
        }
    )
    row.update(overrides)
    return row


def cash_ledger_entry(**overrides: Any) -> dict[str, Any]:
    row = base_record(CASH_LEDGER_ENTRY_FIELDS)
    row.update(
        {
            "cash_ledger_entry_id": "CLED-1",
            "cash_entry_number": "CL-100",
            "transaction_date": "2026-01-13",
            "posting_date": "2026-01-13",
            "period_id": "PER-2026-01",
            "transaction_type": "Receipt",
            "direction": "Inflow",
            "currency": "USD",
            "amount": "25.00",
            "debit_account_code": "1000",
            "credit_account_code": "4000",
            "status": "Posted",
        }
    )
    row.update(overrides)
    return row


def fixed_asset(**overrides: Any) -> dict[str, Any]:
    row = base_record(FIXED_ASSET_FIELDS)
    row.update(
        {
            "asset_id": "FXA-1",
            "asset_number": "FA-100",
            "asset_name": "Laptop Fleet",
            "asset_type": "Equipment",
            "acquisition_cost": "1200.00",
            "depreciable_basis": "1200.00",
            "accumulated_depreciation": "30.00",
            "net_book_value": "1170.00",
            "capitalization_status": "Capitalized",
            "status": "Active",
            "department": "IT",
            "asset_account_code": "1500",
            "accumulated_depreciation_account_code": "1500",
            "depreciation_expense_account_code": "6000",
        }
    )
    row.update(overrides)
    return row


def depreciation_schedule(**overrides: Any) -> dict[str, Any]:
    row = base_record(DEPRECIATION_SCHEDULE_FIELDS)
    row.update(
        {
            "depreciation_schedule_id": "DEP-1",
            "schedule_number": "DEP-100",
            "asset_id": "FXA-1",
            "asset_number": "FA-100",
            "asset_name": "Laptop Fleet",
            "depreciation_start_date": "2026-01-31",
            "scheduled_depreciation_amount": "30.00",
            "posted_depreciation_amount": "30.00",
            "status": "Posted",
            "approval_status": "Posted",
            "posting_date": "2026-01-31",
            "period_id": "PER-2026-01",
        }
    )
    row.update(overrides)
    return row


def create_payload(doc_type: str = "AP Invoice", doc_id: str = "APINV-1", **overrides: Any) -> dict[str, Any]:
    payload = {
        "posting_run_number": "SLP-2026-001",
        "fiscal_year": "2026",
        "period_id": "PER-2026-01",
        "posting_date": "2026-01-31",
        "source_documents": [{"source_document_type": doc_type, "source_document_id": doc_id}],
        "notes": "January source-linked posting",
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def commit_run(client: TestClient, payload: dict[str, Any] | None = None, role: str = "Controller") -> dict[str, Any]:
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=payload or create_payload(),
        headers={**role_headers(role), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def post_run(client: TestClient, run_id: str = "SLP-slp-2026-001", role: str = "Controller") -> dict[str, Any]:
    response = client.post(
        f"/api/erp/gl/subledger-posting/runs/{run_id}/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers(role), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_eligible_source_documents_endpoint_returns_empty_data(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data_root = tmp_path / "data" / "erp"
    operations_path = tmp_path / "metadata" / "workflow_operations.json"
    service = SubledgerPostingService(
        runs_path=data_root / "subledger_posting_runs.csv",
        run_lines_path=data_root / "subledger_posting_run_lines.csv",
        links_path=data_root / "subledger_gl_links.csv",
        exceptions_path=data_root / "subledger_posting_exceptions.csv",
        workflow_operations_path=operations_path,
    )
    monkeypatch.setattr(backend_main, "subledger_posting_service", service)
    response = TestClient(app).get("/api/erp/gl/subledger-posting/eligible-documents")
    assert response.status_code == 200
    assert response.json()["documents"] == []


def test_eligible_discovery_includes_supported_unlinked_documents(subledger_services: dict[str, Any]) -> None:
    response = TestClient(app).get("/api/erp/gl/subledger-posting/eligible-documents")
    assert response.status_code == 200
    doc_types = {row["source_document_type"] for row in response.json()["documents"]}
    assert {
        "AP Invoice",
        "AP Payment Run",
        "AR Invoice",
        "Cash Receipt",
        "Cash Ledger Entry",
        "Fixed Asset Depreciation Schedule",
    }.issubset(doc_types)


def test_already_linked_source_documents_are_excluded_by_default(subledger_services: dict[str, Any]) -> None:
    service: SubledgerPostingService = subledger_services["service"]
    write_erp_csv(
        service.links_path,
        [
            {
                "subledger_gl_link_id": "LINK-1",
                "source_module": "ERP",
                "source_domain": "Accounts Payable",
                "source_workflow": "AP Invoices",
                "source_document_type": "AP Invoice",
                "source_document_id": "APINV-1",
                "source_document_number": "AP-100",
                "subledger_posting_run_id": "SLP-OLD",
                "journal_id": "JRN-OLD",
                "journal_number": "SLP-OLD-001",
                "posting_date": "2026-01-31",
                "period_id": "PER-2026-01",
                "posted_at": "2026-01-31T00:00:00Z",
                "posted_by": "seed",
                "source_operation_id": "seed-op",
            }
        ],
        SUBLEDGER_GL_LINK_FIELDS,
    )
    response = TestClient(app).get("/api/erp/gl/subledger-posting/eligible-documents")
    assert response.status_code == 200
    doc_types = {row["source_document_type"] for row in response.json()["documents"]}
    assert "AP Invoice" not in doc_types
    include_response = TestClient(app).get("/api/erp/gl/subledger-posting/eligible-documents?include_linked=true")
    linked = [row for row in include_response.json()["documents"] if row["source_document_type"] == "AP Invoice"]
    assert linked[0]["is_linked"] is True


def test_posting_run_create_preview_does_not_mutate_data(subledger_services: dict[str, Any]) -> None:
    service: SubledgerPostingService = subledger_services["service"]
    before = {
        "runs": read_erp_csv(service.runs_path),
        "lines": read_erp_csv(service.run_lines_path),
        "links": read_erp_csv(service.links_path),
        "journals": read_erp_csv(service.journal_entries_path),
    }
    response = TestClient(app).post("/api/erp/gl/subledger-posting/runs/preview", json=create_payload())
    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is True
    after = {
        "runs": read_erp_csv(service.runs_path),
        "lines": read_erp_csv(service.run_lines_path),
        "links": read_erp_csv(service.links_path),
        "journals": read_erp_csv(service.journal_entries_path),
    }
    assert after == before


def test_posting_run_create_commit_requires_confirmation_header(subledger_services: dict[str, Any]) -> None:
    response = TestClient(app).post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=create_payload(),
        headers=role_headers("Controller"),
    )
    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"


def test_posting_run_create_commit_writes_run_lines_and_audit(subledger_services: dict[str, Any]) -> None:
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(TestClient(app))
    runs = read_erp_csv(service.runs_path)
    lines = read_erp_csv(service.run_lines_path)
    operations = read_workflow_operations(subledger_services["operations_path"])
    assert runs[0]["status"] == "Ready"
    assert lines[0]["posting_status"] == "Ready"
    assert lines[0]["source_document_type"] == "AP Invoice"
    assert operations[-1]["workflow"] == "Subledger Posting"
    assert operations[-1]["permission_checked"] == "gl.workflow.commit"


def test_duplicate_posting_run_number_is_rejected(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_run(client)
    response = client.post("/api/erp/gl/subledger-posting/runs/preview", json=create_payload())
    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is False
    assert response.json()["validation"]["errors"][0]["code"] == "not_unique"


def test_posting_run_preview_surfaces_missing_posting_rules_as_exceptions(subledger_services: dict[str, Any]) -> None:
    data_root: Path = subledger_services["data_root"]
    write_erp_csv(
        data_root / "posting_rules.csv",
        [],
        [
            "posting_rule_id",
            "rule_code",
            "module",
            "workflow",
            "debit_account_code",
            "credit_account_code",
            "status",
            "created_at",
            "created_by",
            "updated_at",
            "updated_by",
            "source_workflow",
            "source_operation_id",
        ],
    )
    response = TestClient(app).post("/api/erp/gl/subledger-posting/runs/preview", json=create_payload())
    exceptions = response.json()["preview"]["exceptions"]
    assert response.status_code == 200
    assert exceptions[0]["exception_code"] == "missing_posting_rule"
    assert exceptions[0]["severity"] == "Hard Error"


def test_posting_run_preview_surfaces_invalid_gl_accounts_as_exceptions(subledger_services: dict[str, Any]) -> None:
    data_root: Path = subledger_services["data_root"]
    write_erp_csv(data_root / "ap_invoice_lines.csv", [ap_invoice_line(gl_account_code="9999")], AP_INVOICE_LINE_FIELDS)
    response = TestClient(app).post("/api/erp/gl/subledger-posting/runs/preview", json=create_payload())
    codes = {item["exception_code"] for item in response.json()["preview"]["exceptions"]}
    assert "inactive_gl_account" in codes


def test_posting_run_post_preview_does_not_mutate_journals_or_links(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(client)
    before = {
        "journals": read_erp_csv(service.journal_entries_path),
        "links": read_erp_csv(service.links_path),
    }
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-2026-001/post/preview",
        json={"actor": "controller@example.com"},
    )
    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is True
    after = {
        "journals": read_erp_csv(service.journal_entries_path),
        "links": read_erp_csv(service.links_path),
    }
    assert after == before


def test_posting_run_post_commit_requires_confirmation_header(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_run(client)
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-2026-001/post/commit",
        json={"actor": "controller@example.com"},
        headers=role_headers("Controller"),
    )
    assert response.status_code == 409


def test_posting_run_post_commit_creates_posted_journal_links_and_audit(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(client)
    post_run(client)
    journals = read_erp_csv(service.journal_entries_path)
    journal_lines = read_erp_csv(service.journal_lines_path)
    links = read_erp_csv(service.links_path)
    runs = read_erp_csv(service.runs_path)
    operations = read_workflow_operations(subledger_services["operations_path"])
    assert journals[0]["status"] == "Posted"
    assert journals[0]["source"] == "Subledger Posting"
    assert journals[0]["total_debit"] == journals[0]["total_credit"] == "100.00"
    assert len(journal_lines) == 2
    assert links[0]["source_document_id"] == "APINV-1"
    assert runs[0]["status"] == "Posted"
    assert operations[-1]["permission_checked"] == "gl.post"


def test_posting_commit_is_blocked_when_hard_error_exceptions_exist(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    data_root: Path = subledger_services["data_root"]
    write_erp_csv(data_root / "ap_invoice_lines.csv", [ap_invoice_line(gl_account_code="9999")], AP_INVOICE_LINE_FIELDS)
    commit_run(client)
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-2026-001/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["validation"]["errors"][0]["code"] == "invalid_status"


def test_duplicate_posting_of_same_source_document_is_rejected(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_run(client)
    post_run(client)
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=create_payload(posting_run_number="SLP-2026-002"),
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 422
    codes = {item["code"] for item in response.json()["detail"]["validation"]["errors"]}
    assert "already_posted" in codes


def test_closed_fiscal_period_rejects_posting_run_post_commit(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(client)
    periods = read_erp_csv(subledger_services["periods_service"].periods_path)
    periods[0]["status"] = "Closed"
    write_erp_csv(subledger_services["periods_service"].periods_path, periods, FISCAL_PERIOD_FIELDS)
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-2026-001/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 422
    assert read_erp_csv(service.journal_entries_path) == []


def test_gl_reports_and_financial_statements_include_source_linked_posted_journals(
    subledger_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_run(client)
    post_run(client)
    trial_balance = client.get("/api/erp/reports/trial-balance?fiscal_year=2026&period_id=PER-2026-01").json()
    gl_detail = client.get("/api/erp/reports/gl-detail?source=Subledger%20Posting").json()
    income_statement = client.get("/api/erp/reports/income-statement?fiscal_year=2026&period_id=PER-2026-01").json()
    assert trial_balance["is_balanced"] is True
    assert any(row["account_code"] == "5000" and row["debit_total"] == "100.00" for row in trial_balance["rows"])
    assert gl_detail["row_count"] == 2
    assert any("Subledger Posting" in row["source"] for row in gl_detail["rows"])
    assert income_statement["total_expense"] == "100.00"


def test_financial_close_readiness_surfaces_subledger_posting_items(subledger_services: dict[str, Any]) -> None:
    response = TestClient(app).post(
        "/api/erp/financial-close/readiness/preview",
        json={"close_run_number": "FC-2026-01", "fiscal_year": "2026", "period_id": "PER-2026-01"},
    )
    assert response.status_code == 200
    checks = {row["check_code"]: row for row in response.json()["preview"]["check_results"]}
    assert checks["GL_SUBLEDGER_UNPOSTED_DOCUMENTS"]["severity"] == "Warning"


def test_auditor_can_read_but_cannot_commit_and_controller_can_post(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    read_response = client.get("/api/erp/gl/subledger-posting/runs", headers=role_headers("Auditor"))
    assert read_response.status_code == 200
    denied = client.post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=create_payload(),
        headers={**role_headers("Auditor"), "X-Confirm-Generation": "true"},
    )
    assert denied.status_code == 403
    assert denied.json()["detail"]["permission"] == "gl.workflow.commit"
    commit_run(client, role="Controller")
    post_response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-2026-001/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert post_response.status_code == 200


def test_analytics_taxonomy_includes_general_ledger_subledger_posting() -> None:
    response = TestClient(app).get("/api/erp/analytics/event-taxonomy")
    assert response.status_code == 200
    entries = response.json()["entries"]
    assert any(
        entry["domain"] == "General Ledger"
        and entry["workflow"] == "Subledger Posting"
        and entry["record_type"] == "subledger_posting_run"
        for entry in entries
    )
