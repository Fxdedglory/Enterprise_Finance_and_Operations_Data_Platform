"""Planning and Analytics forecast management workflows and reports."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_budget_management import BudgetManagementService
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

FORECAST_VERSION_FIELDS = [
    "forecast_version_id",
    "forecast_version_code",
    "forecast_version_name",
    "fiscal_year",
    "scenario",
    "forecast_cycle",
    "baseline_budget_version_id",
    "baseline_budget_version_code",
    "status",
    "approval_status",
    "currency",
    "description",
    "total_forecast_amount",
    "line_count",
    "assumption_count",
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

FORECAST_LINE_FIELDS = [
    "forecast_line_id",
    "forecast_version_id",
    "forecast_version_code",
    "fiscal_year",
    "period_id",
    "period_number",
    "account_code",
    "account_name",
    "account_type",
    "department",
    "project",
    "forecast_amount",
    "currency",
    "driver_name",
    "driver_value",
    "driver_rate",
    "assumption_id",
    "line_status",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

FORECAST_ASSUMPTION_FIELDS = [
    "forecast_assumption_id",
    "forecast_version_id",
    "forecast_version_code",
    "assumption_code",
    "assumption_name",
    "assumption_type",
    "assumption_value",
    "assumption_unit",
    "status",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

SCENARIOS = {"Base Forecast", "Latest Estimate", "Optimistic", "Pessimistic", "What-If"}
OPERATIONAL_SCENARIOS = {"Base Forecast", "Latest Estimate"}
FORECAST_VERSION_STATUSES = {"Draft", "Pending Approval", "Approved", "Active", "Locked", "Rejected", "Archived"}
FORECAST_LINE_STATUSES = {"Active", "Voided"}
FORECAST_ASSUMPTION_STATUSES = {"Active", "Inactive"}
VERSION_ACTIONS = {
    "submit": ("SUBMIT_FORECAST_VERSION", "Pending Approval"),
    "approve": ("APPROVE_FORECAST_VERSION", "Approved"),
    "reject": ("REJECT_FORECAST_VERSION", "Rejected"),
    "activate": ("ACTIVATE_FORECAST_VERSION", "Active"),
    "lock": ("LOCK_FORECAST_VERSION", "Locked"),
    "archive": ("ARCHIVE_FORECAST_VERSION", "Archived"),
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
DEFAULT_ACTOR = "forecast.manager@example.com"
FORECAST_VERSIONS_WORKFLOW = "Forecast Versions"
FORECAST_LINES_WORKFLOW = "Forecast Lines"
FORECAST_ASSUMPTIONS_WORKFLOW = "Forecast Assumptions"
FORECAST_DOMAIN = "Planning & Analytics"
FORECAST_VERSION_SEQUENCE_CODE = "FORECAST_VERSION"


class ForecastVersionCreateRequest(BaseModel):
    forecast_version_code: str = ""
    forecast_version_name: str = ""
    fiscal_year: str = ""
    scenario: str = "Base Forecast"
    forecast_cycle: str = ""
    baseline_budget_version_id: str = ""
    baseline_budget_version_code: str = ""
    currency: str = "USD"
    description: str = ""
    actor: str = DEFAULT_ACTOR


class ForecastVersionUpdateRequest(BaseModel):
    forecast_version_name: str = ""
    fiscal_year: str = ""
    scenario: str = "Base Forecast"
    forecast_cycle: str = ""
    baseline_budget_version_id: str = ""
    baseline_budget_version_code: str = ""
    currency: str = "USD"
    description: str = ""
    actor: str = DEFAULT_ACTOR


class ForecastVersionActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    rejection_reason: str = ""


class ForecastLineCreateRequest(BaseModel):
    forecast_version_id: str = ""
    forecast_version_code: str = ""
    period_id: str = ""
    account_code: str = ""
    department: str = ""
    project: str = ""
    forecast_amount: str = "0.00"
    currency: str = ""
    driver_name: str = ""
    driver_value: str = ""
    driver_rate: str = ""
    assumption_id: str = ""
    memo: str = ""
    actor: str = DEFAULT_ACTOR


class ForecastLineUpdateRequest(BaseModel):
    period_id: str = ""
    account_code: str = ""
    department: str = ""
    project: str = ""
    forecast_amount: str = "0.00"
    currency: str = ""
    driver_name: str = ""
    driver_value: str = ""
    driver_rate: str = ""
    assumption_id: str = ""
    memo: str = ""
    actor: str = DEFAULT_ACTOR


class ForecastLineActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    void_reason: str = ""


class ForecastAssumptionRecordRequest(BaseModel):
    forecast_version_id: str = ""
    forecast_version_code: str = ""
    assumption_code: str = ""
    assumption_name: str = ""
    assumption_type: str = ""
    assumption_value: str = ""
    assumption_unit: str = ""
    status: str = "Active"
    memo: str = ""
    actor: str = DEFAULT_ACTOR


@dataclass(frozen=True)
class ForecastVsBudgetActualFilters:
    fiscal_year: str = ""
    period_id: str = ""
    forecast_version_id: str = ""
    forecast_version_code: str = ""
    budget_version_id: str = ""
    budget_version_code: str = ""
    scenario: str = ""
    forecast_cycle: str = ""
    account_code: str = ""
    account_type: str = ""
    department: str = ""
    project: str = ""
    currency: str = ""
    include_zero_budget: bool = False
    include_zero_forecast: bool = False
    include_zero_actual: bool = True
    variance_threshold_percent: str = ""


class ForecastManagementService:
    def __init__(
        self,
        *,
        versions_path: Path = ERP_DATA_ROOT / "forecast_versions.csv",
        lines_path: Path = ERP_DATA_ROOT / "forecast_lines.csv",
        assumptions_path: Path = ERP_DATA_ROOT / "forecast_assumptions.csv",
        journal_entries_path: Path = ERP_DATA_ROOT / "journal_entries.csv",
        journal_lines_path: Path = ERP_DATA_ROOT / "journal_entry_lines.csv",
        accounts_service: ChartOfAccountsService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        budget_management_service: BudgetManagementService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.versions_path = versions_path
        self.lines_path = lines_path
        self.assumptions_path = assumptions_path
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
        self.budget_management_service = budget_management_service or BudgetManagementService(
            accounts_service=self.accounts_service,
            fiscal_periods_service=self.fiscal_periods_service,
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_forecast_files(self) -> None:
        if not self.versions_path.exists():
            write_erp_csv(self.versions_path, [], FORECAST_VERSION_FIELDS)
        if not self.lines_path.exists():
            write_erp_csv(self.lines_path, [], FORECAST_LINE_FIELDS)
        if not self.assumptions_path.exists():
            write_erp_csv(self.assumptions_path, [], FORECAST_ASSUMPTION_FIELDS)

    def list_forecast_versions(self) -> list[dict[str, Any]]:
        self.ensure_forecast_files()
        versions = [self._with_version_totals(version) for version in self._read_versions_without_mutation()]
        return sorted(versions, key=lambda item: (item["fiscal_year"], item["scenario"], item["forecast_cycle"], item["forecast_version_code"]))

    def get_forecast_version(self, forecast_version_id: str) -> dict[str, Any]:
        self.ensure_forecast_files()
        version = self._find_version(self._read_versions_without_mutation(), forecast_version_id)
        if not version:
            raise HTTPException(status_code=404, detail=f"Forecast version not found: {forecast_version_id}")
        lines = self._lines_for_version(self._read_lines_without_mutation(), version["forecast_version_id"])
        assumptions = self._assumptions_for_version(self._read_assumptions_without_mutation(), version["forecast_version_id"])
        return {**self._with_version_totals(version), "lines": lines, "assumptions": assumptions}

    def list_forecast_lines(
        self,
        *,
        forecast_version_id: str = "",
        forecast_version_code: str = "",
    ) -> list[dict[str, Any]]:
        self.ensure_forecast_files()
        lines = self._read_lines_without_mutation()
        if forecast_version_id.strip() or forecast_version_code.strip():
            versions = self._read_versions_without_mutation()
            version = self._find_version(versions, forecast_version_id or forecast_version_code)
            if not version:
                return []
            lines = [line for line in lines if line["forecast_version_id"] == version["forecast_version_id"]]
        return sorted(lines, key=lambda item: (item["forecast_version_code"], item["period_number"], item["account_code"], item["department"], item["project"]))

    def get_forecast_line(self, forecast_line_id: str) -> dict[str, Any]:
        self.ensure_forecast_files()
        line = self._find_line(self._read_lines_without_mutation(), forecast_line_id)
        if not line:
            raise HTTPException(status_code=404, detail=f"Forecast line not found: {forecast_line_id}")
        return line

    def list_forecast_assumptions(
        self,
        *,
        forecast_version_id: str = "",
        forecast_version_code: str = "",
    ) -> list[dict[str, Any]]:
        self.ensure_forecast_files()
        assumptions = self._read_assumptions_without_mutation()
        if forecast_version_id.strip() or forecast_version_code.strip():
            version = self._find_version(self._read_versions_without_mutation(), forecast_version_id or forecast_version_code)
            if not version:
                return []
            assumptions = [assumption for assumption in assumptions if assumption["forecast_version_id"] == version["forecast_version_id"]]
        return sorted(assumptions, key=lambda item: (item["forecast_version_code"], item["assumption_code"]))

    def get_forecast_assumption(self, forecast_assumption_id: str) -> dict[str, Any]:
        self.ensure_forecast_files()
        assumption = self._find_assumption(self._read_assumptions_without_mutation(), forecast_assumption_id)
        if not assumption:
            raise HTTPException(status_code=404, detail=f"Forecast assumption not found: {forecast_assumption_id}")
        return assumption

    def active_forecast_version(
        self,
        *,
        fiscal_year: str,
        scenario: str = "Base Forecast",
        forecast_cycle: str = "",
        currency: str = "",
    ) -> dict[str, Any] | None:
        for version in self.list_forecast_versions():
            if version["status"] != "Active":
                continue
            if version["fiscal_year"] != fiscal_year:
                continue
            if scenario and version["scenario"] != scenario:
                continue
            if forecast_cycle and version["forecast_cycle"] != forecast_cycle:
                continue
            if currency and version["currency"] != currency.upper():
                continue
            return version
        return None

    def forecast_lines_for_version(self, forecast_version_id_or_code: str) -> list[dict[str, Any]]:
        version = self._find_version(self._read_versions_without_mutation(), forecast_version_id_or_code)
        if not version:
            return []
        return [line for line in self._lines_for_version(self._read_lines_without_mutation(), version["forecast_version_id"]) if line["line_status"] == "Active"]

    def forecast_amount_by_account_period(
        self,
        *,
        forecast_version_id_or_code: str,
        account_code: str,
        period_id: str,
        department: str = "",
        project: str = "",
    ) -> str:
        amount = sum(
            (
                self._parse_decimal(line["forecast_amount"]) or ZERO
                for line in self.forecast_lines_for_version(forecast_version_id_or_code)
                if line["account_code"].lower() == account_code.lower()
                and line["period_id"] == period_id
                and line["department"] == department
                and line["project"] == project
            ),
            ZERO,
        )
        return self._format_money(amount)

    def forecast_assumptions_for_version(self, forecast_version_id_or_code: str) -> list[dict[str, Any]]:
        version = self._find_version(self._read_versions_without_mutation(), forecast_version_id_or_code)
        if not version:
            return []
        return [
            assumption
            for assumption in self._assumptions_for_version(self._read_assumptions_without_mutation(), version["forecast_version_id"])
            if assumption["status"] == "Active"
        ]

    def forecast_vs_budget_actual_inputs(self, filters: ForecastVsBudgetActualFilters | None = None) -> dict[str, Any]:
        active_filters = filters or ForecastVsBudgetActualFilters()
        versions = self._matching_report_versions(active_filters)
        return {
            "forecast_versions": versions,
            "forecast_lines": [
                line
                for version in versions
                for line in self._lines_for_version(self._read_lines_without_mutation(), version["forecast_version_id"])
                if line["line_status"] == "Active"
            ],
            "forecast_assumptions": [
                assumption
                for version in versions
                for assumption in self._assumptions_for_version(self._read_assumptions_without_mutation(), version["forecast_version_id"])
                if assumption["status"] == "Active"
            ],
            "budget_inputs": self._matching_budget_inputs(active_filters, versions),
            "posted_actuals": self._posted_actual_lines(),
        }

    def planning_close_readiness(self, fiscal_year: str = "") -> dict[str, Any]:
        versions = self.list_forecast_versions()
        if fiscal_year:
            versions = [version for version in versions if version["fiscal_year"] == fiscal_year]
        active_versions = [version for version in versions if version["status"] == "Active"]
        unlocked_active = [version for version in active_versions if version["status"] != "Locked"]
        return {
            "status": "ok",
            "fiscal_year": fiscal_year,
            "active_forecast_version_count": len(active_versions),
            "unlocked_active_forecast_version_count": len(unlocked_active),
            "forecast_versions": versions,
            "budget_readiness": self.budget_management_service.budget_close_readiness(fiscal_year),
        }

    def forecast_close_readiness(self, fiscal_year: str = "") -> dict[str, Any]:
        return self.planning_close_readiness(fiscal_year)

    def preview_create_version(self, request: ForecastVersionCreateRequest) -> dict[str, Any]:
        versions = self._read_versions_without_mutation()
        record = self._new_version(request)
        return self._version_preview(
            action="CREATE_FORECAST_VERSION",
            record=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_version_create(record, versions),
        )

    def commit_create_version(
        self,
        request: ForecastVersionCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_FORECAST_VERSION")
        preview = self.preview_create_version(request)
        self._raise_for_invalid_preview(preview)
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(FORECAST_VERSIONS_WORKFLOW, "CREATE_FORECAST_VERSION", preview["record_id"], "forecast_version")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=preview["preview"]["forecast_version"]["status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._version_result_summary(preview["preview"]["forecast_version"], "created"),
            timestamp=timestamp,
        )
        record = self._stamp_version(
            preview["preview"]["forecast_version"],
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
            result_summary={"forecast_version": record, "numbering_sequence": numbering},
        )

    def preview_update_version(self, forecast_version_id: str, request: ForecastVersionUpdateRequest) -> dict[str, Any]:
        versions = self._read_versions_without_mutation()
        current = self._find_version(versions, forecast_version_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Forecast version not found: {forecast_version_id}")
        record = {
            **current,
            "forecast_version_name": request.forecast_version_name.strip(),
            "fiscal_year": request.fiscal_year.strip(),
            "scenario": request.scenario.strip() or current["scenario"],
            "forecast_cycle": request.forecast_cycle.strip(),
            "baseline_budget_version_id": request.baseline_budget_version_id.strip(),
            "baseline_budget_version_code": request.baseline_budget_version_code.strip(),
            "currency": request.currency.strip().upper(),
            "description": request.description.strip(),
        }
        return self._version_preview(
            action="UPDATE_FORECAST_VERSION",
            record=record,
            request_summary={"forecast_version_id": forecast_version_id, **request.model_dump()},
            validation_errors=self._validate_version_update(record, versions, current),
            status_before=current["status"],
        )

    def commit_update_version(
        self,
        forecast_version_id: str,
        request: ForecastVersionUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_FORECAST_VERSION")
        preview = self.preview_update_version(forecast_version_id, request)
        self._raise_for_invalid_preview(preview)
        versions = self._read_versions_without_mutation()
        current = self._find_version(versions, forecast_version_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Forecast version not found: {forecast_version_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(FORECAST_VERSIONS_WORKFLOW, "UPDATE_FORECAST_VERSION", forecast_version_id, "forecast_version")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=preview["preview"]["forecast_version"]["status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._version_result_summary(preview["preview"]["forecast_version"], "updated"),
            timestamp=timestamp,
        )
        updated = self._stamp_version(
            {
                **preview["preview"]["forecast_version"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=False,
        )
        self._replace_version(versions, forecast_version_id, updated)
        self._write_versions(versions)
        self._sync_version_lines(updated, operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        self._sync_version_assumptions(updated, operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"forecast_version": updated})

    def preview_version_action(
        self,
        forecast_version_id: str,
        action_key: str,
        request: ForecastVersionActionRequest,
    ) -> dict[str, Any]:
        versions = self._read_versions_without_mutation()
        current = self._find_version(versions, forecast_version_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Forecast version not found: {forecast_version_id}")
        action, target_status = self._version_action(action_key)
        record = self._version_for_action(current, target_status, request)
        return self._version_preview(
            action=action,
            record=record,
            request_summary={"forecast_version_id": forecast_version_id, "action": action_key, **request.model_dump()},
            validation_errors=self._validate_version_action(current, record, versions, request),
            status_before=current["status"],
        )

    def commit_version_action(
        self,
        forecast_version_id: str,
        action_key: str,
        request: ForecastVersionActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action, _target_status = self._version_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_version_action(forecast_version_id, action_key, request)
        self._raise_for_invalid_preview(preview)
        versions = self._read_versions_without_mutation()
        current = self._find_version(versions, forecast_version_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Forecast version not found: {forecast_version_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(FORECAST_VERSIONS_WORKFLOW, action, forecast_version_id, "forecast_version")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=preview["preview"]["forecast_version"]["status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._version_result_summary(preview["preview"]["forecast_version"], action_key),
            timestamp=timestamp,
        )
        updated = self._stamp_version(
            {
                **preview["preview"]["forecast_version"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=False,
        )
        self._replace_version(versions, forecast_version_id, updated)
        self._write_versions(versions)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"forecast_version": updated})

    def preview_create_line(self, request: ForecastLineCreateRequest) -> dict[str, Any]:
        versions = self._read_versions_without_mutation()
        lines = self._read_lines_without_mutation()
        version = self._find_version(versions, request.forecast_version_id or request.forecast_version_code)
        record = self._new_line(request, version)
        return self._line_preview(
            action="CREATE_FORECAST_LINE",
            record=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_line_create(record, version, lines),
        )

    def commit_create_line(
        self,
        request: ForecastLineCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_FORECAST_LINE")
        preview = self.preview_create_line(request)
        self._raise_for_invalid_preview(preview)
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(FORECAST_LINES_WORKFLOW, "CREATE_FORECAST_LINE", preview["record_id"], "forecast_line")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=preview["preview"]["forecast_line"]["line_status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._line_result_summary(preview["preview"]["forecast_line"], "created"),
            timestamp=timestamp,
        )
        record = self._stamp_line(
            preview["preview"]["forecast_line"],
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        self._write_lines([*self._read_lines_without_mutation(), record])
        self._refresh_version_totals(record["forecast_version_id"], operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"forecast_line": record})

    def preview_update_line(self, forecast_line_id: str, request: ForecastLineUpdateRequest) -> dict[str, Any]:
        lines = self._read_lines_without_mutation()
        current = self._find_line(lines, forecast_line_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Forecast line not found: {forecast_line_id}")
        versions = self._read_versions_without_mutation()
        version = self._find_version(versions, current["forecast_version_id"])
        record = self._line_from_update(current, request, version)
        return self._line_preview(
            action="UPDATE_FORECAST_LINE",
            record=record,
            request_summary={"forecast_line_id": forecast_line_id, **request.model_dump()},
            validation_errors=self._validate_line_update(record, version, lines, current),
            status_before=current["line_status"],
        )

    def commit_update_line(
        self,
        forecast_line_id: str,
        request: ForecastLineUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_FORECAST_LINE")
        preview = self.preview_update_line(forecast_line_id, request)
        self._raise_for_invalid_preview(preview)
        lines = self._read_lines_without_mutation()
        current = self._find_line(lines, forecast_line_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Forecast line not found: {forecast_line_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(FORECAST_LINES_WORKFLOW, "UPDATE_FORECAST_LINE", forecast_line_id, "forecast_line")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before=current["line_status"],
            status_after=preview["preview"]["forecast_line"]["line_status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._line_result_summary(preview["preview"]["forecast_line"], "updated"),
            timestamp=timestamp,
        )
        updated = self._stamp_line(
            {
                **preview["preview"]["forecast_line"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=False,
        )
        self._replace_line(lines, forecast_line_id, updated)
        self._write_lines(lines)
        self._refresh_version_totals(updated["forecast_version_id"], operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"forecast_line": updated})

    def preview_create_assumption(self, request: ForecastAssumptionRecordRequest) -> dict[str, Any]:
        versions = self._read_versions_without_mutation()
        assumptions = self._read_assumptions_without_mutation()
        version = self._find_version(versions, request.forecast_version_id or request.forecast_version_code)
        record = self._new_assumption(request, version)
        return self._assumption_preview(
            action="CREATE_FORECAST_ASSUMPTION",
            record=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_assumption_create(record, version, assumptions),
        )

    def commit_create_assumption(
        self,
        request: ForecastAssumptionRecordRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_FORECAST_ASSUMPTION")
        preview = self.preview_create_assumption(request)
        self._raise_for_invalid_preview(preview)
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(FORECAST_ASSUMPTIONS_WORKFLOW, "CREATE_FORECAST_ASSUMPTION", preview["record_id"], "forecast_assumption")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=preview["preview"]["forecast_assumption"]["status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._assumption_result_summary(preview["preview"]["forecast_assumption"], "created"),
            timestamp=timestamp,
        )
        record = self._stamp_assumption(
            preview["preview"]["forecast_assumption"],
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        self._write_assumptions([*self._read_assumptions_without_mutation(), record])
        self._refresh_version_totals(record["forecast_version_id"], operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"forecast_assumption": record})

    def preview_update_assumption(self, forecast_assumption_id: str, request: ForecastAssumptionRecordRequest) -> dict[str, Any]:
        assumptions = self._read_assumptions_without_mutation()
        current = self._find_assumption(assumptions, forecast_assumption_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Forecast assumption not found: {forecast_assumption_id}")
        version = self._find_version(self._read_versions_without_mutation(), current["forecast_version_id"])
        record = {
            **current,
            "assumption_code": request.assumption_code.strip(),
            "assumption_name": request.assumption_name.strip(),
            "assumption_type": request.assumption_type.strip(),
            "assumption_value": request.assumption_value.strip(),
            "assumption_unit": request.assumption_unit.strip(),
            "status": request.status.strip() or current["status"],
            "memo": request.memo.strip(),
        }
        return self._assumption_preview(
            action="UPDATE_FORECAST_ASSUMPTION",
            record=record,
            request_summary={"forecast_assumption_id": forecast_assumption_id, **request.model_dump()},
            validation_errors=self._validate_assumption_update(record, version, assumptions, current),
            status_before=current["status"],
        )

    def commit_update_assumption(
        self,
        forecast_assumption_id: str,
        request: ForecastAssumptionRecordRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_FORECAST_ASSUMPTION")
        preview = self.preview_update_assumption(forecast_assumption_id, request)
        self._raise_for_invalid_preview(preview)
        assumptions = self._read_assumptions_without_mutation()
        current = self._find_assumption(assumptions, forecast_assumption_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Forecast assumption not found: {forecast_assumption_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(FORECAST_ASSUMPTIONS_WORKFLOW, "UPDATE_FORECAST_ASSUMPTION", forecast_assumption_id, "forecast_assumption")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=preview["preview"]["forecast_assumption"]["status"],
            confirmed=confirmed,
            preview=preview,
            result_summary=self._assumption_result_summary(preview["preview"]["forecast_assumption"], "updated"),
            timestamp=timestamp,
        )
        updated = self._stamp_assumption(
            {
                **preview["preview"]["forecast_assumption"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=False,
        )
        self._replace_assumption(assumptions, forecast_assumption_id, updated)
        self._write_assumptions(assumptions)
        self._refresh_version_totals(updated["forecast_version_id"], operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"forecast_assumption": updated})

    def preview_line_action(self, forecast_line_id: str, action_key: str, request: ForecastLineActionRequest) -> dict[str, Any]:
        if action_key.strip().lower() != "void":
            raise HTTPException(status_code=404, detail=f"Unsupported forecast line action: {action_key}")
        lines = self._read_lines_without_mutation()
        current = self._find_line(lines, forecast_line_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Forecast line not found: {forecast_line_id}")
        version = self._find_version(self._read_versions_without_mutation(), current["forecast_version_id"])
        record = {**current, "line_status": "Voided", "memo": request.void_reason.strip() or current["memo"]}
        return self._line_preview(
            action="VOID_FORECAST_LINE",
            record=record,
            request_summary={"forecast_line_id": forecast_line_id, "action": action_key, **request.model_dump()},
            validation_errors=self._validate_line_void(current, version, request),
            status_before=current["line_status"],
        )

    def commit_line_action(
        self,
        forecast_line_id: str,
        action_key: str,
        request: ForecastLineActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        if action_key.strip().lower() != "void":
            raise HTTPException(status_code=404, detail=f"Unsupported forecast line action: {action_key}")
        confirmed = enforce_confirm_generation_header(confirmation_header, action="VOID_FORECAST_LINE")
        preview = self.preview_line_action(forecast_line_id, action_key, request)
        self._raise_for_invalid_preview(preview)
        lines = self._read_lines_without_mutation()
        current = self._find_line(lines, forecast_line_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Forecast line not found: {forecast_line_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(FORECAST_LINES_WORKFLOW, "VOID_FORECAST_LINE", forecast_line_id, "forecast_line")
        audit_event = self._audit_event(
            context=context,
            actor=actor,
            status_before=current["line_status"],
            status_after="Voided",
            confirmed=confirmed,
            preview=preview,
            result_summary=self._line_result_summary(preview["preview"]["forecast_line"], "voided"),
            timestamp=timestamp,
        )
        updated = self._stamp_line(
            {
                **preview["preview"]["forecast_line"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=False,
        )
        self._replace_line(lines, forecast_line_id, updated)
        self._write_lines(lines)
        self._refresh_version_totals(updated["forecast_version_id"], operation_id=audit_event["operation_id"], actor=actor, timestamp=timestamp)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"forecast_line": updated})

    def forecast_vs_budget_actual_report(self, filters: ForecastVsBudgetActualFilters | None = None) -> dict[str, Any]:
        active_filters = filters or ForecastVsBudgetActualFilters()
        self._validate_report_filters(active_filters)
        forecast_versions = self._matching_report_versions(active_filters)
        forecast_version_ids = {version["forecast_version_id"] for version in forecast_versions}
        accounts_by_code = {account["account_code"].lower(): account for account in self.accounts_service.list_accounts()}
        periods_by_id = {period["period_id"]: period for period in self.fiscal_periods_service.list_periods()}
        forecast_lines = [
            line
            for line in self._read_lines_without_mutation()
            if line["forecast_version_id"] in forecast_version_ids and line["line_status"] == "Active"
        ]
        forecast_lines = [line for line in forecast_lines if self._forecast_line_matches_report_filters(line, active_filters)]
        budget_inputs = self._matching_budget_inputs(active_filters, forecast_versions)
        budget_lines = [
            line
            for line in budget_inputs["budget_lines"]
            if self._planning_line_matches_common_filters(line, active_filters)
        ]
        actuals = self._actuals_by_key(active_filters, periods_by_id, accounts_by_code)

        rows: list[dict[str, Any]] = []
        keys: set[tuple[str, str, str, str]] = {
            self._planning_key(line["period_id"], line["account_code"], line["department"], line["project"])
            for line in forecast_lines
        }
        if active_filters.include_zero_forecast:
            keys.update(
                self._planning_key(line["period_id"], line["account_code"], line["department"], line["project"])
                for line in budget_lines
            )
            keys.update(actuals.keys())

        forecast_amounts = self._amounts_by_planning_key(forecast_lines, "forecast_amount")
        budget_amounts = self._amounts_by_planning_key(budget_lines, "budget_amount")
        forecast_lines_by_key = {self._planning_key(line["period_id"], line["account_code"], line["department"], line["project"]): line for line in forecast_lines}
        budget_lines_by_key = {self._planning_key(line["period_id"], line["account_code"], line["department"], line["project"]): line for line in budget_lines}
        forecast_version = forecast_versions[0] if len(forecast_versions) == 1 else {}
        budget_version = budget_inputs["budget_versions"][0] if len(budget_inputs["budget_versions"]) == 1 else {}

        for key in keys:
            period_id, account_code_lower, department, project = key
            forecast_line = forecast_lines_by_key.get(key)
            budget_line = budget_lines_by_key.get(key)
            actual = actuals.get(key, self._empty_actual())
            forecast_amount = forecast_amounts.get(key, ZERO)
            budget_amount = budget_amounts.get(key, ZERO)
            actual_amount = actual["actual_amount"]
            if forecast_amount == ZERO and not active_filters.include_zero_forecast:
                continue
            if budget_amount == ZERO and actual_amount == ZERO and forecast_amount == ZERO and not (active_filters.include_zero_budget or active_filters.include_zero_actual or active_filters.include_zero_forecast):
                continue
            if budget_amount == ZERO and forecast_amount == ZERO and actual_amount != ZERO and not active_filters.include_zero_budget:
                continue
            if actual_amount == ZERO and not active_filters.include_zero_actual and forecast_amount == ZERO and budget_amount == ZERO:
                continue
            account = accounts_by_code.get(account_code_lower, {})
            period = periods_by_id.get(period_id, {})
            row = self._forecast_vs_budget_actual_row(
                forecast_version=forecast_version,
                budget_version=budget_version,
                forecast_line=forecast_line,
                budget_line=budget_line,
                account=account,
                period=period,
                department=department,
                project=project,
                forecast_amount=forecast_amount,
                budget_amount=budget_amount,
                actual=actual,
            )
            if self._row_passes_variance_threshold(row, active_filters):
                rows.append(row)

        rows.sort(key=lambda row: (row["forecast_version_code"], row["period_number"], row["account_code"], row["department"], row["project"]))
        totals = self._report_totals(rows)
        forecast_version_code = active_filters.forecast_version_code or (forecast_versions[0]["forecast_version_code"] if len(forecast_versions) == 1 else "")
        budget_version_code = active_filters.budget_version_code or (budget_inputs["budget_versions"][0]["budget_version_code"] if len(budget_inputs["budget_versions"]) == 1 else "")
        scenario = active_filters.scenario or (forecast_versions[0]["scenario"] if len(forecast_versions) == 1 else "")
        forecast_cycle = active_filters.forecast_cycle or (forecast_versions[0]["forecast_cycle"] if len(forecast_versions) == 1 else "")
        currency = active_filters.currency or (forecast_versions[0]["currency"] if len(forecast_versions) == 1 else "")
        return {
            "report": "Forecast vs Budget/Actual",
            "status": "ok",
            "rows": rows,
            "generated_at": normalize_timestamp(),
            "fiscal_year": active_filters.fiscal_year,
            "forecast_version_code": forecast_version_code,
            "budget_version_code": budget_version_code,
            "scenario": scenario,
            "forecast_cycle": forecast_cycle,
            "currency": currency,
            **totals,
            "filters_applied": self._filters_payload(active_filters),
            "report_basis": "active_or_selected_forecast_versions_budget_versions_and_posted_gl_journals",
        }

    def forecast_vs_actual_report(self, filters: ForecastVsBudgetActualFilters | None = None) -> dict[str, Any]:
        return self.forecast_vs_budget_actual_report(filters)

    def _legacy_forecast_vs_actual_report(self, active_filters: ForecastVsBudgetActualFilters) -> dict[str, Any]:
        versions = self._matching_report_versions(active_filters)
        version_ids = {version["forecast_version_id"] for version in versions}
        accounts_by_code = {account["account_code"].lower(): account for account in self.accounts_service.list_accounts()}
        periods_by_id = {period["period_id"]: period for period in self.fiscal_periods_service.list_periods()}
        forecast_lines = [
            line
            for line in self._read_lines_without_mutation()
            if line["forecast_version_id"] in version_ids and line["line_status"] == "Active"
        ]
        forecast_lines = [line for line in forecast_lines if self._forecast_line_matches_report_filters(line, active_filters)]
        actuals = self._actuals_by_key(active_filters, periods_by_id, accounts_by_code)
        rows = []
        seen_keys = set()
        versions_by_id = {version["forecast_version_id"]: version for version in versions}
        for line in forecast_lines:
            forecast_amount = self._parse_decimal(line["forecast_amount"]) or ZERO
            if forecast_amount == ZERO and not active_filters.include_zero_forecast:
                continue
            key = self._report_key(line["forecast_version_id"], line["period_id"], line["account_code"], line["department"], line["project"])
            seen_keys.add(key)
            actual = actuals.get((line["period_id"], line["account_code"].lower(), line["department"], line["project"]), self._empty_actual())
            if actual["actual_amount"] == ZERO and not active_filters.include_zero_actual:
                continue
            row = self._forecast_vs_actual_row(
                version=versions_by_id[line["forecast_version_id"]],
                line=line,
                period=periods_by_id.get(line["period_id"], {}),
                forecast_amount=forecast_amount,
                actual=actual,
            )
            if self._row_passes_variance_threshold(row, active_filters):
                rows.append(row)

        if active_filters.include_zero_forecast:
            for (period_id, account_code_lower, department, project), actual in actuals.items():
                if actual["actual_amount"] == ZERO and not active_filters.include_zero_actual:
                    continue
                for version in versions:
                    key = self._report_key(version["forecast_version_id"], period_id, account_code_lower, department, project)
                    if key in seen_keys:
                        continue
                    account = accounts_by_code.get(account_code_lower, {})
                    period = periods_by_id.get(period_id, {})
                    line = self._synthetic_forecast_line(version, account, period, department, project)
                    if not self._forecast_line_matches_report_filters(line, active_filters):
                        continue
                    row = self._forecast_vs_actual_row(
                        version=version,
                        line=line,
                        period=period,
                        forecast_amount=ZERO,
                        actual=actual,
                    )
                    if self._row_passes_variance_threshold(row, active_filters):
                        rows.append(row)

        rows.sort(key=lambda row: (row["forecast_version_code"], row["period_number"], row["account_code"], row["department"], row["project"]))
        totals = self._report_totals(rows)
        version_code = active_filters.forecast_version_code or (versions[0]["forecast_version_code"] if len(versions) == 1 else "")
        scenario = active_filters.scenario or (versions[0]["scenario"] if len(versions) == 1 else "")
        currency = active_filters.currency or (versions[0]["currency"] if len(versions) == 1 else "")
        return {
            "report": "Forecast vs Actual",
            "status": "ok",
            "rows": rows,
            "generated_at": normalize_timestamp(),
            "fiscal_year": active_filters.fiscal_year,
            "forecast_version_code": version_code,
            "scenario": scenario,
            "currency": currency,
            **totals,
            "filters_applied": self._filters_payload(active_filters),
            "report_basis": "active_or_selected_forecast_versions_and_posted_gl_journals",
        }

    def _new_version(self, request: ForecastVersionCreateRequest) -> dict[str, Any]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.forecast_version_code,
            sequence_code=FORECAST_VERSION_SEQUENCE_CODE,
            module="Planning & Analytics",
            document_type="Forecast Version",
        )
        code = numbering["document_number"]
        record = {
            "forecast_version_id": self._forecast_version_id(code),
            "forecast_version_code": code,
            "forecast_version_name": request.forecast_version_name.strip(),
            "fiscal_year": request.fiscal_year.strip(),
            "scenario": request.scenario.strip() or "Base Forecast",
            "forecast_cycle": request.forecast_cycle.strip(),
            "baseline_budget_version_id": request.baseline_budget_version_id.strip(),
            "baseline_budget_version_code": request.baseline_budget_version_code.strip(),
            "status": "Draft",
            "approval_status": "Draft",
            "currency": request.currency.strip().upper(),
            "description": request.description.strip(),
            "total_forecast_amount": "0.00",
            "line_count": "0",
            "assumption_count": "0",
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
            "source_workflow": FORECAST_VERSIONS_WORKFLOW,
            "source_operation_id": "",
        }
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        return record

    def _new_line(self, request: ForecastLineCreateRequest, version: dict[str, Any] | None) -> dict[str, Any]:
        account = self._find_account(request.account_code)
        period = self._find_period(request.period_id)
        version_code = version["forecast_version_code"] if version else request.forecast_version_code.strip()
        fiscal_year = version["fiscal_year"] if version else ""
        currency = (request.currency.strip().upper() or (version["currency"] if version else "")).upper()
        forecast_amount = self._forecast_amount_from_driver(request.forecast_amount, request.driver_value, request.driver_rate)
        return {
            "forecast_line_id": self._forecast_line_id(version_code, request.period_id, request.account_code, request.department, request.project),
            "forecast_version_id": version["forecast_version_id"] if version else request.forecast_version_id.strip(),
            "forecast_version_code": version_code,
            "fiscal_year": fiscal_year,
            "period_id": request.period_id.strip(),
            "period_number": period.get("period_number", "") if period else "",
            "account_code": request.account_code.strip(),
            "account_name": account.get("account_name", "") if account else "",
            "account_type": account.get("account_type", "") if account else "",
            "department": request.department.strip(),
            "project": request.project.strip(),
            "forecast_amount": self._format_money(forecast_amount if forecast_amount is not None else ZERO),
            "currency": currency,
            "driver_name": request.driver_name.strip(),
            "driver_value": request.driver_value.strip(),
            "driver_rate": request.driver_rate.strip(),
            "assumption_id": request.assumption_id.strip(),
            "line_status": "Active",
            "memo": request.memo.strip(),
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": FORECAST_LINES_WORKFLOW,
            "source_operation_id": "",
        }

    def _line_from_update(
        self,
        current: dict[str, Any],
        request: ForecastLineUpdateRequest,
        version: dict[str, Any] | None,
    ) -> dict[str, Any]:
        account = self._find_account(request.account_code)
        period = self._find_period(request.period_id)
        forecast_amount = self._forecast_amount_from_driver(request.forecast_amount, request.driver_value, request.driver_rate)
        return {
            **current,
            "period_id": request.period_id.strip(),
            "period_number": period.get("period_number", "") if period else "",
            "account_code": request.account_code.strip(),
            "account_name": account.get("account_name", "") if account else "",
            "account_type": account.get("account_type", "") if account else "",
            "department": request.department.strip(),
            "project": request.project.strip(),
            "forecast_amount": self._format_money(forecast_amount if forecast_amount is not None else ZERO),
            "currency": (request.currency.strip().upper() or (version["currency"] if version else current["currency"])).upper(),
            "driver_name": request.driver_name.strip(),
            "driver_value": request.driver_value.strip(),
            "driver_rate": request.driver_rate.strip(),
            "assumption_id": request.assumption_id.strip(),
            "memo": request.memo.strip(),
        }

    def _new_assumption(self, request: ForecastAssumptionRecordRequest, version: dict[str, Any] | None) -> dict[str, Any]:
        version_code = version["forecast_version_code"] if version else request.forecast_version_code.strip()
        return {
            "forecast_assumption_id": self._forecast_assumption_id(version_code, request.assumption_code),
            "forecast_version_id": version["forecast_version_id"] if version else request.forecast_version_id.strip(),
            "forecast_version_code": version_code,
            "assumption_code": request.assumption_code.strip(),
            "assumption_name": request.assumption_name.strip(),
            "assumption_type": request.assumption_type.strip(),
            "assumption_value": request.assumption_value.strip(),
            "assumption_unit": request.assumption_unit.strip(),
            "status": request.status.strip() or "Active",
            "memo": request.memo.strip(),
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": FORECAST_ASSUMPTIONS_WORKFLOW,
            "source_operation_id": "",
        }

    def _version_for_action(
        self,
        current: dict[str, Any],
        target_status: str,
        request: ForecastVersionActionRequest,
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
        if record["forecast_version_code"] and self._find_version(versions, record["forecast_version_code"]):
            errors.append(validation_error(field="forecast_version_code", code="duplicate", message="Forecast version code must be unique.", value=record["forecast_version_code"]))
        return errors

    def _validate_version_update(
        self,
        record: dict[str, Any],
        versions: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = self._validate_version_common(record)
        if current["status"] != "Draft":
            errors.append(validation_error(field="status", code="immutable", message="Only Draft forecast versions may be edited.", value=current["status"]))
        for other in versions:
            if other["forecast_version_id"] != current["forecast_version_id"] and other["forecast_version_code"].lower() == record["forecast_version_code"].lower():
                errors.append(validation_error(field="forecast_version_code", code="duplicate", message="Forecast version code must be unique.", value=record["forecast_version_code"]))
        return errors

    def _validate_version_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        versions: list[dict[str, Any]],
        request: ForecastVersionActionRequest,
    ) -> list[dict[str, Any]]:
        errors = []
        target_status = record["status"]
        if target_status not in VERSION_TRANSITIONS.get(current["status"], set()):
            errors.append(validation_error(field="status", code="invalid_transition", message=f"Cannot transition forecast version from {current['status']} to {target_status}.", value=target_status))
        if target_status == "Rejected" and not request.rejection_reason.strip():
            errors.append(validation_error(field="rejection_reason", code="required", message="Rejection reason is required."))
        if target_status == "Active":
            for other in versions:
                if other["forecast_version_id"] == current["forecast_version_id"]:
                    continue
                if (
                    other["status"] == "Active"
                    and other["fiscal_year"] == current["fiscal_year"]
                    and other["scenario"] == current["scenario"]
                    and other["forecast_cycle"] == current["forecast_cycle"]
                    and other["currency"] == current["currency"]
                ):
                    errors.append(validation_error(field="status", code="active_forecast_exists", message="Only one Active forecast version is allowed per fiscal year, scenario, forecast cycle, and currency.", value=other["forecast_version_code"]))
        return errors

    def _validate_version_common(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["forecast_version_code", "forecast_version_name", "fiscal_year", "scenario", "forecast_cycle", "currency"]:
            if not str(record.get(field, "")).strip():
                errors.append(validation_error(field=field, code="required", message=f"{field.replace('_', ' ').title()} is required."))
        if record["scenario"] and record["scenario"] not in SCENARIOS:
            errors.append(validation_error(field="scenario", code="unsupported_scenario", message="Forecast scenario is not supported.", value=record["scenario"]))
        elif record["scenario"] not in OPERATIONAL_SCENARIOS:
            errors.append(validation_error(field="scenario", code="future_scenario", message="Optimistic, Pessimistic, and What-If scenarios are documented future planning scenarios.", value=record["scenario"]))
        errors.extend(self._validate_currency(record["currency"]))
        if record["status"] not in FORECAST_VERSION_STATUSES:
            errors.append(validation_error(field="status", code="unsupported_status", message="Forecast version status is not supported.", value=record["status"]))
        if record["fiscal_year"] and not self._periods_for_year(record["fiscal_year"]):
            errors.append(validation_error(field="fiscal_year", code="periods_not_found", message="Fiscal year must have fiscal periods before forecasting.", value=record["fiscal_year"]))
        baseline_lookup = record.get("baseline_budget_version_id") or record.get("baseline_budget_version_code")
        if baseline_lookup:
            baseline = self._find_budget_version(baseline_lookup)
            if not baseline:
                errors.append(validation_error(field="baseline_budget_version_id", code="not_found", message="Baseline budget version must exist.", value=baseline_lookup))
            elif record["fiscal_year"] and baseline["fiscal_year"] != record["fiscal_year"]:
                errors.append(validation_error(field="baseline_budget_version_id", code="fiscal_year_mismatch", message="Baseline budget must belong to the forecast fiscal year.", value=baseline_lookup))
            elif record["currency"] and baseline["currency"] != record["currency"]:
                errors.append(validation_error(field="baseline_budget_version_id", code="currency_mismatch", message="Baseline budget currency must match forecast currency.", value=baseline_lookup))
        return errors

    def _validate_line_create(
        self,
        record: dict[str, Any],
        version: dict[str, Any] | None,
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_line_common(record, version)
        if version and self._find_duplicate_line(lines, record):
            errors.append(validation_error(field="forecast_line", code="duplicate", message="Forecast line already exists for version/account/period/department/project."))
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
            errors.append(validation_error(field="line_status", code="immutable", message="Voided forecast lines are immutable.", value=current["line_status"]))
        duplicate = self._find_duplicate_line(lines, record, exclude_line_id=current["forecast_line_id"])
        if duplicate:
            errors.append(validation_error(field="forecast_line", code="duplicate", message="Forecast line already exists for version/account/period/department/project."))
        return errors

    def _validate_line_void(
        self,
        current: dict[str, Any],
        version: dict[str, Any] | None,
        request: ForecastLineActionRequest,
    ) -> list[dict[str, Any]]:
        errors = []
        if not version:
            errors.append(validation_error(field="forecast_version_id", code="not_found", message="Forecast version must exist."))
        elif version["status"] != "Draft":
            errors.append(validation_error(field="forecast_version_id", code="version_not_draft", message="Forecast lines may be voided only while the forecast version is Draft.", value=version["status"]))
        if current["line_status"] == "Voided":
            errors.append(validation_error(field="line_status", code="already_voided", message="Forecast line is already Voided."))
        if not request.void_reason.strip():
            errors.append(validation_error(field="void_reason", code="required", message="Void reason is required."))
        return errors

    def _validate_line_common(
        self,
        record: dict[str, Any],
        version: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = []
        if not record["forecast_version_id"] and not record["forecast_version_code"]:
            errors.append(validation_error(field="forecast_version_id", code="required", message="Forecast version ID or code is required."))
        if not version:
            errors.append(validation_error(field="forecast_version_id", code="not_found", message="Forecast version must exist.", value=record["forecast_version_id"] or record["forecast_version_code"]))
        elif version["status"] != "Draft":
            errors.append(validation_error(field="forecast_version_id", code="version_not_draft", message="Forecast lines may be changed only while the forecast version is Draft.", value=version["status"]))
        for field in ["period_id", "account_code", "forecast_amount", "currency"]:
            if not str(record.get(field, "")).strip():
                errors.append(validation_error(field=field, code="required", message=f"{field.replace('_', ' ').title()} is required."))
        errors.extend(self._validate_currency(record["currency"]))
        amount = self._parse_decimal(record["forecast_amount"])
        if amount is None:
            errors.append(validation_error(field="forecast_amount", code="invalid_amount", message="Forecast amount must be numeric.", value=record["forecast_amount"]))
        driver_value = self._parse_optional_decimal(record.get("driver_value"))
        driver_rate = self._parse_optional_decimal(record.get("driver_rate"))
        if record.get("driver_value") and driver_value is None:
            errors.append(validation_error(field="driver_value", code="invalid_amount", message="Driver value must be numeric.", value=record.get("driver_value")))
        if record.get("driver_rate") and driver_rate is None:
            errors.append(validation_error(field="driver_rate", code="invalid_amount", message="Driver rate must be numeric.", value=record.get("driver_rate")))
        if driver_value is not None and driver_rate is not None and amount is not None and amount != (driver_value * driver_rate).quantize(Decimal("0.01")):
            errors.append(validation_error(field="forecast_amount", code="driver_mismatch", message="Forecast amount must equal driver value multiplied by driver rate when both are supplied.", value=record["forecast_amount"]))
        if record.get("assumption_id"):
            assumption = self._find_assumption(self._read_assumptions_without_mutation(), record["assumption_id"])
            if not assumption:
                errors.append(validation_error(field="assumption_id", code="not_found", message="Forecast assumption must exist.", value=record["assumption_id"]))
            elif version and assumption["forecast_version_id"] != version["forecast_version_id"]:
                errors.append(validation_error(field="assumption_id", code="version_mismatch", message="Forecast assumption must belong to the forecast version.", value=record["assumption_id"]))
            elif assumption["status"] != "Active":
                errors.append(validation_error(field="assumption_id", code="inactive", message="Forecast assumption must be Active.", value=record["assumption_id"]))
        if version and record["currency"] != version["currency"]:
            errors.append(validation_error(field="currency", code="currency_mismatch", message="Forecast line currency must match forecast version currency.", value=record["currency"]))
        period = self._find_period(record["period_id"])
        if not period:
            errors.append(validation_error(field="period_id", code="not_found", message="Fiscal period must exist.", value=record["period_id"]))
        elif version and period["fiscal_year"] != version["fiscal_year"]:
            errors.append(validation_error(field="period_id", code="fiscal_year_mismatch", message="Fiscal period must belong to the forecast version fiscal year.", value=record["period_id"]))
        account = self._find_account(record["account_code"])
        if not account:
            errors.append(validation_error(field="account_code", code="not_found", message="GL account must exist.", value=record["account_code"]))
        elif account["status"] != "Active" or not account["is_posting_account"]:
            errors.append(validation_error(field="account_code", code="not_active_posting_account", message="GL account must be Active and posting-enabled.", value=record["account_code"]))
        if record["line_status"] not in FORECAST_LINE_STATUSES:
            errors.append(validation_error(field="line_status", code="unsupported_status", message="Forecast line status is not supported.", value=record["line_status"]))
        return errors

    def _validate_assumption_create(
        self,
        record: dict[str, Any],
        version: dict[str, Any] | None,
        assumptions: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_assumption_common(record, version)
        if version and self._find_duplicate_assumption(assumptions, record):
            errors.append(validation_error(field="assumption_code", code="duplicate", message="Forecast assumption code must be unique within the forecast version.", value=record["assumption_code"]))
        return errors

    def _validate_assumption_update(
        self,
        record: dict[str, Any],
        version: dict[str, Any] | None,
        assumptions: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = self._validate_assumption_common(record, version)
        duplicate = self._find_duplicate_assumption(assumptions, record, exclude_assumption_id=current["forecast_assumption_id"])
        if duplicate:
            errors.append(validation_error(field="assumption_code", code="duplicate", message="Forecast assumption code must be unique within the forecast version.", value=record["assumption_code"]))
        return errors

    def _validate_assumption_common(self, record: dict[str, Any], version: dict[str, Any] | None) -> list[dict[str, Any]]:
        errors = []
        if not record["forecast_version_id"] and not record["forecast_version_code"]:
            errors.append(validation_error(field="forecast_version_id", code="required", message="Forecast version ID or code is required."))
        if not version:
            errors.append(validation_error(field="forecast_version_id", code="not_found", message="Forecast version must exist.", value=record["forecast_version_id"] or record["forecast_version_code"]))
        elif version["status"] != "Draft":
            errors.append(validation_error(field="forecast_version_id", code="version_not_draft", message="Forecast assumptions may be changed only while the forecast version is Draft.", value=version["status"]))
        for field in ["assumption_code", "assumption_name", "assumption_type", "assumption_value", "status"]:
            if not str(record.get(field, "")).strip():
                errors.append(validation_error(field=field, code="required", message=f"{field.replace('_', ' ').title()} is required."))
        if record["status"] not in FORECAST_ASSUMPTION_STATUSES:
            errors.append(validation_error(field="status", code="unsupported_status", message="Forecast assumption status is not supported.", value=record["status"]))
        if record["assumption_value"] and self._parse_optional_decimal(record["assumption_value"]) is None:
            errors.append(validation_error(field="assumption_value", code="invalid_amount", message="Assumption value must be numeric.", value=record["assumption_value"]))
        return errors

    def _validate_report_filters(self, filters: ForecastVsBudgetActualFilters) -> None:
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
        context = self._context(FORECAST_VERSIONS_WORKFLOW, action, record["forecast_version_id"], "forecast_version")
        return build_preview_response(
            context=context,
            request_summary=request_summary,
            preview_payload={
                "forecast_version": record,
                "status_before": status_before,
                "status_after": record["status"],
                "numbering_sequence": record.get("_numbering_sequence", {}),
                "approval_rule_applied": self.config_resolver_service.approval_rule_applied(
                    module="Planning & Analytics",
                    workflow=FORECAST_VERSIONS_WORKFLOW,
                    amount=record.get("total_forecast_amount", "0.00"),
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
        context = self._context(FORECAST_LINES_WORKFLOW, action, record["forecast_line_id"], "forecast_line")
        return build_preview_response(
            context=context,
            request_summary=request_summary,
            preview_payload={
                "forecast_line": record,
                "status_before": status_before,
                "status_after": record["line_status"],
            },
            impact_summary=self._line_result_summary(record, action.lower()),
            validation_errors=validation_errors,
        )

    def _assumption_preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        context = self._context(FORECAST_ASSUMPTIONS_WORKFLOW, action, record["forecast_assumption_id"], "forecast_assumption")
        return build_preview_response(
            context=context,
            request_summary=request_summary,
            preview_payload={
                "forecast_assumption": record,
                "status_before": status_before,
                "status_after": record["status"],
            },
            impact_summary=self._assumption_result_summary(record, action.lower()),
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
            sequence_code=numbering.get("sequence_code", FORECAST_VERSION_SEQUENCE_CODE),
            expected_document_number=numbering.get("document_number", ""),
            actor=actor,
            operation_id=operation_id,
            source_workflow=FORECAST_VERSIONS_WORKFLOW,
        )

    def _with_version_totals(
        self,
        version: dict[str, Any],
    ) -> dict[str, Any]:
        lines = self._read_lines_without_mutation()
        assumptions = self._read_assumptions_without_mutation()
        version_lines = [line for line in lines if line["forecast_version_id"] == version["forecast_version_id"] and line["line_status"] == "Active"]
        version_assumptions = [assumption for assumption in assumptions if assumption["forecast_version_id"] == version["forecast_version_id"] and assumption["status"] == "Active"]
        total = sum((self._parse_decimal(line["forecast_amount"]) or ZERO for line in version_lines), ZERO)
        return {**version, "total_forecast_amount": self._format_money(total), "line_count": str(len(version_lines)), "assumption_count": str(len(version_assumptions))}

    def _with_line_totals(
        self,
        version: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> dict[str, Any]:
        version_lines = [line for line in lines if line["forecast_version_id"] == version["forecast_version_id"] and line["line_status"] == "Active"]
        total = sum((self._parse_decimal(line["forecast_amount"]) or ZERO for line in version_lines), ZERO)
        return {**version, "total_forecast_amount": self._format_money(total), "line_count": str(len(version_lines))}

    def _refresh_version_totals(
        self,
        forecast_version_id: str,
        *,
        operation_id: str,
        actor: str,
        timestamp: str,
    ) -> None:
        versions = self._read_versions_without_mutation()
        version = self._find_version(versions, forecast_version_id)
        if not version:
            return
        updated = {
            **self._with_version_totals(version),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_operation_id": operation_id,
        }
        self._replace_version(versions, forecast_version_id, updated)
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
            if line["forecast_version_id"] != version["forecast_version_id"]:
                continue
            lines[index] = {
                **line,
                "forecast_version_code": version["forecast_version_code"],
                "fiscal_year": version["fiscal_year"],
                "currency": version["currency"],
                "updated_at": timestamp,
                "updated_by": actor,
                "source_operation_id": operation_id,
            }
            changed = True
        if changed:
            self._write_lines(lines)
            self._refresh_version_totals(version["forecast_version_id"], operation_id=operation_id, actor=actor, timestamp=timestamp)

    def _sync_version_assumptions(
        self,
        version: dict[str, Any],
        *,
        operation_id: str,
        actor: str,
        timestamp: str,
    ) -> None:
        assumptions = self._read_assumptions_without_mutation()
        changed = False
        for index, assumption in enumerate(assumptions):
            if assumption["forecast_version_id"] != version["forecast_version_id"]:
                continue
            assumptions[index] = {
                **assumption,
                "forecast_version_code": version["forecast_version_code"],
                "updated_at": timestamp,
                "updated_by": actor,
                "source_operation_id": operation_id,
            }
            changed = True
        if changed:
            self._write_assumptions(assumptions)
            self._refresh_version_totals(version["forecast_version_id"], operation_id=operation_id, actor=actor, timestamp=timestamp)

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
            "source_workflow": FORECAST_VERSIONS_WORKFLOW,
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
            "source_workflow": FORECAST_LINES_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            stamped["created_at"] = timestamp
            stamped["created_by"] = actor
        return stamped

    def _stamp_assumption(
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
            "source_workflow": FORECAST_ASSUMPTIONS_WORKFLOW,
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
        filters: ForecastVsBudgetActualFilters,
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

    def _forecast_vs_budget_actual_row(
        self,
        *,
        forecast_version: dict[str, Any],
        budget_version: dict[str, Any],
        forecast_line: dict[str, Any] | None,
        budget_line: dict[str, Any] | None,
        account: dict[str, Any],
        period: dict[str, Any],
        department: str,
        project: str,
        forecast_amount: Decimal,
        budget_amount: Decimal,
        actual: dict[str, Any],
    ) -> dict[str, Any]:
        actual_amount = actual["actual_amount"]
        forecast_vs_budget = forecast_amount - budget_amount
        actual_vs_forecast = actual_amount - forecast_amount
        actual_vs_budget = actual_amount - budget_amount
        line = forecast_line or budget_line or {}
        account_type = line.get("account_type") or account.get("account_type", "")
        return {
            "forecast_version_id": forecast_version.get("forecast_version_id", ""),
            "forecast_version_code": forecast_version.get("forecast_version_code", ""),
            "budget_version_id": budget_version.get("budget_version_id") or (forecast_version.get("baseline_budget_version_id", "") if forecast_version else ""),
            "budget_version_code": budget_version.get("budget_version_code") or (forecast_version.get("baseline_budget_version_code", "") if forecast_version else ""),
            "fiscal_year": line.get("fiscal_year") or period.get("fiscal_year") or forecast_version.get("fiscal_year", ""),
            "period_id": line.get("period_id") or period.get("period_id", ""),
            "period_number": line.get("period_number") or period.get("period_number", ""),
            "account_code": line.get("account_code") or account.get("account_code", ""),
            "account_name": line.get("account_name") or account.get("account_name", ""),
            "account_type": account_type,
            "department": department,
            "project": project,
            "budget_amount": self._format_money(budget_amount),
            "forecast_amount": self._format_money(forecast_amount),
            "actual_amount": self._format_money(actual_amount),
            "forecast_vs_budget_amount": self._format_money(forecast_vs_budget),
            "forecast_vs_budget_percent": self._format_percent(self._safe_percent(forecast_vs_budget, budget_amount)),
            "actual_vs_forecast_amount": self._format_money(actual_vs_forecast),
            "actual_vs_forecast_percent": self._format_percent(self._safe_percent(actual_vs_forecast, forecast_amount)),
            "actual_vs_budget_amount": self._format_money(actual_vs_budget),
            "actual_vs_budget_percent": self._format_percent(self._safe_percent(actual_vs_budget, budget_amount)),
            "variance_status": self._variance_status(actual_vs_forecast, account_type),
            "currency": forecast_version.get("currency") or budget_version.get("currency") or line.get("currency", ""),
            "actual_activity_count": actual["actual_activity_count"],
            "last_actual_posting_date": actual["last_actual_posting_date"],
        }

    def _forecast_vs_actual_row(
        self,
        *,
        version: dict[str, Any],
        line: dict[str, Any],
        period: dict[str, Any],
        forecast_amount: Decimal,
        actual: dict[str, Any],
    ) -> dict[str, Any]:
        actual_amount = actual["actual_amount"]
        variance = actual_amount - forecast_amount
        variance_percent = ZERO if forecast_amount == ZERO else (variance / abs(forecast_amount)) * Decimal("100")
        return {
            "forecast_version_id": version["forecast_version_id"],
            "forecast_version_code": version["forecast_version_code"],
            "fiscal_year": version["fiscal_year"],
            "period_id": line["period_id"],
            "period_number": line["period_number"] or period.get("period_number", ""),
            "account_code": line["account_code"],
            "account_name": line["account_name"],
            "account_type": line["account_type"],
            "department": line["department"],
            "project": line["project"],
            "forecast_amount": self._format_money(forecast_amount),
            "actual_amount": self._format_money(actual_amount),
            "variance_amount": self._format_money(variance),
            "variance_percent": self._format_percent(variance_percent),
            "variance_status": self._variance_status(variance, line["account_type"]),
            "currency": version["currency"],
            "actual_activity_count": actual["actual_activity_count"],
            "last_actual_posting_date": actual["last_actual_posting_date"],
        }

    def _report_totals(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        total_forecast = sum((self._parse_decimal(row["forecast_amount"]) or ZERO for row in rows), ZERO)
        total_budget = sum((self._parse_decimal(row.get("budget_amount")) or ZERO for row in rows), ZERO)
        total_actual = sum((self._parse_decimal(row["actual_amount"]) or ZERO for row in rows), ZERO)
        total_forecast_vs_budget = total_forecast - total_budget
        total_actual_vs_forecast = total_actual - total_forecast
        total_actual_vs_budget = total_actual - total_budget
        return {
            "row_count": len(rows),
            "account_count": len({row["account_code"] for row in rows}),
            "total_budget_amount": self._format_money(total_budget),
            "total_forecast_amount": self._format_money(total_forecast),
            "total_actual_amount": self._format_money(total_actual),
            "total_forecast_vs_budget_amount": self._format_money(total_forecast_vs_budget),
            "total_actual_vs_forecast_amount": self._format_money(total_actual_vs_forecast),
            "total_actual_vs_budget_amount": self._format_money(total_actual_vs_budget),
            "favorable_variance_count": sum(1 for row in rows if row["variance_status"] == "Favorable"),
            "unfavorable_variance_count": sum(1 for row in rows if row["variance_status"] == "Unfavorable"),
        }

    def _matching_report_versions(self, filters: ForecastVsBudgetActualFilters) -> list[dict[str, Any]]:
        versions = [self._with_version_totals(version) for version in self._read_versions_without_mutation()]
        if filters.forecast_version_id or filters.forecast_version_code:
            version = self._find_version(versions, filters.forecast_version_id or filters.forecast_version_code)
            return [version] if version else []
        versions = [version for version in versions if version["status"] == "Active"]
        if filters.fiscal_year:
            versions = [version for version in versions if version["fiscal_year"] == filters.fiscal_year]
        if filters.scenario:
            versions = [version for version in versions if version["scenario"] == filters.scenario]
        if filters.forecast_cycle:
            versions = [version for version in versions if version["forecast_cycle"] == filters.forecast_cycle]
        if filters.currency:
            versions = [version for version in versions if version["currency"] == filters.currency]
        return versions

    def _forecast_line_matches_report_filters(
        self,
        line: dict[str, Any],
        filters: ForecastVsBudgetActualFilters,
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
        filters: ForecastVsBudgetActualFilters,
    ) -> bool:
        if not filters.variance_threshold_percent:
            return True
        threshold = abs(Decimal(filters.variance_threshold_percent))
        return abs(self._parse_decimal(row.get("actual_vs_forecast_percent")) or ZERO) >= threshold

    def _synthetic_forecast_line(
        self,
        version: dict[str, Any],
        account: dict[str, Any],
        period: dict[str, Any],
        department: str,
        project: str,
    ) -> dict[str, Any]:
        return {
            "forecast_version_id": version["forecast_version_id"],
            "forecast_version_code": version["forecast_version_code"],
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
            if exclude_line_id and line["forecast_line_id"] == exclude_line_id:
                continue
            if line["line_status"] == "Voided":
                continue
            if (
                line["forecast_version_id"] == record["forecast_version_id"]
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
        forecast_version_id_or_code: str,
    ) -> dict[str, Any] | None:
        lookup = forecast_version_id_or_code.strip().lower()
        return next(
            (
                version
                for version in versions
                if version["forecast_version_id"].lower() == lookup
                or version["forecast_version_code"].lower() == lookup
            ),
            None,
        )

    def _find_line(
        self,
        lines: list[dict[str, Any]],
        forecast_line_id: str,
    ) -> dict[str, Any] | None:
        lookup = forecast_line_id.strip().lower()
        return next((line for line in lines if line["forecast_line_id"].lower() == lookup), None)

    def _find_assumption(
        self,
        assumptions: list[dict[str, Any]],
        forecast_assumption_id: str,
    ) -> dict[str, Any] | None:
        lookup = forecast_assumption_id.strip().lower()
        return next((assumption for assumption in assumptions if assumption["forecast_assumption_id"].lower() == lookup), None)

    def _find_duplicate_assumption(
        self,
        assumptions: list[dict[str, Any]],
        record: dict[str, Any],
        *,
        exclude_assumption_id: str = "",
    ) -> dict[str, Any] | None:
        for assumption in assumptions:
            if exclude_assumption_id and assumption["forecast_assumption_id"] == exclude_assumption_id:
                continue
            if (
                assumption["forecast_version_id"] == record["forecast_version_id"]
                and assumption["assumption_code"].lower() == record["assumption_code"].lower()
            ):
                return assumption
        return None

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
        forecast_version_id: str,
    ) -> list[dict[str, Any]]:
        return [line for line in lines if line["forecast_version_id"] == forecast_version_id]

    def _assumptions_for_version(
        self,
        assumptions: list[dict[str, Any]],
        forecast_version_id: str,
    ) -> list[dict[str, Any]]:
        return [assumption for assumption in assumptions if assumption["forecast_version_id"] == forecast_version_id]

    def _read_versions_without_mutation(self) -> list[dict[str, Any]]:
        return read_erp_csv(self.versions_path)

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        return read_erp_csv(self.lines_path)

    def _read_assumptions_without_mutation(self) -> list[dict[str, Any]]:
        return read_erp_csv(self.assumptions_path)

    def _write_versions(self, versions: list[dict[str, Any]]) -> None:
        write_erp_csv(self.versions_path, versions, FORECAST_VERSION_FIELDS)

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(self.lines_path, lines, FORECAST_LINE_FIELDS)

    def _write_assumptions(self, assumptions: list[dict[str, Any]]) -> None:
        write_erp_csv(self.assumptions_path, assumptions, FORECAST_ASSUMPTION_FIELDS)

    def _replace_version(
        self,
        versions: list[dict[str, Any]],
        forecast_version_id: str,
        updated: dict[str, Any],
    ) -> None:
        for index, version in enumerate(versions):
            if version["forecast_version_id"] == forecast_version_id:
                versions[index] = updated
                return
        raise HTTPException(status_code=404, detail=f"Forecast version not found: {forecast_version_id}")

    def _replace_line(
        self,
        lines: list[dict[str, Any]],
        forecast_line_id: str,
        updated: dict[str, Any],
    ) -> None:
        for index, line in enumerate(lines):
            if line["forecast_line_id"] == forecast_line_id:
                lines[index] = updated
                return
        raise HTTPException(status_code=404, detail=f"Forecast line not found: {forecast_line_id}")

    def _replace_assumption(
        self,
        assumptions: list[dict[str, Any]],
        forecast_assumption_id: str,
        updated: dict[str, Any],
    ) -> None:
        for index, assumption in enumerate(assumptions):
            if assumption["forecast_assumption_id"] == forecast_assumption_id:
                assumptions[index] = updated
                return
        raise HTTPException(status_code=404, detail=f"Forecast assumption not found: {forecast_assumption_id}")

    def _version_action(self, action_key: str) -> tuple[str, str]:
        action = action_key.strip().lower()
        if action not in VERSION_ACTIONS:
            raise HTTPException(status_code=404, detail=f"Unsupported forecast version action: {action_key}")
        return VERSION_ACTIONS[action]

    def _approval_status_for(self, status: str) -> str:
        if status in {"Draft", "Pending Approval", "Approved", "Rejected"}:
            return status
        return "Approved"

    def _version_result_summary(self, version: dict[str, Any], operation: str) -> dict[str, Any]:
        return {
            "forecast_version_id": version["forecast_version_id"],
            "forecast_version_code": version["forecast_version_code"],
            "fiscal_year": version["fiscal_year"],
            "scenario": version["scenario"],
            "currency": version["currency"],
            "status": version["status"],
            "approval_status": version["approval_status"],
            "line_count": version["line_count"],
            "total_forecast_amount": version["total_forecast_amount"],
            "operation": operation,
        }

    def _line_result_summary(self, line: dict[str, Any], operation: str) -> dict[str, Any]:
        return {
            "forecast_line_id": line["forecast_line_id"],
            "forecast_version_id": line["forecast_version_id"],
            "forecast_version_code": line["forecast_version_code"],
            "period_id": line["period_id"],
            "account_code": line["account_code"],
            "department": line["department"],
            "project": line["project"],
            "forecast_amount": line["forecast_amount"],
            "currency": line["currency"],
            "line_status": line["line_status"],
            "operation": operation,
        }

    def _assumption_result_summary(self, assumption: dict[str, Any], operation: str) -> dict[str, Any]:
        return {
            "forecast_assumption_id": assumption["forecast_assumption_id"],
            "forecast_version_id": assumption["forecast_version_id"],
            "forecast_version_code": assumption["forecast_version_code"],
            "assumption_code": assumption["assumption_code"],
            "assumption_type": assumption["assumption_type"],
            "assumption_value": assumption["assumption_value"],
            "status": assumption["status"],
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
            domain=FORECAST_DOMAIN,
            workflow=workflow,
            action=action,
            record_type=record_type,
            record_id=record_id,
        )

    def _filters_payload(self, filters: ForecastVsBudgetActualFilters) -> dict[str, Any]:
        return {
            "fiscal_year": filters.fiscal_year,
            "period_id": filters.period_id,
            "forecast_version_id": filters.forecast_version_id,
            "forecast_version_code": filters.forecast_version_code,
            "budget_version_id": filters.budget_version_id,
            "budget_version_code": filters.budget_version_code,
            "scenario": filters.scenario,
            "forecast_cycle": filters.forecast_cycle,
            "account_code": filters.account_code,
            "account_type": filters.account_type,
            "department": filters.department,
            "project": filters.project,
            "currency": filters.currency,
            "include_zero_budget": filters.include_zero_budget,
            "include_zero_forecast": filters.include_zero_forecast,
            "include_zero_actual": filters.include_zero_actual,
            "variance_threshold_percent": filters.variance_threshold_percent,
        }

    def _matching_budget_inputs(
        self,
        filters: ForecastVsBudgetActualFilters,
        forecast_versions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        raw_budget_lines = self.budget_management_service._read_lines_without_mutation()
        budget_versions = [
            self.budget_management_service._with_line_totals(version, raw_budget_lines)
            for version in self.budget_management_service._read_versions_without_mutation()
        ]
        selected_budget_versions: list[dict[str, Any]] = []
        if filters.budget_version_id or filters.budget_version_code:
            selected = self._find_budget_version(filters.budget_version_id or filters.budget_version_code)
            selected_budget_versions = [selected] if selected else []
        else:
            baseline_ids = {
                version["baseline_budget_version_id"]
                for version in forecast_versions
                if version.get("baseline_budget_version_id")
            }
            baseline_codes = {
                version["baseline_budget_version_code"]
                for version in forecast_versions
                if version.get("baseline_budget_version_code")
            }
            selected_budget_versions = [
                version
                for version in budget_versions
                if version["budget_version_id"] in baseline_ids or version["budget_version_code"] in baseline_codes
            ]
            if not selected_budget_versions:
                selected_budget_versions = [
                    version
                    for version in budget_versions
                    if version["status"] == "Active"
                    and (not filters.fiscal_year or version["fiscal_year"] == filters.fiscal_year)
                    and (not filters.currency or version["currency"] == filters.currency)
                ]
        budget_version_ids = {version["budget_version_id"] for version in selected_budget_versions}
        budget_lines = [
            line
            for line in raw_budget_lines
            if line["budget_version_id"] in budget_version_ids and line["line_status"] == "Active"
        ]
        return {"budget_versions": selected_budget_versions, "budget_lines": budget_lines}

    def _find_budget_version(self, budget_version_id_or_code: str) -> dict[str, Any] | None:
        lookup = budget_version_id_or_code.strip().lower()
        raw_budget_lines = self.budget_management_service._read_lines_without_mutation()
        return next(
            (
                self.budget_management_service._with_line_totals(version, raw_budget_lines)
                for version in self.budget_management_service._read_versions_without_mutation()
                if version["budget_version_id"].lower() == lookup
                or version["budget_version_code"].lower() == lookup
            ),
            None,
        )

    def _planning_line_matches_common_filters(
        self,
        line: dict[str, Any],
        filters: ForecastVsBudgetActualFilters,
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

    def _amounts_by_planning_key(self, lines: list[dict[str, Any]], amount_field: str) -> dict[tuple[str, str, str, str], Decimal]:
        amounts: dict[tuple[str, str, str, str], Decimal] = {}
        for line in lines:
            key = self._planning_key(line["period_id"], line["account_code"], line["department"], line["project"])
            amounts[key] = amounts.get(key, ZERO) + (self._parse_decimal(line.get(amount_field)) or ZERO)
        return amounts

    def _planning_key(
        self,
        period_id: str,
        account_code: str,
        department: str,
        project: str,
    ) -> tuple[str, str, str, str]:
        return (period_id, account_code.lower(), department, project)

    def _report_key(
        self,
        version_id: str,
        period_id: str,
        account_code: str,
        department: str,
        project: str,
    ) -> tuple[str, str, str, str, str]:
        return (version_id, period_id, account_code.lower(), department, project)

    def _forecast_version_id(self, forecast_version_code: str) -> str:
        safe_code = "".join(ch if ch.isalnum() else "-" for ch in forecast_version_code.upper()).strip("-")
        return f"FORECAST-{safe_code or 'VERSION'}"

    def _forecast_line_id(
        self,
        version_code: str,
        period_id: str,
        account_code: str,
        department: str,
        project: str,
    ) -> str:
        raw = "-".join([version_code, period_id, account_code, department or "NO-DEPT", project or "NO-PROJECT"])
        safe = "".join(ch if ch.isalnum() else "-" for ch in raw.upper()).strip("-")
        return f"FORECAST-LINE-{safe or 'LINE'}"

    def _forecast_assumption_id(self, version_code: str, assumption_code: str) -> str:
        raw = "-".join([version_code, assumption_code])
        safe = "".join(ch if ch.isalnum() else "-" for ch in raw.upper()).strip("-")
        return f"FORECAST-ASSUMPTION-{safe or 'ASSUMPTION'}"

    def _validate_currency(self, currency: str) -> list[dict[str, Any]]:
        if not currency or not CURRENCY_PATTERN.match(currency):
            return [validation_error(field="currency", code="invalid_currency", message="Currency must be a three-letter uppercase code.", value=currency)]
        return self.config_resolver_service.validate_active_currency(currency)

    def _parse_optional_decimal(self, value: Any) -> Decimal | None:
        if value in (None, ""):
            return None
        return self._parse_decimal(value)

    def _forecast_amount_from_driver(self, forecast_amount: str, driver_value: str, driver_rate: str) -> Decimal | None:
        amount = self._parse_decimal(forecast_amount)
        value = self._parse_optional_decimal(driver_value)
        rate = self._parse_optional_decimal(driver_rate)
        if value is not None and rate is not None and (amount is None or amount == ZERO):
            return (value * rate).quantize(Decimal("0.01"))
        return amount

    def _safe_percent(self, numerator: Decimal, denominator: Decimal) -> Decimal:
        if denominator == ZERO:
            return ZERO
        return (numerator / abs(denominator)) * Decimal("100")

    def _parse_decimal(self, value: Any) -> Decimal | None:
        try:
            return Decimal(str(value or "0").replace(",", "").strip()).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return None

    def _format_money(self, value: Decimal) -> str:
        return f"{value.quantize(Decimal('0.01')):.2f}"

    def _format_percent(self, value: Decimal) -> str:
        return f"{value.quantize(Decimal('0.01')):.2f}"
