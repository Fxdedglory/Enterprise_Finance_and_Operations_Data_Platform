from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_ap_invoices import AP_INVOICE_FIELDS, APInvoicesService
from app.backend.erp_ap_reports import APReportFilters, APReportsService
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_payment_runs import (
    PAYMENT_RUN_FIELDS,
    PAYMENT_RUN_LINE_FIELDS,
    PaymentRunsService,
)
from app.backend.erp_purchase_orders import PurchaseOrdersService
from app.backend.erp_purchase_requisitions import PurchaseRequisitionsService
from app.backend.erp_receiving import ReceivingService
from app.backend.erp_vendors import VENDOR_FIELDS, VendorManagementService
from app.backend.erp_workflow import read_workflow_operations, write_erp_csv
from app.backend.main import app


@pytest.fixture
def ap_report_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    data_root = tmp_path / "data" / "erp"
    vendors_path = data_root / "vendors.csv"
    invoices_path = data_root / "ap_invoices.csv"
    invoice_lines_path = data_root / "ap_invoice_lines.csv"
    invoice_matches_path = data_root / "ap_invoice_matches.csv"
    payment_runs_path = data_root / "payment_runs.csv"
    payment_run_lines_path = data_root / "payment_run_lines.csv"

    accounts_service = ChartOfAccountsService(
        accounts_path=data_root / "chart_of_accounts.csv",
        workflow_operations_path=workflow_operations_path,
    )
    fiscal_periods_service = FiscalPeriodsService(
        periods_path=data_root / "fiscal_periods.csv",
        workflow_operations_path=workflow_operations_path,
    )
    vendor_management_service = VendorManagementService(
        vendors_path=vendors_path,
        workflow_operations_path=workflow_operations_path,
    )
    purchase_requisitions_service = PurchaseRequisitionsService(
        requisitions_path=data_root / "requisitions.csv",
        lines_path=data_root / "requisition_lines.csv",
        accounts_service=accounts_service,
        vendor_management_service=vendor_management_service,
        workflow_operations_path=workflow_operations_path,
    )
    purchase_orders_service = PurchaseOrdersService(
        orders_path=data_root / "purchase_orders.csv",
        lines_path=data_root / "purchase_order_lines.csv",
        accounts_service=accounts_service,
        vendor_management_service=vendor_management_service,
        purchase_requisitions_service=purchase_requisitions_service,
        workflow_operations_path=workflow_operations_path,
    )
    receiving_service = ReceivingService(
        receipts_path=data_root / "receipts.csv",
        lines_path=data_root / "receipt_lines.csv",
        purchase_orders_service=purchase_orders_service,
        workflow_operations_path=workflow_operations_path,
    )
    ap_invoices_service = APInvoicesService(
        invoices_path=invoices_path,
        lines_path=invoice_lines_path,
        matches_path=invoice_matches_path,
        vendor_management_service=vendor_management_service,
        purchase_orders_service=purchase_orders_service,
        receiving_service=receiving_service,
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    payment_runs_service = PaymentRunsService(
        runs_path=payment_runs_path,
        lines_path=payment_run_lines_path,
        ap_invoices_service=ap_invoices_service,
        vendor_management_service=vendor_management_service,
        workflow_operations_path=workflow_operations_path,
    )
    ap_reports_service = APReportsService(
        vendors_path=vendors_path,
        invoices_path=invoices_path,
        invoice_lines_path=invoice_lines_path,
        invoice_matches_path=invoice_matches_path,
        payment_runs_path=payment_runs_path,
        payment_run_lines_path=payment_run_lines_path,
        vendor_management_service=vendor_management_service,
        ap_invoices_service=ap_invoices_service,
        payment_runs_service=payment_runs_service,
    )
    monkeypatch.setattr(backend_main, "vendor_management_service", vendor_management_service)
    monkeypatch.setattr(backend_main, "ap_invoices_service", ap_invoices_service)
    monkeypatch.setattr(backend_main, "payment_runs_service", payment_runs_service)
    monkeypatch.setattr(backend_main, "ap_reports_service", ap_reports_service)
    yield {
        "vendors_path": vendors_path,
        "invoices_path": invoices_path,
        "payment_runs_path": payment_runs_path,
        "payment_run_lines_path": payment_run_lines_path,
        "operations_path": workflow_operations_path,
        "reports": ap_reports_service,
        "payment_runs": payment_runs_service,
    }


def vendor_record(
    vendor_number: str,
    *,
    status: str = "Active",
    currency: str = "USD",
) -> dict[str, str]:
    vendor_id = f"VEND-{vendor_number}"
    record = {field: "" for field in VENDOR_FIELDS}
    record.update(
        {
            "vendor_id": vendor_id,
            "vendor_number": vendor_number,
            "vendor_name": f"{vendor_number} Supplier",
            "vendor_type": "Supplier",
            "tax_id": "12-3456789",
            "payment_terms": "Net 30",
            "default_currency": currency,
            "status": status,
            "country": "US",
        }
    )
    return record


def invoice_record(
    invoice_number: str,
    vendor: dict[str, str],
    *,
    status: str = "Posted",
    payment_status: str = "Not Scheduled",
    total_amount: str = "100.00",
    currency: str = "USD",
    invoice_date: str = "2026-05-01",
    due_date: str = "2026-06-01",
) -> dict[str, str]:
    record = {field: "" for field in AP_INVOICE_FIELDS}
    record.update(
        {
            "ap_invoice_id": f"APINV-{invoice_number}",
            "invoice_number": invoice_number,
            "vendor_id": vendor["vendor_id"],
            "vendor_invoice_number": f"SUP-{invoice_number}",
            "invoice_type": "Non-PO",
            "invoice_date": invoice_date,
            "due_date": due_date,
            "posting_date": invoice_date,
            "period_id": "FP-2026-5",
            "payment_terms": "Net 30",
            "currency": currency,
            "subtotal_amount": total_amount,
            "total_amount": total_amount,
            "status": status,
            "match_status": "Not Required",
            "approval_status": status,
            "payment_status": payment_status,
        }
    )
    return record


def payment_run_record(
    run_number: str,
    *,
    status: str,
    payment_date: str = "2026-06-10",
    amount: str = "100.00",
    currency: str = "USD",
    reference: str = "PAY-REF",
) -> dict[str, str]:
    record = {field: "" for field in PAYMENT_RUN_FIELDS}
    record.update(
        {
            "payment_run_id": f"PAYRUN-{run_number}",
            "payment_run_number": run_number,
            "payment_date": payment_date,
            "payment_method": "ACH",
            "currency": currency,
            "status": status,
            "total_invoice_count": "1",
            "total_payment_amount": amount,
            "payment_reference": reference,
        }
    )
    return record


def payment_run_line_record(
    run: dict[str, str],
    invoice: dict[str, str],
    *,
    amount: str = "100.00",
) -> dict[str, str]:
    record = {field: "" for field in PAYMENT_RUN_LINE_FIELDS}
    record.update(
        {
            "payment_run_line_id": f"{run['payment_run_id']}-L001",
            "payment_run_id": run["payment_run_id"],
            "line_number": "1",
            "ap_invoice_id": invoice["ap_invoice_id"],
            "invoice_number": invoice["invoice_number"],
            "vendor_id": invoice["vendor_id"],
            "vendor_invoice_number": invoice["vendor_invoice_number"],
            "due_date": invoice["due_date"],
            "invoice_total_amount": invoice["total_amount"],
            "payment_amount": amount,
            "discount_amount": "0.00",
            "net_payment_amount": amount,
            "payment_status_before": invoice["payment_status"],
            "payment_status_after": "Paid" if run["status"] == "Paid" else "Payment Scheduled",
        }
    )
    return record


def write_vendors(path: Path, rows: list[dict[str, str]]) -> None:
    write_erp_csv(path, rows, VENDOR_FIELDS)


def write_invoices(path: Path, rows: list[dict[str, str]]) -> None:
    write_erp_csv(path, rows, AP_INVOICE_FIELDS)


def write_payment_runs(path: Path, rows: list[dict[str, str]]) -> None:
    write_erp_csv(path, rows, PAYMENT_RUN_FIELDS)


def write_payment_run_lines(path: Path, rows: list[dict[str, str]]) -> None:
    write_erp_csv(path, rows, PAYMENT_RUN_LINE_FIELDS)


def get_ap_aging(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"/api/erp/reports/ap-aging{query}")
    assert response.status_code == 200
    return response.json()


def get_vendor_balances(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"/api/erp/reports/vendor-balances{query}")
    assert response.status_code == 200
    return response.json()


def test_ap_aging_endpoint_returns_empty_report_without_mutation(
    ap_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    report = get_ap_aging(client)

    assert report["report"] == "AP Aging"
    assert report["rows"] == []
    assert report["total_open_amount"] == "0.00"
    assert report["totals_by_currency"] == []
    assert not ap_report_services["vendors_path"].exists()
    assert not ap_report_services["invoices_path"].exists()
    assert not ap_report_services["payment_runs_path"].exists()
    assert not ap_report_services["payment_run_lines_path"].exists()


def test_vendor_balance_endpoint_returns_empty_report_without_mutation(
    ap_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    report = get_vendor_balances(client)

    assert report["report"] == "Vendor Balances"
    assert report["rows"] == []
    assert report["total_open_amount"] == "0.00"
    assert not ap_report_services["vendors_path"].exists()
    assert not ap_report_services["invoices_path"].exists()
    assert not ap_report_services["payment_runs_path"].exists()
    assert not ap_report_services["payment_run_lines_path"].exists()


@pytest.mark.parametrize(
    "status",
    ["Draft", "Pending Match", "Match Exception", "Pending Approval", "Approved", "Rejected", "Voided"],
)
def test_ap_aging_excludes_non_posted_ap_invoice_statuses(
    ap_report_services: dict[str, Any],
    status: str,
) -> None:
    client = TestClient(app)
    vendor = vendor_record("V-STATUS")
    write_vendors(ap_report_services["vendors_path"], [vendor])
    write_invoices(ap_report_services["invoices_path"], [invoice_record(f"AP-{status}", vendor, status=status)])

    report = get_ap_aging(client, "?as_of_date=2026-06-13")

    assert report["rows"] == []
    assert report["invoice_count"] == 0


def test_ap_aging_includes_posted_unpaid_ap_invoices(ap_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor = vendor_record("V-OPEN")
    invoice = invoice_record("AP-OPEN", vendor, due_date="2026-06-01")
    write_vendors(ap_report_services["vendors_path"], [vendor])
    write_invoices(ap_report_services["invoices_path"], [invoice])

    report = get_ap_aging(client, "?as_of_date=2026-06-13")

    assert report["row_count"] == 1
    assert report["rows"][0]["invoice_number"] == "AP-OPEN"
    assert report["rows"][0]["open_amount"] == "100.00"
    assert report["rows"][0]["payment_status"] == "Not Scheduled"
    assert report["invoice_count"] == 1
    assert report["vendor_count"] == 1


def test_paid_zero_open_invoices_are_excluded_by_default_and_included_when_requested(
    ap_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    vendor = vendor_record("V-PAID")
    invoice = invoice_record("AP-PAID", vendor, payment_status="Paid")
    run = payment_run_record("RUN-PAID", status="Paid")
    write_vendors(ap_report_services["vendors_path"], [vendor])
    write_invoices(ap_report_services["invoices_path"], [invoice])
    write_payment_runs(ap_report_services["payment_runs_path"], [run])
    write_payment_run_lines(ap_report_services["payment_run_lines_path"], [payment_run_line_record(run, invoice)])

    default_report = get_ap_aging(client, "?as_of_date=2026-06-13")
    zero_report = get_ap_aging(client, "?as_of_date=2026-06-13&include_zero_balance=true")

    assert default_report["rows"] == []
    assert zero_report["row_count"] == 1
    assert zero_report["rows"][0]["payment_status"] == "Paid"
    assert zero_report["rows"][0]["paid_amount"] == "100.00"
    assert zero_report["rows"][0]["open_amount"] == "0.00"


def test_payment_scheduled_invoices_remain_open_and_show_scheduled_amount(
    ap_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    vendor = vendor_record("V-SCHEDULED")
    invoice = invoice_record("AP-SCHEDULED", vendor, payment_status="Payment Scheduled")
    run = payment_run_record("RUN-SCHED", status="Scheduled", reference="")
    write_vendors(ap_report_services["vendors_path"], [vendor])
    write_invoices(ap_report_services["invoices_path"], [invoice])
    write_payment_runs(ap_report_services["payment_runs_path"], [run])
    write_payment_run_lines(ap_report_services["payment_run_lines_path"], [payment_run_line_record(run, invoice)])

    report = get_ap_aging(client, "?as_of_date=2026-06-13")

    row = report["rows"][0]
    assert row["open_amount"] == "100.00"
    assert row["scheduled_amount"] == "100.00"
    assert report["total_open_amount"] == "100.00"
    assert report["total_scheduled_amount"] == "100.00"


def test_paid_payment_runs_reduce_open_ap_balance(ap_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor = vendor_record("V-REDUCE")
    invoice = invoice_record("AP-REDUCE", vendor, payment_status="Not Scheduled")
    run = payment_run_record("RUN-REDUCE", status="Paid", amount="40.00")
    write_vendors(ap_report_services["vendors_path"], [vendor])
    write_invoices(ap_report_services["invoices_path"], [invoice])
    write_payment_runs(ap_report_services["payment_runs_path"], [run])
    write_payment_run_lines(
        ap_report_services["payment_run_lines_path"],
        [payment_run_line_record(run, invoice, amount="40.00")],
    )

    report = get_ap_aging(client, "?as_of_date=2026-06-13")

    row = report["rows"][0]
    assert row["paid_amount"] == "40.00"
    assert row["open_amount"] == "60.00"
    assert report["total_open_amount"] == "60.00"
    assert report["total_paid_amount"] == "40.00"


@pytest.mark.parametrize("run_status", ["Voided", "Canceled"])
def test_voided_or_canceled_payment_runs_do_not_reduce_ap_balances(
    ap_report_services: dict[str, Any],
    run_status: str,
) -> None:
    client = TestClient(app)
    vendor = vendor_record(f"V-{run_status.upper()}")
    invoice = invoice_record(f"AP-{run_status.upper()}", vendor)
    run = payment_run_record(f"RUN-{run_status.upper()}", status=run_status)
    write_vendors(ap_report_services["vendors_path"], [vendor])
    write_invoices(ap_report_services["invoices_path"], [invoice])
    write_payment_runs(ap_report_services["payment_runs_path"], [run])
    write_payment_run_lines(ap_report_services["payment_run_lines_path"], [payment_run_line_record(run, invoice)])

    report = get_ap_aging(client, "?as_of_date=2026-06-13")

    assert report["rows"][0]["open_amount"] == "100.00"
    assert report["rows"][0]["paid_amount"] == "0.00"
    assert report["total_open_amount"] == "100.00"


def test_days_past_due_aging_buckets_and_totals_calculate_correctly(
    ap_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    vendor = vendor_record("V-BUCKETS")
    invoices = [
        invoice_record("AP-CURRENT", vendor, total_amount="10.00", due_date="2026-06-20"),
        invoice_record("AP-1-30", vendor, total_amount="20.00", due_date="2026-06-01"),
        invoice_record("AP-31-60", vendor, total_amount="30.00", due_date="2026-05-01"),
        invoice_record("AP-61-90", vendor, total_amount="40.00", due_date="2026-03-20"),
        invoice_record("AP-OVER-90", vendor, total_amount="50.00", due_date="2026-02-01"),
    ]
    write_vendors(ap_report_services["vendors_path"], [vendor])
    write_invoices(ap_report_services["invoices_path"], invoices)

    report = get_ap_aging(client, "?as_of_date=2026-06-13")
    rows_by_number = {row["invoice_number"]: row for row in report["rows"]}

    assert rows_by_number["AP-CURRENT"]["days_past_due"] == 0
    assert rows_by_number["AP-CURRENT"]["aging_bucket"] == "Current"
    assert rows_by_number["AP-1-30"]["days_past_due"] == 12
    assert rows_by_number["AP-1-30"]["aging_bucket"] == "1-30"
    assert rows_by_number["AP-31-60"]["aging_bucket"] == "31-60"
    assert rows_by_number["AP-61-90"]["aging_bucket"] == "61-90"
    assert rows_by_number["AP-OVER-90"]["aging_bucket"] == "Over 90"
    assert report["current_amount"] == "10.00"
    assert report["bucket_1_30_amount"] == "20.00"
    assert report["bucket_31_60_amount"] == "30.00"
    assert report["bucket_61_90_amount"] == "40.00"
    assert report["bucket_over_90_amount"] == "50.00"
    assert report["total_open_amount"] == "150.00"


def test_vendor_balance_report_aggregates_open_balances_by_vendor(
    ap_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    vendor = vendor_record("V-BAL")
    scheduled_invoice = invoice_record("AP-BAL-SCHED", vendor, payment_status="Payment Scheduled", due_date="2026-06-20")
    past_due_invoice = invoice_record("AP-BAL-PAST", vendor, total_amount="60.00", due_date="2026-05-01")
    run = payment_run_record("RUN-BAL-SCHED", status="Scheduled")
    write_vendors(ap_report_services["vendors_path"], [vendor])
    write_invoices(ap_report_services["invoices_path"], [scheduled_invoice, past_due_invoice])
    write_payment_runs(ap_report_services["payment_runs_path"], [run])
    write_payment_run_lines(
        ap_report_services["payment_run_lines_path"],
        [payment_run_line_record(run, scheduled_invoice)],
    )

    report = get_vendor_balances(client, "?as_of_date=2026-06-13")

    row = report["rows"][0]
    assert row["vendor_number"] == "V-BAL"
    assert row["open_invoice_count"] == 2
    assert row["total_invoice_amount"] == "160.00"
    assert row["total_open_amount"] == "160.00"
    assert row["current_amount"] == "100.00"
    assert row["past_due_amount"] == "60.00"
    assert row["scheduled_payment_amount"] == "100.00"
    assert row["net_payable_balance"] == "160.00"
    assert row["oldest_due_date"] == "2026-05-01"
    assert row["max_days_past_due"] == 43
    assert row["payment_eligible"] is True
    assert report["vendor_count"] == 1
    assert report["open_invoice_count"] == 2
    assert report["total_net_payable_balance"] == "160.00"


def test_ap_report_filters_work(ap_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    active_vendor = vendor_record("V-FILTER-A", status="Active", currency="USD")
    hold_vendor = vendor_record("V-FILTER-H", status="On Hold", currency="EUR")
    invoices = [
        invoice_record("AP-FILTER-A", active_vendor, total_amount="25.00", currency="USD", due_date="2026-06-01"),
        invoice_record("AP-FILTER-H", hold_vendor, total_amount="75.00", currency="EUR", due_date="2026-02-01"),
        invoice_record(
            "AP-FILTER-FUTURE",
            active_vendor,
            total_amount="50.00",
            currency="USD",
            invoice_date="2026-07-01",
            due_date="2026-07-31",
        ),
    ]
    write_vendors(ap_report_services["vendors_path"], [active_vendor, hold_vendor])
    write_invoices(ap_report_services["invoices_path"], invoices)

    vendor_id_report = get_ap_aging(client, f"?as_of_date=2026-06-13&vendor_id={active_vendor['vendor_id']}")
    vendor_number_report = get_ap_aging(client, "?as_of_date=2026-06-13&vendor_number=V-FILTER-A")
    status_report = get_ap_aging(client, "?as_of_date=2026-06-13&vendor_status=On%20Hold")
    currency_report = get_ap_aging(client, "?as_of_date=2026-06-13&currency=EUR")
    bucket_report = get_ap_aging(client, "?as_of_date=2026-06-13&aging_bucket=Over%2090")
    payment_status_report = get_ap_aging(client, "?as_of_date=2026-06-13&payment_status=Not%20Scheduled")

    assert [row["invoice_number"] for row in vendor_id_report["rows"]] == ["AP-FILTER-A"]
    assert [row["invoice_number"] for row in vendor_number_report["rows"]] == ["AP-FILTER-A"]
    assert [row["invoice_number"] for row in status_report["rows"]] == ["AP-FILTER-H"]
    assert [row["invoice_number"] for row in currency_report["rows"]] == ["AP-FILTER-H"]
    assert [row["invoice_number"] for row in bucket_report["rows"]] == ["AP-FILTER-H"]
    assert [row["invoice_number"] for row in payment_status_report["rows"]] == ["AP-FILTER-H", "AP-FILTER-A"]
    assert status_report["rows"][0]["on_hold_or_blocked_vendor"] is True
    assert vendor_number_report["filters_applied"]["vendor_number"] == "V-FILTER-A"


def test_reports_group_totals_by_currency_without_mixing(
    ap_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    usd_vendor = vendor_record("V-MULTI-USD", currency="USD")
    eur_vendor = vendor_record("V-MULTI-EUR", currency="EUR")
    write_vendors(ap_report_services["vendors_path"], [usd_vendor, eur_vendor])
    write_invoices(
        ap_report_services["invoices_path"],
        [
            invoice_record("AP-MULTI-USD", usd_vendor, total_amount="10.00", currency="USD"),
            invoice_record("AP-MULTI-EUR", eur_vendor, total_amount="20.00", currency="EUR"),
        ],
    )

    aging = get_ap_aging(client, "?as_of_date=2026-06-13")
    balances = get_vendor_balances(client, "?as_of_date=2026-06-13")

    assert {total["currency"]: total["total_open_amount"] for total in aging["totals_by_currency"]} == {
        "EUR": "20.00",
        "USD": "10.00",
    }
    assert aging["total_open_amount"] == "0.00"
    assert {total["currency"]: total["total_open_amount"] for total in balances["totals_by_currency"]} == {
        "EUR": "20.00",
        "USD": "10.00",
    }
    assert balances["total_open_amount"] == "0.00"


def test_report_gets_do_not_mutate_csv_or_append_audit(ap_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    vendor = vendor_record("V-READONLY")
    invoice = invoice_record("AP-READONLY", vendor)
    run = payment_run_record("RUN-READONLY", status="Scheduled")
    write_vendors(ap_report_services["vendors_path"], [vendor])
    write_invoices(ap_report_services["invoices_path"], [invoice])
    write_payment_runs(ap_report_services["payment_runs_path"], [run])
    write_payment_run_lines(ap_report_services["payment_run_lines_path"], [payment_run_line_record(run, invoice)])
    read_workflow_operations(ap_report_services["operations_path"])
    paths = [
        ap_report_services["vendors_path"],
        ap_report_services["invoices_path"],
        ap_report_services["payment_runs_path"],
        ap_report_services["payment_run_lines_path"],
    ]
    before_files = {path: path.read_text(encoding="utf-8") for path in paths}
    before_operations = read_workflow_operations(ap_report_services["operations_path"])

    aging = get_ap_aging(client, "?as_of_date=2026-06-13")
    balances = get_vendor_balances(client, "?as_of_date=2026-06-13")

    after_files = {path: path.read_text(encoding="utf-8") for path in paths}
    after_operations = read_workflow_operations(ap_report_services["operations_path"])
    assert aging["row_count"] == 1
    assert balances["row_count"] == 1
    assert after_files == before_files
    assert after_operations == before_operations


def test_ap_reporting_helper_surfaces_return_expected_fields(ap_report_services: dict[str, Any]) -> None:
    vendor = vendor_record("V-HELP")
    invoice = invoice_record("AP-HELP", vendor, payment_status="Payment Scheduled")
    run = payment_run_record("RUN-HELP", status="Scheduled")
    write_vendors(ap_report_services["vendors_path"], [vendor])
    write_invoices(ap_report_services["invoices_path"], [invoice])
    write_payment_runs(ap_report_services["payment_runs_path"], [run])
    write_payment_run_lines(ap_report_services["payment_run_lines_path"], [payment_run_line_record(run, invoice)])
    filters = APReportFilters(as_of_date="2026-06-13")
    reports: APReportsService = ap_report_services["reports"]
    payment_runs: PaymentRunsService = ap_report_services["payment_runs"]

    balances = reports.open_ap_invoice_balances(filters)
    vendor_balance = reports.vendor_open_balance(vendor["vendor_number"], filters)
    aging_inputs = reports.ap_aging_inputs(filters)
    vendor_reporting = reports.vendor_balance_reporting(vendor["vendor_id"], filters)
    scheduled_obligations = payment_runs.scheduled_ap_obligations(vendor["vendor_id"])

    assert balances[0]["ap_invoice_id"] == invoice["ap_invoice_id"]
    assert balances[0]["open_amount"] == "100.00"
    assert balances[0]["scheduled_amount"] == "100.00"
    assert vendor_balance["open_balance"] == "100.00"
    assert vendor_balance["rows"][0]["vendor_number"] == "V-HELP"
    assert aging_inputs[0]["aging_bucket"] == "1-30"
    assert vendor_reporting["rows"][0]["net_payable_balance"] == "100.00"
    assert scheduled_obligations[0]["scheduled_amount"] == "100.00"
