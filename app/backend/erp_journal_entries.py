"""General Ledger Journal Entries workflow service."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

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

JOURNAL_ENTRY_FIELDS = [
    "journal_id",
    "journal_number",
    "journal_date",
    "posting_date",
    "period_id",
    "source",
    "description",
    "status",
    "total_debit",
    "total_credit",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "posted_at",
    "posted_by",
    "voided_at",
    "voided_by",
    "source_workflow",
    "source_operation_id",
]

JOURNAL_ENTRY_LINE_FIELDS = [
    "journal_line_id",
    "journal_id",
    "line_number",
    "account_code",
    "department",
    "project",
    "debit",
    "credit",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

JOURNAL_STATUSES = {"Draft", "Pending Approval", "Approved", "Rejected", "Posted", "Voided"}
ALLOWED_STATUS_TRANSITIONS = {
    "Draft": {"Pending Approval", "Voided"},
    "Pending Approval": {"Approved", "Rejected"},
    "Approved": {"Posted"},
    "Rejected": {"Draft", "Voided"},
    "Posted": set(),
    "Voided": set(),
}
STATUS_ACTIONS = {
    "submit": ("SUBMIT_JOURNAL", "Pending Approval"),
    "approve": ("APPROVE_JOURNAL", "Approved"),
    "reject": ("REJECT_JOURNAL", "Rejected"),
    "post": ("POST_JOURNAL", "Posted"),
    "void": ("VOID_JOURNAL", "Voided"),
    "return-draft": ("RETURN_JOURNAL_TO_DRAFT", "Draft"),
}
DEFAULT_ACTOR = "erp.user@example.com"
SOURCE_WORKFLOW = "Journal Entries"
NUMBERING_SEQUENCE_CODE = "GL_JOURNAL_ENTRY"
ZERO = Decimal("0.00")


class JournalEntryLineRequest(BaseModel):
    account_code: str = ""
    department: str = ""
    project: str = ""
    debit: str | int | float = ""
    credit: str | int | float = ""
    memo: str = ""


class JournalEntryCreateRequest(BaseModel):
    journal_number: str = ""
    journal_date: str = ""
    posting_date: str = ""
    period_id: str = ""
    source: str = "Manual"
    description: str = ""
    lines: list[JournalEntryLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class JournalEntryUpdateRequest(BaseModel):
    journal_date: str = ""
    posting_date: str = ""
    period_id: str = ""
    source: str = "Manual"
    description: str = ""
    lines: list[JournalEntryLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class JournalEntryActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    reason: str = ""


class JournalEntriesService:
    def __init__(
        self,
        *,
        entries_path: Path = ERP_DATA_ROOT / "journal_entries.csv",
        lines_path: Path = ERP_DATA_ROOT / "journal_entry_lines.csv",
        accounts_service: ChartOfAccountsService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.entries_path = entries_path
        self.lines_path = lines_path
        self.accounts_service = accounts_service or ChartOfAccountsService()
        self.fiscal_periods_service = fiscal_periods_service or FiscalPeriodsService()
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=entries_path.parent,
            accounts_path=self.accounts_service.accounts_path,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_journal_files(self) -> None:
        if not self.entries_path.exists():
            write_erp_csv(self.entries_path, [], JOURNAL_ENTRY_FIELDS)
        if not self.lines_path.exists():
            write_erp_csv(self.lines_path, [], JOURNAL_ENTRY_LINE_FIELDS)

    def list_journals(self) -> list[dict[str, Any]]:
        self.ensure_journal_files()
        lines_by_journal = self._lines_by_journal(self._read_lines_without_mutation())
        journals = []
        for journal in self._read_journals_without_mutation():
            journal_lines = lines_by_journal.get(journal["journal_id"], [])
            journals.append({**journal, "line_count": len(journal_lines)})
        return sorted(journals, key=lambda item: (item["journal_date"], item["journal_number"]))

    def get_journal(self, journal_id: str) -> dict[str, Any]:
        self.ensure_journal_files()
        journal = self._find_journal(self._read_journals_without_mutation(), journal_id)
        if not journal:
            raise HTTPException(status_code=404, detail=f"Journal entry not found: {journal_id}")
        lines = self._lines_for_journal(self._read_lines_without_mutation(), journal_id)
        return {**journal, "lines": lines}

    def preview_create(self, request: JournalEntryCreateRequest) -> dict[str, Any]:
        journals = self._read_journals_without_mutation()
        record, lines = self._new_journal(request)
        return self._preview(
            action="CREATE_JOURNAL",
            record=record,
            lines=lines,
            request_summary=request.model_dump(),
            validation_errors=self._validate_create(record, lines, journals),
        )

    def commit_create(
        self,
        request: JournalEntryCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_JOURNAL")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context("CREATE_JOURNAL", preview["record_id"])
        result_summary = {
            "journal_number": preview["preview"]["journal"]["journal_number"],
            "operation": "created",
            "line_count": len(preview["preview"]["lines"]),
        }
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=preview["preview"]["journal"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        record = self._stamp_journal(
            preview["preview"]["journal"],
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        lines = [
            self._stamp_line(
                line,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for line in preview["preview"]["lines"]
        ]
        self._write_journals([*self._read_journals_without_mutation(), record])
        self._write_lines([*self._read_lines_without_mutation(), *lines])
        numbering = self._consume_numbering_sequence(preview, actor, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"journal": record, "lines": lines, "numbering_sequence": numbering},
        )

    def preview_update(self, journal_id: str, request: JournalEntryUpdateRequest) -> dict[str, Any]:
        journals = self._read_journals_without_mutation()
        current = self._find_journal(journals, journal_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Journal entry not found: {journal_id}")
        record, lines = self._updated_journal(current, request)
        return self._preview(
            action="UPDATE_JOURNAL",
            record=record,
            lines=lines,
            status_before=current["status"],
            request_summary={"journal_id": journal_id, **request.model_dump()},
            validation_errors=self._validate_update(record, lines, journals, current),
        )

    def commit_update(
        self,
        journal_id: str,
        request: JournalEntryUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_JOURNAL")
        preview = self.preview_update(journal_id, request)
        self._raise_for_invalid_preview(preview)

        journals = self._read_journals_without_mutation()
        current = self._find_journal(journals, journal_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Journal entry not found: {journal_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context("UPDATE_JOURNAL", journal_id)
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=preview["preview"]["journal"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                "journal_number": current["journal_number"],
                "operation": "updated",
                "line_count": len(preview["preview"]["lines"]),
            },
            timestamp=timestamp,
        )
        updated = self._stamp_journal(
            {
                **preview["preview"]["journal"],
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        updated_lines = [
            self._stamp_line(
                line,
                timestamp=timestamp,
                actor=actor,
                operation_id=audit_event["operation_id"],
                created=True,
            )
            for line in preview["preview"]["lines"]
        ]
        self._replace_journal(journals, journal_id, updated)
        self._replace_lines_for_journal(self._read_lines_without_mutation(), journal_id, updated_lines)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"journal": updated, "lines": updated_lines},
        )

    def preview_action(
        self,
        journal_id: str,
        action_key: str,
        request: JournalEntryActionRequest,
    ) -> dict[str, Any]:
        action, target_status = self._resolve_action(action_key)
        journals = self._read_journals_without_mutation()
        current = self._find_journal(journals, journal_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Journal entry not found: {journal_id}")
        lines = self._lines_for_journal(self._read_lines_without_mutation(), journal_id)
        record = {**current, "status": target_status}
        return self._preview(
            action=action,
            record=record,
            lines=lines,
            status_before=current["status"],
            request_summary={"journal_id": journal_id, "action": action_key, **request.model_dump()},
            validation_errors=self._validate_action(current, record, lines),
        )

    def commit_action(
        self,
        journal_id: str,
        action_key: str,
        request: JournalEntryActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action, _target_status = self._resolve_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_action(journal_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        journals = self._read_journals_without_mutation()
        current = self._find_journal(journals, journal_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Journal entry not found: {journal_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        context = self._context(action, journal_id)
        updated = self._stamp_journal(
            self._stamp_action_fields(preview["preview"]["journal"], action_key, timestamp, actor),
            timestamp=timestamp,
            actor=actor,
            operation_id="",
        )
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=updated["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                "journal_number": current["journal_number"],
                "operation": action_key,
                "status_after": updated["status"],
            },
            timestamp=timestamp,
        )
        updated["source_operation_id"] = audit_event["operation_id"]
        self._replace_journal(journals, journal_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"journal": updated},
        )

    def _read_journals_without_mutation(self) -> list[dict[str, Any]]:
        if not self.entries_path.exists():
            return []
        return [self._from_journal_csv(row) for row in read_erp_csv(self.entries_path)]

    def _read_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.lines_path.exists():
            return []
        return [self._from_line_csv(row) for row in read_erp_csv(self.lines_path)]

    def _write_journals(self, journals: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.entries_path,
            [self._to_journal_csv(journal) for journal in journals],
            JOURNAL_ENTRY_FIELDS,
        )

    def _write_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.lines_path,
            [self._to_line_csv(line) for line in lines],
            JOURNAL_ENTRY_LINE_FIELDS,
        )

    def _replace_journal(
        self,
        journals: list[dict[str, Any]],
        journal_id: str,
        record: dict[str, Any],
    ) -> None:
        self._write_journals(
            [record if journal["journal_id"] == journal_id else journal for journal in journals]
        )

    def _replace_lines_for_journal(
        self,
        lines: list[dict[str, Any]],
        journal_id: str,
        records: list[dict[str, Any]],
    ) -> None:
        self._write_lines([line for line in lines if line["journal_id"] != journal_id] + records)

    def _new_journal(
        self,
        request: JournalEntryCreateRequest,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.journal_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="General Ledger",
            document_type="Journal Entry",
        )
        journal_number = numbering["document_number"]
        journal_id = self._journal_id(journal_number)
        lines = self._build_lines(journal_id, request.lines)
        total_debit, total_credit = self._line_totals(lines)
        record = self._blank_journal(
            journal_id=journal_id,
            journal_number=journal_number,
            journal_date=request.journal_date.strip(),
            posting_date=request.posting_date.strip(),
            period_id=request.period_id.strip(),
            source=request.source.strip() or "Manual",
            description=request.description.strip(),
            status="Draft",
            total_debit=self._format_money(total_debit),
            total_credit=self._format_money(total_credit),
        )
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        return record, lines

    def _updated_journal(
        self,
        current: dict[str, Any],
        request: JournalEntryUpdateRequest,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        lines = self._build_lines(current["journal_id"], request.lines)
        total_debit, total_credit = self._line_totals(lines)
        record = {
            **current,
            "journal_date": request.journal_date.strip(),
            "posting_date": request.posting_date.strip(),
            "period_id": request.period_id.strip(),
            "source": request.source.strip() or "Manual",
            "description": request.description.strip(),
            "total_debit": self._format_money(total_debit),
            "total_credit": self._format_money(total_credit),
        }
        return record, lines

    def _blank_journal(
        self,
        *,
        journal_id: str,
        journal_number: str,
        journal_date: str,
        posting_date: str,
        period_id: str,
        source: str,
        description: str,
        status: str,
        total_debit: str,
        total_credit: str,
    ) -> dict[str, Any]:
        return {
            "journal_id": journal_id,
            "journal_number": journal_number,
            "journal_date": journal_date,
            "posting_date": posting_date,
            "period_id": period_id,
            "source": source,
            "description": description,
            "status": status,
            "total_debit": total_debit,
            "total_credit": total_credit,
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "posted_at": "",
            "posted_by": "",
            "voided_at": "",
            "voided_by": "",
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }

    def _build_lines(
        self,
        journal_id: str,
        line_requests: list[JournalEntryLineRequest],
    ) -> list[dict[str, Any]]:
        lines = []
        for index, request in enumerate(line_requests, start=1):
            debit = self._money_or_zero(request.debit)
            credit = self._money_or_zero(request.credit)
            lines.append(
                {
                    "journal_line_id": self._line_id(journal_id, index),
                    "journal_id": journal_id,
                    "line_number": str(index),
                    "account_code": request.account_code.strip(),
                    "department": request.department.strip(),
                    "project": request.project.strip(),
                    "debit": self._format_money(debit),
                    "credit": self._format_money(credit),
                    "memo": request.memo.strip(),
                    "created_at": "",
                    "created_by": "",
                    "updated_at": "",
                    "updated_by": "",
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                }
            )
        return lines

    def _validate_create(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        journals: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_journal(record, lines)
        if record["journal_number"] and self._find_by_number(journals, record["journal_number"]):
            errors.append(
                validation_error(
                    field="journal_number",
                    code="duplicate",
                    message="Journal number must be unique.",
                    value=record["journal_number"],
                )
            )
        return errors

    def _validate_update(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        journals: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = self._validate_journal(record, lines)
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="journal_not_editable",
                    message="Only Draft journal entries may be edited.",
                    value=current["status"],
                )
            )
        duplicate = self._find_by_number(journals, record["journal_number"])
        if duplicate and duplicate["journal_id"] != current["journal_id"]:
            errors.append(
                validation_error(
                    field="journal_number",
                    code="duplicate",
                    message="Journal number must be unique.",
                    value=record["journal_number"],
                )
            )
        return errors

    def _validate_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        target_status = record["status"]
        errors = self._validate_status(target_status)
        current_status = current["status"]
        if target_status == current_status:
            errors.append(
                validation_error(
                    field="status",
                    code="no_change",
                    message="Target status must differ from current status.",
                    value=target_status,
                )
            )
        if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message=f"Cannot transition journal from {current_status} to {target_status}.",
                    value=target_status,
                )
            )
        if current_status in {"Posted", "Voided"}:
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_journal",
                    message="Posted and Voided journal entries are immutable.",
                    value=current_status,
                )
            )
        if target_status == "Posted":
            errors.extend(self._validate_posting_snapshot(record, lines))
        return errors

    def _validate_journal(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        for field in ["journal_number", "journal_date", "posting_date", "period_id", "description"]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        errors.extend(self._validate_status(record["status"]))
        errors.extend(self._validate_dates(record))
        errors.extend(self._validate_lines(lines))
        errors.extend(self._validate_posting_period(record))
        return errors

    def _validate_posting_snapshot(
        self,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        errors.extend(self._validate_lines(lines))
        errors.extend(self._validate_posting_period(record))
        return errors

    def _validate_status(self, status: str) -> list[dict[str, Any]]:
        if status not in JOURNAL_STATUSES:
            return [
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Pending Approval, Approved, Rejected, Posted, or Voided.",
                    value=status,
                )
            ]
        return []

    def _validate_dates(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["journal_date", "posting_date"]:
            value = str(record.get(field, "")).strip()
            if value and not self._is_iso_date(value):
                errors.append(
                    validation_error(
                        field=field,
                        code="invalid_date",
                        message=f"{field.replace('_', ' ').title()} must use YYYY-MM-DD.",
                        value=value,
                    )
                )
        return errors

    def _validate_lines(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        errors = []
        if len(lines) < 2:
            errors.append(
                validation_error(
                    field="lines",
                    code="minimum_lines",
                    message="At least two journal lines are required.",
                    value=len(lines),
                )
            )
        accounts = {
            str(account.get("account_code", "")).lower(): account
            for account in self.accounts_service.list_accounts()
        }
        for line in lines:
            line_number = line["line_number"]
            field_prefix = f"lines[{line_number}]"
            account_code = str(line.get("account_code", "")).strip()
            debit = self._parse_money(line.get("debit", ""))
            credit = self._parse_money(line.get("credit", ""))
            if not account_code:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.account_code",
                        code="required",
                        message="Account code is required on each journal line.",
                    )
                )
            else:
                errors.extend(self._validate_line_account(field_prefix, account_code, accounts))
            if debit is None:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.debit",
                        code="invalid_amount",
                        message="Debit must be a valid numeric amount.",
                        value=line.get("debit", ""),
                    )
                )
                debit = ZERO
            if credit is None:
                errors.append(
                    validation_error(
                        field=f"{field_prefix}.credit",
                        code="invalid_amount",
                        message="Credit must be a valid numeric amount.",
                        value=line.get("credit", ""),
                    )
                )
                credit = ZERO
            if debit < ZERO or credit < ZERO:
                errors.append(
                    validation_error(
                        field=field_prefix,
                        code="negative_amount",
                        message="Journal line debit and credit amounts cannot be negative.",
                    )
                )
            if debit > ZERO and credit > ZERO:
                errors.append(
                    validation_error(
                        field=field_prefix,
                        code="debit_credit_mutually_exclusive",
                        message="A journal line may have debit or credit, but not both.",
                    )
                )
            if debit == ZERO and credit == ZERO:
                errors.append(
                    validation_error(
                        field=field_prefix,
                        code="zero_line",
                        message="Each journal line must have a non-zero debit or credit amount.",
                    )
                )
        total_debit, total_credit = self._line_totals(lines)
        if total_debit != total_credit:
            errors.append(
                validation_error(
                    field="total_debit",
                    code="unbalanced",
                    message="Journal total debit must equal total credit.",
                    value=f"{self._format_money(total_debit)} / {self._format_money(total_credit)}",
                )
            )
        if total_debit <= ZERO or total_credit <= ZERO:
            errors.append(
                validation_error(
                    field="total_debit",
                    code="zero_total",
                    message="Journal totals must be greater than zero.",
                    value=f"{self._format_money(total_debit)} / {self._format_money(total_credit)}",
                )
            )
        return errors

    def _validate_line_account(
        self,
        field_prefix: str,
        account_code: str,
        accounts: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        account = accounts.get(account_code.lower())
        if not account:
            return [
                validation_error(
                    field=f"{field_prefix}.account_code",
                    code="not_found",
                    message="Journal line account code must exist in Chart of Accounts.",
                    value=account_code,
                )
            ]
        errors = []
        if account["status"] != "Active":
            errors.append(
                validation_error(
                    field=f"{field_prefix}.account_code",
                    code="account_not_active",
                    message="Journal line account must be Active.",
                    value=account_code,
                )
            )
        if account["status"] in {"Blocked", "Retired"}:
            errors.append(
                validation_error(
                    field=f"{field_prefix}.account_code",
                    code="blocked_or_retired_account",
                    message="Blocked and Retired accounts cannot be used on journal lines.",
                    value=account_code,
                )
            )
        if not account.get("is_posting_account"):
            errors.append(
                validation_error(
                    field=f"{field_prefix}.account_code",
                    code="non_posting_account",
                    message="Journal line account must be a posting account.",
                    value=account_code,
                )
            )
        return errors

    def _validate_posting_period(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        posting_date = str(record.get("posting_date", "")).strip()
        period_id = str(record.get("period_id", "")).strip()
        if not posting_date or not period_id or not self._is_iso_date(posting_date):
            return []
        open_period = self.fiscal_periods_service.get_open_posting_period(posting_date)
        if not open_period or open_period["period_id"] != period_id:
            return [
                validation_error(
                    field="period_id",
                    code="posting_period_not_open",
                    message="Posting period must be Open for the supplied posting date.",
                    value=period_id,
                )
            ]
        return []

    def _preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        lines: list[dict[str, Any]],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        total_debit, total_credit = self._line_totals(lines)
        return build_preview_response(
            context=self._context(action, record["journal_id"]),
            request_summary=request_summary,
            preview_payload={
                "journal": record,
                "lines": lines,
                "status_before": status_before,
                "status_after": record["status"],
                "balanced_after_commit": total_debit == total_credit and total_debit > ZERO,
                "numbering_sequence": record.get("_numbering_sequence", {}),
            },
            impact_summary={
                "records_to_write": 1 + len(lines) if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def _consume_numbering_sequence(self, preview: dict[str, Any], actor: str, operation_id: str) -> dict[str, Any]:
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

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _resolve_action(self, action_key: str) -> tuple[str, str]:
        action = STATUS_ACTIONS.get(action_key)
        if not action:
            raise HTTPException(status_code=404, detail=f"Unsupported journal action: {action_key}")
        return action

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="General Ledger",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="journal_entry",
            record_id=record_id,
        )

    def _stamp_journal(
        self,
        record: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        next_record = {
            **record,
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            next_record["created_at"] = timestamp
            next_record["created_by"] = actor
        return next_record

    def _stamp_line(
        self,
        line: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        next_line = {
            **line,
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            next_line["created_at"] = timestamp
            next_line["created_by"] = actor
        return next_line

    def _stamp_action_fields(
        self,
        record: dict[str, Any],
        action_key: str,
        timestamp: str,
        actor: str,
    ) -> dict[str, Any]:
        fields_by_action = {
            "submit": ("submitted_at", "submitted_by"),
            "approve": ("approved_at", "approved_by"),
            "reject": ("rejected_at", "rejected_by"),
            "post": ("posted_at", "posted_by"),
            "void": ("voided_at", "voided_by"),
        }
        stamped = {**record}
        timestamp_field, actor_field = fields_by_action.get(action_key, ("updated_at", "updated_by"))
        stamped[timestamp_field] = timestamp
        stamped[actor_field] = actor
        return stamped

    def _find_journal(
        self,
        journals: list[dict[str, Any]],
        journal_id: str,
    ) -> dict[str, Any] | None:
        return next((journal for journal in journals if journal["journal_id"] == journal_id), None)

    def _find_by_number(
        self,
        journals: list[dict[str, Any]],
        journal_number: str,
    ) -> dict[str, Any] | None:
        normalized = journal_number.strip().lower()
        return next(
            (journal for journal in journals if journal["journal_number"].lower() == normalized),
            None,
        )

    def _lines_by_journal(self, lines: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for line in lines:
            grouped.setdefault(line["journal_id"], []).append(line)
        return {journal_id: self._sort_lines(items) for journal_id, items in grouped.items()}

    def _lines_for_journal(
        self,
        lines: list[dict[str, Any]],
        journal_id: str,
    ) -> list[dict[str, Any]]:
        return self._sort_lines([line for line in lines if line["journal_id"] == journal_id])

    def _sort_lines(self, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return sorted(lines, key=lambda line: int(str(line.get("line_number") or "0")))

    def _line_totals(self, lines: list[dict[str, Any]]) -> tuple[Decimal, Decimal]:
        total_debit = ZERO
        total_credit = ZERO
        for line in lines:
            total_debit += self._parse_money(line.get("debit", "")) or ZERO
            total_credit += self._parse_money(line.get("credit", "")) or ZERO
        return total_debit.quantize(ZERO), total_credit.quantize(ZERO)

    def _money_or_zero(self, value: Any) -> Decimal:
        parsed = self._parse_money(value)
        return parsed if parsed is not None else ZERO

    def _parse_money(self, value: Any) -> Decimal | None:
        try:
            return Decimal(str(value or "0")).quantize(ZERO)
        except (InvalidOperation, ValueError):
            return None

    def _format_money(self, value: Decimal) -> str:
        return f"{value.quantize(ZERO):.2f}"

    def _is_iso_date(self, value: str) -> bool:
        try:
            date.fromisoformat(value)
        except ValueError:
            return False
        return True

    def _journal_id(self, journal_number: str) -> str:
        safe_part = "".join(ch if ch.isalnum() else "-" for ch in journal_number.upper()).strip("-")
        return f"JE-{safe_part or 'JOURNAL'}"

    def _line_id(self, journal_id: str, line_number: int) -> str:
        return f"{journal_id}-L{line_number:03d}"

    def _from_journal_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in JOURNAL_ENTRY_FIELDS}

    def _from_line_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in JOURNAL_ENTRY_LINE_FIELDS}

    def _to_journal_csv(self, journal: dict[str, Any]) -> dict[str, str]:
        return {field: str(journal.get(field, "")) for field in JOURNAL_ENTRY_FIELDS}

    def _to_line_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in JOURNAL_ENTRY_LINE_FIELDS}
