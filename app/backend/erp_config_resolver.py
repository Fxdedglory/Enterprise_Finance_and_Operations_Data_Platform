"""Enterprise configuration resolver helpers for ERP workflows."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from app.backend.erp_admin_config import CONFIG_DEFINITIONS, AdminConfigService
from app.backend.erp_workflow import (
    ERP_DATA_ROOT,
    WORKFLOW_OPERATIONS_PATH,
    normalize_timestamp,
    read_erp_csv,
    validation_error,
    write_erp_csv,
)


class ERPConfigurationResolverService:
    """Read centralized ERP Admin configuration without changing workflow state."""

    def __init__(
        self,
        *,
        admin_config_service: AdminConfigService | None = None,
        data_root: Path = ERP_DATA_ROOT,
        accounts_path: Path = ERP_DATA_ROOT / "chart_of_accounts.csv",
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.admin_config_service = admin_config_service or AdminConfigService(
            data_root=data_root,
            accounts_path=accounts_path,
            workflow_operations_path=workflow_operations_path,
        )

    def get_active_currencies(self) -> list[dict[str, Any]]:
        return self._active_records("currencies", "currency_code")

    def get_active_payment_terms(self) -> list[dict[str, Any]]:
        return self._active_records("payment-terms", "terms_code")

    def get_active_tax_codes(self) -> list[dict[str, Any]]:
        return self._active_records("tax-codes", "tax_code")

    def get_active_reason_codes(
        self,
        module: str = "",
        workflow: str = "",
        reason_type: str = "",
    ) -> list[dict[str, Any]]:
        records = self._active_records("reason-codes", "reason_code")
        return self._filter_reason_codes(
            records,
            module=module,
            workflow=workflow,
            reason_type=reason_type,
        )

    def get_active_numbering_sequence(
        self,
        *,
        sequence_code: str = "",
        module: str = "",
        document_type: str = "",
    ) -> dict[str, Any] | None:
        records = self._active_records("numbering-sequences", "sequence_code")
        wanted_code = sequence_code.strip().lower()
        if wanted_code:
            exact = next(
                (
                    record
                    for record in records
                    if record.get("sequence_code", "").lower() == wanted_code
                ),
                None,
            )
            if exact:
                return exact
        wanted_module = module.strip().lower()
        wanted_document = document_type.strip().lower()
        matches = []
        for record in records:
            if wanted_module and record.get("module", "").lower() != wanted_module:
                continue
            if wanted_document and record.get("document_type", "").lower() != wanted_document:
                continue
            matches.append(record)
        return sorted(matches, key=lambda record: record.get("sequence_code", ""))[0] if matches else None

    def preview_next_document_number(
        self,
        *,
        sequence_code: str = "",
        module: str = "",
        document_type: str = "",
    ) -> dict[str, Any]:
        sequence = self.get_active_numbering_sequence(
            sequence_code=sequence_code,
            module=module,
            document_type=document_type,
        )
        if not sequence:
            return {
                "configured": False,
                "document_number": "",
                "sequence": {},
                "message": "No Active numbering sequence is configured for this lookup.",
                "mutates": False,
            }
        next_number = self._parse_int(sequence.get("next_number"))
        padding = max(self._parse_int(sequence.get("padding")), 0)
        document_number = f"{sequence.get('prefix', '')}{str(next_number).zfill(padding)}"
        return {
            "configured": True,
            "sequence_code": sequence.get("sequence_code", ""),
            "module": sequence.get("module", ""),
            "document_type": sequence.get("document_type", ""),
            "document_number": document_number,
            "current_next_number": str(next_number),
            "next_number_after_commit": str(next_number + 1),
            "sequence": sequence,
            "message": "Next number preview resolved without incrementing the sequence.",
            "mutates": False,
        }

    def resolve_document_number(
        self,
        requested_number: str,
        *,
        sequence_code: str = "",
        module: str,
        document_type: str,
    ) -> dict[str, Any]:
        manual_number = str(requested_number or "").strip()
        if manual_number:
            return {
                "document_number": manual_number,
                "numbering_sequence": {
                    "source": "manual",
                    "configured": bool(self.get_active_numbering_sequence(sequence_code=sequence_code, module=module, document_type=document_type)),
                    "sequence_code": "",
                    "document_number": manual_number,
                    "consumes_on_commit": False,
                },
            }
        preview = self.preview_next_document_number(
            sequence_code=sequence_code,
            module=module,
            document_type=document_type,
        )
        if not preview["configured"]:
            return {
                "document_number": "",
                "numbering_sequence": {
                    "source": "not_configured",
                    "configured": False,
                    "sequence_code": "",
                    "document_number": "",
                    "consumes_on_commit": False,
                },
            }
        return {
            "document_number": preview["document_number"],
            "numbering_sequence": {
                "source": "sequence",
                "configured": True,
                "sequence_code": preview["sequence_code"],
                "module": preview["module"],
                "document_type": preview["document_type"],
                "document_number": preview["document_number"],
                "next_number_after_commit": preview["next_number_after_commit"],
                "consumes_on_commit": True,
            },
        }

    def consume_next_document_number_on_commit(
        self,
        *,
        sequence_code: str = "",
        module: str = "",
        document_type: str = "",
        expected_document_number: str = "",
        actor: str = "",
        operation_id: str = "",
        source_workflow: str = "",
    ) -> dict[str, Any]:
        definition = CONFIG_DEFINITIONS["numbering-sequences"]
        rows = [
            self.admin_config_service._normalize_record(definition, row)
            for row in read_erp_csv(self.admin_config_service.data_root / definition.path_name)
        ]
        sequence = self.get_active_numbering_sequence(sequence_code=sequence_code, module=module, document_type=document_type)
        if not sequence:
            return {"consumed": False, "reason": "not_configured", "sequence_code": sequence_code}
        current_preview = self.preview_next_document_number(sequence_code=sequence.get("sequence_code", ""))
        if expected_document_number and current_preview.get("document_number") != expected_document_number:
            return {
                "consumed": False,
                "reason": "sequence_mismatch",
                "sequence_code": sequence.get("sequence_code", ""),
                "expected_document_number": expected_document_number,
                "current_document_number": current_preview.get("document_number", ""),
            }
        timestamp = normalize_timestamp()
        next_rows = []
        for row in rows:
            if row.get("numbering_sequence_id") != sequence.get("numbering_sequence_id"):
                next_rows.append(row)
                continue
            next_number = self._parse_int(row.get("next_number")) + 1
            next_rows.append(
                {
                    **row,
                    "next_number": str(next_number),
                    "updated_at": timestamp,
                    "updated_by": actor,
                    "source_workflow": source_workflow or row.get("source_workflow", ""),
                    "source_operation_id": operation_id or row.get("source_operation_id", ""),
                }
            )
        write_erp_csv(self.admin_config_service.data_root / definition.path_name, next_rows, definition.fields)
        return {
            "consumed": True,
            "sequence_code": sequence.get("sequence_code", ""),
            "document_number": current_preview.get("document_number", ""),
            "previous_next_number": current_preview.get("current_next_number", ""),
            "next_number": current_preview.get("next_number_after_commit", ""),
        }

    def get_approval_rule_for_amount(
        self,
        module: str,
        workflow: str,
        amount: Any,
        currency: str = "",
    ) -> dict[str, Any] | None:
        return self.admin_config_service.get_approval_rule_for_amount(module, workflow, amount, currency)

    def approval_rule_applied(
        self,
        *,
        module: str,
        workflow: str,
        amount: Any,
        currency: str = "",
    ) -> dict[str, Any]:
        rule = self.get_approval_rule_for_amount(module, workflow, amount, currency)
        return {
            "configured": rule is not None,
            "module": module,
            "workflow": workflow,
            "amount": str(amount or ""),
            "currency": str(currency or "").upper(),
            "rule_code": rule.get("rule_code", "") if rule else "",
            "threshold_amount": rule.get("threshold_amount", "") if rule else "",
            "approver_role": rule.get("approver_role", "") if rule else "",
            "approval_rule": rule or {},
            "message": "Approval rule resolved." if rule else "No Active approval rule matched this amount.",
        }

    def get_posting_rule_by_event(
        self,
        module: str,
        workflow: str,
        source_document_type: str = "",
        accounting_event: str = "",
    ) -> dict[str, Any] | None:
        return self.admin_config_service.get_posting_rule(module, workflow, source_document_type, accounting_event)

    def posting_rule_lookup(
        self,
        *,
        module: str,
        workflow: str,
        source_document_type: str = "",
        accounting_event: str = "",
    ) -> dict[str, Any]:
        rule = self.get_posting_rule_by_event(module, workflow, source_document_type, accounting_event)
        return {
            "configured": rule is not None,
            "module": module,
            "workflow": workflow,
            "source_document_type": source_document_type,
            "accounting_event": accounting_event,
            "posting_rule": rule or {},
            "message": "Active posting rule resolved." if rule else "No Active posting rule is configured for this event.",
        }

    def get_module_setting(self, module: str, setting_key: str, default: Any | None = None) -> Any:
        return self.admin_config_service.get_module_setting(module, setting_key, default)

    def module_setting_lookup(self, module: str, setting_key: str, default: Any | None = None) -> dict[str, Any]:
        records = self._active_records("module-settings", "setting_key")
        record = next(
            (
                item
                for item in records
                if item.get("module", "").lower() == module.strip().lower()
                and item.get("setting_key", "").lower() == setting_key.strip().lower()
            ),
            None,
        )
        return {
            "configured": record is not None,
            "module": module,
            "setting_key": setting_key,
            "setting_value": record.get("setting_value", "") if record else "",
            "default_value": default,
            "effective_value": record.get("setting_value", "") if record else default,
            "source": "configured" if record else "default",
            "setting": record or {},
            "message": "Module setting resolved." if record else "No Active module setting matched this lookup.",
        }

    def module_setting_applied(self, module: str, setting_key: str, default: Any | None = None) -> dict[str, Any]:
        return self.module_setting_lookup(module, setting_key, default)

    def validate_active_currency(self, currency: str, *, field: str = "currency") -> list[dict[str, Any]]:
        code = str(currency or "").strip().upper()
        lookup = self.currency_validation_metadata(code)
        if lookup["source"] == "configured":
            return []
        if lookup["source"] == "manual_allowed" and not lookup["active_configuration_exists"]:
            return []
        if lookup["source"] == "inactive":
            return [
                validation_error(
                    field=field,
                    code="inactive_currency",
                    message="Currency is configured but not Active.",
                    value=currency,
                )
            ]
        if not lookup["active_configuration_exists"]:
            return []
        return [
            validation_error(
                field=field,
                code="inactive_or_unconfigured_currency",
                message="Currency must reference an Active ERP currency configuration.",
                value=currency,
            )
        ]

    def validate_active_payment_terms(
        self,
        payment_terms: str,
        *,
        field: str = "payment_terms",
    ) -> list[dict[str, Any]]:
        lookup = self.payment_terms_lookup(payment_terms)
        if lookup["source"] == "configured":
            return []
        if lookup["source"] == "manual_allowed" and not lookup["active_configuration_exists"]:
            return []
        if lookup["source"] == "inactive":
            return [
                validation_error(
                    field=field,
                    code="inactive_payment_terms",
                    message="Payment terms are configured but not Active.",
                    value=payment_terms,
                )
            ]
        if not lookup["active_configuration_exists"]:
            return []
        return [
            validation_error(
                field=field,
                code="inactive_or_unconfigured_payment_terms",
                message="Payment terms must reference Active ERP payment terms when payment terms are configured.",
                value=payment_terms,
            )
        ]

    def currency_validation_metadata(self, currency: str) -> dict[str, Any]:
        code = str(currency or "").strip().upper()
        records = self._records("currencies")
        active = [record for record in records if record.get("status") == "Active"]
        active_match = next((record for record in active if record.get("currency_code", "").upper() == code), None)
        inactive_match = next(
            (
                record
                for record in records
                if record.get("currency_code", "").upper() == code
                and record.get("status") != "Active"
            ),
            None,
        )
        if active_match:
            source = "configured"
        elif inactive_match:
            source = "inactive"
        else:
            source = "manual_allowed"
        return {
            "currency": code,
            "configured": active_match is not None,
            "active_configuration_exists": bool(active),
            "source": source,
            "currency_record": active_match or inactive_match or {},
            "message": "Active currency resolved." if active_match else "No Active currency matched; existing fallback applies.",
        }

    def payment_terms_lookup(self, payment_terms: str) -> dict[str, Any]:
        value = str(payment_terms or "").strip()
        normalized = value.lower()
        records = self._records("payment-terms")
        active = [record for record in records if record.get("status") == "Active"]
        active_match = next(
            (
                record
                for record in active
                if record.get("terms_code", "").lower() == normalized
                or record.get("terms_name", "").lower() == normalized
            ),
            None,
        )
        inactive_match = next(
            (
                record
                for record in records
                if (
                    record.get("terms_code", "").lower() == normalized
                    or record.get("terms_name", "").lower() == normalized
                )
                and record.get("status") != "Active"
            ),
            None,
        )
        record = active_match or inactive_match
        source = "configured" if active_match else "inactive" if inactive_match else "manual_allowed"
        return {
            "payment_terms": value,
            "configured": active_match is not None,
            "active_configuration_exists": bool(active),
            "source": source,
            "terms_code": record.get("terms_code", "") if record else "",
            "terms_name": record.get("terms_name", "") if record else "",
            "due_days": str(self._parse_int(record.get("due_days"))) if record else "",
            "discount_days": record.get("discount_days", "") if record else "",
            "discount_percent": record.get("discount_percent", "") if record else "",
            "payment_terms_record": record or {},
            "message": "Active payment terms resolved." if active_match else "Payment terms use existing manual fallback.",
        }

    def payment_terms_metadata(
        self,
        payment_terms: str,
        *,
        document_date: str = "",
        due_date: str = "",
    ) -> dict[str, Any]:
        lookup = self.payment_terms_lookup(payment_terms)
        due_date_suggestion = self.suggest_due_date(document_date, payment_terms)
        return {
            **lookup,
            "document_date": str(document_date or ""),
            "due_date_supplied": str(due_date or ""),
            "due_date_suggestion": due_date_suggestion,
            "would_override_supplied_due_date": False,
        }

    def suggest_due_date(self, document_date: str, payment_terms: str) -> str:
        lookup = self.payment_terms_lookup(payment_terms)
        if lookup["source"] != "configured":
            return ""
        parsed_date = self._parse_date(document_date)
        if not parsed_date:
            return ""
        return (parsed_date + timedelta(days=self._parse_int(lookup.get("due_days")))).isoformat()

    def validate_active_tax_code(self, tax_code: str, *, field: str = "tax_code") -> list[dict[str, Any]]:
        value = str(tax_code or "").strip()
        if not value:
            return []
        lookup = self.tax_code_lookup(value)
        if lookup["source"] == "configured":
            return []
        if lookup["source"] == "inactive":
            return [
                validation_error(
                    field=field,
                    code="inactive_tax_code",
                    message="Tax code is configured but not Active.",
                    value=tax_code,
                )
            ]
        if not lookup["active_configuration_exists"]:
            return []
        return [
            validation_error(
                field=field,
                code="unconfigured_tax_code",
                message="Tax code must reference an Active ERP tax code when tax configuration is active.",
                value=tax_code,
            )
        ]

    def tax_code_lookup(self, tax_code: str) -> dict[str, Any]:
        value = str(tax_code or "").strip()
        normalized = value.lower()
        records = self._records("tax-codes")
        active = [record for record in records if record.get("status") == "Active"]
        active_match = next((record for record in active if record.get("tax_code", "").lower() == normalized), None)
        inactive_match = next(
            (
                record
                for record in records
                if record.get("tax_code", "").lower() == normalized
                and record.get("status") != "Active"
            ),
            None,
        )
        record = active_match or inactive_match
        source = "configured" if active_match else "inactive" if inactive_match else "manual_allowed"
        normalized_rate = self._normalized_tax_rate(record.get("tax_rate", "")) if record else None
        return {
            "tax_code": value,
            "configured": active_match is not None,
            "active_configuration_exists": bool(active),
            "source": source,
            "tax_rate": record.get("tax_rate", "") if record else "",
            "normalized_tax_rate": str(normalized_rate) if normalized_rate is not None else "",
            "tax_type": record.get("tax_type", "") if record else "",
            "tax_code_record": record or {},
            "message": "Active tax code resolved." if active_match else "Tax code uses existing manual fallback.",
        }

    def tax_calculation_preview(
        self,
        tax_code: str,
        taxable_amount: Any,
        *,
        supplied_tax_amount: Any = "",
        field: str = "tax_code",
    ) -> dict[str, Any]:
        lookup = self.tax_code_lookup(tax_code)
        errors = self.validate_active_tax_code(tax_code, field=field)
        taxable = self._parse_decimal(taxable_amount)
        supplied = self._parse_decimal(supplied_tax_amount) if str(supplied_tax_amount or "").strip() else None
        calculated = None
        if taxable is None:
            errors.append(
                validation_error(
                    field="taxable_amount",
                    code="invalid_amount",
                    message="Taxable amount must be numeric.",
                    value=taxable_amount,
                )
            )
        if lookup["source"] == "configured":
            rate = self._parse_decimal(lookup.get("normalized_tax_rate"))
            if rate is not None and taxable is not None:
                calculated = self._money(taxable * rate)
        return {
            **lookup,
            "taxable_amount": str(taxable_amount or ""),
            "supplied_tax_amount": str(supplied_tax_amount or ""),
            "calculated_tax_amount": calculated or "",
            "tax_amount_difference": self._money((supplied or Decimal("0")) - (self._parse_decimal(calculated) or Decimal("0")))
            if calculated and supplied is not None
            else "",
            "would_override_supplied_tax_amount": False,
            "valid": not errors,
            "errors": errors,
            "calculation_basis": "configured_tax_rate" if calculated else "manual_tax_amount",
        }

    def reason_code_source(
        self,
        reason_code: str,
        *,
        module: str = "",
        workflow: str = "",
        reason_type: str = "",
    ) -> dict[str, Any]:
        value = str(reason_code or "").strip()
        matching_records = self._filter_reason_codes(
            self._records("reason-codes"),
            module=module,
            workflow=workflow,
            reason_type=reason_type,
        )
        active = [record for record in matching_records if record.get("status") == "Active"]
        active_match = next((record for record in active if record.get("reason_code", "").lower() == value.lower()), None)
        inactive_match = next(
            (
                record
                for record in matching_records
                if record.get("reason_code", "").lower() == value.lower()
                and record.get("status") != "Active"
            ),
            None,
        )
        source = "configured" if active_match else "inactive" if inactive_match else "manual_allowed"
        return {
            "reason_code": value,
            "configured": active_match is not None,
            "active_configuration_exists": bool(active),
            "source": source,
            "module": module,
            "workflow": workflow,
            "reason_type": reason_type,
            "reason_code_record": active_match or inactive_match or {},
            "message": "Active reason code resolved." if active_match else "Reason code uses existing manual fallback.",
        }

    def validate_active_reason_code(
        self,
        reason_code: str,
        *,
        module: str = "",
        workflow: str = "",
        reason_type: str = "",
        field: str = "reason_code",
    ) -> list[dict[str, Any]]:
        value = str(reason_code or "").strip()
        if not value:
            return []
        matching_records = self._filter_reason_codes(
            self._records("reason-codes"),
            module=module,
            workflow=workflow,
            reason_type=reason_type,
        )
        active = [record for record in matching_records if record.get("status") == "Active"]
        inactive_match = next(
            (
                record
                for record in matching_records
                if record.get("reason_code", "").lower() == value.lower()
                and record.get("status") != "Active"
            ),
            None,
        )
        if inactive_match:
            return [
                validation_error(
                    field=field,
                    code="inactive_reason_code",
                    message="Reason code is configured but not Active for this workflow.",
                    value=reason_code,
                )
            ]
        if not active:
            return []
        if value.lower() in {record.get("reason_code", "").lower() for record in active}:
            return []
        return [
            validation_error(
                field=field,
                code="unconfigured_reason_code",
                message="Reason code must reference an Active ERP reason code for this workflow.",
                value=reason_code,
            )
        ]

    def _records(self, slug: str) -> list[dict[str, Any]]:
        return self.admin_config_service.list_records(slug)["records"]

    def _active_records(self, slug: str, sort_field: str) -> list[dict[str, Any]]:
        return sorted(
            [record for record in self._records(slug) if record.get("status") == "Active"],
            key=lambda record: record.get(sort_field, ""),
        )

    @staticmethod
    def _filter_reason_codes(
        records: list[dict[str, Any]],
        *,
        module: str = "",
        workflow: str = "",
        reason_type: str = "",
    ) -> list[dict[str, Any]]:
        filtered = records
        if module:
            filtered = [record for record in filtered if record.get("module", "").lower() == module.lower()]
        if workflow:
            filtered = [record for record in filtered if record.get("workflow", "").lower() == workflow.lower()]
        if reason_type:
            filtered = [record for record in filtered if record.get("reason_type", "").lower() == reason_type.lower()]
        return filtered

    @staticmethod
    def _parse_int(value: Any) -> int:
        try:
            return int(str(value or "0"))
        except ValueError:
            return 0

    @staticmethod
    def _parse_decimal(value: Any) -> Decimal | None:
        try:
            return Decimal(str(value or "0"))
        except (InvalidOperation, ValueError):
            return None

    @staticmethod
    def _parse_date(value: Any) -> date | None:
        try:
            return date.fromisoformat(str(value or ""))
        except ValueError:
            return None

    @staticmethod
    def _money(value: Decimal) -> str:
        return str(value.quantize(Decimal("0.01")))

    def _normalized_tax_rate(self, value: Any) -> Decimal | None:
        rate = self._parse_decimal(value)
        if rate is None:
            return None
        return rate / Decimal("100") if abs(rate) > Decimal("1") else rate
