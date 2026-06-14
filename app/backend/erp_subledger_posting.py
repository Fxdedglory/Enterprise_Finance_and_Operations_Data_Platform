"""Subledger-to-General-Ledger posting workbench service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.backend.erp_admin_config import AdminConfigService
from app.backend.erp_ap_invoices import AP_INVOICE_FIELDS, AP_INVOICE_LINE_FIELDS
from app.backend.erp_ar_invoices import AR_INVOICE_FIELDS, AR_INVOICE_LINE_FIELDS
from app.backend.erp_cash_management import CASH_LEDGER_ENTRY_FIELDS
from app.backend.erp_cash_receipts import CASH_RECEIPT_FIELDS
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_depreciation import DEPRECIATION_SCHEDULE_FIELDS
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS, FiscalPeriodsService
from app.backend.erp_fixed_asset_lifecycle import FIXED_ASSET_DISPOSAL_FIELDS
from app.backend.erp_fixed_assets import FIXED_ASSET_FIELDS
from app.backend.erp_inventory import ITEM_FIELDS
from app.backend.erp_inventory_transactions import (
    TRANSACTION_HEADER_FIELDS,
    TRANSACTION_LINE_FIELDS,
)
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS, JOURNAL_ENTRY_LINE_FIELDS
from app.backend.erp_payment_runs import PAYMENT_RUN_FIELDS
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

SUBLEDGER_POSTING_RUN_FIELDS = [
    "subledger_posting_run_id",
    "posting_run_number",
    "fiscal_year",
    "period_id",
    "period_number",
    "posting_date",
    "status",
    "source_document_count",
    "ready_document_count",
    "exception_document_count",
    "journal_count",
    "total_debit",
    "total_credit",
    "is_balanced",
    "posted_at",
    "posted_by",
    "voided_at",
    "voided_by",
    "void_reason",
    "notes",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

SUBLEDGER_POSTING_RUN_LINE_FIELDS = [
    "subledger_posting_run_line_id",
    "subledger_posting_run_id",
    "line_number",
    "source_module",
    "source_domain",
    "source_workflow",
    "source_document_type",
    "source_document_id",
    "source_document_number",
    "source_document_date",
    "source_document_status",
    "posting_date",
    "period_id",
    "debit_total",
    "credit_total",
    "is_balanced",
    "posting_status",
    "exception_count",
    "exception_summary",
    "journal_id",
    "journal_number",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_operation_id",
]

SUBLEDGER_GL_LINK_FIELDS = [
    "subledger_gl_link_id",
    "source_module",
    "source_domain",
    "source_workflow",
    "source_document_type",
    "source_document_id",
    "source_document_number",
    "subledger_posting_run_id",
    "journal_id",
    "journal_number",
    "posting_date",
    "period_id",
    "posted_at",
    "posted_by",
    "source_operation_id",
]

SUBLEDGER_POSTING_EXCEPTION_FIELDS = [
    "subledger_posting_exception_id",
    "subledger_posting_run_id",
    "source_document_type",
    "source_document_id",
    "source_document_number",
    "exception_code",
    "diagnostic_check_code",
    "remediation_template_available",
    "remediation_action_status",
    "severity",
    "exception_summary",
    "recommended_remediation",
    "created_at",
    "created_by",
    "source_workflow",
    "source_operation_id",
]

SOURCE_WORKFLOW = "Subledger Posting"
DEFAULT_ACTOR = "controller@example.com"
NUMBERING_SEQUENCE_CODE = "SUBLEDGER_POSTING_RUN"
ZERO_MONEY = Decimal("0.00")
HARD_ERROR = "Hard Error"
WARNING = "Warning"
RUN_MUTABLE_STATUSES = {"Ready", "Exception", "Draft"}
SUPPORTED_SOURCE_TYPES = {
    "AP Invoice",
    "AP Payment Run",
    "AR Invoice",
    "Cash Receipt",
    "Cash Ledger Entry",
    "Fixed Asset Depreciation Schedule",
    "Inventory Transaction",
    "Fixed Asset Disposal",
}
INVENTORY_TRANSACTION_TYPES = {"Receipt", "Issue", "Adjustment", "Transfer"}


class SubledgerSourceSelection(BaseModel):
    source_document_type: str = ""
    source_document_id: str = ""


class SubledgerPostingRunCreateRequest(BaseModel):
    posting_run_number: str = ""
    fiscal_year: str = ""
    period_id: str = ""
    posting_date: str = ""
    source_documents: list[SubledgerSourceSelection] = Field(default_factory=list)
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class SubledgerPostingRunActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    reason: str = ""


@dataclass(frozen=True)
class SourceDataset:
    source_module: str
    source_domain: str
    source_workflow: str
    source_document_type: str
    id_field: str
    number_field: str
    date_field: str
    status_field: str
    period_field: str
    amount_field: str


SOURCE_DATASETS = {
    "AP Invoice": SourceDataset(
        "ERP",
        "Accounts Payable",
        "AP Invoices",
        "AP Invoice",
        "ap_invoice_id",
        "invoice_number",
        "invoice_date",
        "status",
        "period_id",
        "total_amount",
    ),
    "AP Payment Run": SourceDataset(
        "ERP",
        "Accounts Payable",
        "Payment Runs",
        "AP Payment Run",
        "payment_run_id",
        "payment_run_number",
        "payment_date",
        "status",
        "",
        "total_payment_amount",
    ),
    "AR Invoice": SourceDataset(
        "ERP",
        "Accounts Receivable",
        "AR Invoices",
        "AR Invoice",
        "ar_invoice_id",
        "invoice_number",
        "invoice_date",
        "status",
        "period_id",
        "total_amount",
    ),
    "Cash Receipt": SourceDataset(
        "ERP",
        "Accounts Receivable",
        "Cash Receipts",
        "Cash Receipt",
        "cash_receipt_id",
        "receipt_number",
        "receipt_date",
        "status",
        "period_id",
        "applied_amount",
    ),
    "Cash Ledger Entry": SourceDataset(
        "ERP",
        "Cash Management",
        "Cash Ledger",
        "Cash Ledger Entry",
        "cash_ledger_entry_id",
        "cash_entry_number",
        "transaction_date",
        "status",
        "period_id",
        "amount",
    ),
    "Fixed Asset Depreciation Schedule": SourceDataset(
        "ERP",
        "Fixed Assets",
        "Depreciation Schedules",
        "Fixed Asset Depreciation Schedule",
        "depreciation_schedule_id",
        "schedule_number",
        "depreciation_start_date",
        "status",
        "period_id",
        "posted_depreciation_amount",
    ),
    "Inventory Transaction": SourceDataset(
        "ERP",
        "Inventory",
        "Inventory Transactions",
        "Inventory Transaction",
        "inventory_transaction_id",
        "transaction_number",
        "transaction_date",
        "status",
        "",
        "total_cost",
    ),
    "Fixed Asset Disposal": SourceDataset(
        "ERP",
        "Fixed Assets",
        "Asset Disposals",
        "Fixed Asset Disposal",
        "fixed_asset_disposal_id",
        "disposal_number",
        "disposal_date",
        "status",
        "period_id",
        "acquisition_cost",
    ),
}


class SubledgerPostingService:
    def __init__(
        self,
        *,
        runs_path: Path = ERP_DATA_ROOT / "subledger_posting_runs.csv",
        run_lines_path: Path = ERP_DATA_ROOT / "subledger_posting_run_lines.csv",
        links_path: Path = ERP_DATA_ROOT / "subledger_gl_links.csv",
        exceptions_path: Path = ERP_DATA_ROOT / "subledger_posting_exceptions.csv",
        journal_entries_path: Path = ERP_DATA_ROOT / "journal_entries.csv",
        journal_lines_path: Path = ERP_DATA_ROOT / "journal_entry_lines.csv",
        ap_invoices_path: Path = ERP_DATA_ROOT / "ap_invoices.csv",
        ap_invoice_lines_path: Path = ERP_DATA_ROOT / "ap_invoice_lines.csv",
        payment_runs_path: Path = ERP_DATA_ROOT / "payment_runs.csv",
        ar_invoices_path: Path = ERP_DATA_ROOT / "ar_invoices.csv",
        ar_invoice_lines_path: Path = ERP_DATA_ROOT / "ar_invoice_lines.csv",
        cash_receipts_path: Path = ERP_DATA_ROOT / "cash_receipts.csv",
        cash_ledger_entries_path: Path = ERP_DATA_ROOT / "cash_ledger_entries.csv",
        depreciation_schedules_path: Path = ERP_DATA_ROOT / "depreciation_schedules.csv",
        fixed_assets_path: Path = ERP_DATA_ROOT / "fixed_assets.csv",
        inventory_transactions_path: Path = ERP_DATA_ROOT / "inventory_transactions.csv",
        inventory_transaction_lines_path: Path = ERP_DATA_ROOT / "inventory_transaction_lines.csv",
        items_path: Path = ERP_DATA_ROOT / "items.csv",
        fixed_asset_disposals_path: Path = ERP_DATA_ROOT / "fixed_asset_disposals.csv",
        accounts_service: ChartOfAccountsService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        admin_config_service: AdminConfigService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.runs_path = runs_path
        self.run_lines_path = run_lines_path
        self.links_path = links_path
        self.exceptions_path = exceptions_path
        self.journal_entries_path = journal_entries_path
        self.journal_lines_path = journal_lines_path
        self.ap_invoices_path = ap_invoices_path
        self.ap_invoice_lines_path = ap_invoice_lines_path
        self.payment_runs_path = payment_runs_path
        self.ar_invoices_path = ar_invoices_path
        self.ar_invoice_lines_path = ar_invoice_lines_path
        self.cash_receipts_path = cash_receipts_path
        self.cash_ledger_entries_path = cash_ledger_entries_path
        self.depreciation_schedules_path = depreciation_schedules_path
        self.fixed_assets_path = fixed_assets_path
        self.inventory_transactions_path = inventory_transactions_path
        self.inventory_transaction_lines_path = inventory_transaction_lines_path
        self.items_path = items_path
        self.fixed_asset_disposals_path = fixed_asset_disposals_path
        self.accounts_service = accounts_service or ChartOfAccountsService()
        self.fiscal_periods_service = fiscal_periods_service or FiscalPeriodsService()
        self.admin_config_service = admin_config_service or AdminConfigService()
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            admin_config_service=self.admin_config_service,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_posting_files(self) -> None:
        if not self.runs_path.exists():
            write_erp_csv(self.runs_path, [], SUBLEDGER_POSTING_RUN_FIELDS)
        if not self.run_lines_path.exists():
            write_erp_csv(self.run_lines_path, [], SUBLEDGER_POSTING_RUN_LINE_FIELDS)
        if not self.links_path.exists():
            write_erp_csv(self.links_path, [], SUBLEDGER_GL_LINK_FIELDS)
        if not self.exceptions_path.exists():
            write_erp_csv(self.exceptions_path, [], SUBLEDGER_POSTING_EXCEPTION_FIELDS)
        if not self.journal_entries_path.exists():
            write_erp_csv(self.journal_entries_path, [], JOURNAL_ENTRY_FIELDS)
        if not self.journal_lines_path.exists():
            write_erp_csv(self.journal_lines_path, [], JOURNAL_ENTRY_LINE_FIELDS)

    def eligible_documents(
        self,
        *,
        source_module: str = "",
        source_document_type: str = "",
        fiscal_year: str = "",
        period_id: str = "",
        status: str = "",
        include_linked: bool = False,
    ) -> dict[str, Any]:
        self.ensure_posting_files()
        filters = {
            "source_module": source_module.strip(),
            "source_document_type": source_document_type.strip(),
            "fiscal_year": fiscal_year.strip(),
            "period_id": period_id.strip(),
            "status": status.strip(),
            "include_linked": include_linked,
        }
        documents = self._eligible_documents(filters)
        return {
            "status": "ok",
            "documents": documents,
            "count": len(documents),
            "filters_applied": filters,
        }

    def list_runs(self) -> dict[str, Any]:
        self.ensure_posting_files()
        runs = self._read_runs_without_mutation()
        return {"status": "ok", "runs": runs, "count": len(runs)}

    def get_run(self, run_id: str) -> dict[str, Any]:
        self.ensure_posting_files()
        runs = self._read_runs_without_mutation()
        run = self._find_run(runs, run_id)
        if not run:
            raise HTTPException(status_code=404, detail=f"Subledger posting run not found: {run_id}")
        lines = [line for line in self._read_run_lines_without_mutation() if line["subledger_posting_run_id"] == run["subledger_posting_run_id"]]
        exceptions = [item for item in self._read_exceptions_without_mutation() if item["subledger_posting_run_id"] == run["subledger_posting_run_id"]]
        links = [item for item in self._read_links_without_mutation() if item["subledger_posting_run_id"] == run["subledger_posting_run_id"]]
        return {**run, "lines": lines, "exceptions": exceptions, "links": links}

    def list_links(
        self,
        *,
        source_document_type: str = "",
        source_document_id: str = "",
    ) -> dict[str, Any]:
        self.ensure_posting_files()
        links = self._read_links_without_mutation()
        if source_document_type:
            links = [link for link in links if link["source_document_type"].lower() == source_document_type.lower()]
        if source_document_id:
            links = [link for link in links if link["source_document_id"].lower() == source_document_id.lower()]
        return {"status": "ok", "links": links, "count": len(links)}

    def list_exceptions(
        self,
        *,
        source_document_type: str = "",
        severity: str = "",
        run_id: str = "",
    ) -> dict[str, Any]:
        self.ensure_posting_files()
        exceptions = self._read_exceptions_without_mutation()
        if source_document_type:
            exceptions = [item for item in exceptions if item["source_document_type"].lower() == source_document_type.lower()]
        if severity:
            exceptions = [item for item in exceptions if item["severity"].lower() == severity.lower()]
        if run_id:
            exceptions = [item for item in exceptions if item["subledger_posting_run_id"].lower() == run_id.lower()]
        return {"status": "ok", "exceptions": exceptions, "count": len(exceptions)}

    def preview_create(self, request: SubledgerPostingRunCreateRequest) -> dict[str, Any]:
        preview = self._preview_create_payload(request)
        return build_preview_response(
            context=self._context("CREATE_SUBLEDGER_POSTING_RUN", preview["run"]["subledger_posting_run_id"]),
            request_summary=preview["request_summary"],
            preview_payload={
                "run": preview["run"],
                "lines": preview["lines"],
                "exceptions": preview["exceptions"],
                "journal_previews": preview["journal_previews"],
                "numbering_sequence": preview["numbering_sequence"],
                "approval_rule_applied": preview["approval_rule_applied"],
                "module_setting_applied": preview["module_setting_applied"],
            },
            impact_summary=self._impact_summary(preview["run"], preview["exceptions"], preview["journal_previews"]),
            validation_errors=preview["validation_errors"],
        )

    def commit_create(
        self,
        request: SubledgerPostingRunCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_SUBLEDGER_POSTING_RUN")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)
        timestamp = normalize_timestamp()
        actor = request.actor.strip() or DEFAULT_ACTOR
        run = {**preview["preview"]["run"]}
        lines = [{**line} for line in preview["preview"]["lines"]]
        exceptions = [{**item} for item in preview["preview"]["exceptions"]]
        context = self._context("CREATE_SUBLEDGER_POSTING_RUN", run["subledger_posting_run_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=run["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._run_result_summary(run, [], []),
            timestamp=timestamp,
        )
        operation_id = audit_event["operation_id"]
        self._stamp_records_for_create(run, lines, exceptions, timestamp, actor, operation_id)
        self._write_runs([*self._read_runs_without_mutation(), run])
        self._write_run_lines([*self._read_run_lines_without_mutation(), *lines])
        self._write_exceptions([*self._read_exceptions_without_mutation(), *exceptions])
        numbering = self._consume_numbering_sequence(preview, actor, operation_id)
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "run": run,
                "lines": lines,
                "exceptions": exceptions,
                "numbering_sequence": numbering,
            },
        )

    def preview_post(self, run_id: str, request: SubledgerPostingRunActionRequest) -> dict[str, Any]:
        preview = self._preview_post_payload(run_id, request)
        return build_preview_response(
            context=self._context("POST_SUBLEDGER_POSTING_RUN", preview["run"]["subledger_posting_run_id"]),
            request_summary=preview["request_summary"],
            preview_payload={
                "run": preview["run"],
                "lines": preview["lines"],
                "exceptions": preview["exceptions"],
                "journal_previews": preview["journal_previews"],
                "links": preview["links"],
            },
            impact_summary=self._impact_summary(preview["run"], preview["exceptions"], preview["journal_previews"]),
            validation_errors=preview["validation_errors"],
        )

    def commit_post(
        self,
        run_id: str,
        request: SubledgerPostingRunActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="POST_SUBLEDGER_POSTING_RUN")
        preview = self.preview_post(run_id, request)
        self._raise_for_invalid_preview(preview)
        timestamp = normalize_timestamp()
        actor = request.actor.strip() or DEFAULT_ACTOR
        current_runs = self._read_runs_without_mutation()
        current_run = self._find_run(current_runs, run_id)
        if not current_run:
            raise HTTPException(status_code=404, detail=f"Subledger posting run not found: {run_id}")
        run = {**preview["preview"]["run"]}
        lines = [{**line} for line in preview["preview"]["lines"]]
        links = [{**link} for link in preview["preview"]["links"]]
        journal_previews = [{**journal} for journal in preview["preview"]["journal_previews"]]
        context = self._context("POST_SUBLEDGER_POSTING_RUN", run["subledger_posting_run_id"])
        created_journals, created_lines = self._posted_journal_records(journal_previews, timestamp, actor)
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current_run["status"],
            status_after="Posted",
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._run_result_summary(run, created_journals, links),
            timestamp=timestamp,
        )
        operation_id = audit_event["operation_id"]
        for journal in created_journals:
            journal["source_operation_id"] = operation_id
        for line in created_lines:
            line["source_operation_id"] = operation_id
        for line in lines:
            if line["posting_status"] == "Ready":
                line["posting_status"] = "Posted"
            line["updated_at"] = timestamp
            line["updated_by"] = actor
            line["source_operation_id"] = operation_id
        for link in links:
            link["posted_at"] = timestamp
            link["posted_by"] = actor
            link["source_operation_id"] = operation_id
        run["status"] = "Posted"
        run["posted_at"] = timestamp
        run["posted_by"] = actor
        run["updated_at"] = timestamp
        run["updated_by"] = actor
        run["journal_count"] = str(len(created_journals))
        run["source_operation_id"] = operation_id

        self._replace_run(current_runs, current_run["subledger_posting_run_id"], run)
        current_lines = self._read_run_lines_without_mutation()
        self._replace_lines_for_run(current_lines, run["subledger_posting_run_id"], lines)
        self._write_journals([*self._read_journals_without_mutation(), *created_journals])
        self._write_journal_lines([*self._read_journal_lines_without_mutation(), *created_lines])
        self._write_links([*self._read_links_without_mutation(), *links])
        self._write_runs(current_runs)
        self._write_run_lines(current_lines)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={
                "run": run,
                "lines": lines,
                "links": links,
                "journals": created_journals,
            },
        )

    def preview_cancel(self, run_id: str, request: SubledgerPostingRunActionRequest) -> dict[str, Any]:
        self.ensure_posting_files()
        current = self._find_run(self._read_runs_without_mutation(), run_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Subledger posting run not found: {run_id}")
        validation_errors = self._validate_cancel(current)
        run = {
            **current,
            "status": "Canceled" if current["status"] != "Voided" else current["status"],
            "void_reason": request.reason.strip(),
        }
        lines = [
            {**line, "posting_status": "Skipped"}
            for line in self._read_run_lines_without_mutation()
            if line["subledger_posting_run_id"] == current["subledger_posting_run_id"]
        ]
        return build_preview_response(
            context=self._context("CANCEL_SUBLEDGER_POSTING_RUN", current["subledger_posting_run_id"]),
            request_summary={"run_id": run_id, **request.model_dump()},
            preview_payload={"run": run, "lines": lines},
            impact_summary={"status_after": run["status"], "skipped_line_count": len(lines)},
            validation_errors=validation_errors,
        )

    def commit_cancel(
        self,
        run_id: str,
        request: SubledgerPostingRunActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CANCEL_SUBLEDGER_POSTING_RUN")
        preview = self.preview_cancel(run_id, request)
        self._raise_for_invalid_preview(preview)
        timestamp = normalize_timestamp()
        actor = request.actor.strip() or DEFAULT_ACTOR
        current_runs = self._read_runs_without_mutation()
        current = self._find_run(current_runs, run_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Subledger posting run not found: {run_id}")
        run = {**preview["preview"]["run"], "voided_at": timestamp, "voided_by": actor, "updated_at": timestamp, "updated_by": actor}
        lines = [{**line, "updated_at": timestamp, "updated_by": actor} for line in preview["preview"]["lines"]]
        context = self._context("CANCEL_SUBLEDGER_POSTING_RUN", run["subledger_posting_run_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=run["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._run_result_summary(run, [], []),
            timestamp=timestamp,
        )
        run["source_operation_id"] = audit_event["operation_id"]
        for line in lines:
            line["source_operation_id"] = audit_event["operation_id"]
        self._replace_run(current_runs, current["subledger_posting_run_id"], run)
        current_lines = self._read_run_lines_without_mutation()
        self._replace_lines_for_run(current_lines, current["subledger_posting_run_id"], lines)
        self._write_runs(current_runs)
        self._write_run_lines(current_lines)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"run": run, "lines": lines},
        )

    def unposted_subledger_source_documents(self, fiscal_year: str = "", period_id: str = "") -> list[dict[str, Any]]:
        return self._eligible_documents(
            {
                "source_module": "",
                "source_document_type": "",
                "fiscal_year": fiscal_year.strip(),
                "period_id": period_id.strip(),
                "status": "",
                "include_linked": False,
            }
        )

    def subledger_posting_exceptions(self, fiscal_year: str = "", period_id: str = "") -> list[dict[str, Any]]:
        exceptions = self._read_exceptions_without_mutation()
        if not fiscal_year and not period_id:
            return exceptions
        runs = {
            run["subledger_posting_run_id"]: run
            for run in self._read_runs_without_mutation()
            if (not fiscal_year or run["fiscal_year"] == fiscal_year)
            and (not period_id or run["period_id"] == period_id)
        }
        return [item for item in exceptions if item["subledger_posting_run_id"] in runs]

    def subledger_posting_close_readiness_helper(self, fiscal_year: str = "", period_id: str = "") -> dict[str, Any]:
        documents = self.unposted_subledger_source_documents(fiscal_year, period_id)
        exceptions = self.subledger_posting_exceptions(fiscal_year, period_id)
        hard = [item for item in exceptions if item["severity"] == HARD_ERROR]
        exception_docs = {self._source_key(item["source_document_type"], item["source_document_id"]) for item in hard}
        unposted_hard = [doc for doc in documents if doc["posting_status"] == "Exception"]
        by_type: dict[str, int] = {}
        for document in documents:
            source_type = document.get("source_document_type", "") or "Unknown"
            by_type[source_type] = by_type.get(source_type, 0) + 1
        return {
            "fiscal_year": fiscal_year,
            "period_id": period_id,
            "unposted_document_count": len(documents),
            "ready_document_count": sum(1 for doc in documents if doc["posting_status"] == "Ready"),
            "skipped_document_count": sum(1 for doc in documents if doc["posting_status"] == "Skipped"),
            "exception_document_count": len(exception_docs) + len(unposted_hard),
            "hard_exception_count": len(hard) + sum(int(doc["exception_count"]) for doc in unposted_hard),
            "unposted_by_type": [
                {"source_document_type": source_type, "count": count}
                for source_type, count in sorted(by_type.items())
            ],
            "documents": documents,
            "exceptions": exceptions,
        }

    def _preview_create_payload(self, request: SubledgerPostingRunCreateRequest) -> dict[str, Any]:
        self.ensure_posting_files()
        numbering = self.config_resolver_service.resolve_document_number(
            request.posting_run_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="General Ledger",
            document_type="Subledger Posting Run",
        )
        request_summary = {
            "posting_run_number": numbering["document_number"],
            "fiscal_year": request.fiscal_year.strip(),
            "period_id": request.period_id.strip(),
            "posting_date": request.posting_date.strip(),
            "source_documents": [item.model_dump() for item in request.source_documents],
            "notes": request.notes.strip(),
            "actor": request.actor.strip() or DEFAULT_ACTOR,
        }
        validation_errors = self._validate_run_request(request_summary)
        period = self._find_period(request_summary["fiscal_year"], request_summary["period_id"])
        documents, document_errors = self._selected_documents(request_summary)
        validation_errors.extend(document_errors)
        run_id = self._run_id(request_summary["posting_run_number"])
        lines: list[dict[str, Any]] = []
        exceptions: list[dict[str, Any]] = []
        journal_previews: list[dict[str, Any]] = []
        total_debit = ZERO_MONEY
        total_credit = ZERO_MONEY
        for index, document in enumerate(documents, start=1):
            accounting = self._accounting_for_document(document)
            source_exceptions = accounting["exceptions"]
            debit_total = self._sum_journal_lines(accounting["journal_lines"], "debit")
            credit_total = self._sum_journal_lines(accounting["journal_lines"], "credit")
            posting_status = self._posting_status_for_accounting(accounting)
            if posting_status == "Ready":
                total_debit += debit_total
                total_credit += credit_total
                journal_previews.append(self._journal_preview(run_id, index, request_summary, document, accounting["journal_lines"]))
            lines.append(
                self._run_line_record(
                    run_id,
                    index,
                    document,
                    debit_total,
                    credit_total,
                    posting_status,
                    source_exceptions,
                    request_summary["actor"],
                )
            )
            exceptions.extend(
                self._exception_record(run_id, document, item, request_summary["actor"])
                for item in source_exceptions
            )
        hard_exception_count = sum(1 for item in exceptions if item["severity"] == HARD_ERROR)
        status = "Exception" if hard_exception_count else "Ready"
        run = self._run_record(
            request_summary,
            period,
            run_id,
            status,
            source_document_count=len(documents),
            ready_document_count=sum(1 for line in lines if line["posting_status"] == "Ready"),
            exception_document_count=sum(1 for line in lines if line["posting_status"] == "Exception"),
            journal_count=0,
            total_debit=total_debit,
            total_credit=total_credit,
        )
        return {
            "request_summary": request_summary,
            "run": run,
            "lines": lines,
            "exceptions": exceptions,
            "journal_previews": journal_previews,
            "numbering_sequence": numbering["numbering_sequence"],
            "approval_rule_applied": self.config_resolver_service.approval_rule_applied(
                module="General Ledger",
                workflow=SOURCE_WORKFLOW,
                amount=self._format_money(total_debit),
                currency="",
            ),
            "module_setting_applied": self.config_resolver_service.module_setting_applied(
                "General Ledger",
                "require_subledger_posting_before_close",
                default=True,
            ),
            "validation_errors": validation_errors,
        }

    def _preview_post_payload(self, run_id: str, request: SubledgerPostingRunActionRequest) -> dict[str, Any]:
        self.ensure_posting_files()
        current = self._find_run(self._read_runs_without_mutation(), run_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Subledger posting run not found: {run_id}")
        request_summary = {"run_id": run_id, **request.model_dump()}
        validation_errors = self._validate_post_run(current)
        documents, document_errors = self._documents_for_run(current)
        validation_errors.extend(document_errors)
        lines: list[dict[str, Any]] = []
        exceptions: list[dict[str, Any]] = []
        journal_previews: list[dict[str, Any]] = []
        links: list[dict[str, Any]] = []
        total_debit = ZERO_MONEY
        total_credit = ZERO_MONEY
        for index, document in enumerate(documents, start=1):
            accounting = self._accounting_for_document(document)
            source_exceptions = accounting["exceptions"]
            debit_total = self._sum_journal_lines(accounting["journal_lines"], "debit")
            credit_total = self._sum_journal_lines(accounting["journal_lines"], "credit")
            posting_status = self._posting_status_for_accounting(accounting)
            journal_preview = None
            if posting_status == "Ready":
                total_debit += debit_total
                total_credit += credit_total
                journal_preview = self._journal_preview(current["subledger_posting_run_id"], index, current, document, accounting["journal_lines"])
                journal_previews.append(journal_preview)
            if posting_status in {"Ready", "Skipped"}:
                links.append(self._link_record(current["subledger_posting_run_id"], document, journal_preview, current))
            lines.append(
                self._run_line_record(
                    current["subledger_posting_run_id"],
                    index,
                    document,
                    debit_total,
                    credit_total,
                    posting_status,
                    source_exceptions,
                    request.actor.strip() or DEFAULT_ACTOR,
                    journal=journal_preview,
                )
            )
            exceptions.extend(
                self._exception_record(current["subledger_posting_run_id"], document, item, request.actor.strip() or DEFAULT_ACTOR)
                for item in source_exceptions
            )
        if any(item["severity"] == HARD_ERROR for item in exceptions):
            validation_errors.append(
                validation_error(
                    field="exceptions",
                    code="hard_errors_present",
                    message="Posting run cannot be posted while Hard Error exceptions exist.",
                    value=sum(1 for item in exceptions if item["severity"] == HARD_ERROR),
                )
            )
        run = {
            **current,
            "source_document_count": str(len(documents)),
            "ready_document_count": str(sum(1 for line in lines if line["posting_status"] == "Ready")),
            "exception_document_count": str(sum(1 for line in lines if line["posting_status"] == "Exception")),
            "journal_count": str(len(journal_previews)),
            "total_debit": self._format_money(total_debit),
            "total_credit": self._format_money(total_credit),
            "is_balanced": str(total_debit == total_credit).lower(),
        }
        return {
            "request_summary": request_summary,
            "run": run,
            "lines": lines,
            "exceptions": exceptions,
            "journal_previews": journal_previews,
            "links": links,
            "validation_errors": validation_errors,
        }

    def _eligible_documents(self, filters: dict[str, Any]) -> list[dict[str, Any]]:
        links_by_source = self._links_by_source()
        documents = []
        for document in self._source_documents():
            source_key = self._source_key(document["source_document_type"], document["source_document_id"])
            link = links_by_source.get(source_key)
            document = {
                **document,
                "is_linked": link is not None,
                "linked_journal_id": link.get("journal_id", "") if link else "",
                "linked_journal_number": link.get("journal_number", "") if link else "",
            }
            if not filters.get("include_linked") and document["is_linked"]:
                continue
            if filters["source_module"] and document["source_domain"].lower() != filters["source_module"].lower():
                continue
            if filters["source_document_type"] and document["source_document_type"].lower() != filters["source_document_type"].lower():
                continue
            if filters["period_id"] and document["period_id"].lower() != filters["period_id"].lower():
                continue
            if filters["status"] and document["source_document_status"].lower() != filters["status"].lower():
                continue
            if filters["fiscal_year"]:
                period = self._find_period(filters["fiscal_year"], document["period_id"])
                if not period:
                    continue
            accounting = self._accounting_for_document(document)
            hard_errors = [item for item in accounting["exceptions"] if item["severity"] == HARD_ERROR]
            posting_status = self._posting_status_for_accounting(accounting)
            diagnostic_codes = [item.get("diagnostic_check_code", "") for item in accounting["exceptions"] if item.get("diagnostic_check_code")]
            posting_rule_lookup = self._posting_rule_lookup_for_document(document)
            documents.append(
                {
                    **document,
                    "debit_total": self._format_money(self._sum_journal_lines(accounting["journal_lines"], "debit")),
                    "credit_total": self._format_money(self._sum_journal_lines(accounting["journal_lines"], "credit")),
                    "is_balanced": str((posting_status == "Skipped") or (not hard_errors and self._journal_balanced(accounting["journal_lines"]))).lower(),
                    "posting_status": posting_status,
                    "exception_count": len(accounting["exceptions"]),
                    "exception_summary": "; ".join(item["exception_summary"] for item in accounting["exceptions"]),
                    "diagnostic_check_codes": ", ".join(diagnostic_codes),
                    "posting_rule_resolver": posting_rule_lookup,
                    "posting_rule_status": (
                        "Configured" if posting_rule_lookup.get("configured") else "Not Configured"
                    ),
                    "remediation_template_available": str(any(self._remediation_template_available(code) for code in diagnostic_codes)).lower(),
                    "remediation_status": "Template Available" if any(self._remediation_template_available(code) for code in diagnostic_codes) else "No Template",
                }
            )
        return sorted(documents, key=lambda item: (item["source_document_type"], item["source_document_number"]))

    def _source_documents(self) -> list[dict[str, Any]]:
        return [
            *self._ap_invoice_documents(),
            *self._payment_run_documents(),
            *self._ar_invoice_documents(),
            *self._cash_receipt_documents(),
            *self._cash_ledger_documents(),
            *self._depreciation_schedule_documents(),
            *self._inventory_transaction_documents(),
            *self._fixed_asset_disposal_documents(),
        ]

    def _ap_invoice_documents(self) -> list[dict[str, Any]]:
        return [
            self._source_document(SOURCE_DATASETS["AP Invoice"], row)
            for row in self._read_source_rows(self.ap_invoices_path, AP_INVOICE_FIELDS)
            if row["status"] == "Posted"
        ]

    def _payment_run_documents(self) -> list[dict[str, Any]]:
        documents = []
        dataset = SOURCE_DATASETS["AP Payment Run"]
        for row in self._read_source_rows(self.payment_runs_path, PAYMENT_RUN_FIELDS):
            if row["status"] != "Paid":
                continue
            document = self._source_document(dataset, row)
            period = self._period_for_date(row["payment_date"])
            document["period_id"] = period.get("period_id", "")
            document["period_number"] = period.get("period_number", "")
            documents.append(document)
        return documents

    def _ar_invoice_documents(self) -> list[dict[str, Any]]:
        return [
            self._source_document(SOURCE_DATASETS["AR Invoice"], row)
            for row in self._read_source_rows(self.ar_invoices_path, AR_INVOICE_FIELDS)
            if row["status"] == "Posted"
        ]

    def _cash_receipt_documents(self) -> list[dict[str, Any]]:
        return [
            self._source_document(SOURCE_DATASETS["Cash Receipt"], row)
            for row in self._read_source_rows(self.cash_receipts_path, CASH_RECEIPT_FIELDS)
            if row["status"] == "Posted"
        ]

    def _cash_ledger_documents(self) -> list[dict[str, Any]]:
        return [
            self._source_document(SOURCE_DATASETS["Cash Ledger Entry"], row)
            for row in self._read_source_rows(self.cash_ledger_entries_path, CASH_LEDGER_ENTRY_FIELDS)
            if row["status"] == "Posted"
        ]

    def _depreciation_schedule_documents(self) -> list[dict[str, Any]]:
        return [
            self._source_document(SOURCE_DATASETS["Fixed Asset Depreciation Schedule"], row)
            for row in self._read_source_rows(self.depreciation_schedules_path, DEPRECIATION_SCHEDULE_FIELDS)
            if row["status"] == "Posted"
        ]

    def _inventory_transaction_documents(self) -> list[dict[str, Any]]:
        documents = []
        dataset = SOURCE_DATASETS["Inventory Transaction"]
        for row in self._read_source_rows(self.inventory_transactions_path, TRANSACTION_HEADER_FIELDS):
            if row["status"] != "Posted" or row["transaction_type"] not in INVENTORY_TRANSACTION_TYPES:
                continue
            document = self._source_document(dataset, row)
            if not document["period_id"]:
                continue
            documents.append(document)
        return documents

    def _fixed_asset_disposal_documents(self) -> list[dict[str, Any]]:
        return [
            self._source_document(SOURCE_DATASETS["Fixed Asset Disposal"], row)
            for row in self._read_source_rows(self.fixed_asset_disposals_path, FIXED_ASSET_DISPOSAL_FIELDS)
            if row["status"] == "Posted"
        ]

    def _source_document(self, dataset: SourceDataset, row: dict[str, Any]) -> dict[str, Any]:
        period_id = row.get(dataset.period_field, "") if dataset.period_field else ""
        period = self._period_by_id(period_id) if period_id else self._period_for_date(row.get(dataset.date_field, ""))
        return {
            "source_module": dataset.source_module,
            "source_domain": dataset.source_domain,
            "source_workflow": dataset.source_workflow,
            "source_document_type": dataset.source_document_type,
            "source_document_id": row.get(dataset.id_field, ""),
            "source_document_number": row.get(dataset.number_field, ""),
            "source_document_date": row.get(dataset.date_field, ""),
            "source_document_status": row.get(dataset.status_field, ""),
            "posting_date": row.get("posting_date", "") or row.get(dataset.date_field, ""),
            "period_id": period_id or period.get("period_id", ""),
            "period_number": period.get("period_number", ""),
            "amount": row.get(dataset.amount_field, ""),
            "currency": row.get("currency", ""),
            "raw": row,
        }

    def _accounting_for_document(self, document: dict[str, Any]) -> dict[str, Any]:
        doc_type = document["source_document_type"]
        if doc_type == "AP Invoice":
            return self._ap_invoice_accounting(document)
        if doc_type == "AP Payment Run":
            return self._payment_run_accounting(document)
        if doc_type == "AR Invoice":
            return self._ar_invoice_accounting(document)
        if doc_type == "Cash Receipt":
            return self._cash_receipt_accounting(document)
        if doc_type == "Cash Ledger Entry":
            return self._cash_ledger_accounting(document)
        if doc_type == "Fixed Asset Depreciation Schedule":
            return self._depreciation_accounting(document)
        if doc_type == "Inventory Transaction":
            return self._inventory_transaction_accounting(document)
        if doc_type == "Fixed Asset Disposal":
            return self._fixed_asset_disposal_accounting(document)
        return {"journal_lines": [], "exceptions": [self._exception("unsupported_source_type", HARD_ERROR, "Source document type is not supported.", "Select a supported source document type.")]}

    def _ap_invoice_accounting(self, document: dict[str, Any]) -> dict[str, Any]:
        invoice_id = document["source_document_id"]
        lines = [row for row in self._read_source_rows(self.ap_invoice_lines_path, AP_INVOICE_LINE_FIELDS) if row["ap_invoice_id"] == invoice_id]
        exceptions = []
        journal_lines = []
        for line in lines:
            amount = self._parse_money(line.get("line_amount"))
            account = line.get("gl_account_code", "")
            exceptions.extend(self._account_exceptions(account, document, "line GL account"))
            if amount > ZERO_MONEY and account:
                journal_lines.append(self._journal_line(account, amount, ZERO_MONEY, line.get("department", ""), line.get("project", ""), f"AP Invoice {document['source_document_number']} line {line.get('line_number', '')}"))
        if not lines:
            exceptions.append(self._exception("missing_invoice_lines", HARD_ERROR, "AP invoice has no accounting lines.", "Add invoice lines with GL account codes."))
        line_total = self._sum_journal_lines(journal_lines, "debit")
        invoice_total = self._parse_money(document["raw"].get("total_amount"))
        if invoice_total != line_total:
            exceptions.append(self._exception("distribution_total_mismatch", HARD_ERROR, "AP invoice line distributions do not equal the invoice total.", "Add supported tax/shipping distributions or correct invoice lines."))
        rule = self._posting_rule("Accounts Payable", "AP Invoice")
        liability_account = rule.get("credit_account_code", "") if rule else ""
        if not rule:
            exceptions.append(self._exception("missing_posting_rule", HARD_ERROR, "AP liability posting rule is missing.", "Create an Active Accounts Payable/AP Invoice posting rule."))
        exceptions.extend(self._account_exceptions(liability_account, document, "AP liability account"))
        if line_total > ZERO_MONEY and liability_account:
            journal_lines.append(self._journal_line(liability_account, ZERO_MONEY, line_total, "", "", f"AP liability for invoice {document['source_document_number']}"))
        exceptions.extend(self._balanced_exceptions(journal_lines))
        return {"journal_lines": journal_lines, "exceptions": exceptions}

    def _payment_run_accounting(self, document: dict[str, Any]) -> dict[str, Any]:
        amount = self._parse_money(document["raw"].get("total_payment_amount"))
        exceptions = []
        if amount <= ZERO_MONEY:
            exceptions.append(self._exception("invalid_payment_amount", HARD_ERROR, "AP payment run amount must be positive.", "Correct the payment run amount before posting."))
        rule = self._posting_rule("Accounts Payable", "AP Payment Run")
        debit_account = rule.get("debit_account_code", "") if rule else ""
        credit_account = rule.get("credit_account_code", "") if rule else ""
        if not rule:
            exceptions.append(self._exception("missing_posting_rule", HARD_ERROR, "AP payment posting rule is missing.", "Create an Active Accounts Payable/AP Payment Run posting rule."))
        exceptions.extend(self._account_exceptions(debit_account, document, "AP liability account"))
        exceptions.extend(self._account_exceptions(credit_account, document, "cash account"))
        journal_lines = []
        if amount > ZERO_MONEY and debit_account and credit_account:
            journal_lines.append(self._journal_line(debit_account, amount, ZERO_MONEY, "", "", f"AP payment run {document['source_document_number']}"))
            journal_lines.append(self._journal_line(credit_account, ZERO_MONEY, amount, "", "", f"Cash for AP payment run {document['source_document_number']}"))
        exceptions.extend(self._balanced_exceptions(journal_lines))
        return {"journal_lines": journal_lines, "exceptions": exceptions}

    def _ar_invoice_accounting(self, document: dict[str, Any]) -> dict[str, Any]:
        invoice_id = document["source_document_id"]
        lines = [row for row in self._read_source_rows(self.ar_invoice_lines_path, AR_INVOICE_LINE_FIELDS) if row["ar_invoice_id"] == invoice_id]
        exceptions = []
        journal_lines = []
        for line in lines:
            amount = self._parse_money(line.get("line_amount"))
            account = line.get("revenue_account_code", "")
            exceptions.extend(self._account_exceptions(account, document, "revenue account"))
            if amount > ZERO_MONEY and account:
                journal_lines.append(self._journal_line(account, ZERO_MONEY, amount, line.get("department", ""), line.get("project", ""), f"AR Invoice {document['source_document_number']} line {line.get('line_number', '')}"))
        if not lines:
            exceptions.append(self._exception("missing_invoice_lines", HARD_ERROR, "AR invoice has no revenue lines.", "Add AR invoice lines with revenue account codes."))
        line_total = self._sum_journal_lines(journal_lines, "credit")
        invoice_total = self._parse_money(document["raw"].get("total_amount"))
        if invoice_total != line_total:
            exceptions.append(self._exception("distribution_total_mismatch", HARD_ERROR, "AR invoice revenue lines do not equal the invoice total.", "Add supported discount/tax/shipping distributions or correct invoice lines."))
        rule = self._posting_rule("Accounts Receivable", "AR Invoice")
        control_account = rule.get("debit_account_code", "") if rule else ""
        if not rule:
            exceptions.append(self._exception("missing_posting_rule", HARD_ERROR, "AR control posting rule is missing.", "Create an Active Accounts Receivable/AR Invoice posting rule."))
        exceptions.extend(self._account_exceptions(control_account, document, "AR control account"))
        if line_total > ZERO_MONEY and control_account:
            journal_lines.insert(0, self._journal_line(control_account, line_total, ZERO_MONEY, "", "", f"AR control for invoice {document['source_document_number']}"))
        exceptions.extend(self._balanced_exceptions(journal_lines))
        return {"journal_lines": journal_lines, "exceptions": exceptions}

    def _cash_receipt_accounting(self, document: dict[str, Any]) -> dict[str, Any]:
        applied_amount = self._parse_money(document["raw"].get("applied_amount"))
        unapplied_amount = self._parse_money(document["raw"].get("unapplied_amount"))
        exceptions = []
        if applied_amount <= ZERO_MONEY:
            exceptions.append(self._exception("missing_applied_cash", HARD_ERROR, "Cash receipt has no applied amount to post to AR.", "Apply the receipt to invoices or configure unapplied cash posting in a later sprint."))
        if unapplied_amount > ZERO_MONEY:
            exceptions.append(self._exception("unapplied_cash_not_posted", WARNING, "Unapplied cash is not posted by this sprint's workbench.", "Apply cash to invoices or add an unapplied cash posting rule in a later sprint."))
        rule = self._posting_rule("Accounts Receivable", "Cash Receipt")
        cash_account = rule.get("debit_account_code", "") if rule else ""
        ar_account = rule.get("credit_account_code", "") if rule else ""
        if not rule:
            exceptions.append(self._exception("missing_posting_rule", HARD_ERROR, "Cash receipt posting rule is missing.", "Create an Active Accounts Receivable/Cash Receipt posting rule."))
        exceptions.extend(self._account_exceptions(cash_account, document, "cash account"))
        exceptions.extend(self._account_exceptions(ar_account, document, "AR control account"))
        journal_lines = []
        if applied_amount > ZERO_MONEY and cash_account and ar_account:
            journal_lines.append(self._journal_line(cash_account, applied_amount, ZERO_MONEY, "", "", f"Cash receipt {document['source_document_number']}"))
            journal_lines.append(self._journal_line(ar_account, ZERO_MONEY, applied_amount, "", "", f"AR settlement for receipt {document['source_document_number']}"))
        exceptions.extend(self._balanced_exceptions(journal_lines))
        return {"journal_lines": journal_lines, "exceptions": exceptions}

    def _cash_ledger_accounting(self, document: dict[str, Any]) -> dict[str, Any]:
        row = document["raw"]
        amount = self._parse_money(row.get("amount"))
        debit_account = row.get("debit_account_code", "")
        credit_account = row.get("credit_account_code", "")
        exceptions = []
        if amount <= ZERO_MONEY:
            exceptions.append(self._exception("invalid_cash_amount", HARD_ERROR, "Cash ledger entry amount must be positive.", "Correct the cash ledger amount before posting."))
        exceptions.extend(self._account_exceptions(debit_account, document, "cash ledger debit account"))
        exceptions.extend(self._account_exceptions(credit_account, document, "cash ledger credit account"))
        journal_lines = []
        if amount > ZERO_MONEY and debit_account and credit_account:
            journal_lines.append(self._journal_line(debit_account, amount, ZERO_MONEY, "", "", f"Cash ledger entry {document['source_document_number']}"))
            journal_lines.append(self._journal_line(credit_account, ZERO_MONEY, amount, "", "", f"Cash ledger entry {document['source_document_number']}"))
        exceptions.extend(self._balanced_exceptions(journal_lines))
        return {"journal_lines": journal_lines, "exceptions": exceptions}

    def _depreciation_accounting(self, document: dict[str, Any]) -> dict[str, Any]:
        schedule = document["raw"]
        asset = self._asset_by_id().get(schedule.get("asset_id", ""))
        amount = self._parse_money(schedule.get("posted_depreciation_amount") or schedule.get("scheduled_depreciation_amount"))
        exceptions = []
        if amount <= ZERO_MONEY:
            exceptions.append(self._exception("invalid_depreciation_amount", HARD_ERROR, "Posted depreciation amount must be positive.", "Regenerate or correct the depreciation schedule."))
        rule = self._posting_rule("Fixed Assets", "Depreciation Schedule")
        debit_account = (asset or {}).get("depreciation_expense_account_code", "") or (rule or {}).get("debit_account_code", "")
        credit_account = (asset or {}).get("accumulated_depreciation_account_code", "") or (rule or {}).get("credit_account_code", "")
        if not asset:
            exceptions.append(self._exception("missing_asset", HARD_ERROR, "Depreciation schedule asset was not found.", "Restore the fixed asset record before posting depreciation."))
        exceptions.extend(self._account_exceptions(debit_account, document, "depreciation expense account"))
        exceptions.extend(self._account_exceptions(credit_account, document, "accumulated depreciation account"))
        journal_lines = []
        if amount > ZERO_MONEY and debit_account and credit_account:
            journal_lines.append(self._journal_line(debit_account, amount, ZERO_MONEY, (asset or {}).get("department", ""), "", f"Depreciation schedule {document['source_document_number']}"))
            journal_lines.append(self._journal_line(credit_account, ZERO_MONEY, amount, (asset or {}).get("department", ""), "", f"Accumulated depreciation for {document['source_document_number']}"))
        exceptions.extend(self._balanced_exceptions(journal_lines))
        return {"journal_lines": journal_lines, "exceptions": exceptions}

    def _inventory_transaction_accounting(self, document: dict[str, Any]) -> dict[str, Any]:
        transaction = document["raw"]
        transaction_type = transaction.get("transaction_type", "")
        lines = [
            row
            for row in self._read_source_rows(self.inventory_transaction_lines_path, TRANSACTION_LINE_FIELDS)
            if row["inventory_transaction_id"] == document["source_document_id"]
        ]
        exceptions = []
        journal_lines = []
        if transaction_type not in INVENTORY_TRANSACTION_TYPES:
            exceptions.append(self._exception("unsupported_inventory_transaction_type", HARD_ERROR, "Inventory transaction type is not supported for Subledger Posting.", "Use Receipt, Issue, Adjustment, or Transfer."))
        if not lines:
            exceptions.append(self._exception("missing_inventory_transaction_lines", HARD_ERROR, "Inventory transaction has no lines.", "Add transaction lines before posting to General Ledger."))

        if transaction_type == "Transfer":
            return self._inventory_transfer_accounting(document, lines, exceptions)

        for line in lines:
            item = self._item_for_line(line)
            amount = self._parse_money(line.get("total_cost"))
            memo_suffix = f"Inventory {transaction_type} {document['source_document_number']} line {line.get('line_number', '')}"
            if not item:
                exceptions.append(self._exception("missing_item", HARD_ERROR, "Inventory transaction item was not found.", "Restore the item master record before posting."))
                continue
            if not self._truthy(item.get("track_inventory", "")):
                exceptions.append(self._exception("non_inventory_tracked_item", HARD_ERROR, f"Item {item.get('item_number', '')} is not inventory-tracked.", "Use only inventory-tracked items for inventory GL posting."))
            if amount <= ZERO_MONEY:
                exceptions.append(self._exception("invalid_inventory_cost", HARD_ERROR, "Inventory transaction line cost must be positive.", "Correct quantity, unit cost, or total cost before posting."))
                continue

            inventory_account = item.get("inventory_asset_account_code", "")
            default_purchase_account = item.get("default_purchase_account_code", "")
            cogs_account = item.get("cogs_account_code", "")
            debit_account = ""
            credit_account = ""
            if transaction_type == "Receipt":
                rule = self._posting_rule("Inventory", "Inventory Receipt") or self._posting_rule("Inventory", "Inventory Transactions")
                debit_account = inventory_account or (rule or {}).get("debit_account_code", "")
                credit_account = (rule or {}).get("credit_account_code", "") or default_purchase_account
            elif transaction_type == "Issue":
                rule = self._posting_rule("Inventory", "Inventory Issue") or self._posting_rule("Inventory", "Inventory Transactions")
                debit_account = (rule or {}).get("debit_account_code", "") or cogs_account
                credit_account = inventory_account or (rule or {}).get("credit_account_code", "")
            elif transaction_type == "Adjustment":
                direction = line.get("movement_direction", "")
                if direction == "Increase":
                    rule = self._posting_rule("Inventory", "Inventory Adjustment Increase") or self._posting_rule("Inventory", "Inventory Adjustment")
                    debit_account = inventory_account or (rule or {}).get("debit_account_code", "")
                    credit_account = (rule or {}).get("credit_account_code", "") or default_purchase_account
                elif direction == "Decrease":
                    rule = self._posting_rule("Inventory", "Inventory Adjustment Decrease") or self._posting_rule("Inventory", "Inventory Adjustment")
                    debit_account = (rule or {}).get("debit_account_code", "") or cogs_account
                    credit_account = inventory_account or (rule or {}).get("credit_account_code", "")
                else:
                    exceptions.append(self._exception("unsupported_adjustment_direction", HARD_ERROR, "Inventory adjustment direction must be Increase or Decrease.", "Correct the inventory transaction movement direction."))
                    continue

            exceptions.extend(self._account_exceptions(debit_account, document, f"{transaction_type} debit account"))
            exceptions.extend(self._account_exceptions(credit_account, document, f"{transaction_type} credit account"))
            if debit_account and credit_account:
                journal_lines.append(self._journal_line(debit_account, amount, ZERO_MONEY, "", "", memo_suffix))
                journal_lines.append(self._journal_line(credit_account, ZERO_MONEY, amount, "", "", memo_suffix))

        exceptions.extend(self._balanced_exceptions(journal_lines))
        return {"journal_lines": journal_lines, "exceptions": exceptions}

    def _inventory_transfer_accounting(
        self,
        document: dict[str, Any],
        lines: list[dict[str, Any]],
        exceptions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        for line in lines:
            item = self._item_for_line(line)
            amount = self._parse_money(line.get("total_cost"))
            if not item:
                exceptions.append(self._exception("missing_item", HARD_ERROR, "Inventory transfer item was not found.", "Restore the item master record before posting."))
                continue
            if not self._truthy(item.get("track_inventory", "")):
                exceptions.append(self._exception("non_inventory_tracked_item", HARD_ERROR, f"Item {item.get('item_number', '')} is not inventory-tracked.", "Use only inventory-tracked items for inventory GL posting."))
            if amount <= ZERO_MONEY:
                exceptions.append(self._exception("invalid_inventory_cost", HARD_ERROR, "Inventory transfer line cost must be positive.", "Correct quantity, unit cost, or total cost before posting."))
            exceptions.extend(self._account_exceptions(item.get("inventory_asset_account_code", ""), document, "transfer inventory asset account"))
        if not any(item["severity"] == HARD_ERROR for item in exceptions):
            exceptions.append(self._exception("no_gl_impact_transfer", WARNING, "Inventory transfer uses the same item inventory asset account and has No GL Impact.", "A no-impact Subledger GL Link will be written so the transfer is not selected again."))
        return {"journal_lines": [], "exceptions": exceptions, "posting_status": "Skipped"}

    def _fixed_asset_disposal_accounting(self, document: dict[str, Any]) -> dict[str, Any]:
        disposal = document["raw"]
        asset = self._asset_by_id().get(disposal.get("asset_id", ""))
        exceptions = []
        if not asset:
            exceptions.append(self._exception("missing_asset", HARD_ERROR, "Fixed Asset Disposal asset was not found.", "Restore the fixed asset record before posting disposal accounting."))

        acquisition_cost = self._parse_money(disposal.get("acquisition_cost"))
        accumulated_depreciation = self._parse_money(disposal.get("accumulated_depreciation"))
        proceeds = self._parse_money(disposal.get("disposal_proceeds"))
        disposal_costs = self._parse_money(disposal.get("disposal_costs"))
        gain_loss = self._parse_money(disposal.get("gain_loss_amount"))
        expected_gain_loss = proceeds - disposal_costs - (acquisition_cost - accumulated_depreciation)
        if gain_loss != expected_gain_loss:
            exceptions.append(self._exception("gain_loss_mismatch", HARD_ERROR, "Fixed Asset Disposal gain/loss does not match proceeds minus costs minus net book value.", "Refresh or correct the disposal record before posting."))
        if acquisition_cost <= ZERO_MONEY:
            exceptions.append(self._exception("invalid_asset_cost", HARD_ERROR, "Fixed Asset Disposal acquisition cost must be positive.", "Correct the disposal book value before posting."))

        asset_account = disposal.get("asset_account_code", "") or (asset or {}).get("asset_account_code", "")
        accumulated_account = disposal.get("accumulated_depreciation_account_code", "") or (asset or {}).get("accumulated_depreciation_account_code", "")
        gain_loss_account = disposal.get("gain_loss_account_code", "") or (asset or {}).get("gain_loss_account_code", "")
        cash_account = disposal.get("cash_or_receivable_account_code", "")

        exceptions.extend(self._account_exceptions(asset_account, document, "fixed asset cost account"))
        if accumulated_depreciation > ZERO_MONEY:
            exceptions.extend(self._account_exceptions(accumulated_account, document, "accumulated depreciation account"))
        if proceeds > ZERO_MONEY or disposal_costs > ZERO_MONEY:
            exceptions.extend(self._account_exceptions(cash_account, document, "cash or receivable account"))
        if gain_loss != ZERO_MONEY:
            exceptions.extend(self._account_exceptions(gain_loss_account, document, "gain loss account"))

        journal_lines = []
        if accumulated_depreciation > ZERO_MONEY and accumulated_account:
            journal_lines.append(self._journal_line(accumulated_account, accumulated_depreciation, ZERO_MONEY, (asset or {}).get("department", ""), "", f"Accumulated depreciation for disposal {document['source_document_number']}"))
        if proceeds > ZERO_MONEY and cash_account:
            journal_lines.append(self._journal_line(cash_account, proceeds, ZERO_MONEY, (asset or {}).get("department", ""), "", f"Disposal proceeds for {document['source_document_number']}"))
        if gain_loss < ZERO_MONEY and gain_loss_account:
            journal_lines.append(self._journal_line(gain_loss_account, abs(gain_loss), ZERO_MONEY, (asset or {}).get("department", ""), "", f"Loss on disposal {document['source_document_number']}"))
        if acquisition_cost > ZERO_MONEY and asset_account:
            journal_lines.append(self._journal_line(asset_account, ZERO_MONEY, acquisition_cost, (asset or {}).get("department", ""), "", f"Remove fixed asset cost for {document['source_document_number']}"))
        if disposal_costs > ZERO_MONEY and cash_account:
            journal_lines.append(self._journal_line(cash_account, ZERO_MONEY, disposal_costs, (asset or {}).get("department", ""), "", f"Disposal costs included in gain/loss for {document['source_document_number']}"))
        if gain_loss > ZERO_MONEY and gain_loss_account:
            journal_lines.append(self._journal_line(gain_loss_account, ZERO_MONEY, gain_loss, (asset or {}).get("department", ""), "", f"Gain on disposal {document['source_document_number']}"))

        exceptions.extend(self._balanced_exceptions(journal_lines))
        return {"journal_lines": journal_lines, "exceptions": exceptions}

    def _validate_run_request(self, request: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        if not request["posting_run_number"]:
            errors.append(validation_error(field="posting_run_number", code="required", message="Posting run number is required."))
        elif self._run_number_exists(request["posting_run_number"]):
            errors.append(validation_error(field="posting_run_number", code="not_unique", message="Posting run number must be unique."))
        if not request["fiscal_year"]:
            errors.append(validation_error(field="fiscal_year", code="required", message="Fiscal year is required."))
        if not request["period_id"]:
            errors.append(validation_error(field="period_id", code="required", message="Period ID is required."))
        period = self._find_period(request["fiscal_year"], request["period_id"])
        if request["period_id"] and period is None:
            errors.append(validation_error(field="period_id", code="not_found", message="Fiscal period must exist for the requested fiscal year."))
        elif period and period["status"] != "Open":
            errors.append(validation_error(field="period_id", code="period_not_open", message="Subledger posting requires an Open fiscal period.", value=period["status"]))
        if not request["posting_date"]:
            errors.append(validation_error(field="posting_date", code="required", message="Posting date is required."))
        elif self._parse_date(request["posting_date"]) is None:
            errors.append(validation_error(field="posting_date", code="invalid_date", message="Posting date must use YYYY-MM-DD."))
        else:
            open_period = self.fiscal_periods_service.get_open_posting_period(request["posting_date"], fiscal_year=request["fiscal_year"] or None)
            if not open_period:
                errors.append(validation_error(field="posting_date", code="period_not_open", message="Posting date must fall in an Open fiscal period."))
            elif request["period_id"] and open_period["period_id"] != request["period_id"]:
                errors.append(validation_error(field="posting_date", code="period_mismatch", message="Posting date must fall inside the selected fiscal period.", value=open_period["period_id"]))
        if not request["source_documents"]:
            errors.append(validation_error(field="source_documents", code="required", message="At least one eligible source document is required."))
        return errors

    def _selected_documents(self, request: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        available = {
            self._source_key(document["source_document_type"], document["source_document_id"]): document
            for document in self._eligible_documents(
                {
                    "source_module": "",
                    "source_document_type": "",
                    "fiscal_year": "",
                    "period_id": "",
                    "status": "",
                    "include_linked": True,
                }
            )
        }
        links = self._links_by_source()
        documents = []
        errors = []
        seen = set()
        for index, item in enumerate(request["source_documents"]):
            doc_type = str(item.get("source_document_type", "")).strip()
            doc_id = str(item.get("source_document_id", "")).strip()
            key = self._source_key(doc_type, doc_id)
            if key in seen:
                errors.append(validation_error(field=f"source_documents[{index}]", code="duplicate", message="Source document is selected more than once."))
                continue
            seen.add(key)
            if doc_type not in SUPPORTED_SOURCE_TYPES:
                errors.append(validation_error(field=f"source_documents[{index}].source_document_type", code="unsupported", message="Source document type is not supported.", value=doc_type))
                continue
            document = available.get(key)
            if not document:
                errors.append(validation_error(field=f"source_documents[{index}].source_document_id", code="not_found", message="Source document must exist in an eligible final source status.", value=doc_id))
                continue
            if key in links:
                errors.append(validation_error(field=f"source_documents[{index}].source_document_id", code="already_posted", message="Source document already has a Subledger GL link.", value=doc_id))
                continue
            if request["period_id"] and document["period_id"] != request["period_id"]:
                errors.append(validation_error(field=f"source_documents[{index}].period_id", code="period_mismatch", message="Source document period must match the posting run period.", value=document["period_id"]))
                continue
            documents.append(document)
        return documents, errors

    def _documents_for_run(self, run: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        selections = [
            {"source_document_type": line["source_document_type"], "source_document_id": line["source_document_id"]}
            for line in self._read_run_lines_without_mutation()
            if line["subledger_posting_run_id"] == run["subledger_posting_run_id"]
        ]
        request = {
            "posting_run_number": run["posting_run_number"],
            "fiscal_year": run["fiscal_year"],
            "period_id": run["period_id"],
            "posting_date": run["posting_date"],
            "source_documents": selections,
        }
        return self._selected_documents(request)

    def _validate_post_run(self, run: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        if run["status"] not in {"Ready"}:
            errors.append(validation_error(field="status", code="invalid_status", message="Only Ready subledger posting runs can be posted.", value=run["status"]))
        open_period = self.fiscal_periods_service.get_open_posting_period(run["posting_date"], fiscal_year=run["fiscal_year"] or None)
        if not open_period:
            errors.append(validation_error(field="posting_date", code="period_not_open", message="Posting date must fall in an Open fiscal period before posting commit."))
        elif open_period["period_id"] != run["period_id"]:
            errors.append(validation_error(field="posting_date", code="period_mismatch", message="Posting date must still fall inside the run period.", value=open_period["period_id"]))
        if self._links_for_run(run["subledger_posting_run_id"]):
            errors.append(validation_error(field="subledger_gl_links", code="already_posted", message="Posting run already has GL links and cannot be posted again."))
        return errors

    def _validate_cancel(self, run: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        if run["status"] not in RUN_MUTABLE_STATUSES:
            errors.append(validation_error(field="status", code="immutable", message="Only Draft, Ready, or Exception runs may be canceled.", value=run["status"]))
        if self._links_for_run(run["subledger_posting_run_id"]):
            errors.append(validation_error(field="subledger_gl_links", code="already_posted", message="Posting run with GL links cannot be canceled."))
        return errors

    def _run_record(
        self,
        request: dict[str, Any],
        period: dict[str, Any] | None,
        run_id: str,
        status: str,
        *,
        source_document_count: int,
        ready_document_count: int,
        exception_document_count: int,
        journal_count: int,
        total_debit: Decimal,
        total_credit: Decimal,
    ) -> dict[str, Any]:
        return {
            "subledger_posting_run_id": run_id,
            "posting_run_number": request["posting_run_number"],
            "fiscal_year": request["fiscal_year"],
            "period_id": request["period_id"],
            "period_number": (period or {}).get("period_number", ""),
            "posting_date": request["posting_date"],
            "status": status,
            "source_document_count": str(source_document_count),
            "ready_document_count": str(ready_document_count),
            "exception_document_count": str(exception_document_count),
            "journal_count": str(journal_count),
            "total_debit": self._format_money(total_debit),
            "total_credit": self._format_money(total_credit),
            "is_balanced": str(total_debit == total_credit).lower(),
            "posted_at": "",
            "posted_by": "",
            "voided_at": "",
            "voided_by": "",
            "void_reason": "",
            "notes": request["notes"],
            "created_at": "",
            "created_by": request["actor"],
            "updated_at": "",
            "updated_by": "",
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }

    def _run_line_record(
        self,
        run_id: str,
        index: int,
        document: dict[str, Any],
        debit_total: Decimal,
        credit_total: Decimal,
        posting_status: str,
        exceptions: list[dict[str, Any]],
        actor: str,
        journal: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        journal = journal or {}
        return {
            "subledger_posting_run_line_id": f"{run_id}-LINE-{index:03d}",
            "subledger_posting_run_id": run_id,
            "line_number": str(index),
            "source_module": document["source_module"],
            "source_domain": document["source_domain"],
            "source_workflow": document["source_workflow"],
            "source_document_type": document["source_document_type"],
            "source_document_id": document["source_document_id"],
            "source_document_number": document["source_document_number"],
            "source_document_date": document["source_document_date"],
            "source_document_status": document["source_document_status"],
            "posting_date": document["posting_date"],
            "period_id": document["period_id"],
            "debit_total": self._format_money(debit_total),
            "credit_total": self._format_money(credit_total),
            "is_balanced": str(posting_status == "Skipped" or (debit_total == credit_total and debit_total > ZERO_MONEY)).lower(),
            "posting_status": posting_status,
            "exception_count": str(len(exceptions)),
            "exception_summary": "; ".join(item["exception_summary"] for item in exceptions),
            "journal_id": journal.get("journal_id", ""),
            "journal_number": journal.get("journal_number", ""),
            "created_at": "",
            "created_by": actor,
            "updated_at": "",
            "updated_by": "",
            "source_operation_id": "",
        }

    def _exception_record(
        self,
        run_id: str,
        document: dict[str, Any],
        exception: dict[str, Any],
        actor: str,
    ) -> dict[str, Any]:
        return {
            "subledger_posting_exception_id": f"{run_id}-{self._safe_token(document['source_document_type'])}-{self._safe_token(document['source_document_id'])}-{exception['exception_code']}",
            "subledger_posting_run_id": run_id,
            "source_document_type": document["source_document_type"],
            "source_document_id": document["source_document_id"],
            "source_document_number": document["source_document_number"],
            "exception_code": exception["exception_code"],
            "diagnostic_check_code": exception.get("diagnostic_check_code", ""),
            "remediation_template_available": str(self._remediation_template_available(exception.get("diagnostic_check_code", ""))).lower(),
            "remediation_action_status": exception.get("remediation_action_status", ""),
            "severity": exception["severity"],
            "exception_summary": exception["exception_summary"],
            "recommended_remediation": exception["recommended_remediation"],
            "created_at": "",
            "created_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }

    def _journal_preview(
        self,
        run_id: str,
        index: int,
        run: dict[str, Any],
        document: dict[str, Any],
        journal_lines: list[dict[str, Any]],
    ) -> dict[str, Any]:
        journal_id = f"JRN-SL-{run_id}-{index:03d}"
        journal_number = f"SLP-{run.get('posting_run_number', run_id)}-{index:03d}"
        total_debit = self._sum_journal_lines(journal_lines, "debit")
        total_credit = self._sum_journal_lines(journal_lines, "credit")
        return {
            "journal_id": journal_id,
            "journal_number": journal_number,
            "journal_date": run["posting_date"],
            "posting_date": run["posting_date"],
            "period_id": run["period_id"],
            "source": SOURCE_WORKFLOW,
            "description": f"Subledger Posting: {document['source_document_type']} {document['source_document_number']}",
            "status": "Posted",
            "total_debit": self._format_money(total_debit),
            "total_credit": self._format_money(total_credit),
            "source_document_type": document["source_document_type"],
            "source_document_id": document["source_document_id"],
            "source_document_number": document["source_document_number"],
            "lines": [
                {
                    **line,
                    "journal_line_id": f"{journal_id}-LINE-{line_number:03d}",
                    "journal_id": journal_id,
                    "line_number": str(line_number),
                }
                for line_number, line in enumerate(journal_lines, start=1)
            ],
        }

    def _link_record(self, run_id: str, document: dict[str, Any], journal: dict[str, Any] | None, run: dict[str, Any]) -> dict[str, Any]:
        journal = journal or {}
        return {
            "subledger_gl_link_id": f"SLGL-{self._safe_token(document['source_document_type'])}-{self._safe_token(document['source_document_id'])}",
            "source_module": document["source_module"],
            "source_domain": document["source_domain"],
            "source_workflow": document["source_workflow"],
            "source_document_type": document["source_document_type"],
            "source_document_id": document["source_document_id"],
            "source_document_number": document["source_document_number"],
            "subledger_posting_run_id": run_id,
            "journal_id": journal.get("journal_id", ""),
            "journal_number": journal.get("journal_number", ""),
            "posting_date": run["posting_date"],
            "period_id": run["period_id"],
            "posted_at": "",
            "posted_by": "",
            "source_operation_id": "",
        }

    def _posted_journal_records(
        self,
        journal_previews: list[dict[str, Any]],
        timestamp: str,
        actor: str,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        journals = []
        lines = []
        for journal in journal_previews:
            journals.append(
                {
                    field: str(journal.get(field, ""))
                    for field in JOURNAL_ENTRY_FIELDS
                    if field not in {"created_at", "created_by", "updated_at", "updated_by", "posted_at", "posted_by", "source_workflow", "source_operation_id"}
                }
                | {
                    "created_at": timestamp,
                    "created_by": actor,
                    "updated_at": timestamp,
                    "updated_by": actor,
                    "submitted_at": timestamp,
                    "submitted_by": actor,
                    "approved_at": timestamp,
                    "approved_by": actor,
                    "rejected_at": "",
                    "rejected_by": "",
                    "posted_at": timestamp,
                    "posted_by": actor,
                    "voided_at": "",
                    "voided_by": "",
                    "source_workflow": SOURCE_WORKFLOW,
                    "source_operation_id": "",
                }
            )
            for line in journal["lines"]:
                lines.append(
                    {
                        field: str(line.get(field, ""))
                        for field in JOURNAL_ENTRY_LINE_FIELDS
                        if field not in {"created_at", "created_by", "updated_at", "updated_by", "source_workflow", "source_operation_id"}
                    }
                    | {
                        "created_at": timestamp,
                        "created_by": actor,
                        "updated_at": timestamp,
                        "updated_by": actor,
                        "source_workflow": SOURCE_WORKFLOW,
                        "source_operation_id": "",
                    }
                )
        return journals, lines

    def _journal_line(
        self,
        account_code: str,
        debit: Decimal,
        credit: Decimal,
        department: str,
        project: str,
        memo: str,
    ) -> dict[str, Any]:
        return {
            "account_code": account_code.strip(),
            "department": department.strip(),
            "project": project.strip(),
            "debit": self._format_money(debit),
            "credit": self._format_money(credit),
            "memo": memo,
        }

    def _account_exceptions(self, account_code: str, document: dict[str, Any], label: str) -> list[dict[str, Any]]:
        if not account_code:
            return [self._exception("missing_gl_account", HARD_ERROR, f"{label.title()} is missing for {document['source_document_type']}.", "Configure a posting rule or source distribution GL account.")]
        account = self._accounts_by_code().get(account_code.lower())
        if not account:
            return [self._exception("invalid_gl_account", HARD_ERROR, f"GL account {account_code} does not exist.", "Create the account in Chart of Accounts or correct the source distribution.")]
        if account.get("status") != "Active":
            return [self._exception("inactive_gl_account", HARD_ERROR, f"GL account {account_code} is not Active.", "Activate or replace the account before posting.")]
        if str(account.get("is_posting_account", "")).strip().lower() not in {"true", "1", "yes"}:
            return [self._exception("non_posting_gl_account", HARD_ERROR, f"GL account {account_code} is not posting-enabled.", "Use an Active posting account.")]
        return []

    def _balanced_exceptions(self, journal_lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not journal_lines:
            return []
        if self._sum_journal_lines(journal_lines, "debit") != self._sum_journal_lines(journal_lines, "credit"):
            return [self._exception("unbalanced_journal_preview", HARD_ERROR, "Subledger accounting preview is not balanced.", "Correct posting rules or source accounting distributions.")]
        return []

    def _posting_status_for_accounting(self, accounting: dict[str, Any]) -> str:
        if any(item["severity"] == HARD_ERROR for item in accounting["exceptions"]):
            return "Exception"
        if accounting.get("posting_status") == "Skipped":
            return "Skipped"
        return "Ready"

    @staticmethod
    def _exception(code: str, severity: str, summary: str, remediation: str) -> dict[str, Any]:
        diagnostic_check_code = SubledgerPostingService._diagnostic_check_code(summary)
        if diagnostic_check_code:
            remediation = f"{remediation} Review Accounting Configuration diagnostic {diagnostic_check_code}."
        return {
            "exception_code": code,
            "diagnostic_check_code": diagnostic_check_code,
            "severity": severity,
            "exception_summary": summary,
            "recommended_remediation": remediation,
        }

    @staticmethod
    def _diagnostic_check_code(summary: str) -> str:
        normalized = summary.lower()
        if "ap liability" in normalized:
            return "ACCTCFG_AP_INVOICE_LIABILITY"
        if "ap payment" in normalized or "payment posting rule" in normalized:
            return "ACCTCFG_AP_PAYMENT_CASH"
        if "ar control" in normalized and "cash receipt" in normalized:
            return "ACCTCFG_AR_CASH_RECEIPT_CONTROL"
        if "ar control" in normalized:
            return "ACCTCFG_AR_INVOICE_RECEIVABLE"
        if "cash receipt" in normalized:
            return "ACCTCFG_AR_CASH_RECEIPT_CASH"
        if "cash ledger" in normalized:
            return "ACCTCFG_CASH_LEDGER_RECEIPT"
        if "depreciation expense" in normalized:
            return "ACCTCFG_FA_DEPRECIATION_EXPENSE"
        if "accumulated depreciation" in normalized:
            return "ACCTCFG_FA_ACCUM_DEPRECIATION"
        if "receipt" in normalized:
            return "ACCTCFG_INV_RECEIPT"
        if "issue" in normalized or "cogs" in normalized:
            return "ACCTCFG_INV_ISSUE"
        if "increase" in normalized or "gain" in normalized:
            return "ACCTCFG_INV_ADJUSTMENT_GAIN"
        if "decrease" in normalized or "loss" in normalized:
            return "ACCTCFG_INV_ADJUSTMENT_LOSS"
        if "fixed asset cost" in normalized:
            return "ACCTCFG_FA_DISPOSAL_ASSET_COST"
        if "gain loss" in normalized:
            return "ACCTCFG_FA_DISPOSAL_GAIN_LOSS"
        if "cash or receivable" in normalized:
            return "ACCTCFG_FA_DISPOSAL_CASH_RECEIVABLE"
        if "gl account" in normalized or "posting rule" in normalized:
            return "ACCTCFG_POSTING_ACCOUNT_VALIDITY"
        return ""

    @staticmethod
    def _remediation_template_available(check_code: str) -> bool:
        return check_code in {
            "ACCTCFG_AP_INVOICE_LIABILITY",
            "ACCTCFG_AP_PAYMENT_CASH",
            "ACCTCFG_AR_INVOICE_RECEIVABLE",
            "ACCTCFG_AR_CASH_RECEIPT_CONTROL",
            "ACCTCFG_AR_CASH_RECEIPT_CASH",
            "ACCTCFG_CASH_LEDGER_RECEIPT",
            "ACCTCFG_FA_DEPRECIATION_EXPENSE",
            "ACCTCFG_FA_ACCUM_DEPRECIATION",
            "ACCTCFG_INV_RECEIPT",
            "ACCTCFG_INV_ISSUE",
            "ACCTCFG_INV_ADJUSTMENT_GAIN",
            "ACCTCFG_INV_ADJUSTMENT_LOSS",
            "ACCTCFG_FA_DISPOSAL_GAIN_LOSS",
            "ACCTCFG_FA_DISPOSAL_CASH_RECEIVABLE",
        }

    def _posting_rule(self, module: str, workflow: str) -> dict[str, Any] | None:
        candidates = [
            (module, workflow),
            (module, f"{workflow}s"),
            (module, workflow.replace("AP ", "").replace("AR ", "")),
            (module.replace("Accounts ", ""), workflow),
        ]
        for candidate_module, candidate_workflow in candidates:
            rule = self.admin_config_service.get_posting_rule(candidate_module, candidate_workflow)
            if rule:
                return rule
        return None

    def _posting_rule_lookup_for_document(self, document: dict[str, Any]) -> dict[str, Any]:
        context = self._posting_rule_lookup_context(document)
        return self.config_resolver_service.posting_rule_lookup(**context)

    def _posting_rule_lookup_context(self, document: dict[str, Any]) -> dict[str, str]:
        doc_type = document.get("source_document_type", "")
        raw = document.get("raw", {})
        if doc_type == "AP Invoice":
            return self._posting_lookup("Accounts Payable", "AP Invoice", doc_type, "AP Invoice Liability")
        if doc_type == "AP Payment Run":
            return self._posting_lookup(
                "Accounts Payable",
                "AP Payment Run",
                doc_type,
                "AP Payment Cash Disbursement",
            )
        if doc_type == "AR Invoice":
            return self._posting_lookup(
                "Accounts Receivable",
                "AR Invoice",
                doc_type,
                "AR Invoice Receivable",
            )
        if doc_type == "Cash Receipt":
            return self._posting_lookup("Accounts Receivable", "Cash Receipt", doc_type, "Cash Receipt")
        if doc_type == "Cash Ledger Entry":
            direction = raw.get("direction", "")
            event = {
                "Inflow": "Cash Ledger Receipt",
                "Outflow": "Cash Ledger Disbursement",
            }.get(direction, "Cash Ledger Adjustment")
            return self._posting_lookup("Cash Management", "Cash Ledger", doc_type, event)
        if doc_type == "Fixed Asset Depreciation Schedule":
            return self._posting_lookup(
                "Fixed Assets",
                "Depreciation Schedule",
                doc_type,
                "Depreciation Expense",
            )
        if doc_type == "Inventory Transaction":
            transaction_type = raw.get("transaction_type", "")
            direction = raw.get("movement_direction", "") or raw.get("direction", "")
            if transaction_type == "Receipt":
                return self._posting_lookup("Inventory", "Inventory Receipt", doc_type, "Inventory Receipt")
            if transaction_type in {"Issue", "Transfer"}:
                return self._posting_lookup("Inventory", "Inventory Issue", doc_type, "Inventory Issue")
            if transaction_type == "Adjustment" and direction == "Increase":
                return self._posting_lookup(
                    "Inventory",
                    "Inventory Adjustment Increase",
                    doc_type,
                    "Inventory Adjustment Gain",
                )
            if transaction_type == "Adjustment":
                return self._posting_lookup(
                    "Inventory",
                    "Inventory Adjustment Decrease",
                    doc_type,
                    "Inventory Adjustment Loss",
                )
        if doc_type == "Fixed Asset Disposal":
            return self._posting_lookup("Fixed Assets", "Asset Disposals", doc_type, "Disposal Gain")
        return self._posting_lookup(
            document.get("source_domain", ""),
            document.get("source_workflow", ""),
            doc_type,
            "",
        )

    @staticmethod
    def _posting_lookup(
        module: str,
        workflow: str,
        source_document_type: str,
        accounting_event: str,
    ) -> dict[str, str]:
        return {
            "module": module,
            "workflow": workflow,
            "source_document_type": source_document_type,
            "accounting_event": accounting_event,
        }

    def _stamp_records_for_create(
        self,
        run: dict[str, Any],
        lines: list[dict[str, Any]],
        exceptions: list[dict[str, Any]],
        timestamp: str,
        actor: str,
        operation_id: str,
    ) -> None:
        run["created_at"] = timestamp
        run["created_by"] = actor
        run["updated_at"] = timestamp
        run["updated_by"] = actor
        run["source_operation_id"] = operation_id
        for line in lines:
            line["created_at"] = timestamp
            line["created_by"] = actor
            line["updated_at"] = timestamp
            line["updated_by"] = actor
            line["source_operation_id"] = operation_id
        for exception in exceptions:
            exception["created_at"] = timestamp
            exception["created_by"] = actor
            exception["source_operation_id"] = operation_id

    def _impact_summary(
        self,
        run: dict[str, Any],
        exceptions: list[dict[str, Any]],
        journal_previews: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            "posting_run_number": run["posting_run_number"],
            "status_after": run["status"],
            "source_document_count": run["source_document_count"],
            "ready_document_count": run["ready_document_count"],
            "exception_document_count": run["exception_document_count"],
            "journal_count": len(journal_previews),
            "total_debit": run["total_debit"],
            "total_credit": run["total_credit"],
            "is_balanced": run["is_balanced"],
            "hard_error_count": sum(1 for item in exceptions if item["severity"] == HARD_ERROR),
            "warning_count": sum(1 for item in exceptions if item["severity"] == WARNING),
        }

    def _run_result_summary(
        self,
        run: dict[str, Any],
        journals: list[dict[str, Any]],
        links: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            "posting_run_number": run["posting_run_number"],
            "fiscal_year": run["fiscal_year"],
            "period_id": run["period_id"],
            "source_document_count": run["source_document_count"],
            "ready_document_count": run["ready_document_count"],
            "exception_document_count": run["exception_document_count"],
            "journal_count": len(journals) or int(run.get("journal_count") or 0),
            "total_debit": run["total_debit"],
            "total_credit": run["total_credit"],
            "is_balanced": run["is_balanced"],
            "created_journal_ids": [journal["journal_id"] for journal in journals],
            "linked_source_documents": [
                {
                    "source_document_type": link["source_document_type"],
                    "source_document_id": link["source_document_id"],
                    "journal_id": link["journal_id"],
                }
                for link in links
            ],
            "approval_rule_applied": self.config_resolver_service.approval_rule_applied(
                module="General Ledger",
                workflow=SOURCE_WORKFLOW,
                amount=run.get("total_debit", "0.00"),
                currency="",
            ).get("rule_code", ""),
            "module_settings_applied": {
                "require_subledger_posting_before_close": self.config_resolver_service.module_setting_applied(
                    "General Ledger",
                    "require_subledger_posting_before_close",
                    default=True,
                ).get("effective_value"),
            },
        }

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

    def _read_source_rows(self, path: Path, fields: list[str]) -> list[dict[str, Any]]:
        return [{field: row.get(field, "") for field in fields} for row in read_erp_csv(path)]

    def _read_runs_without_mutation(self) -> list[dict[str, Any]]:
        return [self._normalize(row, SUBLEDGER_POSTING_RUN_FIELDS) for row in read_erp_csv(self.runs_path)]

    def _read_run_lines_without_mutation(self) -> list[dict[str, Any]]:
        return [self._normalize(row, SUBLEDGER_POSTING_RUN_LINE_FIELDS) for row in read_erp_csv(self.run_lines_path)]

    def _read_links_without_mutation(self) -> list[dict[str, Any]]:
        return [self._normalize(row, SUBLEDGER_GL_LINK_FIELDS) for row in read_erp_csv(self.links_path)]

    def _read_exceptions_without_mutation(self) -> list[dict[str, Any]]:
        return [self._normalize(row, SUBLEDGER_POSTING_EXCEPTION_FIELDS) for row in read_erp_csv(self.exceptions_path)]

    def _read_journals_without_mutation(self) -> list[dict[str, Any]]:
        return [self._normalize(row, JOURNAL_ENTRY_FIELDS) for row in read_erp_csv(self.journal_entries_path)]

    def _read_journal_lines_without_mutation(self) -> list[dict[str, Any]]:
        return [self._normalize(row, JOURNAL_ENTRY_LINE_FIELDS) for row in read_erp_csv(self.journal_lines_path)]

    def _write_runs(self, rows: list[dict[str, Any]]) -> None:
        write_erp_csv(self.runs_path, [self._to_csv(row, SUBLEDGER_POSTING_RUN_FIELDS) for row in rows], SUBLEDGER_POSTING_RUN_FIELDS)

    def _write_run_lines(self, rows: list[dict[str, Any]]) -> None:
        write_erp_csv(self.run_lines_path, [self._to_csv(row, SUBLEDGER_POSTING_RUN_LINE_FIELDS) for row in rows], SUBLEDGER_POSTING_RUN_LINE_FIELDS)

    def _write_links(self, rows: list[dict[str, Any]]) -> None:
        write_erp_csv(self.links_path, [self._to_csv(row, SUBLEDGER_GL_LINK_FIELDS) for row in rows], SUBLEDGER_GL_LINK_FIELDS)

    def _write_exceptions(self, rows: list[dict[str, Any]]) -> None:
        write_erp_csv(self.exceptions_path, [self._to_csv(row, SUBLEDGER_POSTING_EXCEPTION_FIELDS) for row in rows], SUBLEDGER_POSTING_EXCEPTION_FIELDS)

    def _write_journals(self, rows: list[dict[str, Any]]) -> None:
        write_erp_csv(self.journal_entries_path, [self._to_csv(row, JOURNAL_ENTRY_FIELDS) for row in rows], JOURNAL_ENTRY_FIELDS)

    def _write_journal_lines(self, rows: list[dict[str, Any]]) -> None:
        write_erp_csv(self.journal_lines_path, [self._to_csv(row, JOURNAL_ENTRY_LINE_FIELDS) for row in rows], JOURNAL_ENTRY_LINE_FIELDS)

    def _replace_run(self, runs: list[dict[str, Any]], run_id: str, updated: dict[str, Any]) -> None:
        for index, run in enumerate(runs):
            if run["subledger_posting_run_id"] == run_id:
                runs[index] = updated
                return
        runs.append(updated)

    def _replace_lines_for_run(self, lines: list[dict[str, Any]], run_id: str, updated: list[dict[str, Any]]) -> None:
        lines[:] = [line for line in lines if line["subledger_posting_run_id"] != run_id]
        lines.extend(updated)

    def _links_by_source(self) -> dict[str, dict[str, Any]]:
        return {self._source_key(link["source_document_type"], link["source_document_id"]): link for link in self._read_links_without_mutation()}

    def _links_for_run(self, run_id: str) -> list[dict[str, Any]]:
        return [link for link in self._read_links_without_mutation() if link["subledger_posting_run_id"] == run_id]

    def _find_run(self, runs: list[dict[str, Any]], run_id: str) -> dict[str, Any] | None:
        wanted = run_id.strip().lower()
        return next((run for run in runs if run["subledger_posting_run_id"].lower() == wanted or run["posting_run_number"].lower() == wanted), None)

    def _find_period(self, fiscal_year: str, period_id: str) -> dict[str, Any] | None:
        wanted_year = fiscal_year.strip()
        wanted_period = period_id.strip().lower()
        return next(
            (
                period
                for period in self._periods()
                if period["period_id"].lower() == wanted_period and (not wanted_year or period["fiscal_year"] == wanted_year)
            ),
            None,
        )

    def _period_by_id(self, period_id: str) -> dict[str, Any]:
        wanted = period_id.strip().lower()
        return next((period for period in self._periods() if period["period_id"].lower() == wanted), {})

    def _period_for_date(self, value: str) -> dict[str, Any]:
        parsed = self._parse_date(value)
        if parsed is None:
            return {}
        for period in self._periods():
            start = self._parse_date(period.get("start_date", ""))
            end = self._parse_date(period.get("end_date", ""))
            if start and end and start <= parsed <= end:
                return period
        return {}

    def _periods(self) -> list[dict[str, Any]]:
        return [self._normalize(row, FISCAL_PERIOD_FIELDS) for row in read_erp_csv(self.fiscal_periods_service.periods_path)]

    def _accounts_by_code(self) -> dict[str, dict[str, Any]]:
        return {account["account_code"].lower(): account for account in self.accounts_service.list_accounts()}

    def _asset_by_id(self) -> dict[str, dict[str, Any]]:
        return {
            row["asset_id"]: row
            for row in self._read_source_rows(self.fixed_assets_path, FIXED_ASSET_FIELDS)
        }

    def _items_by_id_or_number(self) -> dict[str, dict[str, Any]]:
        items: dict[str, dict[str, Any]] = {}
        for row in self._read_source_rows(self.items_path, ITEM_FIELDS):
            if row["item_id"]:
                items[row["item_id"].lower()] = row
            if row["item_number"]:
                items[row["item_number"].lower()] = row
        return items

    def _item_for_line(self, line: dict[str, Any]) -> dict[str, Any] | None:
        items = self._items_by_id_or_number()
        return items.get(line.get("item_id", "").lower()) or items.get(line.get("item_number", "").lower())

    def _run_number_exists(self, posting_run_number: str) -> bool:
        wanted = posting_run_number.strip().lower()
        return any(run["posting_run_number"].lower() == wanted for run in self._read_runs_without_mutation())

    def _run_id(self, posting_run_number: str) -> str:
        return f"SLP-{self._safe_token(posting_run_number)}"

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="General Ledger",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="subledger_posting_run",
            record_id=record_id,
        )

    @staticmethod
    def _source_key(source_document_type: str, source_document_id: str) -> str:
        return f"{source_document_type.strip().lower()}::{source_document_id.strip().lower()}"

    @staticmethod
    def _truthy(value: Any) -> bool:
        return str(value).strip().lower() in {"true", "1", "yes", "y", "on"}

    @staticmethod
    def _normalize(row: dict[str, Any], fields: list[str]) -> dict[str, str]:
        return {field: str(row.get(field, "")) for field in fields}

    @staticmethod
    def _to_csv(row: dict[str, Any], fields: list[str]) -> dict[str, str]:
        return {field: str(row.get(field, "")) for field in fields}

    @staticmethod
    def _parse_date(value: Any) -> date | None:
        try:
            return date.fromisoformat(str(value))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _parse_money(value: Any) -> Decimal:
        try:
            return Decimal(str(value or "0")).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return ZERO_MONEY

    def _sum_journal_lines(self, lines: list[dict[str, Any]], side: str) -> Decimal:
        return sum((self._parse_money(line.get(side, "0")) for line in lines), ZERO_MONEY)

    def _journal_balanced(self, lines: list[dict[str, Any]]) -> bool:
        return self._sum_journal_lines(lines, "debit") == self._sum_journal_lines(lines, "credit")

    @staticmethod
    def _format_money(value: Decimal) -> str:
        return f"{value.quantize(Decimal('0.01')):.2f}"

    @staticmethod
    def _safe_token(value: str) -> str:
        return "".join(character.lower() if character.isalnum() else "-" for character in value.strip()).strip("-") or "record"

    @staticmethod
    def _raise_for_invalid_preview(preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(
            status_code=422,
            detail={
                "status": "validation_failed",
                "validation": preview["validation"],
            },
        )
