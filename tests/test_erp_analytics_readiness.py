from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_analytics import ERPAnalyticsReadinessService, default_taxonomy
from app.backend.erp_workflow import write_erp_csv, write_erp_json
from app.backend.main import app

CHART_FIELDS = [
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

JOURNAL_LINE_FIELDS = [
    "journal_line_id",
    "journal_id",
    "line_number",
    "account_code",
    "debit",
    "credit",
    "created_at",
    "created_by",
    "source_workflow",
    "source_operation_id",
]


@pytest.fixture
def analytics_service(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[ERPAnalyticsReadinessService]:
    data_root = tmp_path / "data" / "erp"
    service = ERPAnalyticsReadinessService(
        data_root=data_root,
        workflow_operations_path=tmp_path / "metadata" / "workflow_operations.json",
        taxonomy_path=data_root / "analytics_event_taxonomy.json",
    )
    write_erp_json(service.workflow_operations_path, [])
    write_erp_json(service.taxonomy_path, default_taxonomy())
    monkeypatch.setattr(backend_main, "analytics_service", service)
    yield service


def role_headers(role: str, user: str = "analytics@example.com") -> dict[str, str]:
    return {"X-ERP-Role": role, "X-ERP-User": user}


def write_events(service: ERPAnalyticsReadinessService, events: list[dict[str, Any]]) -> None:
    write_erp_json(service.workflow_operations_path, events)


def write_chart_rows(service: ERPAnalyticsReadinessService, rows: list[dict[str, Any]]) -> None:
    write_erp_csv(service.data_root / "chart_of_accounts.csv", rows, CHART_FIELDS)


def write_journal_line_rows(service: ERPAnalyticsReadinessService, rows: list[dict[str, Any]]) -> None:
    write_erp_csv(service.data_root / "journal_entry_lines.csv", rows, JOURNAL_LINE_FIELDS)


def chart_row(
    account_id: str = "ACC-1",
    account_code: str = "1000",
    source_operation_id: str = "op-1",
    source_workflow: str = "Chart of Accounts",
) -> dict[str, Any]:
    return {
        "account_id": account_id,
        "account_code": account_code,
        "account_name": "Cash",
        "account_type": "Asset",
        "normal_balance": "Debit",
        "parent_account_code": "",
        "is_posting_account": "true",
        "status": "Active",
        "effective_date": "2026-01-01",
        "retired_date": "",
        "created_at": "2026-06-01T09:00:00Z",
        "created_by": "controller@example.com",
        "updated_at": "",
        "updated_by": "",
        "source_workflow": source_workflow,
        "source_operation_id": source_operation_id,
    }


def workflow_event(
    operation_id: str = "op-1",
    *,
    record_id: str = "ACC-1",
    record_type: str = "chart_of_account",
    domain: str = "General Ledger",
    workflow: str = "Chart of Accounts",
    action: str = "CREATE",
    actor: str = "controller@example.com",
    role: str = "Controller",
    status_before: str = "None",
    status_after: str = "Active",
    authorization_result: str = "allowed",
) -> dict[str, Any]:
    return {
        "operation_id": operation_id,
        "module": "ERP",
        "domain": domain,
        "workflow": workflow,
        "action": action,
        "record_type": record_type,
        "record_id": record_id,
        "status_before": status_before,
        "status_after": status_after,
        "actor": actor,
        "role": role,
        "timestamp": "2026-06-01T10:00:00Z",
        "confirm_generation": True,
        "permission_checked": "gl.workflow.commit",
        "authorization_result": authorization_result,
        "preview_hash": "preview-1",
        "request_summary": {"record_type": record_type},
        "result_summary": {"record_id": record_id},
    }


def test_event_taxonomy_endpoint_returns_200(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)

    response = client.get("/api/erp/analytics/event-taxonomy", headers=role_headers("Auditor"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert {"GL", "AP", "Procurement", "Inventory", "AR", "Fixed Assets", "Reporting"}.issubset(
        set(payload["subject_areas"])
    )
    assert any(entry["record_type"] == "chart_of_account" for entry in payload["entries"])


def test_workflow_events_return_older_events_and_filters(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)
    older_event = {
        "operation_id": "op-old",
        "module": "ERP",
        "domain": "General Ledger",
        "workflow": "Journal Entries",
        "action": "POST",
        "record_type": "journal_entry",
        "record_id": "JRN-1",
        "actor": "controller@example.com",
        "timestamp": "2026-06-02T10:00:00Z",
        "confirm_generation": True,
        "status_before": "Approved",
        "status_after": "Posted",
    }
    write_events(
        analytics_service,
        [
            older_event,
            workflow_event(
                "op-ap",
                record_id="API-1",
                record_type="ap_invoice",
                domain="Accounts Payable",
                workflow="AP Invoices",
                actor="ap@example.com",
                role="AP Specialist",
            ),
        ],
    )

    response = client.get(
        "/api/erp/analytics/workflow-events?domain=General%20Ledger&action=POST",
        headers=role_headers("Auditor"),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total_count"] == 1
    event = payload["events"][0]
    assert event["operation_id"] == "op-old"
    assert event["role"] == "not_recorded"
    assert event["permission_checked"] == "not_recorded"
    assert event["analytics_subject_area"] == "GL"


def test_workflow_summary_totals(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)
    write_events(
        analytics_service,
        [
            workflow_event("op-1", action="CREATE"),
            workflow_event("op-2", record_id="ACC-2", action="UPDATE", actor="accountant@example.com", role="Accountant"),
            workflow_event("op-3", record_id="ACC-3", authorization_result="denied"),
        ],
    )

    response = client.get("/api/erp/analytics/workflow-summary", headers=role_headers("Auditor"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["total_event_count"] == 3
    assert payload["module_count"] == 1
    assert payload["workflow_count"] == 1
    assert payload["confirmed_commit_count"] == 3
    assert payload["authorization_denied_count"] == 1
    assert payload["events_by_day"]["2026-06-01"] == 3


def test_data_quality_header_only_files_are_clean(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)
    write_erp_csv(analytics_service.data_root / "chart_of_accounts.csv", [], CHART_FIELDS)

    response = client.get("/api/erp/analytics/data-quality", headers=role_headers("Auditor"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["records_scanned"] == 0
    assert payload["failed_check_count"] == 0
    assert payload["issues"] == []


def test_data_quality_detects_missing_and_duplicate_business_keys(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)
    write_chart_rows(
        analytics_service,
        [
            chart_row("ACC-1", "", "op-1"),
            chart_row("ACC-2", "1000", "op-2"),
            chart_row("ACC-3", "1000", "op-3"),
        ],
    )
    write_events(
        analytics_service,
        [
            workflow_event("op-1", record_id="ACC-1"),
            workflow_event("op-2", record_id="ACC-2"),
            workflow_event("op-3", record_id="ACC-3"),
        ],
    )

    response = client.get("/api/erp/analytics/data-quality?record_type=chart_of_account")

    assert response.status_code == 200
    codes = {issue["check_code"] for issue in response.json()["issues"]}
    assert "missing_required_business_key" in codes
    assert "duplicate_business_key" in codes


def test_data_quality_detects_orphan_line_and_missing_source_metadata(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)
    write_journal_line_rows(
        analytics_service,
        [
            {
                "journal_line_id": "JLINE-1",
                "journal_id": "JRN-MISSING",
                "line_number": "1",
                "account_code": "1000",
                "debit": "10.00",
                "credit": "0.00",
                "created_at": "2026-06-01T09:00:00Z",
                "created_by": "controller@example.com",
                "source_workflow": "",
                "source_operation_id": "",
            }
        ],
    )

    response = client.get("/api/erp/analytics/data-quality?record_type=journal_entry_line")

    assert response.status_code == 200
    codes = {issue["check_code"] for issue in response.json()["issues"]}
    assert "orphan_line_record" in codes
    assert "missing_source_operation_id" in codes


def test_data_quality_detects_source_operation_missing_from_audit(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)
    write_chart_rows(analytics_service, [chart_row(source_operation_id="op-missing")])

    response = client.get("/api/erp/analytics/data-quality?record_type=chart_of_account")

    assert response.status_code == 200
    codes = {issue["check_code"] for issue in response.json()["issues"]}
    assert "source_operation_id_not_found" in codes


def test_record_lineage_returns_source_event(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)
    write_chart_rows(analytics_service, [chart_row()])
    write_events(analytics_service, [workflow_event()])

    response = client.get("/api/erp/analytics/record-lineage?record_type=chart_of_account&record_id=ACC-1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["creating_event"]["operation_id"] == "op-1"
    assert payload["source_operation_id"] == "op-1"
    assert "Active" in payload["lifecycle_statuses"]


def test_record_lineage_reports_missing_source_metadata(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)
    write_chart_rows(analytics_service, [chart_row(source_operation_id="", source_workflow="")])

    response = client.get("/api/erp/analytics/record-lineage?record_type=chart_of_account&record_id=ACC-1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "Record is missing source_workflow." in payload["lineage_warnings"]
    assert "Record is missing source_operation_id." in payload["lineage_warnings"]


def test_module_coverage_returns_readiness_scores(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)
    write_chart_rows(analytics_service, [chart_row()])
    write_events(analytics_service, [workflow_event()])

    response = client.get("/api/erp/analytics/module-coverage", headers=role_headers("Auditor"))

    assert response.status_code == 200
    modules = {row["module"]: row for row in response.json()["modules"]}
    assert "GL" in modules
    assert modules["GL"]["readiness_score"] >= 0
    assert modules["GL"]["readiness_status"] in {"Ready", "Needs Attention", "Not Started"}


def test_analytics_reads_do_not_mutate_data_or_append_audit_events(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)
    write_chart_rows(analytics_service, [chart_row()])
    write_events(analytics_service, [workflow_event()])
    csv_path = analytics_service.data_root / "chart_of_accounts.csv"
    before_csv = csv_path.read_text(encoding="utf-8")
    before_events = analytics_service.workflow_operations_path.read_text(encoding="utf-8")

    for path in [
        "/api/erp/analytics/event-taxonomy",
        "/api/erp/analytics/workflow-events",
        "/api/erp/analytics/workflow-summary",
        "/api/erp/analytics/data-quality",
        "/api/erp/analytics/record-lineage?record_type=chart_of_account&record_id=ACC-1",
        "/api/erp/analytics/module-coverage",
    ]:
        response = client.get(path, headers=role_headers("Auditor"))
        assert response.status_code == 200

    assert csv_path.read_text(encoding="utf-8") == before_csv
    assert analytics_service.workflow_operations_path.read_text(encoding="utf-8") == before_events


def test_auditor_can_read_and_unknown_role_is_denied(
    analytics_service: ERPAnalyticsReadinessService,
) -> None:
    client = TestClient(app)

    auditor_response = client.get("/api/erp/analytics/workflow-summary", headers=role_headers("Auditor"))
    denied_response = client.get("/api/erp/analytics/workflow-summary", headers=role_headers("Unknown Role"))

    assert auditor_response.status_code == 200
    assert denied_response.status_code == 403
    assert denied_response.json()["detail"]["permission"] == "report.read"
