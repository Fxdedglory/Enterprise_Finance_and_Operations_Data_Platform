from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_admin_config import AdminConfigService
from app.backend.erp_analytics import ERPAnalyticsReadinessService
from app.backend.erp_ap_invoices import AP_INVOICE_FIELDS, AP_INVOICE_LINE_FIELDS
from app.backend.erp_ar_invoices import AR_INVOICE_FIELDS, AR_INVOICE_LINE_FIELDS
from app.backend.erp_cash_management import CASH_LEDGER_ENTRY_FIELDS
from app.backend.erp_cash_receipts import CASH_RECEIPT_FIELDS
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS, ChartOfAccountsService
from app.backend.erp_depreciation import DEPRECIATION_SCHEDULE_FIELDS
from app.backend.erp_financial_close import FinancialCloseService
from app.backend.erp_financial_statements import FinancialStatementsService
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS, FiscalPeriodsService
from app.backend.erp_fixed_asset_lifecycle import FIXED_ASSET_DISPOSAL_FIELDS
from app.backend.erp_fixed_assets import FIXED_ASSET_FIELDS
from app.backend.erp_gl_reports import GLReportsService
from app.backend.erp_inventory import ITEM_FIELDS
from app.backend.erp_inventory_transactions import (
    TRANSACTION_HEADER_FIELDS,
    TRANSACTION_LINE_FIELDS,
)
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS, JOURNAL_ENTRY_LINE_FIELDS
from app.backend.erp_payment_runs import PAYMENT_RUN_FIELDS
from app.backend.erp_subledger_posting import SUBLEDGER_GL_LINK_FIELDS, SubledgerPostingService
from app.backend.erp_trial_balance import TrialBalanceService
from app.backend.erp_workflow import (
    read_erp_csv,
    read_workflow_operations,
    write_erp_csv,
    write_erp_json,
)
from app.backend.main import app


@pytest.fixture
def subledger_services(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[dict[str, Any]]:
    data_root = tmp_path / "data" / "erp"
    operations_path = tmp_path / "metadata" / "workflow_operations.json"
    accounts_service = ChartOfAccountsService(
        accounts_path=data_root / "chart_of_accounts.csv",
        workflow_operations_path=operations_path,
    )
    periods_service = FiscalPeriodsService(
        periods_path=data_root / "fiscal_periods.csv",
        workflow_operations_path=operations_path,
    )
    admin_service = AdminConfigService(
        data_root=data_root,
        accounts_path=accounts_service.accounts_path,
        workflow_operations_path=operations_path,
    )
    service = SubledgerPostingService(
        runs_path=data_root / "subledger_posting_runs.csv",
        run_lines_path=data_root / "subledger_posting_run_lines.csv",
        links_path=data_root / "subledger_gl_links.csv",
        exceptions_path=data_root / "subledger_posting_exceptions.csv",
        journal_entries_path=data_root / "journal_entries.csv",
        journal_lines_path=data_root / "journal_entry_lines.csv",
        ap_invoices_path=data_root / "ap_invoices.csv",
        ap_invoice_lines_path=data_root / "ap_invoice_lines.csv",
        payment_runs_path=data_root / "payment_runs.csv",
        ar_invoices_path=data_root / "ar_invoices.csv",
        ar_invoice_lines_path=data_root / "ar_invoice_lines.csv",
        cash_receipts_path=data_root / "cash_receipts.csv",
        cash_ledger_entries_path=data_root / "cash_ledger_entries.csv",
        depreciation_schedules_path=data_root / "depreciation_schedules.csv",
        fixed_assets_path=data_root / "fixed_assets.csv",
        inventory_transactions_path=data_root / "inventory_transactions.csv",
        inventory_transaction_lines_path=data_root / "inventory_transaction_lines.csv",
        items_path=data_root / "items.csv",
        fixed_asset_disposals_path=data_root / "fixed_asset_disposals.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=periods_service,
        admin_config_service=admin_service,
        workflow_operations_path=operations_path,
    )
    trial_balance_service = TrialBalanceService(
        accounts_path=accounts_service.accounts_path,
        periods_path=periods_service.periods_path,
        entries_path=service.journal_entries_path,
        lines_path=service.journal_lines_path,
    )
    gl_reports_service = GLReportsService(
        accounts_path=accounts_service.accounts_path,
        periods_path=periods_service.periods_path,
        entries_path=service.journal_entries_path,
        lines_path=service.journal_lines_path,
    )
    financial_statements_service = FinancialStatementsService(
        accounts_path=accounts_service.accounts_path,
        periods_path=periods_service.periods_path,
        entries_path=service.journal_entries_path,
        lines_path=service.journal_lines_path,
        close_runs_path=data_root / "financial_close_runs.csv",
        mapping_path=data_root / "financial_statement_mappings.json",
    )
    financial_close_service = FinancialCloseService(
        runs_path=data_root / "financial_close_runs.csv",
        check_results_path=data_root / "financial_close_check_results.csv",
        journal_entries_path=service.journal_entries_path,
        ap_invoices_path=service.ap_invoices_path,
        payment_runs_path=service.payment_runs_path,
        ar_invoices_path=service.ar_invoices_path,
        cash_receipts_path=service.cash_receipts_path,
        depreciation_schedules_path=service.depreciation_schedules_path,
        fiscal_periods_service=periods_service,
        trial_balance_service=trial_balance_service,
        subledger_posting_service=service,
        workflow_operations_path=operations_path,
    )
    analytics_service = ERPAnalyticsReadinessService(
        data_root=data_root,
        workflow_operations_path=operations_path,
    )
    seed_reference_data(data_root, accounts_service, periods_service)
    seed_source_documents(data_root)
    service.ensure_posting_files()
    write_erp_csv(service.journal_entries_path, [], JOURNAL_ENTRY_FIELDS)
    write_erp_csv(service.journal_lines_path, [], JOURNAL_ENTRY_LINE_FIELDS)
    write_erp_json(operations_path, [])
    monkeypatch.setattr(backend_main, "subledger_posting_service", service)
    monkeypatch.setattr(backend_main, "trial_balance_service", trial_balance_service)
    monkeypatch.setattr(backend_main, "gl_reports_service", gl_reports_service)
    monkeypatch.setattr(backend_main, "financial_statements_service", financial_statements_service)
    monkeypatch.setattr(backend_main, "financial_close_service", financial_close_service)
    monkeypatch.setattr(backend_main, "analytics_service", analytics_service)
    yield {
        "data_root": data_root,
        "service": service,
        "accounts_service": accounts_service,
        "periods_service": periods_service,
        "analytics_service": analytics_service,
        "operations_path": operations_path,
    }


def role_headers(role: str, user: str = "subledger.user@example.com") -> dict[str, str]:
    return {"X-ERP-Role": role, "X-ERP-User": user}


def seed_reference_data(data_root: Path, accounts_service: ChartOfAccountsService, periods_service: FiscalPeriodsService) -> None:
    write_erp_csv(
        accounts_service.accounts_path,
        [
            account("COA-1000", "1000", "Operating Cash", "Asset", "Debit"),
            account("COA-1100", "1100", "Accounts Receivable", "Asset", "Debit"),
            account("COA-1200", "1200", "Inventory Asset", "Asset", "Debit"),
            account("COA-1300", "1300", "Inventory Clearing", "Liability", "Credit"),
            account("COA-1500", "1500", "Accumulated Depreciation", "Asset", "Credit"),
            account("COA-1600", "1600", "Fixed Asset Cost", "Asset", "Debit"),
            account("COA-1700", "1700", "Asset Accumulated Depreciation", "Asset", "Credit"),
            account("COA-2000", "2000", "Accounts Payable", "Liability", "Credit"),
            account("COA-4000", "4000", "Product Revenue", "Revenue", "Credit"),
            account("COA-4200", "4200", "Inventory Adjustment Gain", "Revenue", "Credit"),
            account("COA-4300", "4300", "Gain on Disposal", "Revenue", "Credit"),
            account("COA-5000", "5000", "Operating Expense", "Expense", "Debit"),
            account("COA-5100", "5100", "Cost of Goods Sold", "Expense", "Debit"),
            account("COA-5200", "5200", "Inventory Adjustment Loss", "Expense", "Debit"),
            account("COA-6000", "6000", "Depreciation Expense", "Expense", "Debit"),
            account("COA-9999", "9999", "Inactive Expense", "Expense", "Debit", status="Blocked"),
        ],
        CHART_OF_ACCOUNTS_FIELDS,
    )
    write_erp_csv(
        periods_service.periods_path,
        [
            period("PER-2026-01", "2026", "1", "2026-01-01", "2026-01-31", "Open"),
            period("PER-2026-02", "2026", "2", "2026-02-01", "2026-02-28", "Closed"),
        ],
        FISCAL_PERIOD_FIELDS,
    )
    write_erp_csv(
        data_root / "posting_rules.csv",
        [
            posting_rule("PR-AP-INV", "AP_INV", "Accounts Payable", "AP Invoice", "", "2000"),
            posting_rule("PR-AP-PAY", "AP_PAY", "Accounts Payable", "AP Payment Run", "2000", "1000"),
            posting_rule("PR-AR-INV", "AR_INV", "Accounts Receivable", "AR Invoice", "1100", ""),
            posting_rule("PR-CASH-REC", "CASH_REC", "Accounts Receivable", "Cash Receipt", "1000", "1100"),
            posting_rule("PR-DEP", "DEP", "Fixed Assets", "Depreciation Schedule", "6000", "1500"),
            posting_rule("PR-INV-REC", "INV_REC", "Inventory", "Inventory Receipt", "", "1300"),
            posting_rule("PR-INV-ISS", "INV_ISS", "Inventory", "Inventory Issue", "5100", ""),
            posting_rule("PR-INV-ADJ-IN", "INV_ADJ_IN", "Inventory", "Inventory Adjustment Increase", "", "4200"),
            posting_rule("PR-INV-ADJ-OUT", "INV_ADJ_OUT", "Inventory", "Inventory Adjustment Decrease", "5200", ""),
        ],
        [
            "posting_rule_id",
            "rule_code",
            "module",
            "workflow",
            "debit_account_code",
            "credit_account_code",
            "status",
            "created_at",
            "created_by",
            "updated_at",
            "updated_by",
            "source_workflow",
            "source_operation_id",
        ],
    )


def seed_source_documents(data_root: Path) -> None:
    write_erp_csv(data_root / "ap_invoices.csv", [ap_invoice()], AP_INVOICE_FIELDS)
    write_erp_csv(data_root / "ap_invoice_lines.csv", [ap_invoice_line()], AP_INVOICE_LINE_FIELDS)
    write_erp_csv(data_root / "payment_runs.csv", [payment_run()], PAYMENT_RUN_FIELDS)
    write_erp_csv(data_root / "ar_invoices.csv", [ar_invoice()], AR_INVOICE_FIELDS)
    write_erp_csv(data_root / "ar_invoice_lines.csv", [ar_invoice_line()], AR_INVOICE_LINE_FIELDS)
    write_erp_csv(data_root / "cash_receipts.csv", [cash_receipt()], CASH_RECEIPT_FIELDS)
    write_erp_csv(data_root / "cash_ledger_entries.csv", [cash_ledger_entry()], CASH_LEDGER_ENTRY_FIELDS)
    write_erp_csv(data_root / "items.csv", [inventory_item()], ITEM_FIELDS)
    write_erp_csv(
        data_root / "inventory_transactions.csv",
        [
            inventory_transaction("INVTXN-REC", "IT-REC-100", "Receipt", "100.00"),
            inventory_transaction("INVTXN-ISS", "IT-ISS-100", "Issue", "80.00"),
            inventory_transaction("INVTXN-ADJ-IN", "IT-ADJ-IN-100", "Adjustment", "25.00"),
            inventory_transaction("INVTXN-ADJ-OUT", "IT-ADJ-OUT-100", "Adjustment", "15.00"),
            inventory_transaction("INVTXN-TRN", "IT-TRN-100", "Transfer", "60.00"),
            inventory_transaction("INVTXN-DRAFT", "IT-DRAFT-100", "Receipt", "20.00", status="Draft"),
            inventory_transaction("INVTXN-VOID", "IT-VOID-100", "Receipt", "20.00", status="Voided"),
        ],
        TRANSACTION_HEADER_FIELDS,
    )
    write_erp_csv(
        data_root / "inventory_transaction_lines.csv",
        [
            inventory_transaction_line("INVTXN-REC-L1", "INVTXN-REC", "100.00", destination_warehouse_id="WH-1", destination_warehouse_code="MAIN"),
            inventory_transaction_line("INVTXN-ISS-L1", "INVTXN-ISS", "80.00", source_warehouse_id="WH-1", source_warehouse_code="MAIN"),
            inventory_transaction_line("INVTXN-ADJ-IN-L1", "INVTXN-ADJ-IN", "25.00", destination_warehouse_id="WH-1", destination_warehouse_code="MAIN", movement_direction="Increase"),
            inventory_transaction_line("INVTXN-ADJ-OUT-L1", "INVTXN-ADJ-OUT", "15.00", source_warehouse_id="WH-1", source_warehouse_code="MAIN", movement_direction="Decrease"),
            inventory_transaction_line("INVTXN-TRN-L1", "INVTXN-TRN", "60.00", source_warehouse_id="WH-1", source_warehouse_code="MAIN", destination_warehouse_id="WH-2", destination_warehouse_code="SECOND"),
            inventory_transaction_line("INVTXN-DRAFT-L1", "INVTXN-DRAFT", "20.00", destination_warehouse_id="WH-1", destination_warehouse_code="MAIN"),
            inventory_transaction_line("INVTXN-VOID-L1", "INVTXN-VOID", "20.00", destination_warehouse_id="WH-1", destination_warehouse_code="MAIN"),
        ],
        TRANSACTION_LINE_FIELDS,
    )
    write_erp_csv(data_root / "fixed_assets.csv", [fixed_asset(), fixed_asset_disposal_asset()], FIXED_ASSET_FIELDS)
    write_erp_csv(data_root / "depreciation_schedules.csv", [depreciation_schedule()], DEPRECIATION_SCHEDULE_FIELDS)
    write_erp_csv(
        data_root / "fixed_asset_disposals.csv",
        [
            fixed_asset_disposal(),
            fixed_asset_disposal("FAD-DRAFT-1", "FAD-DRAFT-100", status="Draft", approval_status="Draft"),
            fixed_asset_disposal("FAD-APPROVED-1", "FAD-APPROVED-100", status="Approved", approval_status="Approved"),
            fixed_asset_disposal("FAD-REJECTED-1", "FAD-REJECTED-100", status="Rejected", approval_status="Rejected"),
            fixed_asset_disposal("FAD-VOID-1", "FAD-VOID-100", status="Voided", approval_status="Voided"),
        ],
        FIXED_ASSET_DISPOSAL_FIELDS,
    )


def account(
    account_id: str,
    code: str,
    name: str,
    account_type: str,
    normal_balance: str,
    *,
    status: str = "Active",
    posting: bool = True,
) -> dict[str, Any]:
    return {
        "account_id": account_id,
        "account_code": code,
        "account_name": name,
        "account_type": account_type,
        "normal_balance": normal_balance,
        "parent_account_code": "",
        "is_posting_account": "true" if posting else "false",
        "status": status,
        "effective_date": "2026-01-01",
        "retired_date": "",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def period(period_id: str, fiscal_year: str, number: str, start: str, end: str, status: str) -> dict[str, Any]:
    return {
        "period_id": period_id,
        "fiscal_year": fiscal_year,
        "period_number": number,
        "period_name": f"{fiscal_year} Period {number}",
        "start_date": start,
        "end_date": end,
        "status": status,
        "is_adjustment_period": "false",
        "closed_at": "",
        "closed_by": "",
        "reopened_at": "",
        "reopened_by": "",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def posting_rule(
    rule_id: str,
    code: str,
    module: str,
    workflow: str,
    debit: str,
    credit: str,
) -> dict[str, Any]:
    return {
        "posting_rule_id": rule_id,
        "rule_code": code,
        "module": module,
        "workflow": workflow,
        "debit_account_code": debit,
        "credit_account_code": credit,
        "status": "Active",
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "seed",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": "seed",
        "source_operation_id": "seed-op",
    }


def base_record(fields: list[str]) -> dict[str, str]:
    return {field: "" for field in fields}


def ap_invoice(**overrides: Any) -> dict[str, Any]:
    row = base_record(AP_INVOICE_FIELDS)
    row.update(
        {
            "ap_invoice_id": "APINV-1",
            "invoice_number": "AP-100",
            "invoice_date": "2026-01-10",
            "posting_date": "2026-01-10",
            "period_id": "PER-2026-01",
            "currency": "USD",
            "subtotal_amount": "100.00",
            "tax_amount": "0.00",
            "shipping_amount": "0.00",
            "total_amount": "100.00",
            "status": "Posted",
            "match_status": "Matched",
            "approval_status": "Posted",
            "payment_status": "Not Scheduled",
        }
    )
    row.update(overrides)
    return row


def ap_invoice_line(**overrides: Any) -> dict[str, Any]:
    row = base_record(AP_INVOICE_LINE_FIELDS)
    row.update(
        {
            "ap_invoice_line_id": "APINV-L1",
            "ap_invoice_id": "APINV-1",
            "line_number": "1",
            "item_description": "Consulting",
            "quantity_invoiced": "1",
            "unit_price": "100.00",
            "line_amount": "100.00",
            "gl_account_code": "5000",
            "department": "FIN",
            "project": "ERP",
        }
    )
    row.update(overrides)
    return row


def payment_run(**overrides: Any) -> dict[str, Any]:
    row = base_record(PAYMENT_RUN_FIELDS)
    row.update(
        {
            "payment_run_id": "PAYRUN-1",
            "payment_run_number": "PAY-100",
            "payment_date": "2026-01-15",
            "payment_method": "ACH",
            "currency": "USD",
            "status": "Paid",
            "total_invoice_count": "1",
            "total_payment_amount": "100.00",
        }
    )
    row.update(overrides)
    return row


def ar_invoice(**overrides: Any) -> dict[str, Any]:
    row = base_record(AR_INVOICE_FIELDS)
    row.update(
        {
            "ar_invoice_id": "ARINV-1",
            "invoice_number": "AR-100",
            "invoice_date": "2026-01-11",
            "posting_date": "2026-01-11",
            "period_id": "PER-2026-01",
            "currency": "USD",
            "subtotal_amount": "150.00",
            "tax_amount": "0.00",
            "shipping_amount": "0.00",
            "discount_amount": "0.00",
            "total_amount": "150.00",
            "open_amount": "150.00",
            "status": "Posted",
            "approval_status": "Posted",
            "payment_status": "Unpaid",
        }
    )
    row.update(overrides)
    return row


def ar_invoice_line(**overrides: Any) -> dict[str, Any]:
    row = base_record(AR_INVOICE_LINE_FIELDS)
    row.update(
        {
            "ar_invoice_line_id": "ARINV-L1",
            "ar_invoice_id": "ARINV-1",
            "line_number": "1",
            "item_description": "Subscription",
            "quantity": "1",
            "unit_price": "150.00",
            "line_amount": "150.00",
            "revenue_account_code": "4000",
            "department": "SALES",
            "project": "ERP",
        }
    )
    row.update(overrides)
    return row


def cash_receipt(**overrides: Any) -> dict[str, Any]:
    row = base_record(CASH_RECEIPT_FIELDS)
    row.update(
        {
            "cash_receipt_id": "CASHREC-1",
            "receipt_number": "CR-100",
            "receipt_date": "2026-01-12",
            "posting_date": "2026-01-12",
            "period_id": "PER-2026-01",
            "payment_method": "ACH",
            "currency": "USD",
            "receipt_amount": "150.00",
            "applied_amount": "150.00",
            "unapplied_amount": "0.00",
            "status": "Posted",
        }
    )
    row.update(overrides)
    return row


def cash_ledger_entry(**overrides: Any) -> dict[str, Any]:
    row = base_record(CASH_LEDGER_ENTRY_FIELDS)
    row.update(
        {
            "cash_ledger_entry_id": "CLED-1",
            "cash_entry_number": "CL-100",
            "transaction_date": "2026-01-13",
            "posting_date": "2026-01-13",
            "period_id": "PER-2026-01",
            "transaction_type": "Receipt",
            "direction": "Inflow",
            "currency": "USD",
            "amount": "25.00",
            "debit_account_code": "1000",
            "credit_account_code": "4000",
            "status": "Posted",
        }
    )
    row.update(overrides)
    return row


def inventory_item(**overrides: Any) -> dict[str, Any]:
    row = base_record(ITEM_FIELDS)
    row.update(
        {
            "item_id": "ITEM-1",
            "item_number": "ITEM-100",
            "item_name": "Tracked Widget",
            "item_type": "Inventory",
            "category": "Finished Goods",
            "uom": "EA",
            "track_inventory": "true",
            "standard_cost": "10.00",
            "valuation_method": "Standard Cost",
            "default_purchase_account_code": "1300",
            "inventory_asset_account_code": "1200",
            "cogs_account_code": "5100",
            "status": "Active",
        }
    )
    row.update(overrides)
    return row


def inventory_transaction(
    transaction_id: str,
    number: str,
    transaction_type: str,
    total_cost: str,
    *,
    status: str = "Posted",
    transaction_date: str = "2026-01-20",
) -> dict[str, Any]:
    row = base_record(TRANSACTION_HEADER_FIELDS)
    row.update(
        {
            "inventory_transaction_id": transaction_id,
            "transaction_number": number,
            "transaction_type": transaction_type,
            "transaction_date": transaction_date,
            "source_document_type": "Manual",
            "source_document_id": "",
            "status": status,
            "reason_code": "COUNT" if transaction_type == "Adjustment" else "",
            "memo": "Subledger test inventory transaction",
            "total_quantity": "1",
            "total_cost": total_cost,
        }
    )
    return row


def inventory_transaction_line(
    line_id: str,
    transaction_id: str,
    total_cost: str,
    *,
    source_warehouse_id: str = "",
    source_warehouse_code: str = "",
    destination_warehouse_id: str = "",
    destination_warehouse_code: str = "",
    movement_direction: str = "",
) -> dict[str, Any]:
    row = base_record(TRANSACTION_LINE_FIELDS)
    row.update(
        {
            "inventory_transaction_line_id": line_id,
            "inventory_transaction_id": transaction_id,
            "line_number": "1",
            "item_id": "ITEM-1",
            "item_number": "ITEM-100",
            "source_warehouse_id": source_warehouse_id,
            "source_warehouse_code": source_warehouse_code,
            "destination_warehouse_id": destination_warehouse_id,
            "destination_warehouse_code": destination_warehouse_code,
            "quantity": "1",
            "unit_cost": total_cost,
            "total_cost": total_cost,
            "movement_direction": movement_direction,
            "memo": "Subledger inventory test line",
        }
    )
    return row


def fixed_asset(**overrides: Any) -> dict[str, Any]:
    row = base_record(FIXED_ASSET_FIELDS)
    row.update(
        {
            "asset_id": "FXA-1",
            "asset_number": "FA-100",
            "asset_name": "Laptop Fleet",
            "asset_type": "Equipment",
            "acquisition_cost": "1200.00",
            "depreciable_basis": "1200.00",
            "accumulated_depreciation": "30.00",
            "net_book_value": "1170.00",
            "capitalization_status": "Capitalized",
            "status": "Active",
            "department": "IT",
            "asset_account_code": "1500",
            "accumulated_depreciation_account_code": "1500",
            "depreciation_expense_account_code": "6000",
        }
    )
    row.update(overrides)
    return row


def fixed_asset_disposal_asset(**overrides: Any) -> dict[str, Any]:
    row = fixed_asset(
        asset_id="FXA-DISP-1",
        asset_number="FA-DISP-100",
        asset_name="Disposed Press",
        acquisition_cost="1200.00",
        depreciable_basis="1200.00",
        accumulated_depreciation="300.00",
        net_book_value="900.00",
        status="Disposed",
        department="OPS",
        asset_account_code="1600",
        accumulated_depreciation_account_code="1700",
        gain_loss_account_code="4300",
    )
    row.update(overrides)
    return row


def depreciation_schedule(**overrides: Any) -> dict[str, Any]:
    row = base_record(DEPRECIATION_SCHEDULE_FIELDS)
    row.update(
        {
            "depreciation_schedule_id": "DEP-1",
            "schedule_number": "DEP-100",
            "asset_id": "FXA-1",
            "asset_number": "FA-100",
            "asset_name": "Laptop Fleet",
            "depreciation_start_date": "2026-01-31",
            "scheduled_depreciation_amount": "30.00",
            "posted_depreciation_amount": "30.00",
            "status": "Posted",
            "approval_status": "Posted",
            "posting_date": "2026-01-31",
            "period_id": "PER-2026-01",
        }
    )
    row.update(overrides)
    return row


def fixed_asset_disposal(
    disposal_id: str = "FAD-1",
    number: str = "FAD-100",
    *,
    status: str = "Posted",
    approval_status: str = "Approved",
    proceeds: str = "1000.00",
    costs: str = "20.00",
    gain_loss: str = "80.00",
    cash_account: str = "1000",
    gain_loss_account: str = "4300",
) -> dict[str, Any]:
    row = base_record(FIXED_ASSET_DISPOSAL_FIELDS)
    row.update(
        {
            "fixed_asset_disposal_id": disposal_id,
            "disposal_number": number,
            "asset_id": "FXA-DISP-1",
            "asset_number": "FA-DISP-100",
            "asset_name": "Disposed Press",
            "disposal_date": "2026-01-21",
            "posting_date": "2026-01-21",
            "period_id": "PER-2026-01",
            "disposal_method": "Sale",
            "status": status,
            "approval_status": approval_status,
            "acquisition_cost": "1200.00",
            "accumulated_depreciation": "300.00",
            "net_book_value_before_disposal": "900.00",
            "disposal_proceeds": proceeds,
            "disposal_costs": costs,
            "gain_loss_amount": gain_loss,
            "asset_account_code": "1600",
            "accumulated_depreciation_account_code": "1700",
            "gain_loss_account_code": gain_loss_account,
            "cash_or_receivable_account_code": cash_account,
            "journal_id": "",
        }
    )
    return row


def subledger_link(source_type: str, source_id: str, source_number: str) -> dict[str, Any]:
    return {
        "subledger_gl_link_id": f"LINK-{source_id}",
        "source_module": "ERP",
        "source_domain": "Inventory" if source_type == "Inventory Transaction" else "Fixed Assets",
        "source_workflow": "Inventory Transactions" if source_type == "Inventory Transaction" else "Asset Disposals",
        "source_document_type": source_type,
        "source_document_id": source_id,
        "source_document_number": source_number,
        "subledger_posting_run_id": "SLP-OLD",
        "journal_id": "JRN-OLD",
        "journal_number": "SLP-OLD-001",
        "posting_date": "2026-01-31",
        "period_id": "PER-2026-01",
        "posted_at": "2026-01-31T00:00:00Z",
        "posted_by": "seed",
        "source_operation_id": "seed-op",
    }


def create_payload(doc_type: str = "AP Invoice", doc_id: str = "APINV-1", **overrides: Any) -> dict[str, Any]:
    payload = {
        "posting_run_number": "SLP-2026-001",
        "fiscal_year": "2026",
        "period_id": "PER-2026-01",
        "posting_date": "2026-01-31",
        "source_documents": [{"source_document_type": doc_type, "source_document_id": doc_id}],
        "notes": "January source-linked posting",
        "actor": "controller@example.com",
    }
    payload.update(overrides)
    return payload


def commit_run(client: TestClient, payload: dict[str, Any] | None = None, role: str = "Controller") -> dict[str, Any]:
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=payload or create_payload(),
        headers={**role_headers(role), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def post_run(client: TestClient, run_id: str = "SLP-slp-2026-001", role: str = "Controller") -> dict[str, Any]:
    response = client.post(
        f"/api/erp/gl/subledger-posting/runs/{run_id}/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers(role), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_eligible_source_documents_endpoint_returns_empty_data(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data_root = tmp_path / "data" / "erp"
    operations_path = tmp_path / "metadata" / "workflow_operations.json"
    service = SubledgerPostingService(
        runs_path=data_root / "subledger_posting_runs.csv",
        run_lines_path=data_root / "subledger_posting_run_lines.csv",
        links_path=data_root / "subledger_gl_links.csv",
        exceptions_path=data_root / "subledger_posting_exceptions.csv",
        workflow_operations_path=operations_path,
    )
    monkeypatch.setattr(backend_main, "subledger_posting_service", service)
    response = TestClient(app).get("/api/erp/gl/subledger-posting/eligible-documents")
    assert response.status_code == 200
    assert response.json()["documents"] == []


def test_eligible_discovery_includes_supported_unlinked_documents(subledger_services: dict[str, Any]) -> None:
    response = TestClient(app).get("/api/erp/gl/subledger-posting/eligible-documents")
    assert response.status_code == 200
    doc_types = {row["source_document_type"] for row in response.json()["documents"]}
    assert {
        "AP Invoice",
        "AP Payment Run",
        "AR Invoice",
        "Cash Receipt",
        "Cash Ledger Entry",
        "Fixed Asset Depreciation Schedule",
        "Inventory Transaction",
        "Fixed Asset Disposal",
    }.issubset(doc_types)


def test_eligible_discovery_includes_posted_inventory_transactions_and_disposals(subledger_services: dict[str, Any]) -> None:
    response = TestClient(app).get("/api/erp/gl/subledger-posting/eligible-documents")
    assert response.status_code == 200
    documents = response.json()["documents"]
    inventory_numbers = {
        row["source_document_number"]
        for row in documents
        if row["source_document_type"] == "Inventory Transaction"
    }
    disposal_numbers = {
        row["source_document_number"]
        for row in documents
        if row["source_document_type"] == "Fixed Asset Disposal"
    }
    assert {"IT-REC-100", "IT-ISS-100", "IT-ADJ-IN-100", "IT-ADJ-OUT-100", "IT-TRN-100"}.issubset(inventory_numbers)
    assert "IT-DRAFT-100" not in inventory_numbers
    assert "IT-VOID-100" not in inventory_numbers
    assert disposal_numbers == {"FAD-100"}


def test_already_linked_source_documents_are_excluded_by_default(subledger_services: dict[str, Any]) -> None:
    service: SubledgerPostingService = subledger_services["service"]
    write_erp_csv(
        service.links_path,
        [
            {
                "subledger_gl_link_id": "LINK-1",
                "source_module": "ERP",
                "source_domain": "Accounts Payable",
                "source_workflow": "AP Invoices",
                "source_document_type": "AP Invoice",
                "source_document_id": "APINV-1",
                "source_document_number": "AP-100",
                "subledger_posting_run_id": "SLP-OLD",
                "journal_id": "JRN-OLD",
                "journal_number": "SLP-OLD-001",
                "posting_date": "2026-01-31",
                "period_id": "PER-2026-01",
                "posted_at": "2026-01-31T00:00:00Z",
                "posted_by": "seed",
                "source_operation_id": "seed-op",
            }
        ],
        SUBLEDGER_GL_LINK_FIELDS,
    )
    response = TestClient(app).get("/api/erp/gl/subledger-posting/eligible-documents")
    assert response.status_code == 200
    doc_types = {row["source_document_type"] for row in response.json()["documents"]}
    assert "AP Invoice" not in doc_types
    include_response = TestClient(app).get("/api/erp/gl/subledger-posting/eligible-documents?include_linked=true")
    linked = [row for row in include_response.json()["documents"] if row["source_document_type"] == "AP Invoice"]
    assert linked[0]["is_linked"] is True


def test_already_linked_inventory_and_disposal_sources_are_excluded(subledger_services: dict[str, Any]) -> None:
    service: SubledgerPostingService = subledger_services["service"]
    write_erp_csv(
        service.links_path,
        [
            subledger_link("Inventory Transaction", "INVTXN-REC", "IT-REC-100"),
            subledger_link("Fixed Asset Disposal", "FAD-1", "FAD-100"),
        ],
        SUBLEDGER_GL_LINK_FIELDS,
    )
    response = TestClient(app).get("/api/erp/gl/subledger-posting/eligible-documents")
    assert response.status_code == 200
    source_keys = {
        (row["source_document_type"], row["source_document_id"])
        for row in response.json()["documents"]
    }
    assert ("Inventory Transaction", "INVTXN-REC") not in source_keys
    assert ("Fixed Asset Disposal", "FAD-1") not in source_keys


def test_posting_run_create_preview_does_not_mutate_data(subledger_services: dict[str, Any]) -> None:
    service: SubledgerPostingService = subledger_services["service"]
    before = {
        "runs": read_erp_csv(service.runs_path),
        "lines": read_erp_csv(service.run_lines_path),
        "links": read_erp_csv(service.links_path),
        "journals": read_erp_csv(service.journal_entries_path),
    }
    response = TestClient(app).post("/api/erp/gl/subledger-posting/runs/preview", json=create_payload())
    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is True
    after = {
        "runs": read_erp_csv(service.runs_path),
        "lines": read_erp_csv(service.run_lines_path),
        "links": read_erp_csv(service.links_path),
        "journals": read_erp_csv(service.journal_entries_path),
    }
    assert after == before


def test_posting_run_create_commit_requires_confirmation_header(subledger_services: dict[str, Any]) -> None:
    response = TestClient(app).post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=create_payload(),
        headers=role_headers("Controller"),
    )
    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"


def test_posting_run_create_commit_writes_run_lines_and_audit(subledger_services: dict[str, Any]) -> None:
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(TestClient(app))
    runs = read_erp_csv(service.runs_path)
    lines = read_erp_csv(service.run_lines_path)
    operations = read_workflow_operations(subledger_services["operations_path"])
    assert runs[0]["status"] == "Ready"
    assert lines[0]["posting_status"] == "Ready"
    assert lines[0]["source_document_type"] == "AP Invoice"
    assert operations[-1]["workflow"] == "Subledger Posting"
    assert operations[-1]["permission_checked"] == "gl.workflow.commit"


def test_duplicate_posting_run_number_is_rejected(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_run(client)
    response = client.post("/api/erp/gl/subledger-posting/runs/preview", json=create_payload())
    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is False
    assert response.json()["validation"]["errors"][0]["code"] == "not_unique"


def test_posting_run_preview_surfaces_missing_posting_rules_as_exceptions(subledger_services: dict[str, Any]) -> None:
    data_root: Path = subledger_services["data_root"]
    write_erp_csv(
        data_root / "posting_rules.csv",
        [],
        [
            "posting_rule_id",
            "rule_code",
            "module",
            "workflow",
            "debit_account_code",
            "credit_account_code",
            "status",
            "created_at",
            "created_by",
            "updated_at",
            "updated_by",
            "source_workflow",
            "source_operation_id",
        ],
    )
    response = TestClient(app).post("/api/erp/gl/subledger-posting/runs/preview", json=create_payload())
    exceptions = response.json()["preview"]["exceptions"]
    assert response.status_code == 200
    assert exceptions[0]["exception_code"] == "missing_posting_rule"
    assert exceptions[0]["severity"] == "Hard Error"


def test_posting_run_preview_surfaces_invalid_gl_accounts_as_exceptions(subledger_services: dict[str, Any]) -> None:
    data_root: Path = subledger_services["data_root"]
    write_erp_csv(data_root / "ap_invoice_lines.csv", [ap_invoice_line(gl_account_code="9999")], AP_INVOICE_LINE_FIELDS)
    response = TestClient(app).post("/api/erp/gl/subledger-posting/runs/preview", json=create_payload())
    codes = {item["exception_code"] for item in response.json()["preview"]["exceptions"]}
    assert "inactive_gl_account" in codes


def test_inventory_receipt_issue_and_adjustment_previews_are_balanced(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    scenarios = [
        ("Inventory Transaction", "INVTXN-REC", "SLP-INV-REC", [("1200", "100.00", "0.00"), ("1300", "0.00", "100.00")]),
        ("Inventory Transaction", "INVTXN-ISS", "SLP-INV-ISS", [("5100", "80.00", "0.00"), ("1200", "0.00", "80.00")]),
        ("Inventory Transaction", "INVTXN-ADJ-IN", "SLP-INV-ADJ-IN", [("1200", "25.00", "0.00"), ("4200", "0.00", "25.00")]),
        ("Inventory Transaction", "INVTXN-ADJ-OUT", "SLP-INV-ADJ-OUT", [("5200", "15.00", "0.00"), ("1200", "0.00", "15.00")]),
    ]
    for doc_type, doc_id, run_number, expected_lines in scenarios:
        response = client.post(
            "/api/erp/gl/subledger-posting/runs/preview",
            json=create_payload(doc_type, doc_id, posting_run_number=run_number),
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["validation"]["valid"] is True
        journal = payload["preview"]["journal_previews"][0]
        actual_lines = [(line["account_code"], line["debit"], line["credit"]) for line in journal["lines"]]
        assert journal["total_debit"] == journal["total_credit"]
        assert actual_lines == expected_lines


def test_inventory_transfer_no_gl_impact_is_skipped_and_documented(subledger_services: dict[str, Any]) -> None:
    response = TestClient(app).post(
        "/api/erp/gl/subledger-posting/runs/preview",
        json=create_payload("Inventory Transaction", "INVTXN-TRN", posting_run_number="SLP-INV-TRN"),
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["validation"]["valid"] is True
    assert payload["preview"]["journal_previews"] == []
    assert payload["preview"]["lines"][0]["posting_status"] == "Skipped"
    assert payload["preview"]["exceptions"][0]["exception_code"] == "no_gl_impact_transfer"


def test_invalid_inventory_posting_accounts_create_exceptions(subledger_services: dict[str, Any]) -> None:
    data_root: Path = subledger_services["data_root"]
    write_erp_csv(data_root / "items.csv", [inventory_item(inventory_asset_account_code="9999")], ITEM_FIELDS)
    response = TestClient(app).post(
        "/api/erp/gl/subledger-posting/runs/preview",
        json=create_payload("Inventory Transaction", "INVTXN-REC", posting_run_number="SLP-INV-BAD"),
    )
    assert response.status_code == 200
    codes = {item["exception_code"] for item in response.json()["preview"]["exceptions"]}
    assert "inactive_gl_account" in codes


def test_fixed_asset_disposal_preview_balances_gain_loss_accounting(subledger_services: dict[str, Any]) -> None:
    response = TestClient(app).post(
        "/api/erp/gl/subledger-posting/runs/preview",
        json=create_payload("Fixed Asset Disposal", "FAD-1", posting_run_number="SLP-FAD-001"),
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["validation"]["valid"] is True
    journal = payload["preview"]["journal_previews"][0]
    assert journal["total_debit"] == journal["total_credit"] == "1300.00"
    lines = [(line["account_code"], line["debit"], line["credit"]) for line in journal["lines"]]
    assert lines == [
        ("1700", "300.00", "0.00"),
        ("1000", "1000.00", "0.00"),
        ("1600", "0.00", "1200.00"),
        ("1000", "0.00", "20.00"),
        ("4300", "0.00", "80.00"),
    ]


def test_missing_disposal_posting_accounts_create_exceptions(subledger_services: dict[str, Any]) -> None:
    data_root: Path = subledger_services["data_root"]
    write_erp_csv(
        data_root / "fixed_asset_disposals.csv",
        [fixed_asset_disposal(cash_account="", gain_loss_account="")],
        FIXED_ASSET_DISPOSAL_FIELDS,
    )
    response = TestClient(app).post(
        "/api/erp/gl/subledger-posting/runs/preview",
        json=create_payload("Fixed Asset Disposal", "FAD-1", posting_run_number="SLP-FAD-BAD"),
    )
    assert response.status_code == 200
    codes = [item["exception_code"] for item in response.json()["preview"]["exceptions"]]
    assert "missing_gl_account" in codes


def test_posting_run_post_preview_does_not_mutate_journals_or_links(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(client)
    before = {
        "journals": read_erp_csv(service.journal_entries_path),
        "links": read_erp_csv(service.links_path),
    }
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-2026-001/post/preview",
        json={"actor": "controller@example.com"},
    )
    assert response.status_code == 200
    assert response.json()["validation"]["valid"] is True
    after = {
        "journals": read_erp_csv(service.journal_entries_path),
        "links": read_erp_csv(service.links_path),
    }
    assert after == before


def test_posting_run_post_commit_requires_confirmation_header(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_run(client)
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-2026-001/post/commit",
        json={"actor": "controller@example.com"},
        headers=role_headers("Controller"),
    )
    assert response.status_code == 409


def test_posting_run_post_commit_creates_posted_journal_links_and_audit(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(client)
    post_run(client)
    journals = read_erp_csv(service.journal_entries_path)
    journal_lines = read_erp_csv(service.journal_lines_path)
    links = read_erp_csv(service.links_path)
    runs = read_erp_csv(service.runs_path)
    operations = read_workflow_operations(subledger_services["operations_path"])
    assert journals[0]["status"] == "Posted"
    assert journals[0]["source"] == "Subledger Posting"
    assert journals[0]["total_debit"] == journals[0]["total_credit"] == "100.00"
    assert len(journal_lines) == 2
    assert links[0]["source_document_id"] == "APINV-1"
    assert runs[0]["status"] == "Posted"
    assert operations[-1]["permission_checked"] == "gl.post"


def test_inventory_posting_commit_creates_journal_and_gl_link(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(
        client,
        create_payload("Inventory Transaction", "INVTXN-REC", posting_run_number="SLP-INV-POST"),
    )
    post_run(client, "SLP-slp-inv-post")
    journals = read_erp_csv(service.journal_entries_path)
    links = read_erp_csv(service.links_path)
    assert journals[0]["status"] == "Posted"
    assert journals[0]["total_debit"] == journals[0]["total_credit"] == "100.00"
    assert links[0]["source_document_type"] == "Inventory Transaction"
    assert links[0]["source_document_id"] == "INVTXN-REC"
    assert links[0]["journal_id"] == journals[0]["journal_id"]


def test_inventory_no_impact_transfer_commit_writes_link_without_journal(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(
        client,
        create_payload("Inventory Transaction", "INVTXN-TRN", posting_run_number="SLP-INV-TRN-POST"),
    )
    post_run(client, "SLP-slp-inv-trn-post")
    journals = read_erp_csv(service.journal_entries_path)
    links = read_erp_csv(service.links_path)
    lines = read_erp_csv(service.run_lines_path)
    assert journals == []
    assert links[0]["source_document_id"] == "INVTXN-TRN"
    assert links[0]["journal_id"] == ""
    assert lines[0]["posting_status"] == "Skipped"


def test_fixed_asset_disposal_posting_commit_creates_journal_and_gl_link(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(
        client,
        create_payload("Fixed Asset Disposal", "FAD-1", posting_run_number="SLP-FAD-POST"),
    )
    post_run(client, "SLP-slp-fad-post")
    journals = read_erp_csv(service.journal_entries_path)
    journal_lines = read_erp_csv(service.journal_lines_path)
    links = read_erp_csv(service.links_path)
    assert journals[0]["status"] == "Posted"
    assert journals[0]["total_debit"] == journals[0]["total_credit"] == "1300.00"
    assert len(journal_lines) == 5
    assert links[0]["source_document_type"] == "Fixed Asset Disposal"
    assert links[0]["source_document_id"] == "FAD-1"


def test_posting_commit_is_blocked_when_hard_error_exceptions_exist(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    data_root: Path = subledger_services["data_root"]
    write_erp_csv(data_root / "ap_invoice_lines.csv", [ap_invoice_line(gl_account_code="9999")], AP_INVOICE_LINE_FIELDS)
    commit_run(client)
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-2026-001/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["validation"]["errors"][0]["code"] == "invalid_status"


def test_posting_commit_is_blocked_when_inventory_hard_exceptions_exist(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    data_root: Path = subledger_services["data_root"]
    write_erp_csv(data_root / "items.csv", [inventory_item(inventory_asset_account_code="9999")], ITEM_FIELDS)
    commit_run(
        client,
        create_payload("Inventory Transaction", "INVTXN-REC", posting_run_number="SLP-INV-ERR"),
    )
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-inv-err/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 422


def test_duplicate_posting_of_same_source_document_is_rejected(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_run(client)
    post_run(client)
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=create_payload(posting_run_number="SLP-2026-002"),
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 422
    codes = {item["code"] for item in response.json()["detail"]["validation"]["errors"]}
    assert "already_posted" in codes


def test_duplicate_posting_of_inventory_and_disposal_sources_is_rejected(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_run(
        client,
        create_payload("Inventory Transaction", "INVTXN-REC", posting_run_number="SLP-INV-DUP-1"),
    )
    post_run(client, "SLP-slp-inv-dup-1")
    inventory_duplicate = client.post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=create_payload("Inventory Transaction", "INVTXN-REC", posting_run_number="SLP-INV-DUP-2"),
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert inventory_duplicate.status_code == 422
    assert "already_posted" in {item["code"] for item in inventory_duplicate.json()["detail"]["validation"]["errors"]}

    commit_run(
        client,
        create_payload("Fixed Asset Disposal", "FAD-1", posting_run_number="SLP-FAD-DUP-1"),
    )
    post_run(client, "SLP-slp-fad-dup-1")
    disposal_duplicate = client.post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=create_payload("Fixed Asset Disposal", "FAD-1", posting_run_number="SLP-FAD-DUP-2"),
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert disposal_duplicate.status_code == 422
    assert "already_posted" in {item["code"] for item in disposal_duplicate.json()["detail"]["validation"]["errors"]}


def test_closed_fiscal_period_rejects_posting_run_post_commit(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    service: SubledgerPostingService = subledger_services["service"]
    commit_run(client)
    periods = read_erp_csv(subledger_services["periods_service"].periods_path)
    periods[0]["status"] = "Closed"
    write_erp_csv(subledger_services["periods_service"].periods_path, periods, FISCAL_PERIOD_FIELDS)
    response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-2026-001/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert response.status_code == 422
    assert read_erp_csv(service.journal_entries_path) == []


def test_gl_reports_and_financial_statements_include_source_linked_posted_journals(
    subledger_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    commit_run(client)
    post_run(client)
    trial_balance = client.get("/api/erp/reports/trial-balance?fiscal_year=2026&period_id=PER-2026-01").json()
    gl_detail = client.get("/api/erp/reports/gl-detail?source=Subledger%20Posting").json()
    income_statement = client.get("/api/erp/reports/income-statement?fiscal_year=2026&period_id=PER-2026-01").json()
    assert trial_balance["is_balanced"] is True
    assert any(row["account_code"] == "5000" and row["debit_total"] == "100.00" for row in trial_balance["rows"])
    assert gl_detail["row_count"] == 2
    assert any("Subledger Posting" in row["source"] for row in gl_detail["rows"])
    assert income_statement["total_expense"] == "100.00"


def test_reports_include_inventory_and_disposal_source_linked_journals(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_run(
        client,
        create_payload("Inventory Transaction", "INVTXN-ISS", posting_run_number="SLP-INV-REPORT"),
    )
    post_run(client, "SLP-slp-inv-report")
    commit_run(
        client,
        create_payload("Fixed Asset Disposal", "FAD-1", posting_run_number="SLP-FAD-REPORT"),
    )
    post_run(client, "SLP-slp-fad-report")
    trial_balance = client.get("/api/erp/reports/trial-balance?fiscal_year=2026&period_id=PER-2026-01").json()
    gl_detail = client.get("/api/erp/reports/gl-detail?source=Subledger%20Posting").json()
    income_statement = client.get("/api/erp/reports/income-statement?fiscal_year=2026&period_id=PER-2026-01").json()
    assert trial_balance["is_balanced"] is True
    assert any(row["account_code"] == "5100" and row["debit_total"] == "80.00" for row in trial_balance["rows"])
    assert any(row["account_code"] == "4300" and row["credit_total"] == "80.00" for row in trial_balance["rows"])
    assert gl_detail["row_count"] == 7
    assert any(row["account_code"] == "1600" and row["credit"] == "1200.00" for row in gl_detail["rows"])
    assert income_statement["total_expense"] == "80.00"


def test_financial_close_readiness_surfaces_subledger_posting_items(subledger_services: dict[str, Any]) -> None:
    response = TestClient(app).post(
        "/api/erp/financial-close/readiness/preview",
        json={"close_run_number": "FC-2026-01", "fiscal_year": "2026", "period_id": "PER-2026-01"},
    )
    assert response.status_code == 200
    checks = {row["check_code"]: row for row in response.json()["preview"]["check_results"]}
    assert checks["GL_SUBLEDGER_UNPOSTED_DOCUMENTS"]["severity"] == "Warning"
    assert "Inventory Transaction" in checks["GL_SUBLEDGER_UNPOSTED_DOCUMENTS"]["details_summary"]
    assert "Fixed Asset Disposal" in checks["GL_SUBLEDGER_UNPOSTED_DOCUMENTS"]["details_summary"]


def test_auditor_can_read_but_cannot_commit_and_controller_can_post(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    read_response = client.get("/api/erp/gl/subledger-posting/runs", headers=role_headers("Auditor"))
    assert read_response.status_code == 200
    denied = client.post(
        "/api/erp/gl/subledger-posting/runs/commit",
        json=create_payload(),
        headers={**role_headers("Auditor"), "X-Confirm-Generation": "true"},
    )
    assert denied.status_code == 403
    assert denied.json()["detail"]["permission"] == "gl.workflow.commit"
    commit_run(client, role="Controller")
    post_response = client.post(
        "/api/erp/gl/subledger-posting/runs/SLP-slp-2026-001/post/commit",
        json={"actor": "controller@example.com"},
        headers={**role_headers("Controller"), "X-Confirm-Generation": "true"},
    )
    assert post_response.status_code == 200


def test_analytics_taxonomy_includes_general_ledger_subledger_posting() -> None:
    response = TestClient(app).get("/api/erp/analytics/event-taxonomy")
    assert response.status_code == 200
    entries = response.json()["entries"]
    assert any(
        entry["domain"] == "General Ledger"
        and entry["workflow"] == "Subledger Posting"
        and entry["record_type"] == "subledger_posting_run"
        for entry in entries
    )


def test_analytics_lineage_includes_new_subledger_source_links(subledger_services: dict[str, Any]) -> None:
    client = TestClient(app)
    commit_run(
        client,
        create_payload("Inventory Transaction", "INVTXN-REC", posting_run_number="SLP-INV-LINEAGE"),
    )
    post_run(client, "SLP-slp-inv-lineage")
    link = read_erp_csv(subledger_services["service"].links_path)[0]
    response = client.get(
        f"/api/erp/analytics/record-lineage?record_type=subledger_gl_link&record_id={link['subledger_gl_link_id']}"
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["record"]["source_document_type"] == "Inventory Transaction"
    assert payload["record"]["source_document_id"] == "INVTXN-REC"
