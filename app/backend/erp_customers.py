"""Accounts Receivable Customer Management workflow service."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_workflow import (
    ERP_DATA_ROOT,
    WORKFLOW_OPERATIONS_PATH,
    WorkflowContext,
    append_audit_event,
    build_commit_response,
    build_preview_response,
    create_audit_event,
    enforce_confirm_generation_header,
    normalize_timestamp,
    read_erp_csv,
    validation_error,
    write_erp_csv,
)

CUSTOMER_FIELDS = [
    "customer_id",
    "customer_number",
    "customer_name",
    "customer_type",
    "tax_id",
    "payment_terms",
    "default_currency",
    "credit_limit",
    "status",
    "billing_address_line1",
    "billing_address_line2",
    "billing_city",
    "billing_state",
    "billing_postal_code",
    "billing_country",
    "shipping_address_line1",
    "shipping_address_line2",
    "shipping_city",
    "shipping_state",
    "shipping_postal_code",
    "shipping_country",
    "contact_name",
    "contact_email",
    "contact_phone",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

CUSTOMER_STATUSES = {"Draft", "Active", "Credit Hold", "Blocked", "Inactive"}
INVOICE_ELIGIBLE_STATUSES = {"Active"}
ALLOWED_STATUS_TRANSITIONS = {
    "Draft": {"Active", "Inactive"},
    "Active": {"Credit Hold", "Blocked", "Inactive"},
    "Credit Hold": {"Active", "Blocked", "Inactive"},
    "Blocked": {"Credit Hold", "Inactive"},
    "Inactive": set(),
}
DEFAULT_ACTOR = "erp.user@example.com"
SOURCE_WORKFLOW = "Customer Management"
NUMBERING_SEQUENCE_CODE = "CUSTOMER"
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
ZERO_MONEY = Decimal("0.00")


class CustomerCreateRequest(BaseModel):
    customer_number: str = ""
    customer_name: str = ""
    customer_type: str = "Commercial"
    tax_id: str = ""
    payment_terms: str = "Net 30"
    default_currency: str = "USD"
    credit_limit: str = "0.00"
    status: str = "Draft"
    billing_address_line1: str = ""
    billing_address_line2: str = ""
    billing_city: str = ""
    billing_state: str = ""
    billing_postal_code: str = ""
    billing_country: str = "US"
    shipping_address_line1: str = ""
    shipping_address_line2: str = ""
    shipping_city: str = ""
    shipping_state: str = ""
    shipping_postal_code: str = ""
    shipping_country: str = ""
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    actor: str = DEFAULT_ACTOR


class CustomerUpdateRequest(BaseModel):
    customer_name: str = ""
    customer_type: str = "Commercial"
    tax_id: str = ""
    payment_terms: str = "Net 30"
    default_currency: str = "USD"
    credit_limit: str = "0.00"
    billing_address_line1: str = ""
    billing_address_line2: str = ""
    billing_city: str = ""
    billing_state: str = ""
    billing_postal_code: str = ""
    billing_country: str = "US"
    shipping_address_line1: str = ""
    shipping_address_line2: str = ""
    shipping_city: str = ""
    shipping_state: str = ""
    shipping_postal_code: str = ""
    shipping_country: str = ""
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    actor: str = DEFAULT_ACTOR


class CustomerStatusRequest(BaseModel):
    status: str
    actor: str = DEFAULT_ACTOR


class CustomerManagementService:
    def __init__(
        self,
        *,
        customers_path: Path = ERP_DATA_ROOT / "customers.csv",
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.customers_path = customers_path
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=customers_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_customers_file(self) -> None:
        if not self.customers_path.exists():
            write_erp_csv(self.customers_path, [], CUSTOMER_FIELDS)

    def list_customers(self) -> list[dict[str, Any]]:
        self.ensure_customers_file()
        return [self._from_csv(row) for row in read_erp_csv(self.customers_path)]

    def is_customer_invoice_eligible(self, customer_id_or_number: str) -> bool:
        customer = self._find_by_id_or_number(self.list_customers(), customer_id_or_number)
        return bool(customer and customer["status"] in INVOICE_ELIGIBLE_STATUSES)

    def is_customer_on_credit_hold(self, customer_id_or_number: str) -> bool:
        customer = self._find_by_id_or_number(self.list_customers(), customer_id_or_number)
        return bool(customer and customer["status"] == "Credit Hold")

    def customer_balance_summary(self, customer_id_or_number: str) -> dict[str, Any]:
        customer = self._find_by_id_or_number(self.list_customers(), customer_id_or_number)
        return self._balance_summary(customer)

    def preview_create(self, request: CustomerCreateRequest) -> dict[str, Any]:
        customers = self._read_customers_without_mutation()
        record = self._new_record(request)
        return self._preview(
            action="CREATE_CUSTOMER",
            record=record,
            request_summary=self._create_request_summary(request),
            validation_errors=self._validate_create(record, customers),
        )

    def commit_create(
        self,
        request: CustomerCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_CUSTOMER")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        customers = self.list_customers()
        timestamp = normalize_timestamp()
        customer = preview["preview"]["customer"]
        context = self._context("CREATE_CUSTOMER", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=customer["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                **self._audit_result_summary(customer),
                "numbering_sequence_code": preview["preview"].get("numbering_sequence", {}).get("sequence_code", ""),
                "generated_document_number": preview["preview"].get("numbering_sequence", {}).get("document_number", ""),
                "currency_validation_source": preview["preview"].get("currency_validation", {}).get("source", ""),
                "payment_terms_source": preview["preview"].get("payment_terms_metadata", {}).get("source", ""),
            },
            timestamp=timestamp,
        )
        record = {
            **customer,
            "created_at": timestamp,
            "created_by": request.actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._write_customers([*customers, record])
        numbering = self._consume_numbering_sequence(preview, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"customer": self._from_csv(self._to_csv(record)), "numbering_sequence": numbering},
        )

    def preview_update(self, customer_id: str, request: CustomerUpdateRequest) -> dict[str, Any]:
        customers = self._read_customers_without_mutation()
        current = self._find_customer(customers, customer_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Customer not found: {customer_id}")
        record = {
            **current,
            "customer_name": request.customer_name.strip(),
            "customer_type": request.customer_type.strip(),
            "tax_id": request.tax_id.strip(),
            "payment_terms": request.payment_terms.strip(),
            "default_currency": request.default_currency.strip().upper(),
            "credit_limit": self._normalize_money(request.credit_limit),
            "billing_address_line1": request.billing_address_line1.strip(),
            "billing_address_line2": request.billing_address_line2.strip(),
            "billing_city": request.billing_city.strip(),
            "billing_state": request.billing_state.strip(),
            "billing_postal_code": request.billing_postal_code.strip(),
            "billing_country": request.billing_country.strip(),
            "shipping_address_line1": request.shipping_address_line1.strip(),
            "shipping_address_line2": request.shipping_address_line2.strip(),
            "shipping_city": request.shipping_city.strip(),
            "shipping_state": request.shipping_state.strip(),
            "shipping_postal_code": request.shipping_postal_code.strip(),
            "shipping_country": request.shipping_country.strip(),
            "contact_name": request.contact_name.strip(),
            "contact_email": request.contact_email.strip(),
            "contact_phone": request.contact_phone.strip(),
            "_credit_limit_valid": self._parse_money(request.credit_limit) is not None,
        }
        return self._preview(
            action="UPDATE_CUSTOMER",
            record=record,
            status_before=current["status"],
            request_summary={
                "customer_id": customer_id,
                **request.model_dump(),
                "default_currency": record["default_currency"],
                "credit_limit": record["credit_limit"],
            },
            validation_errors=self._validate_update(record),
        )

    def commit_update(
        self,
        customer_id: str,
        request: CustomerUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_CUSTOMER")
        preview = self.preview_update(customer_id, request)
        self._raise_for_invalid_preview(preview)

        customers = self.list_customers()
        current = self._find_customer(customers, customer_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Customer not found: {customer_id}")
        timestamp = normalize_timestamp()
        customer = preview["preview"]["customer"]
        context = self._context("UPDATE_CUSTOMER", customer_id)
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=customer["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._audit_result_summary(customer),
            timestamp=timestamp,
        )
        updated = {
            **customer,
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_customer(customers, customer_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"customer": self._from_csv(self._to_csv(updated))},
        )

    def preview_status_change(self, customer_id: str, request: CustomerStatusRequest) -> dict[str, Any]:
        customers = self._read_customers_without_mutation()
        current = self._find_customer(customers, customer_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Customer not found: {customer_id}")
        target_status = request.status.strip()
        record = {**current, "status": target_status}
        return self._preview(
            action="CHANGE_CUSTOMER_STATUS",
            record=record,
            status_before=current["status"],
            request_summary={"customer_id": customer_id, **request.model_dump()},
            validation_errors=self._validate_status_change(current, target_status),
        )

    def commit_status_change(
        self,
        customer_id: str,
        request: CustomerStatusRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CHANGE_CUSTOMER_STATUS")
        preview = self.preview_status_change(customer_id, request)
        self._raise_for_invalid_preview(preview)

        customers = self.list_customers()
        current = self._find_customer(customers, customer_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Customer not found: {customer_id}")
        timestamp = normalize_timestamp()
        customer = preview["preview"]["customer"]
        context = self._context("CHANGE_CUSTOMER_STATUS", customer_id)
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=customer["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._audit_result_summary(customer),
            timestamp=timestamp,
        )
        updated = {
            **customer,
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_customer(customers, customer_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"customer": self._from_csv(self._to_csv(updated))},
        )

    def _read_customers_without_mutation(self) -> list[dict[str, Any]]:
        if not self.customers_path.exists():
            return []
        return [self._from_csv(row) for row in read_erp_csv(self.customers_path)]

    def _write_customers(self, customers: list[dict[str, Any]]) -> None:
        write_erp_csv(self.customers_path, [self._to_csv(customer) for customer in customers], CUSTOMER_FIELDS)

    def _replace_customer(self, customers: list[dict[str, Any]], customer_id: str, record: dict[str, Any]) -> None:
        next_customers = [record if customer["customer_id"] == customer_id else customer for customer in customers]
        self._write_customers(next_customers)

    def _find_customer(self, customers: list[dict[str, Any]], customer_id: str) -> dict[str, Any] | None:
        return next((customer for customer in customers if customer["customer_id"] == customer_id), None)

    def _find_by_number(self, customers: list[dict[str, Any]], customer_number: str) -> dict[str, Any] | None:
        normalized_number = customer_number.strip().lower()
        return next(
            (customer for customer in customers if customer["customer_number"].lower() == normalized_number),
            None,
        )

    def _find_by_id_or_number(
        self,
        customers: list[dict[str, Any]],
        customer_id_or_number: str,
    ) -> dict[str, Any] | None:
        lookup = customer_id_or_number.strip().lower()
        if not lookup:
            return None
        return next(
            (
                customer
                for customer in customers
                if customer["customer_id"].lower() == lookup or customer["customer_number"].lower() == lookup
            ),
            None,
        )

    def _new_record(self, request: CustomerCreateRequest) -> dict[str, Any]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.customer_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="Accounts Receivable",
            document_type="Customer",
        )
        customer_number = numbering["document_number"]
        status = request.status.strip() or "Draft"
        credit_limit = self._normalize_money(request.credit_limit)
        billing_country = request.billing_country.strip()
        shipping_country = request.shipping_country.strip() or billing_country
        record = {
            "customer_id": self._customer_id(customer_number),
            "customer_number": customer_number,
            "customer_name": request.customer_name.strip(),
            "customer_type": request.customer_type.strip(),
            "tax_id": request.tax_id.strip(),
            "payment_terms": request.payment_terms.strip(),
            "default_currency": request.default_currency.strip().upper(),
            "credit_limit": credit_limit,
            "status": status,
            "billing_address_line1": request.billing_address_line1.strip(),
            "billing_address_line2": request.billing_address_line2.strip(),
            "billing_city": request.billing_city.strip(),
            "billing_state": request.billing_state.strip(),
            "billing_postal_code": request.billing_postal_code.strip(),
            "billing_country": billing_country,
            "shipping_address_line1": request.shipping_address_line1.strip(),
            "shipping_address_line2": request.shipping_address_line2.strip(),
            "shipping_city": request.shipping_city.strip(),
            "shipping_state": request.shipping_state.strip(),
            "shipping_postal_code": request.shipping_postal_code.strip(),
            "shipping_country": shipping_country,
            "contact_name": request.contact_name.strip(),
            "contact_email": request.contact_email.strip(),
            "contact_phone": request.contact_phone.strip(),
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
            "_credit_limit_valid": self._parse_money(request.credit_limit) is not None,
        }
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        record["_payment_terms_metadata"] = self.config_resolver_service.payment_terms_metadata(record["payment_terms"])
        record["_currency_validation"] = self.config_resolver_service.currency_validation_metadata(record["default_currency"])
        return record

    def _validate_create(
        self,
        record: dict[str, Any],
        customers: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_required_fields(record)
        errors.extend(self._validate_status(record["status"]))
        errors.extend(self._validate_currency(record["default_currency"]))
        errors.extend(self.config_resolver_service.validate_active_payment_terms(record["payment_terms"]))
        errors.extend(self._validate_credit_limit(record))
        errors.extend(self._validate_email(record["contact_email"]))
        if record["customer_number"] and self._find_by_number(customers, record["customer_number"]):
            errors.append(
                validation_error(
                    field="customer_number",
                    code="duplicate",
                    message="Customer number must be unique.",
                    value=record["customer_number"],
                )
            )
        return errors

    def _validate_update(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = self._validate_required_fields(record)
        errors.extend(self._validate_currency(record["default_currency"]))
        errors.extend(self.config_resolver_service.validate_active_payment_terms(record["payment_terms"]))
        errors.extend(self._validate_credit_limit(record))
        errors.extend(self._validate_email(record["contact_email"]))
        return errors

    def _validate_required_fields(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in [
            "customer_number",
            "customer_name",
            "customer_type",
            "payment_terms",
            "default_currency",
            "billing_country",
        ]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        return errors

    def _validate_status(self, status: str) -> list[dict[str, Any]]:
        if status not in CUSTOMER_STATUSES:
            return [
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Active, Credit Hold, Blocked, or Inactive.",
                    value=status,
                )
            ]
        return []

    def _validate_currency(self, currency: str) -> list[dict[str, Any]]:
        if not currency or not CURRENCY_PATTERN.match(currency):
            return [
                validation_error(
                    field="default_currency",
                    code="invalid_currency",
                    message="Default currency must be a three-letter ISO currency code.",
                    value=currency,
                )
            ]
        return self.config_resolver_service.validate_active_currency(currency, field="default_currency")

    def _validate_credit_limit(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        credit_limit = self._parse_money(record.get("credit_limit", ""))
        if not record.get("_credit_limit_valid", True) or credit_limit is None:
            return [
                validation_error(
                    field="credit_limit",
                    code="invalid_money",
                    message="Credit limit must be a valid money amount.",
                    value=record.get("credit_limit", ""),
                )
            ]
        if credit_limit < ZERO_MONEY:
            return [
                validation_error(
                    field="credit_limit",
                    code="negative_credit_limit",
                    message="Credit limit must be greater than or equal to zero.",
                    value=record.get("credit_limit", ""),
                )
            ]
        return []

    def _validate_email(self, email: str) -> list[dict[str, Any]]:
        if not email or EMAIL_PATTERN.match(email):
            return []
        return [
            validation_error(
                field="contact_email",
                code="invalid_email",
                message="Contact email must be a valid email address when supplied.",
                value=email,
            )
        ]

    def _validate_status_change(
        self,
        current: dict[str, Any],
        target_status: str,
    ) -> list[dict[str, Any]]:
        errors = self._validate_status(target_status)
        current_status = current["status"]
        if target_status == current_status:
            errors.append(
                validation_error(
                    field="status",
                    code="no_change",
                    message="Target status must differ from current status.",
                    value=target_status,
                )
            )
        if errors:
            return errors
        if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
            message = f"Cannot transition customer from {current_status} to {target_status}."
            if current_status == "Inactive" and target_status == "Active":
                message = "Inactive customers require a future explicit reactivation workflow before returning to Active."
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message=message,
                    value=target_status,
                )
            )
        return errors

    def _preview(
        self,
        *,
        action: str,
        record: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        customer = self._public_record(record)
        status_after = customer["status"]
        return build_preview_response(
            context=self._context(action, customer["customer_id"]),
            request_summary=request_summary,
            preview_payload={
                "customer": customer,
                "status_before": status_before,
                "status_after": status_after,
                "invoice_eligible_after_commit": status_after in INVOICE_ELIGIBLE_STATUSES,
                "credit_hold_after_commit": status_after == "Credit Hold",
                "balance_summary": self._balance_summary(customer),
                "numbering_sequence": record.get("_numbering_sequence", {}),
                "currency_validation": record.get("_currency_validation", {}),
                "payment_terms_metadata": record.get("_payment_terms_metadata", {}),
                "module_setting_applied": self.config_resolver_service.module_setting_applied(
                    "Accounts Receivable",
                    "require_credit_hold_override",
                    default=False,
                ),
            },
            impact_summary={
                "records_to_write": 1 if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def _consume_numbering_sequence(
        self,
        preview: dict[str, Any],
        actor: str,
        operation_id: str,
    ) -> dict[str, Any]:
        numbering = preview["preview"].get("numbering_sequence", {})
        if numbering.get("source") != "sequence":
            return {"consumed": False, "source": numbering.get("source", "manual")}
        return self.config_resolver_service.consume_next_document_number_on_commit(
            sequence_code=numbering.get("sequence_code", NUMBERING_SEQUENCE_CODE),
            expected_document_number=numbering.get("document_number", ""),
            actor=actor,
            operation_id=operation_id,
            source_workflow=SOURCE_WORKFLOW,
        )

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Accounts Receivable",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="customer",
            record_id=record_id,
        )

    def _customer_id(self, customer_number: str) -> str:
        safe_number = "".join(ch if ch.isalnum() else "-" for ch in customer_number.upper()).strip("-")
        return f"CUST-{safe_number or 'CUSTOMER'}"

    def _create_request_summary(self, request: CustomerCreateRequest) -> dict[str, Any]:
        summary = request.model_dump()
        summary["default_currency"] = request.default_currency.strip().upper()
        summary["credit_limit"] = self._normalize_money(request.credit_limit)
        return summary

    def _audit_result_summary(self, customer: dict[str, Any]) -> dict[str, Any]:
        return {
            "customer_number": customer["customer_number"],
            "customer_name": customer["customer_name"],
            "customer_type": customer["customer_type"],
            "default_currency": customer["default_currency"],
            "credit_limit": customer["credit_limit"],
            "status": customer["status"],
            "invoice_eligible": customer["status"] in INVOICE_ELIGIBLE_STATUSES,
        }

    def _balance_summary(self, customer: dict[str, Any] | None) -> dict[str, Any]:
        return {
            "customer_id": customer["customer_id"] if customer else "",
            "customer_number": customer["customer_number"] if customer else "",
            "open_balance": "0.00",
            "unapplied_cash": "0.00",
            "last_activity_date": "",
            "source": "customer_management_scaffold",
        }

    def _public_record(self, record: dict[str, Any]) -> dict[str, Any]:
        return {field: record.get(field, "") for field in CUSTOMER_FIELDS} | {
            "invoice_eligible": record.get("status") in INVOICE_ELIGIBLE_STATUSES,
            "credit_hold": record.get("status") == "Credit Hold",
            "balance_summary": self._balance_summary(record),
        }

    def _from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = {field: row.get(field, "") for field in CUSTOMER_FIELDS}
        normalized["default_currency"] = normalized["default_currency"].upper()
        normalized["invoice_eligible"] = normalized["status"] in INVOICE_ELIGIBLE_STATUSES
        normalized["credit_hold"] = normalized["status"] == "Credit Hold"
        normalized["balance_summary"] = self._balance_summary(normalized)
        return normalized

    def _to_csv(self, customer: dict[str, Any]) -> dict[str, str]:
        return {field: str(customer.get(field, "")) for field in CUSTOMER_FIELDS}

    def _parse_money(self, value: str | Decimal | int | float | None) -> Decimal | None:
        try:
            if value is None or str(value).strip() == "":
                return None
            return Decimal(str(value).strip()).quantize(ZERO_MONEY)
        except (InvalidOperation, ValueError):
            return None

    def _normalize_money(self, value: str | Decimal | int | float | None) -> str:
        parsed = self._parse_money(value)
        if parsed is None:
            return str(value or "").strip()
        return format(parsed, "f")
