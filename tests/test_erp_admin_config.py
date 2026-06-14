from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_admin_config import AdminConfigService
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS
from app.backend.erp_workflow import (
    read_erp_csv,
    read_erp_json,
    read_workflow_operations,
    write_erp_csv,
)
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


def payment_terms_payload(code: str = "NET30", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "terms_code": code,
        "terms_name": "Net 30",
        "due_days": "30",
        "discount_days": "10",
        "discount_percent": "2.00",
        "status": "Active",
        "actor": "admin@example.com",
    }
    payload.update(overrides)
    return payload


def currency_payload(code: str = "usd", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "currency_code": code,
        "currency_name": "US Dollar",
        "decimal_places": "2",
        "status": "Active",
        "actor": "admin@example.com",
    }
    payload.update(overrides)
    return payload


def commit_config(
    client: TestClient,
    area: str,
    payload: dict[str, object],
) -> dict[str, Any]:
    response = client.post(
        f"/api/erp/admin/{area}/commit",
        json=payload,
        headers={"X-Confirm-Generation": "true"},
    )
    assert response.status_code == 200
    return response.json()


def write_accounts(service: AdminConfigService, *, posting: bool = True, status: str = "Active") -> None:
    rows = [
        {
            "account_id": "COA-1000",
            "account_code": "1000",
            "account_name": "Cash",
            "account_type": "Asset",
            "normal_balance": "Debit",
            "parent_account_code": "",
            "is_posting_account": str(posting).lower(),
            "status": status,
            "effective_date": "2026-01-01",
            "retired_date": "",
            "created_at": "2026-01-01T00:00:00Z",
            "created_by": "admin@example.com",
            "updated_at": "2026-01-01T00:00:00Z",
            "updated_by": "admin@example.com",
            "source_workflow": "test fixture",
            "source_operation_id": "fixture",
        }
    ]
    write_erp_csv(service.accounts_path, rows, CHART_OF_ACCOUNTS_FIELDS)


def test_each_admin_config_list_endpoint_returns_empty_results(
    admin_config_service: AdminConfigService,
) -> None:
    client = TestClient(app)
    endpoints = [
        "/api/erp/admin/config",
        "/api/erp/admin/approval-rules",
        "/api/erp/admin/payment-terms",
        "/api/erp/admin/tax-codes",
        "/api/erp/admin/numbering-sequences",
        "/api/erp/admin/reason-codes",
        "/api/erp/admin/posting-rules",
        "/api/erp/admin/currencies",
        "/api/erp/admin/module-settings",
    ]

    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    assert not any(admin_config_service.data_root.glob("*"))
    assert not admin_config_service.workflow_operations_path.exists()


def test_config_preview_does_not_mutate_data(admin_config_service: AdminConfigService) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/admin/payment-terms/preview", json=payment_terms_payload())

    assert response.status_code == 200
    assert response.json()["status"] == "preview_ready"
    assert not (admin_config_service.data_root / "payment_terms.csv").exists()
    assert not admin_config_service.workflow_operations_path.exists()


def test_config_commit_requires_confirm_generation_header(admin_config_service: AdminConfigService) -> None:
    client = TestClient(app)

    response = client.post("/api/erp/admin/payment-terms/commit", json=payment_terms_payload())

    assert response.status_code == 409
    assert response.json()["detail"]["required_header"] == "X-Confirm-Generation"
    assert not (admin_config_service.data_root / "payment_terms.csv").exists()
    assert not admin_config_service.workflow_operations_path.exists()


def test_config_commit_writes_file_and_appends_audit_event(admin_config_service: AdminConfigService) -> None:
    client = TestClient(app)

    response_payload = commit_config(client, "payment-terms", payment_terms_payload("NET45", due_days="45"))

    rows = read_erp_csv(admin_config_service.data_root / "payment_terms.csv")
    operations = read_workflow_operations(admin_config_service.workflow_operations_path)
    assert len(rows) == 1
    assert rows[0]["terms_code"] == "NET45"
    assert rows[0]["source_workflow"] == "ERP Configuration"
    assert rows[0]["source_operation_id"] == operations[0]["operation_id"]
    assert operations[0]["module"] == "ERP"
    assert operations[0]["domain"] == "Administration"
    assert operations[0]["workflow"] == "ERP Configuration"
    assert operations[0]["action"] == "CREATE_PAYMENT_TERMS"
    assert operations[0]["record_type"] == "payment_terms"
    assert operations[0]["record_id"] == response_payload["record_id"]
    assert operations[0]["confirm_generation"] is True


def test_duplicate_config_codes_are_rejected(admin_config_service: AdminConfigService) -> None:
    client = TestClient(app)
    commit_config(client, "payment-terms", payment_terms_payload("NET30"))

    response = client.post("/api/erp/admin/payment-terms/preview", json=payment_terms_payload("NET30"))

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["code"] == "duplicate"


def test_currency_codes_are_normalized_and_invalid_currency_is_rejected(
    admin_config_service: AdminConfigService,
) -> None:
    client = TestClient(app)

    commit_config(client, "currencies", currency_payload("usd"))
    rows = read_erp_csv(admin_config_service.data_root / "currencies.csv")
    assert rows[0]["currency_code"] == "USD"

    response = client.post("/api/erp/admin/currencies/preview", json=currency_payload("US"))
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "validation_failed"
    assert payload["validation"]["errors"][0]["field"] == "currency_code"


def test_invalid_threshold_tax_discount_and_numbering_values_are_rejected(
    admin_config_service: AdminConfigService,
) -> None:
    client = TestClient(app)
    cases = [
        (
            "approval-rules",
            {
                "rule_code": "APPR-NEG",
                "rule_name": "Negative",
                "module": "AP",
                "workflow": "Invoice",
                "threshold_amount": "-1",
                "currency": "USD",
                "approver_role": "Controller",
                "status": "Active",
            },
            "threshold_amount",
        ),
        (
            "tax-codes",
            {"tax_code": "BADTAX", "tax_name": "Bad Tax", "tax_rate": "-1", "tax_type": "Sales", "status": "Active"},
            "tax_rate",
        ),
        (
            "payment-terms",
            payment_terms_payload("BADDISC", discount_percent="-0.01"),
            "discount_percent",
        ),
        (
            "numbering-sequences",
            {
                "sequence_code": "BADSEQ",
                "module": "GL",
                "document_type": "Journal",
                "prefix": "JE-",
                "next_number": "-1",
                "padding": "5",
                "status": "Active",
            },
            "next_number",
        ),
    ]

    for area, payload, field in cases:
        response = client.post(f"/api/erp/admin/{area}/preview", json=payload)
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "validation_failed"
        assert any(error["field"] == field for error in body["validation"]["errors"])


def test_posting_rules_reject_invalid_or_nonposting_accounts(
    admin_config_service: AdminConfigService,
) -> None:
    client = TestClient(app)
    write_accounts(admin_config_service, posting=False, status="Active")
    payload = {
        "rule_code": "POST-AP",
        "module": "AP",
        "workflow": "Invoice Posting",
        "debit_account_code": "1000",
        "credit_account_code": "9999",
        "status": "Active",
        "actor": "admin@example.com",
    }

    response = client.post("/api/erp/admin/posting-rules/preview", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "validation_failed"
    assert {error["field"] for error in body["validation"]["errors"]} == {
        "debit_account_code",
        "credit_account_code",
    }


def test_helper_functions_return_active_records_and_exclude_retired(
    admin_config_service: AdminConfigService,
) -> None:
    client = TestClient(app)
    write_accounts(admin_config_service)
    commit_config(client, "payment-terms", payment_terms_payload("ACTIVE", status="Active"))
    retired = commit_config(client, "payment-terms", payment_terms_payload("OLD", status="Active"))
    client.post(
        f"/api/erp/admin/payment-terms/{retired['record_id']}/status/commit",
        json={"status": "Retired", "actor": "admin@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )
    commit_config(client, "tax-codes", {"tax_code": "STD", "tax_name": "Standard", "tax_rate": "8.25", "tax_type": "Sales", "status": "Active"})
    commit_config(client, "currencies", currency_payload("eur", currency_name="Euro"))
    commit_config(
        client,
        "numbering-sequences",
        {
            "sequence_code": "JE",
            "module": "GL",
            "document_type": "Journal",
            "prefix": "JE-",
            "next_number": "42",
            "padding": "5",
            "status": "Active",
        },
    )
    commit_config(
        client,
        "reason-codes",
        {
            "reason_code": "VOID",
            "reason_name": "Void",
            "module": "GL",
            "workflow": "Journal",
            "reason_type": "Void",
            "status": "Active",
        },
    )
    commit_config(
        client,
        "posting-rules",
        {
            "rule_code": "GLPOST",
            "module": "GL",
            "workflow": "Journal",
            "debit_account_code": "1000",
            "credit_account_code": "1000",
            "status": "Active",
        },
    )
    commit_config(
        client,
        "approval-rules",
        {
            "rule_code": "APPR100",
            "rule_name": "Approval 100",
            "module": "AP",
            "workflow": "Invoice",
            "threshold_amount": "100.00",
            "currency": "USD",
            "approver_role": "Controller",
            "status": "Active",
        },
    )
    commit_config(
        client,
        "module-settings",
        {
            "module": "AP",
            "setting_key": "allow_discount",
            "setting_value": "true",
            "setting_type": "boolean",
            "status": "Active",
        },
    )

    assert [record["terms_code"] for record in admin_config_service.get_active_payment_terms()] == ["ACTIVE"]
    assert admin_config_service.get_active_tax_codes()[0]["tax_code"] == "STD"
    assert admin_config_service.get_active_currency("EUR")["currency_name"] == "Euro"
    assert admin_config_service.get_next_numbering_sequence_preview("JE")["next_number"] == "JE-00042"
    assert admin_config_service.get_active_reason_codes("GL", "Journal")[0]["reason_code"] == "VOID"
    assert admin_config_service.get_posting_rule("GL", "Journal")["rule_code"] == "GLPOST"
    assert admin_config_service.get_approval_rule_for_amount("AP", "Invoice", "250", "USD")["rule_code"] == "APPR100"
    assert admin_config_service.get_module_setting("AP", "allow_discount") == "true"


def test_module_settings_can_be_created_and_updated_safely(
    admin_config_service: AdminConfigService,
) -> None:
    client = TestClient(app)
    create_response = commit_config(
        client,
        "module-settings",
        {
            "module": "GL",
            "setting_key": "require_approval",
            "setting_value": "false",
            "setting_type": "boolean",
            "status": "Active",
            "actor": "admin@example.com",
        },
    )
    record_id = str(create_response["record_id"])

    update_response = client.post(
        f"/api/erp/admin/module-settings/{record_id}/commit",
        json={"setting_value": "true", "actor": "admin@example.com"},
        headers={"X-Confirm-Generation": "true"},
    )

    assert update_response.status_code == 200
    settings = read_erp_json(admin_config_service.data_root / "module_settings.json", default=[])
    assert settings[0]["module"] == "GL"
    assert settings[0]["setting_key"] == "require_approval"
    assert settings[0]["setting_value"] == "true"
