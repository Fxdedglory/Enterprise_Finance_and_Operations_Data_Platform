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
from app.backend.erp_purchase_requisitions import (
    PurchaseRequisitionCreateRequest,
    PurchaseRequisitionLineRequest,
    PurchaseRequisitionsService,
)
from app.backend.erp_vendors import VendorCreateRequest, VendorManagementService
from app.backend.erp_workflow import (
    read_erp_csv,
    read_workflow_operations,
    write_erp_csv,
    write_erp_json,
)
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
    requisition_service = PurchaseRequisitionsService(
        requisitions_path=data_root / "requisitions.csv",
        lines_path=data_root / "requisition_lines.csv",
        accounts_service=accounts_service,
        vendor_management_service=vendor_service,
        config_resolver_service=resolver,
        workflow_operations_path=operations_path,
    )
    monkeypatch.setattr(backend_main, "admin_config_service", admin_service)
    monkeypatch.setattr(backend_main, "config_resolver_service", resolver)
    monkeypatch.setattr(backend_main, "journal_entries_service", journal_service)
    monkeypatch.setattr(backend_main, "vendor_management_service", vendor_service)
    monkeypatch.setattr(backend_main, "purchase_requisitions_service", requisition_service)
    yield {
        "admin": admin_service,
        "resolver": resolver,
        "accounts": accounts_service,
        "periods": periods_service,
        "journals": journal_service,
        "vendors": vendor_service,
        "requisitions": requisition_service,
        "data_root": data_root,
        "operations_path": operations_path,
    }


def write_config_rows(admin: AdminConfigService, slug: str, rows: list[dict[str, Any]]) -> None:
    definition = CONFIG_DEFINITIONS[slug]
    if definition.storage == "json":
        write_erp_json(admin.data_root / definition.path_name, rows)
        return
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


def seed_vendor_numbering(admin: AdminConfigService, *, next_number: str = "7", status: str = "Active") -> None:
    write_config_rows(
        admin,
        "numbering-sequences",
        [
            config_row(
                numbering_sequence_id="SEQ-VENDOR",
                sequence_code="VENDOR",
                module="Accounts Payable",
                document_type="Vendor",
                prefix="V-",
                next_number=next_number,
                padding="3",
                status=status,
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


def requisition_request(requisition_number: str = "PR-APP-001") -> PurchaseRequisitionCreateRequest:
    return PurchaseRequisitionCreateRequest(
        requisition_number=requisition_number,
        requester="Jordan Buyer",
        department="Operations",
        cost_center="OPS",
        requested_date="2026-01-15",
        needed_by_date="2026-01-31",
        preferred_vendor_id="",
        business_justification="Resolver approval metadata test.",
        currency="USD",
        actor="buyer@example.com",
        lines=[
            PurchaseRequisitionLineRequest(
                item_description="Managed services",
                category="Services",
                quantity="1",
                unit_price="1500.00",
                line_amount="1500.00",
                department="Operations",
            )
        ],
    )


def test_resolver_empty_endpoints_are_read_only(resolver_services: dict[str, Any]) -> None:
    client = TestClient(app)
    endpoints = [
        "/api/erp/admin/config-resolvers/currencies",
        "/api/erp/admin/config-resolvers/payment-terms",
        "/api/erp/admin/config-resolvers/payment-terms/due-date?payment_terms=Manual&document_date=2026-01-01",
        "/api/erp/admin/config-resolvers/tax-codes",
        "/api/erp/admin/config-resolvers/tax-calculation?tax_code=Manual&taxable_amount=100.00",
        "/api/erp/admin/config-resolvers/reason-codes",
        "/api/erp/admin/config-resolvers/reason-code-source?module=Inventory&workflow=Inventory%20Transactions&reason_code=MANUAL",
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
    assert "inactive_currency" in error_codes
    assert "inactive_or_unconfigured_payment_terms" in error_codes


def test_empty_configuration_preserves_manual_fallbacks(
    resolver_services: dict[str, Any],
) -> None:
    resolver: ERPConfigurationResolverService = resolver_services["resolver"]

    assert resolver.validate_active_currency("USD") == []
    assert resolver.validate_active_payment_terms("Manual") == []
    assert resolver.validate_active_tax_code("MANUAL") == []
    assert (
        resolver.validate_active_reason_code(
            "MANUAL",
            module="Inventory",
            workflow="Inventory Transactions",
            reason_type="Adjustment",
        )
        == []
    )

    module_setting = resolver.module_setting_lookup("Inventory", "allow_negative_stock", default="warehouse")
    tax_preview = resolver.tax_calculation_preview("MANUAL", "100.00", supplied_tax_amount="8.25")

    assert module_setting["source"] == "default"
    assert module_setting["effective_value"] == "warehouse"
    assert tax_preview["valid"] is True
    assert tax_preview["calculation_basis"] == "manual_tax_amount"
    assert tax_preview["calculated_tax_amount"] == ""
    assert read_workflow_operations(resolver_services["operations_path"]) == []


def test_payment_tax_reason_and_module_setting_resolvers(
    resolver_services: dict[str, Any],
) -> None:
    admin: AdminConfigService = resolver_services["admin"]
    resolver: ERPConfigurationResolverService = resolver_services["resolver"]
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
        "tax-codes",
        [
            config_row(tax_code_id="TAX-STD", tax_code="TX10", tax_name="Standard Tax", tax_rate="10", tax_type="Sales", status="Active"),
            config_row(tax_code_id="TAX-OLD", tax_code="OLD", tax_name="Old Tax", tax_rate="5", tax_type="Sales", status="Inactive"),
        ],
    )
    write_config_rows(
        admin,
        "reason-codes",
        [
            config_row(reason_code_id="RC-ADJ", reason_code="ADJ", reason_name="Adjustment", module="Inventory", workflow="Inventory Transactions", reason_type="Adjustment", status="Active"),
            config_row(reason_code_id="RC-OLD", reason_code="OLD", reason_name="Old", module="Inventory", workflow="Inventory Transactions", reason_type="Adjustment", status="Retired"),
        ],
    )
    write_config_rows(
        admin,
        "module-settings",
        [
            config_row(
                setting_id="SET-NEG-STOCK",
                module="Inventory",
                setting_key="allow_negative_stock",
                setting_value="false",
                setting_type="boolean",
                status="Active",
            )
        ],
    )

    terms = resolver.payment_terms_metadata("NET30", document_date="2026-01-15", due_date="2026-03-01")
    tax = resolver.tax_calculation_preview("TX10", "125.00", supplied_tax_amount="12.00")
    reason = resolver.reason_code_source(
        "ADJ",
        module="Inventory",
        workflow="Inventory Transactions",
        reason_type="Adjustment",
    )
    setting = resolver.module_setting_lookup("Inventory", "allow_negative_stock", default="warehouse")

    assert terms["source"] == "configured"
    assert terms["due_days"] == "30"
    assert terms["due_date_suggestion"] == "2026-02-14"
    assert terms["would_override_supplied_due_date"] is False
    assert tax["source"] == "configured"
    assert tax["normalized_tax_rate"] == "0.10"
    assert tax["calculated_tax_amount"] == "12.50"
    assert tax["tax_amount_difference"] == "-0.50"
    assert tax["would_override_supplied_tax_amount"] is False
    assert reason["source"] == "configured"
    assert setting["source"] == "configured"
    assert setting["effective_value"] == "false"
    assert resolver.validate_active_payment_terms("OLD")[0]["code"] == "inactive_payment_terms"
    assert resolver.validate_active_payment_terms("UNKNOWN")[0]["code"] == "inactive_or_unconfigured_payment_terms"
    assert resolver.validate_active_tax_code("OLD")[0]["code"] == "inactive_tax_code"
    assert resolver.validate_active_tax_code("UNKNOWN")[0]["code"] == "unconfigured_tax_code"
    assert (
        resolver.validate_active_reason_code(
            "OLD",
            module="Inventory",
            workflow="Inventory Transactions",
            reason_type="Adjustment",
        )[0]["code"]
        == "inactive_reason_code"
    )
    assert (
        resolver.validate_active_reason_code(
            "UNKNOWN",
            module="Inventory",
            workflow="Inventory Transactions",
            reason_type="Adjustment",
        )[0]["code"]
        == "unconfigured_reason_code"
    )

    client = TestClient(app)
    due_date = client.get(
        "/api/erp/admin/config-resolvers/payment-terms/due-date?payment_terms=NET30&document_date=2026-01-15"
    )
    tax_response = client.get(
        "/api/erp/admin/config-resolvers/tax-calculation?tax_code=TX10&taxable_amount=125.00&supplied_tax_amount=12.00"
    )
    reason_response = client.get(
        "/api/erp/admin/config-resolvers/reason-code-source?module=Inventory&workflow=Inventory%20Transactions&reason_type=Adjustment&reason_code=ADJ"
    )
    setting_response = client.get(
        "/api/erp/admin/config-resolvers/module-setting?module=Inventory&setting_key=allow_negative_stock&default=warehouse"
    )

    assert due_date.status_code == 200
    assert due_date.json()["payment_terms_metadata"]["due_date_suggestion"] == "2026-02-14"
    assert tax_response.status_code == 200
    assert tax_response.json()["tax_calculation"]["calculated_tax_amount"] == "12.50"
    assert reason_response.status_code == 200
    assert reason_response.json()["reason_code_source"]["source"] == "configured"
    assert setting_response.status_code == 200
    assert setting_response.json()["module_setting"]["effective_value"] == "false"
    assert read_workflow_operations(resolver_services["operations_path"]) == []


def test_vendor_numbering_sequence_preview_commit_manual_and_failed_create(
    resolver_services: dict[str, Any],
) -> None:
    admin: AdminConfigService = resolver_services["admin"]
    vendors: VendorManagementService = resolver_services["vendors"]
    write_config_rows(
        admin,
        "currencies",
        [
            config_row(currency_id="CUR-USD", currency_code="USD", currency_name="US Dollar", decimal_places="2", status="Active")
        ],
    )
    write_config_rows(
        admin,
        "payment-terms",
        [
            config_row(payment_terms_id="PT-NET30", terms_code="NET30", terms_name="Net 30", due_days="30", discount_days="", discount_percent="", status="Active")
        ],
    )
    seed_vendor_numbering(admin, next_number="7")

    create_request = VendorCreateRequest(
        vendor_number="",
        vendor_name="Sequenced Vendor",
        vendor_type="Supplier",
        payment_terms="NET30",
        default_currency="USD",
        status="Active",
    )
    preview = vendors.preview_create(create_request)
    assert preview["preview"]["vendor"]["vendor_number"] == "V-007"
    assert preview["preview"]["numbering_sequence"]["source"] == "sequence"
    assert preview["preview"]["payment_terms_metadata"]["source"] == "configured"
    assert preview["preview"]["currency_validation"]["source"] == "configured"
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "7"

    commit = vendors.commit_create(create_request, confirmation_header="true")
    sequence_rows = read_erp_csv(admin.data_root / "numbering_sequences.csv")
    assert commit["result_summary"]["vendor"]["vendor_number"] == "V-007"
    assert commit["result_summary"]["numbering_sequence"]["consumed"] is True
    assert sequence_rows[0]["next_number"] == "8"
    operations = read_workflow_operations(resolver_services["operations_path"])
    assert operations[-1]["result_summary"]["numbering_sequence_code"] == "VENDOR"
    assert operations[-1]["result_summary"]["generated_document_number"] == "V-007"
    assert operations[-1]["result_summary"]["currency_validation_source"] == "configured"
    assert operations[-1]["result_summary"]["payment_terms_source"] == "configured"

    with pytest.raises(HTTPException):
        vendors.commit_create(
            VendorCreateRequest(
                vendor_number="",
                vendor_name="",
                vendor_type="Supplier",
                payment_terms="NET30",
                default_currency="USD",
            ),
            confirmation_header="true",
        )
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "8"

    manual_commit = vendors.commit_create(
        VendorCreateRequest(
            vendor_number="V-MANUAL",
            vendor_name="Manual Vendor",
            vendor_type="Supplier",
            payment_terms="NET30",
            default_currency="USD",
        ),
        confirmation_header="true",
    )
    assert manual_commit["result_summary"]["numbering_sequence"]["consumed"] is False
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "8"

    with pytest.raises(HTTPException):
        vendors.commit_create(
            VendorCreateRequest(
                vendor_number="V-007",
                vendor_name="Duplicate Vendor",
                vendor_type="Supplier",
                payment_terms="NET30",
                default_currency="USD",
            ),
            confirmation_header="true",
        )
    assert read_erp_csv(admin.data_root / "numbering_sequences.csv")[0]["next_number"] == "8"


def test_purchase_requisition_preview_and_audit_include_approval_rule_metadata(
    resolver_services: dict[str, Any],
) -> None:
    admin: AdminConfigService = resolver_services["admin"]
    requisitions: PurchaseRequisitionsService = resolver_services["requisitions"]
    write_config_rows(
        admin,
        "approval-rules",
        [
            config_row(approval_rule_id="APR-PR-LOW", rule_code="PR_LOW", rule_name="Low", module="Procurement", workflow="Purchase Requisitions", threshold_amount="0.00", currency="USD", approver_role="Buyer Manager", status="Active", effective_date="", retired_date=""),
            config_row(approval_rule_id="APR-PR-HIGH", rule_code="PR_HIGH", rule_name="High", module="Procurement", workflow="Purchase Requisitions", threshold_amount="1000.00", currency="USD", approver_role="Procurement Director", status="Active", effective_date="", retired_date=""),
        ],
    )

    preview = requisitions.preview_create(requisition_request())

    assert preview["validation"]["valid"] is True
    assert preview["preview"]["approval_rule_applied"]["rule_code"] == "PR_HIGH"
    assert preview["preview"]["approval_rule_applied"]["threshold_amount"] == "1000.00"
    assert preview["preview"]["approval_rule_applied"]["approver_role"] == "Procurement Director"

    requisitions.commit_create(requisition_request(), confirmation_header="true")
    operations = read_workflow_operations(resolver_services["operations_path"])
    assert operations[-1]["result_summary"]["approval_rule_applied"] == "PR_HIGH"
