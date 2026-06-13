from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_ar_invoices import AR_INVOICE_FIELDS, ARInvoicesService
from app.backend.erp_ar_reports import ARReportsService
from app.backend.erp_cash_receipts import (
    CASH_RECEIPT_APPLICATION_FIELDS,
    CASH_RECEIPT_FIELDS,
    CashReceiptsService,
)
from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_customers import CUSTOMER_FIELDS, CustomerManagementService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_workflow import read_workflow_operations, write_erp_csv
from app.backend.main import app


@pytest.fixture
def ar_report_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    workflow_operations_path = tmp_path / "metadata" / "workflow_operations.json"
    data_root = tmp_path / "data" / "erp"
    customers_path = data_root / "customers.csv"
    invoices_path = data_root / "ar_invoices.csv"
    invoice_lines_path = data_root / "ar_invoice_lines.csv"
    invoice_distributions_path = data_root / "ar_invoice_distributions.csv"
    receipts_path = data_root / "cash_receipts.csv"
    applications_path = data_root / "cash_receipt_applications.csv"
    accounts_service = ChartOfAccountsService(
        accounts_path=data_root / "chart_of_accounts.csv",
        workflow_operations_path=workflow_operations_path,
    )
    fiscal_periods_service = FiscalPeriodsService(
        periods_path=data_root / "fiscal_periods.csv",
        workflow_operations_path=workflow_operations_path,
    )
    customer_management_service = CustomerManagementService(
        customers_path=customers_path,
        workflow_operations_path=workflow_operations_path,
    )
    ar_invoices_service = ARInvoicesService(
        invoices_path=invoices_path,
        lines_path=invoice_lines_path,
        distributions_path=invoice_distributions_path,
        customer_management_service=customer_management_service,
        accounts_service=accounts_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    cash_receipts_service = CashReceiptsService(
        receipts_path=receipts_path,
        applications_path=applications_path,
        customer_management_service=customer_management_service,
        ar_invoices_service=ar_invoices_service,
        fiscal_periods_service=fiscal_periods_service,
        workflow_operations_path=workflow_operations_path,
    )
    ar_reports_service = ARReportsService(
        customers_path=customers_path,
        invoices_path=invoices_path,
        cash_receipts_path=receipts_path,
        customer_management_service=customer_management_service,
        ar_invoices_service=ar_invoices_service,
        cash_receipts_service=cash_receipts_service,
    )
    monkeypatch.setattr(backend_main, "customer_management_service", customer_management_service)
    monkeypatch.setattr(backend_main, "ar_invoices_service", ar_invoices_service)
    monkeypatch.setattr(backend_main, "cash_receipts_service", cash_receipts_service)
    monkeypatch.setattr(backend_main, "ar_reports_service", ar_reports_service)
    yield {
        "customers_path": customers_path,
        "invoices_path": invoices_path,
        "invoice_lines_path": invoice_lines_path,
        "invoice_distributions_path": invoice_distributions_path,
        "receipts_path": receipts_path,
        "applications_path": applications_path,
        "operations_path": workflow_operations_path,
    }


def customer_record(
    customer_number: str,
    *,
    status: str = "Active",
    currency: str = "USD",
    credit_limit: str = "5000.00",
) -> dict[str, str]:
    customer_id = f"CUST-{customer_number}"
    record = {field: "" for field in CUSTOMER_FIELDS}
    record.update(
        {
            "customer_id": customer_id,
            "customer_number": customer_number,
            "customer_name": f"{customer_number} Customer",
            "customer_type": "Commercial",
            "payment_terms": "Net 30",
            "default_currency": currency,
            "credit_limit": credit_limit,
            "status": status,
            "billing_country": "US",
            "shipping_country": "US",
        }
    )
    return record


def invoice_record(
    invoice_number: str,
    customer: dict[str, str],
    *,
    status: str = "Posted",
    payment_status: str = "Unpaid",
    total_amount: str = "100.00",
    open_amount: str = "100.00",
    currency: str = "USD",
    invoice_date: str = "2026-05-01",
    due_date: str = "2026-06-01",
) -> dict[str, str]:
    record = {field: "" for field in AR_INVOICE_FIELDS}
    record.update(
        {
            "ar_invoice_id": f"ARINV-{invoice_number}",
            "invoice_number": invoice_number,
            "customer_id": customer["customer_id"],
            "customer_number": customer["customer_number"],
            "invoice_date": invoice_date,
            "due_date": due_date,
            "posting_date": invoice_date,
            "period_id": "FP-2026-5",
            "payment_terms": "Net 30",
            "currency": currency,
            "subtotal_amount": total_amount,
            "total_amount": total_amount,
            "open_amount": open_amount,
            "status": status,
            "approval_status": status,
            "payment_status": payment_status,
        }
    )
    return record


def receipt_record(
    receipt_number: str,
    customer: dict[str, str],
    *,
    status: str = "Posted",
    currency: str = "USD",
    receipt_amount: str = "100.00",
    applied_amount: str = "0.00",
    unapplied_amount: str = "0.00",
    receipt_date: str = "2026-06-10",
) -> dict[str, str]:
    record = {field: "" for field in CASH_RECEIPT_FIELDS}
    record.update(
        {
            "cash_receipt_id": f"CR-{receipt_number}",
            "receipt_number": receipt_number,
            "customer_id": customer["customer_id"],
            "customer_number": customer["customer_number"],
            "receipt_date": receipt_date,
            "posting_date": receipt_date,
            "period_id": "FP-2026-6",
            "payment_method": "ACH",
            "payment_reference": f"ACH-{receipt_number}",
            "currency": currency,
            "receipt_amount": receipt_amount,
            "applied_amount": applied_amount,
            "unapplied_amount": unapplied_amount,
            "status": status,
        }
    )
    return record


def application_record(
    receipt: dict[str, str],
    invoice: dict[str, str],
    *,
    before: str = "100.00",
    after: str = "0.00",
    amount: str = "100.00",
) -> dict[str, str]:
    record = {field: "" for field in CASH_RECEIPT_APPLICATION_FIELDS}
    record.update(
        {
            "cash_receipt_application_id": f"{receipt['cash_receipt_id']}-A001",
            "cash_receipt_id": receipt["cash_receipt_id"],
            "line_number": "1",
            "ar_invoice_id": invoice["ar_invoice_id"],
            "invoice_number": invoice["invoice_number"],
            "customer_id": invoice["customer_id"],
            "invoice_total_amount": invoice["total_amount"],
            "invoice_open_amount_before": before,
            "application_amount": amount,
            "discount_taken": "0.00",
            "writeoff_amount": "0.00",
            "invoice_open_amount_after": after,
            "invoice_payment_status_before": "Unpaid",
            "invoice_payment_status_after": invoice["payment_status"],
        }
    )
    return record


def write_customers(path: Path, rows: list[dict[str, str]]) -> None:
    write_erp_csv(path, rows, CUSTOMER_FIELDS)


def write_invoices(path: Path, rows: list[dict[str, str]]) -> None:
    write_erp_csv(path, rows, AR_INVOICE_FIELDS)


def write_receipts(path: Path, rows: list[dict[str, str]]) -> None:
    write_erp_csv(path, rows, CASH_RECEIPT_FIELDS)


def write_applications(path: Path, rows: list[dict[str, str]]) -> None:
    write_erp_csv(path, rows, CASH_RECEIPT_APPLICATION_FIELDS)


def get_ar_aging(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"/api/erp/reports/ar-aging{query}")
    assert response.status_code == 200
    return response.json()


def get_customer_balances(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"/api/erp/reports/customer-balances{query}")
    assert response.status_code == 200
    return response.json()


def test_ar_aging_endpoint_returns_empty_report_without_mutation(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    report = get_ar_aging(client)

    assert report["report"] == "AR Aging"
    assert report["rows"] == []
    assert report["total_open_amount"] == "0.00"
    assert report["totals_by_currency"] == []
    assert not ar_report_services["customers_path"].exists()
    assert not ar_report_services["invoices_path"].exists()
    assert not ar_report_services["receipts_path"].exists()


def test_customer_balance_endpoint_returns_empty_report_without_mutation(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)

    report = get_customer_balances(client)

    assert report["report"] == "Customer Balances"
    assert report["rows"] == []
    assert report["total_open_amount"] == "0.00"
    assert not ar_report_services["customers_path"].exists()
    assert not ar_report_services["invoices_path"].exists()
    assert not ar_report_services["receipts_path"].exists()


@pytest.mark.parametrize("status", ["Draft", "Pending Approval", "Approved", "Rejected", "Voided"])
def test_ar_aging_excludes_non_posted_ar_invoice_statuses(
    ar_report_services: dict[str, Any],
    status: str,
) -> None:
    client = TestClient(app)
    customer = customer_record("C-STATUS")
    write_customers(ar_report_services["customers_path"], [customer])
    write_invoices(ar_report_services["invoices_path"], [invoice_record(f"AR-{status}", customer, status=status)])

    report = get_ar_aging(client)

    assert report["rows"] == []
    assert report["invoice_count"] == 0


def test_ar_aging_includes_posted_unpaid_ar_invoices(ar_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    customer = customer_record("C-OPEN")
    invoice = invoice_record("AR-OPEN", customer, due_date="2026-06-01")
    write_customers(ar_report_services["customers_path"], [customer])
    write_invoices(ar_report_services["invoices_path"], [invoice])

    report = get_ar_aging(client, "?as_of_date=2026-06-13")

    assert report["row_count"] == 1
    assert report["rows"][0]["invoice_number"] == "AR-OPEN"
    assert report["rows"][0]["open_amount"] == "100.00"
    assert report["rows"][0]["payment_status"] == "Unpaid"
    assert report["invoice_count"] == 1
    assert report["customer_count"] == 1


def test_paid_zero_open_invoices_are_excluded_by_default_and_included_when_requested(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    customer = customer_record("C-PAID")
    invoice = invoice_record("AR-PAID", customer, payment_status="Paid", open_amount="0.00")
    write_customers(ar_report_services["customers_path"], [customer])
    write_invoices(ar_report_services["invoices_path"], [invoice])

    default_report = get_ar_aging(client, "?as_of_date=2026-06-13")
    zero_report = get_ar_aging(client, "?as_of_date=2026-06-13&include_zero_balance=true")

    assert default_report["rows"] == []
    assert zero_report["row_count"] == 1
    assert zero_report["rows"][0]["payment_status"] == "Paid"
    assert zero_report["rows"][0]["open_amount"] == "0.00"


def test_cash_receipt_effects_are_reflected_through_invoice_open_amount(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    customer = customer_record("C-PARTIAL")
    invoice = invoice_record(
        "AR-PARTIAL",
        customer,
        payment_status="Partially Paid",
        total_amount="100.00",
        open_amount="60.00",
    )
    receipt = receipt_record("CR-PARTIAL", customer, applied_amount="40.00", receipt_date="2026-06-11")
    write_customers(ar_report_services["customers_path"], [customer])
    write_invoices(ar_report_services["invoices_path"], [invoice])
    write_receipts(ar_report_services["receipts_path"], [receipt])
    write_applications(
        ar_report_services["applications_path"],
        [application_record(receipt, invoice, before="100.00", after="60.00", amount="40.00")],
    )

    report = get_ar_aging(client, "?as_of_date=2026-06-13")

    row = report["rows"][0]
    assert row["open_amount"] == "60.00"
    assert row["payment_status"] == "Partially Paid"
    assert row["last_receipt_date"] == "2026-06-11"
    assert report["total_open_amount"] == "60.00"


def test_full_cash_receipt_payment_can_be_included_as_paid_zero_open(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    customer = customer_record("C-FULL")
    invoice = invoice_record("AR-FULL", customer, payment_status="Paid", open_amount="0.00")
    receipt = receipt_record("CR-FULL", customer, applied_amount="100.00")
    write_customers(ar_report_services["customers_path"], [customer])
    write_invoices(ar_report_services["invoices_path"], [invoice])
    write_receipts(ar_report_services["receipts_path"], [receipt])
    write_applications(ar_report_services["applications_path"], [application_record(receipt, invoice)])

    report = get_ar_aging(client, "?as_of_date=2026-06-13&include_zero_balance=true")

    assert report["row_count"] == 1
    assert report["rows"][0]["payment_status"] == "Paid"
    assert report["rows"][0]["open_amount"] == "0.00"


def test_voided_cash_receipts_do_not_reduce_ar_balances(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    customer = customer_record("C-VOID")
    invoice = invoice_record("AR-VOID-RESTORED", customer, open_amount="100.00")
    receipt = receipt_record("CR-VOIDED", customer, status="Voided", applied_amount="100.00")
    write_customers(ar_report_services["customers_path"], [customer])
    write_invoices(ar_report_services["invoices_path"], [invoice])
    write_receipts(ar_report_services["receipts_path"], [receipt])
    write_applications(ar_report_services["applications_path"], [application_record(receipt, invoice)])

    report = get_ar_aging(client, "?as_of_date=2026-06-13")

    assert report["row_count"] == 1
    assert report["rows"][0]["open_amount"] == "100.00"
    assert report["rows"][0]["last_receipt_date"] == ""
    assert report["total_open_amount"] == "100.00"


def test_days_past_due_aging_buckets_and_totals_calculate_correctly(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    customer = customer_record("C-BUCKETS")
    invoices = [
        invoice_record("AR-CURRENT", customer, open_amount="10.00", due_date="2026-06-20"),
        invoice_record("AR-1-30", customer, open_amount="20.00", due_date="2026-06-01"),
        invoice_record("AR-31-60", customer, open_amount="30.00", due_date="2026-05-01"),
        invoice_record("AR-61-90", customer, open_amount="40.00", due_date="2026-03-20"),
        invoice_record("AR-OVER-90", customer, open_amount="50.00", due_date="2026-02-01"),
    ]
    write_customers(ar_report_services["customers_path"], [customer])
    write_invoices(ar_report_services["invoices_path"], invoices)

    report = get_ar_aging(client, "?as_of_date=2026-06-13")
    rows_by_number = {row["invoice_number"]: row for row in report["rows"]}

    assert rows_by_number["AR-CURRENT"]["days_past_due"] == 0
    assert rows_by_number["AR-CURRENT"]["aging_bucket"] == "Current"
    assert rows_by_number["AR-1-30"]["days_past_due"] == 12
    assert rows_by_number["AR-1-30"]["aging_bucket"] == "1-30"
    assert rows_by_number["AR-31-60"]["aging_bucket"] == "31-60"
    assert rows_by_number["AR-61-90"]["aging_bucket"] == "61-90"
    assert rows_by_number["AR-OVER-90"]["aging_bucket"] == "Over 90"
    assert report["current_amount"] == "10.00"
    assert report["bucket_1_30_amount"] == "20.00"
    assert report["bucket_31_60_amount"] == "30.00"
    assert report["bucket_61_90_amount"] == "40.00"
    assert report["bucket_over_90_amount"] == "50.00"
    assert report["total_open_amount"] == "150.00"


def test_ar_aging_customer_status_currency_bucket_and_as_of_filters_work(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    active_customer = customer_record("C-FILTER-A", status="Active", currency="USD")
    hold_customer = customer_record("C-FILTER-H", status="Credit Hold", currency="EUR")
    invoices = [
        invoice_record(
            "AR-A",
            active_customer,
            open_amount="25.00",
            currency="USD",
            invoice_date="2026-05-01",
            due_date="2026-06-01",
        ),
        invoice_record(
            "AR-H",
            hold_customer,
            open_amount="75.00",
            currency="EUR",
            invoice_date="2026-05-01",
            due_date="2026-02-01",
        ),
        invoice_record(
            "AR-FUTURE",
            active_customer,
            open_amount="10.00",
            currency="USD",
            invoice_date="2026-07-01",
            due_date="2026-07-31",
        ),
    ]
    write_customers(ar_report_services["customers_path"], [active_customer, hold_customer])
    write_invoices(ar_report_services["invoices_path"], invoices)

    customer_report = get_ar_aging(client, "?as_of_date=2026-06-13&customer_number=C-FILTER-A")
    status_report = get_ar_aging(client, "?as_of_date=2026-06-13&customer_status=Credit%20Hold")
    currency_report = get_ar_aging(client, "?as_of_date=2026-06-13&currency=EUR")
    bucket_report = get_ar_aging(client, "?as_of_date=2026-06-13&aging_bucket=Over%2090")

    assert [row["invoice_number"] for row in customer_report["rows"]] == ["AR-A"]
    assert [row["invoice_number"] for row in status_report["rows"]] == ["AR-H"]
    assert [row["invoice_number"] for row in currency_report["rows"]] == ["AR-H"]
    assert [row["invoice_number"] for row in bucket_report["rows"]] == ["AR-H"]
    assert status_report["rows"][0]["credit_hold"] is True
    assert status_report["rows"][0]["invoice_eligible"] is False
    assert customer_report["filters_applied"]["customer_number"] == "C-FILTER-A"


def test_customer_balance_report_aggregates_open_balances_by_customer(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    customer = customer_record("C-BAL")
    invoices = [
        invoice_record("AR-BAL-1", customer, open_amount="40.00", due_date="2026-06-20"),
        invoice_record("AR-BAL-2", customer, open_amount="60.00", due_date="2026-05-01"),
    ]
    write_customers(ar_report_services["customers_path"], [customer])
    write_invoices(ar_report_services["invoices_path"], invoices)

    report = get_customer_balances(client, "?as_of_date=2026-06-13")

    row = report["rows"][0]
    assert row["customer_number"] == "C-BAL"
    assert row["open_invoice_count"] == 2
    assert row["total_invoice_amount"] == "200.00"
    assert row["total_open_amount"] == "100.00"
    assert row["current_amount"] == "40.00"
    assert row["past_due_amount"] == "60.00"
    assert row["oldest_due_date"] == "2026-05-01"
    assert row["max_days_past_due"] == 43
    assert report["customer_count"] == 1
    assert report["open_invoice_count"] == 2
    assert report["total_open_amount"] == "100.00"


def test_customer_balance_includes_unapplied_cash_and_net_balance_when_requested(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    customer = customer_record("C-UNAPPLIED")
    invoice = invoice_record("AR-UNAPPLIED", customer, open_amount="100.00")
    receipt = receipt_record("CR-UNAPPLIED", customer, receipt_amount="40.00", unapplied_amount="40.00")
    write_customers(ar_report_services["customers_path"], [customer])
    write_invoices(ar_report_services["invoices_path"], [invoice])
    write_receipts(ar_report_services["receipts_path"], [receipt])

    default_report = get_customer_balances(client, "?as_of_date=2026-06-13")
    report = get_customer_balances(client, "?as_of_date=2026-06-13&include_unapplied_cash=true")

    assert default_report["rows"][0]["unapplied_cash_amount"] == "0.00"
    assert default_report["rows"][0]["net_balance"] == "100.00"
    assert report["rows"][0]["unapplied_cash_amount"] == "40.00"
    assert report["rows"][0]["net_balance"] == "60.00"
    assert report["total_unapplied_cash_amount"] == "40.00"
    assert report["total_net_balance"] == "60.00"


def test_customer_balance_filters_work(ar_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    usd_customer = customer_record("C-BAL-USD", status="Active", currency="USD")
    eur_customer = customer_record("C-BAL-EUR", status="Credit Hold", currency="EUR")
    invoices = [
        invoice_record(
            "AR-BAL-USD",
            usd_customer,
            open_amount="25.00",
            currency="USD",
            invoice_date="2026-05-01",
        ),
        invoice_record(
            "AR-BAL-EUR",
            eur_customer,
            open_amount="75.00",
            currency="EUR",
            invoice_date="2026-05-01",
        ),
        invoice_record(
            "AR-BAL-FUTURE",
            usd_customer,
            open_amount="50.00",
            currency="USD",
            invoice_date="2026-07-01",
        ),
    ]
    write_customers(ar_report_services["customers_path"], [usd_customer, eur_customer])
    write_invoices(ar_report_services["invoices_path"], invoices)

    customer_report = get_customer_balances(client, f"?customer_id={usd_customer['customer_id']}")
    status_report = get_customer_balances(client, "?customer_status=Credit%20Hold")
    currency_report = get_customer_balances(client, "?currency=EUR")
    as_of_report = get_customer_balances(client, "?as_of_date=2026-06-13&currency=USD")

    assert [row["customer_number"] for row in customer_report["rows"]] == ["C-BAL-USD"]
    assert [row["customer_number"] for row in status_report["rows"]] == ["C-BAL-EUR"]
    assert [row["customer_number"] for row in currency_report["rows"]] == ["C-BAL-EUR"]
    assert as_of_report["total_open_amount"] == "25.00"
    assert as_of_report["filters_applied"] == {"as_of_date": "2026-06-13", "currency": "USD"}


def test_reports_group_totals_by_currency_without_mixing(
    ar_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    usd_customer = customer_record("C-MULTI-USD", currency="USD")
    eur_customer = customer_record("C-MULTI-EUR", currency="EUR")
    write_customers(ar_report_services["customers_path"], [usd_customer, eur_customer])
    write_invoices(
        ar_report_services["invoices_path"],
        [
            invoice_record("AR-MULTI-USD", usd_customer, open_amount="10.00", currency="USD"),
            invoice_record("AR-MULTI-EUR", eur_customer, open_amount="20.00", currency="EUR"),
        ],
    )

    aging = get_ar_aging(client, "?as_of_date=2026-06-13")
    balances = get_customer_balances(client, "?as_of_date=2026-06-13")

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


def test_report_gets_do_not_mutate_csv_or_append_audit(ar_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    customer = customer_record("C-READONLY")
    invoice = invoice_record("AR-READONLY", customer)
    receipt = receipt_record("CR-READONLY", customer, unapplied_amount="10.00")
    write_customers(ar_report_services["customers_path"], [customer])
    write_invoices(ar_report_services["invoices_path"], [invoice])
    write_receipts(ar_report_services["receipts_path"], [receipt])
    read_workflow_operations(ar_report_services["operations_path"])
    paths = [
        ar_report_services["customers_path"],
        ar_report_services["invoices_path"],
        ar_report_services["receipts_path"],
    ]
    before_files = {path: path.read_text(encoding="utf-8") for path in paths}
    before_operations = read_workflow_operations(ar_report_services["operations_path"])

    aging = get_ar_aging(client, "?as_of_date=2026-06-13")
    balances = get_customer_balances(client, "?as_of_date=2026-06-13&include_unapplied_cash=true")

    after_files = {path: path.read_text(encoding="utf-8") for path in paths}
    after_operations = read_workflow_operations(ar_report_services["operations_path"])
    assert aging["row_count"] == 1
    assert balances["row_count"] == 1
    assert after_files == before_files
    assert after_operations == before_operations
