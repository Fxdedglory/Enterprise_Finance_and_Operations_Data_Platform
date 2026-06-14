"""Cash Management bank statement and reconciliation services."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.backend.erp_cash_management import CashManagementService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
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

BANK_STATEMENT_FIELDS = [
    "bank_statement_id",
    "statement_number",
    "bank_account_id",
    "bank_account_code",
    "statement_start_date",
    "statement_end_date",
    "opening_balance",
    "closing_balance",
    "currency",
    "status",
    "line_count",
    "total_debits",
    "total_credits",
    "source_type",
    "notes",
    "submitted_at",
    "submitted_by",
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

BANK_STATEMENT_LINE_FIELDS = [
    "bank_statement_line_id",
    "bank_statement_id",
    "line_number",
    "transaction_date",
    "description",
    "reference_number",
    "direction",
    "amount",
    "currency",
    "running_balance",
    "matched_status",
    "matched_cash_ledger_entry_id",
    "match_id",
    "memo",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

BANK_RECONCILIATION_FIELDS = [
    "bank_reconciliation_id",
    "reconciliation_number",
    "bank_account_id",
    "bank_account_code",
    "bank_statement_id",
    "statement_number",
    "reconciliation_date",
    "status",
    "approval_status",
    "book_balance",
    "statement_balance",
    "matched_book_amount",
    "matched_statement_amount",
    "unreconciled_book_amount",
    "unreconciled_statement_amount",
    "reconciliation_difference",
    "is_reconciled",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "rejection_reason",
    "posted_at",
    "posted_by",
    "reopened_at",
    "reopened_by",
    "reopen_reason",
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

BANK_RECONCILIATION_MATCH_FIELDS = [
    "bank_reconciliation_match_id",
    "bank_reconciliation_id",
    "bank_statement_line_id",
    "cash_ledger_entry_id",
    "match_type",
    "match_status",
    "statement_amount",
    "ledger_amount",
    "difference_amount",
    "match_confidence",
    "matched_at",
    "matched_by",
    "memo",
    "created_at",
    "created_by",
    "source_workflow",
    "source_operation_id",
]

BANK_STATEMENT_STATUSES = {"Draft", "Submitted", "Voided"}
BANK_RECONCILIATION_STATUSES = {
    "Draft",
    "Matching",
    "Pending Approval",
    "Approved",
    "Posted",
    "Rejected",
    "Reopened",
    "Voided",
}
BANK_RECONCILIATION_APPROVAL_STATUSES = {
    "Draft",
    "Pending Approval",
    "Approved",
    "Rejected",
    "Posted",
    "Reopened",
    "Voided",
}
STATEMENT_MATCHED_STATUSES = {"Unmatched", "Matched", "Exception"}
MATCH_TYPES = {"Exact", "Manual", "Reference Match", "Amount Match", "Date Amount Match"}
MATCH_STATUSES = {"Matched", "Reopened", "Voided"}
DIRECTIONS = {"Inflow", "Outflow"}
ZERO_MONEY = Decimal("0.00")
DEFAULT_ACTOR = "cash.reconciliation@example.com"
BANK_STATEMENTS_WORKFLOW = "Bank Statements"
BANK_RECONCILIATION_WORKFLOW = "Bank Reconciliation"
BANK_STATEMENT_SEQUENCE_CODE = "BANK_STATEMENT"
BANK_RECONCILIATION_SEQUENCE_CODE = "BANK_RECONCILIATION"


class BankStatementLineRequest(BaseModel):
    line_number: str = ""
    transaction_date: str = ""
    description: str = ""
    reference_number: str = ""
    direction: str = "Inflow"
    amount: str = "0.00"
    currency: str = "USD"
    running_balance: str = "0.00"
    memo: str = ""


class BankStatementCreateRequest(BaseModel):
    statement_number: str = ""
    bank_account_id: str = ""
    bank_account_code: str = ""
    statement_start_date: str = ""
    statement_end_date: str = ""
    opening_balance: str = "0.00"
    closing_balance: str = "0.00"
    currency: str = "USD"
    source_type: str = "Manual"
    notes: str = ""
    lines: list[BankStatementLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class BankStatementUpdateRequest(BaseModel):
    statement_start_date: str = ""
    statement_end_date: str = ""
    opening_balance: str = "0.00"
    closing_balance: str = "0.00"
    currency: str = "USD"
    source_type: str = "Manual"
    notes: str = ""
    lines: list[BankStatementLineRequest] = Field(default_factory=list)
    actor: str = DEFAULT_ACTOR


class BankStatementActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    void_reason: str = ""


class BankReconciliationCreateRequest(BaseModel):
    reconciliation_number: str = ""
    bank_account_id: str = ""
    bank_account_code: str = ""
    bank_statement_id: str = ""
    reconciliation_date: str = ""
    actor: str = DEFAULT_ACTOR


class BankReconciliationUpdateRequest(BaseModel):
    reconciliation_date: str = ""
    actor: str = DEFAULT_ACTOR


class BankReconciliationManualMatchRequest(BaseModel):
    bank_statement_line_id: str = ""
    cash_ledger_entry_id: str = ""
    match_type: str = "Manual"
    memo: str = ""


class BankReconciliationMatchRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    matches: list[BankReconciliationManualMatchRequest] = Field(default_factory=list)
    use_suggestions: bool = False


class BankReconciliationActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    rejection_reason: str = ""
    reopen_reason: str = ""
    void_reason: str = ""


class BankReconciliationStatusFilters(BaseModel):
    as_of_date: str = ""
    bank_account_id: str = ""
    bank_account_code: str = ""
    currency: str = ""
    status: str = ""
    include_zero_activity: bool = False


class BankReconciliationService:
    def __init__(
        self,
        *,
        statements_path: Path = ERP_DATA_ROOT / "bank_statements.csv",
        statement_lines_path: Path = ERP_DATA_ROOT / "bank_statement_lines.csv",
        reconciliations_path: Path = ERP_DATA_ROOT / "bank_reconciliations.csv",
        matches_path: Path = ERP_DATA_ROOT / "bank_reconciliation_matches.csv",
        cash_management_service: CashManagementService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.statements_path = statements_path
        self.statement_lines_path = statement_lines_path
        self.reconciliations_path = reconciliations_path
        self.matches_path = matches_path
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=statements_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.cash_management_service = cash_management_service or CashManagementService(
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_reconciliation_files(self) -> None:
        if not self.statements_path.exists():
            write_erp_csv(self.statements_path, [], BANK_STATEMENT_FIELDS)
        if not self.statement_lines_path.exists():
            write_erp_csv(self.statement_lines_path, [], BANK_STATEMENT_LINE_FIELDS)
        if not self.reconciliations_path.exists():
            write_erp_csv(self.reconciliations_path, [], BANK_RECONCILIATION_FIELDS)
        if not self.matches_path.exists():
            write_erp_csv(self.matches_path, [], BANK_RECONCILIATION_MATCH_FIELDS)

    def list_bank_statements(self) -> list[dict[str, Any]]:
        self.ensure_reconciliation_files()
        return sorted(
            self._read_statements_without_mutation(),
            key=lambda statement: (statement["statement_end_date"], statement["statement_number"]),
            reverse=True,
        )

    def get_bank_statement(self, bank_statement_id: str) -> dict[str, Any]:
        statement = self._require_statement(bank_statement_id)
        return {
            **statement,
            "lines": self._statement_lines_for(statement["bank_statement_id"]),
        }

    def list_bank_reconciliations(self) -> list[dict[str, Any]]:
        self.ensure_reconciliation_files()
        return sorted(
            self._read_reconciliations_without_mutation(),
            key=lambda reconciliation: (
                reconciliation["reconciliation_date"],
                reconciliation["reconciliation_number"],
            ),
            reverse=True,
        )

    def get_bank_reconciliation(self, bank_reconciliation_id: str) -> dict[str, Any]:
        reconciliation = self._require_reconciliation(bank_reconciliation_id)
        return self.bank_reconciliation_evidence(reconciliation["bank_reconciliation_id"])

    def unreconciled_bank_statement_lines(self, bank_account_id: str = "") -> list[dict[str, Any]]:
        lookup = bank_account_id.strip().lower()
        statements = {
            statement["bank_statement_id"]: statement
            for statement in self._read_statements_without_mutation()
            if statement["status"] == "Submitted"
        }
        lines = []
        for line in self._read_statement_lines_without_mutation():
            statement = statements.get(line["bank_statement_id"])
            if not statement or line["matched_status"] == "Matched":
                continue
            if lookup and statement["bank_account_id"].lower() != lookup and statement["bank_account_code"].lower() != lookup:
                continue
            lines.append({**line, "statement_number": statement["statement_number"], "bank_account_code": statement["bank_account_code"]})
        return sorted(lines, key=lambda item: (item["transaction_date"], item["line_number"]), reverse=True)

    def reconciled_cash_ledger_entries(self, bank_account_id: str = "") -> list[dict[str, Any]]:
        lookup = bank_account_id.strip().lower()
        entries = []
        for entry in self.cash_management_service.list_cash_ledger_entries():
            if entry["status"] != "Posted" or entry["reconciled_status"] != "Reconciled":
                continue
            if lookup and entry["bank_account_id"].lower() != lookup and entry["bank_account_code"].lower() != lookup:
                continue
            entries.append(entry)
        return entries

    def bank_reconciliation_evidence(self, bank_reconciliation_id: str) -> dict[str, Any]:
        reconciliation = self._require_reconciliation(bank_reconciliation_id)
        statement = self._find_statement(
            self._read_statements_without_mutation(),
            reconciliation["bank_statement_id"],
        )
        statement_lines = self._statement_lines_for(reconciliation["bank_statement_id"])
        matches = self._matches_for_reconciliation(reconciliation["bank_reconciliation_id"])
        ledger_lookup = {
            entry["cash_ledger_entry_id"]: entry
            for entry in self.cash_management_service.list_cash_ledger_entries()
        }
        return {
            "bank_reconciliation": reconciliation,
            "bank_statement": statement or {},
            "statement_lines": statement_lines,
            "matches": matches,
            "matched_cash_ledger_entries": [
                ledger_lookup[match["cash_ledger_entry_id"]]
                for match in matches
                if match["match_status"] == "Matched" and match["cash_ledger_entry_id"] in ledger_lookup
            ],
        }

    def bank_reconciliation_status(
        self,
        filters: BankReconciliationStatusFilters | None = None,
    ) -> dict[str, Any]:
        self.ensure_reconciliation_files()
        filters = filters or BankReconciliationStatusFilters()
        accounts = self.cash_management_service.list_bank_accounts()
        statements = self._read_statements_without_mutation()
        statement_lines = self._read_statement_lines_without_mutation()
        reconciliations = self._read_reconciliations_without_mutation()
        rows = []
        for account in accounts:
            if account["status"] != "Active":
                continue
            if not self._matches_status_filters(account, filters):
                continue
            row = self._status_row(account, statements, statement_lines, reconciliations, filters)
            if filters.status and row["last_reconciliation_status"].lower() != filters.status.lower():
                continue
            if (
                not filters.include_zero_activity
                and row["book_balance"] == "0.00"
                and row["statement_balance"] == "0.00"
                and row["unreconciled_ledger_count"] == 0
                and row["unmatched_statement_line_count"] == 0
            ):
                continue
            rows.append(row)
        return {
            "status": "ok",
            "generated_at": normalize_timestamp(),
            "as_of_date": filters.as_of_date,
            "account_count": len(rows),
            "reconciled_account_count": sum(1 for row in rows if row["is_reconciled"]),
            "unreconciled_account_count": sum(1 for row in rows if not row["is_reconciled"]),
            "total_book_balance": self._sum_rows(rows, "book_balance"),
            "total_statement_balance": self._sum_rows(rows, "statement_balance"),
            "total_reconciliation_difference": self._sum_rows(rows, "reconciliation_difference"),
            "filters_applied": self._filters_payload(filters),
            "report_basis": "Read-only status over Active bank accounts, Submitted statements, Posted cash ledger entries, and committed reconciliation matches.",
            "rows": rows,
        }

    def cash_close_readiness_enhancement(self, as_of_date: str = "") -> dict[str, Any]:
        base = self.cash_management_service.cash_close_readiness(as_of_date=as_of_date)
        unmatched_lines = self.unreconciled_bank_statement_lines()
        pending_reconciliations = [
            row
            for row in self._read_reconciliations_without_mutation()
            if row["status"] in {"Draft", "Matching", "Pending Approval", "Approved", "Reopened"}
        ]
        warnings = [*base["warnings"]]
        if unmatched_lines:
            warnings.append(
                {
                    "check": "unmatched_bank_statement_lines",
                    "count": len(unmatched_lines),
                    "message": "Submitted bank statement lines remain unmatched.",
                }
            )
        if pending_reconciliations:
            warnings.append(
                {
                    "check": "pending_bank_reconciliations",
                    "count": len(pending_reconciliations),
                    "message": "Bank reconciliations are not posted.",
                }
            )
        return {
            **base,
            "status": "Blocked" if base["blockers"] else "Warnings" if warnings else "Ready",
            "unmatched_bank_statement_line_count": len(unmatched_lines),
            "pending_bank_reconciliation_count": len(pending_reconciliations),
            "warnings": warnings,
        }

    def preview_create_bank_statement(self, request: BankStatementCreateRequest) -> dict[str, Any]:
        statements = self._read_statements_without_mutation()
        accounts = self.cash_management_service.list_bank_accounts()
        statement, lines = self._new_statement(request, accounts)
        return self._statement_preview(
            action="CREATE_BANK_STATEMENT",
            statement=statement,
            lines=lines,
            request_summary=request.model_dump(),
            validation_errors=self._validate_statement_create(statement, lines, statements, accounts),
        )

    def commit_create_bank_statement(
        self,
        request: BankStatementCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_BANK_STATEMENT")
        preview = self.preview_create_bank_statement(request)
        self._raise_for_invalid_preview(preview)
        timestamp = normalize_timestamp()
        statement = preview["preview"]["bank_statement"]
        context = self._statement_context("CREATE_BANK_STATEMENT", statement["bank_statement_id"])
        audit_event = self._audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=statement["status"],
            confirm_generation=confirmed,
            preview=preview,
            result_summary=self._statement_result_summary(statement, matched_count=0, unmatched_count=len(preview["preview"]["bank_statement_lines"])),
            timestamp=timestamp,
        )
        record = self._with_commit_metadata(statement, timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
        line_records = [
            self._with_commit_metadata(line, timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
            for line in preview["preview"]["bank_statement_lines"]
        ]
        self._write_statements([*self._read_statements_without_mutation(), record])
        self._write_statement_lines([*self._read_statement_lines_without_mutation(), *line_records])
        numbering = self._consume_numbering_sequence(
            preview,
            actor=request.actor or DEFAULT_ACTOR,
            operation_id=audit_event["operation_id"],
            default_sequence_code=BANK_STATEMENT_SEQUENCE_CODE,
            source_workflow=BANK_STATEMENTS_WORKFLOW,
        )
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"bank_statement": record, "bank_statement_lines": line_records, "numbering_sequence": numbering})

    def preview_update_bank_statement(
        self,
        bank_statement_id: str,
        request: BankStatementUpdateRequest,
    ) -> dict[str, Any]:
        statements = self._read_statements_without_mutation()
        current = self._find_statement(statements, bank_statement_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Bank statement not found: {bank_statement_id}")
        accounts = self.cash_management_service.list_bank_accounts()
        statement, lines = self._updated_statement(current, request, accounts)
        return self._statement_preview(
            action="UPDATE_BANK_STATEMENT",
            statement=statement,
            lines=lines,
            request_summary={"bank_statement_id": bank_statement_id, **request.model_dump()},
            validation_errors=self._validate_statement_update(current, statement, lines, accounts),
            status_before=current["status"],
        )

    def commit_update_bank_statement(
        self,
        bank_statement_id: str,
        request: BankStatementUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_BANK_STATEMENT")
        preview = self.preview_update_bank_statement(bank_statement_id, request)
        self._raise_for_invalid_preview(preview)
        statements = self._read_statements_without_mutation()
        current = self._find_statement(statements, bank_statement_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Bank statement not found: {bank_statement_id}")
        timestamp = normalize_timestamp()
        statement = preview["preview"]["bank_statement"]
        context = self._statement_context("UPDATE_BANK_STATEMENT", current["bank_statement_id"])
        audit_event = self._audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=statement["status"],
            confirm_generation=confirmed,
            preview=preview,
            result_summary=self._statement_result_summary(statement, matched_count=0, unmatched_count=len(preview["preview"]["bank_statement_lines"])),
            timestamp=timestamp,
        )
        record = {
            **self._with_commit_metadata(statement, timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"]),
            "created_at": current["created_at"],
            "created_by": current["created_by"],
        }
        line_records = [
            self._with_commit_metadata(line, timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
            for line in preview["preview"]["bank_statement_lines"]
        ]
        self._replace_statement(statements, current["bank_statement_id"], record)
        other_lines = [
            line
            for line in self._read_statement_lines_without_mutation()
            if line["bank_statement_id"] != current["bank_statement_id"]
        ]
        self._write_statement_lines([*other_lines, *line_records])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"bank_statement": record, "bank_statement_lines": line_records})

    def preview_bank_statement_action(
        self,
        bank_statement_id: str,
        action_key: str,
        request: BankStatementActionRequest,
    ) -> dict[str, Any]:
        current = self._require_statement(bank_statement_id)
        action = self._statement_action(action_key)
        record = {**current}
        if action == "SUBMIT_BANK_STATEMENT":
            record["status"] = "Submitted"
        elif action == "VOID_BANK_STATEMENT":
            record["status"] = "Voided"
            record["void_reason"] = request.void_reason.strip()
        return self._statement_preview(
            action=action,
            statement=record,
            lines=self._statement_lines_for(current["bank_statement_id"]),
            request_summary={"bank_statement_id": bank_statement_id, "action_key": action_key, **request.model_dump()},
            validation_errors=self._validate_statement_action(current, action, request),
            status_before=current["status"],
        )

    def commit_bank_statement_action(
        self,
        bank_statement_id: str,
        action_key: str,
        request: BankStatementActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action = self._statement_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_bank_statement_action(bank_statement_id, action_key, request)
        self._raise_for_invalid_preview(preview)
        statements = self._read_statements_without_mutation()
        current = self._find_statement(statements, bank_statement_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Bank statement not found: {bank_statement_id}")
        timestamp = normalize_timestamp()
        statement = preview["preview"]["bank_statement"]
        context = self._statement_context(action, current["bank_statement_id"])
        audit_event = self._audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=statement["status"],
            confirm_generation=confirmed,
            preview=preview,
            result_summary=self._statement_result_summary(statement, matched_count=0, unmatched_count=len(preview["preview"]["bank_statement_lines"])),
            timestamp=timestamp,
        )
        updated = {
            **statement,
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": BANK_STATEMENTS_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        if action == "SUBMIT_BANK_STATEMENT":
            updated["submitted_at"] = timestamp
            updated["submitted_by"] = request.actor or DEFAULT_ACTOR
        if action == "VOID_BANK_STATEMENT":
            updated["voided_at"] = timestamp
            updated["voided_by"] = request.actor or DEFAULT_ACTOR
        self._replace_statement(statements, current["bank_statement_id"], updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"bank_statement": updated})

    def preview_create_reconciliation(self, request: BankReconciliationCreateRequest) -> dict[str, Any]:
        reconciliations = self._read_reconciliations_without_mutation()
        accounts = self.cash_management_service.list_bank_accounts()
        statements = self._read_statements_without_mutation()
        reconciliation = self._new_reconciliation(request, accounts, statements)
        return self._reconciliation_preview(
            action="CREATE_BANK_RECONCILIATION",
            reconciliation=reconciliation,
            request_summary=request.model_dump(),
            validation_errors=self._validate_reconciliation_create(reconciliation, reconciliations, accounts, statements),
        )

    def commit_create_reconciliation(
        self,
        request: BankReconciliationCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_BANK_RECONCILIATION")
        preview = self.preview_create_reconciliation(request)
        self._raise_for_invalid_preview(preview)
        timestamp = normalize_timestamp()
        reconciliation = preview["preview"]["bank_reconciliation"]
        context = self._reconciliation_context("CREATE_BANK_RECONCILIATION", reconciliation["bank_reconciliation_id"])
        audit_event = self._audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=reconciliation["status"],
            confirm_generation=confirmed,
            preview=preview,
            result_summary=self._reconciliation_result_summary(reconciliation, matched_count=0, unmatched_count=self._unmatched_statement_line_count(reconciliation)),
            timestamp=timestamp,
        )
        record = self._with_commit_metadata(reconciliation, timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
        self._write_reconciliations([*self._read_reconciliations_without_mutation(), record])
        numbering = self._consume_numbering_sequence(
            preview,
            actor=request.actor or DEFAULT_ACTOR,
            operation_id=audit_event["operation_id"],
            default_sequence_code=BANK_RECONCILIATION_SEQUENCE_CODE,
            source_workflow=BANK_RECONCILIATION_WORKFLOW,
        )
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"bank_reconciliation": record, "numbering_sequence": numbering})

    def preview_update_reconciliation(
        self,
        bank_reconciliation_id: str,
        request: BankReconciliationUpdateRequest,
    ) -> dict[str, Any]:
        current = self._require_reconciliation(bank_reconciliation_id)
        record = {**current, "reconciliation_date": request.reconciliation_date.strip()}
        record = self._with_reconciliation_metrics(record)
        return self._reconciliation_preview(
            action="UPDATE_BANK_RECONCILIATION",
            reconciliation=record,
            request_summary={"bank_reconciliation_id": bank_reconciliation_id, **request.model_dump()},
            validation_errors=self._validate_reconciliation_update(current, record),
            status_before=current["status"],
        )

    def commit_update_reconciliation(
        self,
        bank_reconciliation_id: str,
        request: BankReconciliationUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_BANK_RECONCILIATION")
        preview = self.preview_update_reconciliation(bank_reconciliation_id, request)
        self._raise_for_invalid_preview(preview)
        reconciliations = self._read_reconciliations_without_mutation()
        current = self._find_reconciliation(reconciliations, bank_reconciliation_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Bank reconciliation not found: {bank_reconciliation_id}")
        timestamp = normalize_timestamp()
        reconciliation = preview["preview"]["bank_reconciliation"]
        context = self._reconciliation_context("UPDATE_BANK_RECONCILIATION", current["bank_reconciliation_id"])
        audit_event = self._audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=reconciliation["status"],
            confirm_generation=confirmed,
            preview=preview,
            result_summary=self._reconciliation_result_summary(reconciliation, matched_count=0, unmatched_count=self._unmatched_statement_line_count(reconciliation)),
            timestamp=timestamp,
        )
        updated = {
            **self._with_commit_metadata(reconciliation, timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"]),
            "created_at": current["created_at"],
            "created_by": current["created_by"],
        }
        self._replace_reconciliation(reconciliations, current["bank_reconciliation_id"], updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"bank_reconciliation": updated})

    def preview_match_reconciliation_lines(
        self,
        bank_reconciliation_id: str,
        request: BankReconciliationMatchRequest,
    ) -> dict[str, Any]:
        current = self._require_reconciliation(bank_reconciliation_id)
        suggestions = self._exact_match_suggestions(current)
        proposed_matches = self._proposed_matches(current, request, suggestions)
        preview_reconciliation = self._with_reconciliation_metrics({**current, "status": "Matching"}, proposed_matches)
        return self._match_preview(
            action="MATCH_RECONCILIATION_LINES",
            reconciliation=preview_reconciliation,
            proposed_matches=proposed_matches,
            suggestions=suggestions,
            request_summary={"bank_reconciliation_id": bank_reconciliation_id, **request.model_dump()},
            validation_errors=self._validate_match_request(current, proposed_matches),
            status_before=current["status"],
        )

    def commit_match_reconciliation_lines(
        self,
        bank_reconciliation_id: str,
        request: BankReconciliationMatchRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="MATCH_RECONCILIATION_LINES")
        preview = self.preview_match_reconciliation_lines(bank_reconciliation_id, request)
        self._raise_for_invalid_preview(preview)
        reconciliations = self._read_reconciliations_without_mutation()
        current = self._find_reconciliation(reconciliations, bank_reconciliation_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Bank reconciliation not found: {bank_reconciliation_id}")
        timestamp = normalize_timestamp()
        proposed_matches = preview["preview"]["proposed_matches"]
        updated_reconciliation = {
            **preview["preview"]["bank_reconciliation"],
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
        }
        context = self._reconciliation_context("MATCH_RECONCILIATION_LINES", current["bank_reconciliation_id"])
        audit_event = self._audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=updated_reconciliation["status"],
            confirm_generation=confirmed,
            preview=preview,
            result_summary=self._reconciliation_result_summary(
                updated_reconciliation,
                matched_count=len(proposed_matches),
                unmatched_count=self._unmatched_statement_line_count(updated_reconciliation),
            ),
            timestamp=timestamp,
        )
        updated_reconciliation["source_workflow"] = BANK_RECONCILIATION_WORKFLOW
        updated_reconciliation["source_operation_id"] = audit_event["operation_id"]
        match_records = [
            self._with_match_commit_metadata(match, timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
            for match in proposed_matches
        ]
        self._replace_reconciliation(reconciliations, current["bank_reconciliation_id"], updated_reconciliation)
        self._write_matches([*self._read_matches_without_mutation(), *match_records])
        self._apply_statement_line_matches(match_records, timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"bank_reconciliation": updated_reconciliation, "matches": match_records})

    def preview_reconciliation_action(
        self,
        bank_reconciliation_id: str,
        action_key: str,
        request: BankReconciliationActionRequest,
    ) -> dict[str, Any]:
        current = self._require_reconciliation(bank_reconciliation_id)
        action = self._reconciliation_action(action_key)
        record = self._action_reconciliation_record(current, action, request)
        record = self._with_reconciliation_metrics(record)
        return self._reconciliation_preview(
            action=action,
            reconciliation=record,
            request_summary={"bank_reconciliation_id": bank_reconciliation_id, "action_key": action_key, **request.model_dump()},
            validation_errors=self._validate_reconciliation_action(current, record, action, request),
            status_before=current["status"],
        )

    def commit_reconciliation_action(
        self,
        bank_reconciliation_id: str,
        action_key: str,
        request: BankReconciliationActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action = self._reconciliation_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_reconciliation_action(bank_reconciliation_id, action_key, request)
        self._raise_for_invalid_preview(preview)
        reconciliations = self._read_reconciliations_without_mutation()
        current = self._find_reconciliation(reconciliations, bank_reconciliation_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Bank reconciliation not found: {bank_reconciliation_id}")
        timestamp = normalize_timestamp()
        record = preview["preview"]["bank_reconciliation"]
        context = self._reconciliation_context(action, current["bank_reconciliation_id"])
        active_matches = self._active_matches_for_reconciliation(current["bank_reconciliation_id"])
        audit_event = self._audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=record["status"],
            confirm_generation=confirmed,
            preview=preview,
            result_summary=self._reconciliation_result_summary(
                record,
                matched_count=len(active_matches),
                unmatched_count=self._unmatched_statement_line_count(record),
            ),
            timestamp=timestamp,
        )
        updated = {
            **record,
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": BANK_RECONCILIATION_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        if action == "SUBMIT_BANK_RECONCILIATION":
            updated["submitted_at"] = timestamp
            updated["submitted_by"] = request.actor or DEFAULT_ACTOR
        elif action == "APPROVE_BANK_RECONCILIATION":
            updated["approved_at"] = timestamp
            updated["approved_by"] = request.actor or DEFAULT_ACTOR
        elif action == "REJECT_BANK_RECONCILIATION":
            updated["rejected_at"] = timestamp
            updated["rejected_by"] = request.actor or DEFAULT_ACTOR
        elif action == "POST_BANK_RECONCILIATION":
            updated["posted_at"] = timestamp
            updated["posted_by"] = request.actor or DEFAULT_ACTOR
            self._post_reconciliation_matches(active_matches, timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
        elif action == "REOPEN_BANK_RECONCILIATION":
            updated["reopened_at"] = timestamp
            updated["reopened_by"] = request.actor or DEFAULT_ACTOR
            self._release_reconciliation_matches(active_matches, "Reopened", timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
        elif action == "VOID_BANK_RECONCILIATION":
            updated["voided_at"] = timestamp
            updated["voided_by"] = request.actor or DEFAULT_ACTOR
            self._release_reconciliation_matches(active_matches, "Voided", timestamp, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
        self._replace_reconciliation(reconciliations, current["bank_reconciliation_id"], updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"bank_reconciliation": updated})

    def _read_statements_without_mutation(self) -> list[dict[str, Any]]:
        if not self.statements_path.exists():
            return []
        return [self._statement_from_csv(row) for row in read_erp_csv(self.statements_path)]

    def _read_statement_lines_without_mutation(self) -> list[dict[str, Any]]:
        if not self.statement_lines_path.exists():
            return []
        return [self._statement_line_from_csv(row) for row in read_erp_csv(self.statement_lines_path)]

    def _read_reconciliations_without_mutation(self) -> list[dict[str, Any]]:
        if not self.reconciliations_path.exists():
            return []
        return [self._reconciliation_from_csv(row) for row in read_erp_csv(self.reconciliations_path)]

    def _read_matches_without_mutation(self) -> list[dict[str, Any]]:
        if not self.matches_path.exists():
            return []
        return [self._match_from_csv(row) for row in read_erp_csv(self.matches_path)]

    def _write_statements(self, statements: list[dict[str, Any]]) -> None:
        write_erp_csv(self.statements_path, [self._statement_to_csv(row) for row in statements], BANK_STATEMENT_FIELDS)

    def _write_statement_lines(self, lines: list[dict[str, Any]]) -> None:
        write_erp_csv(self.statement_lines_path, [self._statement_line_to_csv(row) for row in lines], BANK_STATEMENT_LINE_FIELDS)

    def _write_reconciliations(self, reconciliations: list[dict[str, Any]]) -> None:
        write_erp_csv(self.reconciliations_path, [self._reconciliation_to_csv(row) for row in reconciliations], BANK_RECONCILIATION_FIELDS)

    def _write_matches(self, matches: list[dict[str, Any]]) -> None:
        write_erp_csv(self.matches_path, [self._match_to_csv(row) for row in matches], BANK_RECONCILIATION_MATCH_FIELDS)

    def _replace_statement(self, statements: list[dict[str, Any]], statement_id: str, record: dict[str, Any]) -> None:
        self._write_statements([record if row["bank_statement_id"] == statement_id else row for row in statements])

    def _replace_reconciliation(self, reconciliations: list[dict[str, Any]], reconciliation_id: str, record: dict[str, Any]) -> None:
        self._write_reconciliations([record if row["bank_reconciliation_id"] == reconciliation_id else row for row in reconciliations])

    def _find_statement(self, statements: list[dict[str, Any]], lookup: str) -> dict[str, Any] | None:
        normalized = lookup.strip().lower()
        return next(
            (
                statement
                for statement in statements
                if statement["bank_statement_id"].lower() == normalized
                or statement["statement_number"].lower() == normalized
            ),
            None,
        )

    def _find_reconciliation(self, reconciliations: list[dict[str, Any]], lookup: str) -> dict[str, Any] | None:
        normalized = lookup.strip().lower()
        return next(
            (
                reconciliation
                for reconciliation in reconciliations
                if reconciliation["bank_reconciliation_id"].lower() == normalized
                or reconciliation["reconciliation_number"].lower() == normalized
            ),
            None,
        )

    def _find_statement_line(self, lines: list[dict[str, Any]], lookup: str) -> dict[str, Any] | None:
        normalized = lookup.strip().lower()
        return next(
            (
                line
                for line in lines
                if line["bank_statement_line_id"].lower() == normalized or line["line_number"].lower() == normalized
            ),
            None,
        )

    def _find_cash_ledger_entry(self, lookup: str) -> dict[str, Any] | None:
        normalized = lookup.strip().lower()
        return next(
            (
                entry
                for entry in self.cash_management_service.list_cash_ledger_entries()
                if entry["cash_ledger_entry_id"].lower() == normalized or entry["cash_entry_number"].lower() == normalized
            ),
            None,
        )

    def _require_statement(self, bank_statement_id: str) -> dict[str, Any]:
        statement = self._find_statement(self._read_statements_without_mutation(), bank_statement_id)
        if not statement:
            raise HTTPException(status_code=404, detail=f"Bank statement not found: {bank_statement_id}")
        return statement

    def _require_reconciliation(self, bank_reconciliation_id: str) -> dict[str, Any]:
        reconciliation = self._find_reconciliation(self._read_reconciliations_without_mutation(), bank_reconciliation_id)
        if not reconciliation:
            raise HTTPException(status_code=404, detail=f"Bank reconciliation not found: {bank_reconciliation_id}")
        return reconciliation

    def _statement_lines_for(self, bank_statement_id: str) -> list[dict[str, Any]]:
        return sorted(
            [
                line
                for line in self._read_statement_lines_without_mutation()
                if line["bank_statement_id"] == bank_statement_id
            ],
            key=lambda line: self._line_number_sort(line["line_number"]),
        )

    def _matches_for_reconciliation(self, bank_reconciliation_id: str) -> list[dict[str, Any]]:
        return [
            match
            for match in self._read_matches_without_mutation()
            if match["bank_reconciliation_id"] == bank_reconciliation_id
        ]

    def _active_matches_for_reconciliation(self, bank_reconciliation_id: str) -> list[dict[str, Any]]:
        return [
            match
            for match in self._matches_for_reconciliation(bank_reconciliation_id)
            if match["match_status"] == "Matched"
        ]

    def _new_statement(
        self,
        request: BankStatementCreateRequest,
        accounts: list[dict[str, Any]],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        bank_account = self._resolve_bank_account(accounts, request.bank_account_id, request.bank_account_code)
        bank_account_code = bank_account.get("bank_account_code", request.bank_account_code.strip()) if bank_account else request.bank_account_code.strip()
        bank_account_id = bank_account.get("bank_account_id", request.bank_account_id.strip()) if bank_account else request.bank_account_id.strip()
        numbering = self.config_resolver_service.resolve_document_number(
            request.statement_number,
            sequence_code=BANK_STATEMENT_SEQUENCE_CODE,
            module="Cash Management",
            document_type="Bank Statement",
        )
        statement_number = numbering["document_number"]
        statement_id = self._bank_statement_id(bank_account_code, statement_number)
        lines = self._new_statement_lines(statement_id, request.lines, request.currency)
        totals = self._statement_line_totals(lines)
        statement = {
            "bank_statement_id": statement_id,
            "statement_number": statement_number,
            "bank_account_id": bank_account_id,
            "bank_account_code": bank_account_code,
            "statement_start_date": request.statement_start_date.strip(),
            "statement_end_date": request.statement_end_date.strip(),
            "opening_balance": self._normalized_decimal_text(request.opening_balance),
            "closing_balance": self._normalized_decimal_text(request.closing_balance),
            "currency": request.currency.strip().upper(),
            "status": "Draft",
            "line_count": str(len(lines)),
            "total_debits": totals["total_debits"],
            "total_credits": totals["total_credits"],
            "source_type": request.source_type.strip() or "Manual",
            "notes": request.notes.strip(),
            "submitted_at": "",
            "submitted_by": "",
            "voided_at": "",
            "voided_by": "",
            "void_reason": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": BANK_STATEMENTS_WORKFLOW,
            "source_operation_id": "",
        }
        statement["_numbering_sequence"] = numbering["numbering_sequence"]
        return statement, lines

    def _updated_statement(
        self,
        current: dict[str, Any],
        request: BankStatementUpdateRequest,
        _accounts: list[dict[str, Any]],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        lines = self._new_statement_lines(current["bank_statement_id"], request.lines, request.currency)
        totals = self._statement_line_totals(lines)
        return (
            {
                **current,
                "statement_start_date": request.statement_start_date.strip(),
                "statement_end_date": request.statement_end_date.strip(),
                "opening_balance": self._normalized_decimal_text(request.opening_balance),
                "closing_balance": self._normalized_decimal_text(request.closing_balance),
                "currency": request.currency.strip().upper(),
                "line_count": str(len(lines)),
                "total_debits": totals["total_debits"],
                "total_credits": totals["total_credits"],
                "source_type": request.source_type.strip() or "Manual",
                "notes": request.notes.strip(),
            },
            lines,
        )

    def _new_statement_lines(
        self,
        bank_statement_id: str,
        line_requests: list[BankStatementLineRequest],
        default_currency: str,
    ) -> list[dict[str, Any]]:
        lines = []
        for line_request in line_requests:
            line_number = line_request.line_number.strip()
            lines.append(
                {
                    "bank_statement_line_id": self._bank_statement_line_id(bank_statement_id, line_number),
                    "bank_statement_id": bank_statement_id,
                    "line_number": line_number,
                    "transaction_date": line_request.transaction_date.strip(),
                    "description": line_request.description.strip(),
                    "reference_number": line_request.reference_number.strip(),
                    "direction": line_request.direction.strip(),
                    "amount": self._normalized_decimal_text(line_request.amount),
                    "currency": (line_request.currency.strip() or default_currency).upper(),
                    "running_balance": self._normalized_decimal_text(line_request.running_balance),
                    "matched_status": "Unmatched",
                    "matched_cash_ledger_entry_id": "",
                    "match_id": "",
                    "memo": line_request.memo.strip(),
                    "created_at": "",
                    "created_by": "",
                    "updated_at": "",
                    "updated_by": "",
                    "source_workflow": BANK_STATEMENTS_WORKFLOW,
                    "source_operation_id": "",
                }
            )
        return lines

    def _new_reconciliation(
        self,
        request: BankReconciliationCreateRequest,
        accounts: list[dict[str, Any]],
        statements: list[dict[str, Any]],
    ) -> dict[str, Any]:
        bank_account = self._resolve_bank_account(accounts, request.bank_account_id, request.bank_account_code)
        statement = self._find_statement(statements, request.bank_statement_id)
        bank_account_id = bank_account.get("bank_account_id", request.bank_account_id.strip()) if bank_account else request.bank_account_id.strip()
        bank_account_code = bank_account.get("bank_account_code", request.bank_account_code.strip()) if bank_account else request.bank_account_code.strip()
        numbering = self.config_resolver_service.resolve_document_number(
            request.reconciliation_number,
            sequence_code=BANK_RECONCILIATION_SEQUENCE_CODE,
            module="Cash Management",
            document_type="Bank Reconciliation",
        )
        reconciliation_number = numbering["document_number"]
        reconciliation = {
            "bank_reconciliation_id": self._bank_reconciliation_id(reconciliation_number),
            "reconciliation_number": reconciliation_number,
            "bank_account_id": bank_account_id,
            "bank_account_code": bank_account_code,
            "bank_statement_id": statement.get("bank_statement_id", request.bank_statement_id.strip()) if statement else request.bank_statement_id.strip(),
            "statement_number": statement.get("statement_number", "") if statement else "",
            "reconciliation_date": request.reconciliation_date.strip(),
            "status": "Draft",
            "approval_status": "Draft",
            "book_balance": "0.00",
            "statement_balance": "0.00",
            "matched_book_amount": "0.00",
            "matched_statement_amount": "0.00",
            "unreconciled_book_amount": "0.00",
            "unreconciled_statement_amount": "0.00",
            "reconciliation_difference": "0.00",
            "is_reconciled": "false",
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "rejection_reason": "",
            "posted_at": "",
            "posted_by": "",
            "reopened_at": "",
            "reopened_by": "",
            "reopen_reason": "",
            "voided_at": "",
            "voided_by": "",
            "void_reason": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": BANK_RECONCILIATION_WORKFLOW,
            "source_operation_id": "",
        }
        reconciliation["_numbering_sequence"] = numbering["numbering_sequence"]
        return self._with_reconciliation_metrics(reconciliation)

    def _validate_statement_create(
        self,
        statement: dict[str, Any],
        lines: list[dict[str, Any]],
        statements: list[dict[str, Any]],
        accounts: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_statement(statement, lines, accounts)
        if statement["statement_number"] and any(
            row["statement_number"].lower() == statement["statement_number"].lower()
            and row["bank_account_id"] == statement["bank_account_id"]
            for row in statements
        ):
            errors.append(validation_error(field="statement_number", code="duplicate", message="Statement number must be unique per bank account.", value=statement["statement_number"]))
        return errors

    def _validate_statement_update(
        self,
        current: dict[str, Any],
        statement: dict[str, Any],
        lines: list[dict[str, Any]],
        accounts: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        if current["status"] != "Draft":
            return [validation_error(field="status", code="immutable", message="Only Draft bank statements may be edited.", value=current["status"])]
        return self._validate_statement(statement, lines, accounts)

    def _validate_statement(
        self,
        statement: dict[str, Any],
        lines: list[dict[str, Any]],
        accounts: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        for field in ["statement_number", "bank_account_id", "statement_start_date", "statement_end_date", "currency"]:
            if not str(statement.get(field, "")).strip():
                errors.append(validation_error(field=field, code="required", message=f"{field.replace('_', ' ').title()} is required."))
        bank_account = self._resolve_bank_account(accounts, statement["bank_account_id"], statement["bank_account_code"])
        if not bank_account:
            errors.append(validation_error(field="bank_account_id", code="not_found", message="Bank account must exist.", value=statement["bank_account_id"] or statement["bank_account_code"]))
        elif bank_account["status"] != "Active":
            errors.append(validation_error(field="bank_account_id", code="bank_account_not_active", message="Bank account must be Active.", value=bank_account["status"]))
        elif statement["currency"] != bank_account["currency"]:
            errors.append(validation_error(field="currency", code="currency_mismatch", message="Statement currency must match bank account currency.", value=statement["currency"]))
        start_date = self._parse_date(statement["statement_start_date"])
        end_date = self._parse_date(statement["statement_end_date"])
        if statement["statement_start_date"] and not start_date:
            errors.append(validation_error(field="statement_start_date", code="invalid_date", message="Statement start date must be ISO formatted.", value=statement["statement_start_date"]))
        if statement["statement_end_date"] and not end_date:
            errors.append(validation_error(field="statement_end_date", code="invalid_date", message="Statement end date must be ISO formatted.", value=statement["statement_end_date"]))
        if start_date and end_date and end_date < start_date:
            errors.append(validation_error(field="statement_end_date", code="invalid_range", message="Statement end date cannot be before start date.", value=statement["statement_end_date"]))
        for field in ["opening_balance", "closing_balance"]:
            if self._parse_decimal(statement[field]) is None:
                errors.append(validation_error(field=field, code="invalid_amount", message=f"{field.replace('_', ' ').title()} must be numeric.", value=statement[field]))
        errors.extend(self._validate_statement_lines(lines, statement["currency"]))
        return errors

    def _validate_statement_lines(self, lines: list[dict[str, Any]], statement_currency: str) -> list[dict[str, Any]]:
        errors = []
        if not lines:
            errors.append(validation_error(field="lines", code="required", message="At least one statement line is required."))
            return errors
        seen_line_numbers = set()
        for index, line in enumerate(lines):
            prefix = f"lines[{index}]"
            if not line["line_number"]:
                errors.append(validation_error(field=f"{prefix}.line_number", code="required", message="Line number is required."))
            elif line["line_number"].lower() in seen_line_numbers:
                errors.append(validation_error(field=f"{prefix}.line_number", code="duplicate", message="Duplicate line number within a statement is not allowed.", value=line["line_number"]))
            seen_line_numbers.add(line["line_number"].lower())
            if not line["transaction_date"]:
                errors.append(validation_error(field=f"{prefix}.transaction_date", code="required", message="Transaction date is required."))
            elif not self._parse_date(line["transaction_date"]):
                errors.append(validation_error(field=f"{prefix}.transaction_date", code="invalid_date", message="Transaction date must be ISO formatted.", value=line["transaction_date"]))
            if line["direction"] not in DIRECTIONS:
                errors.append(validation_error(field=f"{prefix}.direction", code="unsupported_direction", message="Direction must be Inflow or Outflow.", value=line["direction"]))
            amount = self._parse_decimal(line["amount"])
            if amount is None or amount <= ZERO_MONEY:
                errors.append(validation_error(field=f"{prefix}.amount", code="invalid_amount", message="Statement line amount must be greater than zero.", value=line["amount"]))
            if line["currency"] != statement_currency:
                errors.append(validation_error(field=f"{prefix}.currency", code="currency_mismatch", message="Statement line currency must match statement currency.", value=line["currency"]))
        return errors

    def _validate_statement_action(
        self,
        current: dict[str, Any],
        action: str,
        request: BankStatementActionRequest,
    ) -> list[dict[str, Any]]:
        if action == "SUBMIT_BANK_STATEMENT":
            if current["status"] != "Draft":
                return [validation_error(field="status", code="invalid_transition", message="Only Draft bank statements may be submitted.", value=current["status"])]
            return []
        if action == "VOID_BANK_STATEMENT":
            errors = []
            if current["status"] == "Voided":
                errors.append(validation_error(field="status", code="immutable", message="Voided bank statements are immutable.", value=current["status"]))
            if any(line["matched_status"] == "Matched" for line in self._statement_lines_for(current["bank_statement_id"])):
                errors.append(validation_error(field="lines", code="already_matched", message="Matched bank statement lines must be released through reconciliation reversal before voiding."))
            if not request.void_reason.strip():
                errors.append(validation_error(field="void_reason", code="required", message="Void reason is required."))
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.void_reason,
                    module="Cash Management",
                    workflow=BANK_STATEMENTS_WORKFLOW,
                    reason_type="Void",
                    field="void_reason",
                )
            )
            return errors
        return [validation_error(field="action", code="unsupported_action", message="Bank statement action is not supported.", value=action)]

    def _validate_reconciliation_create(
        self,
        reconciliation: dict[str, Any],
        reconciliations: list[dict[str, Any]],
        accounts: list[dict[str, Any]],
        statements: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_reconciliation_required(reconciliation, accounts, statements)
        if reconciliation["reconciliation_number"] and self._find_reconciliation(reconciliations, reconciliation["reconciliation_number"]):
            errors.append(validation_error(field="reconciliation_number", code="duplicate", message="Reconciliation number must be unique.", value=reconciliation["reconciliation_number"]))
        return errors

    def _validate_reconciliation_update(
        self,
        current: dict[str, Any],
        reconciliation: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if current["status"] not in {"Draft", "Reopened"}:
            return [validation_error(field="status", code="immutable", message="Only Draft or Reopened reconciliations may be edited.", value=current["status"])]
        errors = []
        if not reconciliation["reconciliation_date"]:
            errors.append(validation_error(field="reconciliation_date", code="required", message="Reconciliation date is required."))
        elif not self._parse_date(reconciliation["reconciliation_date"]):
            errors.append(validation_error(field="reconciliation_date", code="invalid_date", message="Reconciliation date must be ISO formatted.", value=reconciliation["reconciliation_date"]))
        return errors

    def _validate_reconciliation_required(
        self,
        reconciliation: dict[str, Any],
        accounts: list[dict[str, Any]],
        statements: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        for field in ["reconciliation_number", "bank_account_id", "bank_statement_id", "reconciliation_date"]:
            if not str(reconciliation.get(field, "")).strip():
                errors.append(validation_error(field=field, code="required", message=f"{field.replace('_', ' ').title()} is required."))
        bank_account = self._resolve_bank_account(accounts, reconciliation["bank_account_id"], reconciliation["bank_account_code"])
        statement = self._find_statement(statements, reconciliation["bank_statement_id"])
        if not bank_account:
            errors.append(validation_error(field="bank_account_id", code="not_found", message="Bank account must exist.", value=reconciliation["bank_account_id"] or reconciliation["bank_account_code"]))
        elif bank_account["status"] != "Active":
            errors.append(validation_error(field="bank_account_id", code="bank_account_not_active", message="Bank account must be Active.", value=bank_account["status"]))
        if not statement:
            errors.append(validation_error(field="bank_statement_id", code="not_found", message="Bank statement must exist.", value=reconciliation["bank_statement_id"]))
        elif statement["status"] != "Submitted":
            errors.append(validation_error(field="bank_statement_id", code="statement_not_submitted", message="Bank statement must be Submitted.", value=statement["status"]))
        elif bank_account and statement["bank_account_id"] != bank_account["bank_account_id"]:
            errors.append(validation_error(field="bank_statement_id", code="bank_account_mismatch", message="Bank statement must belong to the selected bank account.", value=statement["bank_statement_id"]))
        if reconciliation["reconciliation_date"] and not self._parse_date(reconciliation["reconciliation_date"]):
            errors.append(validation_error(field="reconciliation_date", code="invalid_date", message="Reconciliation date must be ISO formatted.", value=reconciliation["reconciliation_date"]))
        return errors

    def _validate_match_request(
        self,
        reconciliation: dict[str, Any],
        proposed_matches: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        if reconciliation["status"] not in {"Draft", "Matching", "Reopened"}:
            errors.append(validation_error(field="status", code="immutable", message="Only Draft, Matching, or Reopened reconciliations may be matched.", value=reconciliation["status"]))
            return errors
        seen_statement_lines = set()
        seen_ledger_entries = set()
        active_statement_line_matches = {
            match["bank_statement_line_id"]
            for match in self._active_matches_excluding_reconciliation(reconciliation["bank_reconciliation_id"])
        }
        active_ledger_matches = {
            match["cash_ledger_entry_id"]
            for match in self._active_matches_excluding_reconciliation(reconciliation["bank_reconciliation_id"])
        }
        statement_lines = self._statement_lines_for(reconciliation["bank_statement_id"])
        for index, match in enumerate(proposed_matches):
            prefix = f"matches[{index}]"
            statement_line = self._find_statement_line(statement_lines, match["bank_statement_line_id"])
            ledger_entry = self._find_cash_ledger_entry(match["cash_ledger_entry_id"])
            if not statement_line:
                errors.append(validation_error(field=f"{prefix}.bank_statement_line_id", code="not_found", message="Bank statement line must exist in the reconciliation statement.", value=match["bank_statement_line_id"]))
                continue
            if statement_line["matched_status"] == "Matched" or statement_line["bank_statement_line_id"] in active_statement_line_matches:
                errors.append(validation_error(field=f"{prefix}.bank_statement_line_id", code="already_matched", message="Bank statement line is already matched.", value=statement_line["bank_statement_line_id"]))
            if statement_line["bank_statement_line_id"] in seen_statement_lines:
                errors.append(validation_error(field=f"{prefix}.bank_statement_line_id", code="duplicate", message="Statement line appears more than once in this match request.", value=statement_line["bank_statement_line_id"]))
            seen_statement_lines.add(statement_line["bank_statement_line_id"])
            if not ledger_entry:
                errors.append(validation_error(field=f"{prefix}.cash_ledger_entry_id", code="not_found", message="Cash ledger entry must exist.", value=match["cash_ledger_entry_id"]))
                continue
            if ledger_entry["cash_ledger_entry_id"] in seen_ledger_entries:
                errors.append(validation_error(field=f"{prefix}.cash_ledger_entry_id", code="duplicate", message="Cash ledger entry appears more than once in this match request.", value=ledger_entry["cash_ledger_entry_id"]))
            seen_ledger_entries.add(ledger_entry["cash_ledger_entry_id"])
            if ledger_entry["cash_ledger_entry_id"] in active_ledger_matches:
                errors.append(validation_error(field=f"{prefix}.cash_ledger_entry_id", code="already_matched", message="Cash ledger entry is already matched in an active reconciliation.", value=ledger_entry["cash_ledger_entry_id"]))
            if ledger_entry["status"] != "Posted" or ledger_entry["reconciled_status"] != "Unreconciled":
                errors.append(validation_error(field=f"{prefix}.cash_ledger_entry_id", code="not_posted_unreconciled", message="Matched cash ledger entries must be Posted and Unreconciled.", value=ledger_entry["status"]))
            if ledger_entry["bank_account_id"] != reconciliation["bank_account_id"]:
                errors.append(validation_error(field=f"{prefix}.cash_ledger_entry_id", code="bank_account_mismatch", message="Cash ledger entry must belong to the reconciliation bank account.", value=ledger_entry["bank_account_id"]))
            if statement_line["direction"] != ledger_entry["direction"]:
                errors.append(validation_error(field=f"{prefix}.direction", code="direction_mismatch", message="Statement line direction must align with cash ledger direction.", value=statement_line["direction"]))
            if match["match_type"] not in MATCH_TYPES:
                errors.append(validation_error(field=f"{prefix}.match_type", code="unsupported_match_type", message="Match type is not supported.", value=match["match_type"]))
        if not proposed_matches:
            errors.append(validation_error(field="matches", code="required", message="At least one match or accepted suggestion is required."))
        return errors

    def _validate_reconciliation_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        action: str,
        request: BankReconciliationActionRequest,
    ) -> list[dict[str, Any]]:
        if current["status"] == "Voided":
            return [validation_error(field="status", code="immutable", message="Voided reconciliations are immutable.", value=current["status"])]
        if action == "SUBMIT_BANK_RECONCILIATION":
            if current["status"] not in {"Draft", "Matching", "Reopened"}:
                return [validation_error(field="status", code="invalid_transition", message="Only Draft, Matching, or Reopened reconciliations may be submitted.", value=current["status"])]
            return []
        if action == "APPROVE_BANK_RECONCILIATION":
            if current["status"] != "Pending Approval":
                return [validation_error(field="status", code="invalid_transition", message="Only Pending Approval reconciliations may be approved.", value=current["status"])]
            return []
        if action == "REJECT_BANK_RECONCILIATION":
            errors = []
            if current["status"] != "Pending Approval":
                errors.append(validation_error(field="status", code="invalid_transition", message="Only Pending Approval reconciliations may be rejected.", value=current["status"]))
            if not request.rejection_reason.strip():
                errors.append(validation_error(field="rejection_reason", code="required", message="Rejection reason is required."))
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.rejection_reason,
                    module="Cash Management",
                    workflow=BANK_RECONCILIATION_WORKFLOW,
                    reason_type="Reject",
                    field="rejection_reason",
                )
            )
            return errors
        if action == "POST_BANK_RECONCILIATION":
            errors = []
            if current["status"] != "Approved":
                errors.append(validation_error(field="status", code="invalid_transition", message="Only Approved reconciliations may be posted.", value=current["status"]))
            if self._parse_decimal(record["reconciliation_difference"]) != ZERO_MONEY:
                errors.append(validation_error(field="reconciliation_difference", code="not_zero", message="Reconciliation difference must equal zero before posting.", value=record["reconciliation_difference"]))
            if self._unmatched_statement_line_count(record) > 0:
                errors.append(validation_error(field="statement_lines", code="unmatched_lines", message="All statement lines must be matched before posting."))
            for match in self._active_matches_for_reconciliation(current["bank_reconciliation_id"]):
                ledger_entry = self._find_cash_ledger_entry(match["cash_ledger_entry_id"])
                if not ledger_entry or ledger_entry["status"] != "Posted" or ledger_entry["reconciled_status"] != "Unreconciled":
                    errors.append(validation_error(field="cash_ledger_entry_id", code="not_posted_unreconciled", message="Matched cash ledger entries must still be Posted and Unreconciled before posting.", value=match["cash_ledger_entry_id"]))
            return errors
        if action == "REOPEN_BANK_RECONCILIATION":
            errors = []
            if current["status"] != "Posted":
                errors.append(validation_error(field="status", code="invalid_transition", message="Only Posted reconciliations may be reopened.", value=current["status"]))
            if not request.reopen_reason.strip():
                errors.append(validation_error(field="reopen_reason", code="required", message="Reopen reason is required."))
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.reopen_reason,
                    module="Cash Management",
                    workflow=BANK_RECONCILIATION_WORKFLOW,
                    reason_type="Reopen",
                    field="reopen_reason",
                )
            )
            return errors
        if action == "VOID_BANK_RECONCILIATION":
            errors = []
            if current["status"] == "Posted":
                errors.append(validation_error(field="status", code="posted_reversal_required", message="Posted reconciliations must be reopened before voiding."))
            if not request.void_reason.strip():
                errors.append(validation_error(field="void_reason", code="required", message="Void reason is required."))
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.void_reason,
                    module="Cash Management",
                    workflow=BANK_RECONCILIATION_WORKFLOW,
                    reason_type="Void",
                    field="void_reason",
                )
            )
            return errors
        return [validation_error(field="action", code="unsupported_action", message="Bank reconciliation action is not supported.", value=action)]

    def _exact_match_suggestions(self, reconciliation: dict[str, Any]) -> list[dict[str, Any]]:
        statement_lines = [
            line
            for line in self._statement_lines_for(reconciliation["bank_statement_id"])
            if line["matched_status"] == "Unmatched"
        ]
        ledger_entries = [
            entry
            for entry in self.cash_management_service.unreconciled_cash_activity(reconciliation["bank_account_id"])
            if entry["reconciled_status"] == "Unreconciled"
        ]
        active_line_ids = {match["bank_statement_line_id"] for match in self._active_matches_excluding_reconciliation(reconciliation["bank_reconciliation_id"])}
        active_entry_ids = {match["cash_ledger_entry_id"] for match in self._active_matches_excluding_reconciliation(reconciliation["bank_reconciliation_id"])}
        suggestions = []
        used_entries = set()
        for line in statement_lines:
            if line["bank_statement_line_id"] in active_line_ids:
                continue
            for entry in ledger_entries:
                if entry["cash_ledger_entry_id"] in used_entries or entry["cash_ledger_entry_id"] in active_entry_ids:
                    continue
                if line["direction"] != entry["direction"]:
                    continue
                if self._parse_decimal(line["amount"]) != self._parse_decimal(entry["amount"]):
                    continue
                reference_match = bool(line["reference_number"]) and line["reference_number"].lower() == entry.get("payment_reference", "").lower()
                same_date = (line["transaction_date"] or "") == (entry.get("transaction_date") or entry.get("posting_date") or "")
                if not reference_match and not same_date:
                    continue
                suggestion = self._match_record(
                    reconciliation=reconciliation,
                    statement_line=line,
                    ledger_entry=entry,
                    match_type="Exact" if reference_match and same_date else "Date Amount Match" if same_date else "Reference Match",
                    memo="Suggested exact reconciliation match.",
                )
                suggestions.append(suggestion)
                used_entries.add(entry["cash_ledger_entry_id"])
                break
        return suggestions

    def _proposed_matches(
        self,
        reconciliation: dict[str, Any],
        request: BankReconciliationMatchRequest,
        suggestions: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        if request.use_suggestions and not request.matches:
            return suggestions
        statement_lines = self._statement_lines_for(reconciliation["bank_statement_id"])
        matches = []
        for match_request in request.matches:
            statement_line = self._find_statement_line(statement_lines, match_request.bank_statement_line_id)
            ledger_entry = self._find_cash_ledger_entry(match_request.cash_ledger_entry_id)
            if statement_line and ledger_entry:
                matches.append(
                    self._match_record(
                        reconciliation=reconciliation,
                        statement_line=statement_line,
                        ledger_entry=ledger_entry,
                        match_type=match_request.match_type.strip() or "Manual",
                        memo=match_request.memo.strip(),
                    )
                )
            else:
                matches.append(
                    {
                        "bank_reconciliation_match_id": self._bank_reconciliation_match_id(
                            reconciliation["bank_reconciliation_id"],
                            match_request.bank_statement_line_id,
                            match_request.cash_ledger_entry_id,
                        ),
                        "bank_reconciliation_id": reconciliation["bank_reconciliation_id"],
                        "bank_statement_line_id": match_request.bank_statement_line_id.strip(),
                        "cash_ledger_entry_id": match_request.cash_ledger_entry_id.strip(),
                        "match_type": match_request.match_type.strip() or "Manual",
                        "match_status": "Matched",
                        "statement_amount": "0.00",
                        "ledger_amount": "0.00",
                        "difference_amount": "0.00",
                        "match_confidence": "0.00",
                        "matched_at": "",
                        "matched_by": "",
                        "memo": match_request.memo.strip(),
                        "created_at": "",
                        "created_by": "",
                        "source_workflow": BANK_RECONCILIATION_WORKFLOW,
                        "source_operation_id": "",
                    }
                )
        return matches

    def _match_record(
        self,
        *,
        reconciliation: dict[str, Any],
        statement_line: dict[str, Any],
        ledger_entry: dict[str, Any],
        match_type: str,
        memo: str,
    ) -> dict[str, Any]:
        statement_amount = self._parse_decimal(statement_line["amount"]) or ZERO_MONEY
        ledger_amount = self._parse_decimal(ledger_entry["amount"]) or ZERO_MONEY
        difference = statement_amount - ledger_amount
        confidence = "1.00" if difference == ZERO_MONEY and match_type in {"Exact", "Reference Match", "Date Amount Match"} else "0.80"
        return {
            "bank_reconciliation_match_id": self._bank_reconciliation_match_id(
                reconciliation["bank_reconciliation_id"],
                statement_line["bank_statement_line_id"],
                ledger_entry["cash_ledger_entry_id"],
            ),
            "bank_reconciliation_id": reconciliation["bank_reconciliation_id"],
            "bank_statement_line_id": statement_line["bank_statement_line_id"],
            "cash_ledger_entry_id": ledger_entry["cash_ledger_entry_id"],
            "match_type": match_type,
            "match_status": "Matched",
            "statement_amount": self._format_decimal(statement_amount),
            "ledger_amount": self._format_decimal(ledger_amount),
            "difference_amount": self._format_decimal(difference),
            "match_confidence": confidence,
            "matched_at": "",
            "matched_by": "",
            "memo": memo,
            "created_at": "",
            "created_by": "",
            "source_workflow": BANK_RECONCILIATION_WORKFLOW,
            "source_operation_id": "",
        }

    def _with_reconciliation_metrics(
        self,
        reconciliation: dict[str, Any],
        proposed_matches: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        statement = self._find_statement(self._read_statements_without_mutation(), reconciliation["bank_statement_id"])
        statement_lines = self._statement_lines_for(reconciliation["bank_statement_id"])
        active_matches = [
            match
            for match in self._active_matches_for_reconciliation(reconciliation["bank_reconciliation_id"])
            if match["bank_reconciliation_match_id"] not in {item["bank_reconciliation_match_id"] for item in (proposed_matches or [])}
        ]
        all_matches = [*active_matches, *(proposed_matches or [])]
        matched_line_ids = {match["bank_statement_line_id"] for match in all_matches if match["match_status"] == "Matched"}
        matched_entry_ids = {match["cash_ledger_entry_id"] for match in all_matches if match["match_status"] == "Matched"}
        matched_statement_amount = sum((self._parse_decimal(match["statement_amount"]) or ZERO_MONEY for match in all_matches if match["match_status"] == "Matched"), ZERO_MONEY)
        matched_book_amount = sum((self._parse_decimal(match["ledger_amount"]) or ZERO_MONEY for match in all_matches if match["match_status"] == "Matched"), ZERO_MONEY)
        unreconciled_statement_amount = sum(
            (
                self._parse_decimal(line["amount"]) or ZERO_MONEY
                for line in statement_lines
                if line["matched_status"] != "Matched" and line["bank_statement_line_id"] not in matched_line_ids
            ),
            ZERO_MONEY,
        )
        unreconciled_book_amount = sum(
            (
                self._parse_decimal(entry["amount"]) or ZERO_MONEY
                for entry in self.cash_management_service.unreconciled_cash_activity(reconciliation["bank_account_id"])
                if entry["cash_ledger_entry_id"] not in matched_entry_ids
            ),
            ZERO_MONEY,
        )
        book_balance = self._cash_balance(reconciliation["bank_account_id"], reconciliation["reconciliation_date"])
        statement_balance = self._parse_decimal(statement["closing_balance"]) if statement else ZERO_MONEY
        reconciliation_difference = (book_balance or ZERO_MONEY) - (statement_balance or ZERO_MONEY)
        is_reconciled = (
            reconciliation_difference == ZERO_MONEY
            and unreconciled_statement_amount == ZERO_MONEY
            and unreconciled_book_amount == ZERO_MONEY
        )
        return {
            **reconciliation,
            "statement_balance": self._format_decimal(statement_balance or ZERO_MONEY),
            "book_balance": self._format_decimal(book_balance or ZERO_MONEY),
            "matched_book_amount": self._format_decimal(matched_book_amount),
            "matched_statement_amount": self._format_decimal(matched_statement_amount),
            "unreconciled_book_amount": self._format_decimal(unreconciled_book_amount),
            "unreconciled_statement_amount": self._format_decimal(unreconciled_statement_amount),
            "reconciliation_difference": self._format_decimal(reconciliation_difference),
            "is_reconciled": "true" if is_reconciled else "false",
        }

    def _action_reconciliation_record(
        self,
        current: dict[str, Any],
        action: str,
        request: BankReconciliationActionRequest,
    ) -> dict[str, Any]:
        record = {**current}
        if action == "SUBMIT_BANK_RECONCILIATION":
            record["status"] = "Pending Approval"
            record["approval_status"] = "Pending Approval"
        elif action == "APPROVE_BANK_RECONCILIATION":
            record["status"] = "Approved"
            record["approval_status"] = "Approved"
        elif action == "REJECT_BANK_RECONCILIATION":
            record["status"] = "Rejected"
            record["approval_status"] = "Rejected"
            record["rejection_reason"] = request.rejection_reason.strip()
        elif action == "POST_BANK_RECONCILIATION":
            record["status"] = "Posted"
            record["approval_status"] = "Posted"
        elif action == "REOPEN_BANK_RECONCILIATION":
            record["status"] = "Reopened"
            record["approval_status"] = "Reopened"
            record["reopen_reason"] = request.reopen_reason.strip()
        elif action == "VOID_BANK_RECONCILIATION":
            record["status"] = "Voided"
            record["approval_status"] = "Voided"
            record["void_reason"] = request.void_reason.strip()
        return record

    def _apply_statement_line_matches(
        self,
        match_records: list[dict[str, Any]],
        timestamp: str,
        actor: str,
        operation_id: str,
    ) -> None:
        line_lookup = {match["bank_statement_line_id"]: match for match in match_records}
        next_lines = []
        for line in self._read_statement_lines_without_mutation():
            match = line_lookup.get(line["bank_statement_line_id"])
            if match:
                line = {
                    **line,
                    "matched_status": "Matched",
                    "matched_cash_ledger_entry_id": match["cash_ledger_entry_id"],
                    "match_id": match["bank_reconciliation_match_id"],
                    "updated_at": timestamp,
                    "updated_by": actor,
                    "source_workflow": BANK_RECONCILIATION_WORKFLOW,
                    "source_operation_id": operation_id,
                }
            next_lines.append(line)
        self._write_statement_lines(next_lines)

    def _post_reconciliation_matches(
        self,
        active_matches: list[dict[str, Any]],
        timestamp: str,
        actor: str,
        operation_id: str,
    ) -> None:
        entry_ids = [match["cash_ledger_entry_id"] for match in active_matches]
        self.cash_management_service.set_cash_ledger_reconciled_status(
            entry_ids,
            "Reconciled",
            actor=actor,
            source_workflow=BANK_RECONCILIATION_WORKFLOW,
            source_operation_id=operation_id,
        )
        self._apply_statement_line_matches(active_matches, timestamp, actor, operation_id)

    def _release_reconciliation_matches(
        self,
        active_matches: list[dict[str, Any]],
        match_status: str,
        timestamp: str,
        actor: str,
        operation_id: str,
    ) -> None:
        entry_ids = [match["cash_ledger_entry_id"] for match in active_matches]
        if entry_ids:
            self.cash_management_service.set_cash_ledger_reconciled_status(
                entry_ids,
                "Unreconciled",
                actor=actor,
                source_workflow=BANK_RECONCILIATION_WORKFLOW,
                source_operation_id=operation_id,
            )
        match_ids = {match["bank_reconciliation_match_id"] for match in active_matches}
        next_matches = []
        for match in self._read_matches_without_mutation():
            if match["bank_reconciliation_match_id"] in match_ids:
                match = {**match, "match_status": match_status}
            next_matches.append(match)
        self._write_matches(next_matches)
        line_ids = {match["bank_statement_line_id"] for match in active_matches}
        next_lines = []
        for line in self._read_statement_lines_without_mutation():
            if line["bank_statement_line_id"] in line_ids:
                line = {
                    **line,
                    "matched_status": "Unmatched",
                    "matched_cash_ledger_entry_id": "",
                    "match_id": "",
                    "updated_at": timestamp,
                    "updated_by": actor,
                    "source_workflow": BANK_RECONCILIATION_WORKFLOW,
                    "source_operation_id": operation_id,
                }
            next_lines.append(line)
        self._write_statement_lines(next_lines)

    def _status_row(
        self,
        account: dict[str, Any],
        statements: list[dict[str, Any]],
        statement_lines: list[dict[str, Any]],
        reconciliations: list[dict[str, Any]],
        filters: BankReconciliationStatusFilters,
    ) -> dict[str, Any]:
        account_statements = [
            statement
            for statement in statements
            if statement["bank_account_id"] == account["bank_account_id"] and statement["status"] == "Submitted"
        ]
        latest_statement = max(account_statements, key=lambda row: row["statement_end_date"], default={})
        account_reconciliations = [
            row
            for row in reconciliations
            if row["bank_account_id"] == account["bank_account_id"] and row["status"] != "Voided"
        ]
        latest_reconciliation = max(account_reconciliations, key=lambda row: row["reconciliation_date"], default={})
        book_balance = self._cash_balance(account["bank_account_id"], filters.as_of_date)
        statement_balance = self._parse_decimal(latest_statement.get("closing_balance", "0.00")) or ZERO_MONEY
        unmatched_statement_line_count = sum(
            1
            for line in statement_lines
            if line["bank_statement_id"] in {statement["bank_statement_id"] for statement in account_statements}
            and line["matched_status"] != "Matched"
        )
        unreconciled_ledger = self.cash_management_service.unreconciled_cash_activity(account["bank_account_id"])
        difference = book_balance - statement_balance
        is_reconciled = difference == ZERO_MONEY and not unreconciled_ledger and unmatched_statement_line_count == 0
        return {
            "bank_account_id": account["bank_account_id"],
            "bank_account_code": account["bank_account_code"],
            "bank_account_name": account["bank_account_name"],
            "currency": account["currency"],
            "book_balance": self._format_decimal(book_balance),
            "statement_balance": self._format_decimal(statement_balance),
            "unreconciled_book_amount": self._format_decimal(sum((self._parse_decimal(entry["amount"]) or ZERO_MONEY for entry in unreconciled_ledger), ZERO_MONEY)),
            "unreconciled_statement_amount": self._format_decimal(sum((self._parse_decimal(line["amount"]) or ZERO_MONEY for line in statement_lines if line["bank_statement_id"] == latest_statement.get("bank_statement_id", "") and line["matched_status"] != "Matched"), ZERO_MONEY)),
            "reconciliation_difference": self._format_decimal(difference),
            "last_statement_date": latest_statement.get("statement_end_date", ""),
            "last_reconciliation_date": latest_reconciliation.get("reconciliation_date", ""),
            "last_reconciliation_status": latest_reconciliation.get("status", ""),
            "unreconciled_ledger_count": len(unreconciled_ledger),
            "unmatched_statement_line_count": unmatched_statement_line_count,
            "is_reconciled": is_reconciled,
        }

    def _matches_status_filters(self, account: dict[str, Any], filters: BankReconciliationStatusFilters) -> bool:
        for field in ["bank_account_id", "bank_account_code", "currency"]:
            expected = str(getattr(filters, field, "") or "").strip()
            if expected and str(account.get(field, "")).lower() != expected.lower():
                return False
        return True

    def _active_matches_excluding_reconciliation(self, reconciliation_id: str) -> list[dict[str, Any]]:
        active_reconciliation_ids = {
            reconciliation["bank_reconciliation_id"]
            for reconciliation in self._read_reconciliations_without_mutation()
            if reconciliation["bank_reconciliation_id"] != reconciliation_id and reconciliation["status"] not in {"Voided", "Reopened"}
        }
        return [
            match
            for match in self._read_matches_without_mutation()
            if match["match_status"] == "Matched" and match["bank_reconciliation_id"] in active_reconciliation_ids
        ]

    def _unmatched_statement_line_count(self, reconciliation: dict[str, Any]) -> int:
        matched_ids = {
            match["bank_statement_line_id"]
            for match in self._active_matches_for_reconciliation(reconciliation["bank_reconciliation_id"])
        }
        return sum(
            1
            for line in self._statement_lines_for(reconciliation["bank_statement_id"])
            if line["matched_status"] != "Matched" and line["bank_statement_line_id"] not in matched_ids
        )

    def _cash_balance(self, bank_account_id: str, as_of_date: str = "") -> Decimal:
        for balance in self.cash_management_service.cash_balance_by_bank_account(as_of_date=as_of_date):
            if balance["bank_account_id"] == bank_account_id or balance["bank_account_code"].lower() == bank_account_id.lower():
                return self._parse_decimal(balance["cash_balance"]) or ZERO_MONEY
        return ZERO_MONEY

    def _statement_line_totals(self, lines: list[dict[str, Any]]) -> dict[str, str]:
        debits = ZERO_MONEY
        credits = ZERO_MONEY
        for line in lines:
            amount = self._parse_decimal(line["amount"]) or ZERO_MONEY
            if line["direction"] == "Outflow":
                debits += amount
            else:
                credits += amount
        return {"total_debits": self._format_decimal(debits), "total_credits": self._format_decimal(credits)}

    def _statement_preview(
        self,
        *,
        action: str,
        statement: dict[str, Any],
        lines: list[dict[str, Any]],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        return build_preview_response(
            context=self._statement_context(action, statement["bank_statement_id"]),
            request_summary=request_summary,
            preview_payload={
                "bank_statement": statement,
                "bank_statement_lines": lines,
                "status_before": status_before,
                "status_after": statement["status"],
                "numbering_sequence": statement.get("_numbering_sequence", {}),
            },
            impact_summary={
                "statement_records_to_write": 1 if not validation_errors else 0,
                "line_records_to_write": len(lines) if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def _reconciliation_preview(
        self,
        *,
        action: str,
        reconciliation: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        return build_preview_response(
            context=self._reconciliation_context(action, reconciliation["bank_reconciliation_id"]),
            request_summary=request_summary,
            preview_payload={
                "bank_reconciliation": reconciliation,
                "status_before": status_before,
                "status_after": reconciliation["status"],
                "numbering_sequence": reconciliation.get("_numbering_sequence", {}),
                "module_setting_applied": self.config_resolver_service.module_setting_applied(
                    "Cash Management",
                    "require_bank_statement_approval",
                    default=False,
                ),
            },
            impact_summary={
                "reconciliation_records_to_write": 1 if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def _match_preview(
        self,
        *,
        action: str,
        reconciliation: dict[str, Any],
        proposed_matches: list[dict[str, Any]],
        suggestions: list[dict[str, Any]],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        return build_preview_response(
            context=self._reconciliation_context(action, reconciliation["bank_reconciliation_id"]),
            request_summary=request_summary,
            preview_payload={
                "bank_reconciliation": reconciliation,
                "suggested_matches": suggestions,
                "proposed_matches": proposed_matches,
                "status_before": status_before,
                "status_after": reconciliation["status"],
            },
            impact_summary={
                "match_records_to_write": len(proposed_matches) if not validation_errors else 0,
                "statement_lines_to_update": len(proposed_matches) if not validation_errors else 0,
                "cash_ledger_reconciled_status": "unchanged_until_reconciliation_post",
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _audit_event(
        self,
        *,
        context: WorkflowContext,
        actor: str,
        status_before: str,
        status_after: str,
        confirm_generation: bool,
        preview: dict[str, Any],
        result_summary: dict[str, Any],
        timestamp: str,
    ) -> dict[str, Any]:
        return create_audit_event(
            context=context,
            actor=actor,
            status_before=status_before,
            status_after=status_after,
            confirm_generation=confirm_generation,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )

    def _statement_context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Cash Management",
            workflow=BANK_STATEMENTS_WORKFLOW,
            action=action,
            record_type="bank_statement",
            record_id=record_id,
        )

    def _reconciliation_context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Cash Management",
            workflow=BANK_RECONCILIATION_WORKFLOW,
            action=action,
            record_type="bank_reconciliation",
            record_id=record_id,
        )

    def _statement_result_summary(
        self,
        statement: dict[str, Any],
        *,
        matched_count: int,
        unmatched_count: int,
    ) -> dict[str, Any]:
        return {
            "bank_account_id": statement["bank_account_id"],
            "bank_account_code": statement["bank_account_code"],
            "statement_number": statement["statement_number"],
            "reconciliation_number": "",
            "matched_count": matched_count,
            "unmatched_count": unmatched_count,
            "reconciliation_difference": "",
            "is_reconciled": False,
            "status": statement["status"],
            "numbering_sequence_code": statement.get("_numbering_sequence", {}).get("sequence_code", ""),
            "generated_document_number": statement.get("_numbering_sequence", {}).get("document_number", ""),
        }

    def _reconciliation_result_summary(
        self,
        reconciliation: dict[str, Any],
        *,
        matched_count: int,
        unmatched_count: int,
    ) -> dict[str, Any]:
        return {
            "bank_account_id": reconciliation["bank_account_id"],
            "bank_account_code": reconciliation["bank_account_code"],
            "statement_number": reconciliation["statement_number"],
            "reconciliation_number": reconciliation["reconciliation_number"],
            "matched_count": matched_count,
            "unmatched_count": unmatched_count,
            "reconciliation_difference": reconciliation["reconciliation_difference"],
            "is_reconciled": reconciliation["is_reconciled"] == "true",
            "status": reconciliation["status"],
            "numbering_sequence_code": reconciliation.get("_numbering_sequence", {}).get("sequence_code", ""),
            "generated_document_number": reconciliation.get("_numbering_sequence", {}).get("document_number", ""),
        }

    def _consume_numbering_sequence(
        self,
        preview: dict[str, Any],
        *,
        actor: str,
        operation_id: str,
        default_sequence_code: str,
        source_workflow: str,
    ) -> dict[str, Any]:
        numbering = preview["preview"].get("numbering_sequence", {})
        if numbering.get("source") != "sequence":
            return {"consumed": False, "source": numbering.get("source", "manual")}
        return self.config_resolver_service.consume_next_document_number_on_commit(
            sequence_code=numbering.get("sequence_code", default_sequence_code),
            expected_document_number=numbering.get("document_number", ""),
            actor=actor,
            operation_id=operation_id,
            source_workflow=source_workflow,
        )

    def _statement_action(self, action_key: str) -> str:
        action = action_key.strip().lower()
        if action == "submit":
            return "SUBMIT_BANK_STATEMENT"
        if action == "void":
            return "VOID_BANK_STATEMENT"
        raise HTTPException(status_code=404, detail=f"Unsupported bank statement action: {action_key}")

    def _reconciliation_action(self, action_key: str) -> str:
        action = action_key.strip().lower()
        if action == "submit":
            return "SUBMIT_BANK_RECONCILIATION"
        if action == "approve":
            return "APPROVE_BANK_RECONCILIATION"
        if action == "reject":
            return "REJECT_BANK_RECONCILIATION"
        if action == "post":
            return "POST_BANK_RECONCILIATION"
        if action == "reopen":
            return "REOPEN_BANK_RECONCILIATION"
        if action == "void":
            return "VOID_BANK_RECONCILIATION"
        raise HTTPException(status_code=404, detail=f"Unsupported bank reconciliation action: {action_key}")

    def _resolve_bank_account(
        self,
        accounts: list[dict[str, Any]],
        bank_account_id: str,
        bank_account_code: str,
    ) -> dict[str, Any] | None:
        lookup = bank_account_id.strip().lower() or bank_account_code.strip().lower()
        if not lookup:
            return None
        return next(
            (
                account
                for account in accounts
                if account["bank_account_id"].lower() == lookup or account["bank_account_code"].lower() == lookup
            ),
            None,
        )

    def _with_commit_metadata(self, record: dict[str, Any], timestamp: str, actor: str, operation_id: str) -> dict[str, Any]:
        return {
            **record,
            "created_at": record.get("created_at") or timestamp,
            "created_by": record.get("created_by") or actor,
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": record.get("source_workflow") or BANK_RECONCILIATION_WORKFLOW,
            "source_operation_id": operation_id,
        }

    def _with_match_commit_metadata(self, record: dict[str, Any], timestamp: str, actor: str, operation_id: str) -> dict[str, Any]:
        return {
            **record,
            "matched_at": timestamp,
            "matched_by": actor,
            "created_at": timestamp,
            "created_by": actor,
            "source_workflow": BANK_RECONCILIATION_WORKFLOW,
            "source_operation_id": operation_id,
        }

    def _filters_payload(self, filters: BankReconciliationStatusFilters) -> dict[str, Any]:
        return {
            "as_of_date": filters.as_of_date,
            "bank_account_id": filters.bank_account_id,
            "bank_account_code": filters.bank_account_code,
            "currency": filters.currency,
            "status": filters.status,
            "include_zero_activity": filters.include_zero_activity,
        }

    def _sum_rows(self, rows: list[dict[str, Any]], field: str) -> str:
        return self._format_decimal(sum((self._parse_decimal(row[field]) or ZERO_MONEY for row in rows), ZERO_MONEY))

    def _bank_statement_id(self, bank_account_code: str, statement_number: str) -> str:
        return f"BANK-STMT-{self._safe_token(bank_account_code)}-{self._safe_token(statement_number)}"

    def _bank_statement_line_id(self, bank_statement_id: str, line_number: str) -> str:
        return f"{bank_statement_id}-LINE-{self._safe_token(line_number)}"

    def _bank_reconciliation_id(self, reconciliation_number: str) -> str:
        return f"BANK-REC-{self._safe_token(reconciliation_number)}"

    def _bank_reconciliation_match_id(self, reconciliation_id: str, statement_line_id: str, cash_ledger_entry_id: str) -> str:
        return f"MATCH-{self._safe_token(reconciliation_id)}-{self._safe_token(statement_line_id)}-{self._safe_token(cash_ledger_entry_id)}"

    def _safe_token(self, value: str) -> str:
        return "".join(ch if ch.isalnum() else "-" for ch in value.upper()).strip("-") or "RECORD"

    def _line_number_sort(self, value: str) -> tuple[int, str]:
        try:
            return (int(value), value)
        except ValueError:
            return (999999, value)

    def _statement_from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in BANK_STATEMENT_FIELDS}

    def _statement_line_from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in BANK_STATEMENT_LINE_FIELDS}

    def _reconciliation_from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in BANK_RECONCILIATION_FIELDS}

    def _match_from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in BANK_RECONCILIATION_MATCH_FIELDS}

    def _statement_to_csv(self, statement: dict[str, Any]) -> dict[str, str]:
        return {field: str(statement.get(field, "")) for field in BANK_STATEMENT_FIELDS}

    def _statement_line_to_csv(self, line: dict[str, Any]) -> dict[str, str]:
        return {field: str(line.get(field, "")) for field in BANK_STATEMENT_LINE_FIELDS}

    def _reconciliation_to_csv(self, reconciliation: dict[str, Any]) -> dict[str, str]:
        return {field: str(reconciliation.get(field, "")) for field in BANK_RECONCILIATION_FIELDS}

    def _match_to_csv(self, match: dict[str, Any]) -> dict[str, str]:
        return {field: str(match.get(field, "")) for field in BANK_RECONCILIATION_MATCH_FIELDS}

    def _parse_decimal(self, value: Any) -> Decimal | None:
        try:
            return Decimal(str(value or "0")).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return None

    def _normalized_decimal_text(self, value: Any) -> str:
        parsed = self._parse_decimal(value)
        return self._format_decimal(parsed) if parsed is not None else str(value or "").strip()

    def _parse_date(self, value: Any) -> date | None:
        if not value:
            return None
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            return None

    def _format_decimal(self, value: Decimal) -> str:
        return f"{value.quantize(Decimal('0.01')):.2f}"
