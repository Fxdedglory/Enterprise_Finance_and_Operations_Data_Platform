"""ERP Administration configuration workflow service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_chart_of_accounts import CHART_OF_ACCOUNTS_FIELDS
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
    read_erp_json,
    validation_error,
    write_erp_csv,
    write_erp_json,
)

ADMIN_CONFIG_STATUSES = {"Draft", "Active", "Inactive", "Retired"}
ADMIN_CONFIG_STATUS_TRANSITIONS = {
    "Draft": {"Active", "Inactive", "Retired"},
    "Active": {"Inactive", "Retired"},
    "Inactive": {"Active", "Retired"},
    "Retired": set(),
}
DEFAULT_ACTOR = "erp.admin@example.com"
SOURCE_WORKFLOW = "ERP Configuration"
ADMIN_DOMAIN = "Administration"
ADMIN_WORKFLOW = "ERP Configuration"

ADMIN_METADATA_FIELDS = [
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

POSTING_RULE_ACCOUNT_FIELDS = [
    "debit_account_code",
    "credit_account_code",
    "offset_account_code",
    "clearing_account_code",
    "control_account_code",
    "gain_account_code",
    "loss_account_code",
    "cash_account_code",
]


@dataclass(frozen=True)
class AdminConfigDefinition:
    slug: str
    title: str
    id_field: str
    code_field: str
    record_type: str
    path_name: str
    storage: str
    fields: list[str]
    unique_fields: list[str]


CONFIG_DEFINITIONS = {
    "approval-rules": AdminConfigDefinition(
        slug="approval-rules",
        title="Approval Rules",
        id_field="approval_rule_id",
        code_field="rule_code",
        record_type="approval_rule",
        path_name="approval_rules.csv",
        storage="csv",
        fields=[
            "approval_rule_id",
            "rule_code",
            "rule_name",
            "module",
            "workflow",
            "threshold_amount",
            "currency",
            "approver_role",
            "status",
            "effective_date",
            "retired_date",
            *ADMIN_METADATA_FIELDS,
        ],
        unique_fields=["rule_code"],
    ),
    "payment-terms": AdminConfigDefinition(
        slug="payment-terms",
        title="Payment Terms",
        id_field="payment_terms_id",
        code_field="terms_code",
        record_type="payment_terms",
        path_name="payment_terms.csv",
        storage="csv",
        fields=[
            "payment_terms_id",
            "terms_code",
            "terms_name",
            "due_days",
            "discount_days",
            "discount_percent",
            "status",
            *ADMIN_METADATA_FIELDS,
        ],
        unique_fields=["terms_code"],
    ),
    "tax-codes": AdminConfigDefinition(
        slug="tax-codes",
        title="Tax Codes",
        id_field="tax_code_id",
        code_field="tax_code",
        record_type="tax_code",
        path_name="tax_codes.csv",
        storage="csv",
        fields=[
            "tax_code_id",
            "tax_code",
            "tax_name",
            "tax_rate",
            "tax_type",
            "status",
            *ADMIN_METADATA_FIELDS,
        ],
        unique_fields=["tax_code"],
    ),
    "numbering-sequences": AdminConfigDefinition(
        slug="numbering-sequences",
        title="Numbering Sequences",
        id_field="numbering_sequence_id",
        code_field="sequence_code",
        record_type="numbering_sequence",
        path_name="numbering_sequences.csv",
        storage="csv",
        fields=[
            "numbering_sequence_id",
            "sequence_code",
            "module",
            "document_type",
            "prefix",
            "next_number",
            "padding",
            "status",
            *ADMIN_METADATA_FIELDS,
        ],
        unique_fields=["sequence_code"],
    ),
    "reason-codes": AdminConfigDefinition(
        slug="reason-codes",
        title="Reason Codes",
        id_field="reason_code_id",
        code_field="reason_code",
        record_type="reason_code",
        path_name="reason_codes.csv",
        storage="csv",
        fields=[
            "reason_code_id",
            "reason_code",
            "reason_name",
            "module",
            "workflow",
            "reason_type",
            "status",
            *ADMIN_METADATA_FIELDS,
        ],
        unique_fields=["reason_code"],
    ),
    "posting-rules": AdminConfigDefinition(
        slug="posting-rules",
        title="Posting Rules",
        id_field="posting_rule_id",
        code_field="rule_code",
        record_type="posting_rule",
        path_name="posting_rules.csv",
        storage="csv",
        fields=[
            "posting_rule_id",
            "rule_code",
            "module",
            "workflow",
            "source_document_type",
            "accounting_event",
            "debit_account_code",
            "credit_account_code",
            "offset_account_code",
            "clearing_account_code",
            "control_account_code",
            "gain_account_code",
            "loss_account_code",
            "cash_account_code",
            "priority",
            "status",
            "effective_date",
            "retired_date",
            *ADMIN_METADATA_FIELDS,
        ],
        unique_fields=["rule_code"],
    ),
    "currencies": AdminConfigDefinition(
        slug="currencies",
        title="Currencies",
        id_field="currency_id",
        code_field="currency_code",
        record_type="currency",
        path_name="currencies.csv",
        storage="csv",
        fields=[
            "currency_id",
            "currency_code",
            "currency_name",
            "decimal_places",
            "status",
            *ADMIN_METADATA_FIELDS,
        ],
        unique_fields=["currency_code"],
    ),
    "module-settings": AdminConfigDefinition(
        slug="module-settings",
        title="Module Settings",
        id_field="setting_id",
        code_field="setting_key",
        record_type="module_setting",
        path_name="module_settings.json",
        storage="json",
        fields=[
            "setting_id",
            "module",
            "setting_key",
            "setting_value",
            "setting_type",
            "status",
            *ADMIN_METADATA_FIELDS,
        ],
        unique_fields=["module", "setting_key"],
    ),
}


class AdminConfigRecordRequest(BaseModel):
    rule_code: Any = ""
    rule_name: Any = ""
    module: Any = ""
    workflow: Any = ""
    threshold_amount: Any = ""
    currency: Any = ""
    approver_role: Any = ""
    effective_date: Any = ""
    retired_date: Any = ""
    terms_code: Any = ""
    terms_name: Any = ""
    due_days: Any = ""
    discount_days: Any = ""
    discount_percent: Any = ""
    tax_code: Any = ""
    tax_name: Any = ""
    tax_rate: Any = ""
    tax_type: Any = ""
    sequence_code: Any = ""
    document_type: Any = ""
    prefix: Any = ""
    next_number: Any = ""
    padding: Any = ""
    reason_code: Any = ""
    reason_name: Any = ""
    reason_type: Any = ""
    debit_account_code: Any = ""
    credit_account_code: Any = ""
    offset_account_code: Any = ""
    clearing_account_code: Any = ""
    control_account_code: Any = ""
    gain_account_code: Any = ""
    loss_account_code: Any = ""
    cash_account_code: Any = ""
    source_document_type: Any = ""
    accounting_event: Any = ""
    priority: Any = ""
    currency_code: Any = ""
    currency_name: Any = ""
    decimal_places: Any = ""
    setting_key: Any = ""
    setting_value: Any = ""
    setting_type: Any = ""
    status: Any = "Draft"
    actor: str = DEFAULT_ACTOR


class AdminConfigStatusRequest(BaseModel):
    status: str
    actor: str = DEFAULT_ACTOR
    retired_date: str = ""


class AdminConfigService:
    def __init__(
        self,
        *,
        data_root: Path = ERP_DATA_ROOT,
        accounts_path: Path = ERP_DATA_ROOT / "chart_of_accounts.csv",
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.data_root = data_root
        self.accounts_path = accounts_path
        self.workflow_operations_path = workflow_operations_path

    def list_config(self) -> dict[str, Any]:
        areas = {slug: self.list_records(slug)["records"] for slug in CONFIG_DEFINITIONS}
        return {
            "status": "ok",
            "areas": areas,
            "area_count": len(areas),
            "record_count": sum(len(records) for records in areas.values()),
        }

    def list_records(self, slug: str) -> dict[str, Any]:
        definition = self._definition(slug)
        records = self._read_records(definition)
        return {
            "status": "ok",
            "config_area": definition.slug,
            "title": definition.title,
            "records": records,
            "row_count": len(records),
        }

    def preview_create(self, slug: str, request: AdminConfigRecordRequest) -> dict[str, Any]:
        definition = self._definition(slug)
        records = self._read_records(definition)
        record = self._record_from_request(definition, request)
        return self._preview(
            definition=definition,
            action=self._action("CREATE", definition),
            record=record,
            request_summary=self._request_summary(definition, request),
            validation_errors=self._validate_record(definition, record, records),
        )

    def commit_create(
        self,
        slug: str,
        request: AdminConfigRecordRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        definition = self._definition(slug)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=self._action("CREATE", definition))
        preview = self.preview_create(slug, request)
        self._raise_for_invalid_preview(preview)
        records = self._read_records(definition)
        timestamp = normalize_timestamp()
        context = self._context(definition, self._action("CREATE", definition), preview["record_id"])
        preview_record = preview["preview"]["record"]
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before="",
            status_after=preview_record["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={definition.code_field: preview_record[definition.code_field], "operation": "created"},
            timestamp=timestamp,
        )
        record = self._with_commit_metadata(preview_record, request.actor, timestamp, audit_event["operation_id"])
        self._write_records(definition, [*records, record])
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"record": record},
        )

    def preview_update(
        self,
        slug: str,
        record_id: str,
        request: AdminConfigRecordRequest,
    ) -> dict[str, Any]:
        definition = self._definition(slug)
        records = self._read_records(definition)
        current = self._find_record(definition, records, record_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"{definition.title} record not found: {record_id}")
        record = {
            **current,
            **self._record_from_request(definition, request, existing=current),
            definition.id_field: current[definition.id_field],
            "status": current["status"],
        }
        return self._preview(
            definition=definition,
            action=self._action("UPDATE", definition),
            record=record,
            status_before=current["status"],
            request_summary={"record_id": record_id, **self._request_summary(definition, request)},
            validation_errors=self._validate_record(definition, record, records, current_id=record_id),
        )

    def commit_update(
        self,
        slug: str,
        record_id: str,
        request: AdminConfigRecordRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        definition = self._definition(slug)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=self._action("UPDATE", definition))
        preview = self.preview_update(slug, record_id, request)
        self._raise_for_invalid_preview(preview)
        records = self._read_records(definition)
        current = self._find_record(definition, records, record_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"{definition.title} record not found: {record_id}")
        timestamp = normalize_timestamp()
        context = self._context(definition, self._action("UPDATE", definition), record_id)
        preview_record = preview["preview"]["record"]
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=preview_record["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={definition.code_field: preview_record[definition.code_field], "operation": "updated"},
            timestamp=timestamp,
        )
        record = {
            **preview_record,
            "created_at": current.get("created_at", ""),
            "created_by": current.get("created_by", ""),
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_record(definition, records, record_id, record)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"record": record},
        )

    def preview_status_change(
        self,
        slug: str,
        record_id: str,
        request: AdminConfigStatusRequest,
    ) -> dict[str, Any]:
        definition = self._definition(slug)
        records = self._read_records(definition)
        current = self._find_record(definition, records, record_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"{definition.title} record not found: {record_id}")
        target_status = self._normalize_status(request.status)
        record = {**current, "status": target_status}
        if "retired_date" in definition.fields and target_status == "Retired":
            record["retired_date"] = request.retired_date.strip() or current.get("retired_date", "")
        return self._preview(
            definition=definition,
            action=self._action("CHANGE_STATUS", definition),
            record=record,
            status_before=current["status"],
            request_summary={"record_id": record_id, **request.model_dump()},
            validation_errors=self._validate_status_change(current, target_status),
        )

    def commit_status_change(
        self,
        slug: str,
        record_id: str,
        request: AdminConfigStatusRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        definition = self._definition(slug)
        confirmed = enforce_confirm_generation_header(confirmation_header, action=self._action("CHANGE_STATUS", definition))
        preview = self.preview_status_change(slug, record_id, request)
        self._raise_for_invalid_preview(preview)
        records = self._read_records(definition)
        current = self._find_record(definition, records, record_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"{definition.title} record not found: {record_id}")
        timestamp = normalize_timestamp()
        context = self._context(definition, self._action("CHANGE_STATUS", definition), record_id)
        preview_record = preview["preview"]["record"]
        audit_event = create_audit_event(
            context=context,
            actor=request.actor or DEFAULT_ACTOR,
            status_before=current["status"],
            status_after=preview_record["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={definition.code_field: preview_record[definition.code_field], "operation": "status_changed"},
            timestamp=timestamp,
        )
        record = {
            **preview_record,
            "created_at": current.get("created_at", ""),
            "created_by": current.get("created_by", ""),
            "updated_at": timestamp,
            "updated_by": request.actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": audit_event["operation_id"],
        }
        self._replace_record(definition, records, record_id, record)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"record": record},
        )

    def get_active_payment_terms(self) -> list[dict[str, Any]]:
        return self._active_records("payment-terms")

    def get_active_tax_codes(self) -> list[dict[str, Any]]:
        return self._active_records("tax-codes")

    def get_active_currency(self, currency_code: str) -> dict[str, Any] | None:
        wanted = currency_code.strip().upper()
        return next((record for record in self._active_records("currencies") if record["currency_code"] == wanted), None)

    def get_next_numbering_sequence_preview(self, sequence_code: str) -> dict[str, Any] | None:
        wanted = sequence_code.strip().lower()
        record = next(
            (item for item in self._active_records("numbering-sequences") if item["sequence_code"].lower() == wanted),
            None,
        )
        if not record:
            return None
        next_number = self._parse_int(record.get("next_number"))
        padding = self._parse_int(record.get("padding"))
        document_number = f"{record.get('prefix', '')}{str(next_number).zfill(padding)}"
        return {"sequence": record, "next_number": document_number}

    def get_active_reason_codes(self, module: str = "", workflow: str = "") -> list[dict[str, Any]]:
        records = self._active_records("reason-codes")
        if module:
            records = [record for record in records if record["module"].lower() == module.lower()]
        if workflow:
            records = [record for record in records if record["workflow"].lower() == workflow.lower()]
        return records

    def get_posting_rule(
        self,
        module: str,
        workflow: str,
        source_document_type: str = "",
        accounting_event: str = "",
    ) -> dict[str, Any] | None:
        candidates = self._matching_posting_rules(module, workflow, source_document_type, accounting_event)
        return candidates[0] if candidates else None

    def get_posting_rules(
        self,
        module: str = "",
        workflow: str = "",
        source_document_type: str = "",
        accounting_event: str = "",
    ) -> list[dict[str, Any]]:
        if not any([module, workflow, source_document_type, accounting_event]):
            return self._active_records("posting-rules")
        return self._matching_posting_rules(module, workflow, source_document_type, accounting_event)

    def get_approval_rule_for_amount(
        self,
        module: str,
        workflow: str,
        amount: Any,
        currency: str = "",
    ) -> dict[str, Any] | None:
        amount_value = self._parse_decimal(amount)
        wanted_currency = currency.strip().upper()
        candidates = [
            record
            for record in self._active_records("approval-rules")
            if record["module"].lower() == module.lower()
            and record["workflow"].lower() == workflow.lower()
            and (not wanted_currency or record.get("currency", "").upper() == wanted_currency)
            and self._parse_decimal(record.get("threshold_amount")) <= amount_value
        ]
        candidates.sort(key=lambda record: self._parse_decimal(record.get("threshold_amount")), reverse=True)
        return candidates[0] if candidates else None

    def get_module_setting(self, module: str, setting_key: str, default: Any | None = None) -> Any:
        record = next(
            (
                item
                for item in self._active_records("module-settings")
                if item["module"].lower() == module.lower() and item["setting_key"].lower() == setting_key.lower()
            ),
            None,
        )
        return record["setting_value"] if record else default

    def _definition(self, slug: str) -> AdminConfigDefinition:
        definition = CONFIG_DEFINITIONS.get(slug)
        if not definition:
            raise HTTPException(status_code=404, detail=f"Unsupported admin configuration area: {slug}")
        return definition

    def _path(self, definition: AdminConfigDefinition) -> Path:
        return self.data_root / definition.path_name

    def _read_records(self, definition: AdminConfigDefinition) -> list[dict[str, Any]]:
        path = self._path(definition)
        if definition.storage == "json":
            payload = read_erp_json(path, default=[])
            if not isinstance(payload, list):
                return []
            return [self._normalize_record(definition, record) for record in payload if isinstance(record, dict)]
        return [self._normalize_record(definition, row) for row in read_erp_csv(path)]

    def _write_records(self, definition: AdminConfigDefinition, records: list[dict[str, Any]]) -> None:
        normalized = [self._normalize_record(definition, record) for record in records]
        if definition.storage == "json":
            write_erp_json(self._path(definition), normalized)
            return
        write_erp_csv(self._path(definition), normalized, definition.fields)

    def _record_from_request(
        self,
        definition: AdminConfigDefinition,
        request: AdminConfigRecordRequest,
        existing: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = request.model_dump()
        provided_fields = request.model_fields_set
        record = {field: existing.get(field, "") if existing else "" for field in definition.fields}
        record[definition.id_field] = existing.get(definition.id_field, "") if existing else self._new_record_id(definition)
        for field in definition.fields:
            if field in ADMIN_METADATA_FIELDS or field == definition.id_field:
                continue
            if existing and field not in provided_fields:
                continue
            if field == "status":
                record[field] = self._normalize_status(payload.get(field, existing.get(field, "Draft") if existing else "Draft"))
                continue
            record[field] = self._normalize_value(field, payload.get(field, record.get(field, "")))
        return self._normalize_record(definition, record)

    def _normalize_record(self, definition: AdminConfigDefinition, record: dict[str, Any]) -> dict[str, Any]:
        normalized = {field: self._normalize_value(field, record.get(field, "")) for field in definition.fields}
        normalized["status"] = self._normalize_status(normalized.get("status") or "Draft")
        return normalized

    def _normalize_value(self, field: str, value: Any) -> str:
        raw = str(value or "").strip()
        if field in {"currency", "currency_code"} and raw:
            return raw.upper()
        if field in {"threshold_amount", "tax_rate", "discount_percent"} and raw:
            try:
                return self._format_decimal(raw)
            except ValueError:
                return raw
        if field in {"due_days", "discount_days", "next_number", "padding", "decimal_places", "priority"} and raw:
            try:
                return str(self._parse_int(raw))
            except ValueError:
                return raw
        return raw

    def _normalize_status(self, value: Any) -> str:
        raw = str(value or "").strip()
        for status in ADMIN_CONFIG_STATUSES:
            if raw.lower() == status.lower():
                return status
        return raw

    def _validate_record(
        self,
        definition: AdminConfigDefinition,
        record: dict[str, Any],
        records: list[dict[str, Any]],
        *,
        current_id: str = "",
    ) -> list[dict[str, Any]]:
        errors: list[dict[str, Any]] = []
        for field in definition.unique_fields:
            if not record.get(field):
                errors.append(validation_error(field=field, code="required", message=f"{field} is required."))
        if definition.slug == "module-settings" and not record.get("module"):
            errors.append(validation_error(field="module", code="required", message="module is required."))
        if record.get("status") not in ADMIN_CONFIG_STATUSES:
            errors.append(validation_error(field="status", code="invalid", message="Status must be Draft, Active, Inactive, or Retired."))
        if self._duplicate_exists(definition, record, records, current_id=current_id):
            errors.append(validation_error(field=definition.code_field, code="duplicate", message="Configuration code must be unique."))
        errors.extend(self._validate_numeric_fields(definition, record))
        errors.extend(self._validate_currency_fields(record))
        if definition.slug == "posting-rules":
            errors.extend(self._validate_posting_rule_accounts(record))
        return errors

    def _validate_numeric_fields(self, definition: AdminConfigDefinition, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors: list[dict[str, Any]] = []
        nonnegative_decimal_fields = ["threshold_amount", "tax_rate", "discount_percent"]
        nonnegative_int_fields = ["due_days", "discount_days", "next_number", "padding", "decimal_places", "priority"]
        for field in nonnegative_decimal_fields:
            if field in definition.fields and record.get(field):
                try:
                    if self._parse_decimal(record[field]) < Decimal("0"):
                        errors.append(validation_error(field=field, code="negative", message=f"{field} must be greater than or equal to zero."))
                except ValueError:
                    errors.append(validation_error(field=field, code="invalid_number", message=f"{field} must be numeric."))
        for field in nonnegative_int_fields:
            if field in definition.fields and record.get(field):
                try:
                    if self._parse_int(record[field]) < 0:
                        errors.append(validation_error(field=field, code="negative", message=f"{field} must be greater than or equal to zero."))
                except ValueError:
                    errors.append(validation_error(field=field, code="invalid_integer", message=f"{field} must be a whole number."))
        return errors

    def _validate_currency_fields(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors: list[dict[str, Any]] = []
        for field in ["currency", "currency_code"]:
            value = record.get(field, "")
            if value and (len(value) != 3 or not value.isalpha()):
                errors.append(validation_error(field=field, code="invalid_currency", message=f"{field} must be a three-letter currency code."))
        return errors

    def _validate_posting_rule_accounts(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors: list[dict[str, Any]] = []
        active_posting_codes = self._active_posting_account_codes()
        for field in POSTING_RULE_ACCOUNT_FIELDS:
            value = record.get(field, "")
            if value and value.lower() not in active_posting_codes:
                errors.append(validation_error(field=field, code="invalid_account", message=f"{field} must reference an Active posting account."))
        return errors

    def _matching_posting_rules(
        self,
        module: str,
        workflow: str,
        source_document_type: str = "",
        accounting_event: str = "",
    ) -> list[dict[str, Any]]:
        wanted_module = module.strip().lower()
        wanted_workflow = workflow.strip().lower()
        wanted_source = source_document_type.strip().lower()
        wanted_event = accounting_event.strip().lower()
        candidates = []
        for record in self._active_records("posting-rules"):
            if wanted_module and record.get("module", "").lower() != wanted_module:
                continue
            if wanted_workflow and record.get("workflow", "").lower() != wanted_workflow:
                continue
            record_source = record.get("source_document_type", "").lower()
            record_event = record.get("accounting_event", "").lower()
            if wanted_source and record_source and record_source != wanted_source:
                continue
            if wanted_event and record_event and record_event != wanted_event:
                continue
            specificity = sum(
                [
                    bool(record_source and wanted_source and record_source == wanted_source),
                    bool(record_event and wanted_event and record_event == wanted_event),
                ]
            )
            candidates.append((specificity, self._parse_int(record.get("priority") or "0"), record))
        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [record for _, _, record in candidates]

    def _validate_status_change(self, current: dict[str, Any], target_status: str) -> list[dict[str, Any]]:
        errors: list[dict[str, Any]] = []
        if target_status not in ADMIN_CONFIG_STATUSES:
            errors.append(validation_error(field="status", code="invalid", message="Status must be Draft, Active, Inactive, or Retired."))
            return errors
        allowed = ADMIN_CONFIG_STATUS_TRANSITIONS.get(current.get("status", ""), set())
        if target_status not in allowed and target_status != current.get("status"):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_transition",
                    message=f"Cannot transition from {current.get('status', '')} to {target_status}.",
                )
            )
        return errors

    def _duplicate_exists(
        self,
        definition: AdminConfigDefinition,
        record: dict[str, Any],
        records: list[dict[str, Any]],
        *,
        current_id: str = "",
    ) -> bool:
        values = [record.get(field, "").lower() for field in definition.unique_fields]
        if not all(values):
            return False
        for existing in records:
            if current_id and existing.get(definition.id_field) == current_id:
                continue
            existing_values = [existing.get(field, "").lower() for field in definition.unique_fields]
            if existing_values == values:
                return True
        return False

    def _active_posting_account_codes(self) -> set[str]:
        accounts = [{field: str(row.get(field, "")) for field in CHART_OF_ACCOUNTS_FIELDS} for row in read_erp_csv(self.accounts_path)]
        return {
            account["account_code"].lower()
            for account in accounts
            if account["status"] == "Active" and str(account["is_posting_account"]).lower() == "true"
        }

    def _preview(
        self,
        *,
        definition: AdminConfigDefinition,
        action: str,
        record: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        context = self._context(definition, action, record[definition.id_field])
        return build_preview_response(
            context=context,
            request_summary=request_summary,
            preview_payload={
                "config_area": definition.slug,
                "record": record,
                "status_before": status_before,
                "status_after": record["status"],
            },
            impact_summary={
                "persistence": str(self._path(definition)),
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def _context(self, definition: AdminConfigDefinition, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain=ADMIN_DOMAIN,
            workflow=ADMIN_WORKFLOW,
            action=action,
            record_type=definition.record_type,
            record_id=record_id,
        )

    def _action(self, verb: str, definition: AdminConfigDefinition) -> str:
        return f"{verb}_{definition.record_type.upper()}"

    def _request_summary(self, definition: AdminConfigDefinition, request: AdminConfigRecordRequest) -> dict[str, Any]:
        payload = request.model_dump()
        return {field: payload.get(field, "") for field in definition.fields if field in payload} | {"actor": request.actor}

    def _with_commit_metadata(
        self,
        record: dict[str, Any],
        actor: str,
        timestamp: str,
        operation_id: str,
    ) -> dict[str, Any]:
        return {
            **record,
            "created_at": timestamp,
            "created_by": actor or DEFAULT_ACTOR,
            "updated_at": timestamp,
            "updated_by": actor or DEFAULT_ACTOR,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }

    def _find_record(
        self,
        definition: AdminConfigDefinition,
        records: list[dict[str, Any]],
        record_id: str,
    ) -> dict[str, Any] | None:
        return next((record for record in records if record.get(definition.id_field) == record_id), None)

    def _replace_record(
        self,
        definition: AdminConfigDefinition,
        records: list[dict[str, Any]],
        record_id: str,
        updated: dict[str, Any],
    ) -> None:
        self._write_records(
            definition,
            [updated if record.get(definition.id_field) == record_id else record for record in records],
        )

    def _active_records(self, slug: str) -> list[dict[str, Any]]:
        definition = self._definition(slug)
        return [record for record in self._read_records(definition) if record.get("status") == "Active"]

    def _new_record_id(self, definition: AdminConfigDefinition) -> str:
        return f"{definition.record_type.replace('_', '-').upper()}-{uuid.uuid4().hex[:12].upper()}"

    def _parse_decimal(self, value: Any) -> Decimal:
        try:
            return Decimal(str(value or "0"))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("invalid decimal") from exc

    def _format_decimal(self, value: Any) -> str:
        return f"{self._parse_decimal(value).quantize(Decimal('0.01')):.2f}"

    def _parse_int(self, value: Any) -> int:
        try:
            return int(str(value or "0"))
        except ValueError as exc:
            raise ValueError("invalid integer") from exc

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(
            status_code=422,
            detail={
                "status": "validation_failed",
                "errors": preview["validation"]["errors"],
            },
        )
