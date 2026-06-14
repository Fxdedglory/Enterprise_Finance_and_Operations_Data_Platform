"""Planning and Analytics budget management workflows and reports."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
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

BUDGET_VERSION_FIELDS = [
    "budget_version_id",
    "budget_version_code",
    "budget_version_name",
    "fiscal_year",
    "scenario",
    "status",
    "approval_status",
    "currency",
    "description",
    "total_budget_amount",
    "line_count",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "rejection_reason",
    "activated_at",
    "activated_by",
    "locked_at",
    "locked_by",
    "archived_at",
    "archived_by",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

BUDGET_LINE_FIELDS = [
    "budget_line_id",
    "budget_version_id",
    "budget_version_code",
    "fiscal_year",
    "period_id",
    "period_number",
    "account_code",
    "account_name",
    "account_type",
    "department",
    "project",
    "budget_amount",
    "currency",
    "line_status",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

SCENARIOS = {"Original Budget", "Revised Budget", "Forecast", "What-If"}
OPERATIONAL_SCENARIOS = {"Original Budget", "Revised Budget"}
BUDGET_VERSION_STATUSES = {"Draft", "Pending Approval", "Approved", "Active", "Locked", "Rejected", "Archived"}
BUDGET_LINE_STATUSES = {"Active", "Voided"}
VERSION_ACTIONS = {
    "submit": ("SUBMIT_BUDGET_VERSION", "Pending Approval"),
    "approve": ("APPROVE_BUDGET_VERSION", "Approved"),
    "reject": ("REJECT_BUDGET_VERSION", "Rejected"),
    "activate": ("ACTIVATE_BUDGET_VERSION", "Active"),
    "lock": ("LOCK_BUDGET_VERSION", "Locked"),
    "archive": ("ARCHIVE_BUDGET_VERSION", "Archived"),
}
VERSION_TRANSITIONS = {
    "Draft": {"Pending Approval"},
    "Pending Approval": {"Approved", "Rejected"},
    "Approved": {"Active"},
    "Active": {"Locked", "Archived"},
    "Locked": {"Archived"},
    "Rejected": set(),
    "Archived": set(),
}
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
ZERO = Decimal("0.00")
DEFAULT_ACTOR = "budget.manager@example.com"
BUDGET_VERSIONS_WORKFLOW = "Budget Versions"
BUDGET_LINES_WORKFLOW = "Budget Lines"
BUDGET_DOMAIN = "Planning & Analytics"
BUDGET_VERSION_SEQUENCE_CODE = "BUDGET_VERSION"


class BudgetVersionCreateRequest(BaseModel):
    budget_version_code: str = ""
    budget_version_name: str = ""
    fiscal_year: str = ""
    scenario: str = "Original Budget"
    currency: str = "USD"
    description: str = ""
    actor: str = DEFAULT_ACTOR


class BudgetVersionUpdateRequest(BaseModel):
    budget_version_name: str = ""
    fiscal_year: str = ""
    scenario: str = "Original Budget"
    currency: str = "USD"
    description: str = ""
    actor: str = DEFAULT_ACTOR


class BudgetVersionActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    rejection_reason: str = ""


class BudgetLineCreateRequest(BaseModel):
    budget_version_id: str = ""
    budget_version_code: str = ""
    period_id: str = ""
    account_code: str = ""
    department: str = ""
    project: str = ""
    budget_amount: str = "0.00"
    currency: str = ""
    memo: str = ""
    actor: str = DEFAULT_ACTOR


class BudgetLineUpdateRequest(BaseModel):
    period_id: str = ""
    account_code: str = ""
    department: str = ""
    project: str = ""
    budget_amount: str = "0.00"
    currency: str = ""
    memo: str = ""
    actor: str = DEFAULT_ACTOR


class BudgetLineActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    void_reason: str = ""


@dataclass(frozen=True)
class BudgetVsActualFilters:
    fiscal_year: str = ""
    period_id: str = ""
    budget_version_id: str = ""
    budget_version_code: str = ""
    scenario: str = ""
    account_code: str = ""
    account_type: str = ""
    department: str = ""
    project: str = ""
    currency: str = ""
    include_zero_budget: bool = False
    include_zero_actual: bool = True
    variance_threshold_percent: str = ""


class BudgetManagementService:
    def __init__(
        self,
        *,
        versions_path: Path = ERP_DATA_ROOT / "budget_versions.csv",
        lines_path: Path = ERP_DATA_ROOT / "budget_lines.csv",
        journal_entries_path: Path = ERP_DATA_ROOT / "journal_entries.csv",
        journal_lines_path: Path = ERP_DATA_ROOT / "journal_entry_lines.csv",
        accounts_service: ChartOfAccountsService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.versions_path = versions_path
        self.lines_path = lines_path
        self.journal_entries_path = journal_entries_path
        self.journal_lines_path = journal_lines_path
        self.accounts_service = accounts_service or ChartOfAccountsService(
            workflow_operations_path=workflow_operations_path
        )
        self.fiscal_periods_service = fiscal_periods_service or FiscalPeriodsService(
            workflow_operations_path=workflow_operations_path
        )
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=versions_path.parent,
            accounts_path=self.accounts_service.accounts_path,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_budget_files(self) -> None:
        if not self.versions_path.exists():
            write_erp_csv(self.versions_path, [], BUDGET_VERSION_FIELDS)
        if not self.lines_path.exists():
            write_erp_csv(self.lines_path, [], BUDGET_LINE_FIELDS)

    def list_budget_versions(self) -> list[dict[str, Any]]:
        self.ensure_budget_files()
        versions = [self._with_line_totals(version, self._read_lines_without_mutation()) for version in self._read_versions_without_mutation()]
        return sorted(versions, key=lambda item: (item["fiscal_year"], item["scenario"], item["budget_version_code"]))

    def get_budget_version(self, budget_version_id: str) -> dict[str, Any]:
        self.ensure_budget_files()
        version = self._find_version(self._read_versions_without_mutation(), budget_version_id)
        if not version:
            raise HTTPException(status_code=404, detail=f"Budget version not found: {budget_version_id}")
        lines = self._lines_for_version(self._read_lines_without_mutation(), version["budget_version_id"])
        return {**self._with_line_totals(version, lines), "lines": lines}

    def list_budget_lines(
        self,
        *,
        budget_version_id: str = "",
        budget_version_code: str = "",
    ) -> list[dict[str, Any]]:
        self.ensure_budget_files()
        lines = self._read_lines_without_mutation()
        if budget_version_id.strip() or budget_version_code.strip():
            versions = self._read_versions_without_mutation()
            version = self._find_version(versions, budget_version_id or budget_version_code)
            if not version:
                return []
            lines = [line for line in lines if line["budget_version_id"] == version["budget_version_id"]]
        return sorted(lines, key=lambda item: (item["budget_version_code"], item["period_number"], item["account_code"], item["department"], item["project"]))

    def get_budget_line(self, budget_line_id: str) -> dict[str, Any]:
        self.ensure_budget_files()
        line = self._find_line(self._read_lines_without_mutation(), budget_line_id)
        if not line:
            raise HTTPException(status_code=404, detail=f"Budget line not found: {budget_line_id}")
        return line

    def active_budget_version(
        self,
        *,
        fiscal_year: str,
        scenario: str = "Original Budget",
        currency: str = "",
    ) -> dict[str, Any] | None:
        for version in self.list_budget_versions():
            if version["status"] != "Active":
                continue
            if version["fiscal_year"] != fiscal_year:
                continue
            if scenario and version["scenario"] != scenario:
                continue
            if currency and version["currency"] != currency.upper():
                continue
            return version
        return None

    def budget_lines_for_version(self, budget_version_id_or_code: str) -> list[dict[str, Any]]:
        version = self._find_version(self._read_versions_without_mutation(), budget_version_id_or_code)
        if not version:
            return []
        return [line for line in self._lines_for_version(self._read_lines_without_mutation(), version["budget_version_id"]) if line["line_status"] == "Active"]

    def budget_amount_by_account_period(
        self,
        *,
        budget_version_id_or_code: str,
        account_code: str,
        period_id: str,
        department: str = "",
        project: str = "",
    ) -> str:
        amount = sum(
            (
                self._parse_decimal(line["budget_amount"]) or ZERO
                for line in self.budget_lines_for_version(budget_version_id_or_code)
                if line["account_code"].lower() == account_code.lower()
                and line["period_id"] == period_id
                and line["department"] == department
                and line["project"] == project
            ),
            ZERO,
        )
        return self._format_money(amount)

    def budget_vs_actual_inputs(self, filters: BudgetVsActualFilters | None = None) -> dict[str, Any]:
        active_filters = filters or BudgetVsActualFilters()
        versions = self._matching_report_versions(active_filters)
        return {
            "budget_versions": versions,
            "budget_lines": [
                line
                for version in versions
                for line in self._lines_for_version(self._read_lines_without_mutation(), version["budget_version_id"])
                if line["line_status"] == "Active"
            ],
            "posted_actuals": self._posted_actual_lines(),
        }

    def budget_close_readiness(self, fiscal_year: str = "") -> dict[str, Any]:
        versions = self.list_budget_versions()
        if fiscal_year:
            versions = [version for version in versions if version["fiscal_year"] == fiscal_year]
        active_versions = [version for version in versions if version["status"] == "Active"]
        unlocked_active = [version for version in active_versions if version["status"] != "Locked"]
        return {
            "status": "ok",
            "fiscal_year": fiscal_year,
            "active_budget_version_count": len(active_versions),
            "unlocked_active_budget_version_count": len(unlocked_active),
            "budget_versions": versions,
        }

    def preview_create_version(self, request: BudgetVersionCreateRequest) -> dict[str, Any]:
        versions = self._read_versions_without_mutation()
        record = self._new_version(request)
        return self._version_preview(
            action="CREATE_BUDGET_VERSION",
            record=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_version_create(record, versions),
        )

    def commit_create_version(
        self,
        request: BudgetVersionCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_BUDGET_VERSION")
        preview = self.preview_create_version(request)
        self._raise_for_invalid_preview(preview)
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(BUDGET_VERSIONS_WORKFLOW, "CREATE_BUDGET_VERSION", preview["record_id"], "budget_version")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=preview["preview"]["budget_version"]["status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._version_result_summary(preview["preview"]["budget_version"], "created"),
            timestamp=timestamp,
        )
        record = self._stamp_version(
            preview["preview"]["budget_version"],
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        self._write_versions([*self._read_versions_without_mutation(), record])
        numbering = self._consume_numbering_sequence(preview, actor, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"budget_version": record, "numbering_sequence": numbering},
        )

    def preview_update_version(self, budget_version_id: str, request: BudgetVersionUpdateRequest) -> dict[str, Any]:
        versions = self._read_versions_without_mutation()
        current = self._find_version(versions, budget_version_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Budget version not found: {budget_version_id}")
        record = {
            **current,
            "budget_version_name": request.budget_version_name.strip(),
            "fiscal_year": request.fiscal_year.strip(),
            "scenario": request.scenario.strip() or current["scenario"],
            "currency": request.currency.strip().upper(),
            "description": request.description.strip(),
        }
        return self._version_preview(
            action="UPDATE_BUDGET_VERSION",
            record=record,
            request_summary={"budget_version_id": budget_version_id, **request.model_dump()},
            validation_errors=self._validate_version_update(record, versions, current),
            status_before=current["status"],
        )

    def commit_update_version(
        self,
        budget_version_id: str,
        request: BudgetVersionUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_BUDGET_VERSION")
        preview = self.preview_update_version(budget_version_id, request)
        self._raise_for_invalid_preview(preview)
        versions = self._read_versions_without_mutation()
        current = self._find_version(versions, budget_version_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Budget version not found: {budget_version_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(BUDGET_VERSIONS_WORKFLOW, "UPDATE_BUDGET_VERSION", budget_version_id, "budget_version")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=preview["preview"]["budget_version"]["status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._version_result_summary(preview["preview"]["budget_version"], "updated"),
            timestamp=timestamp,
        )
        updated = self._stamp_version(
            {
                **preview["preview"]["budget_version"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=False,
        )
        self._replace_version(versions, budget_version_id, updated)
        self._write_versions(versions)
        self._sync_version_lines(updated, operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"budget_version": updated})

    def preview_version_action(
        self,
        budget_version_id: str,
        action_key: str,
        request: BudgetVersionActionRequest,
    ) -> dict[str, Any]:
        versions = self._read_versions_without_mutation()
        current = self._find_version(versions, budget_version_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Budget version not found: {budget_version_id}")
        action, target_status = self._version_action(action_key)
        record = self._version_for_action(current, target_status, request)
        return self._version_preview(
            action=action,
            record=record,
            request_summary={"budget_version_id": budget_version_id, "action": action_key, **request.model_dump()},
            validation_errors=self._validate_version_action(current, record, versions, request),
            status_before=current["status"],
        )

    def commit_version_action(
        self,
        budget_version_id: str,
        action_key: str,
        request: BudgetVersionActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action, _target_status = self._version_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_version_action(budget_version_id, action_key, request)
        self._raise_for_invalid_preview(preview)
        versions = self._read_versions_without_mutation()
        current = self._find_version(versions, budget_version_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Budget version not found: {budget_version_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(BUDGET_VERSIONS_WORKFLOW, action, budget_version_id, "budget_version")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=preview["preview"]["budget_version"]["status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._version_result_summary(preview["preview"]["budget_version"], action_key),
            timestamp=timestamp,
        )
        updated = self._stamp_version(
            {
                **preview["preview"]["budget_version"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=False,
        )
        self._replace_version(versions, budget_version_id, updated)
        self._write_versions(versions)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"budget_version": updated})

    def preview_create_line(self, request: BudgetLineCreateRequest) -> dict[str, Any]:
        versions = self._read_versions_without_mutation()
        lines = self._read_lines_without_mutation()
        version = self._find_version(versions, request.budget_version_id or request.budget_version_code)
        record = self._new_line(request, version)
        return self._line_preview(
            action="CREATE_BUDGET_LINE",
            record=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_line_create(record, version, lines),
        )

    def commit_create_line(
        self,
        request: BudgetLineCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_BUDGET_LINE")
        preview = self.preview_create_line(request)
        self._raise_for_invalid_preview(preview)
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(BUDGET_LINES_WORKFLOW, "CREATE_BUDGET_LINE", preview["record_id"], "budget_line")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=preview["preview"]["budget_line"]["line_status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._line_result_summary(preview["preview"]["budget_line"], "created"),
            timestamp=timestamp,
        )
        record = self._stamp_line(
            preview["preview"]["budget_line"],
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        self._write_lines([*self._read_lines_without_mutation(), record])
        self._refresh_version_totals(record["budget_version_id"], operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"budget_line": record})

    def preview_update_line(self, budget_line_id: str, request: BudgetLineUpdateRequest) -> dict[str, Any]:
        lines = self._read_lines_without_mutation()
        current = self._find_line(lines, budget_line_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Budget line not found: {budget_line_id}")
        versions = self._read_versions_without_mutation()
        version = self._find_version(versions, current["budget_version_id"])
        record = self._line_from_update(current, request, version)
        return self._line_preview(
            action="UPDATE_BUDGET_LINE",
            record=record,
            request_summary={"budget_line_id": budget_line_id, **request.model_dump()},
            validation_errors=self._validate_line_update(record, version, lines, current),
            status_before=current["line_status"],
        )

    def commit_update_line(
        self,
        budget_line_id: str,
        request: BudgetLineUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_BUDGET_LINE")
        preview = self.preview_update_line(budget_line_id, request)
        self._raise_for_invalid_preview(preview)
        lines = self._read_lines_without_mutation()
        current = self._find_line(lines, budget_line_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Budget line not found: {budget_line_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(BUDGET_LINES_WORKFLOW, "UPDATE_BUDGET_LINE", budget_line_id, "budget_line")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before=current["line_status"],
            status_after=preview["preview"]["budget_line"]["line_status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._line_result_summary(preview["preview"]["budget_line"], "updated"),
            timestamp=timestamp,
        )
        updated = self._stamp_line(
            {
                **preview["preview"]["budget_line"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=False,
        )
        self._replace_line(lines, budget_line_id, updated)
        self._write_lines(lines)
        self._refresh_version_totals(updated["budget_version_id"], operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"budget_line": updated})

    def preview_line_action(self, budget_line_id: str, action_key: str, request: BudgetLineActionRequest) -> dict[str, Any]:
        if action_key.strip().lower() != "void":
            raise HTTPException(status_code=404, detail=f"Unsupported budget line action: {action_key}")
        lines = self._read_lines_without_mutation()
        current = self._find_line(lines, budget_line_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Budget line not found: {budget_line_id}")
        version = self._find_version(self._read_versions_without_mutation(), current["budget_version_id"])
        record = {**current, "line_status": "Voided", "memo": request.void_reason.strip() or current["memo"]}
        return self._line_preview(
            action="VOID_BUDGET_LINE",
            record=record,
            request_summary={"budget_line_id": budget_line_id, "action": action_key, **request.model_dump()},
            validation_errors=self._validate_line_void(current, version, request),
            status_before=current["line_status"],
        )

    def commit_line_action(
        self,
        budget_line_id: str,
        action_key: str,
        request: BudgetLineActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        if action_key.strip().lower() != "void":
            raise HTTPException(status_code=404, detail=f"Unsupported budget line action: {action_key}")
        confirmed = enforce_confirm_generation_header(confirmation_header, action="VOID_BUDGET_LINE")
        preview = self.preview_line_action(budget_line_id, action_key, request)
        self._raise_for_invalid_preview(preview)
        lines = self._read_lines_without_mutation()
        current = self._find_line(lines, budget_line_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Budget line not found: {budget_line_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(BUDGET_LINES_WORKFLOW, "VOID_BUDGET_LINE", budget_line_id, "budget_line")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before=current["line_status"],
            status_after="Voided",
            confirmed=confirmed,
            preview=preview,
            result_summary=self._line_result_summary(preview["preview"]["budget_line"], "voided"),
            timestamp=timestamp,
        )
        updated = self._stamp_line(
            {
                **preview["preview"]["budget_line"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=False,
        )
        self._replace_line(lines, budget_line_id, updated)
        self._write_lines(lines)
        self._refresh_version_totals(updated["budget_version_id"], operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"budget_line": updated})

    def budget_vs_actual_report(self, filters: BudgetVsActualFilters | None = None) -> dict[str, Any]:
        active_filters = filters or BudgetVsActualFilters()
        self._validate_report_filters(active_filters)
        versions = self._matching_report_versions(active_filters)
        version_ids = {version["budget_version_id"] for version in versions}
        accounts_by_code = {account["account_code"].lower(): account for account in self.accounts_service.list_accounts()}
        periods_by_id = {period["period_id"]: period for period in self.fiscal_periods_service.list_periods()}
        budget_lines = [
            line
            for line in self._read_lines_without_mutation()
            if line["budget_version_id"] in version_ids and line["line_status"] == "Active"
        ]
        budget_lines = [line for line in budget_lines if self._budget_line_matches_report_filters(line, active_filters)]
        actuals = self._actuals_by_key(active_filters, periods_by_id, accounts_by_code)
        rows = []
        seen_keys = set()
        versions_by_id = {version["budget_version_id"]: version for version in versions}
        for line in budget_lines:
            budget_amount = self._parse_decimal(line["budget_amount"]) or ZERO
            if budget_amount == ZERO and not active_filters.include_zero_budget:
                continue
            key = self._report_key(line["budget_version_id"], line["period_id"], line["account_code"], line["department"], line["project"])
            seen_keys.add(key)
            actual = actuals.get((line["period_id"], line["account_code"].lower(), line["department"], line["project"]), self._empty_actual())
            if actual["actual_amount"] == ZERO and not active_filters.include_zero_actual:
                continue
            row = self._budget_vs_actual_row(
                version=versions_by_id[line["budget_version_id"]],
                line=line,
                period=periods_by_id.get(line["period_id"], {}),
                budget_amount=budget_amount,
                actual=actual,
            )
            if self._row_passes_variance_threshold(row, active_filters):
                rows.append(row)

        if active_filters.include_zero_budget:
            for (period_id, account_code_lower, department, project), actual in actuals.items():
                if actual["actual_amount"] == ZERO and not active_filters.include_zero_actual:
                    continue
                for version in versions:
                    key = self._report_key(version["budget_version_id"], period_id, account_code_lower, department, project)
                    if key in seen_keys:
                        continue
                    account = accounts_by_code.get(account_code_lower, {})
                    period = periods_by_id.get(period_id, {})
                    line = self._synthetic_budget_line(version, account, period, department, project)
                    if not self._budget_line_matches_report_filters(line, active_filters):
                        continue
                    row = self._budget_vs_actual_row(
                        version=version,
                        line=line,
                        period=period,
                        budget_amount=ZERO,
                        actual=actual,
                    )
                    if self._row_passes_variance_threshold(row, active_filters):
                        rows.append(row)

        rows.sort(key=lambda row: (row["budget_version_code"], row["period_number"], row["account_code"], row["department"], row["project"]))
        totals = self._report_totals(rows)
        version_code = active_filters.budget_version_code or (versions[0]["budget_version_code"] if len(versions) == 1 else "")
        scenario = active_filters.scenario or (versions[0]["scenario"] if len(versions) == 1 else "")
        currency = active_filters.currency or (versions[0]["currency"] if len(versions) == 1 else "")
        return {
            "report": "Budget vs Actual",
            "status": "ok",
            "rows": rows,
            "generated_at": normalize_timestamp(),
            "fiscal_year": active_filters.fiscal_year,
            "budget_version_code": version_code,
            "scenario": scenario,
            "currency": currency,
            **totals,
            "filters_applied": self._filters_payload(active_filters),
            "report_basis": "active_or_selected_budget_versions_and_posted_gl_journals",
        }

    def _new_version(self, request: BudgetVersionCreateRequest) -> dict[str, Any]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.budget_version_code,
            sequence_code=BUDGET_VERSION_SEQUENCE_CODE,
            module="Planning & Analytics",
            document_type="Budget Version",
        )
        code = numbering["document_number"]
        record = {
            "budget_version_id": self._budget_version_id(code),
            "budget_version_code": code,
            "budget_version_name": request.budget_version_name.strip(),
            "fiscal_year": request.fiscal_year.strip(),
            "scenario": request.scenario.strip() or "Original Budget",
            "status": "Draft",
            "approval_status": "Draft",
            "currency": request.currency.strip().upper(),
            "description": request.description.strip(),
            "total_budget_amount": "0.00",
            "line_count": "0",
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "rejection_reason": "",
            "activated_at": "",
            "activated_by": "",
            "locked_at": "",
            "locked_by": "",
            "archived_at": "",
            "archived_by": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": BUDGET_VERSIONS_WORKFLOW,
            "source_operation_id": "",
        }
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        return record

    def _new_line(self, request: BudgetLineCreateRequest, version: dict[str, Any] | None) -> dict[str, Any]:
        account = self._find_account(request.account_code)
        period = self._find_period(request.period_id)
        version_code = version["budget_version_code"] if version else request.budget_version_code.strip()
        fiscal_year = version["fiscal_year"] if version else ""
        currency = (request.currency.strip().upper() or (version["currency"] if version else "")).upper()
        return {
            "budget_line_id": self._budget_line_id(version_code, request.period_id, request.account_code, request.department, request.project),
            "budget_version_id": version["budget_version_id"] if version else request.budget_version_id.strip(),
            "budget_version_code": version_code,
            "fiscal_year": fiscal_year,
            "period_id": request.period_id.strip(),
            "period_number": period.get("period_number", "") if period else "",
            "account_code": request.account_code.strip(),
            "account_name": account.get("account_name", "") if account else "",
            "account_type": account.get("account_type", "") if account else "",
            "department": request.department.strip(),
            "project": request.project.strip(),
            "budget_amount": self._format_money(self._parse_decimal(request.budget_amount) or ZERO),
            "currency": currency,
            "line_status": "Active",
            "memo": request.memo.strip(),
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": BUDGET_LINES_WORKFLOW,
            "source_operation_id": "",
        }

    def _line_from_update(
        self,
        current: dict[str, Any],
        request: BudgetLineUpdateRequest,
        version: dict[str, Any] | None,
    ) -> dict[str, Any]:
        account = self._find_account(request.account_code)
        period = self._find_period(request.period_id)
        return {
            **current,
            "period_id": request.period_id.strip(),
            "period_number": period.get("period_number", "") if period else "",
            "account_code": request.account_code.strip(),
            "account_name": account.get("account_name", "") if account else "",
            "account_type": account.get("account_type", "") if account else "",
            "department": request.department.strip(),
            "project": request.project.strip(),
            "budget_amount": self._format_money(self._parse_decimal(request.budget_amount) or ZERO),
            "currency": (request.currency.strip().upper() or (version["currency"] if version else current["currency"])).upper(),
            "memo": request.memo.strip(),
        }

    def _version_for_action(
        self,
        current: dict[str, Any],
        target_status: str,
        request: BudgetVersionActionRequest,
    ) -> dict[str, Any]:
        record = {**current, "status": target_status, "approval_status": self._approval_status_for(target_status)}
        if target_status == "Rejected":
            record["rejection_reason"] = request.rejection_reason.strip()
        return record

    def _validate_version_create(
        self,
        record: dict[str, Any],
        versions: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_version_common(record)
        if record["budget_version_code"] and self._find_version(versions, record["budget_version_code"]):
            errors.append(validation_error(field="budget_version_code", code="duplicate", message="Budget version code must be unique.", value=record["budget_version_code"]))
        return errors

    def _validate_version_update(
        self,
        record: dict[str, Any],
        versions: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = self._validate_version_common(record)
        if current["status"] != "Draft":
            errors.append(validation_error(field="status", code="immutable", message="Only Draft budget versions may be edited.", value=current["status"]))
        for other in versions:
            if other["budget_version_id"] != current["budget_version_id"] and other["budget_version_code"].lower() == record["budget_version_code"].lower():
                errors.append(validation_error(field="budget_version_code", code="duplicate", message="Budget version code must be unique.", value=record["budget_version_code"]))
        return errors

    def _validate_version_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        versions: list[dict[str, Any]],
        request: BudgetVersionActionRequest,
    ) -> list[dict[str, Any]]:
        errors = []
        target_status = record["status"]
        if target_status not in VERSION_TRANSITIONS.get(current["status"], set()):
            errors.append(validation_error(field="status", code="invalid_transition", message=f"Cannot transition budget version from {current['status']} to {target_status}.", value=target_status))
        if target_status == "Rejected" and not request.rejection_reason.strip():
            errors.append(validation_error(field="rejection_reason", code="required", message="Rejection reason is required."))
        if target_status == "Active":
            for other in versions:
                if other["budget_version_id"] == current["budget_version_id"]:
                    continue
                if (
                    other["status"] == "Active"
                    and other["fiscal_year"] == current["fiscal_year"]
                    and other["scenario"] == current["scenario"]
                    and other["currency"] == current["currency"]
                ):
                    errors.append(validation_error(field="status", code="active_budget_exists", message="Only one Active budget version is allowed per fiscal year, scenario, and currency.", value=other["budget_version_code"]))
        return errors

    def _validate_version_common(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["budget_version_code", "budget_version_name", "fiscal_year", "scenario", "currency"]:
            if not str(record.get(field, "")).strip():
                errors.append(validation_error(field=field, code="required", message=f"{field.replace('_', ' ').title()} is required."))
        if record["scenario"] and record["scenario"] not in SCENARIOS:
            errors.append(validation_error(field="scenario", code="unsupported_scenario", message="Budget scenario is not supported.", value=record["scenario"]))
        elif record["scenario"] not in OPERATIONAL_SCENARIOS:
            errors.append(validation_error(field="scenario", code="future_scenario", message="Forecast and What-If scenarios are documented future planning scenarios.", value=record["scenario"]))
        errors.extend(self._validate_currency(record["currency"]))
        if record["status"] not in BUDGET_VERSION_STATUSES:
            errors.append(validation_error(field="status", code="unsupported_status", message="Budget version status is not supported.", value=record["status"]))
        if record["fiscal_year"] and not self._periods_for_year(record["fiscal_year"]):
            errors.append(validation_error(field="fiscal_year", code="periods_not_found", message="Fiscal year must have fiscal periods before budgeting.", value=record["fiscal_year"]))
        return errors

    def _validate_line_create(
        self,
        record: dict[str, Any],
        version: dict[str, Any] | None,
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_line_common(record, version)
        if version and self._find_duplicate_line(lines, record):
            errors.append(validation_error(field="budget_line", code="duplicate", message="Budget line already exists for version/account/period/department/project."))
        return errors

    def _validate_line_update(
        self,
        record: dict[str, Any],
        version: dict[str, Any] | None,
        lines: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = self._validate_line_common(record, version)
        if current["line_status"] == "Voided":
            errors.append(validation_error(field="line_status", code="immutable", message="Voided budget lines are immutable.", value=current["line_status"]))
        duplicate = self._find_duplicate_line(lines, record, exclude_line_id=current["budget_line_id"])
        if duplicate:
            errors.append(validation_error(field="budget_line", code="duplicate", message="Budget line already exists for version/account/period/department/project."))
        return errors

    def _validate_line_void(
        self,
        current: dict[str, Any],
        version: dict[str, Any] | None,
        request: BudgetLineActionRequest,
    ) -> list[dict[str, Any]]:
        errors = []
        if not version:
            errors.append(validation_error(field="budget_version_id", code="not_found", message="Budget version must exist."))
        elif version["status"] != "Draft":
            errors.append(validation_error(field="budget_version_id", code="version_not_draft", message="Budget lines may be voided only while the budget version is Draft.", value=version["status"]))
        if current["line_status"] == "Voided":
            errors.append(validation_error(field="line_status", code="already_voided", message="Budget line is already Voided."))
        if not request.void_reason.strip():
            errors.append(validation_error(field="void_reason", code="required", message="Void reason is required."))
        return errors

    def _validate_line_common(
        self,
        record: dict[str, Any],
        version: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = []
        if not record["budget_version_id"] and not record["budget_version_code"]:
            errors.append(validation_error(field="budget_version_id", code="required", message="Budget version ID or code is required."))
        if not version:
            errors.append(validation_error(field="budget_version_id", code="not_found", message="Budget version must exist.", value=record["budget_version_id"] or record["budget_version_code"]))
        elif version["status"] != "Draft":
            errors.append(validation_error(field="budget_version_id", code="version_not_draft", message="Budget lines may be changed only while the budget version is Draft.", value=version["status"]))
        for field in ["period_id", "account_code", "budget_amount", "currency"]:
            if not str(record.get(field, "")).strip():
                errors.append(validation_error(field=field, code="required", message=f"{field.replace('_', ' ').title()} is required."))
        errors.extend(self._validate_currency(record["currency"]))
        amount = self._parse_decimal(record["budget_amount"])
        if amount is None:
            errors.append(validation_error(field="budget_amount", code="invalid_amount", message="Budget amount must be numeric.", value=record["budget_amount"]))
        if version and record["currency"] != version["currency"]:
            errors.append(validation_error(field="currency", code="currency_mismatch", message="Budget line currency must match budget version currency.", value=record["currency"]))
        period = self._find_period(record["period_id"])
        if not period:
            errors.append(validation_error(field="period_id", code="not_found", message="Fiscal period must exist.", value=record["period_id"]))
        elif version and period["fiscal_year"] != version["fiscal_year"]:
            errors.append(validation_error(field="period_id", code="fiscal_year_mismatch", message="Fiscal period must belong to the budget version fiscal year.", value=record["period_id"]))
        account = self._find_account(record["account_code"])
        if not account:
            errors.append(validation_error(field="account_code", code="not_found", message="GL account must exist.", value=record["account_code"]))
        elif account["status"] != "Active" or not account["is_posting_account"]:
            errors.append(validation_error(field="account_code", code="not_active_posting_account", message="GL account must be Active and posting-enabled.", value=record["account_code"]))
        if record["line_status"] not in BUDGET_LINE_STATUSES:
            errors.append(validation_error(field="line_status", code="unsupported_status", message="Budget line status is not supported.", value=record["line_status"]))
        return errors

    def _validate_report_filters(self, filters: BudgetVsActualFilters) -> None:
        if filters.currency and not CURRENCY_PATTERN.match(filters.currency):
            raise HTTPException(status_code=400, detail="currency must be a three-letter uppercase code")
        if filters.variance_threshold_percent:
            try:
                Decimal(filters.variance_threshold_percent)
            except InvalidOperation as exc:
                raise HTTPException(status_code=400, detail="variance_threshold_percent must be numeric") from exc

    def _version_preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        context = self._context(BUDGET_VERSIONS_WORKFLOW, action, record["budget_version_id"], "budget_version")
        return build_preview_response(
            context=context,
            request_summary=request_summary,
            preview_payload={
                "budget_version": record,
                "status_before": status_before,
                "status_after": record["status"],
                "numbering_sequence": record.get("_numbering_sequence", {}),
                "approval_rule_applied": self.config_resolver_service.approval_rule_applied(
                    module="Planning & Analytics",
                    workflow=BUDGET_VERSIONS_WORKFLOW,
                    amount=record.get("total_budget_amount", "0.00"),
                    currency=record.get("currency", ""),
                ),
            },
            impact_summary=self._version_result_summary(record, action.lower()),
            validation_errors=validation_errors,
        )

    def _line_preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        context = self._context(BUDGET_LINES_WORKFLOW, action, record["budget_line_id"], "budget_line")
        return build_preview_response(
            context=context,
            request_summary=request_summary,
            preview_payload={
                "budget_line": record,
                "status_before": status_before,
                "status_after": record["line_status"],
            },
            impact_summary=self._line_result_summary(record, action.lower()),
            validation_errors=validation_errors,
        )

    def _audit_event(
        self,
        *,
        context: WorkflowContext,
        actor: str,
        status_before: str,
        status_after: str,
        confirmed: bool,
        preview: dict[str, Any],
        result_summary: dict[str, Any],
        timestamp: str,
    ) -> dict[str, Any]:
        return create_audit_event(
            context=context,
            actor=actor,
            status_before=status_before,
            status_after=status_after,
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(
            status_code=422,
            detail={
                "status": "validation_failed",
                "validation": preview["validation"],
                "preview_hash": preview["preview_hash"],
            },
        )

    def _consume_numbering_sequence(
        self,
        preview: dict[str, Any],
        actor: str,
        operation_id: str,
    ) -> dict[str, Any]:
        numbering = preview["preview"].get("numbering_sequence", {})
        if numbering.get("source") != "sequence":
            return {"consumed": False, "source": numbering.get("source", "manual")}
        return self.config_resolver_service.consume_next_document_number_on_commit(
            sequence_code=numbering.get("sequence_code", BUDGET_VERSION_SEQUENCE_CODE),
            expected_document_number=numbering.get("document_number", ""),
            actor=actor,
            operation_id=operation_id,
            source_workflow=BUDGET_VERSIONS_WORKFLOW,
        )

    def _with_line_totals(
        self,
        version: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> dict[str, Any]:
        version_lines = [line for line in lines if line["budget_version_id"] == version["budget_version_id"] and line["line_status"] == "Active"]
        total = sum((self._parse_decimal(line["budget_amount"]) or ZERO for line in version_lines), ZERO)
        return {**version, "total_budget_amount": self._format_money(total), "line_count": str(len(version_lines))}

    def _refresh_version_totals(
        self,
        budget_version_id: str,
        *,
        operation_id: str,
        actor: str,
        timestamp: str,
    ) -> None:
        versions = self._read_versions_without_mutation()
        version = self._find_version(versions, budget_version_id)
        if not version:
            return
        updated = {
            **self._with_line_totals(version, self._read_lines_without_mutation()),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_operation_id": operation_id,
        }
        self._replace_version(versions, budget_version_id, updated)
        self._write_versions(versions)

    def _sync_version_lines(
        self,
        version: dict[str, Any],
        *,
        operation_id: str,
        actor: str,
        timestamp: str,
    ) -> None:
        lines = self._read_lines_without_mutation()
        changed = False
        for index, line in enumerate(lines):
            if line["budget_version_id"] != version["budget_version_id"]:
                continue
            lines[index] = {
                **line,
                "budget_version_code": version["budget_version_code"],
                "fiscal_year": version["fiscal_year"],
                "currency": version["currency"],
                "updated_at": timestamp,
                "updated_by": actor,
                "source_operation_id": operation_id,
            }
            changed = True
        if changed:
            self._write_lines(lines)
            self._refresh_version_totals(version["budget_version_id"], operation_id=operation_id, actor=actor, timestamp=timestamp)

    def _stamp_version(
        self,
        record: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool,
    ) -> dict[str, Any]:
        stamped = {
            **record,
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": BUDGET_VERSIONS_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            stamped["created_at"] = timestamp
            stamped["created_by"] = actor
        if record["status"] == "Pending Approval" and not stamped["submitted_at"]:
            stamped["submitted_at"] = timestamp
            stamped["submitted_by"] = actor
        if record["status"] == "Approved" and not stamped["approved_at"]:
            stamped["approved_at"] = timestamp
            stamped["approved_by"] = actor
        if record["status"] == "Rejected" and not stamped["rejected_at"]:
            stamped["rejected_at"] = timestamp
            stamped["rejected_by"] = actor
        if record["status"] == "Active" and not stamped["activated_at"]:
            stamped["activated_at"] = timestamp
            stamped["activated_by"] = actor
        if record["status"] == "Locked" and not stamped["locked_at"]:
            stamped["locked_at"] = timestamp
            stamped["locked_by"] = actor
        if record["status"] == "Archived" and not stamped["archived_at"]:
            stamped["archived_at"] = timestamp
            stamped["archived_by"] = actor
        return stamped

    def _stamp_line(
        self,
        record: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool,
    ) -> dict[str, Any]:
        stamped = {
            **record,
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": BUDGET_LINES_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            stamped["created_at"] = timestamp
            stamped["created_by"] = actor
        return stamped

    def _posted_actual_lines(self) -> list[dict[str, Any]]:
        periods_by_id = {period["period_id"]: period for period in self.fiscal_periods_service.list_periods()}
        accounts_by_code = {account["account_code"].lower(): account for account in self.accounts_service.list_accounts()}
        posted_journals = {journal["journal_id"]: journal for journal in read_erp_csv(self.journal_entries_path) if journal.get("status") == "Posted"}
        actuals = []
        for line in read_erp_csv(self.journal_lines_path):
            journal = posted_journals.get(line.get("journal_id", ""))
            if not journal:
                continue
            account = accounts_by_code.get(line.get("account_code", "").lower(), {})
            period = periods_by_id.get(journal.get("period_id", ""), {})
            actuals.append(
                {
                    "journal_id": journal["journal_id"],
                    "posting_date": journal.get("posting_date", ""),
                    "period_id": journal.get("period_id", ""),
                    "fiscal_year": period.get("fiscal_year", ""),
                    "period_number": period.get("period_number", ""),
                    "account_code": line.get("account_code", ""),
                    "account_type": account.get("account_type", ""),
                    "department": line.get("department", ""),
                    "project": line.get("project", ""),
                    "actual_amount": self._actual_amount(line, account),
                }
            )
        return actuals

    def _actuals_by_key(
        self,
        filters: BudgetVsActualFilters,
        periods_by_id: dict[str, dict[str, Any]],
        accounts_by_code: dict[str, dict[str, Any]],
    ) -> dict[tuple[str, str, str, str], dict[str, Any]]:
        posted_journals = {journal["journal_id"]: journal for journal in read_erp_csv(self.journal_entries_path) if journal.get("status") == "Posted"}
        actuals: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        for line in read_erp_csv(self.journal_lines_path):
            journal = posted_journals.get(line.get("journal_id", ""))
            if not journal:
                continue
            period = periods_by_id.get(journal.get("period_id", ""), {})
            account = accounts_by_code.get(line.get("account_code", "").lower(), {})
            if filters.fiscal_year and period.get("fiscal_year") != filters.fiscal_year:
                continue
            if filters.period_id and journal.get("period_id") != filters.period_id:
                continue
            if filters.account_code and line.get("account_code", "").lower() != filters.account_code.lower():
                continue
            if filters.account_type and account.get("account_type") != filters.account_type:
                continue
            if filters.department and line.get("department", "") != filters.department:
                continue
            if filters.project and line.get("project", "") != filters.project:
                continue
            key = (journal.get("period_id", ""), line.get("account_code", "").lower(), line.get("department", ""), line.get("project", ""))
            current = actuals.setdefault(
                key,
                {
                    "actual_amount": ZERO,
                    "actual_activity_count": 0,
                    "last_actual_posting_date": "",
                },
            )
            current["actual_amount"] += self._actual_amount(line, account)
            current["actual_activity_count"] += 1
            posting_date = journal.get("posting_date", "")
            if posting_date > current["last_actual_posting_date"]:
                current["last_actual_posting_date"] = posting_date
        return actuals

    def _actual_amount(self, line: dict[str, Any], account: dict[str, Any]) -> Decimal:
        debit = self._parse_decimal(line.get("debit", "0")) or ZERO
        credit = self._parse_decimal(line.get("credit", "0")) or ZERO
        account_type = account.get("account_type", "")
        if account_type in {"Revenue", "Liability", "Equity"}:
            return credit - debit
        return debit - credit

    def _budget_vs_actual_row(
        self,
        *,
        version: dict[str, Any],
        line: dict[str, Any],
        period: dict[str, Any],
        budget_amount: Decimal,
        actual: dict[str, Any],
    ) -> dict[str, Any]:
        actual_amount = actual["actual_amount"]
        variance = actual_amount - budget_amount
        variance_percent = ZERO if budget_amount == ZERO else (variance / abs(budget_amount)) * Decimal("100")
        return {
            "budget_version_id": version["budget_version_id"],
            "budget_version_code": version["budget_version_code"],
            "fiscal_year": version["fiscal_year"],
            "period_id": line["period_id"],
            "period_number": line["period_number"] or period.get("period_number", ""),
            "account_code": line["account_code"],
            "account_name": line["account_name"],
            "account_type": line["account_type"],
            "department": line["department"],
            "project": line["project"],
            "budget_amount": self._format_money(budget_amount),
            "actual_amount": self._format_money(actual_amount),
            "variance_amount": self._format_money(variance),
            "variance_percent": self._format_percent(variance_percent),
            "variance_status": self._variance_status(variance, line["account_type"]),
            "currency": version["currency"],
            "actual_activity_count": actual["actual_activity_count"],
            "last_actual_posting_date": actual["last_actual_posting_date"],
        }

    def _report_totals(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        total_budget = sum((self._parse_decimal(row["budget_amount"]) or ZERO for row in rows), ZERO)
        total_actual = sum((self._parse_decimal(row["actual_amount"]) or ZERO for row in rows), ZERO)
        total_variance = total_actual - total_budget
        total_variance_percent = ZERO if total_budget == ZERO else (total_variance / abs(total_budget)) * Decimal("100")
        return {
            "row_count": len(rows),
            "account_count": len({row["account_code"] for row in rows}),
            "total_budget_amount": self._format_money(total_budget),
            "total_actual_amount": self._format_money(total_actual),
            "total_variance_amount": self._format_money(total_variance),
            "total_variance_percent": self._format_percent(total_variance_percent),
            "favorable_variance_count": sum(1 for row in rows if row["variance_status"] == "Favorable"),
            "unfavorable_variance_count": sum(1 for row in rows if row["variance_status"] == "Unfavorable"),
        }

    def _matching_report_versions(self, filters: BudgetVsActualFilters) -> list[dict[str, Any]]:
        lines = self._read_lines_without_mutation()
        versions = [self._with_line_totals(version, lines) for version in self._read_versions_without_mutation()]
        if filters.budget_version_id or filters.budget_version_code:
            version = self._find_version(versions, filters.budget_version_id or filters.budget_version_code)
            return [version] if version else []
        versions = [version for version in versions if version["status"] == "Active"]
        if filters.fiscal_year:
            versions = [version for version in versions if version["fiscal_year"] == filters.fiscal_year]
        if filters.scenario:
            versions = [version for version in versions if version["scenario"] == filters.scenario]
        if filters.currency:
            versions = [version for version in versions if version["currency"] == filters.currency]
        return versions

    def _budget_line_matches_report_filters(
        self,
        line: dict[str, Any],
        filters: BudgetVsActualFilters,
    ) -> bool:
        return not (
            (filters.fiscal_year and line["fiscal_year"] != filters.fiscal_year)
            or (filters.period_id and line["period_id"] != filters.period_id)
            or (filters.account_code and line["account_code"].lower() != filters.account_code.lower())
            or (filters.account_type and line["account_type"] != filters.account_type)
            or (filters.department and line["department"] != filters.department)
            or (filters.project and line["project"] != filters.project)
            or (filters.currency and line["currency"] != filters.currency)
        )

    def _row_passes_variance_threshold(
        self,
        row: dict[str, Any],
        filters: BudgetVsActualFilters,
    ) -> bool:
        if not filters.variance_threshold_percent:
            return True
        threshold = abs(Decimal(filters.variance_threshold_percent))
        return abs(self._parse_decimal(row["variance_percent"]) or ZERO) >= threshold

    def _synthetic_budget_line(
        self,
        version: dict[str, Any],
        account: dict[str, Any],
        period: dict[str, Any],
        department: str,
        project: str,
    ) -> dict[str, Any]:
        return {
            "budget_version_id": version["budget_version_id"],
            "budget_version_code": version["budget_version_code"],
            "fiscal_year": period.get("fiscal_year", version["fiscal_year"]),
            "period_id": period.get("period_id", ""),
            "period_number": period.get("period_number", ""),
            "account_code": account.get("account_code", ""),
            "account_name": account.get("account_name", ""),
            "account_type": account.get("account_type", ""),
            "department": department,
            "project": project,
            "currency": version["currency"],
        }

    def _empty_actual(self) -> dict[str, Any]:
        return {"actual_amount": ZERO, "actual_activity_count": 0, "last_actual_posting_date": ""}

    def _variance_status(self, variance: Decimal, account_type: str) -> str:
        if variance == ZERO:
            return "On Target"
        if account_type == "Expense":
            return "Favorable" if variance < ZERO else "Unfavorable"
        return "Favorable" if variance > ZERO else "Unfavorable"

    def _find_duplicate_line(
        self,
        lines: list[dict[str, Any]],
        record: dict[str, Any],
        *,
        exclude_line_id: str = "",
    ) -> dict[str, Any] | None:
        for line in lines:
            if exclude_line_id and line["budget_line_id"] == exclude_line_id:
                continue
            if line["line_status"] == "Voided":
                continue
            if (
                line["budget_version_id"] == record["budget_version_id"]
                and line["period_id"] == record["period_id"]
                and line["account_code"].lower() == record["account_code"].lower()
                and line["department"] == record["department"]
                and line["project"] == record["project"]
            ):
                return line
        return None

    def _find_version(
        self,
        versions: list[dict[str, Any]],
        budget_version_id_or_code: str,
    ) -> dict[str, Any] | None:
        lookup = budget_version_id_or_code.strip().lower()
        return next(
            (
                version
                for version in versions
                if version["budget_version_id"].lower() == lookup
                or version["budget_version_code"].lower() == lookup
            ),
            None,
        )

    def _find_line(
        self,
        lines: list[dict[str, Any]],
        budget_line_id: str,
    ) -> dict[str, Any] | None:
        lookup = budget_line_id.strip().lower()
        return next((line for line in lines if line["budget_line_id"].lower() == lookup), None)

    def _find_account(self, account_code: str) -> dict[str, Any] | None:
        lookup = account_code.strip().lower()
        return next((account for account in self.accounts_service.list_accounts() if account["account_code"].lower() == lookup), None)

    def _find_period(self, period_id: str) -> dict[str, Any] | None:
        lookup = period_id.strip()
        return next((period for period in self.fiscal_periods_service.list_periods() if period["period_id"] == lookup), None)

    def _periods_for_year(self, fiscal_year: str) -> list[dict[str, Any]]:
        return [period for period in self.fiscal_periods_service.list_periods() if period["fiscal_year"] == fiscal_year]

    def _lines_for_version(
        self,
        lines: list[dict[str, Any]],
        budget_version_id: str,
    ) -> list[dict[str, Any]]:
        return [line for line in lines if line["budget_version_id"] == budget_version_id]

    def _read_versions_without_mutation(self) -> list[dict[str, Any]]:
        return read_erp_csv(self.versions_path)

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        return read_erp_csv(self.lines_path)

    def _write_versions(self, versions: list[dict[str, Any]]) -> None:
        write_erp_csv(self.versions_path, versions, BUDGET_VERSION_FIELDS)

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(self.lines_path, lines, BUDGET_LINE_FIELDS)

    def _replace_version(
        self,
        versions: list[dict[str, Any]],
        budget_version_id: str,
        updated: dict[str, Any],
    ) -> None:
        for index, version in enumerate(versions):
            if version["budget_version_id"] == budget_version_id:
                versions[index] = updated
                return
        raise HTTPException(status_code=404, detail=f"Budget version not found: {budget_version_id}")

    def _replace_line(
        self,
        lines: list[dict[str, Any]],
        budget_line_id: str,
        updated: dict[str, Any],
    ) -> None:
        for index, line in enumerate(lines):
            if line["budget_line_id"] == budget_line_id:
                lines[index] = updated
                return
        raise HTTPException(status_code=404, detail=f"Budget line not found: {budget_line_id}")

    def _version_action(self, action_key: str) -> tuple[str, str]:
        action = action_key.strip().lower()
        if action not in VERSION_ACTIONS:
            raise HTTPException(status_code=404, detail=f"Unsupported budget version action: {action_key}")
        return VERSION_ACTIONS[action]

    def _approval_status_for(self, status: str) -> str:
        if status in {"Draft", "Pending Approval", "Approved", "Rejected"}:
            return status
        return "Approved"

    def _version_result_summary(self, version: dict[str, Any], operation: str) -> dict[str, Any]:
        return {
            "budget_version_id": version["budget_version_id"],
            "budget_version_code": version["budget_version_code"],
            "fiscal_year": version["fiscal_year"],
            "scenario": version["scenario"],
            "currency": version["currency"],
            "status": version["status"],
            "approval_status": version["approval_status"],
            "line_count": version["line_count"],
            "total_budget_amount": version["total_budget_amount"],
            "operation": operation,
        }

    def _line_result_summary(self, line: dict[str, Any], operation: str) -> dict[str, Any]:
        return {
            "budget_line_id": line["budget_line_id"],
            "budget_version_id": line["budget_version_id"],
            "budget_version_code": line["budget_version_code"],
            "period_id": line["period_id"],
            "account_code": line["account_code"],
            "department": line["department"],
            "project": line["project"],
            "budget_amount": line["budget_amount"],
            "currency": line["currency"],
            "line_status": line["line_status"],
            "operation": operation,
        }

    def _context(
        self,
        workflow: str,
        action: str,
        record_id: str,
        record_type: str,
    ) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain=BUDGET_DOMAIN,
            workflow=workflow,
            action=action,
            record_type=record_type,
            record_id=record_id,
        )

    def _filters_payload(self, filters: BudgetVsActualFilters) -> dict[str, Any]:
        return {
            "fiscal_year": filters.fiscal_year,
            "period_id": filters.period_id,
            "budget_version_id": filters.budget_version_id,
            "budget_version_code": filters.budget_version_code,
            "scenario": filters.scenario,
            "account_code": filters.account_code,
            "account_type": filters.account_type,
            "department": filters.department,
            "project": filters.project,
            "currency": filters.currency,
            "include_zero_budget": filters.include_zero_budget,
            "include_zero_actual": filters.include_zero_actual,
            "variance_threshold_percent": filters.variance_threshold_percent,
        }

    def _report_key(
        self,
        version_id: str,
        period_id: str,
        account_code: str,
        department: str,
        project: str,
    ) -> tuple[str, str, str, str, str]:
        return (version_id, period_id, account_code.lower(), department, project)

    def _budget_version_id(self, budget_version_code: str) -> str:
        safe_code = "".join(ch if ch.isalnum() else "-" for ch in budget_version_code.upper()).strip("-")
        return f"BUDGET-{safe_code or 'VERSION'}"

    def _budget_line_id(
        self,
        version_code: str,
        period_id: str,
        account_code: str,
        department: str,
        project: str,
    ) -> str:
        raw = "-".join([version_code, period_id, account_code, department or "NO-DEPT", project or "NO-PROJECT"])
        safe = "".join(ch if ch.isalnum() else "-" for ch in raw.upper()).strip("-")
        return f"BUDGET-LINE-{safe or 'LINE'}"

    def _validate_currency(self, currency: str) -> list[dict[str, Any]]:
        if not currency or not CURRENCY_PATTERN.match(currency):
            return [validation_error(field="currency", code="invalid_currency", message="Currency must be a three-letter uppercase code.", value=currency)]
        return self.config_resolver_service.validate_active_currency(currency)

    def _parse_decimal(self, value: Any) -> Decimal | None:
        try:
            return Decimal(str(value or "0").replace(",", "").strip()).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return None

    def _format_money(self, value: Decimal) -> str:
        return f"{value.quantize(Decimal('0.01')):.2f}"

    def _format_percent(self, value: Decimal) -> str:
        return f"{value.quantize(Decimal('0.01')):.2f}"
