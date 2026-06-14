"""Accounts Payable Vendor Management workflow service."""

from __future__ import annotations

import re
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

VENDOR_FIELDS = [
    "vendor_id",
    "vendor_number",
    "vendor_name",
    "vendor_type",
    "tax_id",
    "payment_terms",
    "default_currency",
    "status",
    "address_line1",
    "address_line2",
    "city",
    "state",
    "postal_code",
    "country",
    "contact_name",
    "contact_email",
    "contact_phone",
    "banking_reference",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

VENDOR_STATUSES = {"Draft", "Active", "On Hold", "Blocked", "Inactive"}
TRANSACTION_ELIGIBLE_STATUSES = {"Active"}
ALLOWED_STATUS_TRANSITIONS = {
    "Draft": {"Active", "Inactive"},
    "Active": {"On Hold", "Blocked", "Inactive"},
    "On Hold": {"Active", "Blocked", "Inactive"},
    "Blocked": {"On Hold", "Inactive"},
    "Inactive": set(),
}
DEFAULT_ACTOR = "erp.user@example.com"
SOURCE_WORKFLOW = "Vendor Management"
NUMBERING_SEQUENCE_CODE = "VENDOR"
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")


class VendorCreateRequest(BaseModel):
    vendor_number: str = ""
    vendor_name: str = ""
    vendor_type: str = ""
    tax_id: str = ""
    payment_terms: str = ""
    default_currency: str = "USD"
    status: str = "Draft"
    address_line1: str = ""
    address_line2: str = ""
    city: str = ""
    state: str = ""
    postal_code: str = ""
    country: str = "US"
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    banking_reference: str = ""
    actor: str = DEFAULT_ACTOR


class VendorUpdateRequest(BaseModel):
    vendor_name: str = ""
    vendor_type: str = ""
    tax_id: str = ""
    payment_terms: str = ""
    default_currency: str = "USD"
    address_line1: str = ""
    address_line2: str = ""
    city: str = ""
    state: str = ""
    postal_code: str = ""
    country: str = "US"
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    banking_reference: str = ""
    actor: str = DEFAULT_ACTOR


class VendorStatusRequest(BaseModel):
    status: str
    actor: str = DEFAULT_ACTOR


class VendorManagementService:
    def __init__(
        self,
        *,
        vendors_path: Path = ERP_DATA_ROOT / "vendors.csv",
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.vendors_path = vendors_path
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=vendors_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_vendors_file(self) -> None:
        if not self.vendors_path.exists():
            write_erp_csv(self.vendors_path, [], VENDOR_FIELDS)

    def list_vendors(self) -> list[dict[str, Any]]:
        self.ensure_vendors_file()
        return [self._from_csv(row) for row in read_erp_csv(self.vendors_path)]

    def is_vendor_transaction_eligible(self, vendor_id_or_number: str) -> bool:
        lookup = vendor_id_or_number.strip().lower()
        if not lookup:
            return False
        vendor = next(
            (
                item
                for item in self.list_vendors()
                if item["vendor_id"].lower() == lookup or item["vendor_number"].lower() == lookup
            ),
            None,
        )
        return bool(vendor and vendor["status"] in TRANSACTION_ELIGIBLE_STATUSES)

    def preview_create(self, request: VendorCreateRequest) -> dict[str, Any]:
        vendors = self._read_vendors_without_mutation()
        record = self._new_record(request)
        return self._preview(
            action="CREATE_VENDOR",
            record=record,
            request_summary=self._create_request_summary(request),
            validation_errors=self._validate_create(record, vendors),
        )

    def commit_create(
        self,
        request: VendorCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_VENDOR")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        vendors = self.list_vendors()
        timestamp = normalize_timestamp()
        context = self._context("CREATE_VENDOR", preview["record_id"])
        result_summary = {
            "vendor_number": preview["preview"]["vendor"]["vendor_number"],
            "operation": "created",
            "transaction_eligible": preview["preview"]["transaction_eligible_after_commit"],
            "banking_reference_supplied": bool(preview["preview"]["vendor"]["banking_reference"]),
            "numbering_sequence_code": preview["preview"].get("numbering_sequence", {}).get("sequence_code", ""),
            "generated_document_number": preview["preview"].get("numbering_sequence", {}).get("document_number", ""),
            "currency_validation_source": preview["preview"].get("currency_validation", {}).get("source", ""),
            "payment_terms_source": preview["preview"].get("payment_terms_metadata", {}).get("source", ""),
        }
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=preview["preview"]["vendor"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        record = {
            **preview["preview"]["vendor"],
            "created_at": timestamp,
            "created_by": request.actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._write_vendors([*vendors, record])
        numbering = self._consume_numbering_sequence(preview, request.actor or DEFAULT_ACTOR, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"vendor": self._from_csv(self._to_csv(record)), "numbering_sequence": numbering},
        )

    def preview_update(self, vendor_id: str, request: VendorUpdateRequest) -> dict[str, Any]:
        vendors = self._read_vendors_without_mutation()
        current = self._find_vendor(vendors, vendor_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Vendor not found: {vendor_id}")
        record = {
            **current,
            "vendor_name": request.vendor_name.strip(),
            "vendor_type": request.vendor_type.strip(),
            "tax_id": request.tax_id.strip(),
            "payment_terms": request.payment_terms.strip(),
            "default_currency": request.default_currency.strip().upper(),
            "address_line1": request.address_line1.strip(),
            "address_line2": request.address_line2.strip(),
            "city": request.city.strip(),
            "state": request.state.strip(),
            "postal_code": request.postal_code.strip(),
            "country": request.country.strip(),
            "contact_name": request.contact_name.strip(),
            "contact_email": request.contact_email.strip(),
            "contact_phone": request.contact_phone.strip(),
            "banking_reference": request.banking_reference.strip(),
        }
        return self._preview(
            action="UPDATE_VENDOR",
            record=record,
            status_before=current["status"],
            request_summary={
                "vendor_id": vendor_id,
                **request.model_dump(),
                "default_currency": record["default_currency"],
                "banking_reference_changed": current["banking_reference"] != record["banking_reference"],
            },
            validation_errors=self._validate_update(record),
        )

    def commit_update(
        self,
        vendor_id: str,
        request: VendorUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_VENDOR")
        preview = self.preview_update(vendor_id, request)
        self._raise_for_invalid_preview(preview)

        vendors = self.list_vendors()
        current = self._find_vendor(vendors, vendor_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Vendor not found: {vendor_id}")
        timestamp = normalize_timestamp()
        context = self._context("UPDATE_VENDOR", vendor_id)
        banking_reference_changed = current["banking_reference"] != preview["preview"]["vendor"]["banking_reference"]
        result_summary = {
            "vendor_number": current["vendor_number"],
            "operation": "updated",
            "transaction_eligible": preview["preview"]["transaction_eligible_after_commit"],
            "banking_reference_changed": banking_reference_changed,
        }
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=preview["preview"]["vendor"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        updated = {
            **preview["preview"]["vendor"],
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_vendor(vendors, vendor_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"vendor": self._from_csv(self._to_csv(updated))},
        )

    def preview_status_change(self, vendor_id: str, request: VendorStatusRequest) -> dict[str, Any]:
        vendors = self._read_vendors_without_mutation()
        current = self._find_vendor(vendors, vendor_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Vendor not found: {vendor_id}")
        target_status = request.status.strip()
        record = {**current, "status": target_status}
        return self._preview(
            action="CHANGE_VENDOR_STATUS",
            record=record,
            status_before=current["status"],
            request_summary={"vendor_id": vendor_id, **request.model_dump()},
            validation_errors=self._validate_status_change(current, target_status),
        )

    def commit_status_change(
        self,
        vendor_id: str,
        request: VendorStatusRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CHANGE_VENDOR_STATUS")
        preview = self.preview_status_change(vendor_id, request)
        self._raise_for_invalid_preview(preview)

        vendors = self.list_vendors()
        current = self._find_vendor(vendors, vendor_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Vendor not found: {vendor_id}")
        timestamp = normalize_timestamp()
        context = self._context("CHANGE_VENDOR_STATUS", vendor_id)
        result_summary = {
            "vendor_number": current["vendor_number"],
            "operation": "status_changed",
            "status_after": preview["preview"]["vendor"]["status"],
            "transaction_eligible": preview["preview"]["transaction_eligible_after_commit"],
        }
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=preview["preview"]["vendor"]["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=result_summary,
            timestamp=timestamp,
        )
        updated = {
            **preview["preview"]["vendor"],
            "created_at": current["created_at"],
            "created_by": current["created_by"],
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_vendor(vendors, vendor_id, updated)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"vendor": self._from_csv(self._to_csv(updated))},
        )

    def _read_vendors_without_mutation(self) -> list[dict[str, Any]]:
        if not self.vendors_path.exists():
            return []
        return [self._from_csv(row) for row in read_erp_csv(self.vendors_path)]

    def _write_vendors(self, vendors: list[dict[str, Any]]) -> None:
        write_erp_csv(self.vendors_path, [self._to_csv(vendor) for vendor in vendors], VENDOR_FIELDS)

    def _replace_vendor(self, vendors: list[dict[str, Any]], vendor_id: str, record: dict[str, Any]) -> None:
        next_vendors = [record if vendor["vendor_id"] == vendor_id else vendor for vendor in vendors]
        self._write_vendors(next_vendors)

    def _find_vendor(self, vendors: list[dict[str, Any]], vendor_id: str) -> dict[str, Any] | None:
        return next((vendor for vendor in vendors if vendor["vendor_id"] == vendor_id), None)

    def _find_by_number(self, vendors: list[dict[str, Any]], vendor_number: str) -> dict[str, Any] | None:
        normalized_number = vendor_number.strip().lower()
        return next(
            (vendor for vendor in vendors if vendor["vendor_number"].lower() == normalized_number),
            None,
        )

    def _new_record(self, request: VendorCreateRequest) -> dict[str, Any]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.vendor_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="Accounts Payable",
            document_type="Vendor",
        )
        vendor_number = numbering["document_number"]
        status = request.status.strip() or "Draft"
        record = {
            "vendor_id": self._vendor_id(vendor_number),
            "vendor_number": vendor_number,
            "vendor_name": request.vendor_name.strip(),
            "vendor_type": request.vendor_type.strip(),
            "tax_id": request.tax_id.strip(),
            "payment_terms": request.payment_terms.strip(),
            "default_currency": request.default_currency.strip().upper(),
            "status": status,
            "address_line1": request.address_line1.strip(),
            "address_line2": request.address_line2.strip(),
            "city": request.city.strip(),
            "state": request.state.strip(),
            "postal_code": request.postal_code.strip(),
            "country": request.country.strip(),
            "contact_name": request.contact_name.strip(),
            "contact_email": request.contact_email.strip(),
            "contact_phone": request.contact_phone.strip(),
            "banking_reference": request.banking_reference.strip(),
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": "",
        }
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        record["_payment_terms_metadata"] = self.config_resolver_service.payment_terms_metadata(record["payment_terms"])
        record["_currency_validation"] = self.config_resolver_service.currency_validation_metadata(record["default_currency"])
        return record

    def _validate_create(
        self,
        record: dict[str, Any],
        vendors: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_required_fields(record)
        errors.extend(self._validate_status(record["status"]))
        errors.extend(self._validate_currency(record["default_currency"]))
        errors.extend(self.config_resolver_service.validate_active_payment_terms(record["payment_terms"]))
        errors.extend(self._validate_email(record["contact_email"]))
        if record["vendor_number"] and self._find_by_number(vendors, record["vendor_number"]):
            errors.append(
                validation_error(
                    field="vendor_number",
                    code="duplicate",
                    message="Vendor number must be unique.",
                    value=record["vendor_number"],
                )
            )
        return errors

    def _validate_update(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = self._validate_required_fields(record)
        errors.extend(self._validate_currency(record["default_currency"]))
        errors.extend(self.config_resolver_service.validate_active_payment_terms(record["payment_terms"]))
        errors.extend(self._validate_email(record["contact_email"]))
        return errors

    def _validate_required_fields(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["vendor_number", "vendor_name", "vendor_type", "payment_terms", "default_currency"]:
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
        if status not in VENDOR_STATUSES:
            return [
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Active, On Hold, Blocked, or Inactive.",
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
            message = f"Cannot transition vendor from {current_status} to {target_status}."
            if current_status == "Inactive" and target_status == "Active":
                message = "Inactive vendors require a future explicit reactivation workflow before returning to Active."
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
        status_after = record["status"]
        return build_preview_response(
            context=self._context(action, record["vendor_id"]),
            request_summary=request_summary,
            preview_payload={
                "vendor": record,
                "status_before": status_before,
                "status_after": status_after,
                "transaction_eligible_after_commit": status_after in TRANSACTION_ELIGIBLE_STATUSES,
                "numbering_sequence": record.get("_numbering_sequence", {}),
                "currency_validation": record.get("_currency_validation", {}),
                "payment_terms_metadata": record.get("_payment_terms_metadata", {}),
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
            domain="Accounts Payable",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="vendor",
            record_id=record_id,
        )

    def _vendor_id(self, vendor_number: str) -> str:
        safe_number = "".join(ch if ch.isalnum() else "-" for ch in vendor_number.upper()).strip("-")
        return f"VEND-{safe_number or 'VENDOR'}"

    def _create_request_summary(self, request: VendorCreateRequest) -> dict[str, Any]:
        summary = request.model_dump()
        summary["default_currency"] = request.default_currency.strip().upper()
        summary["banking_reference_supplied"] = bool(request.banking_reference.strip())
        return summary

    def _from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        normalized = {field: row.get(field, "") for field in VENDOR_FIELDS}
        normalized["default_currency"] = normalized["default_currency"].upper()
        normalized["transaction_eligible"] = normalized["status"] in TRANSACTION_ELIGIBLE_STATUSES
        return normalized

    def _to_csv(self, vendor: dict[str, Any]) -> dict[str, str]:
        return {field: str(vendor.get(field, "")) for field in VENDOR_FIELDS}
