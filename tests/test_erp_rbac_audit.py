from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_admin_config import AdminConfigService
from app.backend.erp_audit_log import AuditLogService
from app.backend.erp_rbac import DEFAULT_ERP_ROLE, ERPAuthorizationService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations, write_erp_json
from app.backend.main import app


@pytest.fixture
def admin_config_service(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[AdminConfigService]:
    data_root = tmp_path / "data" / "erp"
    service = AdminConfigService(
        data_root=data_root,
        accounts_path=data_root / "chart_of_accounts.csv",
        workflow_operations_path=tmp_path / "metadata" / "workflow_operations.json",
    )
    monkeypatch.setattr(backend_main, "admin_config_service", service)
    yield service


@pytest.fixture
def audit_log_service(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[AuditLogService]:
    service = AuditLogService(tmp_path / "metadata" / "workflow_operations.json")
    monkeypatch.setattr(backend_main, "audit_log_service", service)
    yield service


def role_headers(role: str, user: str = "tester@example.com") -> dict[str, str]:
    return {"X-ERP-Role": role, "X-ERP-User": user}


def payment_terms_payload(code: str = "NET30") -> dict[str, Any]:
    return {
        "terms_code": code,
        "terms_name": "Net 30",
        "due_days": "30",
        "discount_days": "0",
        "discount_percent": "0.00",
        "status": "Active",
        "actor": "admin@example.com",
    }


def test_missing_role_headers_default_to_system_admin(
    admin_config_service: AdminConfigService,
) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/admin/payment-terms/commit", json=payment_terms_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert not (admin_config_service.data_root / "payment_terms.csv").exists()


def test_erp_admin_can_commit_admin_config_and_audit_records_role(
    admin_config_service: AdminConfigService,
) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/admin/payment-terms/commit",
        json=payment_terms_payload("NET45"),
        headers={
            **role_headers("ERP Admin"),
            "X-Confirm-Generation": "true",
        },
    )

    assert response.status_code == 200
    rows = read_erp_csv(admin_config_service.data_root / "payment_terms.csv")
    operations = read_workflow_operations(admin_config_service.workflow_operations_path)
    assert rows[0]["terms_code"] == "NET45"
    assert operations[0]["role"] == "ERP Admin"
    assert operations[0]["permission_checked"] == "admin.configuration"
    assert operations[0]["authorization_result"] == "allowed"


def test_non_admin_role_is_denied_admin_config_commit(
    admin_config_service: AdminConfigService,
) -> None:
    client = TestClient(app)

    response = client.post(
        "/api/erp/admin/payment-terms/commit",
        json=payment_terms_payload("NET15"),
        headers={
            **role_headers("Accountant"),
            "X-Confirm-Generation": "true",
        },
    )

    assert response.status_code == 403
    detail = response.json()["detail"]
    assert detail["status"] == "forbidden"
    assert detail["role"] == "Accountant"
    assert detail["permission"] == "admin.configuration"
    assert "not authorized" in detail["message"]
    assert not (admin_config_service.data_root / "payment_terms.csv").exists()
    assert not admin_config_service.workflow_operations_path.exists()


def test_auditor_can_read_reports_and_audit_log_but_cannot_commit(
    admin_config_service: AdminConfigService,
    audit_log_service: AuditLogService,
) -> None:
    client = TestClient(app)
    write_erp_json(audit_log_service.workflow_operations_path, [])

    report_response = client.get(
        "/api/erp/reports/trial-balance",
        headers=role_headers("Auditor"),
    )
    audit_response = client.get(
        "/api/erp/admin/audit-log",
        headers=role_headers("Auditor"),
    )
    commit_response = client.post(
        "/api/erp/admin/payment-terms/commit",
        json=payment_terms_payload("NET60"),
        headers={
            **role_headers("Auditor"),
            "X-Confirm-Generation": "true",
        },
    )

    assert report_response.status_code == 200
    assert audit_response.status_code == 200
    assert audit_response.json()["events"] == []
    assert commit_response.status_code == 403
    assert commit_response.json()["detail"]["permission"] == "admin.configuration"
    assert not (admin_config_service.data_root / "payment_terms.csv").exists()


def test_controller_can_reach_financial_close_and_unauthorized_role_is_denied() -> None:
    client = TestClient(app)

    controller_response = client.post(
        "/api/erp/financial-close/final-close/commit",
        headers=role_headers("Controller"),
    )
    denied_response = client.post(
        "/api/erp/financial-close/final-close/commit",
        headers=role_headers("AP Specialist"),
    )

    assert controller_response.status_code != 403
    assert denied_response.status_code == 403
    assert denied_response.json()["detail"]["permission"] == "financial_close.commit"


def test_domain_roles_are_limited_to_their_own_commit_scope() -> None:
    client = TestClient(app)
    cases = [
        ("AP Specialist", "/api/erp/ap/invoices/commit", False),
        ("AP Specialist", "/api/erp/ar/invoices/commit", True),
        ("AR Specialist", "/api/erp/ar/invoices/commit", False),
        ("AR Specialist", "/api/erp/ap/invoices/commit", True),
        ("Inventory Manager", "/api/erp/inventory/transactions/commit", False),
        ("Inventory Manager", "/api/erp/fa/fixed-assets/commit", True),
        ("Fixed Asset Manager", "/api/erp/fa/fixed-assets/commit", False),
        ("Fixed Asset Manager", "/api/erp/ap/payment-runs/commit", True),
        ("Procurement Manager", "/api/erp/procurement/purchase-orders/commit", False),
        ("Procurement Manager", "/api/erp/inventory/items/commit", True),
    ]

    for role, endpoint, should_be_denied in cases:
        response = client.post(endpoint, headers=role_headers(role))
        if should_be_denied:
            assert response.status_code == 403, (role, endpoint, response.text)
        else:
            assert response.status_code != 403, (role, endpoint, response.text)


def test_gl_journal_approval_requires_controller_or_system_admin() -> None:
    client = TestClient(app)

    accountant_submit = client.post(
        "/api/erp/gl/journal-entries/JRN-1/submit/commit",
        headers=role_headers("Accountant"),
    )
    accountant_approve = client.post(
        "/api/erp/gl/journal-entries/JRN-1/approve/commit",
        headers=role_headers("Accountant"),
    )
    controller_approve = client.post(
        "/api/erp/gl/journal-entries/JRN-1/approve/commit",
        headers=role_headers("Controller"),
    )

    assert accountant_submit.status_code != 403
    assert accountant_approve.status_code == 403
    assert accountant_approve.json()["detail"]["permission"] == "gl.approve"
    assert controller_approve.status_code != 403


def test_audit_log_filters_are_read_only_and_handle_older_events(
    audit_log_service: AuditLogService,
) -> None:
    client = TestClient(app)
    events = [
        {
            "operation_id": "op-old",
            "module": "ERP",
            "domain": "General Ledger",
            "workflow": "Journal Entry",
            "action": "POST",
            "record_type": "journal_entry",
            "record_id": "JRN-1",
            "actor": "controller@example.com",
            "timestamp": "2026-06-01T10:00:00Z",
            "confirm_generation": True,
            "status_before": "Approved",
            "status_after": "Posted",
        },
        {
            "operation_id": "op-ap",
            "module": "ERP",
            "domain": "Accounts Payable",
            "workflow": "AP Invoice",
            "action": "CREATE",
            "record_type": "ap_invoice",
            "record_id": "API-1",
            "actor": "ap@example.com",
            "timestamp": "2026-06-02T10:00:00Z",
            "confirm_generation": True,
            "status_before": "None",
            "status_after": "Draft",
            "role": "AP Specialist",
            "permission_checked": "ap.workflow.commit",
            "authorization_result": "allowed",
        },
    ]
    write_erp_json(audit_log_service.workflow_operations_path, events)
    before = audit_log_service.workflow_operations_path.read_text(encoding="utf-8")

    response = client.get(
        "/api/erp/admin/audit-log?domain=General%20Ledger&confirm_generation=true",
        headers=role_headers("Auditor"),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 1
    assert payload["events"][0]["operation_id"] == "op-old"
    assert payload["events"][0]["role"] == "not_recorded"
    assert payload["events"][0]["permission_checked"] == "not_recorded"
    assert audit_log_service.workflow_operations_path.read_text(encoding="utf-8") == before


def test_rbac_matrix_helper_and_endpoint_expose_baseline_roles() -> None:
    client = TestClient(app)
    service = ERPAuthorizationService()

    assert service.permission_for_request("POST", "/api/erp/admin/payment-terms/commit") == "admin.configuration"
    assert service.permission_for_request("POST", "/api/erp/gl/journal-entries/JRN-1/post/commit") == "gl.post"
    assert service.context_from_headers(None, None).role == DEFAULT_ERP_ROLE
    assert service.is_allowed("Auditor", "audit_log.read")
    assert not service.is_allowed("Auditor", "gl.workflow.commit")

    response = client.get("/api/erp/admin/rbac-matrix")

    assert response.status_code == 200
    payload = response.json()
    assert payload["default_role"] == DEFAULT_ERP_ROLE
    assert "X-ERP-Role" == payload["headers"]["role"]
    assert {role["role"] for role in payload["roles"]} >= {
        "System Admin",
        "ERP Admin",
        "Controller",
        "Auditor",
    }
