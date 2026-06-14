"""Read-only ERP analytics readiness and data quality service."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.backend.erp_workflow import (
    ERP_DATA_ROOT,
    WORKFLOW_OPERATIONS_PATH,
    _json_safe,
    normalize_timestamp,
    read_erp_csv,
    read_erp_json,
)

ANALYTICS_TAXONOMY_PATH = ERP_DATA_ROOT / "analytics_event_taxonomy.json"
OLDER_EVENT_DEFAULTS = {
    "role": "not_recorded",
    "permission_checked": "not_recorded",
    "authorization_result": "not_recorded",
}


@dataclass(frozen=True)
class ERPRecordDataset:
    file_name: str
    record_type: str
    id_field: str
    business_key_fields: tuple[str, ...]
    subject_area: str
    domain: str
    workflow: str
    status_field: str = "status"
    valid_statuses: frozenset[str] = frozenset()
    source_expected: bool = True
    amount_fields: tuple[str, ...] = ()
    parent_file_name: str = ""
    parent_id_field: str = ""
    parent_record_type: str = ""
    required_fields: tuple[str, ...] = field(default_factory=tuple)


def _statuses(*values: str) -> frozenset[str]:
    return frozenset(values)


DATASETS: tuple[ERPRecordDataset, ...] = (
    ERPRecordDataset(
        "chart_of_accounts.csv",
        "chart_of_account",
        "account_id",
        ("account_code",),
        "GL",
        "General Ledger",
        "Chart of Accounts",
        valid_statuses=_statuses("Draft", "Active", "Blocked", "Retired"),
    ),
    ERPRecordDataset(
        "fiscal_periods.csv",
        "fiscal_period",
        "period_id",
        ("fiscal_year", "period_number"),
        "GL",
        "General Ledger",
        "Fiscal Periods",
        valid_statuses=_statuses("Future", "Open", "Soft Closed", "Closed"),
    ),
    ERPRecordDataset(
        "journal_entries.csv",
        "journal_entry",
        "journal_id",
        ("journal_number",),
        "GL",
        "General Ledger",
        "Journal Entries",
        valid_statuses=_statuses("Draft", "Pending Approval", "Approved", "Rejected", "Posted", "Voided"),
        amount_fields=("total_debit", "total_credit"),
    ),
    ERPRecordDataset(
        "journal_entry_lines.csv",
        "journal_entry_line",
        "journal_line_id",
        ("journal_id", "line_number"),
        "GL",
        "General Ledger",
        "Journal Entry Lines",
        status_field="",
        amount_fields=("debit", "credit"),
        parent_file_name="journal_entries.csv",
        parent_id_field="journal_id",
        parent_record_type="journal_entry",
    ),
    ERPRecordDataset(
        "subledger_posting_runs.csv",
        "subledger_posting_run",
        "subledger_posting_run_id",
        ("posting_run_number",),
        "GL",
        "General Ledger",
        "Subledger Posting",
        valid_statuses=_statuses("Draft", "Ready", "Exception", "Posted", "Voided", "Canceled"),
        amount_fields=("total_debit", "total_credit"),
    ),
    ERPRecordDataset(
        "vendors.csv",
        "vendor",
        "vendor_id",
        ("vendor_number",),
        "AP",
        "Accounts Payable",
        "Vendor Management",
        valid_statuses=_statuses("Draft", "Active", "On Hold", "Blocked", "Inactive"),
    ),
    ERPRecordDataset(
        "ap_invoices.csv",
        "ap_invoice",
        "ap_invoice_id",
        ("invoice_number",),
        "AP",
        "Accounts Payable",
        "AP Invoices",
        valid_statuses=_statuses("Draft", "Pending Match", "Match Exception", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"),
        amount_fields=("subtotal_amount", "tax_amount", "shipping_amount", "total_amount"),
    ),
    ERPRecordDataset(
        "payment_runs.csv",
        "payment_run",
        "payment_run_id",
        ("payment_run_number",),
        "AP",
        "Accounts Payable",
        "Payment Runs",
        valid_statuses=_statuses("Draft", "Pending Approval", "Approved", "Rejected", "Scheduled", "Paid", "Canceled", "Voided"),
        amount_fields=("total_payment_amount",),
    ),
    ERPRecordDataset(
        "requisitions.csv",
        "requisition",
        "requisition_id",
        ("requisition_number",),
        "Procurement",
        "Procurement",
        "Purchase Requisitions",
        valid_statuses=_statuses("Draft", "Pending Approval", "Approved", "Rejected", "Converted to PO", "Canceled"),
        amount_fields=("total_amount",),
    ),
    ERPRecordDataset(
        "purchase_orders.csv",
        "purchase_order",
        "po_id",
        ("po_number",),
        "Procurement",
        "Procurement",
        "Purchase Orders",
        valid_statuses=_statuses("Draft", "Pending Approval", "Approved", "Rejected", "Issued", "Partially Received", "Received", "Closed", "Canceled"),
        amount_fields=("subtotal_amount", "tax_amount", "shipping_amount", "total_amount"),
    ),
    ERPRecordDataset(
        "receipts.csv",
        "receipt",
        "receipt_id",
        ("receipt_number",),
        "Procurement",
        "Procurement",
        "Receiving",
        valid_statuses=_statuses("Posted", "Voided"),
    ),
    ERPRecordDataset(
        "items.csv",
        "item",
        "item_id",
        ("item_number",),
        "Inventory",
        "Inventory",
        "Item Master",
        valid_statuses=_statuses("Draft", "Active", "Blocked", "Inactive", "Retired"),
        amount_fields=("standard_cost",),
    ),
    ERPRecordDataset(
        "warehouses.csv",
        "warehouse",
        "warehouse_id",
        ("warehouse_code",),
        "Inventory",
        "Inventory",
        "Warehouses",
        valid_statuses=_statuses("Draft", "Active", "Blocked", "Inactive", "Retired"),
    ),
    ERPRecordDataset(
        "inventory_transactions.csv",
        "inventory_transaction",
        "inventory_transaction_id",
        ("transaction_number",),
        "Inventory",
        "Inventory",
        "Inventory Transactions",
        valid_statuses=_statuses("Draft", "Posted", "Voided"),
        amount_fields=("total_quantity", "total_cost"),
    ),
    ERPRecordDataset(
        "cycle_counts.csv",
        "cycle_count",
        "cycle_count_id",
        ("count_number",),
        "Inventory",
        "Inventory",
        "Cycle Counts",
        valid_statuses=_statuses("Draft", "In Progress", "Pending Approval", "Approved", "Rejected", "Posted", "Canceled"),
    ),
    ERPRecordDataset(
        "customers.csv",
        "customer",
        "customer_id",
        ("customer_number",),
        "AR",
        "Accounts Receivable",
        "Customer Management",
        valid_statuses=_statuses("Draft", "Active", "Credit Hold", "Blocked", "Inactive"),
        amount_fields=("credit_limit",),
    ),
    ERPRecordDataset(
        "ar_invoices.csv",
        "ar_invoice",
        "ar_invoice_id",
        ("invoice_number",),
        "AR",
        "Accounts Receivable",
        "AR Invoices",
        valid_statuses=_statuses("Draft", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"),
        amount_fields=("subtotal_amount", "tax_amount", "shipping_amount", "discount_amount", "total_amount", "open_amount"),
    ),
    ERPRecordDataset(
        "cash_receipts.csv",
        "cash_receipt",
        "cash_receipt_id",
        ("receipt_number",),
        "AR",
        "Accounts Receivable",
        "Cash Receipts",
        valid_statuses=_statuses("Draft", "Posted", "Voided"),
        amount_fields=("receipt_amount", "applied_amount", "unapplied_amount"),
    ),
    ERPRecordDataset(
        "fixed_assets.csv",
        "fixed_asset",
        "asset_id",
        ("asset_number",),
        "Fixed Assets",
        "Fixed Assets",
        "Asset Register",
        valid_statuses=_statuses("Draft", "Active", "Impaired", "Retired", "Disposed"),
        amount_fields=("acquisition_cost", "salvage_value", "depreciable_basis", "accumulated_depreciation", "net_book_value"),
    ),
    ERPRecordDataset(
        "depreciation_schedules.csv",
        "depreciation_schedule",
        "depreciation_schedule_id",
        ("schedule_number",),
        "Fixed Assets",
        "Fixed Assets",
        "Depreciation Schedules",
        valid_statuses=_statuses("Draft", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"),
        amount_fields=("acquisition_cost", "salvage_value", "depreciable_basis", "posted_depreciation_amount", "remaining_depreciation_amount"),
    ),
    ERPRecordDataset(
        "fixed_asset_transfers.csv",
        "fixed_asset_transfer",
        "fixed_asset_transfer_id",
        ("transfer_number",),
        "Fixed Assets",
        "Fixed Assets",
        "Asset Transfers",
        valid_statuses=_statuses("Draft", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"),
    ),
    ERPRecordDataset(
        "fixed_asset_disposals.csv",
        "fixed_asset_disposal",
        "fixed_asset_disposal_id",
        ("disposal_number",),
        "Fixed Assets",
        "Fixed Assets",
        "Asset Disposals",
        valid_statuses=_statuses("Draft", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"),
        amount_fields=("acquisition_cost", "accumulated_depreciation", "net_book_value_before_disposal", "disposal_proceeds", "disposal_costs"),
    ),
    ERPRecordDataset(
        "financial_close_runs.csv",
        "financial_close_run",
        "close_run_id",
        ("close_run_number",),
        "Financial Close",
        "Financial Close",
        "Period Close",
        valid_statuses=_statuses("Readiness Complete", "Soft Closed", "Closed", "Blocked"),
    ),
    ERPRecordDataset(
        "bank_accounts.csv",
        "bank_account",
        "bank_account_id",
        ("bank_account_code",),
        "Cash Management",
        "Cash Management",
        "Bank Accounts",
        valid_statuses=_statuses("Draft", "Active", "Inactive", "Closed"),
        amount_fields=("opening_balance", "current_balance"),
    ),
    ERPRecordDataset(
        "cash_ledger_entries.csv",
        "cash_ledger_entry",
        "cash_ledger_entry_id",
        ("cash_entry_number",),
        "Cash Management",
        "Cash Management",
        "Cash Ledger",
        valid_statuses=_statuses("Draft", "Posted", "Voided"),
        amount_fields=("amount",),
    ),
    ERPRecordDataset(
        "bank_statements.csv",
        "bank_statement",
        "bank_statement_id",
        ("statement_number",),
        "Cash Management",
        "Cash Management",
        "Bank Statements",
        valid_statuses=_statuses("Draft", "Submitted", "Voided"),
        amount_fields=("opening_balance", "closing_balance", "total_debits", "total_credits"),
    ),
    ERPRecordDataset(
        "bank_reconciliations.csv",
        "bank_reconciliation",
        "bank_reconciliation_id",
        ("reconciliation_number",),
        "Cash Management",
        "Cash Management",
        "Bank Reconciliation",
        valid_statuses=_statuses("Draft", "Matching", "Pending Approval", "Approved", "Posted", "Rejected", "Reopened", "Voided"),
        amount_fields=("book_balance", "statement_balance", "matched_book_amount", "matched_statement_amount", "unreconciled_book_amount", "unreconciled_statement_amount", "reconciliation_difference"),
    ),
    ERPRecordDataset(
        "budget_versions.csv",
        "budget_version",
        "budget_version_id",
        ("budget_version_code",),
        "Planning & Analytics",
        "Planning & Analytics",
        "Budget Versions",
        valid_statuses=_statuses("Draft", "Pending Approval", "Approved", "Active", "Locked", "Rejected", "Archived"),
        amount_fields=("total_budget_amount",),
    ),
    ERPRecordDataset(
        "forecast_versions.csv",
        "forecast_version",
        "forecast_version_id",
        ("forecast_version_code",),
        "Planning & Analytics",
        "Planning & Analytics",
        "Forecast Versions",
        valid_statuses=_statuses("Draft", "Pending Approval", "Approved", "Active", "Locked", "Rejected", "Archived"),
        amount_fields=("total_forecast_amount",),
    ),
    ERPRecordDataset(
        "module_settings.json",
        "module_setting",
        "setting_id",
        ("module", "setting_key"),
        "Administration",
        "Administration",
        "ERP Configuration",
        valid_statuses=_statuses("Draft", "Active", "Inactive", "Retired"),
    ),
    ERPRecordDataset(
        "accounting_configuration_diagnostics.csv",
        "accounting_configuration_diagnostic",
        "accounting_diagnostic_id",
        ("diagnostic_run_number", "check_code", "evidence_reference"),
        "Administration",
        "Administration",
        "Accounting Configuration Diagnostics",
        valid_statuses=_statuses("Ready", "Needs Configuration", "Invalid Configuration", "Not Applicable"),
    ),
    ERPRecordDataset(
        "accounting_remediation_runs.csv",
        "accounting_remediation_run",
        "remediation_run_id",
        ("remediation_run_number", "diagnostic_run_number"),
        "Administration",
        "Administration",
        "Accounting Configuration Remediation",
        valid_statuses=_statuses("Draft", "Ready", "Applied", "Partially Applied", "Failed", "Canceled"),
    ),
    ERPRecordDataset(
        "accounting_remediation_actions.csv",
        "accounting_remediation_action",
        "remediation_action_id",
        ("remediation_run_id", "check_code", "account_role"),
        "Administration",
        "Administration",
        "Accounting Configuration Remediation",
        status_field="action_status",
        valid_statuses=_statuses("Proposed", "Ready", "Applied", "Skipped", "Failed"),
    ),
)

CHILD_DATASETS: tuple[ERPRecordDataset, ...] = (
    ERPRecordDataset("ap_invoice_lines.csv", "ap_invoice_line", "ap_invoice_line_id", ("ap_invoice_id", "line_number"), "AP", "Accounts Payable", "AP Invoice Lines", status_field="", amount_fields=("quantity_invoiced", "unit_price", "line_amount"), parent_file_name="ap_invoices.csv", parent_id_field="ap_invoice_id", parent_record_type="ap_invoice"),
    ERPRecordDataset("payment_run_lines.csv", "payment_run_line", "payment_run_line_id", ("payment_run_id", "line_number"), "AP", "Accounts Payable", "Payment Run Lines", status_field="", amount_fields=("payment_amount", "discount_amount"), parent_file_name="payment_runs.csv", parent_id_field="payment_run_id", parent_record_type="payment_run"),
    ERPRecordDataset("requisition_lines.csv", "requisition_line", "requisition_line_id", ("requisition_id", "line_number"), "Procurement", "Procurement", "Requisition Lines", status_field="", amount_fields=("quantity", "unit_price", "line_amount"), parent_file_name="requisitions.csv", parent_id_field="requisition_id", parent_record_type="requisition"),
    ERPRecordDataset("purchase_order_lines.csv", "purchase_order_line", "po_line_id", ("po_id", "line_number"), "Procurement", "Procurement", "Purchase Order Lines", status_field="", amount_fields=("quantity_ordered", "quantity_received", "unit_price", "line_amount"), parent_file_name="purchase_orders.csv", parent_id_field="po_id", parent_record_type="purchase_order"),
    ERPRecordDataset("receipt_lines.csv", "receipt_line", "receipt_line_id", ("receipt_id", "po_line_id"), "Procurement", "Procurement", "Receipt Lines", status_field="", amount_fields=("quantity_received", "quantity_accepted", "quantity_rejected"), parent_file_name="receipts.csv", parent_id_field="receipt_id", parent_record_type="receipt"),
    ERPRecordDataset("inventory_transaction_lines.csv", "inventory_transaction_line", "inventory_transaction_line_id", ("inventory_transaction_id", "line_number"), "Inventory", "Inventory", "Inventory Transaction Lines", status_field="", amount_fields=("quantity", "unit_cost", "total_cost"), parent_file_name="inventory_transactions.csv", parent_id_field="inventory_transaction_id", parent_record_type="inventory_transaction"),
    ERPRecordDataset("cycle_count_lines.csv", "cycle_count_line", "cycle_count_line_id", ("cycle_count_id", "item_id"), "Inventory", "Inventory", "Cycle Count Lines", status_field="", parent_file_name="cycle_counts.csv", parent_id_field="cycle_count_id", parent_record_type="cycle_count"),
    ERPRecordDataset("ar_invoice_lines.csv", "ar_invoice_line", "ar_invoice_line_id", ("ar_invoice_id", "line_number"), "AR", "Accounts Receivable", "AR Invoice Lines", status_field="", amount_fields=("quantity", "unit_price", "line_amount"), parent_file_name="ar_invoices.csv", parent_id_field="ar_invoice_id", parent_record_type="ar_invoice"),
    ERPRecordDataset("cash_receipt_applications.csv", "cash_receipt_application", "cash_receipt_application_id", ("cash_receipt_id", "ar_invoice_id"), "AR", "Accounts Receivable", "Cash Receipt Applications", status_field="", amount_fields=("application_amount", "discount_taken", "writeoff_amount"), parent_file_name="cash_receipts.csv", parent_id_field="cash_receipt_id", parent_record_type="cash_receipt"),
    ERPRecordDataset("depreciation_schedule_lines.csv", "depreciation_schedule_line", "depreciation_schedule_line_id", ("depreciation_schedule_id", "period_number"), "Fixed Assets", "Fixed Assets", "Depreciation Schedule Lines", status_field="", amount_fields=("depreciation_amount", "accumulated_depreciation", "net_book_value"), parent_file_name="depreciation_schedules.csv", parent_id_field="depreciation_schedule_id", parent_record_type="depreciation_schedule"),
    ERPRecordDataset("bank_statement_lines.csv", "bank_statement_line", "bank_statement_line_id", ("bank_statement_id", "line_number"), "Cash Management", "Cash Management", "Bank Statement Lines", status_field="matched_status", valid_statuses=_statuses("Unmatched", "Matched", "Exception"), amount_fields=("amount", "running_balance"), parent_file_name="bank_statements.csv", parent_id_field="bank_statement_id", parent_record_type="bank_statement"),
    ERPRecordDataset("bank_reconciliation_matches.csv", "bank_reconciliation_match", "bank_reconciliation_match_id", ("bank_reconciliation_id", "bank_statement_line_id", "cash_ledger_entry_id"), "Cash Management", "Cash Management", "Bank Reconciliation Matches", status_field="match_status", valid_statuses=_statuses("Matched", "Reopened", "Voided"), amount_fields=("statement_amount", "ledger_amount", "difference_amount"), parent_file_name="bank_reconciliations.csv", parent_id_field="bank_reconciliation_id", parent_record_type="bank_reconciliation"),
    ERPRecordDataset("budget_lines.csv", "budget_line", "budget_line_id", ("budget_version_id", "period_id", "account_code", "department", "project"), "Planning & Analytics", "Planning & Analytics", "Budget Lines", status_field="line_status", valid_statuses=_statuses("Active", "Voided"), amount_fields=("budget_amount",), parent_file_name="budget_versions.csv", parent_id_field="budget_version_id", parent_record_type="budget_version"),
    ERPRecordDataset("forecast_lines.csv", "forecast_line", "forecast_line_id", ("forecast_version_id", "period_id", "account_code", "department", "project"), "Planning & Analytics", "Planning & Analytics", "Forecast Lines", status_field="line_status", valid_statuses=_statuses("Active", "Voided"), amount_fields=("forecast_amount", "driver_value", "driver_rate"), parent_file_name="forecast_versions.csv", parent_id_field="forecast_version_id", parent_record_type="forecast_version"),
    ERPRecordDataset("forecast_assumptions.csv", "forecast_assumption", "forecast_assumption_id", ("forecast_version_id", "assumption_code"), "Planning & Analytics", "Planning & Analytics", "Forecast Assumptions", status_field="status", valid_statuses=_statuses("Active", "Inactive"), amount_fields=("assumption_value",), parent_file_name="forecast_versions.csv", parent_id_field="forecast_version_id", parent_record_type="forecast_version"),
    ERPRecordDataset("subledger_posting_run_lines.csv", "subledger_posting_run_line", "subledger_posting_run_line_id", ("subledger_posting_run_id", "line_number"), "GL", "General Ledger", "Subledger Posting Lines", status_field="posting_status", valid_statuses=_statuses("Ready", "Exception", "Posted", "Skipped"), amount_fields=("debit_total", "credit_total"), parent_file_name="subledger_posting_runs.csv", parent_id_field="subledger_posting_run_id", parent_record_type="subledger_posting_run"),
    ERPRecordDataset("subledger_gl_links.csv", "subledger_gl_link", "subledger_gl_link_id", ("source_document_type", "source_document_id"), "GL", "General Ledger", "Subledger GL Links", status_field="", parent_file_name="subledger_posting_runs.csv", parent_id_field="subledger_posting_run_id", parent_record_type="subledger_posting_run"),
    ERPRecordDataset("subledger_posting_exceptions.csv", "subledger_posting_exception", "subledger_posting_exception_id", ("subledger_posting_run_id", "source_document_id", "exception_code"), "GL", "General Ledger", "Subledger Posting Exceptions", status_field="severity", valid_statuses=_statuses("Warning", "Hard Error"), parent_file_name="subledger_posting_runs.csv", parent_id_field="subledger_posting_run_id", parent_record_type="subledger_posting_run"),
)

ALL_DATASETS = DATASETS + CHILD_DATASETS


def default_taxonomy() -> dict[str, Any]:
    subject_areas = [
        "GL",
        "AP",
        "Procurement",
        "Inventory",
        "AR",
        "Fixed Assets",
        "Financial Close",
        "Cash Management",
        "Planning & Analytics",
        "Administration",
        "Reporting",
    ]
    entries = [
        {
            "module": "ERP",
            "domain": dataset.domain,
            "workflow": dataset.workflow,
            "action": "workflow_commit",
            "record_type": dataset.record_type,
            "record_id_field_expectations": dataset.id_field,
            "lifecycle_status_semantics": sorted(dataset.valid_statuses) if dataset.valid_statuses else ["line_or_detail_record"],
            "source_workflow_semantics": "Committed records identify the workflow that created or last changed the record.",
            "source_operation_id_semantics": "Committed records should reference the audit event operation_id that created or last changed the record.",
            "analytics_category": "operational_record",
            "analytics_subject_area": dataset.subject_area,
        }
        for dataset in DATASETS
    ]
    entries.append(
        {
            "module": "ERP",
            "domain": "Reporting",
            "workflow": "Read-only ERP Reports",
            "action": "report_read",
            "record_type": "report_result",
            "record_id_field_expectations": "not_persisted",
            "lifecycle_status_semantics": ["read_only"],
            "source_workflow_semantics": "Read-only reports should not create source workflow metadata.",
            "source_operation_id_semantics": "Read-only reports should not append workflow operation events.",
            "analytics_category": "reporting",
            "analytics_subject_area": "Reporting",
        }
    )
    entries.append(
        {
            "module": "ERP",
            "domain": "Administration",
            "workflow": "Configuration Resolvers",
            "action": "resolver_read",
            "record_type": "configuration_resolver_result",
            "record_id_field_expectations": "not_persisted",
            "lifecycle_status_semantics": ["read_only", "configured", "not_configured"],
            "source_workflow_semantics": "Resolver reads expose active admin configuration without mutating source records.",
            "source_operation_id_semantics": "Resolver reads do not append workflow operation events.",
            "analytics_category": "configuration_visibility",
            "analytics_subject_area": "Administration",
            "metadata_semantics": [
                "document numbering consumption appears in parent workflow audit result_summary when a configured sequence is consumed.",
                "payment_terms_source and due-date suggestion metadata identify configured payment terms without overriding supplied dates.",
                "tax_code_applied metadata identifies configured tax-code lookup and safe calculated tax preview values without overriding supplied tax amounts.",
                "reason_code_source metadata identifies configured, inactive, or manual fallback reason-code usage.",
                "approval_rule_applied preview metadata identifies matched threshold rules without bypassing approval workflows.",
                "module_settings_applied metadata identifies configured or defaulted module setting evidence.",
            ],
        }
    )
    return {
        "status": "ok",
        "version": "ERP-15-02",
        "subject_areas": subject_areas,
        "entries": entries,
    }


class ERPAnalyticsReadinessService:
    """Read-only analytics readiness service over committed ERP records."""

    def __init__(
        self,
        *,
        data_root: Path = ERP_DATA_ROOT,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
        taxonomy_path: Path = ANALYTICS_TAXONOMY_PATH,
    ) -> None:
        self.data_root = data_root
        self.workflow_operations_path = workflow_operations_path
        self.taxonomy_path = taxonomy_path

    def event_taxonomy(self) -> dict[str, Any]:
        payload = read_erp_json(self.taxonomy_path, default=None)
        if isinstance(payload, dict):
            return _json_safe(payload)
        return default_taxonomy()

    def workflow_events(self, *, filters: dict[str, Any] | None = None, limit: int = 500) -> dict[str, Any]:
        clean_filters = self._clean_filters(filters or {})
        rows = [event for event in self._events() if self._matches_event(event, clean_filters)]
        rows.sort(key=lambda event: event.get("timestamp", ""), reverse=True)
        limited_rows = rows[: max(1, min(limit, 2000))]
        return {
            "status": "ok",
            "generated_at": normalize_timestamp(),
            "filters_applied": self._public_filters(clean_filters),
            "count": len(limited_rows),
            "total_count": len(rows),
            "events": limited_rows,
        }

    def workflow_summary(self, *, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        clean_filters = self._clean_filters(filters or {})
        events = [event for event in self._events() if self._matches_event(event, clean_filters)]
        return {
            "status": "ok",
            "generated_at": normalize_timestamp(),
            "filters_applied": self._public_filters(clean_filters),
            "total_event_count": len(events),
            "module_count": len({event["module"] for event in events if event.get("module")}),
            "workflow_count": len({event["workflow"] for event in events if event.get("workflow")}),
            "actor_count": len({event["actor"] for event in events if event.get("actor")}),
            "confirmed_commit_count": sum(1 for event in events if bool(event.get("confirm_generation"))),
            "unconfirmed_event_count": sum(1 for event in events if not bool(event.get("confirm_generation"))),
            "authorization_denied_count": sum(1 for event in events if event.get("authorization_result") == "denied"),
            "events_by_module": _counter(events, "module"),
            "events_by_domain": _counter(events, "domain"),
            "events_by_workflow": _counter(events, "workflow"),
            "events_by_action": _counter(events, "action"),
            "events_by_actor": _counter(events, "actor"),
            "events_by_role": _counter(events, "role"),
            "events_by_day": _counter_by_day(events),
        }

    def data_quality(self, *, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        clean_filters = self._clean_filters(filters or {})
        events_by_operation_id = {event["operation_id"]: event for event in self._events() if event.get("operation_id")}
        record_indexes = self._record_indexes()
        fiscal_periods = {row.get("period_id", ""): row for row in self._read_dataset_rows(self._dataset_by_file("fiscal_periods.csv"))}
        issues: list[dict[str, Any]] = []
        pass_count = 0
        total_count = 0
        records_scanned = 0
        files_checked: list[str] = []

        for dataset in ALL_DATASETS:
            if not self._dataset_matches(dataset, clean_filters):
                continue
            files_checked.append(dataset.file_name)
            rows = [row for row in self._read_dataset_rows(dataset) if self._row_matches(row, clean_filters)]
            records_scanned += len(rows)
            seen_business_keys: dict[str, str] = {}
            for row in rows:
                record_id = str(row.get(dataset.id_field, "")).strip()
                checks = self._check_record(
                    dataset,
                    row,
                    record_id,
                    seen_business_keys,
                    events_by_operation_id,
                    record_indexes,
                    fiscal_periods,
                )
                total_count += len(checks)
                for check in checks:
                    if check["severity"] == "Pass":
                        pass_count += 1
                    else:
                        issues.append(check)

        event_checks = self._check_event_orphans(record_indexes)
        total_count += len(event_checks)
        for check in event_checks:
            if check["severity"] == "Pass":
                pass_count += 1
            else:
                issues.append(check)

        error_count = sum(1 for issue in issues if issue["severity"] == "Error")
        warning_count = sum(1 for issue in issues if issue["severity"] == "Warning")
        return {
            "status": "ok",
            "generated_at": normalize_timestamp(),
            "filters_applied": self._public_filters(clean_filters),
            "total_check_count": total_count,
            "passed_check_count": pass_count,
            "warning_count": warning_count,
            "failed_check_count": error_count,
            "files_checked": files_checked,
            "records_scanned": records_scanned,
            "issues": issues,
        }

    def record_lineage(self, *, record_type: str, record_id: str) -> dict[str, Any]:
        record_type = record_type.strip()
        record_id = record_id.strip()
        dataset = self._dataset_by_record_type(record_type)
        warnings: list[str] = []
        if not dataset or not record_id:
            return self._empty_lineage(record_type, record_id, ["Record type and record id are required."])

        record = self._find_record(dataset, record_id)
        if not record:
            return self._empty_lineage(record_type, record_id, [f"{record_type} {record_id} was not found."])

        source_workflow = str(record.get("source_workflow", "")).strip()
        source_operation_id = str(record.get("source_operation_id", "")).strip()
        events = self._events()
        creating_event = next((event for event in events if event.get("operation_id") == source_operation_id), None)
        if not source_workflow:
            warnings.append("Record is missing source_workflow.")
        if not source_operation_id:
            warnings.append("Record is missing source_operation_id.")
        elif creating_event is None:
            warnings.append("source_operation_id does not match an audit event.")

        related_events = [
            event
            for event in events
            if event.get("record_type") == record_type and event.get("record_id") == record_id
        ]
        if creating_event and creating_event not in related_events:
            related_events.append(creating_event)

        parent_records = self._parent_records(dataset, record)
        child_records = self._child_records(dataset, record_id)
        lifecycle_statuses = sorted(
            {
                str(value)
                for value in [
                    record.get(dataset.status_field) if dataset.status_field else "",
                    *(event.get("status_before") for event in related_events),
                    *(event.get("status_after") for event in related_events),
                ]
                if value
            }
        )
        return {
            "status": "ok",
            "record_type": record_type,
            "record_id": record_id,
            "record": record,
            "source_workflow": source_workflow,
            "source_operation_id": source_operation_id,
            "creating_event": creating_event,
            "related_events": related_events,
            "parent_records": parent_records,
            "child_records": child_records,
            "lifecycle_statuses": lifecycle_statuses,
            "lineage_warnings": warnings,
        }

    def module_coverage(self, *, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        clean_filters = self._clean_filters(filters or {})
        taxonomy = self.event_taxonomy()
        entries = taxonomy.get("entries", []) if isinstance(taxonomy, dict) else []
        events = [event for event in self._events() if self._matches_event(event, clean_filters)]
        quality = self.data_quality(filters=filters)
        issue_counts: dict[str, Counter[str]] = defaultdict(Counter)
        for issue in quality["issues"]:
            issue_counts[issue.get("module", "Unassigned")][issue["severity"]] += 1

        modules: list[dict[str, Any]] = []
        for subject_area in taxonomy.get("subject_areas", []):
            datasets = [dataset for dataset in ALL_DATASETS if dataset.subject_area == subject_area]
            records = [row for dataset in datasets for row in self._read_dataset_rows(dataset)]
            module_events = [event for event in events if event.get("analytics_subject_area") == subject_area]
            taxonomy_count = sum(1 for entry in entries if entry.get("analytics_subject_area") == subject_area)
            with_source = sum(1 for row in records if str(row.get("source_operation_id", "")).strip())
            missing_source = max(len(records) - with_source, 0)
            errors = issue_counts[subject_area]["Error"]
            warnings = issue_counts[subject_area]["Warning"]
            score, readiness_status = _readiness_score(
                records_scanned=len(records),
                event_count=len(module_events),
                taxonomy_count=taxonomy_count,
                missing_source=missing_source,
                error_count=errors,
                warning_count=warnings,
            )
            modules.append(
                {
                    "module": subject_area,
                    "domain_count": len({dataset.domain for dataset in datasets}),
                    "workflow_count": len({dataset.workflow for dataset in datasets}),
                    "event_count": len(module_events),
                    "configured_taxonomy_count": taxonomy_count,
                    "records_scanned": len(records),
                    "records_with_source_operation_id": with_source,
                    "records_missing_source_operation_id": missing_source,
                    "data_quality_error_count": errors,
                    "data_quality_warning_count": warnings,
                    "readiness_score": score,
                    "readiness_status": readiness_status,
                }
            )
        return {
            "status": "ok",
            "generated_at": normalize_timestamp(),
            "filters_applied": self._public_filters(clean_filters),
            "modules": modules,
        }

    def _events(self) -> list[dict[str, Any]]:
        payload = read_erp_json(self.workflow_operations_path, default=[])
        if not isinstance(payload, list):
            return []
        taxonomy_lookup = self._taxonomy_lookup()
        return [self._normalize_event(event, taxonomy_lookup) for event in payload if isinstance(event, dict)]

    def _normalize_event(self, event: dict[str, Any], taxonomy_lookup: dict[str, dict[str, Any]]) -> dict[str, Any]:
        normalized = _json_safe(event)
        for key, value in OLDER_EVENT_DEFAULTS.items():
            normalized.setdefault(key, value)
        normalized.setdefault("confirm_generation", False)
        normalized.setdefault("request_summary", {})
        normalized.setdefault("result_summary", {})
        record_type = str(normalized.get("record_type", ""))
        lookup = taxonomy_lookup.get(record_type, {})
        return {
            "operation_id": normalized.get("operation_id", ""),
            "module": normalized.get("module", ""),
            "domain": normalized.get("domain", ""),
            "workflow": normalized.get("workflow", ""),
            "action": normalized.get("action", ""),
            "record_type": record_type,
            "record_id": normalized.get("record_id", ""),
            "status_before": normalized.get("status_before", ""),
            "status_after": normalized.get("status_after", ""),
            "actor": normalized.get("actor", ""),
            "role": normalized.get("role", "not_recorded"),
            "timestamp": normalized.get("timestamp", ""),
            "confirm_generation": bool(normalized.get("confirm_generation")),
            "permission_checked": normalized.get("permission_checked", "not_recorded"),
            "authorization_result": normalized.get("authorization_result", "not_recorded"),
            "source_category": lookup.get("analytics_category", "workflow_operation"),
            "analytics_subject_area": lookup.get("analytics_subject_area") or _subject_from_domain(normalized.get("domain", "")),
            "request_summary": normalized.get("request_summary", {}),
            "result_summary": normalized.get("result_summary", {}),
        }

    def _check_record(
        self,
        dataset: ERPRecordDataset,
        row: dict[str, str],
        record_id: str,
        seen_business_keys: dict[str, str],
        events_by_operation_id: dict[str, dict[str, Any]],
        record_indexes: dict[str, set[str]],
        fiscal_periods: dict[str, dict[str, str]],
    ) -> list[dict[str, Any]]:
        checks: list[dict[str, Any]] = []
        business_key = _business_key(row, dataset.business_key_fields)
        checks.append(self._field_required(dataset, row, record_id, dataset.id_field, "missing_required_business_key"))
        for field_name in dataset.business_key_fields:
            checks.append(self._field_required(dataset, row, record_id, field_name, "missing_required_business_key"))
        if business_key and business_key in seen_business_keys:
            checks.append(
                self._issue(
                    "Error",
                    "duplicate_business_key",
                    dataset,
                    record_id,
                    ",".join(dataset.business_key_fields),
                    f"Duplicate business key {business_key}.",
                    "Update the duplicate record so each operational business key is unique.",
                )
            )
        elif business_key:
            seen_business_keys[business_key] = record_id

        if dataset.status_field:
            status = str(row.get(dataset.status_field, "")).strip()
            if not status:
                checks.append(self._issue("Error", "missing_status", dataset, record_id, dataset.status_field, "Record is missing status.", "Populate a valid lifecycle status."))
            elif dataset.valid_statuses and status not in dataset.valid_statuses:
                checks.append(self._issue("Error", "invalid_status", dataset, record_id, dataset.status_field, f"Status {status} is not valid for {dataset.record_type}.", "Use one of the supported lifecycle statuses."))
            else:
                checks.append(self._pass(dataset, record_id, dataset.status_field, "valid_status"))

        for field_name in ("created_at", "created_by", "source_workflow", "source_operation_id"):
            if not dataset.source_expected and field_name.startswith("source_"):
                continue
            severity = "Error" if field_name == "source_operation_id" else "Warning"
            code = f"missing_{field_name}"
            value = str(row.get(field_name, "")).strip()
            if not value:
                checks.append(self._issue(severity, code, dataset, record_id, field_name, f"Record is missing {field_name}.", f"Populate {field_name} from the committing workflow."))
            else:
                checks.append(self._pass(dataset, record_id, field_name, code))

        source_operation_id = str(row.get("source_operation_id", "")).strip()
        if source_operation_id:
            if source_operation_id not in events_by_operation_id:
                checks.append(self._issue("Error", "source_operation_id_not_found", dataset, record_id, "source_operation_id", "source_operation_id does not match an audit event.", "Verify the record source_operation_id points to metadata/workflow_operations.json."))
            else:
                checks.append(self._pass(dataset, record_id, "source_operation_id", "source_operation_id_found"))

        if dataset.parent_file_name:
            parent_ids = record_indexes.get(dataset.parent_file_name, set())
            parent_id = str(row.get(dataset.parent_id_field, "")).strip()
            if not parent_id or parent_id not in parent_ids:
                checks.append(self._issue("Error", "orphan_line_record", dataset, record_id, dataset.parent_id_field, "Line/detail record does not have a matching parent header.", "Create or restore the parent header record before analytics export."))
            else:
                checks.append(self._pass(dataset, record_id, dataset.parent_id_field, "parent_header_found"))

        checks.extend(self._amount_checks(dataset, row, record_id))
        checks.extend(self._status_conflict_checks(dataset, row, record_id, fiscal_periods))
        return checks

    def _check_event_orphans(self, record_indexes: dict[str, set[str]]) -> list[dict[str, Any]]:
        checks: list[dict[str, Any]] = []
        record_type_to_file = {dataset.record_type: dataset.file_name for dataset in ALL_DATASETS}
        for event in self._events():
            record_type = event.get("record_type", "")
            record_id = str(event.get("record_id", "")).strip()
            file_name = record_type_to_file.get(record_type)
            if not record_type or not record_id or not file_name:
                continue
            if record_id not in record_indexes.get(file_name, set()):
                dataset = self._dataset_by_record_type(record_type)
                if dataset:
                    checks.append(self._issue("Warning", "orphan_workflow_event_record_id", dataset, record_id, dataset.id_field, "Workflow event record_id was not found in committed records.", "Confirm whether the record was intentionally removed or restore the committed record."))
            elif self._dataset_by_record_type(record_type):
                checks.append(self._pass(self._dataset_by_record_type(record_type), record_id, "record_id", "workflow_event_record_found"))
        return checks

    def _amount_checks(self, dataset: ERPRecordDataset, row: dict[str, str], record_id: str) -> list[dict[str, Any]]:
        checks: list[dict[str, Any]] = []
        for field_name in dataset.amount_fields:
            value = str(row.get(field_name, "")).strip()
            if not value:
                continue
            try:
                amount = float(value)
            except ValueError:
                checks.append(self._issue("Warning", "nonnumeric_amount", dataset, record_id, field_name, f"{field_name} is not numeric.", "Use a numeric amount or quantity value."))
                continue
            if amount < 0:
                checks.append(self._issue("Error", "negative_amount_quantity", dataset, record_id, field_name, f"{field_name} is negative where negatives are not expected.", "Review the source workflow and use an explicit reversal workflow when negative values are required."))
            else:
                checks.append(self._pass(dataset, record_id, field_name, "nonnegative_amount_quantity"))
        return checks

    def _status_conflict_checks(
        self,
        dataset: ERPRecordDataset,
        row: dict[str, str],
        record_id: str,
        fiscal_periods: dict[str, dict[str, str]],
    ) -> list[dict[str, Any]]:
        checks: list[dict[str, Any]] = []
        status = str(row.get(dataset.status_field, "")).strip() if dataset.status_field else ""
        if status == "Draft" and str(row.get("posted_at", "")).strip():
            checks.append(self._issue("Error", "posted_record_draft_status_conflict", dataset, record_id, dataset.status_field, "Record is Draft but has posted_at populated.", "Correct lifecycle status or remove posting metadata."))
        elif status:
            checks.append(self._pass(dataset, record_id, dataset.status_field, "posted_status_consistency"))

        if status == "Posted":
            approval_status = str(row.get("approval_status", "")).strip()
            if approval_status and approval_status in {"Draft", "Not Submitted", "Pending Approval", "Rejected"}:
                checks.append(self._issue("Error", "posted_record_mutable_status_conflict", dataset, record_id, "approval_status", "Posted record has a mutable or unapproved approval status.", "Align approval_status with the posted lifecycle state."))
            period_id = str(row.get("period_id", "")).strip()
            period = fiscal_periods.get(period_id)
            if period and period.get("status") == "Closed" and _after(row.get("posted_at"), period.get("closed_at")):
                checks.append(self._issue("Error", "closed_period_posting_violation", dataset, record_id, "period_id", "Record appears posted after the fiscal period was closed.", "Reverse and repost through an explicitly reopened period workflow."))
        return checks

    def _field_required(
        self,
        dataset: ERPRecordDataset,
        row: dict[str, str],
        record_id: str,
        field_name: str,
        code: str,
    ) -> dict[str, Any]:
        if str(row.get(field_name, "")).strip():
            return self._pass(dataset, record_id, field_name, code)
        return self._issue("Error", code, dataset, record_id, field_name, f"Required field {field_name} is missing.", f"Populate {field_name} before analytics export.")

    def _pass(self, dataset: ERPRecordDataset | None, record_id: str, field_name: str, code: str) -> dict[str, Any]:
        return self._issue("Pass", code, dataset, record_id, field_name, "Check passed.", "")

    def _issue(
        self,
        severity: str,
        check_code: str,
        dataset: ERPRecordDataset | None,
        record_id: str,
        field_name: str,
        issue_summary: str,
        recommended_remediation: str,
    ) -> dict[str, Any]:
        return {
            "severity": severity,
            "check_code": check_code,
            "file_name": dataset.file_name if dataset else "",
            "record_type": dataset.record_type if dataset else "",
            "record_id": record_id,
            "field_name": field_name,
            "issue_summary": issue_summary,
            "recommended_remediation": recommended_remediation,
            "module": dataset.subject_area if dataset else "",
            "domain": dataset.domain if dataset else "",
        }

    def _record_indexes(self) -> dict[str, set[str]]:
        return {
            dataset.file_name: {
                str(row.get(dataset.id_field, "")).strip()
                for row in self._read_dataset_rows(dataset)
                if str(row.get(dataset.id_field, "")).strip()
            }
            for dataset in ALL_DATASETS
        }

    def _read_dataset_rows(self, dataset: ERPRecordDataset | None) -> list[dict[str, str]]:
        if not dataset:
            return []
        path = self.data_root / dataset.file_name
        if dataset.file_name.endswith(".json"):
            payload = read_erp_json(path, default=[])
            return payload if isinstance(payload, list) else []
        return read_erp_csv(path)

    def _find_record(self, dataset: ERPRecordDataset, record_id: str) -> dict[str, str] | None:
        return next((row for row in self._read_dataset_rows(dataset) if str(row.get(dataset.id_field, "")).strip() == record_id), None)

    def _parent_records(self, dataset: ERPRecordDataset, record: dict[str, str]) -> list[dict[str, str]]:
        if not dataset.parent_file_name:
            return []
        parent_dataset = self._dataset_by_file(dataset.parent_file_name)
        parent_id = str(record.get(dataset.parent_id_field, "")).strip()
        parent = self._find_record(parent_dataset, parent_id) if parent_dataset and parent_id else None
        if not parent or not parent_dataset:
            return []
        return [{"record_type": parent_dataset.record_type, "record_id": parent_id, "file_name": parent_dataset.file_name}]

    def _child_records(self, dataset: ERPRecordDataset, record_id: str) -> list[dict[str, str]]:
        children: list[dict[str, str]] = []
        for child_dataset in ALL_DATASETS:
            if child_dataset.parent_file_name != dataset.file_name:
                continue
            for row in self._read_dataset_rows(child_dataset):
                if str(row.get(child_dataset.parent_id_field, "")).strip() == record_id:
                    children.append(
                        {
                            "record_type": child_dataset.record_type,
                            "record_id": str(row.get(child_dataset.id_field, "")).strip(),
                            "file_name": child_dataset.file_name,
                        }
                    )
        return children

    def _empty_lineage(self, record_type: str, record_id: str, warnings: list[str]) -> dict[str, Any]:
        return {
            "status": "not_found",
            "record_type": record_type,
            "record_id": record_id,
            "source_workflow": "",
            "source_operation_id": "",
            "creating_event": None,
            "related_events": [],
            "parent_records": [],
            "child_records": [],
            "lifecycle_statuses": [],
            "lineage_warnings": warnings,
        }

    def _dataset_by_file(self, file_name: str) -> ERPRecordDataset | None:
        return next((dataset for dataset in ALL_DATASETS if dataset.file_name == file_name), None)

    def _dataset_by_record_type(self, record_type: str) -> ERPRecordDataset | None:
        return next((dataset for dataset in ALL_DATASETS if dataset.record_type == record_type), None)

    def _taxonomy_lookup(self) -> dict[str, dict[str, Any]]:
        taxonomy = self.event_taxonomy()
        entries = taxonomy.get("entries", []) if isinstance(taxonomy, dict) else []
        return {str(entry.get("record_type", "")): entry for entry in entries if isinstance(entry, dict)}

    def _dataset_matches(self, dataset: ERPRecordDataset, filters: dict[str, Any]) -> bool:
        return all(
            not filters.get(key)
            or str(value).lower() == str(filters[key]).lower()
            for key, value in {
                "domain": dataset.domain,
                "workflow": dataset.workflow,
                "record_type": dataset.record_type,
            }.items()
        )

    def _row_matches(self, row: dict[str, str], filters: dict[str, Any]) -> bool:
        for field_name in ("source_workflow", "source_operation_id"):
            expected = filters.get(field_name)
            if expected and str(row.get(field_name, "")).lower() != str(expected).lower():
                return False
        return True

    def _matches_event(self, event: dict[str, Any], filters: dict[str, Any]) -> bool:
        for field_name in (
            "module",
            "domain",
            "workflow",
            "action",
            "record_type",
            "record_id",
            "actor",
            "role",
            "status_before",
            "status_after",
        ):
            expected = filters.get(field_name)
            if expected and str(event.get(field_name, "")).lower() != str(expected).lower():
                return False
        if filters.get("source_workflow") and str(event.get("workflow", "")).lower() != str(filters["source_workflow"]).lower():
            return False
        if filters.get("source_operation_id") and str(event.get("operation_id", "")).lower() != str(filters["source_operation_id"]).lower():
            return False
        timestamp = _parse_datetime(event.get("timestamp"))
        if filters.get("start_date") and (not timestamp or timestamp < filters["start_date"]):
            return False
        if filters.get("end_date") and (not timestamp or timestamp > filters["end_date"]):
            return False
        return True

    @staticmethod
    def _clean_filters(filters: dict[str, Any]) -> dict[str, Any]:
        clean: dict[str, Any] = {}
        for key, value in filters.items():
            if value in (None, ""):
                continue
            if key in {"start_date", "end_date"}:
                parsed = _parse_datetime(value)
                if parsed is not None:
                    clean[key] = parsed
            else:
                clean[key] = str(value)
        return clean

    @staticmethod
    def _public_filters(filters: dict[str, Any]) -> dict[str, Any]:
        return {
            key: normalize_timestamp(value) if isinstance(value, datetime) else value
            for key, value in filters.items()
        }


def _counter(events: list[dict[str, Any]], field_name: str) -> dict[str, int]:
    return dict(Counter(str(event.get(field_name) or "Not recorded") for event in events))


def _counter_by_day(events: list[dict[str, Any]]) -> dict[str, int]:
    return dict(Counter(str(event.get("timestamp", ""))[:10] or "Not recorded" for event in events))


def _parse_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        timestamp = value
    else:
        text = str(value)
        try:
            timestamp = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            try:
                timestamp = datetime.fromisoformat(f"{text}T00:00:00+00:00")
            except ValueError:
                return None
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    return timestamp.astimezone(UTC)


def _business_key(row: dict[str, str], fields: tuple[str, ...]) -> str:
    values = [str(row.get(field_name, "")).strip() for field_name in fields]
    return "|".join(values) if all(values) else ""


def _after(left: Any, right: Any) -> bool:
    left_timestamp = _parse_datetime(left)
    right_timestamp = _parse_datetime(right)
    return bool(left_timestamp and right_timestamp and left_timestamp > right_timestamp)


def _subject_from_domain(domain: Any) -> str:
    text = str(domain or "")
    if text == "General Ledger":
        return "GL"
    if text == "Accounts Payable":
        return "AP"
    if text == "Accounts Receivable":
        return "AR"
    if text in {"Administration", "Procurement", "Inventory", "Fixed Assets", "Financial Close", "Cash Management"}:
        return text
    return "Reporting" if "Report" in text else "Unassigned"


def _readiness_score(
    *,
    records_scanned: int,
    event_count: int,
    taxonomy_count: int,
    missing_source: int,
    error_count: int,
    warning_count: int,
) -> tuple[int, str]:
    if records_scanned == 0 and event_count == 0:
        return 0, "Not Started"
    missing_penalty = round((missing_source / max(records_scanned, 1)) * 40)
    issue_penalty = min(60, error_count * 10 + warning_count * 5)
    taxonomy_credit = 10 if taxonomy_count else 0
    event_credit = 10 if event_count else 0
    score = max(0, min(100, 80 + taxonomy_credit + event_credit - missing_penalty - issue_penalty))
    if score >= 90 and error_count == 0:
        return score, "Ready"
    return score, "Needs Attention"
