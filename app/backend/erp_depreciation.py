"""Fixed Assets depreciation schedule and posting workflow service."""

from __future__ import annotations

from calendar import monthrange
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_fixed_assets import FixedAssetsService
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

DEPRECIATION_SCHEDULE_FIELDS = [
    "depreciation_schedule_id",
    "schedule_number",
    "asset_id",
    "asset_number",
    "asset_name",
    "depreciation_method",
    "depreciation_start_date",
    "depreciation_end_date",
    "useful_life_months",
    "acquisition_cost",
    "salvage_value",
    "depreciable_basis",
    "prior_accumulated_depreciation",
    "scheduled_depreciation_amount",
    "posted_depreciation_amount",
    "remaining_depreciation_amount",
    "net_book_value_before",
    "net_book_value_after",
    "status",
    "approval_status",
    "posting_date",
    "period_id",
    "journal_id",
    "notes",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "rejection_reason",
    "posted_at",
    "posted_by",
    "voided_at",
    "voided_by",
    "void_reason",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

DEPRECIATION_SCHEDULE_LINE_FIELDS = [
    "depreciation_schedule_line_id",
    "depreciation_schedule_id",
    "asset_id",
    "asset_number",
    "line_number",
    "fiscal_year",
    "period_id",
    "period_number",
    "period_name",
    "depreciation_date",
    "depreciation_amount",
    "accumulated_depreciation_after",
    "net_book_value_after",
    "status",
    "posted_at",
    "posted_by",
    "journal_id",
    "journal_line_reference",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

SCHEDULE_STATUSES = {"Draft", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"}
ALLOWED_STATUS_TRANSITIONS = {
    "Draft": {"Pending Approval", "Voided"},
    "Pending Approval": {"Approved", "Rejected"},
    "Approved": {"Posted"},
    "Rejected": {"Voided"},
    "Posted": set(),
    "Voided": set(),
}
STATUS_ACTIONS = {
    "submit": ("SUBMIT_DEPRECIATION_SCHEDULE", "Pending Approval"),
    "approve": ("APPROVE_DEPRECIATION_SCHEDULE", "Approved"),
    "reject": ("REJECT_DEPRECIATION_SCHEDULE", "Rejected"),
    "post": ("POST_DEPRECIATION_SCHEDULE", "Posted"),
    "void": ("VOID_DEPRECIATION_SCHEDULE", "Voided"),
}
SOURCE_WORKFLOW = "Depreciation"
NUMBERING_SEQUENCE_CODE = "DEPRECIATION_SCHEDULE"
DEFAULT_ACTOR = "fixed.assets@example.com"
ZERO_MONEY = Decimal("0.00")
ONE_CENT = Decimal("0.01")


class DepreciationScheduleGenerateRequest(BaseModel):
    schedule_number: str = ""
    asset_id: str = ""
    asset_number: str = ""
    depreciation_start_date: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class DepreciationScheduleUpdateRequest(BaseModel):
    depreciation_start_date: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class DepreciationScheduleActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    reason: str = ""
    posting_date: str = ""
    period_id: str = ""


class FixedAssetsDepreciationService:
    def __init__(
        self,
        *,
        schedules_path: Path = ERP_DATA_ROOT / "depreciation_schedules.csv",
        lines_path: Path = ERP_DATA_ROOT / "depreciation_schedule_lines.csv",
        fixed_assets_service: FixedAssetsService | None = None,
        accounts_service: ChartOfAccountsService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.schedules_path = schedules_path
        self.lines_path = lines_path
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=schedules_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.fixed_assets_service = fixed_assets_service or FixedAssetsService(
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path
        )
        self.accounts_service = accounts_service or ChartOfAccountsService(
            workflow_operations_path=workflow_operations_path
        )
        self.fiscal_periods_service = fiscal_periods_service or FiscalPeriodsService(
            workflow_operations_path=workflow_operations_path
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_depreciation_files(self) -> None:
        if not self.schedules_path.exists():
            write_erp_csv(self.schedules_path, [], DEPRECIATION_SCHEDULE_FIELDS)
        if not self.lines_path.exists():
            write_erp_csv(self.lines_path, [], DEPRECIATION_SCHEDULE_LINE_FIELDS)

    def list_depreciation_schedules(self) -> list[dict[str, Any]]:
        self.ensure_depreciation_files()
        line_counts = self._line_counts(self._read_lines_without_mutation())
        return [
            {**schedule, "line_count": line_counts.get(schedule["depreciation_schedule_id"], 0)}
            for schedule in sorted(
                self._read_schedules_without_mutation(),
                key=lambda item: (item["depreciation_start_date"], item["schedule_number"]),
                reverse=True,
            )
        ]

    def get_depreciation_schedule(self, depreciation_schedule_id: str) -> dict[str, Any]:
        self.ensure_depreciation_files()
        schedule = self._find_schedule(self._read_schedules_without_mutation(), depreciation_schedule_id)
        if not schedule:
            raise HTTPException(status_code=404, detail=f"Depreciation schedule not found: {depreciation_schedule_id}")
        lines = self._lines_for_schedule(self._read_lines_without_mutation(), depreciation_schedule_id)
        return {**schedule, "lines": lines, "line_count": len(lines)}

    def depreciation_forecast(
        self,
        asset_id_or_number: str = "",
        *,
        months: int = 12,
    ) -> list[dict[str, Any]]:
        assets = self._eligible_assets(asset_id_or_number)
        forecast: list[dict[str, Any]] = []
        for asset in assets:
            lines = self._straight_line_lines(
                asset=asset,
                schedule_id=f"FORECAST-{asset['asset_id']}",
                operation_id="",
                timestamp="",
                actor="",
                limit_months=months,
            )
            forecast.extend(
                {
                    "asset_id": asset["asset_id"],
                    "asset_number": asset["asset_number"],
                    "asset_name": asset["asset_name"],
                    "depreciation_date": line["depreciation_date"],
                    "depreciation_amount": line["depreciation_amount"],
                    "accumulated_depreciation_after": line["accumulated_depreciation_after"],
                    "net_book_value_after": line["net_book_value_after"],
                }
                for line in lines
            )
        return forecast[:months] if asset_id_or_number else forecast

    def posted_depreciation_by_asset(self, asset_id_or_number: str = "") -> list[dict[str, Any]]:
        schedules = [
            schedule
            for schedule in self._read_schedules_without_mutation()
            if schedule["status"] == "Posted"
            and (
                not asset_id_or_number.strip()
                or schedule["asset_id"].lower() == asset_id_or_number.strip().lower()
                or schedule["asset_number"].lower() == asset_id_or_number.strip().lower()
            )
        ]
        totals: dict[str, dict[str, Any]] = {}
        for schedule in schedules:
            bucket = totals.setdefault(
                schedule["asset_id"],
                {
                    "asset_id": schedule["asset_id"],
                    "asset_number": schedule["asset_number"],
                    "asset_name": schedule["asset_name"],
                    "posted_depreciation_amount": ZERO_MONEY,
                    "posted_schedule_count": 0,
                },
            )
            bucket["posted_depreciation_amount"] += self._parse_money(schedule["posted_depreciation_amount"]) or ZERO_MONEY
            bucket["posted_schedule_count"] += 1
        return [
            {
                **bucket,
                "posted_depreciation_amount": self._format_money(bucket["posted_depreciation_amount"]),
            }
            for bucket in sorted(totals.values(), key=lambda item: item["asset_number"])
        ]

    def fixed_asset_net_book_value(self, asset_id_or_number: str) -> dict[str, Any] | None:
        book_value = self.fixed_assets_service.asset_book_value(asset_id_or_number)
        if not book_value:
            return None
        posted = self.posted_depreciation_by_asset(asset_id_or_number)
        posted_amount = posted[0]["posted_depreciation_amount"] if posted else "0.00"
        return {
            **book_value,
            "posted_depreciation_amount": posted_amount,
            "close_ready_book_value": book_value["net_book_value"],
        }

    def fixed_asset_close_readiness(self) -> dict[str, Any]:
        unposted = [
            schedule
            for schedule in self._read_schedules_without_mutation()
            if schedule["status"] == "Approved"
        ]
        return {
            "ready": not unposted,
            "unposted_approved_count": len(unposted),
            "unposted_approved_schedules": [
                {
                    "depreciation_schedule_id": schedule["depreciation_schedule_id"],
                    "schedule_number": schedule["schedule_number"],
                    "asset_id": schedule["asset_id"],
                    "asset_number": schedule["asset_number"],
                    "scheduled_depreciation_amount": schedule["scheduled_depreciation_amount"],
                    "posting_date": schedule["posting_date"],
                    "period_id": schedule["period_id"],
                }
                for schedule in unposted
            ],
        }

    def preview_generate(self, request: DepreciationScheduleGenerateRequest) -> dict[str, Any]:
        schedules = self._read_schedules_without_mutation()
        asset = self._request_asset(request.asset_id, request.asset_number)
        schedule, lines = self._new_schedule(request, asset)
        return self._preview(
            action="GENERATE_DEPRECIATION_SCHEDULE",
            schedule=schedule,
            lines=lines,
            request_summary=request.model_dump(),
            validation_errors=self._validate_generate(schedule, lines, schedules, asset),
        )

    def commit_generate(
        self,
        request: DepreciationScheduleGenerateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(
            confirmation_header,
            action="GENERATE_DEPRECIATION_SCHEDULE",
        )
        preview = self.preview_generate(request)
        self._raise_for_invalid_preview(preview)

        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        schedule = preview["preview"]["schedule"]
        lines = preview["preview"]["lines"]
        context = self._context("GENERATE_DEPRECIATION_SCHEDULE", schedule["depreciation_schedule_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=schedule["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                **self._result_summary(schedule),
                "numbering_sequence_code": preview["preview"].get("numbering_sequence", {}).get("sequence_code", ""),
                "generated_document_number": preview["preview"].get("numbering_sequence", {}).get("document_number", ""),
            },
            timestamp=timestamp,
        )
        header_record = self._stamp_schedule(
            schedule,
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        line_records = [
            self._stamp_line(
                line,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for line in lines
        ]
        self._write_schedules([*self._read_schedules_without_mutation(), header_record])
        self._write_lines([*self._read_lines_without_mutation(), *line_records])
        numbering = self._consume_numbering_sequence(preview, actor, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "schedule": self._public_schedule(header_record),
                "lines": [self._public_line(line) for line in line_records],
                "numbering_sequence": numbering,
                **self._result_summary(header_record),
            },
        )

    def preview_update(
        self,
        depreciation_schedule_id: str,
        request: DepreciationScheduleUpdateRequest,
    ) -> dict[str, Any]:
        schedules = self._read_schedules_without_mutation()
        current = self._find_schedule(schedules, depreciation_schedule_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Depreciation schedule not found: {depreciation_schedule_id}")
        asset = self._asset_for_schedule(current)
        schedule, lines = self._updated_schedule(current, request, asset)
        return self._preview(
            action="UPDATE_DEPRECIATION_SCHEDULE",
            schedule=schedule,
            lines=lines,
            request_summary={"depreciation_schedule_id": depreciation_schedule_id, **request.model_dump()},
            validation_errors=self._validate_update(schedule, lines, current, asset),
            status_before=current["status"],
        )

    def commit_update(
        self,
        depreciation_schedule_id: str,
        request: DepreciationScheduleUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(
            confirmation_header,
            action="UPDATE_DEPRECIATION_SCHEDULE",
        )
        preview = self.preview_update(depreciation_schedule_id, request)
        self._raise_for_invalid_preview(preview)

        schedules = self._read_schedules_without_mutation()
        current = self._find_schedule(schedules, depreciation_schedule_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Depreciation schedule not found: {depreciation_schedule_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        schedule = preview["preview"]["schedule"]
        lines = preview["preview"]["lines"]
        context = self._context("UPDATE_DEPRECIATION_SCHEDULE", depreciation_schedule_id)
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=schedule["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(schedule),
            timestamp=timestamp,
        )
        header_record = self._stamp_schedule(
            {
                **schedule,
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        line_records = [
            self._stamp_line(
                line,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for line in lines
        ]
        self._replace_schedule(schedules, depreciation_schedule_id, header_record)
        retained_lines = [
            line
            for line in self._read_lines_without_mutation()
            if line["depreciation_schedule_id"] != depreciation_schedule_id
        ]
        self._write_lines([*retained_lines, *line_records])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "schedule": self._public_schedule(header_record),
                "lines": [self._public_line(line) for line in line_records],
                **self._result_summary(header_record),
            },
        )

    def preview_action(
        self,
        depreciation_schedule_id: str,
        action_key: str,
        request: DepreciationScheduleActionRequest,
    ) -> dict[str, Any]:
        action, target_status = self._action_definition(action_key)
        schedules = self._read_schedules_without_mutation()
        current = self._find_schedule(schedules, depreciation_schedule_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Depreciation schedule not found: {depreciation_schedule_id}")
        lines = self._lines_for_schedule(self._read_lines_without_mutation(), depreciation_schedule_id)
        asset = self._asset_for_schedule(current)
        schedule, next_lines = self._action_schedule(current, lines, target_status, request)
        return self._preview(
            action=action,
            schedule=schedule,
            lines=next_lines,
            request_summary={"depreciation_schedule_id": depreciation_schedule_id, "action": action_key, **request.model_dump()},
            validation_errors=self._validate_action(current, schedule, next_lines, target_status, action_key, request, asset),
            status_before=current["status"],
        )

    def commit_action(
        self,
        depreciation_schedule_id: str,
        action_key: str,
        request: DepreciationScheduleActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action, target_status = self._action_definition(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_action(depreciation_schedule_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        schedules = self._read_schedules_without_mutation()
        current = self._find_schedule(schedules, depreciation_schedule_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Depreciation schedule not found: {depreciation_schedule_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        schedule = preview["preview"]["schedule"]
        lines = preview["preview"]["lines"]
        context = self._context(action, depreciation_schedule_id)
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=target_status,
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(schedule),
            timestamp=timestamp,
        )
        header_record = self._stamp_schedule(
            {
                **schedule,
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        line_records = [
            self._stamp_line(
                line,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
            )
            for line in lines
        ]
        if target_status == "Posted":
            self._apply_posting_to_asset(schedule, audit_event["operation_id"], timestamp, actor)
        self._replace_schedule(schedules, depreciation_schedule_id, header_record)
        retained_lines = [
            line
            for line in self._read_lines_without_mutation()
            if line["depreciation_schedule_id"] != depreciation_schedule_id
        ]
        self._write_lines([*retained_lines, *line_records])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "schedule": self._public_schedule(header_record),
                "lines": [self._public_line(line) for line in line_records],
                **self._result_summary(header_record),
            },
        )

    def _read_schedules_without_mutation(self) -> list[dict[str, Any]]:
        if not self.schedules_path.exists():
            return []
        return [self._from_schedule_csv(row) for row in read_erp_csv(self.schedules_path)]

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.lines_path.exists():
            return []
        return [self._from_line_csv(row) for row in read_erp_csv(self.lines_path)]

    def _write_schedules(self, schedules: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.schedules_path,
            [self._to_schedule_csv(schedule) for schedule in schedules],
            DEPRECIATION_SCHEDULE_FIELDS,
        )

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.lines_path,
            [self._to_line_csv(line) for line in lines],
            DEPRECIATION_SCHEDULE_LINE_FIELDS,
        )

    def _replace_schedule(
        self,
        schedules: list[dict[str, Any]],
        depreciation_schedule_id: str,
        record: dict[str, Any],
    ) -> None:
        self._write_schedules(
            [
                record if schedule["depreciation_schedule_id"] == depreciation_schedule_id else schedule
                for schedule in schedules
            ]
        )

    def _request_asset(self, asset_id: str, asset_number: str) -> dict[str, Any] | None:
        lookup = asset_id.strip() or asset_number.strip()
        if not lookup:
            return None
        assets = self.fixed_assets_service._read_assets_without_mutation()
        return self.fixed_assets_service._find_by_id_or_number(assets, lookup)

    def _asset_for_schedule(self, schedule: dict[str, Any]) -> dict[str, Any] | None:
        return self._request_asset(schedule["asset_id"], schedule["asset_number"])

    def _eligible_assets(self, asset_id_or_number: str = "") -> list[dict[str, Any]]:
        lookup = asset_id_or_number.strip().lower()
        return [
            asset
            for asset in self.fixed_assets_service._read_assets_without_mutation()
            if self.fixed_assets_service._is_depreciable_asset(asset)
            and (
                not lookup
                or asset["asset_id"].lower() == lookup
                or asset["asset_number"].lower() == lookup
            )
        ]

    def _new_schedule(
        self,
        request: DepreciationScheduleGenerateRequest,
        asset: dict[str, Any] | None,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.schedule_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="Fixed Assets",
            document_type="Depreciation Schedule",
        )
        schedule_number = numbering["document_number"]
        schedule_id = self._schedule_id(schedule_number)
        if not asset:
            start_date = request.depreciation_start_date.strip()
            schedule = self._blank_schedule(schedule_id, schedule_number, start_date, request.notes.strip())
            schedule["_numbering_sequence"] = numbering["numbering_sequence"]
            return schedule, []
        depreciation_start_date = (
            request.depreciation_start_date.strip()
            or asset.get("depreciation_start_date", "")
            or asset.get("placed_in_service_date", "")
        )
        schedule = self._schedule_from_asset(
            asset=asset,
            schedule_id=schedule_id,
            schedule_number=schedule_number,
            depreciation_start_date=depreciation_start_date,
            notes=request.notes.strip(),
        )
        lines = self._straight_line_lines(asset=asset, schedule_id=schedule_id)
        if depreciation_start_date:
            lines = self._straight_line_lines(
                asset={**asset, "depreciation_start_date": depreciation_start_date},
                schedule_id=schedule_id,
            )
        schedule = self._schedule_with_line_totals(schedule, lines)
        schedule["_numbering_sequence"] = numbering["numbering_sequence"]
        return schedule, lines

    def _updated_schedule(
        self,
        current: dict[str, Any],
        request: DepreciationScheduleUpdateRequest,
        asset: dict[str, Any] | None,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        if not asset:
            schedule = {
                **current,
                "depreciation_start_date": request.depreciation_start_date.strip() or current["depreciation_start_date"],
                "notes": request.notes.strip(),
            }
            return schedule, self._lines_for_schedule(self._read_lines_without_mutation(), current["depreciation_schedule_id"])
        start_date = request.depreciation_start_date.strip() or current["depreciation_start_date"]
        schedule = self._schedule_from_asset(
            asset=asset,
            schedule_id=current["depreciation_schedule_id"],
            schedule_number=current["schedule_number"],
            depreciation_start_date=start_date,
            notes=request.notes.strip(),
        )
        schedule = {
            **schedule,
            "status": current["status"],
            "approval_status": current["approval_status"],
            "submitted_at": current["submitted_at"],
            "submitted_by": current["submitted_by"],
            "approved_at": current["approved_at"],
            "approved_by": current["approved_by"],
            "rejected_at": current["rejected_at"],
            "rejected_by": current["rejected_by"],
            "rejection_reason": current["rejection_reason"],
            "posted_at": current["posted_at"],
            "posted_by": current["posted_by"],
            "voided_at": current["voided_at"],
            "voided_by": current["voided_by"],
            "void_reason": current["void_reason"],
        }
        lines = self._straight_line_lines(
            asset={**asset, "depreciation_start_date": start_date},
            schedule_id=current["depreciation_schedule_id"],
        )
        return self._schedule_with_line_totals(schedule, lines), lines

    def _blank_schedule(
        self,
        schedule_id: str,
        schedule_number: str,
        start_date: str,
        notes: str,
    ) -> dict[str, Any]:
        return {
            field: ""
            for field in DEPRECIATION_SCHEDULE_FIELDS
        } | {
            "depreciation_schedule_id": schedule_id,
            "schedule_number": schedule_number,
            "depreciation_start_date": start_date,
            "status": "Draft",
            "approval_status": "Not Submitted",
            "notes": notes,
            "source_workflow": SOURCE_WORKFLOW,
        }

    def _schedule_from_asset(
        self,
        *,
        asset: dict[str, Any],
        schedule_id: str,
        schedule_number: str,
        depreciation_start_date: str,
        notes: str,
    ) -> dict[str, Any]:
        prior_accumulated = self._parse_money(asset.get("accumulated_depreciation", "")) or ZERO_MONEY
        acquisition_cost = self._parse_money(asset.get("acquisition_cost", "")) or ZERO_MONEY
        salvage_value = self._parse_money(asset.get("salvage_value", "")) or ZERO_MONEY
        depreciable_basis = self._parse_money(asset.get("depreciable_basis", "")) or ZERO_MONEY
        net_book_before = self._parse_money(asset.get("net_book_value", "")) or acquisition_cost
        remaining = max(depreciable_basis - prior_accumulated, ZERO_MONEY)
        return {
            "depreciation_schedule_id": schedule_id,
            "schedule_number": schedule_number,
            "asset_id": asset.get("asset_id", ""),
            "asset_number": asset.get("asset_number", ""),
            "asset_name": asset.get("asset_name", ""),
            "depreciation_method": asset.get("depreciation_method", ""),
            "depreciation_start_date": depreciation_start_date,
            "depreciation_end_date": "",
            "useful_life_months": asset.get("useful_life_months", ""),
            "acquisition_cost": self._format_money(acquisition_cost),
            "salvage_value": self._format_money(salvage_value),
            "depreciable_basis": self._format_money(depreciable_basis),
            "prior_accumulated_depreciation": self._format_money(prior_accumulated),
            "scheduled_depreciation_amount": "0.00",
            "posted_depreciation_amount": "0.00",
            "remaining_depreciation_amount": self._format_money(remaining),
            "net_book_value_before": self._format_money(net_book_before),
            "net_book_value_after": self._format_money(max(acquisition_cost - prior_accumulated, salvage_value)),
            "status": "Draft",
            "approval_status": "Not Submitted",
            "posting_date": "",
            "period_id": "",
            "journal_id": "",
            "notes": notes,
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "rejection_reason": "",
            "posted_at": "",
            "posted_by": "",
            "voided_at": "",
            "voided_by": "",
            "void_reason": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }

    def _schedule_with_line_totals(
        self,
        schedule: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> dict[str, Any]:
        scheduled_amount = sum((self._parse_money(line["depreciation_amount"]) or ZERO_MONEY for line in lines), ZERO_MONEY)
        prior = self._parse_money(schedule.get("prior_accumulated_depreciation", "")) or ZERO_MONEY
        acquisition_cost = self._parse_money(schedule.get("acquisition_cost", "")) or ZERO_MONEY
        salvage_value = self._parse_money(schedule.get("salvage_value", "")) or ZERO_MONEY
        depreciable_basis = self._parse_money(schedule.get("depreciable_basis", "")) or ZERO_MONEY
        new_accumulated = prior + scheduled_amount
        remaining = max(depreciable_basis - new_accumulated, ZERO_MONEY)
        return {
            **schedule,
            "depreciation_end_date": lines[-1]["depreciation_date"] if lines else "",
            "scheduled_depreciation_amount": self._format_money(scheduled_amount),
            "remaining_depreciation_amount": self._format_money(remaining),
            "net_book_value_after": self._format_money(max(acquisition_cost - new_accumulated, salvage_value)),
        }

    def _straight_line_lines(
        self,
        *,
        asset: dict[str, Any],
        schedule_id: str,
        operation_id: str = "",
        timestamp: str = "",
        actor: str = "",
        limit_months: int | None = None,
    ) -> list[dict[str, Any]]:
        start_date = self._parse_date(asset.get("depreciation_start_date", ""))
        if start_date is None:
            return []
        acquisition_cost = self._parse_money(asset.get("acquisition_cost", "")) or ZERO_MONEY
        salvage_value = self._parse_money(asset.get("salvage_value", "")) or ZERO_MONEY
        depreciable_basis = self._parse_money(asset.get("depreciable_basis", "")) or max(acquisition_cost - salvage_value, ZERO_MONEY)
        prior_accumulated = self._parse_money(asset.get("accumulated_depreciation", "")) or ZERO_MONEY
        useful_life = self._parse_int(asset.get("useful_life_months", "")) or 0
        if useful_life <= 0 or depreciable_basis <= ZERO_MONEY:
            return []
        monthly_amount = (depreciable_basis / Decimal(useful_life)).quantize(ONE_CENT)
        if monthly_amount <= ZERO_MONEY:
            monthly_amount = ONE_CENT
        remaining = max(depreciable_basis - prior_accumulated, ZERO_MONEY)
        accumulated = prior_accumulated
        lines: list[dict[str, Any]] = []
        max_lines = limit_months if limit_months is not None else useful_life
        for index in range(max_lines):
            if remaining <= ZERO_MONEY:
                break
            depreciation_amount = min(monthly_amount, remaining)
            if (limit_months is None and index == max_lines - 1) or remaining - depreciation_amount < ONE_CENT:
                depreciation_amount = remaining
            accumulated += depreciation_amount
            remaining -= depreciation_amount
            line_date = self._add_months(start_date, index)
            period = self._period_for_date(line_date)
            line = {
                "depreciation_schedule_line_id": f"{schedule_id}-L{index + 1:03d}",
                "depreciation_schedule_id": schedule_id,
                "asset_id": asset.get("asset_id", ""),
                "asset_number": asset.get("asset_number", ""),
                "line_number": str(index + 1),
                "fiscal_year": period.get("fiscal_year", str(line_date.year)),
                "period_id": period.get("period_id", f"FP-{line_date.year}-{line_date.month}"),
                "period_number": period.get("period_number", str(line_date.month)),
                "period_name": period.get("period_name", f"FY{line_date.year} P{line_date.month}"),
                "depreciation_date": line_date.isoformat(),
                "depreciation_amount": self._format_money(depreciation_amount),
                "accumulated_depreciation_after": self._format_money(accumulated),
                "net_book_value_after": self._format_money(max(acquisition_cost - accumulated, salvage_value)),
                "status": "Draft",
                "posted_at": "",
                "posted_by": "",
                "journal_id": "",
                "journal_line_reference": "",
                "memo": "Straight-line depreciation",
                "created_at": timestamp,
                "created_by": actor,
                "updated_at": timestamp,
                "updated_by": actor,
                "source_workflow": SOURCE_WORKFLOW,
                "source_operation_id": operation_id,
            }
            lines.append(line)
        return lines

    def _action_schedule(
        self,
        current: dict[str, Any],
        lines: list[dict[str, Any]],
        target_status: str,
        request: DepreciationScheduleActionRequest,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        schedule = {**current, "status": target_status}
        next_lines = [dict(line) for line in lines]
        actor = request.actor or DEFAULT_ACTOR
        if target_status == "Pending Approval":
            schedule["approval_status"] = "Pending Approval"
            schedule["submitted_at"] = normalize_timestamp()
            schedule["submitted_by"] = actor
        elif target_status == "Approved":
            schedule["approval_status"] = "Approved"
            schedule["approved_at"] = normalize_timestamp()
            schedule["approved_by"] = actor
        elif target_status == "Rejected":
            schedule["approval_status"] = "Rejected"
            schedule["rejected_at"] = normalize_timestamp()
            schedule["rejected_by"] = actor
            schedule["rejection_reason"] = request.reason.strip()
        elif target_status == "Posted":
            posted_amount = self._parse_money(current["scheduled_depreciation_amount"]) or ZERO_MONEY
            prior = self._parse_money(current["prior_accumulated_depreciation"]) or ZERO_MONEY
            new_accumulated = prior + posted_amount
            acquisition_cost = self._parse_money(current["acquisition_cost"]) or ZERO_MONEY
            salvage_value = self._parse_money(current["salvage_value"]) or ZERO_MONEY
            posted_at = normalize_timestamp()
            schedule.update(
                {
                    "approval_status": "Approved",
                    "posting_date": request.posting_date.strip(),
                    "period_id": request.period_id.strip(),
                    "posted_depreciation_amount": self._format_money(posted_amount),
                    "remaining_depreciation_amount": self._format_money(
                        max((self._parse_money(current["depreciable_basis"]) or ZERO_MONEY) - new_accumulated, ZERO_MONEY)
                    ),
                    "net_book_value_after": self._format_money(max(acquisition_cost - new_accumulated, salvage_value)),
                    "posted_at": posted_at,
                    "posted_by": actor,
                }
            )
            next_lines = [
                {
                    **line,
                    "status": "Posted",
                    "posted_at": posted_at,
                    "posted_by": actor,
                }
                for line in next_lines
            ]
        elif target_status == "Voided":
            schedule["voided_at"] = normalize_timestamp()
            schedule["voided_by"] = actor
            schedule["void_reason"] = request.reason.strip()
            next_lines = [{**line, "status": "Voided"} for line in next_lines]
        return schedule, next_lines

    def _validate_generate(
        self,
        schedule: dict[str, Any],
        lines: list[dict[str, Any]],
        schedules: list[dict[str, Any]],
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = self._validate_schedule_shape(schedule, lines, asset)
        if schedule["schedule_number"] and self._find_by_number(schedules, schedule["schedule_number"]):
            errors.append(
                validation_error(
                    field="schedule_number",
                    code="duplicate",
                    message="Schedule number must be unique.",
                    value=schedule["schedule_number"],
                )
            )
        return errors

    def _validate_update(
        self,
        schedule: dict[str, Any],
        lines: list[dict[str, Any]],
        current: dict[str, Any],
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = self._validate_schedule_shape(schedule, lines, asset)
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Only Draft depreciation schedules can be edited.",
                    value=current["status"],
                )
            )
        if current["status"] in {"Posted", "Voided"}:
            errors.append(
                validation_error(
                    field="status",
                    code="terminal_status",
                    message="Posted and Voided depreciation schedules are immutable.",
                    value=current["status"],
                )
            )
        return errors

    def _validate_action(
        self,
        current: dict[str, Any],
        schedule: dict[str, Any],
        lines: list[dict[str, Any]],
        target_status: str,
        action_key: str,
        request: DepreciationScheduleActionRequest,
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors: list[dict[str, Any]] = []
        if current["status"] not in SCHEDULE_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Depreciation schedule status is not supported.",
                    value=current["status"],
                )
            )
        if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current["status"], set()):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_status_transition",
                    message=f"Cannot transition depreciation schedule from {current['status']} to {target_status}.",
                    value=target_status,
                )
            )
        if current["status"] in {"Posted", "Voided"}:
            errors.append(
                validation_error(
                    field="status",
                    code="terminal_status",
                    message="Posted and Voided depreciation schedules are immutable in this workflow.",
                    value=current["status"],
                )
            )
        if action_key in {"reject", "void"} and not request.reason.strip():
            errors.append(
                validation_error(
                    field="reason",
                    code="required",
                    message="A reason is required for reject and void actions.",
                )
            )
        if action_key == "post":
            errors.extend(self._validate_posting(schedule, lines, request, asset))
        return errors

    def _validate_schedule_shape(
        self,
        schedule: dict[str, Any],
        lines: list[dict[str, Any]],
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors: list[dict[str, Any]] = []
        if not schedule.get("schedule_number"):
            errors.append(
                validation_error(
                    field="schedule_number",
                    code="required",
                    message="Schedule number is required.",
                )
            )
        if not schedule.get("asset_id") and not schedule.get("asset_number"):
            errors.append(
                validation_error(
                    field="asset_id",
                    code="required",
                    message="Asset ID or asset number is required.",
                )
            )
        if not asset:
            errors.append(
                validation_error(
                    field="asset_id",
                    code="asset_not_found",
                    message="Fixed asset must exist.",
                    value=schedule.get("asset_id") or schedule.get("asset_number"),
                )
            )
            return errors
        if asset["status"] != "Active":
            errors.append(
                validation_error(
                    field="asset_id",
                    code="asset_not_active",
                    message="Asset must be Active to generate depreciation.",
                    value=asset["status"],
                )
            )
        if asset["capitalization_status"] != "Capitalized":
            errors.append(
                validation_error(
                    field="asset_id",
                    code="asset_not_capitalized",
                    message="Asset must be Capitalized to generate depreciation.",
                    value=asset["capitalization_status"],
                )
            )
        if not self.fixed_assets_service.is_depreciable_asset_eligible(asset["asset_id"]):
            errors.append(
                validation_error(
                    field="asset_id",
                    code="asset_not_depreciable",
                    message="Asset must be an Active capitalized depreciable asset.",
                    value=asset["asset_id"],
                )
            )
        if asset["depreciation_method"] != "Straight Line":
            errors.append(
                validation_error(
                    field="depreciation_method",
                    code="unsupported_depreciation_method",
                    message="Only Straight Line depreciation schedule generation is supported in this workflow.",
                    value=asset["depreciation_method"],
                )
            )
        acquisition_cost = self._parse_money(asset["acquisition_cost"])
        salvage_value = self._parse_money(asset["salvage_value"])
        depreciable_basis = self._parse_money(asset["depreciable_basis"])
        useful_life = self._parse_int(asset["useful_life_months"])
        if acquisition_cost is None or acquisition_cost <= ZERO_MONEY:
            errors.append(
                validation_error(
                    field="acquisition_cost",
                    code="invalid_amount",
                    message="Acquisition cost must be greater than zero.",
                    value=asset["acquisition_cost"],
                )
            )
        if salvage_value is None or salvage_value < ZERO_MONEY:
            errors.append(
                validation_error(
                    field="salvage_value",
                    code="invalid_amount",
                    message="Salvage value must be greater than or equal to zero.",
                    value=asset["salvage_value"],
                )
            )
        if acquisition_cost is not None and salvage_value is not None and salvage_value > acquisition_cost:
            errors.append(
                validation_error(
                    field="salvage_value",
                    code="salvage_exceeds_cost",
                    message="Salvage value cannot exceed acquisition cost.",
                    value=asset["salvage_value"],
                )
            )
        expected_basis = max((acquisition_cost or ZERO_MONEY) - (salvage_value or ZERO_MONEY), ZERO_MONEY)
        if depreciable_basis != expected_basis:
            errors.append(
                validation_error(
                    field="depreciable_basis",
                    code="basis_mismatch",
                    message="Depreciable basis must equal acquisition cost minus salvage value.",
                    value=asset["depreciable_basis"],
                )
            )
        if useful_life is None or useful_life <= 0:
            errors.append(
                validation_error(
                    field="useful_life_months",
                    code="invalid_useful_life",
                    message="Useful life months must be greater than zero.",
                    value=asset["useful_life_months"],
                )
            )
        if not schedule.get("depreciation_start_date"):
            errors.append(
                validation_error(
                    field="depreciation_start_date",
                    code="required",
                    message="Depreciation start date is required.",
                )
            )
        start_date = self._parse_date(schedule.get("depreciation_start_date", ""))
        placed_date = self._parse_date(asset.get("placed_in_service_date", ""))
        if schedule.get("depreciation_start_date") and start_date is None:
            errors.append(
                validation_error(
                    field="depreciation_start_date",
                    code="invalid_date",
                    message="Depreciation start date must use YYYY-MM-DD.",
                    value=schedule.get("depreciation_start_date", ""),
                )
            )
        if start_date and placed_date and start_date < placed_date:
            errors.append(
                validation_error(
                    field="depreciation_start_date",
                    code="before_placed_in_service",
                    message="Depreciation start date cannot be before placed-in-service date.",
                    value=schedule["depreciation_start_date"],
                )
            )
        if useful_life and len(lines) > useful_life:
            errors.append(
                validation_error(
                    field="lines",
                    code="line_count_exceeds_life",
                    message="Generated depreciation lines must not exceed useful life months.",
                    value=len(lines),
                )
            )
        scheduled_amount = self._parse_money(schedule.get("scheduled_depreciation_amount", "")) or ZERO_MONEY
        prior = self._parse_money(schedule.get("prior_accumulated_depreciation", "")) or ZERO_MONEY
        if depreciable_basis is not None and scheduled_amount > max(depreciable_basis - prior, ZERO_MONEY):
            errors.append(
                validation_error(
                    field="scheduled_depreciation_amount",
                    code="scheduled_exceeds_remaining_basis",
                    message="Total scheduled depreciation cannot exceed remaining depreciable basis.",
                    value=schedule.get("scheduled_depreciation_amount", ""),
                )
            )
        if not lines and not errors:
            errors.append(
                validation_error(
                    field="lines",
                    code="no_depreciation_remaining",
                    message="No depreciation lines were generated because no depreciable basis remains.",
                )
            )
        return errors

    def _validate_posting(
        self,
        schedule: dict[str, Any],
        lines: list[dict[str, Any]],
        request: DepreciationScheduleActionRequest,
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors: list[dict[str, Any]] = []
        if not request.posting_date.strip():
            errors.append(
                validation_error(
                    field="posting_date",
                    code="required",
                    message="Posting date is required for depreciation posting.",
                )
            )
        if not request.period_id.strip():
            errors.append(
                validation_error(
                    field="period_id",
                    code="required",
                    message="Fiscal period is required for depreciation posting.",
                )
            )
        if request.posting_date.strip():
            open_period = self._open_posting_period(request.posting_date.strip())
            if not open_period:
                errors.append(
                    validation_error(
                        field="posting_date",
                        code="posting_period_not_open",
                        message="Posting date must resolve to an Open fiscal period.",
                        value=request.posting_date,
                    )
                )
            elif request.period_id.strip() and open_period["period_id"] != request.period_id.strip():
                errors.append(
                    validation_error(
                        field="period_id",
                        code="period_mismatch",
                        message="Fiscal period must match the Open period for the posting date.",
                        value=request.period_id,
                    )
                )
        if asset:
            errors.extend(self._validate_posting_accounts(asset))
        if not lines:
            errors.append(
                validation_error(
                    field="lines",
                    code="required",
                    message="Depreciation posting requires schedule lines.",
                )
            )
        return errors

    def _validate_posting_accounts(self, asset: dict[str, Any]) -> list[dict[str, Any]]:
        errors: list[dict[str, Any]] = []
        account_codes = {
            "depreciation_expense_account_code": asset.get("depreciation_expense_account_code", ""),
            "accumulated_depreciation_account_code": asset.get("accumulated_depreciation_account_code", ""),
        }
        accounts = self.accounts_service._read_accounts_without_mutation()
        account_by_code = {account["account_code"].lower(): account for account in accounts}
        for field, account_code in account_codes.items():
            if not account_code:
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message="Depreciation posting requires asset depreciation GL account coding.",
                    )
                )
                continue
            account = account_by_code.get(account_code.lower())
            if not account:
                errors.append(
                    validation_error(
                        field=field,
                        code="account_not_found",
                        message="GL account code must exist.",
                        value=account_code,
                    )
                )
                continue
            if account["status"] != "Active" or not account["is_posting_account"]:
                errors.append(
                    validation_error(
                        field=field,
                        code="account_not_posting",
                        message="GL account must be an Active posting account.",
                        value=account_code,
                    )
                )
        return errors

    def _apply_posting_to_asset(
        self,
        schedule: dict[str, Any],
        operation_id: str,
        timestamp: str,
        actor: str,
    ) -> None:
        assets = self.fixed_assets_service._read_assets_without_mutation()
        asset = self.fixed_assets_service._find_asset(assets, schedule["asset_id"])
        if not asset:
            raise HTTPException(status_code=404, detail=f"Fixed asset not found: {schedule['asset_id']}")
        new_accumulated = (
            self._parse_money(schedule["prior_accumulated_depreciation"]) or ZERO_MONEY
        ) + (self._parse_money(schedule["posted_depreciation_amount"]) or ZERO_MONEY)
        acquisition_cost = self._parse_money(asset["acquisition_cost"]) or ZERO_MONEY
        salvage_value = self._parse_money(asset["salvage_value"]) or ZERO_MONEY
        updated_asset = {
            **asset,
            "accumulated_depreciation": self._format_money(new_accumulated),
            "net_book_value": self._format_money(max(acquisition_cost - new_accumulated, salvage_value)),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_operation_id": operation_id,
        }
        self.fixed_assets_service._write_assets(
            [updated_asset if row["asset_id"] == asset["asset_id"] else row for row in assets]
        )

    def _preview(
        self,
        *,
        action: str,
        schedule: dict[str, Any],
        lines: list[dict[str, Any]],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        return build_preview_response(
            context=self._context(action, schedule["depreciation_schedule_id"]),
            request_summary=request_summary,
            preview_payload={
                "schedule": self._public_schedule(schedule),
                "lines": [self._public_line(line) for line in lines],
                "status_before": status_before,
                "status_after": schedule["status"],
                "depreciation_summary": self._depreciation_summary(schedule, lines),
                "accounting_impact": self._accounting_impact(schedule),
                "numbering_sequence": schedule.get("_numbering_sequence", {}),
            },
            impact_summary={
                "schedule_records_to_write": 1 if not validation_errors else 0,
                "line_records_to_write": len(lines) if not validation_errors else 0,
                "fixed_asset_book_value_update": "on_post_commit" if action == "POST_DEPRECIATION_SCHEDULE" else "none",
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "gl_journal": "future_work",
                "posted_reversal": "future_work",
            },
            validation_errors=validation_errors,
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
            sequence_code=numbering.get("sequence_code", NUMBERING_SEQUENCE_CODE),
            expected_document_number=numbering.get("document_number", ""),
            actor=actor,
            operation_id=operation_id,
            source_workflow=SOURCE_WORKFLOW,
        )

    def _depreciation_summary(
        self,
        schedule: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            "line_count": len(lines),
            "depreciation_method": schedule["depreciation_method"],
            "scheduled_depreciation_amount": schedule["scheduled_depreciation_amount"],
            "posted_depreciation_amount": schedule["posted_depreciation_amount"],
            "prior_accumulated_depreciation": schedule["prior_accumulated_depreciation"],
            "remaining_depreciation_amount": schedule["remaining_depreciation_amount"],
            "net_book_value_before": schedule["net_book_value_before"],
            "net_book_value_after": schedule["net_book_value_after"],
        }

    def _accounting_impact(self, schedule: dict[str, Any]) -> dict[str, Any]:
        asset = self._asset_for_schedule(schedule)
        return {
            "posting_date": schedule.get("posting_date", ""),
            "period_id": schedule.get("period_id", ""),
            "depreciation_expense_account_code": asset.get("depreciation_expense_account_code", "") if asset else "",
            "accumulated_depreciation_account_code": asset.get("accumulated_depreciation_account_code", "") if asset else "",
            "debit_depreciation_expense": schedule.get("scheduled_depreciation_amount", "0.00"),
            "credit_accumulated_depreciation": schedule.get("scheduled_depreciation_amount", "0.00"),
            "journal_creation": "not_implemented",
        }

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Fixed Assets",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="depreciation_schedule",
            record_id=record_id,
        )

    def _result_summary(self, schedule: dict[str, Any]) -> dict[str, Any]:
        prior = self._parse_money(schedule["prior_accumulated_depreciation"]) or ZERO_MONEY
        posted = self._parse_money(schedule["posted_depreciation_amount"]) or ZERO_MONEY
        return {
            "schedule_number": schedule["schedule_number"],
            "asset_id": schedule["asset_id"],
            "asset_number": schedule["asset_number"],
            "depreciation_method": schedule["depreciation_method"],
            "scheduled_depreciation_amount": schedule["scheduled_depreciation_amount"],
            "posted_depreciation_amount": schedule["posted_depreciation_amount"],
            "prior_accumulated_depreciation": schedule["prior_accumulated_depreciation"],
            "new_accumulated_depreciation": self._format_money(prior + posted),
            "net_book_value_before": schedule["net_book_value_before"],
            "net_book_value_after": schedule["net_book_value_after"],
            "posting_date": schedule["posting_date"],
            "period_id": schedule["period_id"],
            "journal_id": schedule["journal_id"],
        }

    def _stamp_schedule(
        self,
        schedule: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_schedule(schedule),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        return record

    def _stamp_line(
        self,
        line: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_line(line),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        return record

    def _action_definition(self, action_key: str) -> tuple[str, str]:
        definition = STATUS_ACTIONS.get(action_key)
        if not definition:
            raise HTTPException(status_code=404, detail=f"Unsupported depreciation schedule action: {action_key}")
        return definition

    def _open_posting_period(self, posting_date: str) -> dict[str, Any] | None:
        parsed_posting_date = self._parse_date(posting_date)
        if not parsed_posting_date:
            return None
        for period in self.fiscal_periods_service._read_periods_without_mutation():
            start_date = self._parse_date(period.get("start_date", ""))
            end_date = self._parse_date(period.get("end_date", ""))
            if period.get("status") == "Open" and start_date and end_date and start_date <= parsed_posting_date <= end_date:
                return period
        return None

    def _period_for_date(self, depreciation_date: date) -> dict[str, Any]:
        for period in self.fiscal_periods_service._read_periods_without_mutation():
            start_date = self._parse_date(period.get("start_date", ""))
            end_date = self._parse_date(period.get("end_date", ""))
            if start_date and end_date and start_date <= depreciation_date <= end_date:
                return period
        return {}

    def _find_schedule(
        self,
        schedules: list[dict[str, Any]],
        depreciation_schedule_id: str,
    ) -> dict[str, Any] | None:
        return next(
            (schedule for schedule in schedules if schedule["depreciation_schedule_id"] == depreciation_schedule_id),
            None,
        )

    def _find_by_number(
        self,
        schedules: list[dict[str, Any]],
        schedule_number: str,
    ) -> dict[str, Any] | None:
        lookup = schedule_number.strip().lower()
        return next((schedule for schedule in schedules if schedule["schedule_number"].lower() == lookup), None)

    def _lines_for_schedule(
        self,
        lines: list[dict[str, Any]],
        depreciation_schedule_id: str,
    ) -> list[dict[str, Any]]:
        return sorted(
            [line for line in lines if line["depreciation_schedule_id"] == depreciation_schedule_id],
            key=lambda line: int(line["line_number"] or 0),
        )

    def _line_counts(self, lines: list[dict[str, Any]]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for line in lines:
            schedule_id = line["depreciation_schedule_id"]
            counts[schedule_id] = counts.get(schedule_id, 0) + 1
        return counts

    def _schedule_id(self, schedule_number: str) -> str:
        safe_number = "".join(ch if ch.isalnum() else "-" for ch in schedule_number.upper()).strip("-")
        return f"FAD-{safe_number or 'SCHEDULE'}"

    def _add_months(self, value: date, months: int) -> date:
        month_index = value.month - 1 + months
        year = value.year + month_index // 12
        month = month_index % 12 + 1
        day = min(value.day, monthrange(year, month)[1])
        return date(year, month, day)

    def _parse_money(self, value: Any) -> Decimal | None:
        try:
            return Decimal(str(value or "0")).quantize(ZERO_MONEY)
        except (InvalidOperation, ValueError):
            return None

    def _parse_int(self, value: Any) -> int | None:
        try:
            if str(value or "").strip() == "":
                return None
            return int(str(value).strip())
        except ValueError:
            return None

    def _parse_date(self, value: Any) -> date | None:
        try:
            return date.fromisoformat(str(value or ""))
        except ValueError:
            return None

    def _format_money(self, value: Decimal) -> str:
        return format(value.quantize(ZERO_MONEY), "f")

    def _public_schedule(self, schedule: dict[str, Any]) -> dict[str, Any]:
        return {field: schedule.get(field, "") for field in DEPRECIATION_SCHEDULE_FIELDS}

    def _public_line(self, line: dict[str, Any]) -> dict[str, Any]:
        return {field: line.get(field, "") for field in DEPRECIATION_SCHEDULE_LINE_FIELDS}

    def _from_schedule_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in DEPRECIATION_SCHEDULE_FIELDS}

    def _from_line_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in DEPRECIATION_SCHEDULE_LINE_FIELDS}

    def _to_schedule_csv(self, schedule: dict[str, Any]) -> dict[str, str]:
        return {field: str(schedule.get(field, "")) for field in DEPRECIATION_SCHEDULE_FIELDS}

    def _to_line_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in DEPRECIATION_SCHEDULE_LINE_FIELDS}
