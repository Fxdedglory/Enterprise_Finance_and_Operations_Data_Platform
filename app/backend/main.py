"""Backend API for operating and monitoring the ERP simulator."""

from __future__ import annotations

import copy
import json
import logging
import os
import time
import uuid
from datetime import date
from pathlib import Path
from threading import RLock
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from app.backend.adls_smoke import CONFIRMATION_PHRASE, run_adls_smoke_upload
from app.backend.config import Settings, get_settings
from app.backend.erp_accounting_configuration import (
    AccountingConfigurationService,
    AccountingDiagnosticsRequest,
    AccountingRemediationActionRequest,
    AccountingRemediationApplyRequest,
    AccountingRemediationGenerateRequest,
)
from app.backend.erp_admin_config import (
    AdminConfigRecordRequest,
    AdminConfigService,
    AdminConfigStatusRequest,
)
from app.backend.erp_analytics import ERPAnalyticsReadinessService
from app.backend.erp_ap_invoices import (
    APInvoiceActionRequest,
    APInvoiceCreateRequest,
    APInvoicesService,
    APInvoiceUpdateRequest,
)
from app.backend.erp_ap_reports import APReportFilters, APReportsService
from app.backend.erp_ar_invoices import (
    ARInvoiceActionRequest,
    ARInvoiceCreateRequest,
    ARInvoicesService,
    ARInvoiceUpdateRequest,
)
from app.backend.erp_ar_reports import ARReportFilters, ARReportsService
from app.backend.erp_audit_log import AuditLogService
from app.backend.erp_bank_reconciliation import (
    BankReconciliationActionRequest,
    BankReconciliationCreateRequest,
    BankReconciliationMatchRequest,
    BankReconciliationService,
    BankReconciliationStatusFilters,
    BankReconciliationUpdateRequest,
    BankStatementActionRequest,
    BankStatementCreateRequest,
    BankStatementUpdateRequest,
)
from app.backend.erp_budget_management import (
    BudgetLineActionRequest,
    BudgetLineCreateRequest,
    BudgetLineUpdateRequest,
    BudgetManagementService,
    BudgetVersionActionRequest,
    BudgetVersionCreateRequest,
    BudgetVersionUpdateRequest,
    BudgetVsActualFilters,
)
from app.backend.erp_cash_management import (
    BankAccountCreateRequest,
    BankAccountStatusRequest,
    BankAccountUpdateRequest,
    CashLedgerEntryActionRequest,
    CashLedgerEntryCreateRequest,
    CashManagementService,
    CashPositionFilters,
)
from app.backend.erp_cash_receipts import (
    CashReceiptActionRequest,
    CashReceiptApplyRequest,
    CashReceiptCreateRequest,
    CashReceiptsService,
    CashReceiptUpdateRequest,
)
from app.backend.erp_chart_of_accounts import (
    ChartAccountCreateRequest,
    ChartAccountStatusRequest,
    ChartAccountUpdateRequest,
    ChartOfAccountsService,
)
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_customers import (
    CustomerCreateRequest,
    CustomerManagementService,
    CustomerStatusRequest,
    CustomerUpdateRequest,
)
from app.backend.erp_cycle_counts import (
    CycleCountActionRequest,
    CycleCountCreateRequest,
    CycleCountResultsRequest,
    CycleCountsService,
    CycleCountUpdateRequest,
)
from app.backend.erp_depreciation import (
    DepreciationScheduleActionRequest,
    DepreciationScheduleGenerateRequest,
    DepreciationScheduleUpdateRequest,
    FixedAssetsDepreciationService,
)
from app.backend.erp_financial_close import (
    FinancialCloseActionRequest,
    FinancialCloseReadinessRequest,
    FinancialCloseService,
)
from app.backend.erp_financial_statements import (
    CashFlowStatementFilters,
    FinancialStatementFilters,
    FinancialStatementsService,
)
from app.backend.erp_fiscal_periods import (
    FiscalPeriodCreateRequest,
    FiscalPeriodsService,
    FiscalPeriodStatusRequest,
    FiscalPeriodUpdateRequest,
)
from app.backend.erp_fixed_asset_lifecycle import (
    FixedAssetDisposalCreateRequest,
    FixedAssetDisposalsService,
    FixedAssetDisposalUpdateRequest,
    FixedAssetLifecycleActionRequest,
    FixedAssetTransferCreateRequest,
    FixedAssetTransfersService,
    FixedAssetTransferUpdateRequest,
)
from app.backend.erp_fixed_asset_reports import FixedAssetReportFilters, FixedAssetReportsService
from app.backend.erp_fixed_assets import (
    FixedAssetCapitalizationRequest,
    FixedAssetCreateRequest,
    FixedAssetsService,
    FixedAssetStatusRequest,
    FixedAssetUpdateRequest,
)
from app.backend.erp_forecast_management import (
    ForecastAssumptionRecordRequest,
    ForecastLineActionRequest,
    ForecastLineCreateRequest,
    ForecastLineUpdateRequest,
    ForecastManagementService,
    ForecastVersionActionRequest,
    ForecastVersionCreateRequest,
    ForecastVersionUpdateRequest,
    ForecastVsBudgetActualFilters,
)
from app.backend.erp_gl_reports import GLReportFilters, GLReportsService
from app.backend.erp_inventory import (
    InventoryItemCreateRequest,
    InventoryItemsService,
    InventoryItemStatusRequest,
    InventoryItemUpdateRequest,
    WarehouseCreateRequest,
    WarehousesService,
    WarehouseStatusRequest,
    WarehouseUpdateRequest,
)
from app.backend.erp_inventory_transactions import (
    InventoryTransactionActionRequest,
    InventoryTransactionCreateRequest,
    InventoryTransactionsService,
    InventoryTransactionUpdateRequest,
)
from app.backend.erp_inventory_valuation import InventoryValuationFilters, InventoryValuationService
from app.backend.erp_journal_entries import (
    JournalEntriesService,
    JournalEntryActionRequest,
    JournalEntryCreateRequest,
    JournalEntryUpdateRequest,
)
from app.backend.erp_payment_runs import (
    PaymentRunActionRequest,
    PaymentRunCreateRequest,
    PaymentRunsService,
    PaymentRunUpdateRequest,
)
from app.backend.erp_purchase_orders import (
    PurchaseOrderActionRequest,
    PurchaseOrderCreateRequest,
    PurchaseOrderFromRequisitionRequest,
    PurchaseOrdersService,
    PurchaseOrderUpdateRequest,
)
from app.backend.erp_purchase_requisitions import (
    PurchaseRequisitionActionRequest,
    PurchaseRequisitionCreateRequest,
    PurchaseRequisitionsService,
    PurchaseRequisitionUpdateRequest,
)
from app.backend.erp_rbac import ERPAuthorizationService
from app.backend.erp_receiving import (
    ReceiptCreateRequest,
    ReceiptVoidRequest,
    ReceivingService,
)
from app.backend.erp_subledger_posting import (
    SubledgerPostingRunActionRequest,
    SubledgerPostingRunCreateRequest,
    SubledgerPostingService,
)
from app.backend.erp_trial_balance import TrialBalanceFilters, TrialBalanceService
from app.backend.erp_vendors import (
    VendorCreateRequest,
    VendorManagementService,
    VendorStatusRequest,
    VendorUpdateRequest,
)
from app.backend.erp_workflow import (
    reset_audit_authorization_context,
    set_audit_authorization_context,
)
from app.backend.storage import SourceStore, create_source_store
from scripts.database_persistence import export_database_source_batches, load_seed_data_to_database
from scripts.export_source_batches import export_source_batches
from scripts.generation_service import (
    get_generation_status,
    read_generation_logs,
    read_generation_runs,
    request_continuous_stop,
    run_incremental_cycle,
    run_seed_cycle,
    run_validation_cycle,
)
from scripts.simulator_common import read_csv, safe_entity_name, utc_now
from scripts.validate_erp_data import validate_erp_data

APP_TITLE = "Enterprise ERP Simulator API"
APP_NAME = "erp-simulator"
STALE_THRESHOLD_MINUTES = 24 * 60
APP_STARTED_MONOTONIC = time.monotonic()
DASHBOARD_SUMMARY_CACHE_TTL_SECONDS = int(os.getenv("ERP_DASHBOARD_SUMMARY_CACHE_TTL_SECONDS", "60"))
PERFORMANCE_LOGGER = logging.getLogger("erp.performance")

_dashboard_summary_cache_lock = RLock()
_dashboard_summary_cache: dict[str, Any] = {
    "payload": None,
    "cached_at": None,
    "cached_at_monotonic": 0.0,
    "compute_ms": None,
}

KNOWN_EMPTY_SAMPLE_ENTITIES = {
    "netsuite": {
        "customers",
        "invoices",
        "purchase_orders",
        "sales_orders",
        "transaction_lines",
        "vendors",
    },
    "sap_hana": {
        "batches_lots",
        "inspection_lots",
        "inventory_movements",
        "nonconformance_events",
        "production_orders",
        "site_operations_status",
    },
}


class SeedRequest(BaseModel):
    seed: int = Field(default=42, ge=1)
    scale: int = Field(default=1, ge=1, le=20)
    confirm: bool = False


class IncrementalRequest(BaseModel):
    business_date: str = Field(default_factory=lambda: date.today().isoformat())
    seed: int = Field(default=42, ge=1)
    confirm: bool = False


class ExportRequest(BaseModel):
    batch_id: str | None = None
    confirm: bool = False


class AdlsSmokeUploadRequest(BaseModel):
    confirm: str = Field(default="")


def settings() -> Settings:
    return get_settings()


def source_store() -> SourceStore:
    current_settings = settings()
    return create_source_store(
        current_settings.storage_backend,
        current_settings.data_root,
        current_settings.database_url,
    )


def _is_database_mode() -> bool:
    return settings().storage_backend in {"postgres", "postgresql"}


def _storage_health() -> dict[str, Any]:
    try:
        return source_store().health_check()
    except Exception as exc:
        return {
            "status": "failed",
            "backend": settings().storage_backend,
            "database_configured": settings().is_database_configured,
            "message": str(exc),
        }


def _require_confirmation(*, confirmed: bool, action: str, message: str) -> None:
    if confirmed:
        return
    raise HTTPException(
        status_code=409,
        detail={
            "status": "confirmation_required",
            "action": action,
            "message": message,
        },
    )


def _csv_rows(source: str, entity: str, limit: int) -> list[dict[str, str]]:
    entity_name = safe_entity_name(entity)
    store = source_store()
    rows = store.read_table(source, entity_name, limit)
    if not rows and not store.table_exists(source, entity_name):
        if entity_name in KNOWN_EMPTY_SAMPLE_ENTITIES.get(source, set()):
            return []
        raise HTTPException(status_code=404, detail=f"Unknown source entity: {source}.{entity}")
    return rows


def _source_counts(source: str) -> dict[str, int]:
    try:
        return source_store().row_counts(source)
    except Exception:
        return {}


def _safe_frontend_file(root: Path, relative_path: str) -> Path:
    resolved_root = root.resolve()
    candidate = (resolved_root / relative_path).resolve()
    if not candidate.is_relative_to(resolved_root):
        raise HTTPException(status_code=404, detail="Frontend asset not found")
    return candidate


def _frontend_index_path() -> Path | None:
    current_settings = settings()
    if not current_settings.serve_frontend:
        return None
    index_path = current_settings.frontend_dist / "index.html"
    return index_path if index_path.exists() else None


def _read_source_table(source: str, table: str) -> list[dict[str, str]]:
    return source_store().read_table(source, table)


def _export_manifests() -> list[dict[str, Any]]:
    export_root = settings().export_root
    manifests = []
    if not export_root.exists():
        return manifests
    for manifest_path in sorted(export_root.glob("*/manifest.json"), reverse=True):
        try:
            manifests.append(json.loads(manifest_path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            manifests.append({"batch_id": manifest_path.parent.name, "status": "invalid_manifest"})
    return manifests


def _latest_export_manifest() -> dict[str, Any] | None:
    manifests = _export_manifests()
    return manifests[0] if manifests else None


def _validation_payload() -> dict[str, Any]:
    data_root = settings().data_root
    issues = validate_erp_data(data_root) if data_root.exists() else ["data root does not exist"]
    return {
        "status": "passed" if not issues else "failed",
        "issue_count": len(issues),
        "checked_at": utc_now(),
        "issues": [
            {
                "validation_issue_id": f"VAL-{idx + 1:03d}",
                "severity": "medium",
                "description": issue,
            }
            for idx, issue in enumerate(issues)
        ],
    }


def _latest_generation_run() -> dict[str, str] | None:
    runs = read_generation_runs(settings().data_root, limit=1)
    return runs[0] if runs else None


def _invalidate_dashboard_summary_cache() -> None:
    with _dashboard_summary_cache_lock:
        _dashboard_summary_cache.update(
            {
                "payload": None,
                "cached_at": None,
                "cached_at_monotonic": 0.0,
                "compute_ms": None,
            }
        )


def _top_tables(counts: dict[str, dict[str, int]], limit: int = 8) -> list[dict[str, Any]]:
    rows = [
        {"source_system": source, "source_table": table, "row_count": count}
        for source, tables in counts.items()
        for table, count in tables.items()
    ]
    return sorted(rows, key=lambda row: row["row_count"], reverse=True)[:limit]


def _build_metadata() -> dict[str, str]:
    current_settings = settings()
    return {
        "version": current_settings.app_version,
        "build_sha": current_settings.build_sha,
        "environment": current_settings.simulator_env,
    }


def _safe_export_summary(manifest: dict[str, Any] | None) -> dict[str, Any]:
    if not manifest:
        return {}
    tables = manifest.get("tables") or []
    return {
        "batch_id": manifest.get("batch_id"),
        "extraction_batch_id": manifest.get("extraction_batch_id"),
        "generated_at": manifest.get("generated_at"),
        "source_systems": manifest.get("source_systems", []),
        "table_count": len(tables),
        "tables": [
            {
                "source_system": row.get("source_system"),
                "source_table": row.get("source_table"),
                "row_count": row.get("row_count", 0),
                "schema_version": row.get("schema_version"),
                "checksum_sha256": row.get("checksum_sha256"),
            }
            for row in tables
        ],
        "total_row_count": manifest.get("total_row_count", 0),
    }


def _legacy_source_freshness_rows() -> list[dict[str, Any]]:
    latest_manifest = next(iter(_export_manifests()), None)
    if latest_manifest:
        return latest_manifest.get("tables", [])
    status = simulator_status()
    return [
        {
            "source_system": source,
            "source_table": table,
            "row_count": count,
            "status": "available" if count else "empty",
            "checked_at": status["checked_at"],
        }
        for source, tables in status["row_counts"].items()
        for table, count in tables.items()
    ]


def _monitoring_run_summary(run: dict[str, Any]) -> dict[str, Any]:
    row_count = run.get("row_count")
    if row_count is None:
        row_count = run.get("rows_affected")
    error_message = ""
    if run.get("status") == "failed":
        error_message = run.get("error_message") or run.get("message") or ""
    return {
        "run_id": run.get("generation_run_id") or run.get("run_id") or run.get("batch_id"),
        "run_type": run.get("generation_type") or run.get("run_type"),
        "status": run.get("status"),
        "started_at": run.get("started_at"),
        "finished_at": run.get("finished_at"),
        "duration_seconds": run.get("duration_seconds"),
        "rows_affected": row_count,
        "error_message": error_message,
    }


def _monitoring_run_history_payload() -> dict[str, Any]:
    generation_runs = read_generation_runs(settings().data_root, limit=25)
    validation = _validation_payload()
    manifests = _export_manifests()[:10]
    return {
        "app_name": APP_NAME,
        "recent_generation_runs": [_monitoring_run_summary(run) for run in generation_runs],
        "recent_validation_runs": [
            {
                "run_id": f"validation-{validation.get('checked_at', utc_now())}",
                "run_type": "validation",
                "status": validation.get("status"),
                "started_at": validation.get("checked_at"),
                "finished_at": validation.get("checked_at"),
                "duration_seconds": None,
                "rows_affected": 0,
                "error_message": "" if validation.get("status") == "passed" else "Validation issues present.",
            }
        ],
        "recent_export_runs": [
            {
                "run_id": manifest.get("extraction_batch_id") or manifest.get("batch_id"),
                "run_type": "export",
                "status": manifest.get("status", "succeeded"),
                "started_at": manifest.get("generated_at"),
                "finished_at": manifest.get("generated_at"),
                "duration_seconds": None,
                "rows_affected": manifest.get("total_row_count", 0),
                "error_message": "" if manifest.get("status", "succeeded") == "succeeded" else "Export issue present.",
            }
            for manifest in manifests
        ],
    }


def _empty_security_events() -> dict[str, Any]:
    return {
        "app_name": APP_NAME,
        "events": [],
        "schema_fields": [
            "event_id",
            "timestamp_utc",
            "app_name",
            "event_type",
            "severity",
            "user_id",
            "role",
            "ip_address",
            "hashed_ip",
            "user_agent",
            "route",
            "status_code",
            "message",
        ],
    }


def _empty_user_access_events() -> dict[str, Any]:
    return {
        "app_name": APP_NAME,
        "events": [],
        "schema_fields": [
            "event_id",
            "timestamp_utc",
            "app_name",
            "auth_event_type",
            "user_id",
            "username",
            "role",
            "is_internal_user",
            "is_external_user",
            "partner_org_id",
            "ip_address",
            "hashed_ip",
            "browser",
            "device_type",
            "cloudflare_ray_id",
            "success",
            "failure_reason",
        ],
    }


def _domain_snapshot() -> dict[str, Any]:
    invoices = _read_source_table("netsuite", "invoices")
    vendor_bills = _read_source_table("netsuite", "vendor_bills")
    inventory_movements = _read_source_table("sap_hana", "inventory_movements")
    production_orders = _read_source_table("sap_hana", "production_orders")
    nonconformance_events = _read_source_table("sap_hana", "nonconformance_events")
    vendors = _read_source_table("netsuite", "vendors")
    customers = _read_source_table("netsuite", "customers")

    revenue = sum(float(row["subtotal_amount"]) for row in invoices)
    ap_exposure = sum(float(row["amount_remaining"]) for row in vendor_bills)
    quality_cost = sum(float(row["estimated_quality_cost"]) for row in nonconformance_events)
    inventory_value = sum(float(row["valuation_amount"]) for row in inventory_movements)
    completed_orders = sum(
        1 for row in production_orders if row["order_status"] in {"Technically Complete", "Closed"}
    )

    return {
        "finance": {
            "invoice_count": len(invoices),
            "invoice_revenue": round(revenue, 2),
            "open_ap_exposure": round(ap_exposure, 2),
        },
        "inventory": {
            "movement_count": len(inventory_movements),
            "movement_valuation": round(inventory_value, 2),
            "quality_hold_movements": sum(1 for row in inventory_movements if row["movement_type"] == "343"),
        },
        "manufacturing": {
            "production_order_count": len(production_orders),
            "completed_order_count": completed_orders,
            "completion_rate": round(completed_orders / max(len(production_orders), 1), 3),
        },
        "quality": {
            "nonconformance_count": len(nonconformance_events),
            "estimated_quality_cost": round(quality_cost, 2),
        },
        "vendors": {"vendor_count": len(vendors), "high_risk_count": sum(1 for row in vendors if row["risk_tier"] == "High")},
        "customers": {"customer_count": len(customers)},
    }


app = FastAPI(title=APP_TITLE, version=get_settings().app_version)
chart_accounts_service = ChartOfAccountsService()
fiscal_periods_service = FiscalPeriodsService()
admin_config_service = AdminConfigService()
config_resolver_service = ERPConfigurationResolverService(admin_config_service=admin_config_service)
journal_entries_service = JournalEntriesService(
    accounts_service=chart_accounts_service,
    fiscal_periods_service=fiscal_periods_service,
    config_resolver_service=config_resolver_service,
)
trial_balance_service = TrialBalanceService()
gl_reports_service = GLReportsService()
financial_statements_service = FinancialStatementsService()
accounting_configuration_service = AccountingConfigurationService(
    admin_config_service=admin_config_service,
    accounts_service=chart_accounts_service,
    config_resolver_service=config_resolver_service,
)
vendor_management_service = VendorManagementService(config_resolver_service=config_resolver_service)
purchase_requisitions_service = PurchaseRequisitionsService(
    accounts_service=chart_accounts_service,
    vendor_management_service=vendor_management_service,
    config_resolver_service=config_resolver_service,
)
purchase_orders_service = PurchaseOrdersService(
    accounts_service=chart_accounts_service,
    vendor_management_service=vendor_management_service,
    purchase_requisitions_service=purchase_requisitions_service,
    config_resolver_service=config_resolver_service,
)
receiving_service = ReceivingService(
    purchase_orders_service=purchase_orders_service,
    config_resolver_service=config_resolver_service,
)
ap_invoices_service = APInvoicesService(
    vendor_management_service=vendor_management_service,
    purchase_orders_service=purchase_orders_service,
    receiving_service=receiving_service,
    accounts_service=chart_accounts_service,
    fiscal_periods_service=fiscal_periods_service,
    config_resolver_service=config_resolver_service,
)
payment_runs_service = PaymentRunsService(
    ap_invoices_service=ap_invoices_service,
    vendor_management_service=vendor_management_service,
    config_resolver_service=config_resolver_service,
)
ap_reports_service = APReportsService(
    vendor_management_service=vendor_management_service,
    ap_invoices_service=ap_invoices_service,
    payment_runs_service=payment_runs_service,
)
customer_management_service = CustomerManagementService(config_resolver_service=config_resolver_service)
ar_invoices_service = ARInvoicesService(
    customer_management_service=customer_management_service,
    accounts_service=chart_accounts_service,
    fiscal_periods_service=fiscal_periods_service,
    config_resolver_service=config_resolver_service,
)
cash_receipts_service = CashReceiptsService(
    customer_management_service=customer_management_service,
    ar_invoices_service=ar_invoices_service,
    fiscal_periods_service=fiscal_periods_service,
    config_resolver_service=config_resolver_service,
)
cash_management_service = CashManagementService(
    accounts_service=chart_accounts_service,
    fiscal_periods_service=fiscal_periods_service,
    payment_runs_service=payment_runs_service,
    cash_receipts_service=cash_receipts_service,
    config_resolver_service=config_resolver_service,
)
bank_reconciliation_service = BankReconciliationService(
    cash_management_service=cash_management_service,
    config_resolver_service=config_resolver_service,
)
budget_management_service = BudgetManagementService(
    accounts_service=chart_accounts_service,
    fiscal_periods_service=fiscal_periods_service,
    config_resolver_service=config_resolver_service,
)
forecast_management_service = ForecastManagementService(
    accounts_service=chart_accounts_service,
    fiscal_periods_service=fiscal_periods_service,
    budget_management_service=budget_management_service,
    config_resolver_service=config_resolver_service,
)
ar_reports_service = ARReportsService(
    customer_management_service=customer_management_service,
    ar_invoices_service=ar_invoices_service,
    cash_receipts_service=cash_receipts_service,
)
inventory_items_service = InventoryItemsService(accounts_service=chart_accounts_service)
warehouses_service = WarehousesService()
inventory_transactions_service = InventoryTransactionsService(
    items_service=inventory_items_service,
    warehouses_service=warehouses_service,
    config_resolver_service=config_resolver_service,
)
inventory_valuation_service = InventoryValuationService()
cycle_counts_service = CycleCountsService(
    items_service=inventory_items_service,
    warehouses_service=warehouses_service,
    inventory_transactions_service=inventory_transactions_service,
    config_resolver_service=config_resolver_service,
)
fixed_assets_service = FixedAssetsService(
    accounts_service=chart_accounts_service,
    fiscal_periods_service=fiscal_periods_service,
    config_resolver_service=config_resolver_service,
)
fixed_assets_depreciation_service = FixedAssetsDepreciationService(
    fixed_assets_service=fixed_assets_service,
    accounts_service=chart_accounts_service,
    fiscal_periods_service=fiscal_periods_service,
    config_resolver_service=config_resolver_service,
)
fixed_asset_transfers_service = FixedAssetTransfersService(
    fixed_assets_service=fixed_assets_service,
    config_resolver_service=config_resolver_service,
)
fixed_asset_disposals_service = FixedAssetDisposalsService(
    fixed_assets_service=fixed_assets_service,
    depreciation_service=fixed_assets_depreciation_service,
    accounts_service=chart_accounts_service,
    fiscal_periods_service=fiscal_periods_service,
    config_resolver_service=config_resolver_service,
)
fixed_asset_reports_service = FixedAssetReportsService(
    fixed_assets_service=fixed_assets_service,
    depreciation_service=fixed_assets_depreciation_service,
    transfers_service=fixed_asset_transfers_service,
    disposals_service=fixed_asset_disposals_service,
)
subledger_posting_service = SubledgerPostingService(
    accounts_service=chart_accounts_service,
    fiscal_periods_service=fiscal_periods_service,
    admin_config_service=admin_config_service,
    config_resolver_service=config_resolver_service,
)
financial_close_service = FinancialCloseService(
    fiscal_periods_service=fiscal_periods_service,
    trial_balance_service=trial_balance_service,
    inventory_valuation_service=inventory_valuation_service,
    fixed_asset_reports_service=fixed_asset_reports_service,
    subledger_posting_service=subledger_posting_service,
    accounting_configuration_service=accounting_configuration_service,
    config_resolver_service=config_resolver_service,
)
rbac_service = ERPAuthorizationService()
rbac_service.ensure_matrix_file()
audit_log_service = AuditLogService()
analytics_service = ERPAnalyticsReadinessService()


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def enforce_erp_rbac(request: Request, call_next):
    permission = rbac_service.permission_for_request(request.method, request.url.path)
    if not permission:
        return await call_next(request)

    context = rbac_service.context_from_headers(
        request.headers.get("X-ERP-User"),
        request.headers.get("X-ERP-Role"),
    )
    try:
        authorization_metadata = rbac_service.authorize(
            context,
            permission,
            path=request.url.path,
        )
    except HTTPException as exc:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    context_handle = set_audit_authorization_context(authorization_metadata)
    try:
        return await call_next(request)
    finally:
        reset_audit_authorization_context(context_handle)


@app.middleware("http")
async def add_timing_headers(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        PERFORMANCE_LOGGER.exception(
            "request_timing_failed method=%s path=%s duration_ms=%.2f request_id=%s",
            request.method,
            request.url.path,
            duration_ms,
            request_id,
        )
        raise
    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time-Ms"] = f"{duration_ms:.2f}"
    response.headers["Server-Timing"] = f"app;dur={duration_ms:.2f}"
    PERFORMANCE_LOGGER.info(
        "request_timing method=%s path=%s status=%s duration_ms=%.2f request_id=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        request_id,
    )
    return response


@app.get("/api/health")
def health() -> dict[str, Any]:
    current_settings = settings()
    return {
        "status": "ok",
        "service": APP_TITLE,
        **_build_metadata(),
        "storage_backend": current_settings.storage_backend,
        "database_configured": current_settings.is_database_configured,
        "frontend_build_available": (current_settings.frontend_dist / "index.html").exists(),
        "checked_at": utc_now(),
    }


@app.get("/api/monitoring/health")
def monitoring_health() -> dict[str, Any]:
    current_settings = settings()
    storage_health = _storage_health()
    metadata = _build_metadata()
    return {
        "app_name": APP_NAME,
        "environment": metadata["environment"],
        "status": "ok" if storage_health.get("status") == "ok" else "degraded",
        "version": metadata["version"],
        "build_sha": metadata["build_sha"],
        "timestamp_utc": utc_now(),
        "storage_backend": current_settings.storage_backend,
        "database_status": storage_health.get("status") if _is_database_mode() else "not_applicable",
        "uptime_seconds": round(time.monotonic() - APP_STARTED_MONOTONIC, 3),
    }


@app.get("/api/simulator/status")
def simulator_status() -> dict[str, Any]:
    counts = {"netsuite": _source_counts("netsuite"), "sap_hana": _source_counts("sap_hana")}
    generator = get_generation_status(settings().data_root)
    return {
        "status": "ready" if any(counts.values()) else "empty",
        **_build_metadata(),
        "data_root": str(settings().data_root),
        "export_root": str(settings().export_root),
        "storage_backend": settings().storage_backend,
        "database_configured": settings().is_database_configured,
        "database_connectivity": _storage_health(),
        "row_counts": counts,
        "exports": len(_export_manifests()),
        "generator_status": generator["status"],
        "generator_running": generator["is_running"],
        "checked_at": utc_now(),
    }


@app.get("/api/simulator/config")
def simulator_config() -> dict[str, Any]:
    current_settings = settings()
    return {
        "environment": current_settings.simulator_env,
        "data_root": str(current_settings.data_root),
        "export_root": str(current_settings.export_root),
        "default_seed": current_settings.default_seed,
        "continuous_interval_seconds": current_settings.continuous_interval_seconds,
        "min_continuous_interval_seconds": current_settings.min_continuous_interval_seconds,
        "max_continuous_cycles": current_settings.max_continuous_cycles,
        "allow_infinite_continuous": current_settings.allow_infinite_continuous,
        "storage_backend": current_settings.storage_backend,
        "database_configured": current_settings.is_database_configured,
        "database_connectivity": _storage_health(),
        "serve_frontend": current_settings.serve_frontend,
        "frontend_dist": str(current_settings.frontend_dist),
        "frontend_build_available": (current_settings.frontend_dist / "index.html").exists(),
        "azure_storage_configured": current_settings.is_azure_storage_configured,
        "appinsights_configured": current_settings.is_appinsights_configured,
        "cors_origin_count": len(current_settings.cors_origins),
        **_build_metadata(),
    }


@app.get("/api/simulator/health")
def simulator_health() -> dict[str, Any]:
    validation = _validation_payload()
    status = simulator_status()
    storage_health = _storage_health()
    return {
        "status": "healthy"
        if status["status"] == "ready" and validation["status"] == "passed" and storage_health["status"] == "ok"
        else "attention",
        "api": "ok",
        **_build_metadata(),
        "data_status": status["status"],
        "validation_status": validation["status"],
        "validation_issue_count": validation["issue_count"],
        "recent_generation_run": _latest_generation_run(),
        "validation_summary": {
            "status": validation["status"],
            "issue_count": validation["issue_count"],
            "checked_at": validation["checked_at"],
        },
        "latest_export_manifest": _latest_export_manifest(),
        "storage_backend": settings().storage_backend,
        "database_connectivity": storage_health,
        "azure_storage_configured": settings().is_azure_storage_configured,
        "appinsights_configured": settings().is_appinsights_configured,
        "checked_at": utc_now(),
    }


def _build_dashboard_summary() -> dict[str, Any]:
    counts = {"netsuite": _source_counts("netsuite"), "sap_hana": _source_counts("sap_hana")}
    validation = _validation_payload()
    latest_export = _latest_export_manifest()
    return {
        "status": "ready" if any(counts.values()) else "empty",
        **_build_metadata(),
        "row_counts": counts,
        "top_tables": _top_tables(counts),
        "generation_run": _latest_generation_run(),
        "generator_status": get_generation_status(settings().data_root),
        "validation": {
            "status": validation["status"],
            "issue_count": validation["issue_count"],
            "checked_at": validation["checked_at"],
        },
        "exports": {
            "batch_count": len(_export_manifests()),
            "latest_batch_id": latest_export.get("batch_id") if latest_export else "",
            "latest_generated_at": latest_export.get("generated_at") if latest_export else "",
            "latest_total_row_count": latest_export.get("total_row_count") if latest_export else 0,
        },
        "domains": _domain_snapshot(),
        "checked_at": utc_now(),
    }


@app.get("/api/dashboard/summary")
def dashboard_summary() -> dict[str, Any]:
    cache_ttl = max(DASHBOARD_SUMMARY_CACHE_TTL_SECONDS, 0)
    now = time.monotonic()
    with _dashboard_summary_cache_lock:
        cached_payload = _dashboard_summary_cache["payload"]
        cached_at_monotonic = float(_dashboard_summary_cache["cached_at_monotonic"] or 0.0)
        if cached_payload is not None and cache_ttl > 0 and now - cached_at_monotonic <= cache_ttl:
            payload = copy.deepcopy(cached_payload)
            payload["performance"] = {
                "cache_status": "hit",
                "cache_ttl_seconds": cache_ttl,
                "cache_age_seconds": round(now - cached_at_monotonic, 3),
                "summary_compute_ms": _dashboard_summary_cache["compute_ms"],
            }
            return payload

    started = time.perf_counter()
    payload = _build_dashboard_summary()
    compute_ms = round((time.perf_counter() - started) * 1000, 2)
    cached_at = utc_now()
    with _dashboard_summary_cache_lock:
        _dashboard_summary_cache.update(
            {
                "payload": copy.deepcopy(payload),
                "cached_at": cached_at,
                "cached_at_monotonic": now,
                "compute_ms": compute_ms,
            }
        )
    payload["performance"] = {
        "cache_status": "miss",
        "cache_ttl_seconds": cache_ttl,
        "cache_age_seconds": 0,
        "summary_compute_ms": compute_ms,
    }
    PERFORMANCE_LOGGER.info("dashboard_summary_timing cache_status=miss duration_ms=%.2f", compute_ms)
    return payload


@app.get("/api/generation/runs")
def generation_runs(limit: int = Query(default=20, ge=1, le=200)) -> list[dict[str, str]]:
    return read_generation_runs(settings().data_root, limit=limit)


@app.get("/api/generation/status")
def generation_status() -> dict[str, Any]:
    return get_generation_status(settings().data_root)


@app.get("/api/generation/logs")
def generation_logs(limit: int = Query(default=50, ge=1, le=200)) -> list[dict[str, Any]]:
    return read_generation_logs(settings().data_root, limit=limit)


@app.post("/api/generation/seed")
def run_seed_generation(request: SeedRequest) -> dict[str, str]:
    _require_confirmation(
        confirmed=request.confirm,
        action="seed_generation",
        message="Seed generation replaces the active generated CSV source files. Resubmit with confirm=true.",
    )
    run = run_seed_cycle(
        settings().data_root,
        seed=request.seed,
        scale=request.scale,
        export_root=settings().export_root,
    )
    if _is_database_mode() and settings().is_database_configured and run["status"] == "succeeded":
        load_seed_data_to_database(
            settings().data_root,
            database_url=settings().database_url,
            seed=request.seed,
            scale=request.scale,
            truncate=True,
        )
    _invalidate_dashboard_summary_cache()
    return run


@app.post("/api/generation/incremental")
def run_incremental_generation(request: IncrementalRequest) -> dict[str, str]:
    _require_confirmation(
        confirmed=request.confirm,
        action="incremental_generation",
        message="Incremental generation writes a new source activity batch. Resubmit with confirm=true.",
    )
    run = run_incremental_cycle(
        settings().data_root,
        business_date=request.business_date,
        seed=request.seed,
        export_root=settings().export_root,
    )
    _invalidate_dashboard_summary_cache()
    return run


@app.post("/api/generation/validation")
def run_validation() -> dict[str, Any]:
    result = run_validation_cycle(settings().data_root)
    _invalidate_dashboard_summary_cache()
    return result


@app.post("/api/generation/continuous/start")
def start_continuous_generation() -> dict[str, Any]:
    current_settings = settings()
    return {
        "status": "guarded",
        "mode": "continuous",
        "message": "Start the local continuous runner from a terminal so it has an operator-owned process lifecycle.",
        "guardrails": {
            "min_interval_seconds": current_settings.min_continuous_interval_seconds,
            "max_cycles": current_settings.max_continuous_cycles,
            "allow_infinite_continuous": current_settings.allow_infinite_continuous,
        },
        "command": (
            "python scripts/run_continuous_generation.py "
            f"--interval-seconds {current_settings.continuous_interval_seconds} --cycles 5"
        ),
    }


@app.post("/api/generation/continuous/stop")
def stop_continuous_generation() -> dict[str, Any]:
    return request_continuous_stop(settings().data_root)


@app.get("/api/row-counts")
def row_counts() -> dict[str, dict[str, int]]:
    return {"netsuite": _source_counts("netsuite"), "sap_hana": _source_counts("sap_hana")}


@app.get("/api/netsuite/{entity}")
def netsuite_entity(entity: str, limit: int = Query(default=100, ge=1, le=1000)) -> list[dict[str, str]]:
    return _csv_rows("netsuite", entity, limit)


@app.get("/api/sap/{entity}")
def sap_entity(entity: str, limit: int = Query(default=100, ge=1, le=1000)) -> list[dict[str, str]]:
    return _csv_rows("sap_hana", entity, limit)


@app.get("/api/exports/batches")
def export_batches() -> list[dict[str, Any]]:
    return _export_manifests()


@app.get("/api/exports/files")
def export_files() -> list[dict[str, Any]]:
    export_root = settings().export_root
    if not export_root.exists():
        return []
    files = []
    for path in sorted(export_root.glob("**/*")):
        if path.is_file():
            files.append(
                {
                    "batch_id": path.relative_to(export_root).parts[0],
                    "file_name": path.name,
                    "relative_path": str(path.relative_to(export_root).as_posix()),
                    "size_bytes": path.stat().st_size,
                }
            )
    return files


@app.post("/api/exports/batches")
def create_export_batch(request: ExportRequest) -> dict[str, str]:
    _require_confirmation(
        confirmed=request.confirm,
        action="export_batch",
        message="Export batch creation writes files under the configured export root. Resubmit with confirm=true.",
    )
    if _is_database_mode():
        batch_root = export_database_source_batches(
            settings().export_root,
            database_url=settings().database_url,
            batch_id=request.batch_id,
        )
    else:
        batch_root = export_source_batches(
            settings().data_root,
            batch_id=request.batch_id,
            export_root=settings().export_root,
        )
    _invalidate_dashboard_summary_cache()
    return {"status": "succeeded", "batch_path": str(batch_root)}


@app.get("/api/monitoring/source-freshness")
def source_freshness() -> dict[str, Any]:
    latest_manifest = _latest_export_manifest()
    validation = _validation_payload()
    generation = _latest_generation_run() or {}
    freshness_rows = _legacy_source_freshness_rows()
    latest_generated_at = generation.get("finished_at") or generation.get("generated_at")
    latest_export_at = latest_manifest.get("generated_at") if latest_manifest else None
    latest_validation_at = validation.get("checked_at")
    source_systems = sorted({row.get("source_system", "") for row in freshness_rows if row.get("source_system")})
    return {
        "app_name": APP_NAME,
        "source_systems": source_systems or ["NETSUITE_ERP", "SAP_HANA_OPERATIONS"],
        "latest_generated_at": latest_generated_at,
        "latest_extraction_batch_id": latest_manifest.get("extraction_batch_id") if latest_manifest else None,
        "latest_validation_at": latest_validation_at,
        "latest_export_at": latest_export_at,
        "freshness_status": "ok" if freshness_rows else "no_data",
        "stale_threshold_minutes": STALE_THRESHOLD_MINUTES,
        "tables": freshness_rows,
    }


@app.get("/api/monitoring/validation")
def monitoring_validation() -> dict[str, Any]:
    validation = _validation_payload()
    return {
        "app_name": APP_NAME,
        "latest_validation_status": validation.get("status", "unknown"),
        "latest_validation_at": validation.get("checked_at"),
        "errors_count": validation.get("issue_count", 0),
        "warnings_count": 0,
        "validation_summary": {
            "status": validation.get("status", "unknown"),
            "issue_count": validation.get("issue_count", 0),
            "issues": validation.get("issues", [])[:25],
        },
        "validation_artifact_path": "",
    }


@app.get("/api/monitoring/export-manifest")
def monitoring_export_manifest() -> dict[str, Any]:
    latest_manifest = _latest_export_manifest()
    export_summary = _safe_export_summary(latest_manifest)
    return {
        "app_name": APP_NAME,
        "latest_export_batch_id": export_summary.get("extraction_batch_id") or export_summary.get("batch_id"),
        "latest_export_at": export_summary.get("generated_at"),
        "export_file_count": export_summary.get("table_count", 0),
        "export_row_count": export_summary.get("total_row_count", 0),
        "export_manifest_summary": export_summary,
        "export_status": "ok" if latest_manifest else "no_data",
    }


@app.get("/api/monitoring/run-history")
def monitoring_run_history() -> dict[str, Any]:
    return _monitoring_run_history_payload()


@app.get("/api/monitoring/security-events")
def monitoring_security_events() -> dict[str, Any]:
    return _empty_security_events()


@app.get("/api/monitoring/user-access")
def monitoring_user_access() -> dict[str, Any]:
    return _empty_user_access_events()


@app.get("/api/monitoring/schema-drift-events")
def schema_drift_events() -> list[dict[str, str]]:
    export_root = settings().export_root
    if not export_root.exists():
        return []
    rows: list[dict[str, str]] = []
    for path in sorted(export_root.glob("*/monitoring/schema_drift_events.csv"), reverse=True):
        rows.extend(read_csv(path))
    return rows


@app.get("/api/monitoring/data-quality-issues")
def data_quality_issues() -> list[dict[str, str]]:
    generated_issues = _validation_payload()["issues"]
    return [
        {
            "data_quality_issue_id": issue["validation_issue_id"],
            "source_system": "SIMULATOR_CONTROL",
            "source_table": "validation",
            "source_primary_key": "",
            "issue_type": "validation",
            "severity": issue["severity"],
            "detected_at": utc_now(),
            "status": "open",
            "description": issue["description"],
        }
        for issue in generated_issues
    ]


@app.get("/api/validation/results")
def validation_results() -> dict[str, Any]:
    return _validation_payload()


@app.post("/api/operations/adls-smoke-upload", response_model=None)
def adls_smoke_upload(payload: AdlsSmokeUploadRequest) -> Any:
    if payload.confirm != CONFIRMATION_PHRASE:
        raise HTTPException(
            status_code=409,
            detail={
                "status": "confirmation_required",
                "message": f'Send {{"confirm":"{CONFIRMATION_PHRASE}"}} to upload the tiny ADLS smoke batch.',
            },
        )
    try:
        return run_adls_smoke_upload(source_system="erp")
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={
                "source_system": "erp",
                "status": "failed",
                "file_count": 0,
                "row_count": 0,
                "uploaded_paths": [],
                "batch_id": None,
                "auth_mode": os.getenv("DATA_LAKE_AUTH_MODE", "managed_identity"),
                "account_name": os.getenv("DATA_LAKE_ACCOUNT_NAME", ""),
                "container": os.getenv("DATA_LAKE_CONTAINER", "datalake"),
                "error": str(exc),
            },
        )


@app.get("/api/erp/gl/chart-of-accounts")
def list_chart_accounts() -> dict[str, Any]:
    accounts = chart_accounts_service.list_accounts()
    return {"accounts": accounts, "count": len(accounts)}


@app.post("/api/erp/gl/chart-of-accounts/preview")
def preview_create_chart_account(request: ChartAccountCreateRequest) -> dict[str, Any]:
    return chart_accounts_service.preview_create(request)


@app.post("/api/erp/gl/chart-of-accounts/commit")
def commit_create_chart_account(
    request: ChartAccountCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return chart_accounts_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/gl/chart-of-accounts/{account_id}/preview")
def preview_update_chart_account(
    account_id: str,
    request: ChartAccountUpdateRequest,
) -> dict[str, Any]:
    return chart_accounts_service.preview_update(account_id, request)


@app.post("/api/erp/gl/chart-of-accounts/{account_id}/commit")
def commit_update_chart_account(
    account_id: str,
    request: ChartAccountUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return chart_accounts_service.commit_update(
        account_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/gl/chart-of-accounts/{account_id}/status/preview")
def preview_chart_account_status_change(
    account_id: str,
    request: ChartAccountStatusRequest,
) -> dict[str, Any]:
    return chart_accounts_service.preview_status_change(account_id, request)


@app.post("/api/erp/gl/chart-of-accounts/{account_id}/status/commit")
def commit_chart_account_status_change(
    account_id: str,
    request: ChartAccountStatusRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return chart_accounts_service.commit_status_change(
        account_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/gl/fiscal-periods")
def list_fiscal_periods() -> dict[str, Any]:
    periods = fiscal_periods_service.list_periods()
    return {"periods": periods, "count": len(periods)}


@app.post("/api/erp/gl/fiscal-periods/preview")
def preview_create_fiscal_period(request: FiscalPeriodCreateRequest) -> dict[str, Any]:
    return fiscal_periods_service.preview_create(request)


@app.post("/api/erp/gl/fiscal-periods/commit")
def commit_create_fiscal_period(
    request: FiscalPeriodCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fiscal_periods_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/gl/fiscal-periods/{period_id}/preview")
def preview_update_fiscal_period(
    period_id: str,
    request: FiscalPeriodUpdateRequest,
) -> dict[str, Any]:
    return fiscal_periods_service.preview_update(period_id, request)


@app.post("/api/erp/gl/fiscal-periods/{period_id}/commit")
def commit_update_fiscal_period(
    period_id: str,
    request: FiscalPeriodUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fiscal_periods_service.commit_update(
        period_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/gl/fiscal-periods/{period_id}/status/preview")
def preview_fiscal_period_status_change(
    period_id: str,
    request: FiscalPeriodStatusRequest,
) -> dict[str, Any]:
    return fiscal_periods_service.preview_status_change(period_id, request)


@app.post("/api/erp/gl/fiscal-periods/{period_id}/status/commit")
def commit_fiscal_period_status_change(
    period_id: str,
    request: FiscalPeriodStatusRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fiscal_periods_service.commit_status_change(
        period_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/gl/journal-entries")
def list_journal_entries() -> dict[str, Any]:
    journals = journal_entries_service.list_journals()
    return {"journals": journals, "count": len(journals)}


@app.get("/api/erp/gl/journal-entries/{journal_id}")
def get_journal_entry(journal_id: str) -> dict[str, Any]:
    return journal_entries_service.get_journal(journal_id)


@app.post("/api/erp/gl/journal-entries/preview")
def preview_create_journal_entry(request: JournalEntryCreateRequest) -> dict[str, Any]:
    return journal_entries_service.preview_create(request)


@app.post("/api/erp/gl/journal-entries/commit")
def commit_create_journal_entry(
    request: JournalEntryCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return journal_entries_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/gl/journal-entries/{journal_id}/preview")
def preview_update_journal_entry(
    journal_id: str,
    request: JournalEntryUpdateRequest,
) -> dict[str, Any]:
    return journal_entries_service.preview_update(journal_id, request)


@app.post("/api/erp/gl/journal-entries/{journal_id}/commit")
def commit_update_journal_entry(
    journal_id: str,
    request: JournalEntryUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return journal_entries_service.commit_update(
        journal_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/gl/journal-entries/{journal_id}/{action_key}/preview")
def preview_journal_entry_action(
    journal_id: str,
    action_key: str,
    request: JournalEntryActionRequest,
) -> dict[str, Any]:
    return journal_entries_service.preview_action(journal_id, action_key, request)


@app.post("/api/erp/gl/journal-entries/{journal_id}/{action_key}/commit")
def commit_journal_entry_action(
    journal_id: str,
    action_key: str,
    request: JournalEntryActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return journal_entries_service.commit_action(
        journal_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/gl/subledger-posting/eligible-documents")
def list_subledger_posting_eligible_documents(
    source_module: str = "",
    source_document_type: str = "",
    fiscal_year: str = "",
    period_id: str = "",
    status: str = "",
    include_linked: bool = False,
) -> dict[str, Any]:
    return subledger_posting_service.eligible_documents(
        source_module=source_module,
        source_document_type=source_document_type,
        fiscal_year=fiscal_year,
        period_id=period_id,
        status=status,
        include_linked=include_linked,
    )


@app.get("/api/erp/gl/subledger-posting/runs")
def list_subledger_posting_runs() -> dict[str, Any]:
    return subledger_posting_service.list_runs()


@app.get("/api/erp/gl/subledger-posting/runs/{run_id}")
def get_subledger_posting_run(run_id: str) -> dict[str, Any]:
    return subledger_posting_service.get_run(run_id)


@app.get("/api/erp/gl/subledger-posting/links")
def list_subledger_posting_links(
    source_document_type: str = "",
    source_document_id: str = "",
) -> dict[str, Any]:
    return subledger_posting_service.list_links(
        source_document_type=source_document_type,
        source_document_id=source_document_id,
    )


@app.get("/api/erp/gl/subledger-posting/exceptions")
def list_subledger_posting_exceptions(
    source_document_type: str = "",
    severity: str = "",
    run_id: str = "",
) -> dict[str, Any]:
    return subledger_posting_service.list_exceptions(
        source_document_type=source_document_type,
        severity=severity,
        run_id=run_id,
    )


@app.post("/api/erp/gl/subledger-posting/runs/preview")
def preview_create_subledger_posting_run(request: SubledgerPostingRunCreateRequest) -> dict[str, Any]:
    return subledger_posting_service.preview_create(request)


@app.post("/api/erp/gl/subledger-posting/runs/commit")
def commit_create_subledger_posting_run(
    request: SubledgerPostingRunCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return subledger_posting_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/gl/subledger-posting/runs/{run_id}/post/preview")
def preview_post_subledger_posting_run(
    run_id: str,
    request: SubledgerPostingRunActionRequest,
) -> dict[str, Any]:
    return subledger_posting_service.preview_post(run_id, request)


@app.post("/api/erp/gl/subledger-posting/runs/{run_id}/post/commit")
def commit_post_subledger_posting_run(
    run_id: str,
    request: SubledgerPostingRunActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return subledger_posting_service.commit_post(
        run_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/gl/subledger-posting/runs/{run_id}/cancel/preview")
def preview_cancel_subledger_posting_run(
    run_id: str,
    request: SubledgerPostingRunActionRequest,
) -> dict[str, Any]:
    return subledger_posting_service.preview_cancel(run_id, request)


@app.post("/api/erp/gl/subledger-posting/runs/{run_id}/cancel/commit")
def commit_cancel_subledger_posting_run(
    run_id: str,
    request: SubledgerPostingRunActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return subledger_posting_service.commit_cancel(
        run_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/reports/trial-balance")
def trial_balance_report(
    fiscal_year: str = "",
    period_id: str = "",
    start_date: str = "",
    end_date: str = "",
    account_code: str = "",
    account_type: str = "",
    include_zero_activity: bool = False,
) -> dict[str, Any]:
    return trial_balance_service.build_report(
        TrialBalanceFilters(
            fiscal_year=fiscal_year.strip(),
            period_id=period_id.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            account_code=account_code.strip(),
            account_type=account_type.strip(),
            include_zero_activity=include_zero_activity,
        )
    )


@app.get("/api/erp/reports/gl-detail")
def gl_detail_report(
    fiscal_year: str = "",
    period_id: str = "",
    start_date: str = "",
    end_date: str = "",
    account_code: str = "",
    account_type: str = "",
    department: str = "",
    project: str = "",
    source: str = "",
    journal_status: str = "",
    journal_number: str = "",
    created_by: str = "",
    approved_by: str = "",
    posted_by: str = "",
    include_unposted: bool = False,
) -> dict[str, Any]:
    return gl_reports_service.build_gl_detail_report(
        GLReportFilters(
            fiscal_year=fiscal_year.strip(),
            period_id=period_id.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            account_code=account_code.strip(),
            account_type=account_type.strip(),
            department=department.strip(),
            project=project.strip(),
            source=source.strip(),
            journal_status=journal_status.strip(),
            journal_number=journal_number.strip(),
            created_by=created_by.strip(),
            approved_by=approved_by.strip(),
            posted_by=posted_by.strip(),
            include_unposted=include_unposted,
        )
    )


@app.get("/api/erp/reports/journal-register")
def journal_register_report(
    fiscal_year: str = "",
    period_id: str = "",
    start_date: str = "",
    end_date: str = "",
    source: str = "",
    journal_status: str = "",
    journal_number: str = "",
    created_by: str = "",
    approved_by: str = "",
    posted_by: str = "",
) -> dict[str, Any]:
    return gl_reports_service.build_journal_register_report(
        GLReportFilters(
            fiscal_year=fiscal_year.strip(),
            period_id=period_id.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            source=source.strip(),
            journal_status=journal_status.strip(),
            journal_number=journal_number.strip(),
            created_by=created_by.strip(),
            approved_by=approved_by.strip(),
            posted_by=posted_by.strip(),
        )
    )


@app.get("/api/erp/reports/income-statement")
def income_statement_report(
    fiscal_year: str = "",
    period_id: str = "",
    start_date: str = "",
    end_date: str = "",
    as_of_date: str = "",
    department: str = "",
    project: str = "",
    account_code: str = "",
    account_type: str = "",
    include_zero_activity: bool = False,
    include_unposted: bool = False,
) -> dict[str, Any]:
    return financial_statements_service.build_income_statement_report(
        FinancialStatementFilters(
            fiscal_year=fiscal_year.strip(),
            period_id=period_id.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            as_of_date=as_of_date.strip(),
            department=department.strip(),
            project=project.strip(),
            account_code=account_code.strip(),
            account_type=account_type.strip(),
            include_zero_activity=include_zero_activity,
            include_unposted=include_unposted,
        )
    )


@app.get("/api/erp/reports/balance-sheet")
def balance_sheet_report(
    fiscal_year: str = "",
    period_id: str = "",
    start_date: str = "",
    end_date: str = "",
    as_of_date: str = "",
    department: str = "",
    project: str = "",
    account_code: str = "",
    account_type: str = "",
    include_zero_activity: bool = False,
    include_unposted: bool = False,
) -> dict[str, Any]:
    return financial_statements_service.build_balance_sheet_report(
        FinancialStatementFilters(
            fiscal_year=fiscal_year.strip(),
            period_id=period_id.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            as_of_date=as_of_date.strip(),
            department=department.strip(),
            project=project.strip(),
            account_code=account_code.strip(),
            account_type=account_type.strip(),
            include_zero_activity=include_zero_activity,
            include_unposted=include_unposted,
        )
    )


@app.get("/api/erp/reports/cash-flow-statement")
def cash_flow_statement_report(
    fiscal_year: str = "",
    period_id: str = "",
    start_date: str = "",
    end_date: str = "",
    as_of_date: str = "",
    department: str = "",
    project: str = "",
    cash_account_code: str = "",
    section: str = "",
    include_zero_activity: bool = False,
    include_unposted: bool = False,
) -> dict[str, Any]:
    return financial_statements_service.build_cash_flow_statement_report(
        CashFlowStatementFilters(
            fiscal_year=fiscal_year.strip(),
            period_id=period_id.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            as_of_date=as_of_date.strip(),
            department=department.strip(),
            project=project.strip(),
            cash_account_code=cash_account_code.strip(),
            section=section.strip(),
            include_zero_activity=include_zero_activity,
            include_unposted=include_unposted,
        )
    )


@app.get("/api/erp/reports/cash-position")
def cash_position_report(
    as_of_date: str = "",
    bank_account_id: str = "",
    bank_account_code: str = "",
    currency: str = "",
    account_type: str = "",
    status: str = "",
    include_inactive: bool = False,
    include_zero_balance: bool = False,
) -> dict[str, Any]:
    return cash_management_service.cash_position_report(
        CashPositionFilters(
            as_of_date=as_of_date.strip(),
            bank_account_id=bank_account_id.strip(),
            bank_account_code=bank_account_code.strip(),
            currency=currency.strip().upper(),
            account_type=account_type.strip(),
            status=status.strip(),
            include_inactive=include_inactive,
            include_zero_balance=include_zero_balance,
        )
    )


@app.get("/api/erp/reports/bank-reconciliation-status")
def bank_reconciliation_status_report(
    as_of_date: str = "",
    bank_account_id: str = "",
    bank_account_code: str = "",
    currency: str = "",
    status: str = "",
    include_zero_activity: bool = False,
) -> dict[str, Any]:
    return bank_reconciliation_service.bank_reconciliation_status(
        BankReconciliationStatusFilters(
            as_of_date=as_of_date.strip(),
            bank_account_id=bank_account_id.strip(),
            bank_account_code=bank_account_code.strip(),
            currency=currency.strip().upper(),
            status=status.strip(),
            include_zero_activity=include_zero_activity,
        )
    )


@app.get("/api/erp/reports/budget-vs-actual")
def budget_vs_actual_report(
    fiscal_year: str = "",
    period_id: str = "",
    budget_version_id: str = "",
    budget_version_code: str = "",
    scenario: str = "",
    account_code: str = "",
    account_type: str = "",
    department: str = "",
    project: str = "",
    currency: str = "",
    include_zero_budget: bool = False,
    include_zero_actual: bool = True,
    variance_threshold_percent: str = "",
) -> dict[str, Any]:
    return budget_management_service.budget_vs_actual_report(
        BudgetVsActualFilters(
            fiscal_year=fiscal_year.strip(),
            period_id=period_id.strip(),
            budget_version_id=budget_version_id.strip(),
            budget_version_code=budget_version_code.strip(),
            scenario=scenario.strip(),
            account_code=account_code.strip(),
            account_type=account_type.strip(),
            department=department.strip(),
            project=project.strip(),
            currency=currency.strip().upper(),
            include_zero_budget=include_zero_budget,
            include_zero_actual=include_zero_actual,
            variance_threshold_percent=variance_threshold_percent.strip(),
        )
    )


@app.get("/api/erp/admin/rbac-matrix")
def erp_rbac_matrix() -> dict[str, Any]:
    return rbac_service.matrix_payload()


@app.get("/api/erp/admin/audit-log")
def erp_audit_log(
    module: str = Query(default=""),
    domain: str = Query(default=""),
    workflow: str = Query(default=""),
    action: str = Query(default=""),
    record_type: str = Query(default=""),
    record_id: str = Query(default=""),
    actor: str = Query(default=""),
    start_date: str = Query(default=""),
    end_date: str = Query(default=""),
    confirm_generation: str = Query(default=""),
    status_before: str = Query(default=""),
    status_after: str = Query(default=""),
    limit: int = Query(default=250, ge=1, le=1000),
) -> dict[str, Any]:
    return audit_log_service.list_events(
        filters={
            "module": module,
            "domain": domain,
            "workflow": workflow,
            "action": action,
            "record_type": record_type,
            "record_id": record_id,
            "actor": actor,
            "start_date": start_date,
            "end_date": end_date,
            "confirm_generation": confirm_generation,
            "status_before": status_before,
            "status_after": status_after,
        },
        limit=limit,
    )


def _analytics_filters(
    *,
    module: str = "",
    domain: str = "",
    workflow: str = "",
    action: str = "",
    record_type: str = "",
    record_id: str = "",
    actor: str = "",
    role: str = "",
    start_date: str = "",
    end_date: str = "",
    status_before: str = "",
    status_after: str = "",
    source_workflow: str = "",
    source_operation_id: str = "",
) -> dict[str, Any]:
    return {
        "module": module,
        "domain": domain,
        "workflow": workflow,
        "action": action,
        "record_type": record_type,
        "record_id": record_id,
        "actor": actor,
        "role": role,
        "start_date": start_date,
        "end_date": end_date,
        "status_before": status_before,
        "status_after": status_after,
        "source_workflow": source_workflow,
        "source_operation_id": source_operation_id,
    }


@app.get("/api/erp/analytics/event-taxonomy")
def erp_analytics_event_taxonomy() -> dict[str, Any]:
    return analytics_service.event_taxonomy()


@app.get("/api/erp/analytics/workflow-events")
def erp_analytics_workflow_events(
    module: str = Query(default=""),
    domain: str = Query(default=""),
    workflow: str = Query(default=""),
    action: str = Query(default=""),
    record_type: str = Query(default=""),
    record_id: str = Query(default=""),
    actor: str = Query(default=""),
    role: str = Query(default=""),
    start_date: str = Query(default=""),
    end_date: str = Query(default=""),
    status_before: str = Query(default=""),
    status_after: str = Query(default=""),
    source_workflow: str = Query(default=""),
    source_operation_id: str = Query(default=""),
    limit: int = Query(default=500, ge=1, le=2000),
) -> dict[str, Any]:
    return analytics_service.workflow_events(
        filters=_analytics_filters(
            module=module,
            domain=domain,
            workflow=workflow,
            action=action,
            record_type=record_type,
            record_id=record_id,
            actor=actor,
            role=role,
            start_date=start_date,
            end_date=end_date,
            status_before=status_before,
            status_after=status_after,
            source_workflow=source_workflow,
            source_operation_id=source_operation_id,
        ),
        limit=limit,
    )


@app.get("/api/erp/analytics/workflow-summary")
def erp_analytics_workflow_summary(
    module: str = Query(default=""),
    domain: str = Query(default=""),
    workflow: str = Query(default=""),
    action: str = Query(default=""),
    record_type: str = Query(default=""),
    record_id: str = Query(default=""),
    actor: str = Query(default=""),
    role: str = Query(default=""),
    start_date: str = Query(default=""),
    end_date: str = Query(default=""),
    status_before: str = Query(default=""),
    status_after: str = Query(default=""),
    source_workflow: str = Query(default=""),
    source_operation_id: str = Query(default=""),
) -> dict[str, Any]:
    return analytics_service.workflow_summary(
        filters=_analytics_filters(
            module=module,
            domain=domain,
            workflow=workflow,
            action=action,
            record_type=record_type,
            record_id=record_id,
            actor=actor,
            role=role,
            start_date=start_date,
            end_date=end_date,
            status_before=status_before,
            status_after=status_after,
            source_workflow=source_workflow,
            source_operation_id=source_operation_id,
        )
    )


@app.get("/api/erp/analytics/data-quality")
def erp_analytics_data_quality(
    domain: str = Query(default=""),
    workflow: str = Query(default=""),
    record_type: str = Query(default=""),
    source_workflow: str = Query(default=""),
    source_operation_id: str = Query(default=""),
) -> dict[str, Any]:
    return analytics_service.data_quality(
        filters=_analytics_filters(
            domain=domain,
            workflow=workflow,
            record_type=record_type,
            source_workflow=source_workflow,
            source_operation_id=source_operation_id,
        )
    )


@app.get("/api/erp/analytics/record-lineage")
def erp_analytics_record_lineage(
    record_type: str = Query(default=""),
    record_id: str = Query(default=""),
) -> dict[str, Any]:
    return analytics_service.record_lineage(record_type=record_type, record_id=record_id)


@app.get("/api/erp/analytics/module-coverage")
def erp_analytics_module_coverage(
    module: str = Query(default=""),
    domain: str = Query(default=""),
    workflow: str = Query(default=""),
    record_type: str = Query(default=""),
) -> dict[str, Any]:
    return analytics_service.module_coverage(
        filters=_analytics_filters(module=module, domain=domain, workflow=workflow, record_type=record_type)
    )


@app.get("/api/erp/admin/config")
def admin_config() -> dict[str, Any]:
    return admin_config_service.list_config()


@app.get("/api/erp/admin/approval-rules")
def admin_approval_rules() -> dict[str, Any]:
    return admin_config_service.list_records("approval-rules")


@app.get("/api/erp/admin/payment-terms")
def admin_payment_terms() -> dict[str, Any]:
    return admin_config_service.list_records("payment-terms")


@app.get("/api/erp/admin/tax-codes")
def admin_tax_codes() -> dict[str, Any]:
    return admin_config_service.list_records("tax-codes")


@app.get("/api/erp/admin/numbering-sequences")
def admin_numbering_sequences() -> dict[str, Any]:
    return admin_config_service.list_records("numbering-sequences")


@app.get("/api/erp/admin/reason-codes")
def admin_reason_codes() -> dict[str, Any]:
    return admin_config_service.list_records("reason-codes")


@app.get("/api/erp/admin/posting-rules")
def admin_posting_rules() -> dict[str, Any]:
    return admin_config_service.list_records("posting-rules")


@app.get("/api/erp/admin/currencies")
def admin_currencies() -> dict[str, Any]:
    return admin_config_service.list_records("currencies")


@app.get("/api/erp/admin/module-settings")
def admin_module_settings() -> dict[str, Any]:
    return admin_config_service.list_records("module-settings")


@app.get("/api/erp/admin/accounting-configuration/diagnostics")
def admin_accounting_configuration_diagnostics(
    module: str = "",
    workflow: str = "",
    source_document_type: str = "",
    severity: str = "",
    status: str = "",
) -> dict[str, Any]:
    return accounting_configuration_service.diagnostics(
        module=module,
        workflow=workflow,
        source_document_type=source_document_type,
        severity=severity,
        status=status,
    )


@app.get("/api/erp/admin/accounting-configuration/coverage")
def admin_accounting_configuration_coverage(
    module: str = "",
    workflow: str = "",
    source_document_type: str = "",
) -> dict[str, Any]:
    return accounting_configuration_service.coverage(
        module=module,
        workflow=workflow,
        source_document_type=source_document_type,
    )


@app.get("/api/erp/admin/accounting-configuration/posting-rule-resolver")
def admin_accounting_configuration_posting_rule_resolver(
    module: str = "",
    workflow: str = "",
    source_document_type: str = "",
    accounting_event: str = "",
) -> dict[str, Any]:
    return accounting_configuration_service.posting_rule_resolver(
        module=module,
        workflow=workflow,
        source_document_type=source_document_type,
        accounting_event=accounting_event,
    )


@app.get("/api/erp/admin/config-resolvers/currencies")
def admin_config_resolver_currencies() -> dict[str, Any]:
    currencies = config_resolver_service.get_active_currencies()
    return {"status": "ok", "currencies": currencies, "count": len(currencies)}


@app.get("/api/erp/admin/config-resolvers/payment-terms")
def admin_config_resolver_payment_terms() -> dict[str, Any]:
    payment_terms = config_resolver_service.get_active_payment_terms()
    return {"status": "ok", "payment_terms": payment_terms, "count": len(payment_terms)}


@app.get("/api/erp/admin/config-resolvers/payment-terms/due-date")
def admin_config_resolver_payment_terms_due_date(
    payment_terms: str = "",
    document_date: str = "",
    due_date: str = "",
) -> dict[str, Any]:
    return {
        "status": "ok",
        "payment_terms_metadata": config_resolver_service.payment_terms_metadata(
            payment_terms,
            document_date=document_date,
            due_date=due_date,
        ),
    }


@app.get("/api/erp/admin/config-resolvers/tax-codes")
def admin_config_resolver_tax_codes() -> dict[str, Any]:
    tax_codes = config_resolver_service.get_active_tax_codes()
    return {"status": "ok", "tax_codes": tax_codes, "count": len(tax_codes)}


@app.get("/api/erp/admin/config-resolvers/tax-calculation")
def admin_config_resolver_tax_calculation(
    tax_code: str = "",
    taxable_amount: str = "0.00",
    supplied_tax_amount: str = "",
) -> dict[str, Any]:
    return {
        "status": "ok",
        "tax_calculation": config_resolver_service.tax_calculation_preview(
            tax_code,
            taxable_amount,
            supplied_tax_amount=supplied_tax_amount,
        ),
    }


@app.get("/api/erp/admin/config-resolvers/reason-codes")
def admin_config_resolver_reason_codes(
    module: str = "",
    workflow: str = "",
    reason_type: str = "",
) -> dict[str, Any]:
    reason_codes = config_resolver_service.get_active_reason_codes(
        module=module,
        workflow=workflow,
        reason_type=reason_type,
    )
    return {"status": "ok", "reason_codes": reason_codes, "count": len(reason_codes)}


@app.get("/api/erp/admin/config-resolvers/reason-code-source")
def admin_config_resolver_reason_code_source(
    reason_code: str = "",
    module: str = "",
    workflow: str = "",
    reason_type: str = "",
) -> dict[str, Any]:
    return {
        "status": "ok",
        "reason_code_source": config_resolver_service.reason_code_source(
            reason_code,
            module=module,
            workflow=workflow,
            reason_type=reason_type,
        ),
    }


@app.get("/api/erp/admin/config-resolvers/numbering-sequences")
def admin_config_resolver_numbering_sequences(
    sequence_code: str = "",
    module: str = "",
    document_type: str = "",
) -> dict[str, Any]:
    if any([sequence_code, module, document_type]):
        sequence = config_resolver_service.get_active_numbering_sequence(
            sequence_code=sequence_code,
            module=module,
            document_type=document_type,
        )
        sequences = [sequence] if sequence else []
    else:
        sequences = admin_config_service.list_records("numbering-sequences")["records"]
        sequences = [record for record in sequences if record.get("status") == "Active"]
    return {"status": "ok", "numbering_sequences": sequences, "count": len(sequences)}


@app.get("/api/erp/admin/config-resolvers/next-number")
def admin_config_resolver_next_number(
    sequence_code: str = "",
    module: str = "",
    document_type: str = "",
) -> dict[str, Any]:
    preview = config_resolver_service.preview_next_document_number(
        sequence_code=sequence_code,
        module=module,
        document_type=document_type,
    )
    return {"status": "ok", "next_number": preview}


@app.get("/api/erp/admin/config-resolvers/approval-rule")
def admin_config_resolver_approval_rule(
    module: str,
    workflow: str,
    amount: str = "0.00",
    currency: str = "",
) -> dict[str, Any]:
    return {"status": "ok", "approval_rule_applied": config_resolver_service.approval_rule_applied(module=module, workflow=workflow, amount=amount, currency=currency)}


@app.get("/api/erp/admin/config-resolvers/posting-rule")
def admin_config_resolver_posting_rule(
    module: str,
    workflow: str,
    source_document_type: str = "",
    accounting_event: str = "",
) -> dict[str, Any]:
    return {
        "status": "ok",
        "posting_rule_resolver": config_resolver_service.posting_rule_lookup(
            module=module,
            workflow=workflow,
            source_document_type=source_document_type,
            accounting_event=accounting_event,
        ),
    }


@app.get("/api/erp/admin/config-resolvers/module-setting")
def admin_config_resolver_module_setting(module: str, setting_key: str, default: str = "") -> dict[str, Any]:
    return {"status": "ok", "module_setting": config_resolver_service.module_setting_lookup(module, setting_key, default)}


@app.post("/api/erp/admin/accounting-configuration/diagnostics/preview")
def admin_accounting_configuration_diagnostics_preview(request: AccountingDiagnosticsRequest) -> dict[str, Any]:
    return accounting_configuration_service.preview_run(request)


@app.post("/api/erp/admin/accounting-configuration/diagnostics/commit")
def admin_accounting_configuration_diagnostics_commit(
    request: AccountingDiagnosticsRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return accounting_configuration_service.commit_run(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/admin/accounting-configuration/remediation-runs")
def admin_accounting_configuration_remediation_runs(
    status: str = "",
    remediation_run_number: str = "",
) -> dict[str, Any]:
    return accounting_configuration_service.remediation_runs(
        status=status,
        remediation_run_number=remediation_run_number,
    )


@app.get("/api/erp/admin/accounting-configuration/remediation-actions")
def admin_accounting_configuration_remediation_actions(
    remediation_run_id: str = "",
    check_code: str = "",
    action_status: str = "",
) -> dict[str, Any]:
    return accounting_configuration_service.remediation_actions(
        remediation_run_id=remediation_run_id,
        check_code=check_code,
        action_status=action_status,
    )


@app.get("/api/erp/admin/accounting-configuration/posting-rule-templates")
def admin_accounting_configuration_posting_rule_templates() -> dict[str, Any]:
    return accounting_configuration_service.posting_rule_templates()


@app.post("/api/erp/admin/accounting-configuration/remediation-runs/preview")
def admin_accounting_configuration_remediation_generate_preview(request: AccountingRemediationGenerateRequest) -> dict[str, Any]:
    return accounting_configuration_service.preview_generate_remediation_plan(request)


@app.post("/api/erp/admin/accounting-configuration/remediation-runs/commit")
def admin_accounting_configuration_remediation_generate_commit(
    request: AccountingRemediationGenerateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return accounting_configuration_service.commit_generate_remediation_plan(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/apply/preview")
def admin_accounting_configuration_remediation_apply_preview(
    remediation_run_id: str,
    request: AccountingRemediationApplyRequest,
) -> dict[str, Any]:
    return accounting_configuration_service.preview_apply_remediation_plan(remediation_run_id, request)


@app.post("/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/apply/commit")
def admin_accounting_configuration_remediation_apply_commit(
    remediation_run_id: str,
    request: AccountingRemediationApplyRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return accounting_configuration_service.commit_apply_remediation_plan(
        remediation_run_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/admin/accounting-configuration/remediation-actions/{remediation_action_id}/skip/preview")
def admin_accounting_configuration_remediation_skip_preview(
    remediation_action_id: str,
    request: AccountingRemediationActionRequest,
) -> dict[str, Any]:
    return accounting_configuration_service.preview_skip_remediation_action(remediation_action_id, request)


@app.post("/api/erp/admin/accounting-configuration/remediation-actions/{remediation_action_id}/skip/commit")
def admin_accounting_configuration_remediation_skip_commit(
    remediation_action_id: str,
    request: AccountingRemediationActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return accounting_configuration_service.commit_skip_remediation_action(
        remediation_action_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/cancel/preview")
def admin_accounting_configuration_remediation_cancel_preview(
    remediation_run_id: str,
    request: AccountingRemediationActionRequest,
) -> dict[str, Any]:
    return accounting_configuration_service.preview_cancel_remediation_run(remediation_run_id, request)


@app.post("/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/cancel/commit")
def admin_accounting_configuration_remediation_cancel_commit(
    remediation_run_id: str,
    request: AccountingRemediationActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return accounting_configuration_service.commit_cancel_remediation_run(
        remediation_run_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/admin/{config_area}/preview")
def admin_config_create_preview(config_area: str, request: AdminConfigRecordRequest) -> dict[str, Any]:
    return admin_config_service.preview_create(config_area, request)


@app.post("/api/erp/admin/{config_area}/commit")
def admin_config_create_commit(
    config_area: str,
    request: AdminConfigRecordRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return admin_config_service.commit_create(
        config_area,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/admin/{config_area}/{record_id}/preview")
def admin_config_update_preview(
    config_area: str,
    record_id: str,
    request: AdminConfigRecordRequest,
) -> dict[str, Any]:
    return admin_config_service.preview_update(config_area, record_id, request)


@app.post("/api/erp/admin/{config_area}/{record_id}/commit")
def admin_config_update_commit(
    config_area: str,
    record_id: str,
    request: AdminConfigRecordRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return admin_config_service.commit_update(
        config_area,
        record_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/admin/{config_area}/{record_id}/status/preview")
def admin_config_status_preview(
    config_area: str,
    record_id: str,
    request: AdminConfigStatusRequest,
) -> dict[str, Any]:
    return admin_config_service.preview_status_change(config_area, record_id, request)


@app.post("/api/erp/admin/{config_area}/{record_id}/status/commit")
def admin_config_status_commit(
    config_area: str,
    record_id: str,
    request: AdminConfigStatusRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return admin_config_service.commit_status_change(
        config_area,
        record_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/reports/inventory-valuation")
def inventory_valuation_report(
    as_of_date: str = "",
    item_id: str = "",
    item_number: str = "",
    warehouse_id: str = "",
    warehouse_code: str = "",
    category: str = "",
    item_type: str = "",
    valuation_method: str = "",
    include_zero_quantity: bool = False,
) -> dict[str, Any]:
    return inventory_valuation_service.build_report(
        InventoryValuationFilters(
            as_of_date=as_of_date.strip(),
            item_id=item_id.strip(),
            item_number=item_number.strip(),
            warehouse_id=warehouse_id.strip(),
            warehouse_code=warehouse_code.strip(),
            category=category.strip(),
            item_type=item_type.strip(),
            valuation_method=valuation_method.strip(),
            include_zero_quantity=include_zero_quantity,
        )
    )


@app.get("/api/erp/reports/ar-aging")
def ar_aging_report(
    as_of_date: str = "",
    customer_id: str = "",
    customer_number: str = "",
    customer_status: str = "",
    currency: str = "",
    aging_bucket: str = "",
    include_zero_balance: bool = False,
    include_unapplied_cash: bool = False,
) -> dict[str, Any]:
    return ar_reports_service.build_ar_aging_report(
        ARReportFilters(
            as_of_date=as_of_date.strip(),
            customer_id=customer_id.strip(),
            customer_number=customer_number.strip(),
            customer_status=customer_status.strip(),
            currency=currency.strip().upper(),
            aging_bucket=aging_bucket.strip(),
            include_zero_balance=include_zero_balance,
            include_unapplied_cash=include_unapplied_cash,
        )
    )


@app.get("/api/erp/reports/customer-balances")
def customer_balance_report(
    as_of_date: str = "",
    customer_id: str = "",
    customer_number: str = "",
    customer_status: str = "",
    currency: str = "",
    aging_bucket: str = "",
    include_zero_balance: bool = False,
    include_unapplied_cash: bool = False,
) -> dict[str, Any]:
    return ar_reports_service.build_customer_balance_report(
        ARReportFilters(
            as_of_date=as_of_date.strip(),
            customer_id=customer_id.strip(),
            customer_number=customer_number.strip(),
            customer_status=customer_status.strip(),
            currency=currency.strip().upper(),
            aging_bucket=aging_bucket.strip(),
            include_zero_balance=include_zero_balance,
            include_unapplied_cash=include_unapplied_cash,
        )
    )


@app.get("/api/erp/reports/forecast-vs-budget-actual")
def forecast_vs_budget_actual_report(
    fiscal_year: str = "",
    period_id: str = "",
    forecast_version_id: str = "",
    forecast_version_code: str = "",
    budget_version_id: str = "",
    budget_version_code: str = "",
    scenario: str = "",
    forecast_cycle: str = "",
    account_code: str = "",
    account_type: str = "",
    department: str = "",
    project: str = "",
    currency: str = "",
    include_zero_budget: bool = False,
    include_zero_forecast: bool = False,
    include_zero_actual: bool = True,
    variance_threshold_percent: str = "",
) -> dict[str, Any]:
    return forecast_management_service.forecast_vs_budget_actual_report(
        ForecastVsBudgetActualFilters(
            fiscal_year=fiscal_year.strip(),
            period_id=period_id.strip(),
            forecast_version_id=forecast_version_id.strip(),
            forecast_version_code=forecast_version_code.strip(),
            budget_version_id=budget_version_id.strip(),
            budget_version_code=budget_version_code.strip(),
            scenario=scenario.strip(),
            forecast_cycle=forecast_cycle.strip(),
            account_code=account_code.strip(),
            account_type=account_type.strip(),
            department=department.strip(),
            project=project.strip(),
            currency=currency.strip().upper(),
            include_zero_budget=include_zero_budget,
            include_zero_forecast=include_zero_forecast,
            include_zero_actual=include_zero_actual,
            variance_threshold_percent=variance_threshold_percent.strip(),
        )
    )


@app.get("/api/erp/reports/ap-aging")
def ap_aging_report(
    as_of_date: str = "",
    vendor_id: str = "",
    vendor_number: str = "",
    vendor_status: str = "",
    currency: str = "",
    aging_bucket: str = "",
    payment_status: str = "",
    include_zero_balance: bool = False,
    include_scheduled_payments: bool = True,
) -> dict[str, Any]:
    return ap_reports_service.build_ap_aging_report(
        APReportFilters(
            as_of_date=as_of_date.strip(),
            vendor_id=vendor_id.strip(),
            vendor_number=vendor_number.strip(),
            vendor_status=vendor_status.strip(),
            currency=currency.strip().upper(),
            aging_bucket=aging_bucket.strip(),
            payment_status=payment_status.strip(),
            include_zero_balance=include_zero_balance,
            include_scheduled_payments=include_scheduled_payments,
        )
    )


@app.get("/api/erp/reports/vendor-balances")
def vendor_balance_report(
    as_of_date: str = "",
    vendor_id: str = "",
    vendor_number: str = "",
    vendor_status: str = "",
    currency: str = "",
    aging_bucket: str = "",
    payment_status: str = "",
    include_zero_balance: bool = False,
    include_scheduled_payments: bool = True,
) -> dict[str, Any]:
    return ap_reports_service.build_vendor_balance_report(
        APReportFilters(
            as_of_date=as_of_date.strip(),
            vendor_id=vendor_id.strip(),
            vendor_number=vendor_number.strip(),
            vendor_status=vendor_status.strip(),
            currency=currency.strip().upper(),
            aging_bucket=aging_bucket.strip(),
            payment_status=payment_status.strip(),
            include_zero_balance=include_zero_balance,
            include_scheduled_payments=include_scheduled_payments,
        )
    )


@app.get("/api/erp/financial-close/dashboard")
def financial_close_dashboard(
    fiscal_year: str = "",
    period_id: str = "",
) -> dict[str, Any]:
    return financial_close_service.dashboard(
        fiscal_year=fiscal_year.strip(),
        period_id=period_id.strip(),
    )


@app.get("/api/erp/financial-close/runs")
def financial_close_runs() -> dict[str, Any]:
    runs = financial_close_service.list_runs()
    return {"status": "ok", "runs": runs, "row_count": len(runs)}


@app.get("/api/erp/financial-close/runs/{close_run_id}")
def financial_close_run(close_run_id: str) -> dict[str, Any]:
    return financial_close_service.get_run(close_run_id)


@app.post("/api/erp/financial-close/readiness/preview")
def financial_close_readiness_preview(request: FinancialCloseReadinessRequest) -> dict[str, Any]:
    return financial_close_service.preview_readiness(request)


@app.post("/api/erp/financial-close/readiness/commit")
def financial_close_readiness_commit(
    request: FinancialCloseReadinessRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return financial_close_service.commit_readiness(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/financial-close/soft-close/preview")
def financial_close_soft_close_preview(request: FinancialCloseActionRequest) -> dict[str, Any]:
    return financial_close_service.preview_soft_close(request)


@app.post("/api/erp/financial-close/soft-close/commit")
def financial_close_soft_close_commit(
    request: FinancialCloseActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return financial_close_service.commit_soft_close(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/financial-close/final-close/preview")
def financial_close_final_close_preview(request: FinancialCloseActionRequest) -> dict[str, Any]:
    return financial_close_service.preview_final_close(request)


@app.post("/api/erp/financial-close/final-close/commit")
def financial_close_final_close_commit(
    request: FinancialCloseActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return financial_close_service.commit_final_close(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/reports/fixed-asset-register")
def fixed_asset_register_report(
    as_of_date: str = "",
    asset_id: str = "",
    asset_number: str = "",
    asset_category: str = "",
    asset_type: str = "",
    status: str = "",
    capitalization_status: str = "",
    department: str = "",
    location: str = "",
    custodian: str = "",
    depreciation_method: str = "",
    start_date: str = "",
    end_date: str = "",
    include_disposed: bool = False,
    include_retired: bool = False,
    include_zero_book_value: bool = False,
) -> dict[str, Any]:
    return fixed_asset_reports_service.build_asset_register_report(
        FixedAssetReportFilters(
            as_of_date=as_of_date.strip(),
            asset_id=asset_id.strip(),
            asset_number=asset_number.strip(),
            asset_category=asset_category.strip(),
            asset_type=asset_type.strip(),
            status=status.strip(),
            capitalization_status=capitalization_status.strip(),
            department=department.strip(),
            location=location.strip(),
            custodian=custodian.strip(),
            depreciation_method=depreciation_method.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            include_disposed=include_disposed,
            include_retired=include_retired,
            include_zero_book_value=include_zero_book_value,
        )
    )


@app.get("/api/erp/reports/depreciation-forecast")
def fixed_asset_depreciation_forecast_report(
    as_of_date: str = "",
    asset_id: str = "",
    asset_number: str = "",
    asset_category: str = "",
    asset_type: str = "",
    status: str = "",
    capitalization_status: str = "",
    department: str = "",
    location: str = "",
    custodian: str = "",
    depreciation_method: str = "",
    start_date: str = "",
    end_date: str = "",
    include_zero_book_value: bool = False,
) -> dict[str, Any]:
    return fixed_asset_reports_service.build_depreciation_forecast_report(
        FixedAssetReportFilters(
            as_of_date=as_of_date.strip(),
            asset_id=asset_id.strip(),
            asset_number=asset_number.strip(),
            asset_category=asset_category.strip(),
            asset_type=asset_type.strip(),
            status=status.strip(),
            capitalization_status=capitalization_status.strip(),
            department=department.strip(),
            location=location.strip(),
            custodian=custodian.strip(),
            depreciation_method=depreciation_method.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            include_zero_book_value=include_zero_book_value,
        )
    )


@app.get("/api/erp/reports/fixed-asset-disposals")
def fixed_asset_disposal_register_report(
    as_of_date: str = "",
    asset_id: str = "",
    asset_number: str = "",
    asset_category: str = "",
    asset_type: str = "",
    status: str = "",
    department: str = "",
    location: str = "",
    custodian: str = "",
    disposal_method: str = "",
    approval_status: str = "",
    start_date: str = "",
    end_date: str = "",
) -> dict[str, Any]:
    return fixed_asset_reports_service.build_disposal_register_report(
        FixedAssetReportFilters(
            as_of_date=as_of_date.strip(),
            asset_id=asset_id.strip(),
            asset_number=asset_number.strip(),
            asset_category=asset_category.strip(),
            asset_type=asset_type.strip(),
            status=status.strip(),
            department=department.strip(),
            location=location.strip(),
            custodian=custodian.strip(),
            disposal_method=disposal_method.strip(),
            approval_status=approval_status.strip(),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
        )
    )


@app.get("/api/erp/fa/fixed-assets")
def list_fixed_assets() -> dict[str, Any]:
    assets = fixed_assets_service.list_fixed_assets()
    return {"fixed_assets": assets, "count": len(assets)}


@app.get("/api/erp/fa/fixed-assets/{asset_id}")
def get_fixed_asset(asset_id: str) -> dict[str, Any]:
    return {"fixed_asset": fixed_assets_service.get_fixed_asset(asset_id)}


@app.post("/api/erp/fa/fixed-assets/preview")
def preview_create_fixed_asset(request: FixedAssetCreateRequest) -> dict[str, Any]:
    return fixed_assets_service.preview_create(request)


@app.post("/api/erp/fa/fixed-assets/commit")
def commit_create_fixed_asset(
    request: FixedAssetCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_assets_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/fa/fixed-assets/{asset_id}/preview")
def preview_update_fixed_asset(
    asset_id: str,
    request: FixedAssetUpdateRequest,
) -> dict[str, Any]:
    return fixed_assets_service.preview_update(asset_id, request)


@app.post("/api/erp/fa/fixed-assets/{asset_id}/commit")
def commit_update_fixed_asset(
    asset_id: str,
    request: FixedAssetUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_assets_service.commit_update(
        asset_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/fa/fixed-assets/{asset_id}/capitalize/preview")
def preview_capitalize_fixed_asset(
    asset_id: str,
    request: FixedAssetCapitalizationRequest,
) -> dict[str, Any]:
    return fixed_assets_service.preview_capitalize(asset_id, request)


@app.post("/api/erp/fa/fixed-assets/{asset_id}/capitalize/commit")
def commit_capitalize_fixed_asset(
    asset_id: str,
    request: FixedAssetCapitalizationRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_assets_service.commit_capitalize(
        asset_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/fa/fixed-assets/{asset_id}/status/preview")
def preview_fixed_asset_status_change(
    asset_id: str,
    request: FixedAssetStatusRequest,
) -> dict[str, Any]:
    return fixed_assets_service.preview_status_change(asset_id, request)


@app.post("/api/erp/fa/fixed-assets/{asset_id}/status/commit")
def commit_fixed_asset_status_change(
    asset_id: str,
    request: FixedAssetStatusRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_assets_service.commit_status_change(
        asset_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/fa/depreciation-schedules")
def list_depreciation_schedules() -> dict[str, Any]:
    schedules = fixed_assets_depreciation_service.list_depreciation_schedules()
    return {"depreciation_schedules": schedules, "count": len(schedules)}


@app.get("/api/erp/fa/depreciation-schedules/{depreciation_schedule_id}")
def get_depreciation_schedule(depreciation_schedule_id: str) -> dict[str, Any]:
    return {
        "depreciation_schedule": fixed_assets_depreciation_service.get_depreciation_schedule(
            depreciation_schedule_id
        )
    }


@app.post("/api/erp/fa/depreciation-schedules/preview")
def preview_generate_depreciation_schedule(
    request: DepreciationScheduleGenerateRequest,
) -> dict[str, Any]:
    return fixed_assets_depreciation_service.preview_generate(request)


@app.post("/api/erp/fa/depreciation-schedules/commit")
def commit_generate_depreciation_schedule(
    request: DepreciationScheduleGenerateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_assets_depreciation_service.commit_generate(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/preview")
def preview_update_depreciation_schedule(
    depreciation_schedule_id: str,
    request: DepreciationScheduleUpdateRequest,
) -> dict[str, Any]:
    return fixed_assets_depreciation_service.preview_update(depreciation_schedule_id, request)


@app.post("/api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/commit")
def commit_update_depreciation_schedule(
    depreciation_schedule_id: str,
    request: DepreciationScheduleUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_assets_depreciation_service.commit_update(
        depreciation_schedule_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/{action_key}/preview")
def preview_depreciation_schedule_action(
    depreciation_schedule_id: str,
    action_key: str,
    request: DepreciationScheduleActionRequest,
) -> dict[str, Any]:
    return fixed_assets_depreciation_service.preview_action(
        depreciation_schedule_id,
        action_key,
        request,
    )


@app.post("/api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/{action_key}/commit")
def commit_depreciation_schedule_action(
    depreciation_schedule_id: str,
    action_key: str,
    request: DepreciationScheduleActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_assets_depreciation_service.commit_action(
        depreciation_schedule_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/fa/fixed-asset-transfers")
def list_fixed_asset_transfers() -> dict[str, Any]:
    transfers = fixed_asset_transfers_service.list_transfers()
    return {"fixed_asset_transfers": transfers, "count": len(transfers)}


@app.get("/api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}")
def get_fixed_asset_transfer(fixed_asset_transfer_id: str) -> dict[str, Any]:
    return {
        "fixed_asset_transfer": fixed_asset_transfers_service.get_transfer(
            fixed_asset_transfer_id
        )
    }


@app.post("/api/erp/fa/fixed-asset-transfers/preview")
def preview_create_fixed_asset_transfer(
    request: FixedAssetTransferCreateRequest,
) -> dict[str, Any]:
    return fixed_asset_transfers_service.preview_create(request)


@app.post("/api/erp/fa/fixed-asset-transfers/commit")
def commit_create_fixed_asset_transfer(
    request: FixedAssetTransferCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_asset_transfers_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/preview")
def preview_update_fixed_asset_transfer(
    fixed_asset_transfer_id: str,
    request: FixedAssetTransferUpdateRequest,
) -> dict[str, Any]:
    return fixed_asset_transfers_service.preview_update(fixed_asset_transfer_id, request)


@app.post("/api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/commit")
def commit_update_fixed_asset_transfer(
    fixed_asset_transfer_id: str,
    request: FixedAssetTransferUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_asset_transfers_service.commit_update(
        fixed_asset_transfer_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/{action_key}/preview")
def preview_fixed_asset_transfer_action(
    fixed_asset_transfer_id: str,
    action_key: str,
    request: FixedAssetLifecycleActionRequest,
) -> dict[str, Any]:
    return fixed_asset_transfers_service.preview_action(
        fixed_asset_transfer_id,
        action_key,
        request,
    )


@app.post("/api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/{action_key}/commit")
def commit_fixed_asset_transfer_action(
    fixed_asset_transfer_id: str,
    action_key: str,
    request: FixedAssetLifecycleActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_asset_transfers_service.commit_action(
        fixed_asset_transfer_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/fa/fixed-asset-disposals")
def list_fixed_asset_disposals() -> dict[str, Any]:
    disposals = fixed_asset_disposals_service.list_disposals()
    return {"fixed_asset_disposals": disposals, "count": len(disposals)}


@app.get("/api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}")
def get_fixed_asset_disposal(fixed_asset_disposal_id: str) -> dict[str, Any]:
    return {
        "fixed_asset_disposal": fixed_asset_disposals_service.get_disposal(
            fixed_asset_disposal_id
        )
    }


@app.post("/api/erp/fa/fixed-asset-disposals/preview")
def preview_create_fixed_asset_disposal(
    request: FixedAssetDisposalCreateRequest,
) -> dict[str, Any]:
    return fixed_asset_disposals_service.preview_create(request)


@app.post("/api/erp/fa/fixed-asset-disposals/commit")
def commit_create_fixed_asset_disposal(
    request: FixedAssetDisposalCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_asset_disposals_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/preview")
def preview_update_fixed_asset_disposal(
    fixed_asset_disposal_id: str,
    request: FixedAssetDisposalUpdateRequest,
) -> dict[str, Any]:
    return fixed_asset_disposals_service.preview_update(fixed_asset_disposal_id, request)


@app.post("/api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/commit")
def commit_update_fixed_asset_disposal(
    fixed_asset_disposal_id: str,
    request: FixedAssetDisposalUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_asset_disposals_service.commit_update(
        fixed_asset_disposal_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/{action_key}/preview")
def preview_fixed_asset_disposal_action(
    fixed_asset_disposal_id: str,
    action_key: str,
    request: FixedAssetLifecycleActionRequest,
) -> dict[str, Any]:
    return fixed_asset_disposals_service.preview_action(
        fixed_asset_disposal_id,
        action_key,
        request,
    )


@app.post("/api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/{action_key}/commit")
def commit_fixed_asset_disposal_action(
    fixed_asset_disposal_id: str,
    action_key: str,
    request: FixedAssetLifecycleActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return fixed_asset_disposals_service.commit_action(
        fixed_asset_disposal_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/ap/vendors")
def list_ap_vendors() -> dict[str, Any]:
    vendors = vendor_management_service.list_vendors()
    return {"vendors": vendors, "count": len(vendors)}


@app.post("/api/erp/ap/vendors/preview")
def preview_create_ap_vendor(request: VendorCreateRequest) -> dict[str, Any]:
    return vendor_management_service.preview_create(request)


@app.post("/api/erp/ap/vendors/commit")
def commit_create_ap_vendor(
    request: VendorCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return vendor_management_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ap/vendors/{vendor_id}/preview")
def preview_update_ap_vendor(
    vendor_id: str,
    request: VendorUpdateRequest,
) -> dict[str, Any]:
    return vendor_management_service.preview_update(vendor_id, request)


@app.post("/api/erp/ap/vendors/{vendor_id}/commit")
def commit_update_ap_vendor(
    vendor_id: str,
    request: VendorUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return vendor_management_service.commit_update(
        vendor_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ap/vendors/{vendor_id}/status/preview")
def preview_ap_vendor_status_change(
    vendor_id: str,
    request: VendorStatusRequest,
) -> dict[str, Any]:
    return vendor_management_service.preview_status_change(vendor_id, request)


@app.post("/api/erp/ap/vendors/{vendor_id}/status/commit")
def commit_ap_vendor_status_change(
    vendor_id: str,
    request: VendorStatusRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return vendor_management_service.commit_status_change(
        vendor_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/ar/customers")
def list_ar_customers() -> dict[str, Any]:
    customers = customer_management_service.list_customers()
    return {"customers": customers, "count": len(customers)}


@app.post("/api/erp/ar/customers/preview")
def preview_create_ar_customer(request: CustomerCreateRequest) -> dict[str, Any]:
    return customer_management_service.preview_create(request)


@app.post("/api/erp/ar/customers/commit")
def commit_create_ar_customer(
    request: CustomerCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return customer_management_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ar/customers/{customer_id}/preview")
def preview_update_ar_customer(
    customer_id: str,
    request: CustomerUpdateRequest,
) -> dict[str, Any]:
    return customer_management_service.preview_update(customer_id, request)


@app.post("/api/erp/ar/customers/{customer_id}/commit")
def commit_update_ar_customer(
    customer_id: str,
    request: CustomerUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return customer_management_service.commit_update(
        customer_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ar/customers/{customer_id}/status/preview")
def preview_ar_customer_status_change(
    customer_id: str,
    request: CustomerStatusRequest,
) -> dict[str, Any]:
    return customer_management_service.preview_status_change(customer_id, request)


@app.post("/api/erp/ar/customers/{customer_id}/status/commit")
def commit_ar_customer_status_change(
    customer_id: str,
    request: CustomerStatusRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return customer_management_service.commit_status_change(
        customer_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/ar/invoices")
def list_ar_invoices() -> dict[str, Any]:
    invoices = ar_invoices_service.list_ar_invoices()
    return {"ar_invoices": invoices, "count": len(invoices)}


@app.get("/api/erp/ar/invoices/{ar_invoice_id}")
def get_ar_invoice(ar_invoice_id: str) -> dict[str, Any]:
    return ar_invoices_service.get_ar_invoice(ar_invoice_id)


@app.post("/api/erp/ar/invoices/preview")
def preview_create_ar_invoice(request: ARInvoiceCreateRequest) -> dict[str, Any]:
    return ar_invoices_service.preview_create(request)


@app.post("/api/erp/ar/invoices/commit")
def commit_create_ar_invoice(
    request: ARInvoiceCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return ar_invoices_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ar/invoices/{ar_invoice_id}/preview")
def preview_update_ar_invoice(
    ar_invoice_id: str,
    request: ARInvoiceUpdateRequest,
) -> dict[str, Any]:
    return ar_invoices_service.preview_update(ar_invoice_id, request)


@app.post("/api/erp/ar/invoices/{ar_invoice_id}/commit")
def commit_update_ar_invoice(
    ar_invoice_id: str,
    request: ARInvoiceUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return ar_invoices_service.commit_update(
        ar_invoice_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ar/invoices/{ar_invoice_id}/{action_key}/preview")
def preview_ar_invoice_action(
    ar_invoice_id: str,
    action_key: str,
    request: ARInvoiceActionRequest,
) -> dict[str, Any]:
    return ar_invoices_service.preview_action(ar_invoice_id, action_key, request)


@app.post("/api/erp/ar/invoices/{ar_invoice_id}/{action_key}/commit")
def commit_ar_invoice_action(
    ar_invoice_id: str,
    action_key: str,
    request: ARInvoiceActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return ar_invoices_service.commit_action(
        ar_invoice_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/ar/cash-receipts")
def list_cash_receipts() -> dict[str, Any]:
    receipts = cash_receipts_service.list_cash_receipts()
    return {"cash_receipts": receipts, "count": len(receipts)}


@app.get("/api/erp/ar/cash-receipts/eligible-invoices")
def list_cash_receipt_eligible_invoices(customer_id: str = Query(default="")) -> dict[str, Any]:
    invoices = cash_receipts_service.list_eligible_ar_invoices(customer_id=customer_id)
    return {"eligible_ar_invoices": invoices, "count": len(invoices)}


@app.get("/api/erp/ar/cash-receipts/{cash_receipt_id}")
def get_cash_receipt(cash_receipt_id: str) -> dict[str, Any]:
    return cash_receipts_service.get_cash_receipt(cash_receipt_id)


@app.post("/api/erp/ar/cash-receipts/preview")
def preview_create_cash_receipt(request: CashReceiptCreateRequest) -> dict[str, Any]:
    return cash_receipts_service.preview_create(request)


@app.post("/api/erp/ar/cash-receipts/commit")
def commit_create_cash_receipt(
    request: CashReceiptCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cash_receipts_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ar/cash-receipts/{cash_receipt_id}/preview")
def preview_update_cash_receipt(
    cash_receipt_id: str,
    request: CashReceiptUpdateRequest,
) -> dict[str, Any]:
    return cash_receipts_service.preview_update(cash_receipt_id, request)


@app.post("/api/erp/ar/cash-receipts/{cash_receipt_id}/commit")
def commit_update_cash_receipt(
    cash_receipt_id: str,
    request: CashReceiptUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cash_receipts_service.commit_update(
        cash_receipt_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ar/cash-receipts/{cash_receipt_id}/apply/preview")
def preview_apply_cash_receipt(
    cash_receipt_id: str,
    request: CashReceiptApplyRequest,
) -> dict[str, Any]:
    return cash_receipts_service.preview_apply(cash_receipt_id, request)


@app.post("/api/erp/ar/cash-receipts/{cash_receipt_id}/apply/commit")
def commit_apply_cash_receipt(
    cash_receipt_id: str,
    request: CashReceiptApplyRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cash_receipts_service.commit_apply(
        cash_receipt_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ar/cash-receipts/{cash_receipt_id}/{action_key}/preview")
def preview_cash_receipt_action(
    cash_receipt_id: str,
    action_key: str,
    request: CashReceiptActionRequest,
) -> dict[str, Any]:
    return cash_receipts_service.preview_action(cash_receipt_id, action_key, request)


@app.post("/api/erp/ar/cash-receipts/{cash_receipt_id}/{action_key}/commit")
def commit_cash_receipt_action(
    cash_receipt_id: str,
    action_key: str,
    request: CashReceiptActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cash_receipts_service.commit_action(
        cash_receipt_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/cash/bank-accounts")
def list_bank_accounts() -> dict[str, Any]:
    bank_accounts = cash_management_service.list_bank_accounts()
    return {"bank_accounts": bank_accounts, "count": len(bank_accounts)}


@app.post("/api/erp/cash/bank-accounts/preview")
def preview_create_bank_account(request: BankAccountCreateRequest) -> dict[str, Any]:
    return cash_management_service.preview_create_bank_account(request)


@app.post("/api/erp/cash/bank-accounts/commit")
def commit_create_bank_account(
    request: BankAccountCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cash_management_service.commit_create_bank_account(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/cash/bank-accounts/{bank_account_id}")
def get_bank_account(bank_account_id: str) -> dict[str, Any]:
    return cash_management_service.get_bank_account(bank_account_id)


@app.post("/api/erp/cash/bank-accounts/{bank_account_id}/preview")
def preview_update_bank_account(
    bank_account_id: str,
    request: BankAccountUpdateRequest,
) -> dict[str, Any]:
    return cash_management_service.preview_update_bank_account(bank_account_id, request)


@app.post("/api/erp/cash/bank-accounts/{bank_account_id}/commit")
def commit_update_bank_account(
    bank_account_id: str,
    request: BankAccountUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cash_management_service.commit_update_bank_account(
        bank_account_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/cash/bank-accounts/{bank_account_id}/status/preview")
def preview_bank_account_status(
    bank_account_id: str,
    request: BankAccountStatusRequest,
) -> dict[str, Any]:
    return cash_management_service.preview_bank_account_status(bank_account_id, request)


@app.post("/api/erp/cash/bank-accounts/{bank_account_id}/status/commit")
def commit_bank_account_status(
    bank_account_id: str,
    request: BankAccountStatusRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cash_management_service.commit_bank_account_status(
        bank_account_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/cash/ledger-entries")
def list_cash_ledger_entries() -> dict[str, Any]:
    ledger_entries = cash_management_service.list_cash_ledger_entries()
    return {"cash_ledger_entries": ledger_entries, "count": len(ledger_entries)}


@app.post("/api/erp/cash/ledger-entries/preview")
def preview_create_cash_ledger_entry(request: CashLedgerEntryCreateRequest) -> dict[str, Any]:
    return cash_management_service.preview_create_cash_ledger_entry(request)


@app.post("/api/erp/cash/ledger-entries/commit")
def commit_create_cash_ledger_entry(
    request: CashLedgerEntryCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cash_management_service.commit_create_cash_ledger_entry(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/cash/ledger-entries/{cash_ledger_entry_id}")
def get_cash_ledger_entry(cash_ledger_entry_id: str) -> dict[str, Any]:
    return cash_management_service.get_cash_ledger_entry(cash_ledger_entry_id)


@app.post("/api/erp/cash/ledger-entries/{cash_ledger_entry_id}/{action_key}/preview")
def preview_cash_ledger_action(
    cash_ledger_entry_id: str,
    action_key: str,
    request: CashLedgerEntryActionRequest,
) -> dict[str, Any]:
    return cash_management_service.preview_cash_ledger_action(cash_ledger_entry_id, action_key, request)


@app.post("/api/erp/cash/ledger-entries/{cash_ledger_entry_id}/{action_key}/commit")
def commit_cash_ledger_action(
    cash_ledger_entry_id: str,
    action_key: str,
    request: CashLedgerEntryActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cash_management_service.commit_cash_ledger_action(
        cash_ledger_entry_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/cash/bank-statements")
def list_bank_statements() -> dict[str, Any]:
    bank_statements = bank_reconciliation_service.list_bank_statements()
    return {"bank_statements": bank_statements, "count": len(bank_statements)}


@app.post("/api/erp/cash/bank-statements/preview")
def preview_create_bank_statement(request: BankStatementCreateRequest) -> dict[str, Any]:
    return bank_reconciliation_service.preview_create_bank_statement(request)


@app.post("/api/erp/cash/bank-statements/commit")
def commit_create_bank_statement(
    request: BankStatementCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return bank_reconciliation_service.commit_create_bank_statement(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/cash/bank-statements/{bank_statement_id}")
def get_bank_statement(bank_statement_id: str) -> dict[str, Any]:
    return bank_reconciliation_service.get_bank_statement(bank_statement_id)


@app.post("/api/erp/cash/bank-statements/{bank_statement_id}/preview")
def preview_update_bank_statement(
    bank_statement_id: str,
    request: BankStatementUpdateRequest,
) -> dict[str, Any]:
    return bank_reconciliation_service.preview_update_bank_statement(bank_statement_id, request)


@app.post("/api/erp/cash/bank-statements/{bank_statement_id}/commit")
def commit_update_bank_statement(
    bank_statement_id: str,
    request: BankStatementUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return bank_reconciliation_service.commit_update_bank_statement(
        bank_statement_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/cash/bank-statements/{bank_statement_id}/{action_key}/preview")
def preview_bank_statement_action(
    bank_statement_id: str,
    action_key: str,
    request: BankStatementActionRequest,
) -> dict[str, Any]:
    return bank_reconciliation_service.preview_bank_statement_action(bank_statement_id, action_key, request)


@app.post("/api/erp/cash/bank-statements/{bank_statement_id}/{action_key}/commit")
def commit_bank_statement_action(
    bank_statement_id: str,
    action_key: str,
    request: BankStatementActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return bank_reconciliation_service.commit_bank_statement_action(
        bank_statement_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/cash/bank-reconciliations")
def list_bank_reconciliations() -> dict[str, Any]:
    bank_reconciliations = bank_reconciliation_service.list_bank_reconciliations()
    return {"bank_reconciliations": bank_reconciliations, "count": len(bank_reconciliations)}


@app.post("/api/erp/cash/bank-reconciliations/preview")
def preview_create_bank_reconciliation(request: BankReconciliationCreateRequest) -> dict[str, Any]:
    return bank_reconciliation_service.preview_create_reconciliation(request)


@app.post("/api/erp/cash/bank-reconciliations/commit")
def commit_create_bank_reconciliation(
    request: BankReconciliationCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return bank_reconciliation_service.commit_create_reconciliation(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}")
def get_bank_reconciliation(bank_reconciliation_id: str) -> dict[str, Any]:
    return bank_reconciliation_service.get_bank_reconciliation(bank_reconciliation_id)


@app.post("/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/preview")
def preview_update_bank_reconciliation(
    bank_reconciliation_id: str,
    request: BankReconciliationUpdateRequest,
) -> dict[str, Any]:
    return bank_reconciliation_service.preview_update_reconciliation(bank_reconciliation_id, request)


@app.post("/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/commit")
def commit_update_bank_reconciliation(
    bank_reconciliation_id: str,
    request: BankReconciliationUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return bank_reconciliation_service.commit_update_reconciliation(
        bank_reconciliation_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/match/preview")
def preview_bank_reconciliation_match(
    bank_reconciliation_id: str,
    request: BankReconciliationMatchRequest,
) -> dict[str, Any]:
    return bank_reconciliation_service.preview_match_reconciliation_lines(bank_reconciliation_id, request)


@app.post("/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/match/commit")
def commit_bank_reconciliation_match(
    bank_reconciliation_id: str,
    request: BankReconciliationMatchRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return bank_reconciliation_service.commit_match_reconciliation_lines(
        bank_reconciliation_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/{action_key}/preview")
def preview_bank_reconciliation_action(
    bank_reconciliation_id: str,
    action_key: str,
    request: BankReconciliationActionRequest,
) -> dict[str, Any]:
    return bank_reconciliation_service.preview_reconciliation_action(bank_reconciliation_id, action_key, request)


@app.post("/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/{action_key}/commit")
def commit_bank_reconciliation_action(
    bank_reconciliation_id: str,
    action_key: str,
    request: BankReconciliationActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return bank_reconciliation_service.commit_reconciliation_action(
        bank_reconciliation_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/budget/versions")
def list_budget_versions() -> dict[str, Any]:
    versions = budget_management_service.list_budget_versions()
    return {"budget_versions": versions, "count": len(versions)}


@app.post("/api/erp/budget/versions/preview")
def preview_create_budget_version(request: BudgetVersionCreateRequest) -> dict[str, Any]:
    return budget_management_service.preview_create_version(request)


@app.post("/api/erp/budget/versions/commit")
def commit_create_budget_version(
    request: BudgetVersionCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return budget_management_service.commit_create_version(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/budget/versions/{budget_version_id}")
def get_budget_version(budget_version_id: str) -> dict[str, Any]:
    return budget_management_service.get_budget_version(budget_version_id)


@app.post("/api/erp/budget/versions/{budget_version_id}/preview")
def preview_update_budget_version(
    budget_version_id: str,
    request: BudgetVersionUpdateRequest,
) -> dict[str, Any]:
    return budget_management_service.preview_update_version(budget_version_id, request)


@app.post("/api/erp/budget/versions/{budget_version_id}/commit")
def commit_update_budget_version(
    budget_version_id: str,
    request: BudgetVersionUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return budget_management_service.commit_update_version(
        budget_version_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/budget/versions/{budget_version_id}/{action_key}/preview")
def preview_budget_version_action(
    budget_version_id: str,
    action_key: str,
    request: BudgetVersionActionRequest,
) -> dict[str, Any]:
    return budget_management_service.preview_version_action(budget_version_id, action_key, request)


@app.post("/api/erp/budget/versions/{budget_version_id}/{action_key}/commit")
def commit_budget_version_action(
    budget_version_id: str,
    action_key: str,
    request: BudgetVersionActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return budget_management_service.commit_version_action(
        budget_version_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/budget/lines")
def list_budget_lines(
    budget_version_id: str = "",
    budget_version_code: str = "",
) -> dict[str, Any]:
    lines = budget_management_service.list_budget_lines(
        budget_version_id=budget_version_id.strip(),
        budget_version_code=budget_version_code.strip(),
    )
    return {"budget_lines": lines, "count": len(lines)}


@app.post("/api/erp/budget/lines/preview")
def preview_create_budget_line(request: BudgetLineCreateRequest) -> dict[str, Any]:
    return budget_management_service.preview_create_line(request)


@app.post("/api/erp/budget/lines/commit")
def commit_create_budget_line(
    request: BudgetLineCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return budget_management_service.commit_create_line(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/budget/lines/{budget_line_id}")
def get_budget_line(budget_line_id: str) -> dict[str, Any]:
    return budget_management_service.get_budget_line(budget_line_id)


@app.post("/api/erp/budget/lines/{budget_line_id}/preview")
def preview_update_budget_line(
    budget_line_id: str,
    request: BudgetLineUpdateRequest,
) -> dict[str, Any]:
    return budget_management_service.preview_update_line(budget_line_id, request)


@app.post("/api/erp/budget/lines/{budget_line_id}/commit")
def commit_update_budget_line(
    budget_line_id: str,
    request: BudgetLineUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return budget_management_service.commit_update_line(
        budget_line_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/budget/lines/{budget_line_id}/{action_key}/preview")
def preview_budget_line_action(
    budget_line_id: str,
    action_key: str,
    request: BudgetLineActionRequest,
) -> dict[str, Any]:
    return budget_management_service.preview_line_action(budget_line_id, action_key, request)


@app.post("/api/erp/budget/lines/{budget_line_id}/{action_key}/commit")
def commit_budget_line_action(
    budget_line_id: str,
    action_key: str,
    request: BudgetLineActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return budget_management_service.commit_line_action(
        budget_line_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/forecast/versions")
def list_forecast_versions() -> dict[str, Any]:
    versions = forecast_management_service.list_forecast_versions()
    return {"forecast_versions": versions, "count": len(versions)}


@app.post("/api/erp/forecast/versions/preview")
def preview_create_forecast_version(request: ForecastVersionCreateRequest) -> dict[str, Any]:
    return forecast_management_service.preview_create_version(request)


@app.post("/api/erp/forecast/versions/commit")
def commit_create_forecast_version(
    request: ForecastVersionCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return forecast_management_service.commit_create_version(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/forecast/versions/{forecast_version_id}")
def get_forecast_version(forecast_version_id: str) -> dict[str, Any]:
    return forecast_management_service.get_forecast_version(forecast_version_id)


@app.post("/api/erp/forecast/versions/{forecast_version_id}/preview")
def preview_update_forecast_version(
    forecast_version_id: str,
    request: ForecastVersionUpdateRequest,
) -> dict[str, Any]:
    return forecast_management_service.preview_update_version(forecast_version_id, request)


@app.post("/api/erp/forecast/versions/{forecast_version_id}/commit")
def commit_update_forecast_version(
    forecast_version_id: str,
    request: ForecastVersionUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return forecast_management_service.commit_update_version(
        forecast_version_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/forecast/versions/{forecast_version_id}/{action_key}/preview")
def preview_forecast_version_action(
    forecast_version_id: str,
    action_key: str,
    request: ForecastVersionActionRequest,
) -> dict[str, Any]:
    return forecast_management_service.preview_version_action(forecast_version_id, action_key, request)


@app.post("/api/erp/forecast/versions/{forecast_version_id}/{action_key}/commit")
def commit_forecast_version_action(
    forecast_version_id: str,
    action_key: str,
    request: ForecastVersionActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return forecast_management_service.commit_version_action(
        forecast_version_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/forecast/lines")
def list_forecast_lines(
    forecast_version_id: str = "",
    forecast_version_code: str = "",
) -> dict[str, Any]:
    lines = forecast_management_service.list_forecast_lines(
        forecast_version_id=forecast_version_id.strip(),
        forecast_version_code=forecast_version_code.strip(),
    )
    return {"forecast_lines": lines, "count": len(lines)}


@app.post("/api/erp/forecast/lines/preview")
def preview_create_forecast_line(request: ForecastLineCreateRequest) -> dict[str, Any]:
    return forecast_management_service.preview_create_line(request)


@app.post("/api/erp/forecast/lines/commit")
def commit_create_forecast_line(
    request: ForecastLineCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return forecast_management_service.commit_create_line(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/forecast/lines/{forecast_line_id}")
def get_forecast_line(forecast_line_id: str) -> dict[str, Any]:
    return forecast_management_service.get_forecast_line(forecast_line_id)


@app.post("/api/erp/forecast/lines/{forecast_line_id}/preview")
def preview_update_forecast_line(
    forecast_line_id: str,
    request: ForecastLineUpdateRequest,
) -> dict[str, Any]:
    return forecast_management_service.preview_update_line(forecast_line_id, request)


@app.post("/api/erp/forecast/lines/{forecast_line_id}/commit")
def commit_update_forecast_line(
    forecast_line_id: str,
    request: ForecastLineUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return forecast_management_service.commit_update_line(
        forecast_line_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/forecast/lines/{forecast_line_id}/{action_key}/preview")
def preview_forecast_line_action(
    forecast_line_id: str,
    action_key: str,
    request: ForecastLineActionRequest,
) -> dict[str, Any]:
    return forecast_management_service.preview_line_action(forecast_line_id, action_key, request)


@app.post("/api/erp/forecast/lines/{forecast_line_id}/{action_key}/commit")
def commit_forecast_line_action(
    forecast_line_id: str,
    action_key: str,
    request: ForecastLineActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return forecast_management_service.commit_line_action(
        forecast_line_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/forecast/assumptions")
def list_forecast_assumptions(
    forecast_version_id: str = "",
    forecast_version_code: str = "",
) -> dict[str, Any]:
    assumptions = forecast_management_service.list_forecast_assumptions(
        forecast_version_id=forecast_version_id.strip(),
        forecast_version_code=forecast_version_code.strip(),
    )
    return {"forecast_assumptions": assumptions, "count": len(assumptions)}


@app.post("/api/erp/forecast/assumptions/preview")
def preview_create_forecast_assumption(request: ForecastAssumptionRecordRequest) -> dict[str, Any]:
    return forecast_management_service.preview_create_assumption(request)


@app.post("/api/erp/forecast/assumptions/commit")
def commit_create_forecast_assumption(
    request: ForecastAssumptionRecordRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return forecast_management_service.commit_create_assumption(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/forecast/assumptions/{forecast_assumption_id}")
def get_forecast_assumption(forecast_assumption_id: str) -> dict[str, Any]:
    return forecast_management_service.get_forecast_assumption(forecast_assumption_id)


@app.post("/api/erp/forecast/assumptions/{forecast_assumption_id}/preview")
def preview_update_forecast_assumption(
    forecast_assumption_id: str,
    request: ForecastAssumptionRecordRequest,
) -> dict[str, Any]:
    return forecast_management_service.preview_update_assumption(forecast_assumption_id, request)


@app.post("/api/erp/forecast/assumptions/{forecast_assumption_id}/commit")
def commit_update_forecast_assumption(
    forecast_assumption_id: str,
    request: ForecastAssumptionRecordRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return forecast_management_service.commit_update_assumption(
        forecast_assumption_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/ap/invoices")
def list_ap_invoices() -> dict[str, Any]:
    invoices = ap_invoices_service.list_ap_invoices()
    return {"ap_invoices": invoices, "count": len(invoices)}


@app.get("/api/erp/ap/invoices/{ap_invoice_id}")
def get_ap_invoice(ap_invoice_id: str) -> dict[str, Any]:
    return ap_invoices_service.get_ap_invoice(ap_invoice_id)


@app.post("/api/erp/ap/invoices/preview")
def preview_create_ap_invoice(request: APInvoiceCreateRequest) -> dict[str, Any]:
    return ap_invoices_service.preview_create(request)


@app.post("/api/erp/ap/invoices/commit")
def commit_create_ap_invoice(
    request: APInvoiceCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return ap_invoices_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ap/invoices/{ap_invoice_id}/preview")
def preview_update_ap_invoice(
    ap_invoice_id: str,
    request: APInvoiceUpdateRequest,
) -> dict[str, Any]:
    return ap_invoices_service.preview_update(ap_invoice_id, request)


@app.post("/api/erp/ap/invoices/{ap_invoice_id}/commit")
def commit_update_ap_invoice(
    ap_invoice_id: str,
    request: APInvoiceUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return ap_invoices_service.commit_update(
        ap_invoice_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ap/invoices/{ap_invoice_id}/{action_key}/preview")
def preview_ap_invoice_action(
    ap_invoice_id: str,
    action_key: str,
    request: APInvoiceActionRequest,
) -> dict[str, Any]:
    return ap_invoices_service.preview_action(ap_invoice_id, action_key, request)


@app.post("/api/erp/ap/invoices/{ap_invoice_id}/{action_key}/commit")
def commit_ap_invoice_action(
    ap_invoice_id: str,
    action_key: str,
    request: APInvoiceActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return ap_invoices_service.commit_action(
        ap_invoice_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/ap/payment-runs")
def list_payment_runs() -> dict[str, Any]:
    payment_runs = payment_runs_service.list_payment_runs()
    return {"payment_runs": payment_runs, "count": len(payment_runs)}


@app.get("/api/erp/ap/payment-runs/eligible-invoices")
def list_payment_run_eligible_invoices() -> dict[str, Any]:
    invoices = payment_runs_service.list_eligible_invoices()
    return {"eligible_invoices": invoices, "count": len(invoices)}


@app.get("/api/erp/ap/payment-runs/cash-management-obligations")
def list_payment_run_cash_management_obligations() -> dict[str, Any]:
    obligations = payment_runs_service.list_cash_management_obligations()
    return {"obligations": obligations, "count": len(obligations)}


@app.get("/api/erp/ap/payment-runs/{payment_run_id}")
def get_payment_run(payment_run_id: str) -> dict[str, Any]:
    return payment_runs_service.get_payment_run(payment_run_id)


@app.post("/api/erp/ap/payment-runs/preview")
def preview_create_payment_run(request: PaymentRunCreateRequest) -> dict[str, Any]:
    return payment_runs_service.preview_create(request)


@app.post("/api/erp/ap/payment-runs/commit")
def commit_create_payment_run(
    request: PaymentRunCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return payment_runs_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ap/payment-runs/{payment_run_id}/preview")
def preview_update_payment_run(
    payment_run_id: str,
    request: PaymentRunUpdateRequest,
) -> dict[str, Any]:
    return payment_runs_service.preview_update(payment_run_id, request)


@app.post("/api/erp/ap/payment-runs/{payment_run_id}/commit")
def commit_update_payment_run(
    payment_run_id: str,
    request: PaymentRunUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return payment_runs_service.commit_update(
        payment_run_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/ap/payment-runs/{payment_run_id}/{action_key}/preview")
def preview_payment_run_action(
    payment_run_id: str,
    action_key: str,
    request: PaymentRunActionRequest,
) -> dict[str, Any]:
    return payment_runs_service.preview_action(payment_run_id, action_key, request)


@app.post("/api/erp/ap/payment-runs/{payment_run_id}/{action_key}/commit")
def commit_payment_run_action(
    payment_run_id: str,
    action_key: str,
    request: PaymentRunActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return payment_runs_service.commit_action(
        payment_run_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/procurement/requisitions")
def list_purchase_requisitions() -> dict[str, Any]:
    requisitions = purchase_requisitions_service.list_requisitions()
    return {"requisitions": requisitions, "count": len(requisitions)}


@app.get("/api/erp/procurement/requisitions/{requisition_id}")
def get_purchase_requisition(requisition_id: str) -> dict[str, Any]:
    return purchase_requisitions_service.get_requisition(requisition_id)


@app.post("/api/erp/procurement/requisitions/preview")
def preview_create_purchase_requisition(request: PurchaseRequisitionCreateRequest) -> dict[str, Any]:
    return purchase_requisitions_service.preview_create(request)


@app.post("/api/erp/procurement/requisitions/commit")
def commit_create_purchase_requisition(
    request: PurchaseRequisitionCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return purchase_requisitions_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/procurement/requisitions/{requisition_id}/preview")
def preview_update_purchase_requisition(
    requisition_id: str,
    request: PurchaseRequisitionUpdateRequest,
) -> dict[str, Any]:
    return purchase_requisitions_service.preview_update(requisition_id, request)


@app.post("/api/erp/procurement/requisitions/{requisition_id}/commit")
def commit_update_purchase_requisition(
    requisition_id: str,
    request: PurchaseRequisitionUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return purchase_requisitions_service.commit_update(
        requisition_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/procurement/requisitions/{requisition_id}/{action_key}/preview")
def preview_purchase_requisition_action(
    requisition_id: str,
    action_key: str,
    request: PurchaseRequisitionActionRequest,
) -> dict[str, Any]:
    return purchase_requisitions_service.preview_action(requisition_id, action_key, request)


@app.post("/api/erp/procurement/requisitions/{requisition_id}/{action_key}/commit")
def commit_purchase_requisition_action(
    requisition_id: str,
    action_key: str,
    request: PurchaseRequisitionActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return purchase_requisitions_service.commit_action(
        requisition_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/procurement/purchase-orders")
def list_purchase_orders() -> dict[str, Any]:
    purchase_orders = purchase_orders_service.list_purchase_orders()
    return {"purchase_orders": purchase_orders, "count": len(purchase_orders)}


@app.get("/api/erp/procurement/purchase-orders/{po_id}")
def get_purchase_order(po_id: str) -> dict[str, Any]:
    return purchase_orders_service.get_purchase_order(po_id)


@app.post("/api/erp/procurement/purchase-orders/preview")
def preview_create_purchase_order(request: PurchaseOrderCreateRequest) -> dict[str, Any]:
    return purchase_orders_service.preview_create(request)


@app.post("/api/erp/procurement/purchase-orders/commit")
def commit_create_purchase_order(
    request: PurchaseOrderCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return purchase_orders_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/procurement/purchase-orders/from-requisition/preview")
def preview_create_purchase_order_from_requisition(
    request: PurchaseOrderFromRequisitionRequest,
) -> dict[str, Any]:
    return purchase_orders_service.preview_create_from_requisition(request)


@app.post("/api/erp/procurement/purchase-orders/from-requisition/commit")
def commit_create_purchase_order_from_requisition(
    request: PurchaseOrderFromRequisitionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return purchase_orders_service.commit_create_from_requisition(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/procurement/purchase-orders/{po_id}/preview")
def preview_update_purchase_order(
    po_id: str,
    request: PurchaseOrderUpdateRequest,
) -> dict[str, Any]:
    return purchase_orders_service.preview_update(po_id, request)


@app.post("/api/erp/procurement/purchase-orders/{po_id}/commit")
def commit_update_purchase_order(
    po_id: str,
    request: PurchaseOrderUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return purchase_orders_service.commit_update(
        po_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/procurement/purchase-orders/{po_id}/{action_key}/preview")
def preview_purchase_order_action(
    po_id: str,
    action_key: str,
    request: PurchaseOrderActionRequest,
) -> dict[str, Any]:
    return purchase_orders_service.preview_action(po_id, action_key, request)


@app.post("/api/erp/procurement/purchase-orders/{po_id}/{action_key}/commit")
def commit_purchase_order_action(
    po_id: str,
    action_key: str,
    request: PurchaseOrderActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return purchase_orders_service.commit_action(
        po_id,
        action_key,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/procurement/receipts")
def list_receipts() -> dict[str, Any]:
    receipts = receiving_service.list_receipts()
    return {"receipts": receipts, "count": len(receipts)}


@app.get("/api/erp/procurement/receipts/po/{po_id}/matching-quantities")
def receipt_backed_po_quantities(po_id: str) -> dict[str, Any]:
    return receiving_service.get_receipt_backed_po_quantities(po_id)


@app.get("/api/erp/procurement/receipts/{receipt_id}")
def get_receipt(receipt_id: str) -> dict[str, Any]:
    return receiving_service.get_receipt(receipt_id)


@app.post("/api/erp/procurement/receipts/preview")
def preview_create_receipt(request: ReceiptCreateRequest) -> dict[str, Any]:
    return receiving_service.preview_create(request)


@app.post("/api/erp/procurement/receipts/commit")
def commit_create_receipt(
    request: ReceiptCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return receiving_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/procurement/receipts/{receipt_id}/void/preview")
def preview_void_receipt(
    receipt_id: str,
    request: ReceiptVoidRequest,
) -> dict[str, Any]:
    return receiving_service.preview_void(receipt_id, request)


@app.post("/api/erp/procurement/receipts/{receipt_id}/void/commit")
def commit_void_receipt(
    receipt_id: str,
    request: ReceiptVoidRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return receiving_service.commit_void(
        receipt_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/inventory/items")
def list_inventory_items() -> dict[str, Any]:
    items = inventory_items_service.list_items()
    return {"items": items, "count": len(items)}


@app.post("/api/erp/inventory/items/preview")
def preview_create_inventory_item(request: InventoryItemCreateRequest) -> dict[str, Any]:
    return inventory_items_service.preview_create(request)


@app.post("/api/erp/inventory/items/commit")
def commit_create_inventory_item(
    request: InventoryItemCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return inventory_items_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/items/{item_id}/preview")
def preview_update_inventory_item(
    item_id: str,
    request: InventoryItemUpdateRequest,
) -> dict[str, Any]:
    return inventory_items_service.preview_update(item_id, request)


@app.post("/api/erp/inventory/items/{item_id}/commit")
def commit_update_inventory_item(
    item_id: str,
    request: InventoryItemUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return inventory_items_service.commit_update(
        item_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/items/{item_id}/status/preview")
def preview_inventory_item_status_change(
    item_id: str,
    request: InventoryItemStatusRequest,
) -> dict[str, Any]:
    return inventory_items_service.preview_status_change(item_id, request)


@app.post("/api/erp/inventory/items/{item_id}/status/commit")
def commit_inventory_item_status_change(
    item_id: str,
    request: InventoryItemStatusRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return inventory_items_service.commit_status_change(
        item_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/inventory/warehouses")
def list_inventory_warehouses() -> dict[str, Any]:
    warehouses = warehouses_service.list_warehouses()
    return {"warehouses": warehouses, "count": len(warehouses)}


@app.post("/api/erp/inventory/warehouses/preview")
def preview_create_warehouse(request: WarehouseCreateRequest) -> dict[str, Any]:
    return warehouses_service.preview_create(request)


@app.post("/api/erp/inventory/warehouses/commit")
def commit_create_warehouse(
    request: WarehouseCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return warehouses_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/warehouses/{warehouse_id}/preview")
def preview_update_warehouse(
    warehouse_id: str,
    request: WarehouseUpdateRequest,
) -> dict[str, Any]:
    return warehouses_service.preview_update(warehouse_id, request)


@app.post("/api/erp/inventory/warehouses/{warehouse_id}/commit")
def commit_update_warehouse(
    warehouse_id: str,
    request: WarehouseUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return warehouses_service.commit_update(
        warehouse_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/warehouses/{warehouse_id}/status/preview")
def preview_warehouse_status_change(
    warehouse_id: str,
    request: WarehouseStatusRequest,
) -> dict[str, Any]:
    return warehouses_service.preview_status_change(warehouse_id, request)


@app.post("/api/erp/inventory/warehouses/{warehouse_id}/status/commit")
def commit_warehouse_status_change(
    warehouse_id: str,
    request: WarehouseStatusRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return warehouses_service.commit_status_change(
        warehouse_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/erp/inventory/transactions")
def list_inventory_transactions() -> dict[str, Any]:
    transactions = inventory_transactions_service.list_transactions()
    return {"inventory_transactions": transactions, "count": len(transactions)}


@app.get("/api/erp/inventory/transactions/{inventory_transaction_id}")
def get_inventory_transaction_detail(inventory_transaction_id: str) -> dict[str, Any]:
    return inventory_transactions_service.get_transaction_detail(inventory_transaction_id)


@app.get("/api/erp/inventory/stock-balances")
def list_inventory_stock_balances() -> dict[str, Any]:
    balances = inventory_transactions_service.current_stock_balances()
    return {"stock_balances": balances, "count": len(balances)}


@app.get("/api/erp/inventory/stock-balances/{item_id_or_number}/{warehouse_id_or_code}")
def get_inventory_stock_balance(
    item_id_or_number: str,
    warehouse_id_or_code: str,
) -> dict[str, Any]:
    balance = inventory_transactions_service.current_stock_balance(
        item_id_or_number=item_id_or_number,
        warehouse_id_or_code=warehouse_id_or_code,
    )
    if balance is None:
        raise HTTPException(status_code=404, detail="Item or warehouse not found for stock balance lookup.")
    return {"stock_balance": balance}


@app.get("/api/erp/inventory/cycle-counts")
def list_cycle_counts() -> dict[str, Any]:
    cycle_counts = cycle_counts_service.list_cycle_counts()
    return {"cycle_counts": cycle_counts, "count": len(cycle_counts)}


@app.get("/api/erp/inventory/cycle-counts/{cycle_count_id}")
def get_cycle_count_detail(cycle_count_id: str) -> dict[str, Any]:
    return cycle_counts_service.get_cycle_count_detail(cycle_count_id)


@app.post("/api/erp/inventory/cycle-counts/preview")
def preview_create_cycle_count(request: CycleCountCreateRequest) -> dict[str, Any]:
    return cycle_counts_service.preview_create(request)


@app.post("/api/erp/inventory/cycle-counts/commit")
def commit_create_cycle_count(
    request: CycleCountCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cycle_counts_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/preview")
def preview_update_cycle_count(
    cycle_count_id: str,
    request: CycleCountUpdateRequest,
) -> dict[str, Any]:
    return cycle_counts_service.preview_update(cycle_count_id, request)


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/commit")
def commit_update_cycle_count(
    cycle_count_id: str,
    request: CycleCountUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cycle_counts_service.commit_update(
        cycle_count_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/start/preview")
def preview_start_cycle_count(
    cycle_count_id: str,
    request: CycleCountActionRequest,
) -> dict[str, Any]:
    return cycle_counts_service.preview_start(cycle_count_id, request)


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/start/commit")
def commit_start_cycle_count(
    cycle_count_id: str,
    request: CycleCountActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cycle_counts_service.commit_start(
        cycle_count_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/results/preview")
def preview_cycle_count_results(
    cycle_count_id: str,
    request: CycleCountResultsRequest,
) -> dict[str, Any]:
    return cycle_counts_service.preview_results(cycle_count_id, request)


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/results/commit")
def commit_cycle_count_results(
    cycle_count_id: str,
    request: CycleCountResultsRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cycle_counts_service.commit_results(
        cycle_count_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/submit/preview")
def preview_submit_cycle_count(
    cycle_count_id: str,
    request: CycleCountActionRequest,
) -> dict[str, Any]:
    return cycle_counts_service.preview_submit(cycle_count_id, request)


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/submit/commit")
def commit_submit_cycle_count(
    cycle_count_id: str,
    request: CycleCountActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cycle_counts_service.commit_submit(
        cycle_count_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/approve/preview")
def preview_approve_cycle_count(
    cycle_count_id: str,
    request: CycleCountActionRequest,
) -> dict[str, Any]:
    return cycle_counts_service.preview_approve(cycle_count_id, request)


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/approve/commit")
def commit_approve_cycle_count(
    cycle_count_id: str,
    request: CycleCountActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cycle_counts_service.commit_approve(
        cycle_count_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/reject/preview")
def preview_reject_cycle_count(
    cycle_count_id: str,
    request: CycleCountActionRequest,
) -> dict[str, Any]:
    return cycle_counts_service.preview_reject(cycle_count_id, request)


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/reject/commit")
def commit_reject_cycle_count(
    cycle_count_id: str,
    request: CycleCountActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cycle_counts_service.commit_reject(
        cycle_count_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/post-adjustments/preview")
def preview_post_cycle_count_adjustments(
    cycle_count_id: str,
    request: CycleCountActionRequest,
) -> dict[str, Any]:
    return cycle_counts_service.preview_post_adjustments(cycle_count_id, request)


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/post-adjustments/commit")
def commit_post_cycle_count_adjustments(
    cycle_count_id: str,
    request: CycleCountActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cycle_counts_service.commit_post_adjustments(
        cycle_count_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/cancel/preview")
def preview_cancel_cycle_count(
    cycle_count_id: str,
    request: CycleCountActionRequest,
) -> dict[str, Any]:
    return cycle_counts_service.preview_cancel(cycle_count_id, request)


@app.post("/api/erp/inventory/cycle-counts/{cycle_count_id}/cancel/commit")
def commit_cancel_cycle_count(
    cycle_count_id: str,
    request: CycleCountActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return cycle_counts_service.commit_cancel(
        cycle_count_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/transactions/preview")
def preview_create_inventory_transaction(request: InventoryTransactionCreateRequest) -> dict[str, Any]:
    return inventory_transactions_service.preview_create(request)


@app.post("/api/erp/inventory/transactions/commit")
def commit_create_inventory_transaction(
    request: InventoryTransactionCreateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return inventory_transactions_service.commit_create(
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/transactions/{inventory_transaction_id}/preview")
def preview_update_inventory_transaction(
    inventory_transaction_id: str,
    request: InventoryTransactionUpdateRequest,
) -> dict[str, Any]:
    return inventory_transactions_service.preview_update(inventory_transaction_id, request)


@app.post("/api/erp/inventory/transactions/{inventory_transaction_id}/commit")
def commit_update_inventory_transaction(
    inventory_transaction_id: str,
    request: InventoryTransactionUpdateRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return inventory_transactions_service.commit_update(
        inventory_transaction_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/transactions/{inventory_transaction_id}/post/preview")
def preview_post_inventory_transaction(
    inventory_transaction_id: str,
    request: InventoryTransactionActionRequest,
) -> dict[str, Any]:
    return inventory_transactions_service.preview_post(inventory_transaction_id, request)


@app.post("/api/erp/inventory/transactions/{inventory_transaction_id}/post/commit")
def commit_post_inventory_transaction(
    inventory_transaction_id: str,
    request: InventoryTransactionActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return inventory_transactions_service.commit_post(
        inventory_transaction_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.post("/api/erp/inventory/transactions/{inventory_transaction_id}/void/preview")
def preview_void_inventory_transaction(
    inventory_transaction_id: str,
    request: InventoryTransactionActionRequest,
) -> dict[str, Any]:
    return inventory_transactions_service.preview_void(inventory_transaction_id, request)


@app.post("/api/erp/inventory/transactions/{inventory_transaction_id}/void/commit")
def commit_void_inventory_transaction(
    inventory_transaction_id: str,
    request: InventoryTransactionActionRequest,
    x_confirm_generation: str | None = Header(default=None, alias="X-Confirm-Generation"),
) -> dict[str, Any]:
    return inventory_transactions_service.commit_void(
        inventory_transaction_id,
        request,
        confirmation_header=x_confirm_generation,
    )


@app.get("/api/samples/{source}/{entity}")
def sample_entity(
    source: str,
    entity: str,
    limit: int = Query(default=10, ge=1, le=100),
) -> dict[str, Any]:
    source_map = {"netsuite": "netsuite", "sap": "sap_hana", "sap_hana": "sap_hana"}
    source_key = source_map.get(source)
    if not source_key:
        raise HTTPException(status_code=404, detail=f"Unknown source: {source}")
    rows = _csv_rows(source_key, entity, limit)
    return {"source": source_key, "entity": safe_entity_name(entity), "row_count": len(rows), "rows": rows}


@app.get("/assets/{asset_path:path}", include_in_schema=False)
def frontend_asset(asset_path: str) -> FileResponse:
    current_settings = settings()
    if not current_settings.serve_frontend:
        raise HTTPException(status_code=404, detail="Frontend serving is disabled")
    assets_root = current_settings.frontend_dist / "assets"
    file_path = _safe_frontend_file(assets_root, asset_path)
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Frontend asset not found")
    return FileResponse(file_path)


@app.get("/", include_in_schema=False, response_model=None)
def frontend_root() -> Any:
    index_path = _frontend_index_path()
    if index_path:
        return FileResponse(index_path)
    return {
        "service": APP_TITLE,
        "status": "frontend_build_not_found",
        "api_health": "/api/health",
    }


@app.get("/{full_path:path}", include_in_schema=False)
def frontend_spa_fallback(full_path: str) -> FileResponse:
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API route not found")
    index_path = _frontend_index_path()
    if not index_path:
        raise HTTPException(status_code=404, detail="Frontend build not found")
    return FileResponse(index_path)
