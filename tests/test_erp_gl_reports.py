from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS
from app.backend.erp_gl_reports import GLReportsService
from app.backend.erp_journal_entries import JOURNAL_ENTRY_FIELDS, JOURNAL_ENTRY_LINE_FIELDS
from app.backend.erp_trial_balance import TrialBalanceService
from app.backend.erp_workflow import write_erp_csv
from app.backend.main import app


@pytest.fixture
def gl_report_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    data_root = tmp_path / "data" / "erp"
    paths = {
        "accounts": data_root / "chart_of_accounts.csv",
        "periods": data_root / "fiscal_periods.csv",
        "entries": data_root / "journal_entries.csv",
        "lines": data_root / "journal_entry_lines.csv",
    }
    gl_reports_service = GLReportsService(
        accounts_path=paths["accounts"],
        periods_path=paths["periods"],
        entries_path=paths["entries"],
        lines_path=paths["lines"],
    )
    trial_balance_service = TrialBalanceService(
        accounts_path=paths["accounts"],
        periods_path=paths["periods"],
        entries_path=paths["entries"],
        lines_path=paths["lines"],
    )
    monkeypatch.setattr(backend_main, "gl_reports_service", gl_reports_service)
    monkeypatch.setattr(backend_main, "trial_balance_service", trial_balance_service)
    yield {
        "paths": paths,
        "operations_path": tmp_path / "metadata" / "workflow_operations.json",
    }


def account_record(
    account_code: str,
    *,
    account_name: str = "",
    account_type: str = "Asset",
    normal_balance: str = "Debit",
) -> dict[str, str]:
    record = {field: "" for field in CHART_OF_ACCOUNTS_FIELDS}
    record.update(
        {
            "account_id": f"COA-{account_code}",
            "account_code": account_code,
            "account_name": account_name or f"Account {account_code}",
            "account_type": account_type,
            "normal_balance": normal_balance,
            "is_posting_account": "true",
            "status": "Active",
            "effective_date": "2026-01-01",
            "created_at": "2026-01-01T00:00:00+00:00",
            "created_by": "controller@example.com",
            "updated_at": "2026-01-01T00:00:00+00:00",
            "updated_by": "controller@example.com",
            "source_workflow": "test fixture",
        }
    )
    return record


def period_record(
    period_id: str = "FP-2026-1",
    *,
    fiscal_year: str = "2026",
    period_number: str = "1",
    start_date: str = "2026-01-01",
    end_date: str = "2026-01-31",
) -> dict[str, str]:
    record = {field: "" for field in FISCAL_PERIOD_FIELDS}
    record.update(
        {
            "period_id": period_id,
            "fiscal_year": fiscal_year,
            "period_number": period_number,
            "period_name": f"FY{fiscal_year} P{period_number}",
            "start_date": start_date,
            "end_date": end_date,
            "status": "Open",
            "is_adjustment_period": "false",
            "created_at": "2026-01-01T00:00:00+00:00",
            "created_by": "controller@example.com",
            "updated_at": "2026-01-01T00:00:00+00:00",
            "updated_by": "controller@example.com",
            "source_workflow": "test fixture",
        }
    )
    return record


def journal_record(
    journal_number: str,
    *,
    status: str = "Posted",
    amount: str = "100.00",
    journal_date: str = "2026-01-15",
    posting_date: str = "2026-01-15",
    period_id: str = "FP-2026-1",
    source: str = "Manual",
    created_by: str = "creator@example.com",
    approved_by: str = "approver@example.com",
    posted_by: str = "poster@example.com",
) -> dict[str, str]:
    journal_id = f"JID-{journal_number}"
    record = {field: "" for field in JOURNAL_ENTRY_FIELDS}
    record.update(
        {
            "journal_id": journal_id,
            "journal_number": journal_number,
            "journal_date": journal_date,
            "posting_date": posting_date,
            "period_id": period_id,
            "source": source,
            "description": f"Seed {journal_number}",
            "status": status,
            "total_debit": amount,
            "total_credit": amount,
            "created_at": "2026-01-05T00:00:00+00:00",
            "created_by": created_by,
            "updated_at": "2026-01-06T00:00:00+00:00",
            "updated_by": created_by,
            "submitted_at": "2026-01-07T00:00:00+00:00",
            "submitted_by": created_by,
            "source_workflow": "test fixture",
        }
    )
    if status in {"Approved", "Posted", "Voided"}:
        record.update({"approved_at": "2026-01-08T00:00:00+00:00", "approved_by": approved_by})
    if status == "Posted":
        record.update({"posted_at": "2026-01-09T00:00:00+00:00", "posted_by": posted_by})
    if status == "Rejected":
        record.update({"rejected_at": "2026-01-08T00:00:00+00:00", "rejected_by": approved_by})
    if status == "Voided":
        record.update({"voided_at": "2026-01-10T00:00:00+00:00", "voided_by": posted_by})
    return record


def line_record(
    journal: dict[str, str],
    line_number: int,
    account_code: str,
    *,
    debit: str = "0.00",
    credit: str = "0.00",
    department: str = "Ops",
    project: str = "ERP",
    memo: str = "",
) -> dict[str, str]:
    record = {field: "" for field in JOURNAL_ENTRY_LINE_FIELDS}
    record.update(
        {
            "journal_line_id": f"{journal['journal_id']}-L{line_number:03d}",
            "journal_id": journal["journal_id"],
            "line_number": str(line_number),
            "account_code": account_code,
            "department": department,
            "project": project,
            "debit": debit,
            "credit": credit,
            "memo": memo or f"{journal['journal_number']} line {line_number}",
            "created_at": journal["created_at"],
            "created_by": journal["created_by"],
            "updated_at": journal["updated_at"],
            "updated_by": journal["updated_by"],
            "source_workflow": "test fixture",
        }
    )
    return record


def write_gl_sources(
    paths: dict[str, Path],
    *,
    journals: list[dict[str, str]],
    lines: list[dict[str, str]],
    accounts: list[dict[str, str]] | None = None,
    periods: list[dict[str, str]] | None = None,
) -> None:
    write_erp_csv(
        paths["accounts"],
        accounts
        or [
            account_record("1000", account_name="Cash Operating"),
            account_record(
                "4000",
                account_name="Service Revenue",
                account_type="Revenue",
                normal_balance="Credit",
            ),
        ],
        CHART_OF_ACCOUNTS_FIELDS,
    )
    write_erp_csv(paths["periods"], periods or [period_record()], FISCAL_PERIOD_FIELDS)
    write_erp_csv(paths["entries"], journals, JOURNAL_ENTRY_FIELDS)
    write_erp_csv(paths["lines"], lines, JOURNAL_ENTRY_LINE_FIELDS)


def balanced_lines(journal: dict[str, str], *, amount: str = "100.00") -> list[dict[str, str]]:
    return [
        line_record(journal, 1, "1000", debit=amount, memo="Cash"),
        line_record(journal, 2, "4000", credit=amount, memo="Revenue"),
    ]


def get_gl_detail(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"/api/erp/reports/gl-detail{query}")
    assert response.status_code == 200
    return response.json()


def get_journal_register(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"/api/erp/reports/journal-register{query}")
    assert response.status_code == 200
    return response.json()


def test_gl_reports_return_empty_results_without_creating_files(gl_report_services: dict[str, Any]) -> None:
    client = TestClient(app)

    gl_detail = get_gl_detail(client)
    journal_register = get_journal_register(client)

    assert gl_detail["rows"] == []
    assert gl_detail["total_debits"] == "0.00"
    assert gl_detail["is_balanced"] is True
    assert journal_register["rows"] == []
    assert journal_register["journal_count"] == 0
    assert journal_register["total_debits"] == "0.00"
    assert all(not path.exists() for path in gl_report_services["paths"].values())


def test_gl_detail_defaults_to_posted_journals_and_balanced_totals(gl_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    posted = journal_record("JE-POSTED", status="Posted")
    approved = journal_record("JE-APPROVED", status="Approved", amount="75.00")
    write_gl_sources(
        gl_report_services["paths"],
        journals=[posted, approved],
        lines=[*balanced_lines(posted), *balanced_lines(approved, amount="75.00")],
    )

    payload = get_gl_detail(client)

    assert [row["journal_number"] for row in payload["rows"]] == ["JE-POSTED", "JE-POSTED"]
    assert {row["journal_status"] for row in payload["rows"]} == {"Posted"}
    assert payload["report_basis"] == "posted_journals"
    assert payload["row_count"] == 2
    assert payload["journal_count"] == 1
    assert payload["account_count"] == 2
    assert payload["total_debits"] == "100.00"
    assert payload["total_credits"] == "100.00"
    assert payload["is_balanced"] is True


def test_gl_detail_include_unposted_marks_rows_and_basis(gl_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    posted = journal_record("JE-POSTED", status="Posted")
    approved = journal_record("JE-APPROVED", status="Approved", amount="75.00")
    write_gl_sources(
        gl_report_services["paths"],
        journals=[posted, approved],
        lines=[*balanced_lines(posted), *balanced_lines(approved, amount="75.00")],
    )

    payload = get_gl_detail(client, "?include_unposted=true")

    assert payload["report_basis"] == "posted_and_unposted_journals"
    assert {row["journal_status"] for row in payload["rows"]} == {"Posted", "Approved"}
    assert payload["filters_applied"] == {"include_unposted": True}
    assert payload["total_debits"] == "175.00"
    assert payload["total_credits"] == "175.00"


def test_gl_detail_filters_use_posting_date_and_line_dimensions(gl_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    posted = journal_record(
        "JE-FILTER",
        status="Posted",
        journal_date="2025-12-31",
        posting_date="2026-01-15",
        source="Manual",
    )
    other = journal_record("JE-OTHER", status="Posted", amount="25.00", posting_date="2026-02-15")
    write_gl_sources(
        gl_report_services["paths"],
        journals=[posted, other],
        lines=[
            *balanced_lines(posted),
            *balanced_lines(other, amount="25.00"),
        ],
        periods=[
            period_record(),
            period_record("FP-2026-2", period_number="2", start_date="2026-02-01", end_date="2026-02-28"),
        ],
    )

    payload = get_gl_detail(
        client,
        "?fiscal_year=2026&period_id=FP-2026-1&start_date=2026-01-10&end_date=2026-01-20"
        "&account_code=1000&account_type=Asset&department=Ops&project=ERP&source=Manual",
    )

    assert [row["account_code"] for row in payload["rows"]] == ["1000"]
    assert payload["total_debits"] == "100.00"
    assert payload["total_credits"] == "0.00"
    assert payload["is_balanced"] is False
    assert payload["filters_applied"]["start_date"] == "2026-01-10"
    assert payload["filters_applied"]["account_type"] == "Asset"


def test_gl_detail_posted_totals_reconcile_to_trial_balance(gl_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    first = journal_record("JE-POSTED-1", status="Posted", amount="100.00")
    second = journal_record("JE-POSTED-2", status="Posted", amount="25.00")
    write_gl_sources(
        gl_report_services["paths"],
        journals=[first, second],
        lines=[*balanced_lines(first), *balanced_lines(second, amount="25.00")],
    )

    gl_detail = get_gl_detail(client)
    trial_response = client.get("/api/erp/reports/trial-balance")

    assert trial_response.status_code == 200
    trial_balance = trial_response.json()
    assert gl_detail["total_debits"] == trial_balance["total_debits"] == "125.00"
    assert gl_detail["total_credits"] == trial_balance["total_credits"] == "125.00"
    assert gl_detail["total_net_debits"] == trial_balance["total_net_debits"] == "125.00"
    assert gl_detail["total_net_credits"] == trial_balance["total_net_credits"] == "125.00"


def test_journal_register_includes_all_statuses_by_default_and_summarizes(
    gl_report_services: dict[str, Any],
) -> None:
    client = TestClient(app)
    statuses = ["Draft", "Pending Approval", "Approved", "Rejected", "Posted", "Voided"]
    journals = [
        journal_record(f"JE-{index}", status=status, amount=f"{index * 10}.00")
        for index, status in enumerate(statuses, start=1)
    ]
    write_gl_sources(
        gl_report_services["paths"],
        journals=journals,
        lines=[line_record(journal, 1, "1000", debit=journal["total_debit"]) for journal in journals],
    )

    payload = get_journal_register(client)

    assert {row["status"] for row in payload["rows"]} == set(statuses)
    assert payload["journal_count"] == 6
    assert payload["line_count"] == 6
    assert payload["posted_journal_count"] == 1
    assert payload["draft_journal_count"] == 1
    assert payload["pending_approval_journal_count"] == 1
    assert payload["approved_journal_count"] == 1
    assert payload["rejected_journal_count"] == 1
    assert payload["voided_journal_count"] == 1
    assert payload["total_debits"] == "210.00"
    assert payload["total_credits"] == "210.00"


def test_journal_register_filters_status_number_and_actor_fields(gl_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    posted = journal_record(
        "JE-POSTED",
        status="Posted",
        journal_date="2026-01-15",
        posting_date="2026-02-01",
        created_by="creator@example.com",
        approved_by="approver@example.com",
        posted_by="poster@example.com",
    )
    draft = journal_record("JE-DRAFT", status="Draft", created_by="other@example.com")
    write_gl_sources(
        gl_report_services["paths"],
        journals=[posted, draft],
        lines=[*balanced_lines(posted), *balanced_lines(draft)],
    )

    payload = get_journal_register(
        client,
        "?journal_status=Posted&journal_number=JE-POSTED&created_by=creator@example.com"
        "&approved_by=approver@example.com&posted_by=poster@example.com"
        "&start_date=2026-01-01&end_date=2026-01-31",
    )

    assert [row["journal_number"] for row in payload["rows"]] == ["JE-POSTED"]
    assert payload["filters_applied"]["journal_status"] == "Posted"
    assert payload["report_basis"] == "journal_date"


def test_gl_reports_are_read_only_and_do_not_append_audit(gl_report_services: dict[str, Any]) -> None:
    client = TestClient(app)
    posted = journal_record("JE-READONLY", status="Posted")
    write_gl_sources(gl_report_services["paths"], journals=[posted], lines=balanced_lines(posted))
    before_files = {path: path.read_text(encoding="utf-8") for path in gl_report_services["paths"].values()}

    get_gl_detail(client)
    get_journal_register(client)

    after_files = {path: path.read_text(encoding="utf-8") for path in gl_report_services["paths"].values()}
    assert after_files == before_files
    assert not gl_report_services["operations_path"].exists()


def test_gl_report_invalid_date_filter_returns_validation_error(gl_report_services: dict[str, Any]) -> None:
    client = TestClient(app)

    response = client.get("/api/erp/reports/gl-detail?start_date=not-a-date")

    assert response.status_code == 422
    assert response.json()["detail"] == {
        "field": "start_date",
        "code": "invalid_date",
        "message": "Start Date must use YYYY-MM-DD.",
    }
