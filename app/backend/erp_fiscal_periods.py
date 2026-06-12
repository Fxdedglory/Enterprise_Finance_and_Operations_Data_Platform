"""General Ledger Fiscal Periods workflow service."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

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

FISCAL_PERIOD_FIELDS = [
    "period_id",
    "fiscal_year",
    "period_number",
    "period_name",
    "start_date",
    "end_date",
    "status",
    "is_adjustment_period",
    "closed_at",
    "closed_by",
    "reopened_at",
    "reopened_by",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

FISCAL_PERIOD_STATUSES = {"Future", "Open", "Soft Closed", "Closed"}
ALLOWED_STATUS_TRANSITIONS = {
    "Future": {"Open"},
    "Open": {"Soft Closed"},
    "Soft Closed": {"Open", "Closed"},
    "Closed": {"Open"},
}
DEFAULT_ACTOR = "erp.user@example.com"
SOURCE_WORKFLOW = "Fiscal Periods"


class FiscalPeriodCreateRequest(BaseModel):
    fiscal_year: str = ""
    period_number: str = ""
    period_name: str = ""
    start_date: str = ""
    end_date: str = ""
    status: str = "Future"
    is_adjustment_period: bool = False
    actor: str = DEFAULT_ACTOR


class FiscalPeriodUpdateRequest(BaseModel):
    period_name: str = ""
    start_date: str = ""
    end_date: str = ""
    is_adjustment_period: bool = False
    actor: str = DEFAULT_ACTOR


class FiscalPeriodStatusRequest(BaseModel):
    status: str
    actor: str = DEFAULT_ACTOR
    reopen: bool = False


class FiscalPeriodsService:
    def __init__(
        self,
        *,
        periods_path: Path = ERP_DATA_ROOT / "fiscal_periods.csv",
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.periods_path = periods_path
        self.workflow_operations_path = workflow_operations_path

    def ensure_periods_file(self) -> None:
        if not self.periods_path.exists():
            write_erp_csv(self.periods_path, [], FISCAL_PERIOD_FIELDS)

    def list_periods(self) -> list[dict[str, Any]]:
        self.ensure_periods_file()
        return sorted(
            [self._from_csv(row) for row in read_erp_csv(self.periods_path)],
            key=self._period_sort_key,
        )

    def get_open_posting_period(
        self,
        posting_date: str,
        *,
        fiscal_year: str | None = None,
    ) -> dict[str, Any] | None:
        parsed_date = self._parse_date(posting_date)
        if parsed_date is None:
            return None
        for period in self.list_periods():
            if fiscal_year and period["fiscal_year"] != str(fiscal_year).strip():
                continue
            if period["status"] != "Open":
                continue
            start_date = self._parse_date(period["start_date"])
            end_date = self._parse_date(period["end_date"])
            if start_date and end_date and start_date <= parsed_date <= end_date:
                return period
        return None

    def is_posting_date_open(self, posting_date: str, *, fiscal_year: str | None = None) -> bool:
        return self.get_open_posting_period(posting_date, fiscal_year=fiscal_year) is not None

    def preview_create(self, request: FiscalPeriodCreateRequest) -> dict[str, Any]:
        periods = self._read_periods_without_mutation()
        record = self._new_record(request)
        return self._preview(
            action="CREATE_PERIOD",
            record=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_create(record, periods),
        )

    def commit_create(
        self,
        request: FiscalPeriodCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_PERIOD")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        periods = self.list_periods()
        timestamp = normalize_timestamp()
        context = self._context("CREATE_PERIOD", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=preview["preview"]["period"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                "fiscal_year": request.fiscal_year.strip(),
                "period_number": request.period_number.strip(),
                "operation": "created",
            },
            timestamp=timestamp,
        )
        record = {
            **preview["preview"]["period"],
            "created_at": timestamp,
            "created_by": request.actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._write_periods([*periods, record])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"period": record},
        )

    def preview_update(self, period_id: str, request: FiscalPeriodUpdateRequest) -> dict[str, Any]:
        periods = self._read_periods_without_mutation()
        current = self._find_period(periods, period_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Fiscal period not found: {period_id}")
        record = {
            **current,
            "period_name": request.period_name.strip(),
            "start_date": request.start_date.strip(),
            "end_date": request.end_date.strip(),
            "is_adjustment_period": request.is_adjustment_period,
        }
        return self._preview(
            action="UPDATE_PERIOD",
            record=record,
            status_before=current["status"],
            request_summary={"period_id": period_id, **request.model_dump()},
            validation_errors=self._validate_update(record, periods, current),
        )

    def commit_update(
        self,
        period_id: str,
        request: FiscalPeriodUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_PERIOD")
        preview = self.preview_update(period_id, request)
        self._raise_for_invalid_preview(preview)

        periods = self.list_periods()
        current = self._find_period(periods, period_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Fiscal period not found: {period_id}")
        timestamp = normalize_timestamp()
        context = self._context("UPDATE_PERIOD", period_id)
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=preview["preview"]["period"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                "fiscal_year": current["fiscal_year"],
                "period_number": current["period_number"],
                "operation": "updated",
            },
            timestamp=timestamp,
        )
        updated = {
            **preview["preview"]["period"],
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_period(periods, period_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"period": updated},
        )

    def preview_status_change(
        self,
        period_id: str,
        request: FiscalPeriodStatusRequest,
    ) -> dict[str, Any]:
        periods = self._read_periods_without_mutation()
        current = self._find_period(periods, period_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Fiscal period not found: {period_id}")
        action = self._status_action(current["status"], request.status.strip(), request.reopen)
        record = {**current, "status": request.status.strip()}
        return self._preview(
            action=action,
            record=record,
            status_before=current["status"],
            request_summary={"period_id": period_id, **request.model_dump()},
            validation_errors=self._validate_status_change(current, record["status"], periods, request),
        )

    def commit_status_change(
        self,
        period_id: str,
        request: FiscalPeriodStatusRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action = self._status_action("", request.status.strip(), request.reopen)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_status_change(period_id, request)
        self._raise_for_invalid_preview(preview)

        periods = self.list_periods()
        current = self._find_period(periods, period_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Fiscal period not found: {period_id}")
        timestamp = normalize_timestamp()
        context = self._context(preview["action"], period_id)
        updated = {**preview["preview"]["period"]}
        if updated["status"] == "Closed":
            updated["closed_at"] = timestamp
            updated["closed_by"] = request.actor or DEFAULT_ACTOR
        if current["status"] == "Closed" and updated["status"] == "Open" and request.reopen:
            updated["reopened_at"] = timestamp
            updated["reopened_by"] = request.actor or DEFAULT_ACTOR
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=updated["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                "fiscal_year": current["fiscal_year"],
                "period_number": current["period_number"],
                "operation": "status_changed",
                "status_after": updated["status"],
            },
            timestamp=timestamp,
        )
        updated = {
            **updated,
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_period(periods, period_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"period": updated},
        )

    def _read_periods_without_mutation(self) -> list[dict[str, Any]]:
        if not self.periods_path.exists():
            return []
        return [self._from_csv(row) for row in read_erp_csv(self.periods_path)]

    def _write_periods(self, periods: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.periods_path,
            [self._to_csv(period) for period in periods],
            FISCAL_PERIOD_FIELDS,
        )

    def _replace_period(self, periods: list[dict[str, Any]], period_id: str, record: dict[str, Any]) -> None:
        next_periods = [record if period["period_id"] == period_id else period for period in periods]
        self._write_periods(next_periods)

    def _find_period(self, periods: list[dict[str, Any]], period_id: str) -> dict[str, Any] | None:
        return next((period for period in periods if period["period_id"] == period_id), None)

    def _new_record(self, request: FiscalPeriodCreateRequest) -> dict[str, Any]:
        fiscal_year = request.fiscal_year.strip()
        period_number = request.period_number.strip()
        return {
            "period_id": self._period_id(fiscal_year, period_number),
            "fiscal_year": fiscal_year,
            "period_number": period_number,
            "period_name": request.period_name.strip(),
            "start_date": request.start_date.strip(),
            "end_date": request.end_date.strip(),
            "status": request.status.strip() or "Future",
            "is_adjustment_period": request.is_adjustment_period,
            "closed_at": "",
            "closed_by": "",
            "reopened_at": "",
            "reopened_by": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }

    def _validate_create(
        self,
        record: dict[str, Any],
        periods: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_required_fields(record)
        errors.extend(self._validate_status(record["status"]))
        errors.extend(self._validate_date_range(record))
        if self._find_same_period(periods, record):
            errors.append(
                validation_error(
                    field="period_number",
                    code="duplicate",
                    message="Period number must be unique within fiscal year.",
                    value=record["period_number"],
                )
            )
        errors.extend(self._validate_overlaps(record, periods))
        errors.extend(self._validate_single_open_period(record, periods))
        return errors

    def _validate_update(
        self,
        record: dict[str, Any],
        periods: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = self._validate_required_fields(record)
        errors.extend(self._validate_date_range(record))
        errors.extend(self._validate_overlaps(record, periods, current_period_id=current["period_id"]))
        if current["status"] == "Closed":
            errors.append(
                validation_error(
                    field="status",
                    code="closed_period_locked",
                    message="Closed periods cannot be edited. Reopen the period before editing.",
                    value=current["status"],
                )
            )
        return errors

    def _validate_required_fields(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["fiscal_year", "period_number", "period_name", "start_date", "end_date"]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        return errors

    def _validate_date_range(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        start_date = self._parse_date(record.get("start_date", ""))
        end_date = self._parse_date(record.get("end_date", ""))
        if record.get("start_date") and start_date is None:
            errors.append(
                validation_error(
                    field="start_date",
                    code="invalid_date",
                    message="Start date must use YYYY-MM-DD.",
                    value=record.get("start_date"),
                )
            )
        if record.get("end_date") and end_date is None:
            errors.append(
                validation_error(
                    field="end_date",
                    code="invalid_date",
                    message="End date must use YYYY-MM-DD.",
                    value=record.get("end_date"),
                )
            )
        if start_date and end_date and start_date > end_date:
            errors.append(
                validation_error(
                    field="end_date",
                    code="invalid_range",
                    message="Start date must be before or equal to end date.",
                    value=record.get("end_date"),
                )
            )
        return errors

    def _validate_overlaps(
        self,
        record: dict[str, Any],
        periods: list[dict[str, Any]],
        current_period_id: str = "",
    ) -> list[dict[str, Any]]:
        start_date = self._parse_date(record.get("start_date", ""))
        end_date = self._parse_date(record.get("end_date", ""))
        if start_date is None or end_date is None:
            return []
        for period in periods:
            if period["period_id"] == current_period_id:
                continue
            if period["fiscal_year"] != record["fiscal_year"]:
                continue
            other_start = self._parse_date(period["start_date"])
            other_end = self._parse_date(period["end_date"])
            if other_start and other_end and start_date <= other_end and end_date >= other_start:
                return [
                    validation_error(
                        field="start_date",
                        code="date_overlap",
                        message="Fiscal period date ranges cannot overlap within the same fiscal year.",
                        value=f"{record['start_date']} to {record['end_date']}",
                    )
                ]
        return []

    def _validate_single_open_period(
        self,
        record: dict[str, Any],
        periods: list[dict[str, Any]],
        current_period_id: str = "",
    ) -> list[dict[str, Any]]:
        if record["status"] != "Open":
            return []
        for period in periods:
            if period["period_id"] == current_period_id:
                continue
            if period["fiscal_year"] == record["fiscal_year"] and period["status"] == "Open":
                return [
                    validation_error(
                        field="status",
                        code="single_open_period",
                        message="Only one fiscal period may be Open within a fiscal year.",
                        value=record["status"],
                    )
                ]
        return []

    def _validate_status(self, status: str) -> list[dict[str, Any]]:
        if status not in FISCAL_PERIOD_STATUSES:
            return [
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Future, Open, Soft Closed, or Closed.",
                    value=status,
                )
            ]
        return []

    def _validate_status_change(
        self,
        current: dict[str, Any],
        target_status: str,
        periods: list[dict[str, Any]],
        request: FiscalPeriodStatusRequest,
    ) -> list[dict[str, Any]]:
        errors = self._validate_status(target_status)
        current_status = current["status"]
        if errors or target_status == current_status:
            if target_status == current_status:
                errors.append(
                    validation_error(
                        field="status",
                        code="no_change",
                        message="Target status must differ from current status.",
                        value=target_status,
                    )
                )
            return errors
        if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message=f"Cannot transition fiscal period from {current_status} to {target_status}.",
                    value=target_status,
                )
            )
        if current_status == "Closed" and target_status == "Open" and not request.reopen:
            errors.append(
                validation_error(
                    field="reopen",
                    code="explicit_reopen_required",
                    message="Closed periods require an explicit reopen action before returning to Open.",
                    value=False,
                )
            )
        candidate = {**current, "status": target_status}
        errors.extend(self._validate_single_open_period(candidate, periods, current_period_id=current["period_id"]))
        return errors

    def _find_same_period(
        self,
        periods: list[dict[str, Any]],
        record: dict[str, Any],
    ) -> dict[str, Any] | None:
        return next(
            (
                period
                for period in periods
                if period["fiscal_year"] == record["fiscal_year"]
                and period["period_number"] == record["period_number"]
            ),
            None,
        )

    def _preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        return build_preview_response(
            context=self._context(action, record["period_id"]),
            request_summary=request_summary,
            preview_payload={
                "period": record,
                "status_before": status_before,
                "status_after": record["status"],
                "posting_allowed_after_commit": record["status"] == "Open",
            },
            impact_summary={
                "records_to_write": 1 if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="General Ledger",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="fiscal_period",
            record_id=record_id,
        )

    def _period_id(self, fiscal_year: str, period_number: str) -> str:
        year_part = "".join(ch if ch.isalnum() else "-" for ch in fiscal_year.upper()).strip("-")
        period_part = "".join(ch if ch.isalnum() else "-" for ch in period_number.upper()).strip("-")
        return f"FP-{year_part or 'YEAR'}-{period_part or 'PERIOD'}"

    def _status_action(self, current_status: str, target_status: str, reopen: bool) -> str:
        if reopen or (current_status == "Closed" and target_status == "Open"):
            return "REOPEN_PERIOD"
        return "CHANGE_PERIOD_STATUS"

    def _parse_date(self, value: Any) -> date | None:
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            return None

    def _period_sort_key(self, period: dict[str, Any]) -> tuple[str, int, str]:
        period_number = str(period.get("period_number", ""))
        try:
            number = int(period_number)
        except ValueError:
            number = 10_000
        return (str(period.get("fiscal_year", "")), number, period_number)

    def _from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = {field: row.get(field, "") for field in FISCAL_PERIOD_FIELDS}
        normalized["is_adjustment_period"] = (
            str(normalized["is_adjustment_period"]).strip().lower() == "true"
        )
        return normalized

    def _to_csv(self, period: dict[str, Any]) -> dict[str, str]:
        return {
            field: (
                "true"
                if period.get(field) is True
                else "false"
                if period.get(field) is False
                else str(period.get(field, ""))
            )
            for field in FISCAL_PERIOD_FIELDS
        }
