"""Accounting configuration diagnostics and posting-rule resolution."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.backend.erp_admin_config import (
    CONFIG_DEFINITIONS,
    POSTING_RULE_ACCOUNT_FIELDS,
    AdminConfigRecordRequest,
    AdminConfigService,
)
from app.backend.erp_cash_management import BANK_ACCOUNT_FIELDS
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS, ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_fixed_asset_lifecycle import FIXED_ASSET_DISPOSAL_FIELDS
from app.backend.erp_fixed_assets import FIXED_ASSET_FIELDS
from app.backend.erp_inventory import ITEM_FIELDS
from app.backend.erp_workflow import (
    ERP_DATA_ROOT,
    WORKFLOW_OPERATIONS_PATH,
    WorkflowContext,
    append_audit_event,
    build_commit_response,
    build_preview_response,
    create_audit_event,
    enforce_confirm_generation_header,
    normalize_timestamp,
    read_erp_csv,
    read_erp_json,
    validation_error,
    write_erp_csv,
)

ACCOUNTING_CONFIGURATION_DIAGNOSTIC_FIELDS = [
    "accounting_diagnostic_id",
    "diagnostic_run_number",
    "module",
    "domain",
    "workflow",
    "source_document_type",
    "accounting_event",
    "severity",
    "status",
    "check_code",
    "check_name",
    "required_account_role",
    "configured_account_code",
    "configured_account_name",
    "account_valid",
    "issue_summary",
    "recommended_remediation",
    "evidence_reference",
    "created_at",
    "created_by",
    "source_workflow",
    "source_operation_id",
]

DIAGNOSTIC_SEVERITIES = {"Pass", "Warning", "Hard Blocker"}
DIAGNOSTIC_STATUSES = {"Ready", "Needs Configuration", "Invalid Configuration", "Not Applicable"}
SOURCE_WORKFLOW = "Accounting Configuration Diagnostics"
REMEDIATION_WORKFLOW = "Accounting Configuration Remediation"
DIAGNOSTICS_SEQUENCE_CODE = "ACCOUNTING_DIAGNOSTICS_RUN"
REMEDIATION_SEQUENCE_CODE = "REMEDIATION_RUN"
DEFAULT_ACTOR = "erp.admin@example.com"

ACCOUNTING_REMEDIATION_RUN_FIELDS = [
    "remediation_run_id",
    "remediation_run_number",
    "diagnostic_run_number",
    "status",
    "source_diagnostic_count",
    "proposed_action_count",
    "applied_action_count",
    "skipped_action_count",
    "validation_error_count",
    "hard_blocker_count_before",
    "hard_blocker_count_after",
    "warning_count_before",
    "warning_count_after",
    "readiness_status_before",
    "readiness_status_after",
    "notes",
    "applied_at",
    "applied_by",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

ACCOUNTING_REMEDIATION_ACTION_FIELDS = [
    "remediation_action_id",
    "remediation_run_id",
    "diagnostic_id",
    "check_code",
    "module",
    "workflow",
    "source_document_type",
    "accounting_event",
    "action_type",
    "target_config_type",
    "target_record_id",
    "target_rule_code",
    "account_role",
    "proposed_account_code",
    "proposed_account_name",
    "current_account_code",
    "validation_status",
    "action_status",
    "issue_summary",
    "recommended_remediation",
    "applied_at",
    "applied_by",
    "created_at",
    "created_by",
    "source_workflow",
    "source_operation_id",
]

REMEDIATION_RUN_STATUSES = {"Draft", "Ready", "Applied", "Partially Applied", "Failed", "Canceled"}
REMEDIATION_ACTION_STATUSES = {"Proposed", "Ready", "Applied", "Skipped", "Failed"}
IMMUTABLE_REMEDIATION_RUN_STATUSES = {"Applied", "Failed", "Canceled"}

DEFAULT_POSTING_RULE_TEMPLATES = [
    {
        "template_code": "AP_INVOICE_LIABILITY",
        "template_name": "AP Invoice Liability",
        "module": "Accounts Payable",
        "workflow": "AP Invoice",
        "source_document_type": "AP Invoice",
        "accounting_event": "AP Invoice Liability",
        "required_account_roles": ["credit_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "AP_INVOICE_LIABILITY",
        "remediation_guidance": "Create an Active AP Invoice posting rule with an AP liability credit account.",
        "check_codes": ["ACCTCFG_AP_INVOICE_LIABILITY"],
    },
    {
        "template_code": "AP_PAYMENT_CASH",
        "template_name": "AP Payment Cash Disbursement",
        "module": "Accounts Payable",
        "workflow": "AP Payment Run",
        "source_document_type": "AP Payment Run",
        "accounting_event": "AP Payment Cash Disbursement",
        "required_account_roles": ["credit_account_code"],
        "optional_account_roles": ["debit_account_code"],
        "recommended_rule_code": "AP_PAYMENT_CASH",
        "remediation_guidance": "Create an Active AP Payment Run posting rule with a cash credit account.",
        "check_codes": ["ACCTCFG_AP_PAYMENT_CASH", "ACCTCFG_AP_PAYMENT_LIABILITY"],
    },
    {
        "template_code": "AR_INVOICE_RECEIVABLE",
        "template_name": "AR Invoice Receivable",
        "module": "Accounts Receivable",
        "workflow": "AR Invoice",
        "source_document_type": "AR Invoice",
        "accounting_event": "AR Invoice Receivable",
        "required_account_roles": ["debit_account_code"],
        "optional_account_roles": ["credit_account_code"],
        "recommended_rule_code": "AR_INVOICE_RECEIVABLE",
        "remediation_guidance": "Create an Active AR Invoice posting rule with an AR control debit account.",
        "check_codes": ["ACCTCFG_AR_INVOICE_RECEIVABLE"],
    },
    {
        "template_code": "AR_REVENUE",
        "template_name": "AR Revenue",
        "module": "Accounts Receivable",
        "workflow": "AR Invoice",
        "source_document_type": "AR Invoice",
        "accounting_event": "AR Revenue",
        "required_account_roles": ["credit_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "AR_REVENUE",
        "remediation_guidance": "Configure a default AR revenue account where invoice line revenue accounts are not enough.",
        "check_codes": ["ACCTCFG_AR_REVENUE"],
    },
    {
        "template_code": "CASH_RECEIPT",
        "template_name": "Cash Receipt",
        "module": "Accounts Receivable",
        "workflow": "Cash Receipt",
        "source_document_type": "Cash Receipt",
        "accounting_event": "Cash Receipt",
        "required_account_roles": ["debit_account_code", "credit_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "AR_CASH_RECEIPT",
        "remediation_guidance": "Create an Active Cash Receipt posting rule with cash debit and AR control credit accounts.",
        "check_codes": ["ACCTCFG_AR_CASH_RECEIPT_CASH", "ACCTCFG_AR_CASH_RECEIPT_CONTROL"],
    },
    {
        "template_code": "UNAPPLIED_CASH",
        "template_name": "Unapplied Cash",
        "module": "Accounts Receivable",
        "workflow": "Cash Receipt",
        "source_document_type": "Cash Receipt",
        "accounting_event": "Unapplied Cash",
        "required_account_roles": ["control_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "AR_UNAPPLIED_CASH",
        "remediation_guidance": "Configure an unapplied cash control account for future unapplied receipt handling.",
        "check_codes": ["ACCTCFG_AR_UNAPPLIED_CASH"],
    },
    {
        "template_code": "CASH_LEDGER_RECEIPT",
        "template_name": "Cash Ledger Receipt",
        "module": "Cash Management",
        "workflow": "Cash Ledger",
        "source_document_type": "Cash Ledger Entry",
        "accounting_event": "Cash Ledger Receipt",
        "required_account_roles": ["debit_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "CASH_LEDGER_RECEIPT",
        "remediation_guidance": "Configure a cash ledger receipt default account for source entries that do not supply accounts.",
        "check_codes": ["ACCTCFG_CASH_LEDGER_RECEIPT"],
    },
    {
        "template_code": "CASH_LEDGER_DISBURSEMENT",
        "template_name": "Cash Ledger Disbursement",
        "module": "Cash Management",
        "workflow": "Cash Ledger",
        "source_document_type": "Cash Ledger Entry",
        "accounting_event": "Cash Ledger Disbursement",
        "required_account_roles": ["credit_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "CASH_LEDGER_DISBURSEMENT",
        "remediation_guidance": "Configure a cash ledger disbursement default account for source entries that do not supply accounts.",
        "check_codes": ["ACCTCFG_CASH_LEDGER_DISBURSEMENT"],
    },
    {
        "template_code": "INVENTORY_RECEIPT",
        "template_name": "Inventory Receipt",
        "module": "Inventory",
        "workflow": "Inventory Receipt",
        "source_document_type": "Inventory Transaction",
        "accounting_event": "Inventory Receipt",
        "required_account_roles": ["credit_account_code"],
        "optional_account_roles": ["debit_account_code"],
        "recommended_rule_code": "INVENTORY_RECEIPT",
        "remediation_guidance": "Configure Inventory Receipt clearing and asset account defaults.",
        "check_codes": ["ACCTCFG_INV_RECEIPT", "ACCTCFG_INV_ITEM_INVENTORY_ASSET", "ACCTCFG_INV_ITEM_PURCHASE_CLEARING"],
    },
    {
        "template_code": "INVENTORY_ISSUE",
        "template_name": "Inventory Issue",
        "module": "Inventory",
        "workflow": "Inventory Issue",
        "source_document_type": "Inventory Transaction",
        "accounting_event": "Inventory Issue",
        "required_account_roles": ["debit_account_code"],
        "optional_account_roles": ["credit_account_code"],
        "recommended_rule_code": "INVENTORY_ISSUE",
        "remediation_guidance": "Configure Inventory Issue COGS and asset account defaults.",
        "check_codes": ["ACCTCFG_INV_ISSUE", "ACCTCFG_INV_ITEM_COGS"],
    },
    {
        "template_code": "INVENTORY_ADJUSTMENT_GAIN",
        "template_name": "Inventory Adjustment Gain",
        "module": "Inventory",
        "workflow": "Inventory Adjustment Increase",
        "source_document_type": "Inventory Transaction",
        "accounting_event": "Inventory Adjustment Gain",
        "required_account_roles": ["credit_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "INVENTORY_ADJUSTMENT_GAIN",
        "remediation_guidance": "Configure an inventory adjustment gain account.",
        "check_codes": ["ACCTCFG_INV_ADJUSTMENT_GAIN"],
    },
    {
        "template_code": "INVENTORY_ADJUSTMENT_LOSS",
        "template_name": "Inventory Adjustment Loss",
        "module": "Inventory",
        "workflow": "Inventory Adjustment Decrease",
        "source_document_type": "Inventory Transaction",
        "accounting_event": "Inventory Adjustment Loss",
        "required_account_roles": ["debit_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "INVENTORY_ADJUSTMENT_LOSS",
        "remediation_guidance": "Configure an inventory adjustment loss account.",
        "check_codes": ["ACCTCFG_INV_ADJUSTMENT_LOSS"],
    },
    {
        "template_code": "FA_CAPITALIZATION",
        "template_name": "Fixed Asset Capitalization",
        "module": "Fixed Assets",
        "workflow": "Asset Register",
        "source_document_type": "Fixed Asset",
        "accounting_event": "Asset Capitalization",
        "required_account_roles": ["debit_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "FA_CAPITALIZATION",
        "remediation_guidance": "Configure a fixed asset capitalization default account.",
        "check_codes": ["ACCTCFG_FA_ASSET_COST"],
    },
    {
        "template_code": "FA_DEPRECIATION_EXPENSE",
        "template_name": "Depreciation Expense",
        "module": "Fixed Assets",
        "workflow": "Depreciation Schedule",
        "source_document_type": "Fixed Asset Depreciation Schedule",
        "accounting_event": "Depreciation Expense",
        "required_account_roles": ["debit_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "FA_DEPRECIATION_EXPENSE",
        "remediation_guidance": "Configure a depreciation expense debit account.",
        "check_codes": ["ACCTCFG_FA_DEPRECIATION_EXPENSE", "ACCTCFG_FA_DEPRECIATION_EXPENSE_ASSET"],
    },
    {
        "template_code": "FA_ACCUM_DEPRECIATION",
        "template_name": "Accumulated Depreciation",
        "module": "Fixed Assets",
        "workflow": "Depreciation Schedule",
        "source_document_type": "Fixed Asset Depreciation Schedule",
        "accounting_event": "Accumulated Depreciation",
        "required_account_roles": ["credit_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "FA_ACCUM_DEPRECIATION",
        "remediation_guidance": "Configure an accumulated depreciation credit account.",
        "check_codes": ["ACCTCFG_FA_ACCUM_DEPRECIATION_RULE", "ACCTCFG_FA_ACCUM_DEPRECIATION"],
    },
    {
        "template_code": "FA_DISPOSAL_GAIN",
        "template_name": "Asset Disposal Gain",
        "module": "Fixed Assets",
        "workflow": "Asset Disposals",
        "source_document_type": "Fixed Asset Disposal",
        "accounting_event": "Disposal Gain",
        "required_account_roles": ["gain_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "FA_DISPOSAL_GAIN",
        "remediation_guidance": "Configure a disposal gain account.",
        "check_codes": ["ACCTCFG_FA_DISPOSAL_GAIN", "ACCTCFG_FA_DISPOSAL_GAIN_LOSS"],
    },
    {
        "template_code": "FA_DISPOSAL_LOSS",
        "template_name": "Asset Disposal Loss",
        "module": "Fixed Assets",
        "workflow": "Asset Disposals",
        "source_document_type": "Fixed Asset Disposal",
        "accounting_event": "Disposal Loss",
        "required_account_roles": ["loss_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "FA_DISPOSAL_LOSS",
        "remediation_guidance": "Configure a disposal loss account.",
        "check_codes": ["ACCTCFG_FA_DISPOSAL_LOSS", "ACCTCFG_FA_DISPOSAL_GAIN_LOSS"],
    },
    {
        "template_code": "FA_DISPOSAL_PROCEEDS",
        "template_name": "Asset Disposal Proceeds",
        "module": "Fixed Assets",
        "workflow": "Asset Disposals",
        "source_document_type": "Fixed Asset Disposal",
        "accounting_event": "Disposal Proceeds Cash/Receivable",
        "required_account_roles": ["cash_account_code"],
        "optional_account_roles": [],
        "recommended_rule_code": "FA_DISPOSAL_PROCEEDS",
        "remediation_guidance": "Configure a disposal proceeds cash or receivable account.",
        "check_codes": ["ACCTCFG_FA_DISPOSAL_PROCEEDS", "ACCTCFG_FA_DISPOSAL_CASH_RECEIVABLE"],
    },
]


class AccountingDiagnosticsRequest(BaseModel):
    diagnostic_run_number: str = ""
    module: str = ""
    workflow: str = ""
    source_document_type: str = ""
    actor: str = DEFAULT_ACTOR


class AccountingRemediationAccountSelection(BaseModel):
    remediation_action_id: str = ""
    check_code: str = ""
    account_role: str = ""
    proposed_account_code: str = ""


class AccountingRemediationGenerateRequest(BaseModel):
    remediation_run_number: str = ""
    diagnostic_run_number: str = ""
    module: str = ""
    workflow: str = ""
    source_document_type: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR
    account_selections: dict[str, str] = Field(default_factory=dict)
    action_account_updates: list[AccountingRemediationAccountSelection] = Field(default_factory=list)


class AccountingRemediationApplyRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    notes: str = ""
    selected_action_ids: list[str] = Field(default_factory=list)
    account_selections: dict[str, str] = Field(default_factory=dict)
    action_account_updates: list[AccountingRemediationAccountSelection] = Field(default_factory=list)


class AccountingRemediationActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    notes: str = ""


@dataclass(frozen=True)
class AccountingCheck:
    check_code: str
    check_name: str
    module: str
    domain: str
    workflow: str
    source_document_type: str
    accounting_event: str
    account_role: str
    account_field: str
    required: bool
    evidence_reference: str
    remediation: str


POSTING_RULE_CHECKS = [
    AccountingCheck("ACCTCFG_AP_INVOICE_LIABILITY", "AP Invoice Liability", "Accounts Payable", "Accounts Payable", "AP Invoice", "AP Invoice", "AP Invoice Liability", "credit_account_code", "credit_account_code", True, "data/erp/posting_rules.csv", "Create an Active Accounts Payable/AP Invoice posting rule with an AP liability credit account."),
    AccountingCheck("ACCTCFG_AP_PAYMENT_CASH", "AP Payment Cash Disbursement", "Accounts Payable", "Accounts Payable", "AP Payment Run", "AP Payment Run", "AP Payment Cash Disbursement", "credit_account_code", "credit_account_code", True, "data/erp/posting_rules.csv", "Create an Active Accounts Payable/AP Payment Run posting rule with a cash credit account."),
    AccountingCheck("ACCTCFG_AP_PAYMENT_LIABILITY", "AP Payment Liability Offset", "Accounts Payable", "Accounts Payable", "AP Payment Run", "AP Payment Run", "AP Payment Liability Offset", "debit_account_code", "debit_account_code", True, "data/erp/posting_rules.csv", "Create an Active Accounts Payable/AP Payment Run posting rule with an AP liability debit account."),
    AccountingCheck("ACCTCFG_AP_DISCOUNT_VARIANCE", "AP Discount or Variance Placeholder", "Accounts Payable", "Accounts Payable", "AP Payment Run", "AP Payment Run", "AP Discount or Variance", "offset_account_code", "offset_account_code", False, "data/erp/posting_rules.csv", "Configure an AP discount or variance account when payment discount accounting is introduced."),
    AccountingCheck("ACCTCFG_AR_INVOICE_RECEIVABLE", "AR Invoice Receivable", "Accounts Receivable", "Accounts Receivable", "AR Invoice", "AR Invoice", "AR Invoice Receivable", "debit_account_code", "debit_account_code", True, "data/erp/posting_rules.csv", "Create an Active Accounts Receivable/AR Invoice posting rule with an AR control debit account."),
    AccountingCheck("ACCTCFG_AR_REVENUE", "AR Revenue Default", "Accounts Receivable", "Accounts Receivable", "AR Invoice", "AR Invoice", "AR Revenue", "credit_account_code", "credit_account_code", False, "data/erp/posting_rules.csv", "Configure a default AR revenue credit account or maintain invoice-line revenue accounts."),
    AccountingCheck("ACCTCFG_AR_CASH_RECEIPT_CASH", "Cash Receipt Cash", "Accounts Receivable", "Accounts Receivable", "Cash Receipt", "Cash Receipt", "Cash Receipt", "debit_account_code", "debit_account_code", True, "data/erp/posting_rules.csv", "Create an Active Accounts Receivable/Cash Receipt posting rule with a cash debit account."),
    AccountingCheck("ACCTCFG_AR_CASH_RECEIPT_CONTROL", "Cash Receipt AR Control", "Accounts Receivable", "Accounts Receivable", "Cash Receipt", "Cash Receipt", "Cash Receipt", "credit_account_code", "credit_account_code", True, "data/erp/posting_rules.csv", "Create an Active Accounts Receivable/Cash Receipt posting rule with an AR control credit account."),
    AccountingCheck("ACCTCFG_AR_UNAPPLIED_CASH", "Unapplied Cash Placeholder", "Accounts Receivable", "Accounts Receivable", "Cash Receipt", "Cash Receipt", "Unapplied Cash", "control_account_code", "control_account_code", False, "data/erp/posting_rules.csv", "Configure an unapplied cash account for future unapplied receipt posting."),
    AccountingCheck("ACCTCFG_CASH_LEDGER_RECEIPT", "Cash Ledger Receipt", "Cash Management", "Cash Management", "Cash Ledger", "Cash Ledger Entry", "Cash Ledger Receipt", "debit_account_code", "debit_account_code", False, "data/erp/posting_rules.csv", "Configure Cash Ledger receipt defaults when source entries do not supply accounts."),
    AccountingCheck("ACCTCFG_CASH_LEDGER_DISBURSEMENT", "Cash Ledger Disbursement", "Cash Management", "Cash Management", "Cash Ledger", "Cash Ledger Entry", "Cash Ledger Disbursement", "credit_account_code", "credit_account_code", False, "data/erp/posting_rules.csv", "Configure Cash Ledger disbursement defaults when source entries do not supply accounts."),
    AccountingCheck("ACCTCFG_CASH_LEDGER_ADJUSTMENT", "Cash Ledger Adjustment", "Cash Management", "Cash Management", "Cash Ledger", "Cash Ledger Entry", "Cash Ledger Adjustment", "offset_account_code", "offset_account_code", False, "data/erp/posting_rules.csv", "Configure Cash Ledger adjustment defaults when adjustment source entries are introduced."),
    AccountingCheck("ACCTCFG_CASH_TRANSFER", "Cash Transfer Placeholder", "Cash Management", "Cash Management", "Cash Ledger", "Cash Ledger Entry", "Cash Transfer", "clearing_account_code", "clearing_account_code", False, "data/erp/posting_rules.csv", "Configure cash transfer clearing when transfer accounting is introduced."),
    AccountingCheck("ACCTCFG_INV_RECEIPT", "Inventory Receipt", "Inventory", "Inventory", "Inventory Receipt", "Inventory Transaction", "Inventory Receipt", "credit_account_code", "credit_account_code", True, "data/erp/posting_rules.csv", "Configure an Inventory Receipt credit or clearing account."),
    AccountingCheck("ACCTCFG_INV_ISSUE", "Inventory Issue", "Inventory", "Inventory", "Inventory Issue", "Inventory Transaction", "Inventory Issue", "debit_account_code", "debit_account_code", True, "data/erp/posting_rules.csv", "Configure an Inventory Issue debit or COGS account."),
    AccountingCheck("ACCTCFG_INV_ADJUSTMENT_GAIN", "Inventory Adjustment Gain", "Inventory", "Inventory", "Inventory Adjustment Increase", "Inventory Transaction", "Inventory Adjustment Gain", "credit_account_code", "credit_account_code", True, "data/erp/posting_rules.csv", "Configure an Inventory Adjustment Increase credit account."),
    AccountingCheck("ACCTCFG_INV_ADJUSTMENT_LOSS", "Inventory Adjustment Loss", "Inventory", "Inventory", "Inventory Adjustment Decrease", "Inventory Transaction", "Inventory Adjustment Loss", "debit_account_code", "debit_account_code", True, "data/erp/posting_rules.csv", "Configure an Inventory Adjustment Decrease debit account."),
    AccountingCheck("ACCTCFG_FA_DEPRECIATION_EXPENSE", "Depreciation Expense", "Fixed Assets", "Fixed Assets", "Depreciation Schedule", "Fixed Asset Depreciation Schedule", "Depreciation Expense", "debit_account_code", "debit_account_code", True, "data/erp/posting_rules.csv", "Configure a Fixed Assets/Depreciation Schedule debit expense account."),
    AccountingCheck("ACCTCFG_FA_ACCUM_DEPRECIATION_RULE", "Accumulated Depreciation Rule", "Fixed Assets", "Fixed Assets", "Depreciation Schedule", "Fixed Asset Depreciation Schedule", "Accumulated Depreciation", "credit_account_code", "credit_account_code", True, "data/erp/posting_rules.csv", "Configure a Fixed Assets/Depreciation Schedule accumulated depreciation credit account."),
    AccountingCheck("ACCTCFG_FA_DISPOSAL_COST", "Asset Disposal Cost", "Fixed Assets", "Fixed Assets", "Asset Disposals", "Fixed Asset Disposal", "Asset Disposal Cost", "loss_account_code", "loss_account_code", False, "data/erp/posting_rules.csv", "Configure a disposal cost/loss account for future standardized disposal mapping."),
    AccountingCheck("ACCTCFG_FA_DISPOSAL_GAIN", "Disposal Gain", "Fixed Assets", "Fixed Assets", "Asset Disposals", "Fixed Asset Disposal", "Disposal Gain", "gain_account_code", "gain_account_code", False, "data/erp/posting_rules.csv", "Configure a disposal gain account or maintain asset/disposal gain-loss accounts."),
    AccountingCheck("ACCTCFG_FA_DISPOSAL_LOSS", "Disposal Loss", "Fixed Assets", "Fixed Assets", "Asset Disposals", "Fixed Asset Disposal", "Disposal Loss", "loss_account_code", "loss_account_code", False, "data/erp/posting_rules.csv", "Configure a disposal loss account or maintain asset/disposal gain-loss accounts."),
    AccountingCheck("ACCTCFG_FA_DISPOSAL_PROCEEDS", "Disposal Proceeds Cash/Receivable", "Fixed Assets", "Fixed Assets", "Asset Disposals", "Fixed Asset Disposal", "Disposal Proceeds Cash/Receivable", "cash_account_code", "cash_account_code", False, "data/erp/posting_rules.csv", "Configure disposal proceeds cash/receivable defaults or maintain disposal records."),
    AccountingCheck("ACCTCFG_GL_SUSPENSE", "Suspense/Error Account Placeholder", "General Ledger", "General Ledger", "Journal Entries", "Journal Entry", "Suspense/Error Account", "offset_account_code", "offset_account_code", False, "data/erp/posting_rules.csv", "Configure a suspense/error account only if the organization uses suspense handling."),
    AccountingCheck("ACCTCFG_GL_CURRENT_EARNINGS", "Current Earnings Placeholder", "General Ledger", "General Ledger", "Financial Statements", "Financial Statement", "Retained or Current Earnings", "control_account_code", "control_account_code", False, "data/erp/posting_rules.csv", "Configure retained/current earnings mapping before future close automation."),
]


class AccountingConfigurationService:
    def __init__(
        self,
        *,
        diagnostics_path: Path = ERP_DATA_ROOT / "accounting_configuration_diagnostics.csv",
        accounts_path: Path = ERP_DATA_ROOT / "chart_of_accounts.csv",
        bank_accounts_path: Path = ERP_DATA_ROOT / "bank_accounts.csv",
        items_path: Path = ERP_DATA_ROOT / "items.csv",
        fixed_assets_path: Path = ERP_DATA_ROOT / "fixed_assets.csv",
        fixed_asset_disposals_path: Path = ERP_DATA_ROOT / "fixed_asset_disposals.csv",
        remediation_runs_path: Path = ERP_DATA_ROOT / "accounting_remediation_runs.csv",
        remediation_actions_path: Path = ERP_DATA_ROOT / "accounting_remediation_actions.csv",
        posting_rule_templates_path: Path = ERP_DATA_ROOT / "posting_rule_templates.json",
        admin_config_service: AdminConfigService | None = None,
        accounts_service: ChartOfAccountsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.diagnostics_path = diagnostics_path
        self.accounts_path = accounts_path
        self.bank_accounts_path = bank_accounts_path
        self.items_path = items_path
        self.fixed_assets_path = fixed_assets_path
        self.fixed_asset_disposals_path = fixed_asset_disposals_path
        self.admin_config_service = admin_config_service or AdminConfigService(accounts_path=accounts_path, workflow_operations_path=workflow_operations_path)
        self.accounts_service = accounts_service or ChartOfAccountsService(accounts_path=accounts_path, workflow_operations_path=workflow_operations_path)
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            admin_config_service=self.admin_config_service,
            accounts_path=accounts_path,
            workflow_operations_path=workflow_operations_path,
        )
        self.remediation_runs_path = (
            self.admin_config_service.data_root / "accounting_remediation_runs.csv"
            if remediation_runs_path == ERP_DATA_ROOT / "accounting_remediation_runs.csv"
            else remediation_runs_path
        )
        self.remediation_actions_path = (
            self.admin_config_service.data_root / "accounting_remediation_actions.csv"
            if remediation_actions_path == ERP_DATA_ROOT / "accounting_remediation_actions.csv"
            else remediation_actions_path
        )
        self.posting_rule_templates_path = (
            self.admin_config_service.data_root / "posting_rule_templates.json"
            if posting_rule_templates_path == ERP_DATA_ROOT / "posting_rule_templates.json"
            else posting_rule_templates_path
        )
        self.workflow_operations_path = workflow_operations_path

    def diagnostics(
        self,
        *,
        module: str = "",
        workflow: str = "",
        source_document_type: str = "",
        severity: str = "",
        status: str = "",
    ) -> dict[str, Any]:
        filters = {
            "module": module.strip(),
            "workflow": workflow.strip(),
            "source_document_type": source_document_type.strip(),
            "severity": severity.strip(),
            "status": status.strip(),
        }
        diagnostics = self._filtered(self._build_diagnostics(diagnostic_run_number="ACD-LIVE", actor=DEFAULT_ACTOR), filters)
        return {
            "status": "ok",
            "diagnostics": diagnostics,
            "count": len(diagnostics),
            "summary": self._summary(diagnostics, "ACD-LIVE"),
            "filters_applied": filters,
            "persisted_count": len(self._read_persisted()),
        }

    def coverage(
        self,
        *,
        module: str = "",
        workflow: str = "",
        source_document_type: str = "",
    ) -> dict[str, Any]:
        diagnostics = self.diagnostics(module=module, workflow=workflow, source_document_type=source_document_type)["diagnostics"]
        grouped: dict[str, dict[str, Any]] = {}
        for item in diagnostics:
            key = item["module"] or "Unassigned"
            current = grouped.setdefault(
                key,
                {
                    "module": key,
                    "check_count": 0,
                    "pass_count": 0,
                    "warning_count": 0,
                    "hard_blocker_count": 0,
                    "readiness_status": "Ready",
                    "workflows": set(),
                },
            )
            current["check_count"] += 1
            current["workflows"].add(item["workflow"])
            if item["severity"] == "Pass":
                current["pass_count"] += 1
            elif item["severity"] == "Warning":
                current["warning_count"] += 1
            elif item["severity"] == "Hard Blocker":
                current["hard_blocker_count"] += 1
        rows = []
        for row in grouped.values():
            row["readiness_status"] = "Blocked" if row["hard_blocker_count"] else "Warning" if row["warning_count"] else "Ready"
            row["workflows_checked"] = sorted(row.pop("workflows"))
            rows.append(row)
        rows.sort(key=lambda item: item["module"])
        return {
            "status": "ok",
            "coverage": rows,
            "module_count": len(rows),
            "summary": self._summary(diagnostics, "ACD-LIVE"),
        }

    def posting_rule_resolver(
        self,
        *,
        module: str = "",
        workflow: str = "",
        source_document_type: str = "",
        accounting_event: str = "",
    ) -> dict[str, Any]:
        rule = self.admin_config_service.get_posting_rule(module, workflow, source_document_type, accounting_event)
        accounts = self._accounts_by_code()
        mappings = []
        if rule:
            for field in POSTING_RULE_ACCOUNT_FIELDS:
                code = rule.get(field, "")
                if not code:
                    continue
                account = accounts.get(code.lower())
                mappings.append(
                    {
                        "account_role": field,
                        "account_code": code,
                        "account_name": (account or {}).get("account_name", ""),
                        "account_valid": self._account_valid(account),
                    }
                )
        return {
            "status": "ok",
            "matched": rule is not None,
            "module": module,
            "workflow": workflow,
            "source_document_type": source_document_type,
            "accounting_event": accounting_event,
            "posting_rule": rule,
            "account_mappings": mappings,
            "message": "Posting rule resolved." if rule else "No Active posting rule matched the requested setup.",
        }

    def remediation_runs(self, *, status: str = "", remediation_run_number: str = "") -> dict[str, Any]:
        runs = self._read_remediation_runs()
        if status:
            runs = [row for row in runs if row.get("status", "").lower() == status.lower()]
        if remediation_run_number:
            runs = [row for row in runs if row.get("remediation_run_number", "").lower() == remediation_run_number.lower()]
        runs.sort(key=lambda row: (row.get("created_at", ""), row.get("remediation_run_number", "")), reverse=True)
        return {"status": "ok", "remediation_runs": runs, "count": len(runs), "summary": self._remediation_runs_summary(runs)}

    def remediation_actions(
        self,
        *,
        remediation_run_id: str = "",
        check_code: str = "",
        action_status: str = "",
    ) -> dict[str, Any]:
        actions = self._read_remediation_actions()
        if remediation_run_id:
            actions = [row for row in actions if row.get("remediation_run_id", "") == remediation_run_id]
        if check_code:
            actions = [row for row in actions if row.get("check_code", "").lower() == check_code.lower()]
        if action_status:
            actions = [row for row in actions if row.get("action_status", "").lower() == action_status.lower()]
        return {"status": "ok", "remediation_actions": actions, "count": len(actions)}

    def posting_rule_templates(self) -> dict[str, Any]:
        templates = self._posting_rule_templates()
        return {"status": "ok", "templates": templates, "count": len(templates)}

    def preview_generate_remediation_plan(self, request: AccountingRemediationGenerateRequest) -> dict[str, Any]:
        plan = self._build_remediation_plan(request)
        context = self._remediation_context("GENERATE_REMEDIATION_PLAN", plan["run"]["remediation_run_id"])
        return build_preview_response(
            context=context,
            request_summary=request.model_dump(),
            preview_payload=plan,
            impact_summary={
                "persistence": [str(self.remediation_runs_path), str(self.remediation_actions_path)],
                "audit_event": "will_append_on_commit" if not plan["validation_errors"] else "not_applicable",
            },
            validation_errors=plan["validation_errors"],
        )

    def commit_generate_remediation_plan(
        self,
        request: AccountingRemediationGenerateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="GENERATE_REMEDIATION_PLAN")
        preview = self.preview_generate_remediation_plan(request)
        if not preview["validation"]["valid"]:
            raise HTTPException(status_code=422, detail={"status": "validation_failed", "errors": preview["validation"]["errors"]})
        timestamp = normalize_timestamp()
        plan = preview["preview"]
        run = {**plan["run"], "created_at": timestamp, "created_by": plan["actor"], "updated_at": timestamp, "updated_by": plan["actor"]}
        actions = [{**action, "created_at": timestamp, "created_by": plan["actor"]} for action in plan["actions"]]
        context = self._remediation_context("GENERATE_REMEDIATION_PLAN", run["remediation_run_id"])
        audit_event = create_audit_event(
            context=context,
            actor=plan["actor"],
            status_before="Previewed",
            status_after=run["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                **self._remediation_result_summary(run, actions),
                "numbering_sequence_code": plan.get("numbering_sequence", {}).get("sequence_code", ""),
                "generated_document_number": plan.get("numbering_sequence", {}).get("document_number", ""),
            },
            timestamp=timestamp,
        )
        run["source_operation_id"] = audit_event["operation_id"]
        for action in actions:
            action["source_operation_id"] = audit_event["operation_id"]
        self._write_remediation_runs([*self._read_remediation_runs(), run])
        self._write_remediation_actions([*self._read_remediation_actions(), *actions])
        numbering = self._consume_numbering_sequence(preview, plan["actor"], audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "run": run,
                "actions": actions,
                "summary": self._remediation_result_summary(run, actions),
                "numbering_sequence": numbering,
            },
        )

    def preview_apply_remediation_plan(self, remediation_run_id: str, request: AccountingRemediationApplyRequest) -> dict[str, Any]:
        run, actions = self._run_and_actions(remediation_run_id)
        updated_actions = self._actions_with_requested_accounts(actions, request)
        validation_errors = self._validate_apply(run, updated_actions, request.selected_action_ids)
        selected_actions = self._selected_actions(updated_actions, request.selected_action_ids)
        context = self._remediation_context("APPLY_REMEDIATION_PLAN", remediation_run_id)
        return build_preview_response(
            context=context,
            request_summary={**request.model_dump(), "remediation_run_id": remediation_run_id},
            preview_payload={
                "run": run,
                "actions": selected_actions,
                "posting_rule_updates": self._posting_rule_updates_preview(selected_actions),
                "summary": self._apply_preview_summary(run, selected_actions),
            },
            impact_summary={
                "persistence": [str(self.remediation_runs_path), str(self.remediation_actions_path), str(self.admin_config_service.data_root / "posting_rules.csv")],
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def commit_apply_remediation_plan(
        self,
        remediation_run_id: str,
        request: AccountingRemediationApplyRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="APPLY_REMEDIATION_PLAN")
        preview = self.preview_apply_remediation_plan(remediation_run_id, request)
        if not preview["validation"]["valid"]:
            raise HTTPException(status_code=422, detail={"status": "validation_failed", "errors": preview["validation"]["errors"]})
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        run, persisted_actions = self._run_and_actions(remediation_run_id)
        updated_actions = self._actions_with_requested_accounts(persisted_actions, request)
        selected_ids = {action["remediation_action_id"] for action in self._selected_actions(updated_actions, request.selected_action_ids)}
        posting_rules = self._read_posting_rules()
        posting_rule_fields = CONFIG_DEFINITIONS["posting-rules"].fields
        applied_actions = []
        for action in updated_actions:
            if action["remediation_action_id"] not in selected_ids or action.get("action_status") == "Skipped":
                continue
            posting_rules, target_record_id = self._apply_posting_rule_action(posting_rules, action, actor, timestamp)
            action["target_record_id"] = target_record_id
            action["action_status"] = "Applied"
            action["validation_status"] = "Ready"
            action["applied_at"] = timestamp
            action["applied_by"] = actor
            applied_actions.append(action)
        self._write_posting_rules(posting_rules, posting_rule_fields)
        after_diagnostics = self._build_diagnostics(diagnostic_run_number=f"{run['remediation_run_number']}-AFTER", actor=actor)
        after_summary = self._summary(after_diagnostics, f"{run['remediation_run_number']}-AFTER")
        run = {
            **run,
            "status": self._run_status_after_apply(updated_actions),
            "applied_action_count": str(sum(1 for item in updated_actions if item.get("action_status") == "Applied")),
            "skipped_action_count": str(sum(1 for item in updated_actions if item.get("action_status") == "Skipped")),
            "validation_error_count": "0",
            "hard_blocker_count_after": str(after_summary["hard_blocker_count"]),
            "warning_count_after": str(after_summary["warning_count"]),
            "readiness_status_after": self._readiness_status(after_summary),
            "notes": request.notes or run.get("notes", ""),
            "applied_at": timestamp,
            "applied_by": actor,
            "updated_at": timestamp,
            "updated_by": actor,
        }
        context = self._remediation_context("APPLY_REMEDIATION_PLAN", remediation_run_id)
        result_summary = self._remediation_result_summary(run, updated_actions)
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=preview["preview"]["run"]["status"],
            status_after=run["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        run["source_operation_id"] = audit_event["operation_id"]
        applied_target_ids = {action.get("target_record_id", "") for action in updated_actions if action["remediation_action_id"] in selected_ids}
        posting_rules = [
            {
                **rule,
                "source_operation_id": audit_event["operation_id"] if rule.get("posting_rule_id", "") in applied_target_ids else rule.get("source_operation_id", ""),
                "source_workflow": REMEDIATION_WORKFLOW if rule.get("posting_rule_id", "") in applied_target_ids else rule.get("source_workflow", ""),
            }
            for rule in posting_rules
        ]
        self._write_posting_rules(posting_rules, posting_rule_fields)
        for action in updated_actions:
            if action["remediation_action_id"] in selected_ids:
                action["source_operation_id"] = audit_event["operation_id"]
        self._upsert_remediation_run(run)
        self._replace_remediation_actions(remediation_run_id, updated_actions)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"run": run, "actions": updated_actions, "applied_actions": applied_actions, "summary": result_summary},
        )

    def preview_skip_remediation_action(self, remediation_action_id: str, request: AccountingRemediationActionRequest) -> dict[str, Any]:
        action = self._get_action(remediation_action_id)
        run = self._get_run(action["remediation_run_id"])
        errors = self._validate_mutable_run(run)
        if action.get("action_status") in {"Applied", "Skipped", "Failed"}:
            errors.append(validation_error(field="action_status", code="immutable", message="Applied, Skipped, and Failed actions cannot be skipped again."))
        context = self._remediation_context("SKIP_REMEDIATION_ACTION", run["remediation_run_id"])
        return build_preview_response(
            context=context,
            request_summary={**request.model_dump(), "remediation_action_id": remediation_action_id},
            preview_payload={"run": run, "action": {**action, "action_status": "Skipped"}},
            impact_summary={"persistence": str(self.remediation_actions_path), "audit_event": "will_append_on_commit" if not errors else "not_applicable"},
            validation_errors=errors,
        )

    def commit_skip_remediation_action(
        self,
        remediation_action_id: str,
        request: AccountingRemediationActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="SKIP_REMEDIATION_ACTION")
        preview = self.preview_skip_remediation_action(remediation_action_id, request)
        if not preview["validation"]["valid"]:
            raise HTTPException(status_code=422, detail={"status": "validation_failed", "errors": preview["validation"]["errors"]})
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        action = preview["preview"]["action"]
        run, actions = self._run_and_actions(action["remediation_run_id"])
        for item in actions:
            if item["remediation_action_id"] == remediation_action_id:
                item.update({"action_status": "Skipped", "applied_at": timestamp, "applied_by": actor})
        run = {
            **run,
            "status": self._run_status_after_apply(actions),
            "skipped_action_count": str(sum(1 for item in actions if item.get("action_status") == "Skipped")),
            "updated_at": timestamp,
            "updated_by": actor,
        }
        context = self._remediation_context("SKIP_REMEDIATION_ACTION", run["remediation_run_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=preview["preview"]["run"]["status"],
            status_after=run["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._remediation_result_summary(run, actions),
            timestamp=timestamp,
        )
        run["source_operation_id"] = audit_event["operation_id"]
        for item in actions:
            if item["remediation_action_id"] == remediation_action_id:
                item["source_operation_id"] = audit_event["operation_id"]
        self._upsert_remediation_run(run)
        self._replace_remediation_actions(run["remediation_run_id"], actions)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"run": run, "actions": actions})

    def preview_cancel_remediation_run(self, remediation_run_id: str, request: AccountingRemediationActionRequest) -> dict[str, Any]:
        run, actions = self._run_and_actions(remediation_run_id)
        errors = self._validate_mutable_run(run)
        if run.get("status") not in {"Draft", "Ready"}:
            errors.append(validation_error(field="status", code="invalid_transition", message="Only Draft or Ready remediation runs may be canceled."))
        context = self._remediation_context("CANCEL_REMEDIATION_RUN", remediation_run_id)
        return build_preview_response(
            context=context,
            request_summary={**request.model_dump(), "remediation_run_id": remediation_run_id},
            preview_payload={"run": {**run, "status": "Canceled"}, "actions": actions},
            impact_summary={"persistence": str(self.remediation_runs_path), "audit_event": "will_append_on_commit" if not errors else "not_applicable"},
            validation_errors=errors,
        )

    def commit_cancel_remediation_run(
        self,
        remediation_run_id: str,
        request: AccountingRemediationActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CANCEL_REMEDIATION_RUN")
        preview = self.preview_cancel_remediation_run(remediation_run_id, request)
        if not preview["validation"]["valid"]:
            raise HTTPException(status_code=422, detail={"status": "validation_failed", "errors": preview["validation"]["errors"]})
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        original_run = self._get_run(remediation_run_id)
        run = {**preview["preview"]["run"], "updated_at": timestamp, "updated_by": actor}
        actions = preview["preview"]["actions"]
        context = self._remediation_context("CANCEL_REMEDIATION_RUN", remediation_run_id)
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=original_run.get("status", ""),
            status_after="Canceled",
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._remediation_result_summary(run, actions),
            timestamp=timestamp,
        )
        run["source_operation_id"] = audit_event["operation_id"]
        self._upsert_remediation_run(run)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"run": run, "actions": actions})

    def preview_run(self, request: AccountingDiagnosticsRequest) -> dict[str, Any]:
        numbering = self._resolve_document_number(
            request.diagnostic_run_number,
            sequence_code=DIAGNOSTICS_SEQUENCE_CODE,
            document_type="Accounting Diagnostics Run",
            fallback_default=self._run_number(request.diagnostic_run_number),
        )
        run_number = numbering["document_number"]
        diagnostics = self._filtered(
            self._build_diagnostics(diagnostic_run_number=run_number, actor=request.actor or DEFAULT_ACTOR),
            {
                "module": request.module.strip(),
                "workflow": request.workflow.strip(),
                "source_document_type": request.source_document_type.strip(),
                "severity": "",
                "status": "",
            },
        )
        validation_errors = []
        if not run_number:
            validation_errors.append(validation_error(field="diagnostic_run_number", code="required", message="Diagnostic run number is required."))
        context = self._context("RUN_ACCOUNTING_CONFIGURATION_DIAGNOSTICS", run_number)
        return build_preview_response(
            context=context,
            request_summary={**request.model_dump(), "diagnostic_run_number": run_number},
            preview_payload={
                "diagnostic_run_number": run_number,
                "diagnostics": diagnostics,
                "summary": self._summary(diagnostics, run_number),
                "numbering_sequence": numbering["numbering_sequence"],
            },
            impact_summary={
                "persistence": str(self.diagnostics_path),
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def commit_run(
        self,
        request: AccountingDiagnosticsRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="RUN_ACCOUNTING_CONFIGURATION_DIAGNOSTICS")
        preview = self.preview_run(request)
        if not preview["validation"]["valid"]:
            raise HTTPException(status_code=422, detail={"status": "validation_failed", "errors": preview["validation"]["errors"]})
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context("RUN_ACCOUNTING_CONFIGURATION_DIAGNOSTICS", preview["record_id"])
        diagnostics = [
            {
                **row,
                "created_at": timestamp,
                "created_by": actor,
                "source_operation_id": "",
            }
            for row in preview["preview"]["diagnostics"]
        ]
        summary = self._summary(diagnostics, preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="Previewed",
            status_after="Persisted",
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                **summary,
                "numbering_sequence_code": preview["preview"].get("numbering_sequence", {}).get("sequence_code", ""),
                "generated_document_number": preview["preview"].get("numbering_sequence", {}).get("document_number", ""),
            },
            timestamp=timestamp,
        )
        operation_id = audit_event["operation_id"]
        for row in diagnostics:
            row["source_operation_id"] = operation_id
        self._write_persisted([*self._read_persisted(), *diagnostics])
        numbering = self._consume_numbering_sequence(preview, actor, operation_id)
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"summary": summary, "diagnostics": diagnostics, "numbering_sequence": numbering},
        )

    def accounting_configuration_close_readiness_helper(self) -> dict[str, Any]:
        diagnostics = self._build_diagnostics(diagnostic_run_number="ACD-CLOSE", actor=DEFAULT_ACTOR)
        summary = self._summary(diagnostics, "ACD-CLOSE")
        return {"diagnostics": diagnostics, **summary}

    def _build_diagnostics(self, *, diagnostic_run_number: str, actor: str) -> list[dict[str, Any]]:
        diagnostics: list[dict[str, Any]] = []
        for check in POSTING_RULE_CHECKS:
            diagnostics.append(self._posting_rule_diagnostic(check, diagnostic_run_number, actor))
        diagnostics.extend(self._bank_account_diagnostics(diagnostic_run_number, actor))
        diagnostics.extend(self._item_account_diagnostics(diagnostic_run_number, actor))
        diagnostics.extend(self._fixed_asset_account_diagnostics(diagnostic_run_number, actor))
        diagnostics.append(
            self._diagnostic(
                diagnostic_run_number=diagnostic_run_number,
                actor=actor,
                module="Inventory",
                domain="Inventory",
                workflow="Inventory Transfer",
                source_document_type="Inventory Transaction",
                accounting_event="Inventory Transfer No-Impact",
                check_code="ACCTCFG_INV_TRANSFER_NO_IMPACT",
                check_name="Inventory Transfer No-Impact",
                account_role="inventory_asset_account_code",
                severity="Pass",
                status="Ready",
                issue_summary="Same-account inventory transfers are documented as No GL Impact and linked as Skipped by Subledger Posting.",
                recommended_remediation="No posting rule is required unless transfer accounting is expanded to warehouse-specific clearing.",
                evidence_reference="Subledger Posting Workbench",
            )
        )
        return diagnostics

    def _posting_rule_diagnostic(self, check: AccountingCheck, run_number: str, actor: str) -> dict[str, Any]:
        rule = self.admin_config_service.get_posting_rule(
            check.module,
            check.workflow,
            check.source_document_type,
            check.accounting_event,
        )
        if not rule:
            return self._diagnostic(
                diagnostic_run_number=run_number,
                actor=actor,
                module=check.module,
                domain=check.domain,
                workflow=check.workflow,
                source_document_type=check.source_document_type,
                accounting_event=check.accounting_event,
                check_code=check.check_code,
                check_name=check.check_name,
                account_role=check.account_role,
                severity="Hard Blocker" if check.required else "Warning",
                status="Needs Configuration",
                issue_summary=f"Active posting rule is missing for {check.module} / {check.workflow} / {check.accounting_event}.",
                recommended_remediation=check.remediation,
                evidence_reference=check.evidence_reference,
            )
        account_code = rule.get(check.account_field, "")
        if not account_code:
            return self._diagnostic(
                diagnostic_run_number=run_number,
                actor=actor,
                module=check.module,
                domain=check.domain,
                workflow=check.workflow,
                source_document_type=check.source_document_type,
                accounting_event=check.accounting_event,
                check_code=check.check_code,
                check_name=check.check_name,
                account_role=check.account_role,
                severity="Hard Blocker" if check.required else "Warning",
                status="Needs Configuration",
                issue_summary=f"{check.account_field} is not configured on posting rule {rule.get('rule_code', '')}.",
                recommended_remediation=check.remediation,
                evidence_reference=check.evidence_reference,
            )
        return self._account_diagnostic(
            diagnostic_run_number=run_number,
            actor=actor,
            module=check.module,
            domain=check.domain,
            workflow=check.workflow,
            source_document_type=check.source_document_type,
            accounting_event=check.accounting_event,
            check_code=check.check_code,
            check_name=check.check_name,
            account_role=check.account_role,
            account_code=account_code,
            evidence_reference=f"{check.evidence_reference}:{rule.get('rule_code', '')}",
            remediation=check.remediation,
        )

    def _bank_account_diagnostics(self, run_number: str, actor: str) -> list[dict[str, Any]]:
        rows = [
            {field: str(row.get(field, "")) for field in BANK_ACCOUNT_FIELDS}
            for row in read_erp_csv(self.bank_accounts_path)
            if str(row.get("status", "")) == "Active"
        ]
        if not rows:
            return [
                self._diagnostic(
                    diagnostic_run_number=run_number,
                    actor=actor,
                    module="Cash Management",
                    domain="Cash Management",
                    workflow="Bank Accounts",
                    source_document_type="Bank Account",
                    accounting_event="Bank Account GL mapping",
                    check_code="ACCTCFG_CASH_BANK_ACCOUNT_GL",
                    check_name="Bank Account GL mapping",
                    account_role="gl_account_code",
                    severity="Warning",
                    status="Needs Configuration",
                    issue_summary="No Active bank accounts are configured for cash account mapping.",
                    recommended_remediation="Create Active bank accounts with Active posting GL account mappings before cash posting volume begins.",
                    evidence_reference="data/erp/bank_accounts.csv",
                )
            ]
        return [
            self._account_diagnostic(
                diagnostic_run_number=run_number,
                actor=actor,
                module="Cash Management",
                domain="Cash Management",
                workflow="Bank Accounts",
                source_document_type="Bank Account",
                accounting_event="Bank Account GL mapping",
                check_code="ACCTCFG_CASH_BANK_ACCOUNT_GL",
                check_name=f"Bank Account GL mapping {row['bank_account_code']}",
                account_role="gl_account_code",
                account_code=row.get("gl_account_code", ""),
                evidence_reference=f"data/erp/bank_accounts.csv:{row['bank_account_id']}",
                remediation="Assign an Active posting GL account to the bank account.",
            )
            for row in rows
        ]

    def _item_account_diagnostics(self, run_number: str, actor: str) -> list[dict[str, Any]]:
        rows = [
            {field: str(row.get(field, "")) for field in ITEM_FIELDS}
            for row in read_erp_csv(self.items_path)
            if str(row.get("status", "")) == "Active" and str(row.get("track_inventory", "")).lower() in {"true", "1", "yes"}
        ]
        diagnostics: list[dict[str, Any]] = []
        for row in rows:
            diagnostics.append(
                self._account_diagnostic(
                    diagnostic_run_number=run_number,
                    actor=actor,
                    module="Inventory",
                    domain="Inventory",
                    workflow="Item Master",
                    source_document_type="Inventory Item",
                    accounting_event="Inventory Asset Account",
                    check_code="ACCTCFG_INV_ITEM_INVENTORY_ASSET",
                    check_name=f"Inventory asset account {row['item_number']}",
                    account_role="inventory_asset_account_code",
                    account_code=row.get("inventory_asset_account_code", ""),
                    evidence_reference=f"data/erp/items.csv:{row['item_id']}",
                    remediation="Assign an Active posting inventory asset account to tracked inventory items.",
                )
            )
            for field, code, name, remediation in [
                ("cogs_account_code", "ACCTCFG_INV_ITEM_COGS", "Inventory COGS account", "Assign COGS accounts where issue posting will not rely on a posting rule."),
                ("default_purchase_account_code", "ACCTCFG_INV_ITEM_PURCHASE_CLEARING", "Inventory purchase clearing account", "Assign purchase/clearing accounts where receipt posting will not rely on a posting rule."),
            ]:
                if row.get(field):
                    diagnostics.append(
                        self._account_diagnostic(
                            diagnostic_run_number=run_number,
                            actor=actor,
                            module="Inventory",
                            domain="Inventory",
                            workflow="Item Master",
                            source_document_type="Inventory Item",
                            accounting_event=name,
                            check_code=code,
                            check_name=f"{name} {row['item_number']}",
                            account_role=field,
                            account_code=row.get(field, ""),
                            evidence_reference=f"data/erp/items.csv:{row['item_id']}",
                            remediation=remediation,
                        )
                    )
        return diagnostics

    def _fixed_asset_account_diagnostics(self, run_number: str, actor: str) -> list[dict[str, Any]]:
        diagnostics: list[dict[str, Any]] = []
        assets = [
            {field: str(row.get(field, "")) for field in FIXED_ASSET_FIELDS}
            for row in read_erp_csv(self.fixed_assets_path)
            if str(row.get("status", "")) in {"Active", "Impaired", "Disposed"} or str(row.get("capitalization_status", "")) == "Capitalized"
        ]
        for row in assets:
            for field, code, name, remediation in [
                ("asset_account_code", "ACCTCFG_FA_ASSET_COST", "Asset Capitalization", "Assign an Active posting asset cost account."),
                ("accumulated_depreciation_account_code", "ACCTCFG_FA_ACCUM_DEPRECIATION", "Accumulated Depreciation", "Assign an Active posting accumulated depreciation account."),
                ("depreciation_expense_account_code", "ACCTCFG_FA_DEPRECIATION_EXPENSE_ASSET", "Depreciation Expense", "Assign an Active posting depreciation expense account."),
                ("gain_loss_account_code", "ACCTCFG_FA_DISPOSAL_GAIN_LOSS", "Disposal Gain/Loss", "Assign an Active posting disposal gain/loss account."),
            ]:
                diagnostics.append(
                    self._account_diagnostic(
                        diagnostic_run_number=run_number,
                        actor=actor,
                        module="Fixed Assets",
                        domain="Fixed Assets",
                        workflow="Asset Register",
                        source_document_type="Fixed Asset",
                        accounting_event=name,
                        check_code=code,
                        check_name=f"{name} {row['asset_number']}",
                        account_role=field,
                        account_code=row.get(field, ""),
                        evidence_reference=f"data/erp/fixed_assets.csv:{row['asset_id']}",
                        remediation=remediation,
                    )
                )
        disposals = [
            {field: str(row.get(field, "")) for field in FIXED_ASSET_DISPOSAL_FIELDS}
            for row in read_erp_csv(self.fixed_asset_disposals_path)
            if str(row.get("status", "")) == "Posted"
        ]
        for row in disposals:
            for field, code, name, remediation in [
                ("asset_account_code", "ACCTCFG_FA_DISPOSAL_ASSET_COST", "Asset Disposal Cost", "Set the disposal asset cost account."),
                ("accumulated_depreciation_account_code", "ACCTCFG_FA_DISPOSAL_ACCUM_DEPRECIATION", "Disposal Accumulated Depreciation", "Set the disposal accumulated depreciation account."),
                ("gain_loss_account_code", "ACCTCFG_FA_DISPOSAL_GAIN_LOSS", "Disposal Gain/Loss", "Set the disposal gain/loss account."),
                ("cash_or_receivable_account_code", "ACCTCFG_FA_DISPOSAL_CASH_RECEIVABLE", "Disposal Proceeds Cash/Receivable", "Set the disposal cash or receivable account when proceeds or costs are present."),
            ]:
                diagnostics.append(
                    self._account_diagnostic(
                        diagnostic_run_number=run_number,
                        actor=actor,
                        module="Fixed Assets",
                        domain="Fixed Assets",
                        workflow="Asset Disposals",
                        source_document_type="Fixed Asset Disposal",
                        accounting_event=name,
                        check_code=code,
                        check_name=f"{name} {row['disposal_number']}",
                        account_role=field,
                        account_code=row.get(field, ""),
                        evidence_reference=f"data/erp/fixed_asset_disposals.csv:{row['fixed_asset_disposal_id']}",
                        remediation=remediation,
                    )
                )
        return diagnostics

    def _account_diagnostic(
        self,
        *,
        diagnostic_run_number: str,
        actor: str,
        module: str,
        domain: str,
        workflow: str,
        source_document_type: str,
        accounting_event: str,
        check_code: str,
        check_name: str,
        account_role: str,
        account_code: str,
        evidence_reference: str,
        remediation: str,
    ) -> dict[str, Any]:
        accounts = self._accounts_by_code()
        account = accounts.get(str(account_code or "").lower())
        if not account_code:
            return self._diagnostic(
                diagnostic_run_number=diagnostic_run_number,
                actor=actor,
                module=module,
                domain=domain,
                workflow=workflow,
                source_document_type=source_document_type,
                accounting_event=accounting_event,
                check_code=check_code,
                check_name=check_name,
                account_role=account_role,
                severity="Hard Blocker",
                status="Needs Configuration",
                issue_summary=f"{account_role} is missing.",
                recommended_remediation=remediation,
                evidence_reference=evidence_reference,
            )
        if not self._account_valid(account):
            return self._diagnostic(
                diagnostic_run_number=diagnostic_run_number,
                actor=actor,
                module=module,
                domain=domain,
                workflow=workflow,
                source_document_type=source_document_type,
                accounting_event=accounting_event,
                check_code=check_code,
                check_name=check_name,
                account_role=account_role,
                account_code=account_code,
                account_name=(account or {}).get("account_name", ""),
                account_valid=False,
                severity="Hard Blocker",
                status="Invalid Configuration",
                issue_summary=f"Configured account {account_code} is missing, inactive, blocked, retired, or non-posting.",
                recommended_remediation=remediation,
                evidence_reference=evidence_reference,
            )
        return self._diagnostic(
            diagnostic_run_number=diagnostic_run_number,
            actor=actor,
            module=module,
            domain=domain,
            workflow=workflow,
            source_document_type=source_document_type,
            accounting_event=accounting_event,
            check_code=check_code,
            check_name=check_name,
            account_role=account_role,
            account_code=account_code,
            account_name=account["account_name"],
            account_valid=True,
            severity="Pass",
            status="Ready",
            issue_summary=f"Configured account {account_code} is an Active posting account.",
            recommended_remediation="No action required.",
            evidence_reference=evidence_reference,
        )

    def _diagnostic(
        self,
        *,
        diagnostic_run_number: str,
        actor: str,
        module: str,
        domain: str,
        workflow: str,
        source_document_type: str,
        accounting_event: str,
        check_code: str,
        check_name: str,
        account_role: str,
        severity: str,
        status: str,
        issue_summary: str,
        recommended_remediation: str,
        evidence_reference: str,
        account_code: str = "",
        account_name: str = "",
        account_valid: bool = False,
    ) -> dict[str, Any]:
        severity = severity if severity in DIAGNOSTIC_SEVERITIES else "Warning"
        status = status if status in DIAGNOSTIC_STATUSES else "Needs Configuration"
        return {
            "accounting_diagnostic_id": f"ACD-{self._safe_token(diagnostic_run_number)}-{self._safe_token(check_code)}-{self._safe_token(evidence_reference)}"[:120],
            "diagnostic_run_number": diagnostic_run_number,
            "module": module,
            "domain": domain,
            "workflow": workflow,
            "source_document_type": source_document_type,
            "accounting_event": accounting_event,
            "severity": severity,
            "status": status,
            "check_code": check_code,
            "check_name": check_name,
            "required_account_role": account_role,
            "configured_account_code": str(account_code or ""),
            "configured_account_name": account_name,
            "account_valid": str(bool(account_valid)).lower(),
            "issue_summary": issue_summary,
            "recommended_remediation": recommended_remediation,
            "evidence_reference": evidence_reference,
            "created_at": "",
            "created_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }

    def _summary(self, diagnostics: list[dict[str, Any]], run_number: str) -> dict[str, Any]:
        return {
            "diagnostic_run_number": run_number,
            "pass_count": sum(1 for item in diagnostics if item["severity"] == "Pass"),
            "warning_count": sum(1 for item in diagnostics if item["severity"] == "Warning"),
            "hard_blocker_count": sum(1 for item in diagnostics if item["severity"] == "Hard Blocker"),
            "modules_checked": sorted({item["module"] for item in diagnostics if item.get("module")}),
            "workflows_checked": sorted({item["workflow"] for item in diagnostics if item.get("workflow")}),
            "invalid_account_count": sum(1 for item in diagnostics if item["status"] == "Invalid Configuration"),
            "missing_rule_count": sum(1 for item in diagnostics if "posting rule is missing" in item["issue_summary"].lower()),
        }

    def _filtered(self, diagnostics: list[dict[str, Any]], filters: dict[str, str]) -> list[dict[str, Any]]:
        rows = diagnostics
        for field in ["module", "workflow", "source_document_type", "severity", "status"]:
            value = filters.get(field, "")
            if value:
                rows = [row for row in rows if row.get(field, "").lower() == value.lower()]
        return rows

    def _accounts_by_code(self) -> dict[str, dict[str, Any]]:
        return {
            row.get("account_code", "").lower(): {field: str(row.get(field, "")) for field in CHART_OF_ACCOUNTS_FIELDS}
            for row in read_erp_csv(self.accounts_path)
            if row.get("account_code")
        }

    @staticmethod
    def _account_valid(account: dict[str, Any] | None) -> bool:
        if not account:
            return False
        return account.get("status") == "Active" and str(account.get("is_posting_account", "")).strip().lower() in {"true", "1", "yes"}

    def _read_persisted(self) -> list[dict[str, Any]]:
        return [
            {field: str(row.get(field, "")) for field in ACCOUNTING_CONFIGURATION_DIAGNOSTIC_FIELDS}
            for row in read_erp_csv(self.diagnostics_path)
        ]

    def _write_persisted(self, rows: list[dict[str, Any]]) -> None:
        write_erp_csv(self.diagnostics_path, rows, ACCOUNTING_CONFIGURATION_DIAGNOSTIC_FIELDS)

    def _build_remediation_plan(self, request: AccountingRemediationGenerateRequest) -> dict[str, Any]:
        actor = request.actor or DEFAULT_ACTOR
        numbering = self._resolve_document_number(
            request.remediation_run_number,
            sequence_code=REMEDIATION_SEQUENCE_CODE,
            document_type="Remediation Run",
        )
        run_number = numbering["document_number"]
        diagnostics, diagnostic_errors = self._diagnostics_for_remediation(request)
        filters = {
            "module": request.module.strip(),
            "workflow": request.workflow.strip(),
            "source_document_type": request.source_document_type.strip(),
        }
        diagnostics = self._filtered(diagnostics, {**filters, "severity": "", "status": ""})
        actionable = [row for row in diagnostics if row.get("severity") in {"Hard Blocker", "Warning"} and row.get("status") != "Ready"]
        actions = [self._remediation_action_from_diagnostic(row, request, run_number) for row in actionable]
        actions = [action for action in actions if action]
        summary_before = self._summary(diagnostics, request.diagnostic_run_number or "ACD-LIVE")
        validation_errors = [*diagnostic_errors]
        if not run_number:
            validation_errors.append(validation_error(field="remediation_run_number", code="required", message="remediation_run_number is required."))
        if run_number and any(row["remediation_run_number"].lower() == run_number.lower() for row in self._read_remediation_runs()):
            validation_errors.append(validation_error(field="remediation_run_number", code="duplicate", message="remediation_run_number must be unique."))
        run = self._normalize_remediation_run(
            {
                "remediation_run_id": f"ACR-{self._safe_token(run_number)}",
                "remediation_run_number": run_number,
                "diagnostic_run_number": request.diagnostic_run_number.strip(),
                "status": "Ready" if actions and all(action["action_status"] == "Ready" for action in actions) else "Draft",
                "source_diagnostic_count": str(len(actionable)),
                "proposed_action_count": str(len(actions)),
                "applied_action_count": "0",
                "skipped_action_count": "0",
                "validation_error_count": str(sum(1 for action in actions if action["validation_status"] not in {"Ready", "Manual Review"})),
                "hard_blocker_count_before": str(summary_before["hard_blocker_count"]),
                "hard_blocker_count_after": str(summary_before["hard_blocker_count"]),
                "warning_count_before": str(summary_before["warning_count"]),
                "warning_count_after": str(summary_before["warning_count"]),
                "readiness_status_before": self._readiness_status(summary_before),
                "readiness_status_after": self._readiness_status(summary_before),
                "notes": request.notes,
                "created_by": actor,
                "updated_by": actor,
                "source_workflow": REMEDIATION_WORKFLOW,
            }
        )
        return {
            "actor": actor,
            "run": run,
            "actions": [self._normalize_remediation_action(action) for action in actions],
            "diagnostics": actionable,
            "templates": self._posting_rule_templates(),
            "summary": self._remediation_result_summary(run, actions),
            "numbering_sequence": numbering["numbering_sequence"],
            "validation_errors": validation_errors,
        }

    def _diagnostics_for_remediation(self, request: AccountingRemediationGenerateRequest) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        diagnostic_run_number = request.diagnostic_run_number.strip()
        if not diagnostic_run_number:
            return self._build_diagnostics(diagnostic_run_number="ACD-LIVE", actor=request.actor or DEFAULT_ACTOR), []
        persisted = [row for row in self._read_persisted() if row["diagnostic_run_number"].lower() == diagnostic_run_number.lower()]
        if not persisted:
            return [], [
                validation_error(
                    field="diagnostic_run_number",
                    code="not_found",
                    message="diagnostic_run_number must reference committed diagnostic evidence when supplied.",
                )
            ]
        return persisted, []

    def _remediation_action_from_diagnostic(
        self,
        diagnostic: dict[str, Any],
        request: AccountingRemediationGenerateRequest,
        run_number: str,
    ) -> dict[str, Any] | None:
        template = self._template_for_diagnostic(diagnostic)
        target_config_type = "posting_rule" if template else "manual_review"
        required_roles = template.get("required_account_roles", []) if template else []
        account_role = self._target_account_role(diagnostic, required_roles)
        action_id = f"ACRA-{self._safe_token(run_number)}-{self._safe_token(diagnostic.get('accounting_diagnostic_id', diagnostic.get('check_code', '')))}"[:120]
        proposed_account_code = self._selected_account_code(request, action_id, diagnostic.get("check_code", ""), account_role)
        proposed_account = self._accounts_by_code().get(proposed_account_code.lower()) if proposed_account_code else None
        validation_status = self._action_validation_status(target_config_type, account_role, proposed_account_code, proposed_account)
        existing_rule = self._rule_for_diagnostic(diagnostic)
        action_type = "update_posting_rule" if existing_rule else "create_posting_rule"
        if target_config_type != "posting_rule":
            action_type = "manual_review"
        return {
            "remediation_action_id": action_id,
            "remediation_run_id": f"ACR-{self._safe_token(run_number)}",
            "diagnostic_id": diagnostic.get("accounting_diagnostic_id", ""),
            "check_code": diagnostic.get("check_code", ""),
            "module": (template or diagnostic).get("module", ""),
            "workflow": (template or diagnostic).get("workflow", ""),
            "source_document_type": (template or diagnostic).get("source_document_type", ""),
            "accounting_event": (template or diagnostic).get("accounting_event", ""),
            "action_type": action_type,
            "target_config_type": target_config_type,
            "target_record_id": existing_rule.get("posting_rule_id", "") if existing_rule else "",
            "target_rule_code": existing_rule.get("rule_code", "") if existing_rule else (template or {}).get("recommended_rule_code", ""),
            "account_role": account_role,
            "proposed_account_code": proposed_account_code,
            "proposed_account_name": (proposed_account or {}).get("account_name", ""),
            "current_account_code": diagnostic.get("configured_account_code", ""),
            "validation_status": validation_status,
            "action_status": "Ready" if validation_status == "Ready" else "Proposed",
            "issue_summary": diagnostic.get("issue_summary", ""),
            "recommended_remediation": (template or {}).get("remediation_guidance", diagnostic.get("recommended_remediation", "")),
            "source_workflow": REMEDIATION_WORKFLOW,
        }

    def _action_validation_status(
        self,
        target_config_type: str,
        account_role: str,
        proposed_account_code: str,
        proposed_account: dict[str, Any] | None,
    ) -> str:
        if target_config_type != "posting_rule":
            return "Manual Review"
        if account_role not in POSTING_RULE_ACCOUNT_FIELDS:
            return "Manual Review"
        if not proposed_account_code:
            return "Requires Account Selection"
        if not self._account_valid(proposed_account):
            return "Invalid Account"
        return "Ready"

    def _posting_rule_templates(self) -> list[dict[str, Any]]:
        payload = read_erp_json(self.posting_rule_templates_path, default=None)
        if isinstance(payload, list):
            return [item for item in payload if isinstance(item, dict)]
        return [dict(item) for item in DEFAULT_POSTING_RULE_TEMPLATES]

    def _template_for_diagnostic(self, diagnostic: dict[str, Any]) -> dict[str, Any] | None:
        check_code = diagnostic.get("check_code", "")
        for template in self._posting_rule_templates():
            if check_code in template.get("check_codes", []):
                return template
        for template in self._posting_rule_templates():
            if (
                template.get("module", "").lower() == diagnostic.get("module", "").lower()
                and template.get("workflow", "").lower() == diagnostic.get("workflow", "").lower()
                and template.get("accounting_event", "").lower() == diagnostic.get("accounting_event", "").lower()
            ):
                return template
        return None

    def _target_account_role(self, diagnostic: dict[str, Any], required_roles: list[str]) -> str:
        diagnostic_role = diagnostic.get("required_account_role", "")
        if diagnostic_role in POSTING_RULE_ACCOUNT_FIELDS:
            return diagnostic_role
        return required_roles[0] if required_roles else diagnostic_role

    def _rule_for_diagnostic(self, diagnostic: dict[str, Any]) -> dict[str, Any]:
        evidence = diagnostic.get("evidence_reference", "")
        if "data/erp/posting_rules.csv:" not in evidence:
            return {}
        rule_code = evidence.split("data/erp/posting_rules.csv:", 1)[1].split(":", 1)[0]
        for rule in self._read_posting_rules():
            if rule.get("rule_code", "").lower() == rule_code.lower():
                return rule
        return {}

    def _selected_account_code(
        self,
        request: AccountingRemediationGenerateRequest | AccountingRemediationApplyRequest,
        action_id: str,
        check_code: str,
        account_role: str,
    ) -> str:
        for update in request.action_account_updates:
            if (
                (update.remediation_action_id and update.remediation_action_id == action_id)
                or (update.check_code and update.check_code == check_code)
                or (update.account_role and update.account_role == account_role)
            ):
                return update.proposed_account_code.strip()
        for key in [action_id, check_code, account_role]:
            if key and request.account_selections.get(key):
                return str(request.account_selections[key]).strip()
        return ""

    def _actions_with_requested_accounts(
        self,
        actions: list[dict[str, Any]],
        request: AccountingRemediationApplyRequest,
    ) -> list[dict[str, Any]]:
        updated = []
        accounts = self._accounts_by_code()
        for action in actions:
            next_action = dict(action)
            selected = self._selected_account_code(
                request,
                next_action["remediation_action_id"],
                next_action["check_code"],
                next_action["account_role"],
            )
            if selected:
                account = accounts.get(selected.lower())
                next_action["proposed_account_code"] = selected
                next_action["proposed_account_name"] = (account or {}).get("account_name", "")
            else:
                account = accounts.get(next_action.get("proposed_account_code", "").lower())
            next_action["validation_status"] = self._action_validation_status(
                next_action["target_config_type"],
                next_action["account_role"],
                next_action.get("proposed_account_code", ""),
                account,
            )
            if next_action.get("action_status") in {"Proposed", "Ready"}:
                next_action["action_status"] = "Ready" if next_action["validation_status"] == "Ready" else "Proposed"
            updated.append(self._normalize_remediation_action(next_action))
        return updated

    def _validate_apply(
        self,
        run: dict[str, Any],
        actions: list[dict[str, Any]],
        selected_action_ids: list[str],
    ) -> list[dict[str, Any]]:
        errors = self._validate_mutable_run(run)
        if run.get("status") not in {"Draft", "Ready"}:
            errors.append(validation_error(field="status", code="invalid_transition", message="Only Draft or Ready remediation runs may be applied."))
        selected_actions = self._selected_actions(actions, selected_action_ids)
        if not selected_actions:
            errors.append(validation_error(field="selected_action_ids", code="empty", message="No remediation actions are available to apply."))
        posting_rules = self._read_posting_rules()
        existing_codes = {rule.get("rule_code", "").lower(): rule for rule in posting_rules if rule.get("rule_code")}
        existing_ids = {rule.get("posting_rule_id", "") for rule in posting_rules if rule.get("posting_rule_id")}
        create_codes: set[str] = set()
        for action in selected_actions:
            if action.get("action_status") == "Skipped":
                continue
            if action.get("target_config_type") != "posting_rule":
                errors.append(validation_error(field=action["remediation_action_id"], code="manual_review", message="This action requires manual setup outside posting_rules.csv."))
                continue
            if action.get("validation_status") != "Ready":
                errors.append(validation_error(field=action["remediation_action_id"], code="account_required", message="A valid Active posting account is required before applying this action."))
            if action.get("action_type") == "create_posting_rule" and action.get("target_rule_code", "").lower() in existing_codes:
                errors.append(validation_error(field="target_rule_code", code="duplicate", message=f"Posting rule code {action.get('target_rule_code', '')} already exists."))
            if action.get("action_type") == "create_posting_rule":
                target_rule_code = action.get("target_rule_code", "").lower()
                if target_rule_code in create_codes:
                    errors.append(validation_error(field="target_rule_code", code="duplicate", message=f"Posting rule code {action.get('target_rule_code', '')} appears more than once in the selected remediation actions."))
                create_codes.add(target_rule_code)
            if action.get("action_type") == "update_posting_rule" and action.get("target_record_id", "") not in existing_ids:
                errors.append(validation_error(field="target_record_id", code="not_found", message="Update actions must target an existing posting rule."))
        return errors

    def _selected_actions(self, actions: list[dict[str, Any]], selected_action_ids: list[str]) -> list[dict[str, Any]]:
        selected = set(selected_action_ids)
        candidates = [action for action in actions if action.get("action_status") in {"Proposed", "Ready"}]
        if not selected:
            return candidates
        return [action for action in candidates if action["remediation_action_id"] in selected]

    def _posting_rule_updates_preview(self, actions: list[dict[str, Any]]) -> list[dict[str, str]]:
        return [
            {
                "action": action["action_type"],
                "rule_code": action["target_rule_code"],
                "account_role": action["account_role"],
                "proposed_account_code": action["proposed_account_code"],
            }
            for action in actions
            if action.get("target_config_type") == "posting_rule"
        ]

    def _apply_preview_summary(self, run: dict[str, Any], actions: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "remediation_run_number": run.get("remediation_run_number", ""),
            "selected_action_count": len(actions),
            "ready_action_count": sum(1 for action in actions if action.get("validation_status") == "Ready"),
            "requires_account_selection_count": sum(1 for action in actions if action.get("validation_status") == "Requires Account Selection"),
            "manual_review_count": sum(1 for action in actions if action.get("validation_status") == "Manual Review"),
        }

    def _apply_posting_rule_action(
        self,
        posting_rules: list[dict[str, Any]],
        action: dict[str, Any],
        actor: str,
        timestamp: str,
    ) -> tuple[list[dict[str, Any]], str]:
        fields = CONFIG_DEFINITIONS["posting-rules"].fields
        if action["action_type"] == "update_posting_rule":
            updated = []
            for rule in posting_rules:
                if rule.get("posting_rule_id") == action.get("target_record_id"):
                    rule = {**rule, action["account_role"]: action["proposed_account_code"], "updated_at": timestamp, "updated_by": actor}
                updated.append({field: str(rule.get(field, "")) for field in fields})
            return updated, action["target_record_id"]
        new_id = f"PR-{self._safe_token(action['target_rule_code'])}"
        record = {field: "" for field in fields}
        record.update(
            {
                "posting_rule_id": new_id,
                "rule_code": action["target_rule_code"],
                "rule_name": action["target_rule_code"].replace("_", " ").title(),
                "module": action["module"],
                "workflow": action["workflow"],
                "source_document_type": action["source_document_type"],
                "accounting_event": action["accounting_event"],
                action["account_role"]: action["proposed_account_code"],
                "priority": "50",
                "status": "Active",
                "created_at": timestamp,
                "created_by": actor,
                "updated_at": timestamp,
                "updated_by": actor,
                "source_workflow": REMEDIATION_WORKFLOW,
                "source_operation_id": "",
            }
        )
        return [*posting_rules, {field: str(record.get(field, "")) for field in fields}], new_id

    def _run_status_after_apply(self, actions: list[dict[str, Any]]) -> str:
        if not actions:
            return "Failed"
        if all(action.get("action_status") in {"Applied", "Skipped"} for action in actions):
            return "Applied" if any(action.get("action_status") == "Applied" for action in actions) else "Canceled"
        if any(action.get("action_status") == "Applied" for action in actions):
            return "Partially Applied"
        return "Ready" if all(action.get("action_status") == "Ready" for action in actions) else "Draft"

    def _readiness_status(self, summary: dict[str, Any]) -> str:
        if int(summary.get("hard_blocker_count", 0)) > 0:
            return "Blocked"
        if int(summary.get("warning_count", 0)) > 0:
            return "Warning"
        return "Ready"

    def remediation_status_by_check_code(self) -> dict[str, dict[str, Any]]:
        actions = self._read_remediation_actions()
        status_by_code: dict[str, dict[str, Any]] = {}
        for action in actions:
            check_code = action.get("check_code", "")
            if not check_code:
                continue
            status_by_code[check_code] = {
                "check_code": check_code,
                "remediation_action_id": action.get("remediation_action_id", ""),
                "remediation_run_id": action.get("remediation_run_id", ""),
                "action_status": action.get("action_status", ""),
                "validation_status": action.get("validation_status", ""),
                "target_rule_code": action.get("target_rule_code", ""),
            }
        return status_by_code

    def remediation_close_readiness_helper(self) -> dict[str, Any]:
        runs = self._read_remediation_runs()
        actions = self._read_remediation_actions()
        unresolved = [action for action in actions if action.get("action_status") in {"Proposed", "Ready", "Failed"}]
        return {
            "run_count": len(runs),
            "open_run_count": sum(1 for run in runs if run.get("status") in {"Draft", "Ready", "Partially Applied"}),
            "unresolved_action_count": len(unresolved),
            "applied_action_count": sum(1 for action in actions if action.get("action_status") == "Applied"),
            "check_codes": sorted({action.get("check_code", "") for action in unresolved if action.get("check_code")}),
        }

    def _read_remediation_runs(self) -> list[dict[str, Any]]:
        return [self._normalize_remediation_run(row) for row in read_erp_csv(self.remediation_runs_path)]

    def _write_remediation_runs(self, rows: list[dict[str, Any]]) -> None:
        write_erp_csv(self.remediation_runs_path, [self._normalize_remediation_run(row) for row in rows], ACCOUNTING_REMEDIATION_RUN_FIELDS)

    def _read_remediation_actions(self) -> list[dict[str, Any]]:
        return [self._normalize_remediation_action(row) for row in read_erp_csv(self.remediation_actions_path)]

    def _write_remediation_actions(self, rows: list[dict[str, Any]]) -> None:
        write_erp_csv(self.remediation_actions_path, [self._normalize_remediation_action(row) for row in rows], ACCOUNTING_REMEDIATION_ACTION_FIELDS)

    def _read_posting_rules(self) -> list[dict[str, Any]]:
        fields = CONFIG_DEFINITIONS["posting-rules"].fields
        return [{field: str(row.get(field, "")) for field in fields} for row in read_erp_csv(self.admin_config_service.data_root / "posting_rules.csv")]

    def _write_posting_rules(self, rows: list[dict[str, Any]], fields: list[str]) -> None:
        write_erp_csv(self.admin_config_service.data_root / "posting_rules.csv", [{field: str(row.get(field, "")) for field in fields} for row in rows], fields)

    def _run_and_actions(self, remediation_run_id: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        return self._get_run(remediation_run_id), [row for row in self._read_remediation_actions() if row["remediation_run_id"] == remediation_run_id]

    def _get_run(self, remediation_run_id: str) -> dict[str, Any]:
        for run in self._read_remediation_runs():
            if run["remediation_run_id"] == remediation_run_id:
                return run
        raise HTTPException(status_code=404, detail=f"Remediation run not found: {remediation_run_id}")

    def _get_action(self, remediation_action_id: str) -> dict[str, Any]:
        for action in self._read_remediation_actions():
            if action["remediation_action_id"] == remediation_action_id:
                return action
        raise HTTPException(status_code=404, detail=f"Remediation action not found: {remediation_action_id}")

    def _validate_mutable_run(self, run: dict[str, Any]) -> list[dict[str, Any]]:
        if run.get("status") in IMMUTABLE_REMEDIATION_RUN_STATUSES:
            return [validation_error(field="status", code="immutable", message="Applied, Failed, and Canceled remediation runs are immutable.")]
        return []

    def _upsert_remediation_run(self, run: dict[str, Any]) -> None:
        rows = self._read_remediation_runs()
        replaced = False
        next_rows = []
        for row in rows:
            if row["remediation_run_id"] == run["remediation_run_id"]:
                next_rows.append(self._normalize_remediation_run(run))
                replaced = True
            else:
                next_rows.append(row)
        if not replaced:
            next_rows.append(self._normalize_remediation_run(run))
        self._write_remediation_runs(next_rows)

    def _replace_remediation_actions(self, remediation_run_id: str, actions: list[dict[str, Any]]) -> None:
        other_actions = [row for row in self._read_remediation_actions() if row["remediation_run_id"] != remediation_run_id]
        self._write_remediation_actions([*other_actions, *actions])

    def _normalize_remediation_run(self, row: dict[str, Any]) -> dict[str, str]:
        normalized = {field: str(row.get(field, "")) for field in ACCOUNTING_REMEDIATION_RUN_FIELDS}
        if normalized["status"] not in REMEDIATION_RUN_STATUSES:
            normalized["status"] = normalized["status"] or "Draft"
        normalized["source_workflow"] = normalized["source_workflow"] or REMEDIATION_WORKFLOW
        return normalized

    def _normalize_remediation_action(self, row: dict[str, Any]) -> dict[str, str]:
        normalized = {field: str(row.get(field, "")) for field in ACCOUNTING_REMEDIATION_ACTION_FIELDS}
        if normalized["action_status"] not in REMEDIATION_ACTION_STATUSES:
            normalized["action_status"] = normalized["action_status"] or "Proposed"
        normalized["source_workflow"] = normalized["source_workflow"] or REMEDIATION_WORKFLOW
        return normalized

    def _remediation_runs_summary(self, runs: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "run_count": len(runs),
            "open_run_count": sum(1 for run in runs if run.get("status") in {"Draft", "Ready", "Partially Applied"}),
            "applied_run_count": sum(1 for run in runs if run.get("status") == "Applied"),
            "failed_run_count": sum(1 for run in runs if run.get("status") == "Failed"),
        }

    def _remediation_result_summary(self, run: dict[str, Any], actions: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "remediation_run_number": run.get("remediation_run_number", ""),
            "diagnostic_run_number": run.get("diagnostic_run_number", ""),
            "proposed_action_count": len(actions),
            "applied_action_count": sum(1 for action in actions if action.get("action_status") == "Applied"),
            "skipped_action_count": sum(1 for action in actions if action.get("action_status") == "Skipped"),
            "failed_action_count": sum(1 for action in actions if action.get("action_status") == "Failed"),
            "hard_blocker_count_before": int(run.get("hard_blocker_count_before") or 0),
            "hard_blocker_count_after": int(run.get("hard_blocker_count_after") or 0),
            "warning_count_before": int(run.get("warning_count_before") or 0),
            "warning_count_after": int(run.get("warning_count_after") or 0),
            "readiness_status_before": run.get("readiness_status_before", ""),
            "readiness_status_after": run.get("readiness_status_after", ""),
        }

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Administration",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="accounting_configuration_diagnostic",
            record_id=record_id,
        )

    def _remediation_context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Administration",
            workflow=REMEDIATION_WORKFLOW,
            action=action,
            record_type="accounting_remediation_run",
            record_id=record_id,
        )

    def _resolve_document_number(
        self,
        requested_number: str,
        *,
        sequence_code: str,
        document_type: str,
        fallback_default: str = "",
    ) -> dict[str, Any]:
        numbering = self.config_resolver_service.resolve_document_number(
            requested_number,
            sequence_code=sequence_code,
            module="Administration",
            document_type=document_type,
        )
        if numbering["document_number"] or not fallback_default:
            return numbering
        return {
            "document_number": fallback_default,
            "numbering_sequence": {
                "source": "default",
                "configured": False,
                "sequence_code": "",
                "document_number": fallback_default,
                "consumes_on_commit": False,
            },
        }

    def _consume_numbering_sequence(
        self,
        preview: dict[str, Any],
        actor: str,
        operation_id: str,
    ) -> dict[str, Any]:
        numbering = preview["preview"].get("numbering_sequence", {})
        if numbering.get("source") != "sequence":
            return {"consumed": False, "source": numbering.get("source", "manual")}
        sequence_code = numbering.get("sequence_code", "")
        source_workflow = REMEDIATION_WORKFLOW if sequence_code == REMEDIATION_SEQUENCE_CODE else SOURCE_WORKFLOW
        return self.config_resolver_service.consume_next_document_number_on_commit(
            sequence_code=sequence_code,
            expected_document_number=numbering.get("document_number", ""),
            actor=actor,
            operation_id=operation_id,
            source_workflow=source_workflow,
        )

    @staticmethod
    def _run_number(value: str) -> str:
        return str(value or "").strip() or f"ACD-{normalize_timestamp()[:10].replace('-', '')}"

    @staticmethod
    def _safe_token(value: str) -> str:
        return "".join(ch.lower() if ch.isalnum() else "-" for ch in str(value or "")).strip("-") or "diagnostic"


def posting_rule_mapping_preview(
    admin_config_service: AdminConfigService,
    request: AdminConfigRecordRequest,
) -> dict[str, Any]:
    return admin_config_service.preview_create("posting-rules", request)


def posting_rule_mapping_commit(
    admin_config_service: AdminConfigService,
    request: AdminConfigRecordRequest,
    *,
    confirmation_header: str | None,
) -> dict[str, Any]:
    return admin_config_service.commit_create("posting-rules", request, confirmation_header=confirmation_header)
