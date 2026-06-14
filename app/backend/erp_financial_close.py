"""Financial Close dashboard and fiscal period close workflow service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_ap_invoices import AP_INVOICE_FIELDS
from app.backend.erp_ar_invoices import AR_INVOICE_FIELDS
from app.backend.erp_cash_receipts import CASH_RECEIPT_FIELDS
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_cycle_counts import CYCLE_COUNT_FIELDS
from app.backend.erp_depreciation import DEPRECIATION_SCHEDULE_FIELDS
from app.backend.erp_fiscal_periods import FiscalPeriodsService, FiscalPeriodStatusRequest
from app.backend.erp_fixed_asset_lifecycle import (
    FIXED_ASSET_DISPOSAL_FIELDS,
    FIXED_ASSET_TRANSFER_FIELDS,
)
from app.backend.erp_fixed_asset_reports import FixedAssetReportFilters, FixedAssetReportsService
from app.backend.erp_fixed_assets import FIXED_ASSET_FIELDS
from app.backend.erp_inventory_transactions import TRANSACTION_HEADER_FIELDS
from app.backend.erp_inventory_valuation import InventoryValuationFilters, InventoryValuationService
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS
from app.backend.erp_payment_runs import PAYMENT_RUN_FIELDS
from app.backend.erp_trial_balance import TrialBalanceFilters, TrialBalanceService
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

FINANCIAL_CLOSE_RUN_FIELDS = [
    "close_run_id",
    "close_run_number",
    "fiscal_year",
    "period_id",
    "period_number",
    "period_name",
    "close_type",
    "status",
    "readiness_status",
    "hard_blocker_count",
    "warning_count",
    "passed_check_count",
    "failed_check_count",
    "generated_at",
    "generated_by",
    "soft_closed_at",
    "soft_closed_by",
    "final_closed_at",
    "final_closed_by",
    "reopened_at",
    "reopened_by",
    "notes",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

FINANCIAL_CLOSE_CHECK_RESULT_FIELDS = [
    "close_check_result_id",
    "close_run_id",
    "check_code",
    "module",
    "domain",
    "check_name",
    "severity",
    "status",
    "record_count",
    "amount",
    "currency",
    "details_summary",
    "evidence_reference",
    "created_at",
    "created_by",
    "source_workflow",
    "source_operation_id",
]

CLOSE_TYPES = {"Readiness Check", "Soft Close", "Final Close", "Reopen"}
CLOSE_RUN_STATUSES = {"Draft", "Ready", "Blocked", "Soft Closed", "Closed", "Reopened", "Canceled"}
CHECK_SEVERITIES = {"Pass", "Warning", "Hard Blocker"}
SOURCE_WORKFLOW = "Period Close"
DEFAULT_ACTOR = "finance.close@example.com"
ZERO_MONEY = Decimal("0.00")


class FinancialCloseReadinessRequest(BaseModel):
    close_run_number: str = ""
    fiscal_year: str = ""
    period_id: str = ""
    actor: str = DEFAULT_ACTOR
    notes: str = ""


class FinancialCloseActionRequest(BaseModel):
    close_run_number: str = ""
    fiscal_year: str = ""
    period_id: str = ""
    actor: str = DEFAULT_ACTOR
    notes: str = ""
    reason: str = ""


@dataclass(frozen=True)
class CloseSnapshot:
    period: dict[str, Any] | None
    checks: list[dict[str, Any]]
    summary: dict[str, Any]


class FinancialCloseService:
    def __init__(
        self,
        *,
        runs_path: Path = ERP_DATA_ROOT / "financial_close_runs.csv",
        check_results_path: Path = ERP_DATA_ROOT / "financial_close_check_results.csv",
        journal_entries_path: Path = ERP_DATA_ROOT / "journal_entries.csv",
        ap_invoices_path: Path = ERP_DATA_ROOT / "ap_invoices.csv",
        payment_runs_path: Path = ERP_DATA_ROOT / "payment_runs.csv",
        ar_invoices_path: Path = ERP_DATA_ROOT / "ar_invoices.csv",
        cash_receipts_path: Path = ERP_DATA_ROOT / "cash_receipts.csv",
        inventory_transactions_path: Path = ERP_DATA_ROOT / "inventory_transactions.csv",
        cycle_counts_path: Path = ERP_DATA_ROOT / "cycle_counts.csv",
        depreciation_schedules_path: Path = ERP_DATA_ROOT / "depreciation_schedules.csv",
        fixed_asset_transfers_path: Path = ERP_DATA_ROOT / "fixed_asset_transfers.csv",
        fixed_asset_disposals_path: Path = ERP_DATA_ROOT / "fixed_asset_disposals.csv",
        fixed_assets_path: Path = ERP_DATA_ROOT / "fixed_assets.csv",
        fiscal_periods_service: FiscalPeriodsService | None = None,
        trial_balance_service: TrialBalanceService | None = None,
        inventory_valuation_service: InventoryValuationService | None = None,
        fixed_asset_reports_service: FixedAssetReportsService | None = None,
        subledger_posting_service: Any | None = None,
        accounting_configuration_service: Any | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.runs_path = runs_path
        self.check_results_path = check_results_path
        self.journal_entries_path = journal_entries_path
        self.ap_invoices_path = ap_invoices_path
        self.payment_runs_path = payment_runs_path
        self.ar_invoices_path = ar_invoices_path
        self.cash_receipts_path = cash_receipts_path
        self.inventory_transactions_path = inventory_transactions_path
        self.cycle_counts_path = cycle_counts_path
        self.depreciation_schedules_path = depreciation_schedules_path
        self.fixed_asset_transfers_path = fixed_asset_transfers_path
        self.fixed_asset_disposals_path = fixed_asset_disposals_path
        self.fixed_assets_path = fixed_assets_path
        self.fiscal_periods_service = fiscal_periods_service or FiscalPeriodsService()
        self.trial_balance_service = trial_balance_service or TrialBalanceService()
        self.inventory_valuation_service = inventory_valuation_service or InventoryValuationService()
        self.fixed_asset_reports_service = fixed_asset_reports_service
        self.subledger_posting_service = subledger_posting_service
        self.accounting_configuration_service = accounting_configuration_service
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=runs_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path
        self.ensure_close_files()

    def ensure_close_files(self) -> None:
        if not self.runs_path.exists():
            write_erp_csv(self.runs_path, [], FINANCIAL_CLOSE_RUN_FIELDS)
        if not self.check_results_path.exists():
            write_erp_csv(self.check_results_path, [], FINANCIAL_CLOSE_CHECK_RESULT_FIELDS)

    def dashboard(self, *, fiscal_year: str = "", period_id: str = "") -> dict[str, Any]:
        runs = self.list_runs()
        periods = self.fiscal_periods_service.list_periods()
        filtered_runs = [
            run
            for run in runs
            if (not fiscal_year or run["fiscal_year"] == fiscal_year)
            and (not period_id or run["period_id"] == period_id)
        ]
        latest_run = filtered_runs[0] if filtered_runs else None
        latest_results = self.financial_close_evidence_helper(latest_run["close_run_id"]) if latest_run else []
        return {
            "status": "ok",
            "periods": periods,
            "runs": filtered_runs,
            "latest_run": latest_run,
            "latest_results": latest_results,
            "summary": self._dashboard_summary(filtered_runs, latest_results),
            "generated_at": normalize_timestamp(),
        }

    def list_runs(self) -> list[dict[str, Any]]:
        self.ensure_close_files()
        runs = [self._normalize(row, FINANCIAL_CLOSE_RUN_FIELDS) for row in read_erp_csv(self.runs_path)]
        return sorted(runs, key=lambda row: (row["generated_at"], row["close_run_number"]), reverse=True)

    def get_run(self, close_run_id: str) -> dict[str, Any]:
        for run in self.list_runs():
            if run["close_run_id"] == close_run_id:
                return {
                    "run": run,
                    "check_results": self.financial_close_evidence_helper(close_run_id),
                }
        raise HTTPException(status_code=404, detail=f"Financial close run not found: {close_run_id}")

    def preview_readiness(self, request: FinancialCloseReadinessRequest) -> dict[str, Any]:
        return self._preview_for_request(
            request,
            close_type="Readiness Check",
            action="RUN_CLOSE_READINESS",
        )

    def commit_readiness(
        self,
        request: FinancialCloseReadinessRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        enforce_confirm_generation_header(confirmation_header, action="RUN_CLOSE_READINESS")
        preview = self.preview_readiness(request)
        self._raise_for_invalid_preview(preview)
        return self._commit_preview(
            preview,
            actor=request.actor.strip() or DEFAULT_ACTOR,
            status_before="",
            status_after=preview["preview"]["run"]["status"],
        )

    def preview_soft_close(self, request: FinancialCloseActionRequest) -> dict[str, Any]:
        return self._preview_for_request(
            request,
            close_type="Soft Close",
            action="SOFT_CLOSE_PERIOD",
            target_period_status="Soft Closed",
        )

    def commit_soft_close(
        self,
        request: FinancialCloseActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        enforce_confirm_generation_header(confirmation_header, action="SOFT_CLOSE_PERIOD")
        preview = self.preview_soft_close(request)
        self._raise_for_invalid_preview(preview)
        period_id = preview["preview"]["run"]["period_id"]
        actor = request.actor.strip() or DEFAULT_ACTOR
        self.fiscal_periods_service.commit_status_change(
            period_id,
            FiscalPeriodStatusRequest(status="Soft Closed", actor=actor, reopen=False),
            confirmation_header=confirmation_header,
        )
        return self._commit_preview(
            preview,
            actor=actor,
            status_before="Open",
            status_after="Soft Closed",
        )

    def preview_final_close(self, request: FinancialCloseActionRequest) -> dict[str, Any]:
        return self._preview_for_request(
            request,
            close_type="Final Close",
            action="FINAL_CLOSE_PERIOD",
            target_period_status="Closed",
        )

    def commit_final_close(
        self,
        request: FinancialCloseActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        enforce_confirm_generation_header(confirmation_header, action="FINAL_CLOSE_PERIOD")
        preview = self.preview_final_close(request)
        self._raise_for_invalid_preview(preview)
        period_id = preview["preview"]["run"]["period_id"]
        actor = request.actor.strip() or DEFAULT_ACTOR
        self.fiscal_periods_service.commit_status_change(
            period_id,
            FiscalPeriodStatusRequest(status="Closed", actor=actor, reopen=False),
            confirmation_header=confirmation_header,
        )
        return self._commit_preview(
            preview,
            actor=actor,
            status_before="Soft Closed",
            status_after="Closed",
        )

    def period_close_readiness_helper(self, fiscal_year: str, period_id: str) -> dict[str, Any]:
        period = self._find_period(fiscal_year, period_id)
        checks = self._build_checks(fiscal_year, period_id, period)
        return {
            "period": period,
            "checks": checks,
            "summary": self._check_summary(checks),
        }

    def subledger_close_summary_helper(self, fiscal_year: str, period_id: str) -> list[dict[str, Any]]:
        readiness = self.period_close_readiness_helper(fiscal_year, period_id)
        grouped: dict[str, dict[str, Any]] = {}
        for check in readiness["checks"]:
            module = check["module"]
            summary = grouped.setdefault(
                module,
                {"module": module, "hard_blockers": 0, "warnings": 0, "passes": 0, "record_count": 0},
            )
            summary["record_count"] += int(check["record_count"] or 0)
            if check["severity"] == "Hard Blocker":
                summary["hard_blockers"] += 1
            elif check["severity"] == "Warning":
                summary["warnings"] += 1
            else:
                summary["passes"] += 1
        return list(grouped.values())

    def closed_period_posting_guard_helper(self, posting_date: str, *, fiscal_year: str = "") -> dict[str, Any]:
        period = self.fiscal_periods_service.get_open_posting_period(posting_date, fiscal_year=fiscal_year or None)
        return {
            "posting_date": posting_date,
            "fiscal_year": fiscal_year,
            "posting_allowed": period is not None,
            "period_id": period["period_id"] if period else "",
            "period_status": period["status"] if period else "Closed or not open",
        }

    def financial_close_evidence_helper(self, close_run_id: str) -> list[dict[str, Any]]:
        self.ensure_close_files()
        return [
            self._normalize(row, FINANCIAL_CLOSE_CHECK_RESULT_FIELDS)
            for row in read_erp_csv(self.check_results_path)
            if row.get("close_run_id") == close_run_id
        ]

    def _preview_for_request(
        self,
        request: FinancialCloseReadinessRequest | FinancialCloseActionRequest,
        *,
        close_type: str,
        action: str,
        target_period_status: str = "",
    ) -> dict[str, Any]:
        normalized = self._request_summary(request, close_type)
        period = self._find_period(normalized["fiscal_year"], normalized["period_id"])
        checks = self._build_checks(normalized["fiscal_year"], normalized["period_id"], period)
        summary = self._check_summary(checks)
        validation_errors = self._validate_request(normalized, period, target_period_status, summary)
        run = self._run_record(normalized, period, summary, target_period_status=target_period_status)
        check_records = self._check_records(run["close_run_id"], checks, normalized["actor"])
        context = self._context(action=action, record_id=run["close_run_id"])
        return build_preview_response(
            context=context,
            request_summary=normalized,
            preview_payload={
                "run": run,
                "check_results": check_records,
                "period": period or {},
                "subledger_summary": self.subledger_close_summary_from_checks(checks),
                "module_settings_applied": self._module_settings_applied(),
            },
            impact_summary=self._impact_summary(run, period, target_period_status),
            validation_errors=validation_errors,
        )

    def subledger_close_summary_from_checks(self, checks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        grouped: dict[str, dict[str, Any]] = {}
        for check in checks:
            module = check["module"]
            summary = grouped.setdefault(
                module,
                {"module": module, "hard_blockers": 0, "warnings": 0, "passes": 0, "record_count": 0},
            )
            summary["record_count"] += int(check["record_count"] or 0)
            if check["severity"] == "Hard Blocker":
                summary["hard_blockers"] += 1
            elif check["severity"] == "Warning":
                summary["warnings"] += 1
            else:
                summary["passes"] += 1
        return list(grouped.values())

    def _commit_preview(
        self,
        preview: dict[str, Any],
        *,
        actor: str,
        status_before: str,
        status_after: str,
    ) -> dict[str, Any]:
        run = {**preview["preview"]["run"]}
        check_results = [{**row} for row in preview["preview"]["check_results"]]
        context = self._context(action=preview["action"], record_id=run["close_run_id"])
        result_summary = self._result_summary(run)
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=status_before,
            status_after=status_after,
            confirm_generation=True,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
        )
        run["source_operation_id"] = audit_event["operation_id"]
        for check in check_results:
            check["source_operation_id"] = audit_event["operation_id"]
        self._append_run(run)
        self._append_check_results(check_results)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary=result_summary,
        )

    def _build_checks(self, fiscal_year: str, period_id: str, period: dict[str, Any] | None) -> list[dict[str, Any]]:
        checks: list[dict[str, Any]] = []
        checks.extend(self._gl_checks(fiscal_year, period_id, period))
        checks.extend(self._subledger_posting_checks(fiscal_year, period_id))
        checks.extend(self._accounting_configuration_checks())
        checks.extend(self._ap_checks(period))
        checks.extend(self._ar_checks(period))
        checks.extend(self._inventory_checks(period))
        checks.extend(self._fixed_asset_checks(period))
        return checks

    def _gl_checks(self, fiscal_year: str, period_id: str, period: dict[str, Any] | None) -> list[dict[str, Any]]:
        checks = [
            self._check(
                "GL_PERIOD_EXISTS",
                "General Ledger",
                "Fiscal Periods",
                "Fiscal period exists",
                "Pass" if period else "Hard Blocker",
                1 if period else 0,
                "Fiscal period is available." if period else "Fiscal period is missing.",
                period_id,
            )
        ]
        if period:
            period_open = period["status"] in {"Open", "Soft Closed"}
            checks.append(
                self._check(
                    "GL_PERIOD_STATUS",
                    "General Ledger",
                    "Fiscal Periods",
                    "Fiscal period closeable status",
                    "Pass" if period_open else "Hard Blocker",
                    1,
                    f"Fiscal period is {period['status']}.",
                    period["period_id"],
                )
            )
        try:
            trial_balance = self.trial_balance_service.build_report(
                TrialBalanceFilters(fiscal_year=fiscal_year, period_id=period_id)
            )
            checks.append(
                self._check(
                    "GL_TRIAL_BALANCE_BALANCED",
                    "General Ledger",
                    "Trial Balance",
                    "Trial Balance is balanced",
                    "Pass" if trial_balance["is_balanced"] else "Hard Blocker",
                    int(trial_balance.get("row_count", 0)),
                    "Trial Balance is balanced."
                    if trial_balance["is_balanced"]
                    else "Trial Balance is out of balance.",
                    "GET /api/erp/reports/trial-balance",
                    amount=self._money(trial_balance.get("total_debits", "0")),
                )
            )
        except HTTPException as exc:
            checks.append(self._exception_check("GL_TRIAL_BALANCE_BALANCED", "General Ledger", "Trial Balance", exc))
        journals = self._period_rows(self._read_journals(), period, period_id_field="period_id", date_field="posting_date")
        approved = [journal for journal in journals if journal["status"] == "Approved"]
        pending = [journal for journal in journals if journal["status"] == "Pending Approval"]
        voided = [journal for journal in journals if journal["status"] == "Voided"]
        checks.append(
            self._check(
                "GL_APPROVED_UNPOSTED_JOURNALS",
                "General Ledger",
                "Journal Entries",
                "No Approved unposted journals",
                "Hard Blocker" if approved else "Pass",
                len(approved),
                f"{len(approved)} Approved journal(s) remain unposted.",
                "data/erp/journal_entries.csv",
            )
        )
        checks.append(
            self._check(
                "GL_PENDING_APPROVAL_JOURNALS",
                "General Ledger",
                "Journal Entries",
                "No Pending Approval journals",
                "Hard Blocker" if pending else "Pass",
                len(pending),
                f"{len(pending)} Pending Approval journal(s) require action.",
                "data/erp/journal_entries.csv",
            )
        )
        checks.append(
            self._check(
                "GL_VOIDED_JOURNALS_EXCLUDED",
                "General Ledger",
                "Journal Entries",
                "Voided journals excluded from totals",
                "Pass",
                len(voided),
                f"{len(voided)} Voided journal(s) found and excluded from posted ledger totals.",
                "data/erp/journal_entries.csv",
            )
        )
        return checks

    def _subledger_posting_checks(self, fiscal_year: str, period_id: str) -> list[dict[str, Any]]:
        if self.subledger_posting_service is None:
            return []
        try:
            readiness = self.subledger_posting_service.subledger_posting_close_readiness_helper(
                fiscal_year=fiscal_year,
                period_id=period_id,
            )
        except HTTPException as exc:
            return [self._exception_check("GL_SUBLEDGER_POSTING_READY", "General Ledger", "Subledger Posting", exc)]
        unposted_count = int(readiness.get("unposted_document_count", 0))
        hard_exception_count = int(readiness.get("hard_exception_count", 0))
        unposted_by_type = readiness.get("unposted_by_type", [])
        unposted_summary = ", ".join(
            f"{item.get('source_document_type', 'Unknown')}: {item.get('count', 0)}"
            for item in unposted_by_type
        )
        unposted_details = f"{unposted_count} eligible subledger source document(s) are not linked to posted GL journals."
        if unposted_summary:
            unposted_details = f"{unposted_details} Source types: {unposted_summary}."
        return [
            self._check(
                "GL_SUBLEDGER_UNPOSTED_DOCUMENTS",
                "General Ledger",
                "Subledger Posting",
                "Source-linked subledger documents posted to GL",
                "Warning" if unposted_count else "Pass",
                unposted_count,
                unposted_details,
                "GET /api/erp/gl/subledger-posting/eligible-documents",
            ),
            self._check(
                "GL_SUBLEDGER_POSTING_EXCEPTIONS",
                "General Ledger",
                "Subledger Posting",
                "No hard Subledger Posting exceptions",
                "Hard Blocker" if hard_exception_count else "Pass",
                hard_exception_count,
                f"{hard_exception_count} hard Subledger Posting exception(s) require remediation.",
                "data/erp/subledger_posting_exceptions.csv",
            ),
        ]

    def _accounting_configuration_checks(self) -> list[dict[str, Any]]:
        if self.accounting_configuration_service is None:
            return []
        try:
            readiness = self.accounting_configuration_service.accounting_configuration_close_readiness_helper()
        except HTTPException as exc:
            return [self._exception_check("ACCTCFG_CLOSE_READINESS", "Administration", "Accounting Configuration", exc)]
        hard_count = int(readiness.get("hard_blocker_count", 0))
        warning_count = int(readiness.get("warning_count", 0))
        modules = ", ".join(readiness.get("modules_checked", []))
        checks = [
            self._check(
                "ACCTCFG_HARD_BLOCKERS",
                "Administration",
                "Accounting Configuration",
                "No hard Accounting Configuration blockers",
                "Hard Blocker" if hard_count else "Pass",
                hard_count,
                f"{hard_count} hard accounting configuration blocker(s) across {modules or 'configured modules'}.",
                "GET /api/erp/admin/accounting-configuration/diagnostics",
            ),
            self._check(
                "ACCTCFG_WARNINGS",
                "Administration",
                "Accounting Configuration",
                "Accounting Configuration optional gaps reviewed",
                "Warning" if warning_count else "Pass",
                warning_count,
                f"{warning_count} optional or future accounting configuration warning(s) remain.",
                "GET /api/erp/admin/accounting-configuration/coverage",
            ),
        ]
        if hasattr(self.accounting_configuration_service, "remediation_close_readiness_helper"):
            remediation = self.accounting_configuration_service.remediation_close_readiness_helper()
            unresolved_count = int(remediation.get("unresolved_action_count", 0))
            checks.append(
                self._check(
                    "ACCTCFG_REMEDIATION_OPEN",
                    "Administration",
                    "Accounting Configuration Remediation",
                    "No unresolved Accounting Configuration remediation actions",
                    "Warning" if unresolved_count else "Pass",
                    unresolved_count,
                    f"{unresolved_count} remediation action(s) remain proposed, ready, or failed; diagnostics must pass before close blockers clear.",
                    "GET /api/erp/admin/accounting-configuration/remediation-runs",
                )
            )
        return checks

    def _ap_checks(self, period: dict[str, Any] | None) -> list[dict[str, Any]]:
        invoices = self._period_rows(self._read_ap_invoices(), period, period_id_field="period_id", date_field="posting_date")
        match_blockers = [row for row in invoices if row["status"] in {"Pending Match", "Match Exception"} or row["match_status"] in {"Pending Match", "Match Exception"}]
        approved = [row for row in invoices if row["status"] == "Approved"]
        pending = [row for row in invoices if row["status"] == "Pending Approval"]
        scheduled_runs = [
            row
            for row in self._period_rows(self._read_payment_runs(), period, date_field="payment_date")
            if row["status"] == "Scheduled"
        ]
        return [
            self._check(
                "AP_MATCH_BLOCKERS",
                "Accounts Payable",
                "AP Invoices",
                "No Pending Match or Match Exception AP invoices",
                "Hard Blocker" if match_blockers else "Pass",
                len(match_blockers),
                f"{len(match_blockers)} AP invoice(s) require match resolution.",
                "data/erp/ap_invoices.csv",
                amount=self._sum_amount(match_blockers, "total_amount"),
            ),
            self._check(
                "AP_APPROVED_UNPOSTED_INVOICES",
                "Accounts Payable",
                "AP Invoices",
                "No Approved unposted AP invoices",
                "Hard Blocker" if approved else "Pass",
                len(approved),
                f"{len(approved)} Approved AP invoice(s) remain unposted.",
                "data/erp/ap_invoices.csv",
                amount=self._sum_amount(approved, "total_amount"),
            ),
            self._check(
                "AP_PENDING_APPROVAL_INVOICES",
                "Accounts Payable",
                "AP Invoices",
                "No Pending Approval AP invoices",
                "Hard Blocker" if pending else "Pass",
                len(pending),
                f"{len(pending)} AP invoice(s) require approval.",
                "data/erp/ap_invoices.csv",
                amount=self._sum_amount(pending, "total_amount"),
            ),
            self._check(
                "AP_SCHEDULED_UNPAID_PAYMENT_RUNS",
                "Accounts Payable",
                "Payment Runs",
                "Scheduled unpaid payment runs surfaced",
                "Warning" if scheduled_runs else "Pass",
                len(scheduled_runs),
                f"{len(scheduled_runs)} Scheduled payment run(s) remain unpaid.",
                "data/erp/payment_runs.csv",
                amount=self._sum_amount(scheduled_runs, "total_payment_amount"),
            ),
        ]

    def _ar_checks(self, period: dict[str, Any] | None) -> list[dict[str, Any]]:
        invoices = self._period_rows(self._read_ar_invoices(), period, period_id_field="period_id", date_field="posting_date")
        approved = [row for row in invoices if row["status"] == "Approved"]
        pending = [row for row in invoices if row["status"] == "Pending Approval"]
        open_balances = [row for row in invoices if row["status"] == "Posted" and self._parse_money(row["open_amount"]) > ZERO_MONEY]
        draft_receipts = [
            row
            for row in self._period_rows(self._read_cash_receipts(), period, period_id_field="period_id", date_field="posting_date")
            if row["status"] == "Draft"
        ]
        return [
            self._check(
                "AR_APPROVED_UNPOSTED_INVOICES",
                "Accounts Receivable",
                "AR Invoices",
                "No Approved unposted AR invoices",
                "Hard Blocker" if approved else "Pass",
                len(approved),
                f"{len(approved)} Approved AR invoice(s) remain unposted.",
                "data/erp/ar_invoices.csv",
                amount=self._sum_amount(approved, "total_amount"),
            ),
            self._check(
                "AR_PENDING_APPROVAL_INVOICES",
                "Accounts Receivable",
                "AR Invoices",
                "No Pending Approval AR invoices",
                "Hard Blocker" if pending else "Pass",
                len(pending),
                f"{len(pending)} AR invoice(s) require approval.",
                "data/erp/ar_invoices.csv",
                amount=self._sum_amount(pending, "total_amount"),
            ),
            self._check(
                "AR_DRAFT_CASH_RECEIPTS",
                "Accounts Receivable",
                "Cash Receipts",
                "No Draft cash receipts",
                "Hard Blocker" if draft_receipts else "Pass",
                len(draft_receipts),
                f"{len(draft_receipts)} Draft cash receipt(s) are dated in the closing period.",
                "data/erp/cash_receipts.csv",
                amount=self._sum_amount(draft_receipts, "receipt_amount"),
            ),
            self._check(
                "AR_OPEN_BALANCE_SUMMARY",
                "Accounts Receivable",
                "Customer Balances",
                "Open AR balances summarized",
                "Pass",
                len(open_balances),
                f"{len(open_balances)} Posted AR invoice(s) have open balances; open balances are allowed.",
                "data/erp/ar_invoices.csv",
                amount=self._sum_amount(open_balances, "open_amount"),
            ),
        ]

    def _inventory_checks(self, period: dict[str, Any] | None) -> list[dict[str, Any]]:
        draft_transactions = [
            row
            for row in self._period_rows(self._read_inventory_transactions(), period, date_field="transaction_date")
            if row["status"] == "Draft"
        ]
        open_counts = [
            row
            for row in self._period_rows(self._read_cycle_counts(), period, date_field="count_date")
            if row["status"] in {"Approved", "Pending Review"}
        ]
        checks = [
            self._check(
                "INV_DRAFT_TRANSACTIONS",
                "Inventory",
                "Inventory Transactions",
                "No Draft inventory transactions",
                "Hard Blocker" if draft_transactions else "Pass",
                len(draft_transactions),
                f"{len(draft_transactions)} Draft inventory transaction(s) are dated in the closing period.",
                "data/erp/inventory_transactions.csv",
                amount=self._sum_amount(draft_transactions, "total_cost"),
            ),
            self._check(
                "INV_UNPOSTED_CYCLE_COUNTS",
                "Inventory",
                "Cycle Counts",
                "No Approved or Pending Review cycle counts",
                "Hard Blocker" if open_counts else "Pass",
                len(open_counts),
                f"{len(open_counts)} cycle count(s) require approval or posting.",
                "data/erp/cycle_counts.csv",
                amount=self._sum_amount(open_counts, "total_variance_value"),
            ),
        ]
        try:
            valuation = self.inventory_valuation_service.build_report(
                InventoryValuationFilters(as_of_date=(period or {}).get("end_date", ""))
            )
            checks.append(
                self._check(
                    "INV_VALUATION_CLEAN",
                    "Inventory",
                    "Inventory Valuation",
                    "Inventory Valuation returns cleanly",
                    "Pass",
                    int(valuation.get("row_count", 0)),
                    "Inventory Valuation report returned cleanly.",
                    "GET /api/erp/reports/inventory-valuation",
                    amount=self._money(valuation.get("total_inventory_value", "0")),
                )
            )
            negative_rows = [row for row in valuation.get("rows", []) if self._parse_money(row.get("quantity_on_hand", "0")) < ZERO_MONEY]
            negative_disallowed = [row for row in negative_rows if not self._warehouse_allows_negative(row)]
            if negative_disallowed:
                severity = "Hard Blocker"
            elif negative_rows:
                severity = "Warning"
            else:
                severity = "Pass"
            checks.append(
                self._check(
                    "INV_NEGATIVE_STOCK",
                    "Inventory",
                    "Stock Balances",
                    "Negative stock balances surfaced",
                    severity,
                    len(negative_rows),
                    f"{len(negative_rows)} negative stock balance row(s) found.",
                    "GET /api/erp/reports/inventory-valuation",
                )
            )
        except HTTPException as exc:
            checks.append(self._exception_check("INV_VALUATION_CLEAN", "Inventory", "Inventory Valuation", exc))
        return checks

    def _fixed_asset_checks(self, period: dict[str, Any] | None) -> list[dict[str, Any]]:
        schedules = [
            row
            for row in self._period_rows(self._read_depreciation_schedules(), period, period_id_field="period_id", date_field="posting_date")
            if row["status"] == "Approved"
        ]
        transfers = [
            row
            for row in self._period_rows(self._read_fixed_asset_transfers(), period, date_field="transfer_date")
            if row["status"] == "Approved"
        ]
        disposals = [
            row
            for row in self._period_rows(self._read_fixed_asset_disposals(), period, period_id_field="period_id", date_field="posting_date")
            if row["status"] == "Approved"
        ]
        active_disposed_assets = [
            asset for asset in self._read_fixed_assets() if asset["status"] == "Active" and asset.get("disposed_at")
        ]
        checks = [
            self._check(
                "FA_APPROVED_UNPOSTED_DEPRECIATION",
                "Fixed Assets",
                "Depreciation",
                "No Approved unposted depreciation schedules",
                "Hard Blocker" if schedules else "Pass",
                len(schedules),
                f"{len(schedules)} Approved depreciation schedule(s) remain unposted.",
                "data/erp/depreciation_schedules.csv",
                amount=self._sum_amount(schedules, "scheduled_depreciation_amount"),
            ),
            self._check(
                "FA_APPROVED_UNPOSTED_TRANSFERS",
                "Fixed Assets",
                "Asset Transfers",
                "No Approved unposted transfers",
                "Hard Blocker" if transfers else "Pass",
                len(transfers),
                f"{len(transfers)} Approved fixed asset transfer(s) remain unposted.",
                "data/erp/fixed_asset_transfers.csv",
            ),
            self._check(
                "FA_APPROVED_UNPOSTED_DISPOSALS",
                "Fixed Assets",
                "Asset Disposals",
                "No Approved unposted disposals",
                "Hard Blocker" if disposals else "Pass",
                len(disposals),
                f"{len(disposals)} Approved fixed asset disposal(s) remain unposted.",
                "data/erp/fixed_asset_disposals.csv",
                amount=self._sum_amount(disposals, "net_book_value_before_disposal"),
            ),
            self._check(
                "FA_DISPOSED_ASSET_STATUS",
                "Fixed Assets",
                "Asset Register",
                "Disposed assets are not Active",
                "Hard Blocker" if active_disposed_assets else "Pass",
                len(active_disposed_assets),
                f"{len(active_disposed_assets)} disposed asset(s) still show Active status.",
                "data/erp/fixed_assets.csv",
            ),
        ]
        try:
            if self.fixed_asset_reports_service is None:
                forecast = {"forecast_line_count": 0, "total_forecast_depreciation_amount": "0"}
            else:
                forecast = self.fixed_asset_reports_service.build_depreciation_forecast_report(
                    FixedAssetReportFilters(as_of_date=(period or {}).get("end_date", ""))
                )
            forecast_lines = int(forecast.get("forecast_line_count", 0))
            checks.append(
                self._check(
                    "FA_DEPRECIATION_FORECAST",
                    "Fixed Assets",
                    "Depreciation Forecast",
                    "Remaining depreciation surfaced",
                    "Warning" if forecast_lines else "Pass",
                    forecast_lines,
                    f"{forecast_lines} depreciation forecast line(s) remain for active assets.",
                    "GET /api/erp/reports/depreciation-forecast",
                    amount=self._money(forecast.get("total_forecast_depreciation_amount", "0")),
                )
            )
        except HTTPException as exc:
            checks.append(self._exception_check("FA_DEPRECIATION_FORECAST", "Fixed Assets", "Depreciation Forecast", exc))
        return checks

    def _validate_request(
        self,
        request: dict[str, Any],
        period: dict[str, Any] | None,
        target_period_status: str,
        summary: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = []
        if not request["close_run_number"]:
            errors.append(validation_error(field="close_run_number", code="required", message="Close run number is required."))
        elif self._close_run_number_exists(request["close_run_number"]):
            errors.append(validation_error(field="close_run_number", code="not_unique", message="Close run number must be unique."))
        if not request["fiscal_year"]:
            errors.append(validation_error(field="fiscal_year", code="required", message="Fiscal year is required."))
        if not request["period_id"]:
            errors.append(validation_error(field="period_id", code="required", message="Period ID is required."))
        if request["close_type"] not in CLOSE_TYPES:
            errors.append(validation_error(field="close_type", code="unsupported", message="Close type is not supported."))
        if request["period_id"] and period is None:
            errors.append(validation_error(field="period_id", code="not_found", message="Fiscal period must exist."))
        if target_period_status and summary["hard_blocker_count"] > 0:
            errors.append(
                validation_error(
                    field="readiness_status",
                    code="hard_blockers_present",
                    message="Close action is blocked until hard blockers are resolved.",
                    value=summary["hard_blocker_count"],
                )
            )
        if period and target_period_status == "Soft Closed" and period["status"] != "Open":
            errors.append(
                validation_error(
                    field="period_status",
                    code="invalid_status_transition",
                    message="Soft close requires the fiscal period to be Open.",
                    value=period["status"],
                )
            )
        if period and target_period_status == "Closed" and period["status"] != "Soft Closed":
            errors.append(
                validation_error(
                    field="period_status",
                    code="invalid_status_transition",
                    message="Final close requires the fiscal period to be Soft Closed.",
                    value=period["status"],
                )
            )
        return errors

    def _run_record(
        self,
        request: dict[str, Any],
        period: dict[str, Any] | None,
        summary: dict[str, Any],
        *,
        target_period_status: str,
    ) -> dict[str, Any]:
        timestamp = normalize_timestamp()
        close_type = request["close_type"]
        if close_type == "Soft Close":
            status = "Soft Closed"
        elif close_type == "Final Close":
            status = "Closed"
        else:
            status = "Ready" if summary["hard_blocker_count"] == 0 else "Blocked"
        return {
            "close_run_id": self._next_run_id(request["close_run_number"]),
            "close_run_number": request["close_run_number"],
            "fiscal_year": request["fiscal_year"],
            "period_id": request["period_id"],
            "period_number": (period or {}).get("period_number", ""),
            "period_name": (period or {}).get("period_name", ""),
            "close_type": close_type,
            "status": status,
            "readiness_status": "Ready" if summary["hard_blocker_count"] == 0 else "Blocked",
            "hard_blocker_count": str(summary["hard_blocker_count"]),
            "warning_count": str(summary["warning_count"]),
            "passed_check_count": str(summary["passed_check_count"]),
            "failed_check_count": str(summary["failed_check_count"]),
            "generated_at": timestamp,
            "generated_by": request["actor"],
            "soft_closed_at": timestamp if target_period_status == "Soft Closed" else "",
            "soft_closed_by": request["actor"] if target_period_status == "Soft Closed" else "",
            "final_closed_at": timestamp if target_period_status == "Closed" else "",
            "final_closed_by": request["actor"] if target_period_status == "Closed" else "",
            "reopened_at": "",
            "reopened_by": "",
            "notes": request["notes"],
            "created_at": timestamp,
            "created_by": request["actor"],
            "updated_at": timestamp,
            "updated_by": request["actor"],
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }

    def _check_records(
        self,
        close_run_id: str,
        checks: list[dict[str, Any]],
        actor: str,
    ) -> list[dict[str, Any]]:
        timestamp = normalize_timestamp()
        records = []
        for index, check in enumerate(checks, start=1):
            records.append(
                {
                    "close_check_result_id": f"{close_run_id}-CHK-{index:03d}",
                    "close_run_id": close_run_id,
                    "check_code": check["check_code"],
                    "module": check["module"],
                    "domain": check["domain"],
                    "check_name": check["check_name"],
                    "severity": check["severity"],
                    "status": check["status"],
                    "record_count": str(check["record_count"]),
                    "amount": self._format_money(check["amount"]),
                    "currency": check["currency"],
                    "details_summary": check["details_summary"],
                    "evidence_reference": check["evidence_reference"],
                    "created_at": timestamp,
                    "created_by": actor,
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                }
            )
        return records

    def _check(
        self,
        code: str,
        module: str,
        domain: str,
        name: str,
        severity: str,
        record_count: int,
        details: str,
        evidence: str,
        *,
        amount: Decimal = ZERO_MONEY,
        currency: str = "USD",
    ) -> dict[str, Any]:
        normalized_severity = severity if severity in CHECK_SEVERITIES else "Hard Blocker"
        status = "Passed" if normalized_severity == "Pass" else normalized_severity
        return {
            "check_code": code,
            "module": module,
            "domain": domain,
            "check_name": name,
            "severity": normalized_severity,
            "status": status,
            "record_count": record_count,
            "amount": amount,
            "currency": currency,
            "details_summary": details,
            "evidence_reference": evidence,
        }

    def _exception_check(self, code: str, module: str, domain: str, exc: HTTPException) -> dict[str, Any]:
        return self._check(
            code,
            module,
            domain,
            "Report/helper returned an error",
            "Hard Blocker",
            1,
            f"Readiness helper failed: {exc.detail}",
            domain,
        )

    def _check_summary(self, checks: list[dict[str, Any]]) -> dict[str, Any]:
        hard = sum(1 for check in checks if check["severity"] == "Hard Blocker")
        warnings = sum(1 for check in checks if check["severity"] == "Warning")
        passed = sum(1 for check in checks if check["severity"] == "Pass")
        return {
            "hard_blocker_count": hard,
            "warning_count": warnings,
            "passed_check_count": passed,
            "failed_check_count": hard,
            "readiness_status": "Ready" if hard == 0 else "Blocked",
            "check_count": len(checks),
        }

    def _dashboard_summary(
        self,
        runs: list[dict[str, Any]],
        latest_results: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            "run_count": len(runs),
            "ready_count": sum(1 for run in runs if run["readiness_status"] == "Ready"),
            "blocked_count": sum(1 for run in runs if run["readiness_status"] == "Blocked"),
            "soft_closed_count": sum(1 for run in runs if run["status"] == "Soft Closed"),
            "closed_count": sum(1 for run in runs if run["status"] == "Closed"),
            "latest_hard_blockers": sum(1 for row in latest_results if row["severity"] == "Hard Blocker"),
            "latest_warnings": sum(1 for row in latest_results if row["severity"] == "Warning"),
            "latest_passes": sum(1 for row in latest_results if row["severity"] == "Pass"),
        }

    def _request_summary(
        self,
        request: FinancialCloseReadinessRequest | FinancialCloseActionRequest,
        close_type: str,
    ) -> dict[str, Any]:
        payload = request.model_dump()
        return {
            "close_run_number": str(payload.get("close_run_number", "")).strip(),
            "fiscal_year": str(payload.get("fiscal_year", "")).strip(),
            "period_id": str(payload.get("period_id", "")).strip(),
            "close_type": close_type,
            "actor": str(payload.get("actor", "")).strip() or DEFAULT_ACTOR,
            "notes": str(payload.get("notes", "")).strip(),
            "reason": str(payload.get("reason", "")).strip(),
        }

    def _context(self, *, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Financial Close",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="financial_close_run",
            record_id=record_id,
        )

    def _impact_summary(
        self,
        run: dict[str, Any],
        period: dict[str, Any] | None,
        target_period_status: str,
    ) -> dict[str, Any]:
        return {
            "close_run_number": run["close_run_number"],
            "readiness_status": run["readiness_status"],
            "hard_blocker_count": run["hard_blocker_count"],
            "warning_count": run["warning_count"],
            "fiscal_period_status_before": (period or {}).get("status", ""),
            "fiscal_period_status_after": target_period_status or (period or {}).get("status", ""),
            "fiscal_period_update": bool(target_period_status),
            "check_results_to_write": str(
                int(run["hard_blocker_count"] or 0)
                + int(run["warning_count"] or 0)
                + int(run["passed_check_count"] or 0)
            ),
        }

    def _result_summary(self, run: dict[str, Any]) -> dict[str, Any]:
        return {
            "close_run_number": run["close_run_number"],
            "fiscal_year": run["fiscal_year"],
            "period_id": run["period_id"],
            "period_name": run["period_name"],
            "close_type": run["close_type"],
            "readiness_status": run["readiness_status"],
            "hard_blocker_count": run["hard_blocker_count"],
            "warning_count": run["warning_count"],
            "passed_check_count": run["passed_check_count"],
            "failed_check_count": run["failed_check_count"],
            "fiscal_period_status_before": self._status_before_for_run(run),
            "fiscal_period_status_after": self._status_after_for_run(run),
            "module_settings_applied": {
                item["setting_key"]: item["effective_value"]
                for item in self._module_settings_applied()
            },
        }

    def _module_settings_applied(self) -> list[dict[str, Any]]:
        return [
            self.config_resolver_service.module_setting_applied(
                "Financial Close",
                "allow_direct_final_close",
                default=False,
            ),
            self.config_resolver_service.module_setting_applied(
                "General Ledger",
                "require_subledger_posting_before_close",
                default=True,
            ),
        ]

    def _status_before_for_run(self, run: dict[str, Any]) -> str:
        if run["close_type"] == "Soft Close":
            return "Open"
        if run["close_type"] == "Final Close":
            return "Soft Closed"
        return ""

    def _status_after_for_run(self, run: dict[str, Any]) -> str:
        if run["close_type"] == "Soft Close":
            return "Soft Closed"
        if run["close_type"] == "Final Close":
            return "Closed"
        return ""

    def _append_run(self, run: dict[str, Any]) -> None:
        rows = read_erp_csv(self.runs_path)
        rows.append(run)
        write_erp_csv(self.runs_path, rows, FINANCIAL_CLOSE_RUN_FIELDS)

    def _append_check_results(self, check_results: list[dict[str, Any]]) -> None:
        rows = read_erp_csv(self.check_results_path)
        rows.extend(check_results)
        write_erp_csv(self.check_results_path, rows, FINANCIAL_CLOSE_CHECK_RESULT_FIELDS)

    def _find_period(self, fiscal_year: str, period_id: str) -> dict[str, Any] | None:
        for period in self.fiscal_periods_service.list_periods():
            if period["period_id"] == period_id and (not fiscal_year or period["fiscal_year"] == fiscal_year):
                return period
        return None

    def _period_rows(
        self,
        rows: list[dict[str, str]],
        period: dict[str, Any] | None,
        *,
        period_id_field: str = "",
        date_field: str = "",
    ) -> list[dict[str, str]]:
        if not period:
            return []
        period_id = period["period_id"]
        start = self._parse_date(period["start_date"])
        end = self._parse_date(period["end_date"])
        matched = []
        for row in rows:
            if period_id_field and row.get(period_id_field) == period_id:
                matched.append(row)
                continue
            if date_field and start and end:
                row_date = self._parse_date(row.get(date_field, ""))
                if row_date and start <= row_date <= end:
                    matched.append(row)
        return matched

    def _close_run_number_exists(self, close_run_number: str) -> bool:
        return any(run["close_run_number"].lower() == close_run_number.lower() for run in self.list_runs())

    def _next_run_id(self, close_run_number: str) -> str:
        run_slug = "".join(character for character in close_run_number.upper() if character.isalnum()) or "RUN"
        return f"FCLOSE-{run_slug[:20]}-{normalize_timestamp().replace(':', '').replace('-', '')[-12:]}"

    def _read_journals(self) -> list[dict[str, str]]:
        return [self._normalize(row, JOURNAL_ENTRY_FIELDS) for row in read_erp_csv(self.journal_entries_path)]

    def _read_ap_invoices(self) -> list[dict[str, str]]:
        return [self._normalize(row, AP_INVOICE_FIELDS) for row in read_erp_csv(self.ap_invoices_path)]

    def _read_payment_runs(self) -> list[dict[str, str]]:
        return [self._normalize(row, PAYMENT_RUN_FIELDS) for row in read_erp_csv(self.payment_runs_path)]

    def _read_ar_invoices(self) -> list[dict[str, str]]:
        return [self._normalize(row, AR_INVOICE_FIELDS) for row in read_erp_csv(self.ar_invoices_path)]

    def _read_cash_receipts(self) -> list[dict[str, str]]:
        return [self._normalize(row, CASH_RECEIPT_FIELDS) for row in read_erp_csv(self.cash_receipts_path)]

    def _read_inventory_transactions(self) -> list[dict[str, str]]:
        return [self._normalize(row, TRANSACTION_HEADER_FIELDS) for row in read_erp_csv(self.inventory_transactions_path)]

    def _read_cycle_counts(self) -> list[dict[str, str]]:
        return [self._normalize(row, CYCLE_COUNT_FIELDS) for row in read_erp_csv(self.cycle_counts_path)]

    def _read_depreciation_schedules(self) -> list[dict[str, str]]:
        return [self._normalize(row, DEPRECIATION_SCHEDULE_FIELDS) for row in read_erp_csv(self.depreciation_schedules_path)]

    def _read_fixed_asset_transfers(self) -> list[dict[str, str]]:
        return [self._normalize(row, FIXED_ASSET_TRANSFER_FIELDS) for row in read_erp_csv(self.fixed_asset_transfers_path)]

    def _read_fixed_asset_disposals(self) -> list[dict[str, str]]:
        return [self._normalize(row, FIXED_ASSET_DISPOSAL_FIELDS) for row in read_erp_csv(self.fixed_asset_disposals_path)]

    def _read_fixed_assets(self) -> list[dict[str, str]]:
        return [self._normalize(row, FIXED_ASSET_FIELDS) for row in read_erp_csv(self.fixed_assets_path)]

    def _warehouse_allows_negative(self, row: dict[str, Any]) -> bool:
        warehouse_code = str(row.get("warehouse_code", "")).lower()
        for warehouse in self.inventory_valuation_service._read_warehouses():
            if warehouse.get("warehouse_code", "").lower() == warehouse_code:
                return str(warehouse.get("allow_negative_stock", "")).lower() == "true"
        return True

    def _sum_amount(self, rows: list[dict[str, str]], field: str) -> Decimal:
        return sum((self._parse_money(row.get(field, "0")) for row in rows), ZERO_MONEY)

    def _money(self, value: Any) -> Decimal:
        return self._parse_money(value)

    def _parse_money(self, value: Any) -> Decimal:
        try:
            return Decimal(str(value or "0")).quantize(ZERO_MONEY)
        except (InvalidOperation, ValueError):
            return ZERO_MONEY

    def _format_money(self, value: Any) -> str:
        return format(self._parse_money(value), "f")

    def _parse_date(self, value: Any) -> date | None:
        if not value:
            return None
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            return None

    def _normalize(self, row: dict[str, Any], fields: list[str]) -> dict[str, str]:
        return {field: str(row.get(field, "")) for field in fields}

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if not preview["validation"]["valid"]:
            raise HTTPException(status_code=422, detail=preview["validation"])
