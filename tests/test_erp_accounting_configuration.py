from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_accounting_configuration import (
    AccountingConfigurationService,
    AccountingRemediationGenerateRequest,
)
from app.backend.erp_admin_config import CONFIG_DEFINITIONS, AdminConfigService
from app.backend.erp_analytics import ERPAnalyticsReadinessService
from app.backend.erp_cash_management import BANK_ACCOUNT_FIELDS
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS, ChartOfAccountsService
from app.backend.erp_financial_close import FinancialCloseService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_fixed_asset_lifecycle import FIXED_ASSET_DISPOSAL_FIELDS
from app.backend.erp_fixed_assets import FIXED_ASSET_FIELDS
from app.backend.erp_inventory import ITEM_FIELDS
from app.backend.erp_subledger_posting import SubledgerPostingService
from app.backend.erp_trial_balance import TrialBalanceService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations, write_erp_csv
from app.backend.main import app


@pytest.fixture
def accounting_services(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[dict[str, Any]]:
    data_root = tmp_path / "data" / "erp"
    operations_path = tmp_path / "metadata" / "workflow_operations.json"
    accounts_service = ChartOfAccountsService(
        accounts_path=data_root / "chart_of_accounts.csv",
        workflow_operations_path=operations_path,
    )
    admin_service = AdminConfigService(
        data_root=data_root,
        accounts_path=accounts_service.accounts_path,
        workflow_operations_path=operations_path,
    )
    service = AccountingConfigurationService(
        diagnostics_path=data_root / "accounting_configuration_diagnostics.csv",
        accounts_path=accounts_service.accounts_path,
        bank_accounts_path=data_root / "bank_accounts.csv",
        items_path=data_root / "items.csv",
        fixed_assets_path=data_root / "fixed_assets.csv",
        fixed_asset_disposals_path=data_root / "fixed_asset_disposals.csv",
        admin_config_service=admin_service,
        accounts_service=accounts_service,
        workflow_operations_path=operations_path,
    )
    periods_service = FiscalPeriodsService(
        periods_path=data_root / "fiscal_periods.csv",
        workflow_operations_path=operations_path,
    )
    trial_balance_service = TrialBalanceService(
        accounts_path=accounts_service.accounts_path,
        periods_path=periods_service.periods_path,
        entries_path=data_root / "journal_entries.csv",
        lines_path=data_root / "journal_entry_lines.csv",
    )
    close_service = FinancialCloseService(
        runs_path=data_root / "financial_close_runs.csv",
        check_results_path=data_root / "financial_close_check_results.csv",
        journal_entries_path=data_root / "journal_entries.csv",
        fiscal_periods_service=periods_service,
        trial_balance_service=trial_balance_service,
        accounting_configuration_service=service,
        workflow_operations_path=operations_path,
    )
    analytics_service = ERPAnalyticsReadinessService(data_root=data_root, workflow_operations_path=operations_path)
    seed_accounts(accounts_service.accounts_path)
    monkeypatch.setattr(backend_main, "admin_config_service", admin_service)
    monkeypatch.setattr(backend_main, "accounting_configuration_service", service)
    monkeypatch.setattr(backend_main, "financial_close_service", close_service)
    monkeypatch.setattr(backend_main, "analytics_service", analytics_service)
    yield {
        "data_root": data_root,
        "operations_path": operations_path,
        "service": service,
        "admin_service": admin_service,
        "analytics_service": analytics_service,
        "close_service": close_service,
    }


def role_headers(role: str, user: str = "accounting.config@example.com") -> dict[str, str]:
    return {"X-ERP-Role": role, "X-ERP-User": user}


def seed_accounts(path: Path) -> None:
    write_erp_csv(
        path,
        [
            account("1000", "Operating Cash", "Asset", "Debit"),
            account("1100", "Accounts Receivable", "Asset", "Debit"),
            account("1200", "Inventory Asset", "Asset", "Debit"),
            account("1300", "Inventory Clearing", "Liability", "Credit"),
            account("1500", "Accumulated Depreciation", "Asset", "Credit"),
            account("1600", "Fixed Asset Cost", "Asset", "Debit"),
            account("1700", "Asset Accumulated Depreciation", "Asset", "Credit"),
            account("2000", "Accounts Payable", "Liability", "Credit"),
            account("4000", "Revenue", "Revenue", "Credit"),
            account("4200", "Inventory Gain", "Revenue", "Credit"),
            account("4300", "Disposal Gain", "Revenue", "Credit"),
            account("5000", "Operating Expense", "Expense", "Debit"),
            account("5100", "COGS", "Expense", "Debit"),
            account("5200", "Inventory Loss", "Expense", "Debit"),
            account("6000", "Depreciation Expense", "Expense", "Debit"),
            account("9999", "Blocked Suspense", "Expense", "Debit", status="Blocked"),
            account("9998", "Summary Account", "Expense", "Debit", posting=False),
        ],
        CHART_OF_ACCOUNTS_FIELDS,
    )


def account(
    code: str,
    name: str,
    account_type: str,
    normal_balance: str,
    *,
    status: str = "Active",
    posting: bool = True,
) -> dict[str, Any]:
    return {
        "account_id": f"COA-{code}",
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


def base_record(fields: list[str]) -> dict[str, str]:
    return {field: "" for field in fields}


def write_posting_rules(data_root: Path, rows: list[dict[str, Any]]) -> None:
    write_erp_csv(data_root / "posting_rules.csv", rows, CONFIG_DEFINITIONS["posting-rules"].fields)


def posting_rule(
    code: str,
    module: str,
    workflow: str,
    *,
    debit: str = "",
    credit: str = "",
    source_document_type: str = "",
    accounting_event: str = "",
    status: str = "Active",
    priority: str = "0",
) -> dict[str, Any]:
    row = base_record(CONFIG_DEFINITIONS["posting-rules"].fields)
    row.update(
        {
            "posting_rule_id": f"PR-{code}",
            "rule_code": code,
            "rule_name": code.replace("_", " ").title(),
            "module": module,
            "workflow": workflow,
            "source_document_type": source_document_type,
            "accounting_event": accounting_event,
            "debit_account_code": debit,
            "credit_account_code": credit,
            "priority": priority,
            "status": status,
            "created_at": "2026-01-01T00:00:00Z",
            "created_by": "seed",
            "source_workflow": "seed",
            "source_operation_id": "seed-op",
        }
    )
    return row


def diagnostic_by_code(service: AccountingConfigurationService, check_code: str) -> dict[str, Any]:
    return next(item for item in service.diagnostics()["diagnostics"] if item["check_code"] == check_code)


def diagnostics_by_code(service: AccountingConfigurationService, check_code: str) -> list[dict[str, Any]]:
    return [item for item in service.diagnostics()["diagnostics"] if item["check_code"] == check_code]


def test_diagnostics_endpoint_returns_minimal_setup(accounting_services: dict[str, Any]) -> None:
    response = TestClient(app).get("/api/erp/admin/accounting-configuration/diagnostics")
    payload = response.json()
    assert response.status_code == 200
    assert payload["status"] == "ok"
    assert payload["count"] > 0
    assert payload["summary"]["hard_blocker_count"] > 0


def test_diagnostics_preview_does_not_mutate_data(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    operations_path: Path = accounting_services["operations_path"]
    response = TestClient(app).post(
        "/api/erp/admin/accounting-configuration/diagnostics/preview",
        json={"diagnostic_run_number": "ACD-PREVIEW", "module": "Accounts Payable", "actor": "controller@example.com"},
        headers=role_headers("Controller"),
    )
    assert response.status_code == 200
    assert response.json()["status"] in {"preview_ready", "validation_failed"}
    assert not (data_root / "accounting_configuration_diagnostics.csv").exists()
    assert not operations_path.exists()


def test_diagnostics_commit_requires_confirm_generation_header(accounting_services: dict[str, Any]) -> None:
    response = TestClient(app).post(
        "/api/erp/admin/accounting-configuration/diagnostics/commit",
        json={"diagnostic_run_number": "ACD-NOCONFIRM", "actor": "controller@example.com"},
        headers=role_headers("Controller"),
    )
    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"


def test_diagnostics_commit_persists_evidence_and_audit(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    operations_path: Path = accounting_services["operations_path"]
    response = TestClient(app).post(
        "/api/erp/admin/accounting-configuration/diagnostics/commit",
        json={"diagnostic_run_number": "ACD-COMMIT", "actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    rows = read_erp_csv(data_root / "accounting_configuration_diagnostics.csv")
    operations = read_workflow_operations(operations_path)
    assert rows
    assert rows[0]["diagnostic_run_number"] == "ACD-COMMIT"
    assert rows[0]["source_operation_id"] == operations[-1]["operation_id"]
    assert operations[-1]["workflow"] == "Accounting Configuration Diagnostics"
    assert operations[-1]["record_type"] == "accounting_configuration_diagnostic"
    assert operations[-1]["permission_checked"] == "accounting.configuration.run"
    assert operations[-1]["result_summary"]["hard_blocker_count"] >= 1


def test_valid_posting_rule_account_passes_diagnostics(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    service: AccountingConfigurationService = accounting_services["service"]
    write_posting_rules(
        data_root,
        [posting_rule("AP_INV", "Accounts Payable", "AP Invoice", credit="2000")],
    )
    finding = diagnostic_by_code(service, "ACCTCFG_AP_INVOICE_LIABILITY")
    assert finding["severity"] == "Pass"
    assert finding["status"] == "Ready"
    assert finding["configured_account_code"] == "2000"


def test_missing_required_ap_and_ar_rules_are_hard_blockers(accounting_services: dict[str, Any]) -> None:
    service: AccountingConfigurationService = accounting_services["service"]
    ap_finding = diagnostic_by_code(service, "ACCTCFG_AP_INVOICE_LIABILITY")
    ar_finding = diagnostic_by_code(service, "ACCTCFG_AR_INVOICE_RECEIVABLE")
    assert ap_finding["severity"] == "Hard Blocker"
    assert ar_finding["severity"] == "Hard Blocker"
    assert ap_finding["status"] == "Needs Configuration"
    assert ar_finding["status"] == "Needs Configuration"


def test_invalid_bank_account_gl_mapping_creates_finding(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    service: AccountingConfigurationService = accounting_services["service"]
    row = base_record(BANK_ACCOUNT_FIELDS)
    row.update(
        {
            "bank_account_id": "BANK-1",
            "bank_account_code": "OPER",
            "bank_account_name": "Operating",
            "currency": "USD",
            "gl_account_code": "9999",
            "status": "Active",
        }
    )
    write_erp_csv(data_root / "bank_accounts.csv", [row], BANK_ACCOUNT_FIELDS)
    finding = diagnostic_by_code(service, "ACCTCFG_CASH_BANK_ACCOUNT_GL")
    assert finding["status"] == "Invalid Configuration"
    assert finding["severity"] == "Hard Blocker"


def test_missing_inventory_asset_account_creates_finding(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    service: AccountingConfigurationService = accounting_services["service"]
    row = base_record(ITEM_FIELDS)
    row.update(
        {
            "item_id": "ITEM-1",
            "item_number": "ITEM-100",
            "item_name": "Tracked Item",
            "item_type": "Inventory",
            "track_inventory": "true",
            "status": "Active",
        }
    )
    write_erp_csv(data_root / "items.csv", [row], ITEM_FIELDS)
    finding = diagnostic_by_code(service, "ACCTCFG_INV_ITEM_INVENTORY_ASSET")
    assert finding["severity"] == "Hard Blocker"
    assert finding["status"] == "Needs Configuration"


def test_invalid_inventory_adjustment_posting_rule_creates_finding(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    service: AccountingConfigurationService = accounting_services["service"]
    write_posting_rules(
        data_root,
        [posting_rule("INV_ADJ_IN", "Inventory", "Inventory Adjustment Increase", credit="9999")],
    )
    finding = diagnostic_by_code(service, "ACCTCFG_INV_ADJUSTMENT_GAIN")
    assert finding["severity"] == "Hard Blocker"
    assert finding["status"] == "Invalid Configuration"


def test_fixed_asset_account_gaps_create_findings(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    service: AccountingConfigurationService = accounting_services["service"]
    asset = base_record(FIXED_ASSET_FIELDS)
    asset.update(
        {
            "asset_id": "FXA-1",
            "asset_number": "FA-100",
            "asset_name": "Press",
            "capitalization_status": "Capitalized",
            "status": "Active",
            "asset_account_code": "1600",
            "depreciation_expense_account_code": "6000",
            "gain_loss_account_code": "4300",
        }
    )
    disposal = base_record(FIXED_ASSET_DISPOSAL_FIELDS)
    disposal.update(
        {
            "fixed_asset_disposal_id": "FAD-1",
            "disposal_number": "FAD-100",
            "asset_id": "FXA-1",
            "asset_number": "FA-100",
            "asset_name": "Press",
            "status": "Posted",
            "asset_account_code": "1600",
            "accumulated_depreciation_account_code": "1700",
            "cash_or_receivable_account_code": "1000",
        }
    )
    write_erp_csv(data_root / "fixed_assets.csv", [asset], FIXED_ASSET_FIELDS)
    write_erp_csv(data_root / "fixed_asset_disposals.csv", [disposal], FIXED_ASSET_DISPOSAL_FIELDS)
    accum = diagnostic_by_code(service, "ACCTCFG_FA_ACCUM_DEPRECIATION")
    gain_loss_findings = diagnostics_by_code(service, "ACCTCFG_FA_DISPOSAL_GAIN_LOSS")
    assert accum["severity"] == "Hard Blocker"
    assert any(finding["severity"] == "Hard Blocker" for finding in gain_loss_findings)


def test_posting_rule_resolver_returns_mapping_and_missing_gracefully(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    service: AccountingConfigurationService = accounting_services["service"]
    write_posting_rules(
        data_root,
        [posting_rule("AP_INV", "Accounts Payable", "AP Invoice", credit="2000", accounting_event="AP Invoice Liability")],
    )
    resolved = service.posting_rule_resolver(
        module="Accounts Payable",
        workflow="AP Invoice",
        source_document_type="AP Invoice",
        accounting_event="AP Invoice Liability",
    )
    missing = service.posting_rule_resolver(module="General Ledger", workflow="No Match")
    assert resolved["matched"] is True
    assert resolved["account_mappings"][0]["account_code"] == "2000"
    assert missing["matched"] is False


def test_close_readiness_surfaces_accounting_configuration_blockers(accounting_services: dict[str, Any]) -> None:
    close_service: FinancialCloseService = accounting_services["close_service"]
    readiness = close_service.period_close_readiness_helper("2026", "PER-2026-01")
    check = next(item for item in readiness["checks"] if item["check_code"] == "ACCTCFG_HARD_BLOCKERS")
    assert check["severity"] == "Hard Blocker"
    assert check["record_count"] > 0


def test_analytics_taxonomy_includes_accounting_configuration(accounting_services: dict[str, Any]) -> None:
    analytics_service: ERPAnalyticsReadinessService = accounting_services["analytics_service"]
    taxonomy = analytics_service.event_taxonomy()
    workflows = {entry["workflow"] for entry in taxonomy["entries"]}
    assert taxonomy["version"] == "ERP-15-02"
    assert "Accounting Configuration Diagnostics" in workflows


def test_rbac_allows_controller_diagnostics_and_denies_auditor(accounting_services: dict[str, Any]) -> None:
    client = TestClient(app)
    allowed = client.post(
        "/api/erp/admin/accounting-configuration/diagnostics/commit",
        json={"diagnostic_run_number": "ACD-RBAC-OK", "actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    denied = client.post(
        "/api/erp/admin/accounting-configuration/diagnostics/commit",
        json={"diagnostic_run_number": "ACD-RBAC-DENIED", "actor": "auditor@example.com"},
        headers={**role_headers("Auditor"), "X-Confirm-Generation": "true"},
    )
    unknown = client.post(
        "/api/erp/admin/accounting-configuration/diagnostics/commit",
        json={"diagnostic_run_number": "ACD-RBAC-UNKNOWN", "actor": "unknown@example.com"},
        headers={**role_headers("Unknown Role"), "X-Confirm-Generation": "true"},
    )
    assert allowed.status_code == 200
    assert denied.status_code == 403
    assert denied.json()["detail"]["permission"] == "accounting.configuration.run"
    assert unknown.status_code == 403


def test_subledger_exception_helper_adds_diagnostic_check_code() -> None:
    exception = SubledgerPostingService._exception(
        "missing_posting_rule",
        "Hard Error",
        "AP liability posting rule is missing.",
        "Create an Active Accounts Payable/AP Invoice posting rule.",
    )
    assert exception["diagnostic_check_code"] == "ACCTCFG_AP_INVOICE_LIABILITY"
    assert "ACCTCFG_AP_INVOICE_LIABILITY" in exception["recommended_remediation"]


def test_remediation_templates_and_empty_lists_return_200(accounting_services: dict[str, Any]) -> None:
    client = TestClient(app)
    templates = client.get("/api/erp/admin/accounting-configuration/posting-rule-templates")
    runs = client.get("/api/erp/admin/accounting-configuration/remediation-runs")
    actions = client.get("/api/erp/admin/accounting-configuration/remediation-actions")
    assert templates.status_code == 200
    assert templates.json()["count"] >= 18
    assert any(item["template_name"] == "AP Invoice Liability" for item in templates.json()["templates"])
    assert runs.status_code == 200
    assert runs.json()["remediation_runs"] == []
    assert actions.status_code == 200
    assert actions.json()["remediation_actions"] == []


def test_generate_remediation_preview_does_not_mutate_data(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    response = TestClient(app).post(
        "/api/erp/admin/accounting-configuration/remediation-runs/preview",
        json={"remediation_run_number": "ACR-PREVIEW", "module": "Accounts Payable", "workflow": "AP Invoice", "actor": "controller@example.com"},
        headers=role_headers("Controller"),
    )
    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is True
    assert not (data_root / "accounting_remediation_runs.csv").exists()
    assert not (data_root / "accounting_remediation_actions.csv").exists()


def test_generate_remediation_commit_requires_confirm_generation_header(accounting_services: dict[str, Any]) -> None:
    response = TestClient(app).post(
        "/api/erp/admin/accounting-configuration/remediation-runs/commit",
        json={"remediation_run_number": "ACR-NOCONFIRM", "module": "Accounts Payable", "workflow": "AP Invoice", "actor": "controller@example.com"},
        headers=role_headers("Controller"),
    )
    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"


def test_generate_remediation_commit_writes_run_actions_and_audit(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    operations_path: Path = accounting_services["operations_path"]
    response = TestClient(app).post(
        "/api/erp/admin/accounting-configuration/remediation-runs/commit",
        json={"remediation_run_number": "ACR-COMMIT", "module": "Accounts Payable", "workflow": "AP Invoice", "actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    runs = read_erp_csv(data_root / "accounting_remediation_runs.csv")
    actions = read_erp_csv(data_root / "accounting_remediation_actions.csv")
    operations = read_workflow_operations(operations_path)
    assert runs[0]["remediation_run_number"] == "ACR-COMMIT"
    assert actions[0]["check_code"] == "ACCTCFG_AP_INVOICE_LIABILITY"
    assert operations[-1]["workflow"] == "Accounting Configuration Remediation"
    assert operations[-1]["permission_checked"] == "accounting.remediation.generate"


def test_remediation_plan_contains_ap_ar_inventory_and_fixed_asset_actions(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    service: AccountingConfigurationService = accounting_services["service"]
    item = base_record(ITEM_FIELDS)
    item.update({"item_id": "ITEM-1", "item_number": "ITEM-100", "track_inventory": "true", "status": "Active"})
    disposal = base_record(FIXED_ASSET_DISPOSAL_FIELDS)
    disposal.update(
        {
            "fixed_asset_disposal_id": "FAD-1",
            "disposal_number": "FAD-100",
            "status": "Posted",
            "asset_account_code": "1600",
            "accumulated_depreciation_account_code": "1700",
            "cash_or_receivable_account_code": "1000",
        }
    )
    write_erp_csv(data_root / "items.csv", [item], ITEM_FIELDS)
    write_erp_csv(data_root / "fixed_asset_disposals.csv", [disposal], FIXED_ASSET_DISPOSAL_FIELDS)
    preview = service.preview_generate_remediation_plan(
        AccountingRemediationGenerateRequest(remediation_run_number="ACR-MAP", actor="controller@example.com")
    )
    codes = {action["check_code"] for action in preview["preview"]["actions"]}
    assert "ACCTCFG_AP_INVOICE_LIABILITY" in codes
    assert "ACCTCFG_AR_INVOICE_RECEIVABLE" in codes
    assert "ACCTCFG_INV_ITEM_INVENTORY_ASSET" in codes
    assert "ACCTCFG_FA_DISPOSAL_GAIN_LOSS" in codes


def test_apply_remediation_preview_does_not_mutate_posting_rules(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    client = TestClient(app)
    create_remediation_run(client, "ACR-APPLY-PREVIEW", account_code="2000")
    run = read_erp_csv(data_root / "accounting_remediation_runs.csv")[0]
    action = read_erp_csv(data_root / "accounting_remediation_actions.csv")[0]
    before = read_erp_csv(data_root / "posting_rules.csv")
    response = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{run['remediation_run_id']}/apply/preview",
        json={"actor": "erp.admin@example.com", "account_selections": {action["remediation_action_id"]: "2000"}},
        headers=role_headers("ERP Admin"),
    )
    assert response.status_code == 200
    assert read_erp_csv(data_root / "posting_rules.csv") == before


def test_apply_remediation_commit_requires_confirm_generation_header(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    client = TestClient(app)
    create_remediation_run(client, "ACR-APPLY-NOCONFIRM", account_code="2000")
    run = read_erp_csv(data_root / "accounting_remediation_runs.csv")[0]
    action = read_erp_csv(data_root / "accounting_remediation_actions.csv")[0]
    response = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{run['remediation_run_id']}/apply/commit",
        json={"actor": "erp.admin@example.com", "account_selections": {action["remediation_action_id"]: "2000"}},
        headers=role_headers("ERP Admin"),
    )
    assert response.status_code == 409


def test_apply_remediation_commit_creates_posting_rule_and_marks_applied(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    client = TestClient(app)
    create_remediation_run(client, "ACR-APPLY", account_code="2000")
    run = read_erp_csv(data_root / "accounting_remediation_runs.csv")[0]
    action = read_erp_csv(data_root / "accounting_remediation_actions.csv")[0]
    response = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{run['remediation_run_id']}/apply/commit",
        json={"actor": "erp.admin@example.com", "account_selections": {action["remediation_action_id"]: "2000"}},
        headers={**role_headers("ERP Admin"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    rules = read_erp_csv(data_root / "posting_rules.csv")
    actions = read_erp_csv(data_root / "accounting_remediation_actions.csv")
    runs = read_erp_csv(data_root / "accounting_remediation_runs.csv")
    assert rules[0]["rule_code"] == "AP_INVOICE_LIABILITY"
    assert rules[0]["credit_account_code"] == "2000"
    assert actions[0]["action_status"] == "Applied"
    assert runs[0]["status"] == "Applied"


def test_apply_remediation_rejects_duplicate_posting_rule_code(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    client = TestClient(app)
    create_remediation_run(client, "ACR-DUPLICATE", account_code="2000")
    run = read_erp_csv(data_root / "accounting_remediation_runs.csv")[0]
    action = read_erp_csv(data_root / "accounting_remediation_actions.csv")[0]
    write_posting_rules(
        data_root,
        [
            posting_rule(
                "AP_INVOICE_LIABILITY",
                "Accounts Payable",
                "AP Invoice",
                credit="2000",
                source_document_type="AP Invoice",
                accounting_event="AP Invoice Liability",
            )
        ],
    )
    response = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{run['remediation_run_id']}/apply/commit",
        json={"actor": "erp.admin@example.com", "account_selections": {action["remediation_action_id"]: "2000"}},
        headers={**role_headers("ERP Admin"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 422
    assert any(error["code"] == "duplicate" for error in response.json()["detail"]["errors"])


def test_partially_applied_remediation_run_cannot_be_applied_again(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    client = TestClient(app)
    created = client.post(
        "/api/erp/admin/accounting-configuration/remediation-runs/commit",
        json={"remediation_run_number": "ACR-PARTIAL", "module": "Accounts Payable", "actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert created.status_code == 200
    run = read_erp_csv(data_root / "accounting_remediation_runs.csv")[0]
    actions = read_erp_csv(data_root / "accounting_remediation_actions.csv")
    assert len(actions) > 1
    first, second = actions[0], actions[1]
    applied = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{run['remediation_run_id']}/apply/commit",
        json={
            "actor": "erp.admin@example.com",
            "selected_action_ids": [first["remediation_action_id"]],
            "account_selections": {first["remediation_action_id"]: "2000"},
        },
        headers={**role_headers("ERP Admin"), "X-Confirm-Generation": "true"},
    )
    assert applied.status_code == 200
    assert read_erp_csv(data_root / "accounting_remediation_runs.csv")[0]["status"] == "Partially Applied"
    rejected = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{run['remediation_run_id']}/apply/commit",
        json={
            "actor": "erp.admin@example.com",
            "selected_action_ids": [second["remediation_action_id"]],
            "account_selections": {second["remediation_action_id"]: "1000"},
        },
        headers={**role_headers("ERP Admin"), "X-Confirm-Generation": "true"},
    )
    assert rejected.status_code == 422
    assert any(error["code"] == "invalid_transition" for error in rejected.json()["detail"]["errors"])


def test_apply_remediation_rejects_missing_invalid_and_nonposting_accounts(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    client = TestClient(app)
    create_remediation_run(client, "ACR-MISSING")
    run = read_erp_csv(data_root / "accounting_remediation_runs.csv")[0]
    action = read_erp_csv(data_root / "accounting_remediation_actions.csv")[0]
    missing = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{run['remediation_run_id']}/apply/commit",
        json={"actor": "erp.admin@example.com"},
        headers={**role_headers("ERP Admin"), "X-Confirm-Generation": "true"},
    )
    invalid = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{run['remediation_run_id']}/apply/commit",
        json={"actor": "erp.admin@example.com", "account_selections": {action["remediation_action_id"]: "NOPE"}},
        headers={**role_headers("ERP Admin"), "X-Confirm-Generation": "true"},
    )
    nonposting = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{run['remediation_run_id']}/apply/commit",
        json={"actor": "erp.admin@example.com", "account_selections": {action["remediation_action_id"]: "9998"}},
        headers={**role_headers("ERP Admin"), "X-Confirm-Generation": "true"},
    )
    assert missing.status_code == 422
    assert invalid.status_code == 422
    assert nonposting.status_code == 422


def test_skip_and_cancel_remediation_states(accounting_services: dict[str, Any]) -> None:
    data_root: Path = accounting_services["data_root"]
    client = TestClient(app)
    create_remediation_run(client, "ACR-SKIP")
    action = read_erp_csv(data_root / "accounting_remediation_actions.csv")[0]
    skipped = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-actions/{action['remediation_action_id']}/skip/commit",
        json={"actor": "erp.admin@example.com"},
        headers={**role_headers("ERP Admin"), "X-Confirm-Generation": "true"},
    )
    assert skipped.status_code == 200
    assert read_erp_csv(data_root / "accounting_remediation_actions.csv")[0]["action_status"] == "Skipped"
    create_remediation_run(client, "ACR-CANCEL")
    cancel_run = next(row for row in read_erp_csv(data_root / "accounting_remediation_runs.csv") if row["remediation_run_number"] == "ACR-CANCEL")
    canceled = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{cancel_run['remediation_run_id']}/cancel/commit",
        json={"actor": "erp.admin@example.com"},
        headers={**role_headers("ERP Admin"), "X-Confirm-Generation": "true"},
    )
    assert canceled.status_code == 200
    assert next(row for row in read_erp_csv(data_root / "accounting_remediation_runs.csv") if row["remediation_run_number"] == "ACR-CANCEL")["status"] == "Canceled"
    immutable = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{cancel_run['remediation_run_id']}/cancel/commit",
        json={"actor": "erp.admin@example.com"},
        headers={**role_headers("ERP Admin"), "X-Confirm-Generation": "true"},
    )
    assert immutable.status_code == 422


def test_remediation_rbac_and_analytics(accounting_services: dict[str, Any]) -> None:
    client = TestClient(app)
    allowed = client.post(
        "/api/erp/admin/accounting-configuration/remediation-runs/commit",
        json={"remediation_run_number": "ACR-RBAC", "module": "Accounts Payable", "workflow": "AP Invoice", "actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    action = allowed.json()["result_summary"]["actions"][0]
    denied = client.post(
        f"/api/erp/admin/accounting-configuration/remediation-runs/{action['remediation_run_id']}/apply/commit",
        json={"actor": "auditor@example.com", "account_selections": {action["remediation_action_id"]: "2000"}},
        headers={**role_headers("Auditor"), "X-Confirm-Generation": "true"},
    )
    taxonomy = accounting_services["analytics_service"].event_taxonomy()
    workflows = {entry["workflow"] for entry in taxonomy["entries"]}
    assert allowed.status_code == 200
    assert denied.status_code == 403
    assert denied.json()["detail"]["permission"] == "accounting.remediation.apply"
    assert taxonomy["version"] == "ERP-15-02"
    assert "Accounting Configuration Remediation" in workflows


def test_subledger_exception_exposes_remediation_template_flag() -> None:
    exception = SubledgerPostingService._exception(
        "missing_posting_rule",
        "Hard Error",
        "AP liability posting rule is missing.",
        "Create an Active Accounts Payable/AP Invoice posting rule.",
    )
    record = SubledgerPostingService()._exception_record(
        "RUN-1",
        {"source_document_type": "AP Invoice", "source_document_id": "AP-1", "source_document_number": "AP-100"},
        exception,
        "controller@example.com",
    )
    assert record["remediation_template_available"] == "true"


def create_remediation_run(client: TestClient, run_number: str, *, account_code: str = "") -> None:
    account_selections = {"ACCTCFG_AP_INVOICE_LIABILITY": account_code} if account_code else {}
    response = client.post(
        "/api/erp/admin/accounting-configuration/remediation-runs/commit",
        json={
            "remediation_run_number": run_number,
            "module": "Accounts Payable",
            "workflow": "AP Invoice",
            "actor": "controller@example.com",
            "account_selections": account_selections,
        },
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
