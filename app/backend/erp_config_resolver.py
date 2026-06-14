"""Enterprise configuration resolver helpers for ERP workflows."""

from __future__ import annotations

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

    def module_setting_lookup(self, module: str, setting_key: str) -> dict[str, Any]:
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
            "setting": record or {},
            "message": "Module setting resolved." if record else "No Active module setting matched this lookup.",
        }

    def validate_active_currency(self, currency: str, *, field: str = "currency") -> list[dict[str, Any]]:
        active = self.get_active_currencies()
        if not active:
            return []
        code = str(currency or "").strip().upper()
        if code in {record.get("currency_code", "").upper() for record in active}:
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
        active = self.get_active_payment_terms()
        if not active:
            return []
        value = str(payment_terms or "").strip().lower()
        configured = {record.get("terms_code", "").lower() for record in active} | {
            record.get("terms_name", "").lower() for record in active
        }
        if value in configured:
            return []
        return [
            validation_error(
                field=field,
                code="inactive_or_unconfigured_payment_terms",
                message="Payment terms must reference Active ERP payment terms when payment terms are configured.",
                value=payment_terms,
            )
        ]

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
