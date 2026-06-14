from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.config import get_settings
from app.backend.erp_admin_config import AdminConfigService
from app.backend.erp_analytics import ERPAnalyticsReadinessService, default_taxonomy
from app.backend.erp_audit_log import AuditLogService
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS, JOURNAL_ENTRY_LINE_FIELDS
from app.backend.erp_subledger_posting import SubledgerPostingService
from app.backend.erp_vendors import VendorManagementService
from app.backend.erp_workflow import (
    read_erp_csv,
    read_workflow_operations,
    write_erp_csv,
    write_erp_json,
)
from app.backend.main import app
from tests.test_erp_config_resolver import config_row, seed_vendor_numbering, write_config_rows
from tests.test_erp_financial_close import (
    balanced_lines,
    journal_record,
    readiness_payload,
    seed_period_and_accounts,
    write_journal_fixture,
)
from tests.test_erp_subledger_posting import commit_run, create_payload, post_run

pytest_plugins = (
    "tests.test_erp_config_resolver",
    "tests.test_erp_financial_close",
    "tests.test_erp_subledger_posting",
)


def role_headers(role: str, user: str = "release.qa@example.com") -> dict[str, str]:
    return {"X-ERP-Role": role, "X-ERP-User": user}


@pytest.fixture
def api_smoke_context(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    data_root = tmp_path / "data" / "erp"
    operations_path = tmp_path / "metadata" / "workflow_operations.json"
    frontend_dist = tmp_path / "frontend" / "dist"
    (frontend_dist / "assets").mkdir(parents=True, exist_ok=True)
    (frontend_dist / "index.html").write_text("<html><body>ERP RC Smoke</body></html>", encoding="utf-8")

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
    resolver_service = ERPConfigurationResolverService(admin_config_service=admin_service)
    audit_log_service = AuditLogService(operations_path)
    analytics_service = ERPAnalyticsReadinessService(
        data_root=data_root,
        workflow_operations_path=operations_path,
        taxonomy_path=data_root / "analytics_event_taxonomy.json",
    )
    subledger_service = SubledgerPostingService(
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
        inventory_transactions_path=data_root / "inventory_transactions.csv",
        inventory_transaction_lines_path=data_root / "inventory_transaction_lines.csv",
        items_path=data_root / "items.csv",
        fixed_asset_disposals_path=data_root / "fixed_asset_disposals.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=periods_service,
        admin_config_service=admin_service,
        config_resolver_service=resolver_service,
        workflow_operations_path=operations_path,
    )
    write_erp_json(operations_path, [])
    write_erp_json(analytics_service.taxonomy_path, default_taxonomy())

    monkeypatch.setenv("SIMULATOR_FRONTEND_DIST", str(frontend_dist))
    get_settings.cache_clear()
    monkeypatch.setattr(backend_main, "admin_config_service", admin_service)
    monkeypatch.setattr(backend_main, "config_resolver_service", resolver_service)
    monkeypatch.setattr(backend_main, "audit_log_service", audit_log_service)
    monkeypatch.setattr(backend_main, "analytics_service", analytics_service)
    monkeypatch.setattr(backend_main, "subledger_posting_service", subledger_service)

    yield {
        "data_root": data_root,
        "operations_path": operations_path,
        "analytics_service": analytics_service,
    }
    get_settings.cache_clear()


def test_release_api_smoke_get_surface_is_alive_and_non_auditing(
    api_smoke_context: dict[str, Any],
) -> None:
    client = TestClient(app)
    smoke_paths = [
        ("/api/health", {}),
        ("/erp-dashboard", {}),
        ("/api/erp/reports/trial-balance", role_headers("Auditor")),
        ("/api/erp/reports/gl-detail", role_headers("Auditor")),
        ("/api/erp/reports/journal-register", role_headers("Auditor")),
        ("/api/erp/reports/income-statement", role_headers("Auditor")),
        ("/api/erp/reports/balance-sheet", role_headers("Auditor")),
        ("/api/erp/reports/cash-flow-statement", role_headers("Auditor")),
        ("/api/erp/reports/ap-aging", role_headers("Auditor")),
        ("/api/erp/reports/vendor-balances", role_headers("Auditor")),
        ("/api/erp/reports/ar-aging", role_headers("Auditor")),
        ("/api/erp/reports/customer-balances", role_headers("Auditor")),
        ("/api/erp/reports/inventory-valuation", role_headers("Auditor")),
        ("/api/erp/reports/fixed-asset-register", role_headers("Auditor")),
        ("/api/erp/reports/depreciation-forecast", role_headers("Auditor")),
        ("/api/erp/reports/fixed-asset-disposals", role_headers("Auditor")),
        ("/api/erp/reports/cash-position", role_headers("Auditor")),
        ("/api/erp/reports/bank-reconciliation-status", role_headers("Auditor")),
        ("/api/erp/reports/budget-vs-actual", role_headers("Auditor")),
        ("/api/erp/reports/forecast-vs-budget-actual", role_headers("Auditor")),
        ("/api/erp/financial-close/dashboard", role_headers("Controller")),
        ("/api/erp/admin/config", role_headers("ERP Admin")),
        ("/api/erp/admin/audit-log", role_headers("Auditor")),
        ("/api/erp/analytics/data-quality", role_headers("Auditor")),
        ("/api/erp/analytics/module-coverage", role_headers("Auditor")),
        ("/api/erp/admin/config-resolvers/currencies", role_headers("ERP Admin")),
        ("/api/erp/admin/config-resolvers/payment-terms/due-date?payment_terms=NET30&document_date=2026-01-15", role_headers("ERP Admin")),
        ("/api/erp/admin/config-resolvers/tax-calculation?tax_code=STD&taxable_amount=100.00", role_headers("ERP Admin")),
        ("/api/erp/admin/config-resolvers/reason-code-source?module=Inventory&workflow=Inventory%20Transactions&reason_code=ADJ", role_headers("ERP Admin")),
        ("/api/erp/gl/subledger-posting/eligible-documents", role_headers("Controller")),
        ("/api/erp/gl/subledger-posting/runs", role_headers("Controller")),
    ]

    for path, headers in smoke_paths:
        response = client.get(path, headers=headers)
        assert response.status_code == 200, (path, response.text)

    assert read_workflow_operations(api_smoke_context["operations_path"]) == []


def test_release_numbering_rbac_and_manual_override_contract(
    resolver_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    admin: AdminConfigService = resolver_services["admin"]
    vendors: VendorManagementService = resolver_services["vendors"]
    write_config_rows(
        admin,
        "currencies",
        [
            config_row(
                currency_id="CUR-USD",
                currency_code="USD",
                currency_name="US Dollar",
                decimal_places="2",
                status="Active",
            )
        ],
    )
    write_config_rows(
        admin,
        "payment-terms",
        [
            config_row(
                payment_terms_id="PT-NET30",
                terms_code="NET30",
                terms_name="Net 30",
                due_days="30",
                discount_days="",
                discount_percent="",
                status="Active",
            )
        ],
    )
    seed_vendor_numbering(admin, next_number="21")
    generated_vendor = {
        "vendor_number": "",
        "vendor_name": "Release Candidate Supplier",
        "vendor_type": "Supplier",
        "payment_terms": "NET30",
        "default_currency": "USD",
        "status": "Active",
        "actor": "ap.manager@example.com",
    }

    resolver_response = client.get(
        "/api/erp/admin/config-resolvers/next-number?sequence_code=VENDOR",
        headers=role_headers("ERP Admin"),
    )
    assert resolver_response.status_code == 200
    assert resolver_response.json()["next_number"]["document_number"] == "V-021"
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "21"
    assert read_workflow_operations(resolver_services["operations_path"]) == []

    preview_response = client.post("/api/erp/ap/vendors/preview", json=generated_vendor, headers=role_headers("AP Specialist"))
    assert preview_response.status_code == 200
    assert preview_response.json()["preview"]["vendor"]["vendor_number"] == "V-021"
    assert not vendors.vendors_path.exists()

    missing_confirm = client.post("/api/erp/ap/vendors/commit", json=generated_vendor)
    denied_auditor = client.post(
        "/api/erp/ap/vendors/commit",
        json=generated_vendor,
        headers={**role_headers("Auditor"), "X-Confirm-Generation": "true"},
    )
    assert missing_confirm.status_code == 409
    assert denied_auditor.status_code == 403
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "21"

    default_role_commit = client.post(
        "/api/erp/ap/vendors/commit",
        json=generated_vendor,
        headers={"X-Confirm-Generation": "true"},
    )
    assert default_role_commit.status_code == 200
    assert default_role_commit.json()["result_summary"]["vendor"]["vendor_number"] == "V-021"
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "22"
    operations = read_workflow_operations(resolver_services["operations_path"])
    assert operations[-1]["role"] == "System Admin"
    assert operations[-1]["result_summary"]["numbering_sequence_consumed"]["document_number"] == "V-021"

    invalid_commit = client.post(
        "/api/erp/ap/vendors/commit",
        json={**generated_vendor, "vendor_name": ""},
        headers={"X-Confirm-Generation": "true"},
    )
    assert invalid_commit.status_code == 422
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "22"

    manual_commit = client.post(
        "/api/erp/ap/vendors/commit",
        json={**generated_vendor, "vendor_number": "V-MANUAL-RC", "vendor_name": "Manual Supplier"},
        headers={"X-Confirm-Generation": "true"},
    )
    duplicate_manual = client.post(
        "/api/erp/ap/vendors/commit",
        json={**generated_vendor, "vendor_number": "V-MANUAL-RC", "vendor_name": "Duplicate Manual Supplier"},
        headers={"X-Confirm-Generation": "true"},
    )
    assert manual_commit.status_code == 200
    assert manual_commit.json()["result_summary"]["numbering_sequence"]["consumed"] is False
    assert duplicate_manual.status_code == 422
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "22"


def test_release_subledger_duplicate_prevention_and_financial_reports(
    subledger_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    commit_run(client)
    post_run(client)
    duplicate = client.post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=create_payload(posting_run_number="SLP-AP-DUP-RC"),
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    trial_balance = client.get("/api/erp/reports/trial-balance?fiscal_year=2026&period_id=PER-2026-01")
    gl_detail = client.get("/api/erp/reports/gl-detail?source=Subledger%20Posting")
    income_statement = client.get("/api/erp/reports/income-statement?fiscal_year=2026&period_id=PER-2026-01")

    assert duplicate.status_code == 422
    assert "already_posted" in {item["code"] for item in duplicate.json()["detail"]["validation"]["errors"]}
    assert trial_balance.json()["is_balanced"] is True
    assert any(row["account_code"] == "5000" and row["debit_total"] == "100.00" for row in trial_balance.json()["rows"])
    assert gl_detail.json()["row_count"] == 2
    assert income_statement.json()["total_expense"] == "100.00"
    operations = read_workflow_operations(subledger_services["operations_path"])
    operation_ids = [event["operation_id"] for event in operations]
    assert len(operation_ids) == len(set(operation_ids))


def test_release_financial_close_blocker_and_closed_period_guard(
    financial_close_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    paths = financial_close_services["paths"]
    seed_period_and_accounts(paths, period_status="Soft Closed")
    approved_journal = journal_record("JE-APPROVED-RC", status="Approved")
    write_journal_fixture(paths, approved_journal, balanced_lines(approved_journal))

    blocked = client.post("/api/erp/financial-close/final-close/preview", json=readiness_payload("FC-RC-BLOCK"))
    assert blocked.status_code == 200
    assert blocked.json()["status"] == "validation_failed"
    assert any(error["code"] == "hard_blockers_present" for error in blocked.json()["validation"]["errors"])

    write_erp_csv(paths["journals"], [], JOURNAL_ENTRY_FIELDS)
    write_erp_csv(paths["journal_lines"], [], JOURNAL_ENTRY_LINE_FIELDS)
    final_close = client.post(
        "/api/erp/financial-close/final-close/commit",
        json=readiness_payload("FC-RC-CLOSED"),
        headers={"X-Confirm-Generation": "true"},
    )
    assert final_close.status_code == 200

    late_journal = journal_record("JE-LATE-RC", status="Approved")
    write_journal_fixture(paths, late_journal, balanced_lines(late_journal))
    post_preview = client.post(
        f"/api/erp/gl/journal-entries/{late_journal['journal_id']}/post/preview",
        json={"actor": "controller@example.com"},
    )
    assert post_preview.status_code == 200
    assert post_preview.json()["status"] == "validation_failed"
    assert "posting_period_not_open" in {error["code"] for error in post_preview.json()["validation"]["errors"]}


def test_release_audit_and_analytics_schema_compatibility(
    api_smoke_context: dict[str, Any],
) -> None:
    client = TestClient(app)
    operations_path: Path = api_smoke_context["operations_path"]
    data_root: Path = api_smoke_context["data_root"]
    write_erp_json(
        operations_path,
        [
            {
                "operation_id": "op-legacy",
                "module": "ERP",
                "domain": "General Ledger",
                "workflow": "Journal Entries",
                "action": "POST",
                "record_type": "journal_entry",
                "record_id": "JRN-LEGACY",
                "actor": "controller@example.com",
                "timestamp": "2026-06-01T10:00:00Z",
                "confirm_generation": True,
            },
            {
                "operation_id": "op-modern",
                "module": "ERP",
                "domain": "Accounts Payable",
                "workflow": "Vendor Management",
                "action": "CREATE_VENDOR",
                "record_type": "vendor",
                "record_id": "VEND-RC",
                "actor": "ap@example.com",
                "timestamp": "2026-06-02T10:00:00Z",
                "confirm_generation": True,
                "role": "AP Specialist",
                "permission_checked": "ap.workflow.commit",
                "authorization_result": "allowed",
            },
        ],
    )
    write_erp_csv(
        data_root / "journal_entry_lines.csv",
        [
            {
                "journal_line_id": "JLINE-ORPHAN-RC",
                "journal_id": "JRN-MISSING",
                "line_number": "1",
                "account_code": "1000",
                "debit": "10.00",
                "credit": "0.00",
                "created_at": "2026-06-01T09:00:00Z",
                "created_by": "controller@example.com",
                "source_workflow": "",
                "source_operation_id": "",
            }
        ],
        JOURNAL_ENTRY_LINE_FIELDS,
    )

    audit_log = client.get("/api/erp/admin/audit-log", headers=role_headers("Auditor"))
    workflow_events = client.get("/api/erp/analytics/workflow-events", headers=role_headers("Auditor"))
    data_quality = client.get("/api/erp/analytics/data-quality?record_type=journal_entry_line", headers=role_headers("Auditor"))

    assert audit_log.status_code == 200
    legacy = next(event for event in audit_log.json()["events"] if event["operation_id"] == "op-legacy")
    modern = next(event for event in audit_log.json()["events"] if event["operation_id"] == "op-modern")
    assert legacy["role"] == "not_recorded"
    assert legacy["permission_checked"] == "not_recorded"
    assert modern["role"] == "AP Specialist"
    assert workflow_events.status_code == 200
    assert {event["operation_id"] for event in workflow_events.json()["events"]} == {"op-legacy", "op-modern"}
    assert data_quality.status_code == 200
    quality_codes = {issue["check_code"] for issue in data_quality.json()["issues"]}
    assert "orphan_line_record" in quality_codes
    assert "missing_source_operation_id" in quality_codes
