"""Cash Management bank account, cash ledger, and cash position services."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_cash_receipts import CashReceiptsService
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_payment_runs import PaymentRunsService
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

BANK_ACCOUNT_FIELDS = [
    "bank_account_id",
    "bank_account_code",
    "bank_account_name",
    "bank_name",
    "account_type",
    "currency",
    "gl_account_code",
    "status",
    "opening_balance",
    "opening_balance_date",
    "current_balance",
    "last_activity_date",
    "masked_account_number",
    "routing_reference",
    "notes",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

CASH_LEDGER_ENTRY_FIELDS = [
    "cash_ledger_entry_id",
    "cash_entry_number",
    "bank_account_id",
    "bank_account_code",
    "transaction_date",
    "posting_date",
    "period_id",
    "transaction_type",
    "direction",
    "source_module",
    "source_document_type",
    "source_document_id",
    "payment_method",
    "payment_reference",
    "currency",
    "amount",
    "debit_account_code",
    "credit_account_code",
    "status",
    "reconciled_status",
    "memo",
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

BANK_ACCOUNT_TYPES = {"Checking", "Savings", "Money Market", "Credit Card", "Petty Cash", "Other"}
BANK_ACCOUNT_STATUSES = {"Draft", "Active", "Inactive", "Closed"}
BANK_ACCOUNT_TRANSITIONS = {
    "Draft": {"Active", "Inactive", "Closed"},
    "Active": {"Inactive", "Closed"},
    "Inactive": {"Active", "Closed"},
    "Closed": set(),
}
CASH_TRANSACTION_TYPES = {"Receipt", "Disbursement", "Transfer", "Adjustment", "Opening Balance"}
CASH_LEDGER_STATUSES = {"Draft", "Posted", "Voided"}
RECONCILED_STATUSES = {"Unreconciled", "Reconciled", "Reconciliation Pending"}
DIRECTIONS = {"Inflow", "Outflow"}
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
DEFAULT_ACTOR = "cash.manager@example.com"
ZERO_MONEY = Decimal("0.00")
BANK_ACCOUNTS_WORKFLOW = "Bank Accounts"
CASH_LEDGER_WORKFLOW = "Cash Ledger"
CASH_LEDGER_SEQUENCE_CODE = "CASH_LEDGER_ENTRY"


class BankAccountCreateRequest(BaseModel):
    bank_account_code: str = ""
    bank_account_name: str = ""
    bank_name: str = ""
    account_type: str = "Checking"
    currency: str = "USD"
    gl_account_code: str = ""
    status: str = "Draft"
    opening_balance: str = "0.00"
    opening_balance_date: str = ""
    masked_account_number: str = ""
    routing_reference: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class BankAccountUpdateRequest(BaseModel):
    bank_account_name: str = ""
    bank_name: str = ""
    account_type: str = "Checking"
    currency: str = "USD"
    gl_account_code: str = ""
    opening_balance: str = "0.00"
    opening_balance_date: str = ""
    masked_account_number: str = ""
    routing_reference: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class BankAccountStatusRequest(BaseModel):
    status: str
    actor: str = DEFAULT_ACTOR


class CashLedgerEntryCreateRequest(BaseModel):
    cash_entry_number: str = ""
    bank_account_id: str = ""
    bank_account_code: str = ""
    transaction_date: str = ""
    posting_date: str = ""
    period_id: str = ""
    transaction_type: str = "Receipt"
    direction: str = "Inflow"
    source_module: str = ""
    source_document_type: str = ""
    source_document_id: str = ""
    payment_method: str = ""
    payment_reference: str = ""
    currency: str = "USD"
    amount: str = "0.00"
    debit_account_code: str = ""
    credit_account_code: str = ""
    memo: str = ""
    actor: str = DEFAULT_ACTOR


class CashLedgerEntryActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    posting_date: str = ""
    period_id: str = ""
    void_reason: str = ""


class CashPositionFilters(BaseModel):
    as_of_date: str = ""
    bank_account_id: str = ""
    bank_account_code: str = ""
    currency: str = ""
    account_type: str = ""
    status: str = ""
    include_inactive: bool = False
    include_zero_balance: bool = False


class CashManagementService:
    def __init__(
        self,
        *,
        bank_accounts_path: Path = ERP_DATA_ROOT / "bank_accounts.csv",
        ledger_entries_path: Path = ERP_DATA_ROOT / "cash_ledger_entries.csv",
        accounts_service: ChartOfAccountsService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        payment_runs_service: PaymentRunsService | None = None,
        cash_receipts_service: CashReceiptsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.bank_accounts_path = bank_accounts_path
        self.ledger_entries_path = ledger_entries_path
        self.accounts_service = accounts_service or ChartOfAccountsService(
            workflow_operations_path=workflow_operations_path
        )
        self.fiscal_periods_service = fiscal_periods_service or FiscalPeriodsService(
            workflow_operations_path=workflow_operations_path
        )
        self.payment_runs_service = payment_runs_service or PaymentRunsService(
            workflow_operations_path=workflow_operations_path
        )
        self.cash_receipts_service = cash_receipts_service or CashReceiptsService(
            workflow_operations_path=workflow_operations_path
        )
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=ledger_entries_path.parent,
            accounts_path=self.accounts_service.accounts_path,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_cash_files(self) -> None:
        if not self.bank_accounts_path.exists():
            write_erp_csv(self.bank_accounts_path, [], BANK_ACCOUNT_FIELDS)
        if not self.ledger_entries_path.exists():
            write_erp_csv(self.ledger_entries_path, [], CASH_LEDGER_ENTRY_FIELDS)

    def list_bank_accounts(self) -> list[dict[str, Any]]:
        self.ensure_cash_files()
        return sorted(
            self._read_bank_accounts_without_mutation(),
            key=lambda account: account["bank_account_code"],
        )

    def get_bank_account(self, bank_account_id: str) -> dict[str, Any]:
        self.ensure_cash_files()
        account = self._find_bank_account(self._read_bank_accounts_without_mutation(), bank_account_id)
        if not account:
            raise HTTPException(status_code=404, detail=f"Bank account not found: {bank_account_id}")
        return account

    def list_cash_ledger_entries(self) -> list[dict[str, Any]]:
        self.ensure_cash_files()
        bank_lookup = {account["bank_account_id"]: account for account in self._read_bank_accounts_without_mutation()}
        entries = []
        for entry in self._read_ledger_entries_without_mutation():
            account = bank_lookup.get(entry["bank_account_id"], {})
            entries.append(
                {
                    **entry,
                    "bank_account_name": account.get("bank_account_name", ""),
                    "bank_name": account.get("bank_name", ""),
                }
            )
        return sorted(entries, key=lambda item: (item["transaction_date"], item["cash_entry_number"]), reverse=True)

    def get_cash_ledger_entry(self, cash_ledger_entry_id: str) -> dict[str, Any]:
        self.ensure_cash_files()
        entry = self._find_ledger_entry(self._read_ledger_entries_without_mutation(), cash_ledger_entry_id)
        if not entry:
            raise HTTPException(status_code=404, detail=f"Cash ledger entry not found: {cash_ledger_entry_id}")
        return entry

    def active_bank_accounts(self) -> list[dict[str, Any]]:
        return [account for account in self._read_bank_accounts_without_mutation() if account["status"] == "Active"]

    def cash_account_gl_mappings(self) -> list[dict[str, Any]]:
        return [
            {
                "bank_account_id": account["bank_account_id"],
                "bank_account_code": account["bank_account_code"],
                "currency": account["currency"],
                "gl_account_code": account["gl_account_code"],
            }
            for account in self.active_bank_accounts()
            if account["gl_account_code"]
        ]

    def cash_balance_by_bank_account(self, as_of_date: str = "") -> list[dict[str, Any]]:
        report = self.cash_position_report(CashPositionFilters(as_of_date=as_of_date, include_zero_balance=True))
        return [
            {
                "bank_account_id": row["bank_account_id"],
                "bank_account_code": row["bank_account_code"],
                "currency": row["currency"],
                "cash_balance": row["cash_balance"],
                "last_activity_date": row["last_activity_date"],
            }
            for row in report["rows"]
        ]

    def unreconciled_cash_activity(self, bank_account_id: str = "") -> list[dict[str, Any]]:
        lookup = bank_account_id.strip().lower()
        entries = []
        for entry in self._read_ledger_entries_without_mutation():
            if entry["status"] != "Posted" or entry["reconciled_status"] == "Reconciled":
                continue
            if lookup and entry["bank_account_id"].lower() != lookup and entry["bank_account_code"].lower() != lookup:
                continue
            entries.append(entry)
        return sorted(entries, key=lambda item: (item["posting_date"], item["cash_entry_number"]), reverse=True)

    def set_cash_ledger_reconciled_status(
        self,
        cash_ledger_entry_ids: list[str],
        reconciled_status: str,
        *,
        actor: str,
        source_workflow: str,
        source_operation_id: str,
    ) -> list[dict[str, Any]]:
        if reconciled_status not in RECONCILED_STATUSES:
            raise ValueError(f"Unsupported reconciled status: {reconciled_status}")
        lookup = {entry_id.strip().lower() for entry_id in cash_ledger_entry_ids if entry_id.strip()}
        timestamp = normalize_timestamp()
        updated_rows = []
        next_entries = []
        for entry in self._read_ledger_entries_without_mutation():
            if entry["cash_ledger_entry_id"].lower() in lookup:
                entry = {
                    **entry,
                    "reconciled_status": reconciled_status,
                    "updated_at": timestamp,
                    "updated_by": actor,
                    "source_workflow": source_workflow,
                    "source_operation_id": source_operation_id,
                }
                updated_rows.append(entry)
            next_entries.append(entry)
        self._write_ledger_entries(next_entries)
        return updated_rows

    def cash_position(self, filters: CashPositionFilters | None = None) -> dict[str, Any]:
        return self.cash_position_report(filters or CashPositionFilters())

    def cash_position_report(self, filters: CashPositionFilters) -> dict[str, Any]:
        accounts = self._read_bank_accounts_without_mutation()
        entries = self._read_ledger_entries_without_mutation()
        as_of = self._parse_date(filters.as_of_date) if filters.as_of_date else None
        rows = []
        for account in accounts:
            if not self._matches_cash_position_filters(account, filters):
                continue
            metrics = self._cash_metrics(account, entries, as_of=as_of)
            if not filters.include_zero_balance and metrics["cash_balance"] == ZERO_MONEY and metrics["activity_count"] == 0:
                continue
            rows.append(
                {
                    "bank_account_id": account["bank_account_id"],
                    "bank_account_code": account["bank_account_code"],
                    "bank_account_name": account["bank_account_name"],
                    "bank_name": account["bank_name"],
                    "account_type": account["account_type"],
                    "currency": account["currency"],
                    "gl_account_code": account["gl_account_code"],
                    "opening_balance": self._format_decimal(metrics["opening_balance"]),
                    "inflow_amount": self._format_decimal(metrics["inflow_amount"]),
                    "outflow_amount": self._format_decimal(metrics["outflow_amount"]),
                    "net_activity": self._format_decimal(metrics["net_activity"]),
                    "cash_balance": self._format_decimal(metrics["cash_balance"]),
                    "unreconciled_activity_count": metrics["unreconciled_activity_count"],
                    "last_activity_date": metrics["last_activity_date"],
                    "status": account["status"],
                }
            )

        totals = self._cash_position_totals(rows, filters)
        return {
            "status": "ok",
            "generated_at": normalize_timestamp(),
            "as_of_date": filters.as_of_date,
            "account_count": len(rows),
            "currency": totals["currency"],
            "total_opening_balance": totals["total_opening_balance"],
            "total_inflows": totals["total_inflows"],
            "total_outflows": totals["total_outflows"],
            "total_net_activity": totals["total_net_activity"],
            "total_cash_balance": totals["total_cash_balance"],
            "filters_applied": self._filters_payload(filters),
            "report_basis": "Opening balance plus Posted cash ledger activity; Draft and Voided entries are excluded.",
            "rows": rows,
            "source_references": {
                "ap_payment_obligations": self._ap_payment_obligations(),
                "ar_unapplied_cash": self._ar_unapplied_cash(),
            },
        }

    def cash_close_readiness(self, as_of_date: str = "") -> dict[str, Any]:
        accounts = self._read_bank_accounts_without_mutation()
        active_accounts = [account for account in accounts if account["status"] == "Active"]
        unreconciled = self.unreconciled_cash_activity()
        blockers = []
        warnings = []
        for account in active_accounts:
            if not account["gl_account_code"]:
                blockers.append(
                    {
                        "check": "active_bank_account_gl_mapping",
                        "record_id": account["bank_account_id"],
                        "message": "Active bank account is missing a GL cash account mapping.",
                    }
                )
        if unreconciled:
            warnings.append(
                {
                    "check": "unreconciled_cash_activity",
                    "count": len(unreconciled),
                    "message": "Posted unreconciled cash activity exists for future bank reconciliation.",
                }
            )
        return {
            "status": "Blocked" if blockers else "Warnings" if warnings else "Ready",
            "generated_at": normalize_timestamp(),
            "as_of_date": as_of_date,
            "active_bank_account_count": len(active_accounts),
            "unreconciled_activity_count": len(unreconciled),
            "blockers": blockers,
            "warnings": warnings,
        }

    def preview_create_bank_account(self, request: BankAccountCreateRequest) -> dict[str, Any]:
        accounts = self._read_bank_accounts_without_mutation()
        record = self._new_bank_account(request)
        return self._bank_preview(
            action="CREATE_BANK_ACCOUNT",
            account=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_bank_account_create(record, accounts),
        )

    def commit_create_bank_account(
        self,
        request: BankAccountCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_BANK_ACCOUNT")
        preview = self.preview_create_bank_account(request)
        self._raise_for_invalid_preview(preview)

        accounts = self.list_bank_accounts()
        timestamp = normalize_timestamp()
        account = preview["preview"]["bank_account"]
        context = self._bank_context("CREATE_BANK_ACCOUNT", account["bank_account_id"])
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=account["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={"bank_account_code": account["bank_account_code"], "operation": "created"},
            timestamp=timestamp,
        )
        record = {
            **account,
            "created_at": timestamp,
            "created_by": request.actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": BANK_ACCOUNTS_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._write_bank_accounts([*accounts, record])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"bank_account": record})

    def preview_update_bank_account(self, bank_account_id: str, request: BankAccountUpdateRequest) -> dict[str, Any]:
        accounts = self._read_bank_accounts_without_mutation()
        current = self._find_bank_account(accounts, bank_account_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Bank account not found: {bank_account_id}")
        record = {
            **current,
            "bank_account_name": request.bank_account_name.strip(),
            "bank_name": request.bank_name.strip(),
            "account_type": request.account_type.strip(),
            "currency": request.currency.strip().upper(),
            "gl_account_code": request.gl_account_code.strip(),
            "opening_balance": self._normalized_decimal_text(request.opening_balance),
            "opening_balance_date": request.opening_balance_date.strip(),
            "masked_account_number": request.masked_account_number.strip(),
            "routing_reference": request.routing_reference.strip(),
            "notes": request.notes.strip(),
        }
        return self._bank_preview(
            action="UPDATE_BANK_ACCOUNT",
            account=record,
            status_before=current["status"],
            request_summary={"bank_account_id": bank_account_id, **request.model_dump()},
            validation_errors=self._validate_bank_account_update(record, accounts, current),
        )

    def commit_update_bank_account(
        self,
        bank_account_id: str,
        request: BankAccountUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_BANK_ACCOUNT")
        preview = self.preview_update_bank_account(bank_account_id, request)
        self._raise_for_invalid_preview(preview)

        accounts = self.list_bank_accounts()
        current = self._find_bank_account(accounts, bank_account_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Bank account not found: {bank_account_id}")
        timestamp = normalize_timestamp()
        context = self._bank_context("UPDATE_BANK_ACCOUNT", current["bank_account_id"])
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=preview["preview"]["bank_account"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={"bank_account_code": current["bank_account_code"], "operation": "updated"},
            timestamp=timestamp,
        )
        updated = {
            **preview["preview"]["bank_account"],
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": BANK_ACCOUNTS_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        updated = self._with_refreshed_balance(updated, self._read_ledger_entries_without_mutation())
        self._replace_bank_account(accounts, bank_account_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"bank_account": updated})

    def preview_bank_account_status(
        self,
        bank_account_id: str,
        request: BankAccountStatusRequest,
    ) -> dict[str, Any]:
        accounts = self._read_bank_accounts_without_mutation()
        current = self._find_bank_account(accounts, bank_account_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Bank account not found: {bank_account_id}")
        record = {**current, "status": request.status.strip()}
        return self._bank_preview(
            action="CHANGE_BANK_ACCOUNT_STATUS",
            account=record,
            status_before=current["status"],
            request_summary={"bank_account_id": bank_account_id, **request.model_dump()},
            validation_errors=self._validate_bank_account_status_change(current, record["status"]),
        )

    def commit_bank_account_status(
        self,
        bank_account_id: str,
        request: BankAccountStatusRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CHANGE_BANK_ACCOUNT_STATUS")
        preview = self.preview_bank_account_status(bank_account_id, request)
        self._raise_for_invalid_preview(preview)

        accounts = self.list_bank_accounts()
        current = self._find_bank_account(accounts, bank_account_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Bank account not found: {bank_account_id}")
        timestamp = normalize_timestamp()
        context = self._bank_context("CHANGE_BANK_ACCOUNT_STATUS", current["bank_account_id"])
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=preview["preview"]["bank_account"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={"bank_account_code": current["bank_account_code"], "operation": "status_changed"},
            timestamp=timestamp,
        )
        updated = {
            **preview["preview"]["bank_account"],
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": BANK_ACCOUNTS_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_bank_account(accounts, bank_account_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"bank_account": updated})

    def preview_create_cash_ledger_entry(self, request: CashLedgerEntryCreateRequest) -> dict[str, Any]:
        accounts = self._read_bank_accounts_without_mutation()
        entries = self._read_ledger_entries_without_mutation()
        record = self._new_cash_ledger_entry(request, accounts)
        return self._ledger_preview(
            action="CREATE_CASH_LEDGER_ENTRY",
            entry=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_ledger_create(record, entries, accounts),
        )

    def commit_create_cash_ledger_entry(
        self,
        request: CashLedgerEntryCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_CASH_LEDGER_ENTRY")
        preview = self.preview_create_cash_ledger_entry(request)
        self._raise_for_invalid_preview(preview)

        entries = self.list_cash_ledger_entries()
        timestamp = normalize_timestamp()
        entry = preview["preview"]["cash_ledger_entry"]
        context = self._ledger_context("CREATE_CASH_LEDGER_ENTRY", entry["cash_ledger_entry_id"])
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=entry["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={"cash_entry_number": entry["cash_entry_number"], "operation": "created"},
            timestamp=timestamp,
        )
        record = {
            **entry,
            "created_at": timestamp,
            "created_by": request.actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": CASH_LEDGER_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._write_ledger_entries([*entries, record])
        numbering = self._consume_numbering_sequence(
            preview,
            request.actor or DEFAULT_ACTOR,
            audit_event["operation_id"],
        )
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"cash_ledger_entry": record, "numbering_sequence": numbering},
        )

    def preview_cash_ledger_action(
        self,
        cash_ledger_entry_id: str,
        action_key: str,
        request: CashLedgerEntryActionRequest,
    ) -> dict[str, Any]:
        entries = self._read_ledger_entries_without_mutation()
        accounts = self._read_bank_accounts_without_mutation()
        current = self._find_ledger_entry(entries, cash_ledger_entry_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Cash ledger entry not found: {cash_ledger_entry_id}")
        action = self._ledger_action(action_key)
        record = {**current}
        if action == "POST_CASH_LEDGER_ENTRY":
            record["status"] = "Posted"
            record["posting_date"] = request.posting_date.strip()
            record["period_id"] = request.period_id.strip()
        elif action == "VOID_CASH_LEDGER_ENTRY":
            record["status"] = "Voided"
            record["void_reason"] = request.void_reason.strip()
        return self._ledger_preview(
            action=action,
            entry=record,
            status_before=current["status"],
            request_summary={"cash_ledger_entry_id": cash_ledger_entry_id, "action_key": action_key, **request.model_dump()},
            validation_errors=self._validate_ledger_action(current, record, action, accounts, request),
        )

    def commit_cash_ledger_action(
        self,
        cash_ledger_entry_id: str,
        action_key: str,
        request: CashLedgerEntryActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action = self._ledger_action(action_key)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_cash_ledger_action(cash_ledger_entry_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        entries = self.list_cash_ledger_entries()
        accounts = self.list_bank_accounts()
        current = self._find_ledger_entry(entries, cash_ledger_entry_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Cash ledger entry not found: {cash_ledger_entry_id}")
        timestamp = normalize_timestamp()
        context = self._ledger_context(action, current["cash_ledger_entry_id"])
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=preview["preview"]["cash_ledger_entry"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={"cash_entry_number": current["cash_entry_number"], "operation": action_key},
            timestamp=timestamp,
        )
        updated = {
            **preview["preview"]["cash_ledger_entry"],
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": CASH_LEDGER_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        if action == "POST_CASH_LEDGER_ENTRY":
            updated["posted_at"] = timestamp
            updated["posted_by"] = request.actor or DEFAULT_ACTOR
        if action == "VOID_CASH_LEDGER_ENTRY":
            updated["voided_at"] = timestamp
            updated["voided_by"] = request.actor or DEFAULT_ACTOR
        updated_entries = [
            updated if entry["cash_ledger_entry_id"] == current["cash_ledger_entry_id"] else entry
            for entry in entries
        ]
        self._write_ledger_entries(updated_entries)
        affected_account_id = current["bank_account_id"]
        refreshed_accounts = [
            self._with_refreshed_balance(account, updated_entries) if account["bank_account_id"] == affected_account_id else account
            for account in accounts
        ]
        self._write_bank_accounts(refreshed_accounts)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(context=context, audit_event=audit_event, result_summary={"cash_ledger_entry": updated})

    def _read_bank_accounts_without_mutation(self) -> list[dict[str, Any]]:
        if not self.bank_accounts_path.exists():
            return []
        return [self._bank_from_csv(row) for row in read_erp_csv(self.bank_accounts_path)]

    def _read_ledger_entries_without_mutation(self) -> list[dict[str, Any]]:
        if not self.ledger_entries_path.exists():
            return []
        return [self._ledger_from_csv(row) for row in read_erp_csv(self.ledger_entries_path)]

    def _write_bank_accounts(self, accounts: list[dict[str, Any]]) -> None:
        write_erp_csv(self.bank_accounts_path, [self._bank_to_csv(account) for account in accounts], BANK_ACCOUNT_FIELDS)

    def _write_ledger_entries(self, entries: list[dict[str, Any]]) -> None:
        write_erp_csv(self.ledger_entries_path, [self._ledger_to_csv(entry) for entry in entries], CASH_LEDGER_ENTRY_FIELDS)

    def _replace_bank_account(self, accounts: list[dict[str, Any]], bank_account_id: str, record: dict[str, Any]) -> None:
        self._write_bank_accounts([record if account["bank_account_id"] == bank_account_id else account for account in accounts])

    def _replace_ledger_entry(self, entries: list[dict[str, Any]], entry_id: str, record: dict[str, Any]) -> None:
        self._write_ledger_entries([record if entry["cash_ledger_entry_id"] == entry_id else entry for entry in entries])

    def _find_bank_account(self, accounts: list[dict[str, Any]], lookup: str) -> dict[str, Any] | None:
        normalized = lookup.strip().lower()
        return next(
            (
                account
                for account in accounts
                if account["bank_account_id"].lower() == normalized or account["bank_account_code"].lower() == normalized
            ),
            None,
        )

    def _find_ledger_entry(self, entries: list[dict[str, Any]], lookup: str) -> dict[str, Any] | None:
        normalized = lookup.strip().lower()
        return next(
            (
                entry
                for entry in entries
                if entry["cash_ledger_entry_id"].lower() == normalized or entry["cash_entry_number"].lower() == normalized
            ),
            None,
        )

    def _new_bank_account(self, request: BankAccountCreateRequest) -> dict[str, Any]:
        parsed_opening_balance = self._parse_decimal(request.opening_balance)
        opening_balance = self._normalized_decimal_text(request.opening_balance)
        bank_account_code = request.bank_account_code.strip()
        return {
            "bank_account_id": self._bank_account_id(bank_account_code),
            "bank_account_code": bank_account_code,
            "bank_account_name": request.bank_account_name.strip(),
            "bank_name": request.bank_name.strip(),
            "account_type": request.account_type.strip(),
            "currency": request.currency.strip().upper(),
            "gl_account_code": request.gl_account_code.strip(),
            "status": request.status.strip() or "Draft",
            "opening_balance": opening_balance,
            "opening_balance_date": request.opening_balance_date.strip(),
            "current_balance": opening_balance if parsed_opening_balance is not None else "0.00",
            "last_activity_date": request.opening_balance_date.strip(),
            "masked_account_number": request.masked_account_number.strip(),
            "routing_reference": request.routing_reference.strip(),
            "notes": request.notes.strip(),
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": BANK_ACCOUNTS_WORKFLOW,
            "source_operation_id": "",
        }

    def _new_cash_ledger_entry(
        self,
        request: CashLedgerEntryCreateRequest,
        accounts: list[dict[str, Any]],
    ) -> dict[str, Any]:
        bank_account = self._resolve_bank_account(accounts, request.bank_account_id, request.bank_account_code)
        numbering = self.config_resolver_service.resolve_document_number(
            request.cash_entry_number,
            sequence_code=CASH_LEDGER_SEQUENCE_CODE,
            module="Cash Management",
            document_type="Cash Ledger Entry",
        )
        cash_entry_number = numbering["document_number"]
        currency = request.currency.strip().upper()
        record = {
            "cash_ledger_entry_id": self._cash_ledger_entry_id(cash_entry_number),
            "cash_entry_number": cash_entry_number,
            "bank_account_id": bank_account.get("bank_account_id", request.bank_account_id.strip()) if bank_account else request.bank_account_id.strip(),
            "bank_account_code": bank_account.get("bank_account_code", request.bank_account_code.strip()) if bank_account else request.bank_account_code.strip(),
            "transaction_date": request.transaction_date.strip(),
            "posting_date": request.posting_date.strip(),
            "period_id": request.period_id.strip(),
            "transaction_type": request.transaction_type.strip(),
            "direction": request.direction.strip(),
            "source_module": request.source_module.strip(),
            "source_document_type": request.source_document_type.strip(),
            "source_document_id": request.source_document_id.strip(),
            "payment_method": request.payment_method.strip(),
            "payment_reference": request.payment_reference.strip(),
            "currency": currency,
            "amount": self._format_decimal(self._parse_decimal(request.amount) or ZERO_MONEY),
            "debit_account_code": request.debit_account_code.strip(),
            "credit_account_code": request.credit_account_code.strip(),
            "status": "Draft",
            "reconciled_status": "Unreconciled",
            "memo": request.memo.strip(),
            "posted_at": "",
            "posted_by": "",
            "voided_at": "",
            "voided_by": "",
            "void_reason": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": CASH_LEDGER_WORKFLOW,
            "source_operation_id": "",
        }
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        return record

    def _resolve_bank_account(
        self,
        accounts: list[dict[str, Any]],
        bank_account_id: str,
        bank_account_code: str,
    ) -> dict[str, Any] | None:
        lookup = bank_account_id.strip() or bank_account_code.strip()
        if not lookup:
            return None
        return self._find_bank_account(accounts, lookup)

    def _validate_bank_account_create(
        self,
        record: dict[str, Any],
        accounts: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_bank_account(record)
        if record["bank_account_code"] and self._find_bank_account(accounts, record["bank_account_code"]):
            errors.append(validation_error(field="bank_account_code", code="duplicate", message="Bank account code must be unique.", value=record["bank_account_code"]))
        return errors

    def _validate_bank_account_update(
        self,
        record: dict[str, Any],
        _accounts: list[dict[str, Any]],
        current: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if current["status"] == "Closed":
            return [
                validation_error(
                    field="status",
                    code="closed_bank_account_locked",
                    message="Closed bank accounts are immutable.",
                    value=current["status"],
                )
            ]
        return self._validate_bank_account(record)

    def _validate_bank_account(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["bank_account_code", "bank_account_name", "account_type", "currency"]:
            if not str(record.get(field, "")).strip():
                errors.append(validation_error(field=field, code="required", message=f"{field.replace('_', ' ').title()} is required."))
        if record["account_type"] != "Petty Cash" and not record["bank_name"]:
            errors.append(validation_error(field="bank_name", code="required", message="Bank name is required unless account type is Petty Cash."))
        if record["account_type"] and record["account_type"] not in BANK_ACCOUNT_TYPES:
            errors.append(validation_error(field="account_type", code="unsupported_type", message="Bank account type is not supported.", value=record["account_type"]))
        errors.extend(self._validate_currency(record["currency"]))
        errors.extend(self._validate_bank_status(record["status"]))
        opening_balance = self._parse_decimal(record["opening_balance"])
        if opening_balance is None:
            errors.append(validation_error(field="opening_balance", code="invalid_amount", message="Opening balance must be numeric.", value=record["opening_balance"]))
        elif opening_balance != ZERO_MONEY and not record["opening_balance_date"]:
            errors.append(validation_error(field="opening_balance_date", code="required", message="Opening balance date is required when opening balance is non-zero."))
        if record["status"] == "Active" and not record["gl_account_code"]:
            errors.append(validation_error(field="gl_account_code", code="required", message="GL account code is required for Active bank accounts."))
        if record["gl_account_code"]:
            errors.extend(self._validate_active_posting_account(record["gl_account_code"], "gl_account_code"))
        return errors

    def _validate_bank_account_status_change(
        self,
        current: dict[str, Any],
        target_status: str,
    ) -> list[dict[str, Any]]:
        errors = self._validate_bank_status(target_status)
        if target_status == current["status"]:
            errors.append(validation_error(field="status", code="no_change", message="Target status must differ from current status.", value=target_status))
        if not errors and target_status not in BANK_ACCOUNT_TRANSITIONS.get(current["status"], set()):
            errors.append(validation_error(field="status", code="invalid_transition", message=f"Cannot transition bank account from {current['status']} to {target_status}.", value=target_status))
        if not errors and target_status == "Active":
            candidate = {**current, "status": target_status}
            errors.extend(self._validate_bank_account(candidate))
        return errors

    def _validate_bank_status(self, status: str) -> list[dict[str, Any]]:
        if status not in BANK_ACCOUNT_STATUSES:
            return [validation_error(field="status", code="unsupported_status", message="Status must be Draft, Active, Inactive, or Closed.", value=status)]
        return []

    def _validate_ledger_create(
        self,
        record: dict[str, Any],
        entries: list[dict[str, Any]],
        accounts: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_ledger_required(record)
        if record["cash_entry_number"] and self._find_ledger_entry(entries, record["cash_entry_number"]):
            errors.append(validation_error(field="cash_entry_number", code="duplicate", message="Cash entry number must be unique.", value=record["cash_entry_number"]))
        bank_account = self._find_bank_account(accounts, record["bank_account_id"] or record["bank_account_code"])
        if not bank_account:
            errors.append(validation_error(field="bank_account_id", code="not_found", message="Bank account must exist before cash ledger entry.", value=record["bank_account_id"] or record["bank_account_code"]))
        else:
            errors.extend(self._validate_ledger_currency(record, bank_account))
        errors.extend(self._validate_ledger_amount_and_codes(record))
        return errors

    def _validate_ledger_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        action: str,
        accounts: list[dict[str, Any]],
        request: CashLedgerEntryActionRequest,
    ) -> list[dict[str, Any]]:
        if action == "POST_CASH_LEDGER_ENTRY":
            return self._validate_ledger_post(current, record, accounts)
        if action == "VOID_CASH_LEDGER_ENTRY":
            errors = []
            if current["status"] != "Posted":
                errors.append(validation_error(field="status", code="not_posted", message="Only Posted cash ledger entries may be voided.", value=current["status"]))
            if not request.void_reason.strip():
                errors.append(validation_error(field="void_reason", code="required", message="Void reason is required."))
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.void_reason,
                    module="Cash Management",
                    workflow=CASH_LEDGER_WORKFLOW,
                    reason_type="Void",
                    field="void_reason",
                )
            )
            return errors
        return [validation_error(field="action", code="unsupported_action", message="Cash ledger action is not supported.", value=action)]

    def _validate_ledger_post(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        accounts: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = []
        if current["status"] != "Draft":
            errors.append(validation_error(field="status", code="immutable", message="Only Draft cash ledger entries may be posted.", value=current["status"]))
        bank_account = self._find_bank_account(accounts, record["bank_account_id"] or record["bank_account_code"])
        if not bank_account:
            errors.append(validation_error(field="bank_account_id", code="not_found", message="Bank account must exist before posting."))
        elif bank_account["status"] != "Active":
            errors.append(validation_error(field="bank_account_id", code="bank_account_not_active", message="Bank account must be Active for posting.", value=bank_account["status"]))
        for field in ["posting_date", "period_id"]:
            if not record.get(field):
                errors.append(validation_error(field=field, code="required", message=f"{field.replace('_', ' ').title()} is required for posting."))
        errors.extend(self._validate_ledger_amount_and_codes(record))
        if record.get("posting_date") and record.get("period_id"):
            open_period = self.fiscal_periods_service.get_open_posting_period(record["posting_date"])
            if not open_period:
                errors.append(validation_error(field="posting_date", code="posting_period_not_open", message="Posting date must fall within an Open fiscal period.", value=record["posting_date"]))
            elif open_period["period_id"] != record["period_id"]:
                errors.append(validation_error(field="period_id", code="period_mismatch", message="Period ID must match the Open posting period for the posting date.", value=record["period_id"]))
        return errors

    def _validate_ledger_required(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["cash_entry_number", "transaction_date", "transaction_type", "direction", "amount", "currency"]:
            if not str(record.get(field, "")).strip():
                errors.append(validation_error(field=field, code="required", message=f"{field.replace('_', ' ').title()} is required."))
        if not record["bank_account_id"] and not record["bank_account_code"]:
            errors.append(validation_error(field="bank_account_id", code="required", message="Bank account ID or bank account code is required."))
        if record["transaction_type"] and record["transaction_type"] not in CASH_TRANSACTION_TYPES:
            errors.append(validation_error(field="transaction_type", code="unsupported_type", message="Cash transaction type is not supported.", value=record["transaction_type"]))
        if record["direction"] and record["direction"] not in DIRECTIONS:
            errors.append(validation_error(field="direction", code="unsupported_direction", message="Direction must be Inflow or Outflow.", value=record["direction"]))
        if record["status"] not in CASH_LEDGER_STATUSES:
            errors.append(validation_error(field="status", code="unsupported_status", message="Status must be Draft, Posted, or Voided.", value=record["status"]))
        if record["reconciled_status"] not in RECONCILED_STATUSES:
            errors.append(validation_error(field="reconciled_status", code="unsupported_status", message="Reconciled status is not supported.", value=record["reconciled_status"]))
        errors.extend(self._validate_currency(record["currency"]))
        return errors

    def _validate_ledger_amount_and_codes(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        amount = self._parse_decimal(record["amount"])
        if amount is None or amount <= ZERO_MONEY:
            errors.append(validation_error(field="amount", code="invalid_amount", message="Amount must be greater than zero.", value=record["amount"]))
        for field in ["debit_account_code", "credit_account_code"]:
            if record.get(field):
                errors.extend(self._validate_active_posting_account(record[field], field))
        return errors

    def _validate_ledger_currency(
        self,
        record: dict[str, Any],
        bank_account: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if record["currency"] != bank_account["currency"]:
            return [
                validation_error(
                    field="currency",
                    code="currency_mismatch",
                    message="Cash ledger currency must match the bank account currency.",
                    value=record["currency"],
                )
            ]
        return []

    def _validate_currency(self, currency: str) -> list[dict[str, Any]]:
        if not currency or not CURRENCY_PATTERN.match(currency):
            return [validation_error(field="currency", code="invalid_currency", message="Currency must be a three-letter uppercase code.", value=currency)]
        return self.config_resolver_service.validate_active_currency(currency)

    def _validate_active_posting_account(self, account_code: str, field: str) -> list[dict[str, Any]]:
        account = next(
            (
                row
                for row in self.accounts_service.list_accounts()
                if row["account_code"].lower() == account_code.strip().lower()
            ),
            None,
        )
        if not account:
            return [validation_error(field=field, code="not_found", message="GL account code must exist.", value=account_code)]
        if account["status"] != "Active" or not account["is_posting_account"]:
            return [
                validation_error(
                    field=field,
                    code="not_active_posting_account",
                    message="GL account must be an Active posting account.",
                    value=account_code,
                )
            ]
        return []

    def _bank_preview(
        self,
        *,
        action: str,
        account: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        return build_preview_response(
            context=self._bank_context(action, account["bank_account_id"]),
            request_summary=request_summary,
            preview_payload={
                "bank_account": account,
                "status_before": status_before,
                "status_after": account["status"],
            },
            impact_summary={
                "records_to_write": 1 if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def _ledger_preview(
        self,
        *,
        action: str,
        entry: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        return build_preview_response(
            context=self._ledger_context(action, entry["cash_ledger_entry_id"]),
            request_summary=request_summary,
            preview_payload={
                "cash_ledger_entry": entry,
                "status_before": status_before,
                "status_after": entry["status"],
                "cash_effect": self._entry_cash_effect(entry) if entry["status"] == "Posted" else "0.00",
                "numbering_sequence": entry.get("_numbering_sequence", {}),
            },
            impact_summary={
                "records_to_write": 1 if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "cash_position": "will_update_on_post_or_void" if not validation_errors else "not_applicable",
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
            sequence_code=numbering.get("sequence_code", CASH_LEDGER_SEQUENCE_CODE),
            expected_document_number=numbering.get("document_number", ""),
            actor=actor,
            operation_id=operation_id,
            source_workflow=CASH_LEDGER_WORKFLOW,
        )

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _bank_context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Cash Management",
            workflow=BANK_ACCOUNTS_WORKFLOW,
            action=action,
            record_type="bank_account",
            record_id=record_id,
        )

    def _ledger_context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Cash Management",
            workflow=CASH_LEDGER_WORKFLOW,
            action=action,
            record_type="cash_ledger_entry",
            record_id=record_id,
        )

    def _matches_cash_position_filters(self, account: dict[str, Any], filters: CashPositionFilters) -> bool:
        if not filters.include_inactive and not filters.status and account["status"] != "Active":
            return False
        for field in ["bank_account_id", "bank_account_code", "currency", "account_type", "status"]:
            expected = str(getattr(filters, field, "") or "").strip()
            if expected and str(account.get(field, "")).lower() != expected.lower():
                return False
        return True

    def _cash_metrics(
        self,
        account: dict[str, Any],
        entries: list[dict[str, Any]],
        *,
        as_of: date | None,
    ) -> dict[str, Any]:
        opening_balance = self._parse_decimal(account["opening_balance"]) or ZERO_MONEY
        inflow_amount = ZERO_MONEY
        outflow_amount = ZERO_MONEY
        activity_count = 0
        unreconciled_count = 0
        last_activity = account.get("opening_balance_date", "")
        for entry in entries:
            if entry["bank_account_id"] != account["bank_account_id"] or entry["status"] != "Posted":
                continue
            posting_date = self._parse_date(entry["posting_date"] or entry["transaction_date"])
            if as_of and posting_date and posting_date > as_of:
                continue
            amount = self._parse_decimal(entry["amount"]) or ZERO_MONEY
            activity_count += 1
            if entry["direction"] == "Inflow":
                inflow_amount += amount
            else:
                outflow_amount += amount
            if entry["reconciled_status"] != "Reconciled":
                unreconciled_count += 1
            candidate_date = entry["posting_date"] or entry["transaction_date"]
            if candidate_date and candidate_date > last_activity:
                last_activity = candidate_date
        net_activity = inflow_amount - outflow_amount
        return {
            "opening_balance": opening_balance,
            "inflow_amount": inflow_amount,
            "outflow_amount": outflow_amount,
            "net_activity": net_activity,
            "cash_balance": opening_balance + net_activity,
            "activity_count": activity_count,
            "unreconciled_activity_count": unreconciled_count,
            "last_activity_date": last_activity,
        }

    def _cash_position_totals(self, rows: list[dict[str, Any]], filters: CashPositionFilters) -> dict[str, str]:
        currencies = {row["currency"] for row in rows if row["currency"]}
        return {
            "currency": filters.currency or (next(iter(currencies)) if len(currencies) == 1 else "Multiple" if currencies else ""),
            "total_opening_balance": self._sum_row_amounts(rows, "opening_balance"),
            "total_inflows": self._sum_row_amounts(rows, "inflow_amount"),
            "total_outflows": self._sum_row_amounts(rows, "outflow_amount"),
            "total_net_activity": self._sum_row_amounts(rows, "net_activity"),
            "total_cash_balance": self._sum_row_amounts(rows, "cash_balance"),
        }

    def _sum_row_amounts(self, rows: list[dict[str, Any]], field: str) -> str:
        return self._format_decimal(sum((self._parse_decimal(row[field]) or ZERO_MONEY for row in rows), ZERO_MONEY))

    def _with_refreshed_balance(
        self,
        account: dict[str, Any],
        entries: list[dict[str, Any]],
    ) -> dict[str, Any]:
        metrics = self._cash_metrics(account, entries, as_of=None)
        return {
            **account,
            "current_balance": self._format_decimal(metrics["cash_balance"]),
            "last_activity_date": metrics["last_activity_date"],
        }

    def _entry_cash_effect(self, entry: dict[str, Any]) -> str:
        amount = self._parse_decimal(entry["amount"]) or ZERO_MONEY
        return self._format_decimal(amount if entry["direction"] == "Inflow" else -amount)

    def _ap_payment_obligations(self) -> list[dict[str, Any]]:
        try:
            return self.payment_runs_service.list_cash_management_obligations()
        except (FileNotFoundError, ValueError):
            return []

    def _ar_unapplied_cash(self) -> dict[str, Any]:
        try:
            return self.cash_receipts_service.unapplied_cash()
        except (FileNotFoundError, ValueError):
            return {"unapplied_cash_amount": "0.00", "receipts": [], "count": 0}

    def _bank_account_id(self, bank_account_code: str) -> str:
        safe_code = "".join(ch if ch.isalnum() else "-" for ch in bank_account_code.upper()).strip("-")
        return f"BANK-{safe_code or 'ACCOUNT'}"

    def _cash_ledger_entry_id(self, cash_entry_number: str) -> str:
        safe_number = "".join(ch if ch.isalnum() else "-" for ch in cash_entry_number.upper()).strip("-")
        return f"CASH-{safe_number or 'ENTRY'}"

    def _ledger_action(self, action_key: str) -> str:
        action = action_key.strip().lower()
        if action == "post":
            return "POST_CASH_LEDGER_ENTRY"
        if action == "void":
            return "VOID_CASH_LEDGER_ENTRY"
        raise HTTPException(status_code=404, detail=f"Unsupported cash ledger action: {action_key}")

    def _filters_payload(self, filters: CashPositionFilters) -> dict[str, Any]:
        return {
            "as_of_date": filters.as_of_date,
            "bank_account_id": filters.bank_account_id,
            "bank_account_code": filters.bank_account_code,
            "currency": filters.currency,
            "account_type": filters.account_type,
            "status": filters.status,
            "include_inactive": filters.include_inactive,
            "include_zero_balance": filters.include_zero_balance,
        }

    def _bank_from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in BANK_ACCOUNT_FIELDS}

    def _ledger_from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in CASH_LEDGER_ENTRY_FIELDS}

    def _bank_to_csv(self, account: dict[str, Any]) -> dict[str, str]:
        return {field: str(account.get(field, "")) for field in BANK_ACCOUNT_FIELDS}

    def _ledger_to_csv(self, entry: dict[str, Any]) -> dict[str, str]:
        return {field: str(entry.get(field, "")) for field in CASH_LEDGER_ENTRY_FIELDS}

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
