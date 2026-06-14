from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.backend import main as backend_main
from app.backend.erp_admin_config import CONFIG_DEFINITIONS, AdminConfigService
from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS, ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_fiscal_periods import FISCAL_PERIOD_FIELDS, FiscalPeriodsService
from app.backend.erp_journal_entries import (
    JournalEntriesService,
    JournalEntryCreateRequest,
    JournalEntryLineRequest,
)
from app.backend.erp_vendors import VendorCreateRequest, VendorManagementService
from app.backend.erp_workflow import read_erp_csv, read_workflow_operations, write_erp_csv
from app.backend.main import app


@pytest.fixture
def resolver_services(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[dict[str, Any]]:
    data_root = tmp_path / "data" / "erp"
    operations_path = tmp_path / "metadata" / "workflow_operations.json"
    admin_service = AdminConfigService(
        data_root=data_root,
        accounts_path=data_root / "chart_of_accounts.csv",
        workflow_operations_path=operations_path,
    )
    resolver = ERPConfigurationResolverService(admin_config_service=admin_service)
    accounts_service = ChartOfAccountsService(
        accounts_path=data_root / "chart_of_accounts.csv",
        workflow_operations_path=operations_path,
    )
    periods_service = FiscalPeriodsService(
        periods_path=data_root / "fiscal_periods.csv",
        workflow_operations_path=operations_path,
    )
    journal_service = JournalEntriesService(
        entries_path=data_root / "journal_entries.csv",
        lines_path=data_root / "journal_entry_lines.csv",
        accounts_service=accounts_service,
        fiscal_periods_service=periods_service,
        config_resolver_service=resolver,
        workflow_operations_path=operations_path,
    )
    vendor_service = VendorManagementService(
        vendors_path=data_root / "vendors.csv",
        config_resolver_service=resolver,
        workflow_operations_path=operations_path,
    )
    monkeypatch.setattr(backend_main, "admin_config_service", admin_service)
    monkeypatch.setattr(backend_main, "config_resolver_service", resolver)
    monkeypatch.setattr(backend_main, "journal_entries_service", journal_service)
    monkeypatch.setattr(backend_main, "vendor_management_service", vendor_service)
    yield {
        "admin": admin_service,
        "resolver": resolver,
        "accounts": accounts_service,
        "periods": periods_service,
        "journals": journal_service,
        "vendors": vendor_service,
        "data_root": data_root,
        "operations_path": operations_path,
    }


def write_config_rows(admin: AdminConfigService, slug: str, rows: list[dict[str, Any]]) -> None:
    definition = CONFIG_DEFINITIONS[slug]
    write_erp_csv(admin.data_root / definition.path_name, rows, definition.fields)


def config_row(**overrides: Any) -> dict[str, Any]:
    row = {
        "created_at": "2026-01-01T00:00:00Z",
        "created_by": "test@example.com",
        "updated_at": "2026-01-01T00:00:00Z",
        "updated_by": "test@example.com",
        "source_workflow": "test fixture",
        "source_operation_id": "fixture",
    }
    row.update(overrides)
    return row


def seed_accounting_foundation(data_root: Path) -> None:
    write_erp_csv(
        data_root / "chart_of_accounts.csv",
        [
            {
                "account_id": "COA-1000",
                "account_code": "1000",
                "account_name": "Cash",
                "account_type": "Asset",
                "normal_balance": "Debit",
                "parent_account_code": "",
                "is_posting_account": "true",
                "status": "Active",
                "effective_date": "2026-01-01",
                "retired_date": "",
                "created_at": "2026-01-01T00:00:00Z",
                "created_by": "test@example.com",
                "updated_at": "2026-01-01T00:00:00Z",
                "updated_by": "test@example.com",
                "source_workflow": "test fixture",
                "source_operation_id": "fixture",
            },
            {
                "account_id": "COA-4000",
                "account_code": "4000",
                "account_name": "Revenue",
                "account_type": "Revenue",
                "normal_balance": "Credit",
                "parent_account_code": "",
                "is_posting_account": "true",
                "status": "Active",
                "effective_date": "2026-01-01",
                "retired_date": "",
                "created_at": "2026-01-01T00:00:00Z",
                "created_by": "test@example.com",
                "updated_at": "2026-01-01T00:00:00Z",
                "updated_by": "test@example.com",
                "source_workflow": "test fixture",
                "source_operation_id": "fixture",
            },
        ],
        CHART_OF_ACCOUNTS_FIELDS,
    )
    write_erp_csv(
        data_root / "fiscal_periods.csv",
        [
            {
                "period_id": "FP-2026-1",
                "fiscal_year": "2026",
                "period_number": "1",
                "period_name": "FY2026 P1",
                "start_date": "2026-01-01",
                "end_date": "2026-01-31",
                "status": "Open",
                "is_adjustment_period": "false",
                "soft_closed_at": "",
                "soft_closed_by": "",
                "closed_at": "",
                "closed_by": "",
                "reopened_at": "",
                "reopened_by": "",
                "reopen_reason": "",
                "created_at": "2026-01-01T00:00:00Z",
                "created_by": "test@example.com",
                "updated_at": "2026-01-01T00:00:00Z",
                "updated_by": "test@example.com",
                "source_workflow": "test fixture",
                "source_operation_id": "fixture",
            }
        ],
        FISCAL_PERIOD_FIELDS,
    )


def seed_numbering(admin: AdminConfigService, *, next_number: str = "100") -> None:
    write_config_rows(
        admin,
        "numbering-sequences",
        [
            config_row(
                numbering_sequence_id="SEQ-GL-JE",
                sequence_code="GL_JOURNAL_ENTRY",
                module="General Ledger",
                document_type="Journal Entry",
                prefix="JE-",
                next_number=next_number,
                padding="5",
                status="Active",
            )
        ],
    )


def journal_request(journal_number: str = "") -> JournalEntryCreateRequest:
    return JournalEntryCreateRequest(
        journal_number=journal_number,
        journal_date="2026-01-15",
        posting_date="2026-01-15",
        period_id="FP-2026-1",
        source="Manual",
        description="Resolver numbering test",
        actor="controller@example.com",
        lines=[
            JournalEntryLineRequest(account_code="1000", debit="100.00", credit="0.00", memo="Debit"),
            JournalEntryLineRequest(account_code="4000", debit="0.00", credit="100.00", memo="Credit"),
        ],
    )


def test_resolver_empty_endpoints_are_read_only(resolver_services: dict[str, Any]) -> None:
    client = TestClient(app)
    endpoints = [
        "/api/erp/admin/config-resolvers/currencies",
        "/api/erp/admin/config-resolvers/payment-terms",
        "/api/erp/admin/config-resolvers/tax-codes",
        "/api/erp/admin/config-resolvers/reason-codes",
        "/api/erp/admin/config-resolvers/numbering-sequences",
        "/api/erp/admin/config-resolvers/next-number",
        "/api/erp/admin/config-resolvers/approval-rule?module=AP&workflow=Invoice",
        "/api/erp/admin/config-resolvers/posting-rule?module=AP&workflow=Invoice",
        "/api/erp/admin/config-resolvers/module-setting?module=AP&setting_key=default_terms",
    ]

    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    assert read_workflow_operations(resolver_services["operations_path"]) == []


def test_active_helpers_exclude_inactive_and_retired_records(resolver_services: dict[str, Any]) -> None:
    admin = resolver_services["admin"]
    resolver = resolver_services["resolver"]
    write_config_rows(
        admin,
        "currencies",
        [
            config_row(currency_id="CUR-USD", currency_code="USD", currency_name="US Dollar", decimal_places="2", status="Active"),
            config_row(currency_id="CUR-EUR", currency_code="EUR", currency_name="Euro", decimal_places="2", status="Inactive"),
        ],
    )
    write_config_rows(
        admin,
        "payment-terms",
        [
            config_row(payment_terms_id="PT-NET30", terms_code="NET30", terms_name="Net 30", due_days="30", discount_days="", discount_percent="", status="Active"),
            config_row(payment_terms_id="PT-OLD", terms_code="OLD", terms_name="Old", due_days="10", discount_days="", discount_percent="", status="Retired"),
        ],
    )
    write_config_rows(
        admin,
        "reason-codes",
        [
            config_row(reason_code_id="RC-ADJ", reason_code="ADJ", reason_name="Adjustment", module="Inventory", workflow="Inventory Transactions", reason_type="Adjustment", status="Active"),
            config_row(reason_code_id="RC-OLD", reason_code="OLD", reason_name="Old", module="Inventory", workflow="Inventory Transactions", reason_type="Adjustment", status="Inactive"),
        ],
    )
    write_config_rows(
        admin,
        "posting-rules",
        [
            config_row(posting_rule_id="PR-ACTIVE", rule_code="AP_ACTIVE", module="Accounts Payable", workflow="AP Invoice", source_document_type="AP Invoice", accounting_event="AP Invoice Liability", debit_account_code="", credit_account_code="2000", offset_account_code="", clearing_account_code="", control_account_code="", gain_account_code="", loss_account_code="", cash_account_code="", priority="10", status="Active", effective_date="", retired_date=""),
            config_row(posting_rule_id="PR-OLD", rule_code="AP_OLD", module="Accounts Payable", workflow="AP Invoice", source_document_type="AP Invoice", accounting_event="AP Invoice Liability", debit_account_code="", credit_account_code="9999", offset_account_code="", clearing_account_code="", control_account_code="", gain_account_code="", loss_account_code="", cash_account_code="", priority="1", status="Retired", effective_date="", retired_date=""),
        ],
    )

    assert [row["currency_code"] for row in resolver.get_active_currencies()] == ["USD"]
    assert [row["terms_code"] for row in resolver.get_active_payment_terms()] == ["NET30"]
    assert [row["reason_code"] for row in resolver.get_active_reason_codes("Inventory", "Inventory Transactions", "Adjustment")] == ["ADJ"]
    posting_lookup = resolver.posting_rule_lookup(
        module="Accounts Payable",
        workflow="AP Invoice",
        source_document_type="AP Invoice",
        accounting_event="AP Invoice Liability",
    )
    assert posting_lookup["configured"] is True
    assert posting_lookup["posting_rule"]["rule_code"] == "AP_ACTIVE"


def test_next_number_preview_does_not_mutate_numbering_sequence(resolver_services: dict[str, Any]) -> None:
    admin = resolver_services["admin"]
    seed_numbering(admin, next_number="42")
    before = read_erp_csv(admin.data_root / "numbering_sequences.csv")

    preview = resolver_services["resolver"].preview_next_document_number(sequence_code="GL_JOURNAL_ENTRY")

    assert preview["document_number"] == "JE-00042"
    assert preview["mutates"] is False
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv") == before


def test_approval_and_posting_resolver_endpoints_return_expected_rules(
    resolver_services: dict[str, Any],
) -> None:
    admin = resolver_services["admin"]
    write_config_rows(
        admin,
        "approval-rules",
        [
            config_row(approval_rule_id="APR-LOW", rule_code="LOW", rule_name="Low", module="Accounts Payable", workflow="AP Invoices", threshold_amount="0.00", currency="USD", approver_role="AP Manager", status="Active", effective_date="", retired_date=""),
            config_row(approval_rule_id="APR-HIGH", rule_code="HIGH", rule_name="High", module="Accounts Payable", workflow="AP Invoices", threshold_amount="1000.00", currency="USD", approver_role="Controller", status="Active", effective_date="", retired_date=""),
        ],
    )
    write_config_rows(
        admin,
        "posting-rules",
        [
            config_row(posting_rule_id="PR-AP", rule_code="AP_LIABILITY", module="Accounts Payable", workflow="AP Invoice", source_document_type="AP Invoice", accounting_event="AP Invoice Liability", debit_account_code="", credit_account_code="2000", offset_account_code="", clearing_account_code="", control_account_code="", gain_account_code="", loss_account_code="", cash_account_code="", priority="1", status="Active", effective_date="", retired_date="")
        ],
    )
    client = TestClient(app)

    approval = client.get(
        "/api/erp/admin/config-resolvers/approval-rule?module=Accounts%20Payable&workflow=AP%20Invoices&amount=1500&currency=USD"
    )
    posting = client.get(
        "/api/erp/admin/config-resolvers/posting-rule?module=Accounts%20Payable&workflow=AP%20Invoice&source_document_type=AP%20Invoice&accounting_event=AP%20Invoice%20Liability"
    )

    assert approval.status_code == 200
    assert approval.json()["approval_rule_applied"]["approval_rule"]["rule_code"] == "HIGH"
    assert posting.status_code == 200
    assert posting.json()["posting_rule_resolver"]["posting_rule"]["rule_code"] == "AP_LIABILITY"
    assert read_workflow_operations(resolver_services["operations_path"]) == []


def test_document_numbering_preview_commit_manual_and_failed_create(
    resolver_services: dict[str, Any],
) -> None:
    admin = resolver_services["admin"]
    data_root = resolver_services["data_root"]
    journals: JournalEntriesService = resolver_services["journals"]
    seed_accounting_foundation(data_root)
    seed_numbering(admin, next_number="100")

    preview = journals.preview_create(journal_request(""))
    assert preview["preview"]["journal"]["journal_number"] == "JE-00100"
    assert preview["preview"]["numbering_sequence"]["source"] == "sequence"
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "100"

    commit = journals.commit_create(journal_request(""), confirmation_header="true")
    assert commit["result_summary"]["journal"]["journal_number"] == "JE-00100"
    assert commit["result_summary"]["numbering_sequence"]["consumed"] is True
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "101"
    operations = read_workflow_operations(resolver_services["operations_path"])
    assert operations[-1]["result_summary"]["numbering_sequence_consumed"]["document_number"] == "JE-00100"

    manual_commit = journals.commit_create(journal_request("MANUAL-001"), confirmation_header="true")
    assert manual_commit["result_summary"]["numbering_sequence"]["consumed"] is False
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "101"

    invalid_request = journal_request("")
    invalid_request.lines[1].credit = "99.00"
    with pytest.raises(HTTPException):
        journals.commit_create(invalid_request, confirmation_header="true")
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "101"

    with pytest.raises(HTTPException):
        journals.commit_create(journal_request("MANUAL-001"), confirmation_header="true")
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "101"


def test_configured_currency_and_payment_terms_validate_in_workflow(
    resolver_services: dict[str, Any],
) -> None:
    admin = resolver_services["admin"]
    vendors: VendorManagementService = resolver_services["vendors"]
    write_config_rows(
        admin,
        "currencies",
        [
            config_row(currency_id="CUR-USD", currency_code="USD", currency_name="US Dollar", decimal_places="2", status="Active"),
            config_row(currency_id="CUR-EUR", currency_code="EUR", currency_name="Euro", decimal_places="2", status="Inactive"),
        ],
    )
    write_config_rows(
        admin,
        "payment-terms",
        [
            config_row(payment_terms_id="PT-NET30", terms_code="NET30", terms_name="Net 30", due_days="30", discount_days="", discount_percent="", status="Active")
        ],
    )

    valid_preview = vendors.preview_create(
        VendorCreateRequest(
            vendor_number="V-100",
            vendor_name="Valid Vendor",
            vendor_type="Services",
            payment_terms="NET30",
            default_currency="USD",
        )
    )
    invalid_preview = vendors.preview_create(
        VendorCreateRequest(
            vendor_number="V-200",
            vendor_name="Invalid Vendor",
            vendor_type="Services",
            payment_terms="Net 60",
            default_currency="EUR",
        )
    )

    assert valid_preview["validation"]["valid"] is True
    error_codes = {error["code"] for error in invalid_preview["validation"]["errors"]}
    assert "inactive_or_unconfigured_currency" in error_codes
    assert "inactive_or_unconfigured_payment_terms" in error_codes
