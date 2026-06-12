"""General Ledger Chart of Accounts workflow service."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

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

CHART_OF_ACCOUNTS_FIELDS = [
    "account_id",
    "account_code",
    "account_name",
    "account_type",
    "normal_balance",
    "parent_account_code",
    "is_posting_account",
    "status",
    "effective_date",
    "retired_date",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

ACCOUNT_STATUSES = {"Draft", "Active", "Blocked", "Retired"}
NON_POSTABLE_STATUSES = {"Blocked", "Retired"}
ALLOWED_STATUS_TRANSITIONS = {
    "Draft": {"Active", "Blocked", "Retired"},
    "Active": {"Blocked", "Retired"},
    "Blocked": {"Active", "Retired"},
    "Retired": set(),
}
DEFAULT_ACTOR = "erp.user@example.com"
SOURCE_WORKFLOW = "Chart of Accounts"


class ChartAccountCreateRequest(BaseModel):
    account_code: str = ""
    account_name: str = ""
    account_type: str = ""
    normal_balance: str = ""
    parent_account_code: str = ""
    is_posting_account: bool = True
    status: str = "Draft"
    effective_date: str = Field(default_factory=lambda: date.today().isoformat())
    retired_date: str = ""
    actor: str = DEFAULT_ACTOR


class ChartAccountUpdateRequest(BaseModel):
    account_name: str = ""
    account_type: str = ""
    normal_balance: str = ""
    parent_account_code: str = ""
    is_posting_account: bool = True
    effective_date: str = Field(default_factory=lambda: date.today().isoformat())
    retired_date: str = ""
    actor: str = DEFAULT_ACTOR


class ChartAccountStatusRequest(BaseModel):
    status: str
    actor: str = DEFAULT_ACTOR
    retired_date: str = ""


class ChartOfAccountsService:
    def __init__(
        self,
        *,
        accounts_path: Path = ERP_DATA_ROOT / "chart_of_accounts.csv",
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.accounts_path = accounts_path
        self.workflow_operations_path = workflow_operations_path

    def ensure_accounts_file(self) -> None:
        if not self.accounts_path.exists():
            write_erp_csv(self.accounts_path, [], CHART_OF_ACCOUNTS_FIELDS)

    def list_accounts(self) -> list[dict[str, Any]]:
        self.ensure_accounts_file()
        return [self._from_csv(row) for row in read_erp_csv(self.accounts_path)]

    def preview_create(self, request: ChartAccountCreateRequest) -> dict[str, Any]:
        accounts = self._read_accounts_without_mutation()
        record = self._new_record(request)
        return self._preview(
            action="CREATE_ACCOUNT",
            record=record,
            request_summary=self._create_request_summary(request),
            validation_errors=self._validate_create(record, accounts),
        )

    def commit_create(
        self,
        request: ChartAccountCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_ACCOUNT")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        accounts = self.list_accounts()
        timestamp = normalize_timestamp()
        context = self._context("CREATE_ACCOUNT", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=preview["preview"]["account"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={"account_code": request.account_code.strip(), "operation": "created"},
            timestamp=timestamp,
        )
        record = {
            **preview["preview"]["account"],
            "created_at": timestamp,
            "created_by": request.actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._write_accounts([*accounts, record])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"account": record},
        )

    def preview_update(self, account_id: str, request: ChartAccountUpdateRequest) -> dict[str, Any]:
        accounts = self._read_accounts_without_mutation()
        current = self._find_account(accounts, account_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Account not found: {account_id}")
        record = {
            **current,
            "account_name": request.account_name.strip(),
            "account_type": request.account_type.strip(),
            "normal_balance": request.normal_balance.strip(),
            "parent_account_code": request.parent_account_code.strip(),
            "is_posting_account": request.is_posting_account,
            "effective_date": request.effective_date.strip(),
            "retired_date": request.retired_date.strip(),
        }
        if record["status"] in NON_POSTABLE_STATUSES:
            record["is_posting_account"] = False
        return self._preview(
            action="UPDATE_ACCOUNT",
            record=record,
            status_before=current["status"],
            request_summary={"account_id": account_id, **request.model_dump()},
            validation_errors=self._validate_update(record, accounts, current),
        )

    def commit_update(
        self,
        account_id: str,
        request: ChartAccountUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_ACCOUNT")
        preview = self.preview_update(account_id, request)
        self._raise_for_invalid_preview(preview)

        accounts = self.list_accounts()
        current = self._find_account(accounts, account_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Account not found: {account_id}")
        timestamp = normalize_timestamp()
        context = self._context("UPDATE_ACCOUNT", account_id)
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=preview["preview"]["account"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={"account_code": current["account_code"], "operation": "updated"},
            timestamp=timestamp,
        )
        updated = {
            **preview["preview"]["account"],
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_account(accounts, account_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"account": updated},
        )

    def preview_status_change(self, account_id: str, request: ChartAccountStatusRequest) -> dict[str, Any]:
        accounts = self._read_accounts_without_mutation()
        current = self._find_account(accounts, account_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Account not found: {account_id}")
        target_status = request.status.strip()
        record = {
            **current,
            "status": target_status,
            "is_posting_account": False
            if target_status in NON_POSTABLE_STATUSES
            else current["is_posting_account"],
            "retired_date": request.retired_date.strip()
            or (date.today().isoformat() if target_status == "Retired" else current["retired_date"]),
        }
        return self._preview(
            action="CHANGE_ACCOUNT_STATUS",
            record=record,
            status_before=current["status"],
            request_summary={"account_id": account_id, **request.model_dump()},
            validation_errors=self._validate_status_change(current, target_status),
        )

    def commit_status_change(
        self,
        account_id: str,
        request: ChartAccountStatusRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CHANGE_ACCOUNT_STATUS")
        preview = self.preview_status_change(account_id, request)
        self._raise_for_invalid_preview(preview)

        accounts = self.list_accounts()
        current = self._find_account(accounts, account_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Account not found: {account_id}")
        timestamp = normalize_timestamp()
        context = self._context("CHANGE_ACCOUNT_STATUS", account_id)
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=preview["preview"]["account"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                "account_code": current["account_code"],
                "operation": "status_changed",
                "status_after": preview["preview"]["account"]["status"],
            },
            timestamp=timestamp,
        )
        updated = {
            **preview["preview"]["account"],
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_account(accounts, account_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"account": updated},
        )

    def _read_accounts_without_mutation(self) -> list[dict[str, Any]]:
        if not self.accounts_path.exists():
            return []
        return [self._from_csv(row) for row in read_erp_csv(self.accounts_path)]

    def _write_accounts(self, accounts: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.accounts_path,
            [self._to_csv(account) for account in accounts],
            CHART_OF_ACCOUNTS_FIELDS,
        )

    def _replace_account(self, accounts: list[dict[str, Any]], account_id: str, record: dict[str, Any]) -> None:
        next_accounts = [record if account["account_id"] == account_id else account for account in accounts]
        self._write_accounts(next_accounts)

    def _find_account(self, accounts: list[dict[str, Any]], account_id: str) -> dict[str, Any] | None:
        return next((account for account in accounts if account["account_id"] == account_id), None)

    def _find_by_code(self, accounts: list[dict[str, Any]], account_code: str) -> dict[str, Any] | None:
        normalized_code = account_code.strip().lower()
        return next(
            (account for account in accounts if account["account_code"].lower() == normalized_code),
            None,
        )

    def _new_record(self, request: ChartAccountCreateRequest) -> dict[str, Any]:
        status = request.status.strip() or "Draft"
        is_posting = request.is_posting_account and status not in NON_POSTABLE_STATUSES
        account_code = request.account_code.strip()
        return {
            "account_id": self._account_id(account_code),
            "account_code": account_code,
            "account_name": request.account_name.strip(),
            "account_type": request.account_type.strip(),
            "normal_balance": request.normal_balance.strip(),
            "parent_account_code": request.parent_account_code.strip(),
            "is_posting_account": is_posting,
            "status": status,
            "effective_date": request.effective_date.strip(),
            "retired_date": request.retired_date.strip(),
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
        accounts: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_required_fields(record)
        if record["account_code"] and self._find_by_code(accounts, record["account_code"]):
            errors.append(
                validation_error(
                    field="account_code",
                    code="duplicate",
                    message="Account code must be unique.",
                    value=record["account_code"],
                )
            )
        errors.extend(self._validate_parent(record, accounts))
        errors.extend(self._validate_status(record["status"]))
        return errors

    def _validate_update(
        self,
        record: dict[str, Any],
        accounts: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        errors = self._validate_required_fields(record)
        errors.extend(self._validate_parent(record, accounts, current_account_code=current["account_code"]))
        return errors

    def _validate_required_fields(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["account_code", "account_name", "account_type", "normal_balance"]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        return errors

    def _validate_parent(
        self,
        record: dict[str, Any],
        accounts: list[dict[str, Any]],
        current_account_code: str = "",
    ) -> list[dict[str, Any]]:
        parent_code = str(record.get("parent_account_code", "")).strip()
        if not parent_code:
            return []
        if parent_code.lower() == str(record.get("account_code", "")).lower():
            return [
                validation_error(
                    field="parent_account_code",
                    code="self_parent",
                    message="Account cannot be its own parent.",
                    value=parent_code,
                )
            ]
        if current_account_code and parent_code.lower() == current_account_code.lower():
            return [
                validation_error(
                    field="parent_account_code",
                    code="self_parent",
                    message="Account cannot be its own parent.",
                    value=parent_code,
                )
            ]
        parent = self._find_by_code(accounts, parent_code)
        if not parent:
            return [
                validation_error(
                    field="parent_account_code",
                    code="not_found",
                    message="Parent account code must exist.",
                    value=parent_code,
                )
            ]
        if parent["status"] == "Retired":
            return [
                validation_error(
                    field="parent_account_code",
                    code="parent_retired",
                    message="Parent account cannot be Retired.",
                    value=parent_code,
                )
            ]
        return []

    def _validate_status(self, status: str) -> list[dict[str, Any]]:
        if status not in ACCOUNT_STATUSES:
            return [
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Active, Blocked, or Retired.",
                    value=status,
                )
            ]
        return []

    def _validate_status_change(
        self,
        current: dict[str, Any],
        target_status: str,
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
                    message=f"Cannot transition account from {current_status} to {target_status}.",
                    value=target_status,
                )
            )
        return errors

    def _preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        status_after = record["status"]
        return build_preview_response(
            context=self._context(action, record["account_id"]),
            request_summary=request_summary,
            preview_payload={
                "account": record,
                "status_before": status_before,
                "status_after": status_after,
                "postable_after_commit": bool(record["is_posting_account"])
                and status_after not in NON_POSTABLE_STATUSES,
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
            record_type="chart_of_account",
            record_id=record_id,
        )

    def _account_id(self, account_code: str) -> str:
        safe_code = "".join(ch if ch.isalnum() else "-" for ch in account_code.upper()).strip("-")
        return f"COA-{safe_code or 'ACCOUNT'}"

    def _create_request_summary(self, request: ChartAccountCreateRequest) -> dict[str, Any]:
        return request.model_dump()

    def _from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = {field: row.get(field, "") for field in CHART_OF_ACCOUNTS_FIELDS}
        normalized["is_posting_account"] = str(normalized["is_posting_account"]).lower() == "true"
        if normalized["status"] in NON_POSTABLE_STATUSES:
            normalized["is_posting_account"] = False
        return normalized

    def _to_csv(self, account: dict[str, Any]) -> dict[str, str]:
        return {
            field: ("true" if account.get(field) is True else "false" if account.get(field) is False else str(account.get(field, "")))
            for field in CHART_OF_ACCOUNTS_FIELDS
        }
