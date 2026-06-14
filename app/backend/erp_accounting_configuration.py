"""Accounting configuration diagnostics and posting-rule resolution."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_admin_config import (
    POSTING_RULE_ACCOUNT_FIELDS,
    AdminConfigRecordRequest,
    AdminConfigService,
)
from app.backend.erp_cash_management import BANK_ACCOUNT_FIELDS
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS, ChartOfAccountsService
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
DEFAULT_ACTOR = "erp.admin@example.com"


class AccountingDiagnosticsRequest(BaseModel):
    diagnostic_run_number: str = ""
    module: str = ""
    workflow: str = ""
    source_document_type: str = ""
    actor: str = DEFAULT_ACTOR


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
        admin_config_service: AdminConfigService | None = None,
        accounts_service: ChartOfAccountsService | None = None,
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

    def preview_run(self, request: AccountingDiagnosticsRequest) -> dict[str, Any]:
        run_number = self._run_number(request.diagnostic_run_number)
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
            result_summary=summary,
            timestamp=timestamp,
        )
        operation_id = audit_event["operation_id"]
        for row in diagnostics:
            row["source_operation_id"] = operation_id
        self._write_persisted([*self._read_persisted(), *diagnostics])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"summary": summary, "diagnostics": diagnostics},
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

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Administration",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="accounting_configuration_diagnostic",
            record_id=record_id,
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
