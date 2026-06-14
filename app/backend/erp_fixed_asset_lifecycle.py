"""Fixed Assets transfer and disposal workflow services."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_depreciation import FixedAssetsDepreciationService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
from app.backend.erp_fixed_assets import FixedAssetsService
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

FIXED_ASSET_TRANSFER_FIELDS = [
    "fixed_asset_transfer_id",
    "transfer_number",
    "asset_id",
    "asset_number",
    "asset_name",
    "transfer_date",
    "status",
    "approval_status",
    "from_location",
    "to_location",
    "from_department",
    "to_department",
    "from_custodian",
    "to_custodian",
    "reason_code",
    "notes",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "rejection_reason",
    "posted_at",
    "posted_by",
    "voided_at",
    "voided_by",
    "void_reason",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

FIXED_ASSET_DISPOSAL_FIELDS = [
    "fixed_asset_disposal_id",
    "disposal_number",
    "asset_id",
    "asset_number",
    "asset_name",
    "disposal_date",
    "posting_date",
    "period_id",
    "disposal_method",
    "status",
    "approval_status",
    "acquisition_cost",
    "accumulated_depreciation",
    "net_book_value_before_disposal",
    "disposal_proceeds",
    "disposal_costs",
    "gain_loss_amount",
    "asset_account_code",
    "accumulated_depreciation_account_code",
    "gain_loss_account_code",
    "cash_or_receivable_account_code",
    "journal_id",
    "buyer_or_recipient",
    "reference_number",
    "notes",
    "submitted_at",
    "submitted_by",
    "approved_at",
    "approved_by",
    "rejected_at",
    "rejected_by",
    "rejection_reason",
    "posted_at",
    "posted_by",
    "voided_at",
    "voided_by",
    "void_reason",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

LIFECYCLE_STATUSES = {"Draft", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"}
ALLOWED_STATUS_TRANSITIONS = {
    "Draft": {"Pending Approval", "Voided"},
    "Pending Approval": {"Approved", "Rejected"},
    "Approved": {"Posted"},
    "Rejected": {"Voided"},
    "Posted": set(),
    "Voided": set(),
}
LIFECYCLE_ACTIONS = {
    "submit": ("SUBMIT", "Pending Approval"),
    "approve": ("APPROVE", "Approved"),
    "reject": ("REJECT", "Rejected"),
    "post": ("POST", "Posted"),
    "void": ("VOID", "Voided"),
}
DISPOSAL_METHODS = {"Sale", "Scrap", "Donation", "Retirement", "Trade-In", "Loss/Theft", "Other"}
TRANSFER_WORKFLOW = "Asset Transfers"
DISPOSAL_WORKFLOW = "Asset Disposals"
TRANSFER_SEQUENCE_CODE = "FIXED_ASSET_TRANSFER"
DISPOSAL_SEQUENCE_CODE = "FIXED_ASSET_DISPOSAL"
DEFAULT_ACTOR = "fixed.assets@example.com"
ZERO_MONEY = Decimal("0.00")


class FixedAssetTransferCreateRequest(BaseModel):
    transfer_number: str = ""
    asset_id: str = ""
    asset_number: str = ""
    transfer_date: str = ""
    to_location: str = ""
    to_department: str = ""
    to_custodian: str = ""
    reason_code: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class FixedAssetTransferUpdateRequest(BaseModel):
    asset_id: str = ""
    asset_number: str = ""
    transfer_date: str = ""
    to_location: str = ""
    to_department: str = ""
    to_custodian: str = ""
    reason_code: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class FixedAssetDisposalCreateRequest(BaseModel):
    disposal_number: str = ""
    asset_id: str = ""
    asset_number: str = ""
    disposal_date: str = ""
    posting_date: str = ""
    period_id: str = ""
    disposal_method: str = ""
    disposal_proceeds: str | int | float = "0.00"
    disposal_costs: str | int | float = "0.00"
    asset_account_code: str = ""
    accumulated_depreciation_account_code: str = ""
    gain_loss_account_code: str = ""
    cash_or_receivable_account_code: str = ""
    buyer_or_recipient: str = ""
    reference_number: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class FixedAssetDisposalUpdateRequest(BaseModel):
    asset_id: str = ""
    asset_number: str = ""
    disposal_date: str = ""
    posting_date: str = ""
    period_id: str = ""
    disposal_method: str = ""
    disposal_proceeds: str | int | float = "0.00"
    disposal_costs: str | int | float = "0.00"
    asset_account_code: str = ""
    accumulated_depreciation_account_code: str = ""
    gain_loss_account_code: str = ""
    cash_or_receivable_account_code: str = ""
    buyer_or_recipient: str = ""
    reference_number: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class FixedAssetLifecycleActionRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    reason: str = ""
    posting_date: str = ""
    period_id: str = ""


class FixedAssetTransfersService:
    def __init__(
        self,
        *,
        transfers_path: Path = ERP_DATA_ROOT / "fixed_asset_transfers.csv",
        fixed_assets_service: FixedAssetsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.transfers_path = transfers_path
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=transfers_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.fixed_assets_service = fixed_assets_service or FixedAssetsService(
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_transfers_file(self) -> None:
        if not self.transfers_path.exists():
            write_erp_csv(self.transfers_path, [], FIXED_ASSET_TRANSFER_FIELDS)

    def list_transfers(self) -> list[dict[str, Any]]:
        self.ensure_transfers_file()
        return sorted(
            [self._public_transfer(transfer) for transfer in self._read_transfers_without_mutation()],
            key=lambda transfer: (transfer["transfer_date"], transfer["transfer_number"]),
            reverse=True,
        )

    def get_transfer(self, fixed_asset_transfer_id: str) -> dict[str, Any]:
        self.ensure_transfers_file()
        transfer = self._find_transfer(self._read_transfers_without_mutation(), fixed_asset_transfer_id)
        if not transfer:
            raise HTTPException(
                status_code=404,
                detail=f"Fixed asset transfer not found: {fixed_asset_transfer_id}",
            )
        return self._public_transfer(transfer)

    def fixed_asset_transfer_history(self, asset_id_or_number: str = "") -> list[dict[str, Any]]:
        lookup = asset_id_or_number.strip().lower()
        return [
            transfer
            for transfer in self.list_transfers()
            if not lookup
            or transfer["asset_id"].lower() == lookup
            or transfer["asset_number"].lower() == lookup
        ]

    def pending_close_transfers(self) -> list[dict[str, Any]]:
        return [
            transfer
            for transfer in self.list_transfers()
            if transfer["status"] == "Approved"
        ]

    def preview_create(self, request: FixedAssetTransferCreateRequest) -> dict[str, Any]:
        transfers = self._read_transfers_without_mutation()
        asset = self._request_asset(request.asset_id, request.asset_number)
        record = self._new_transfer(request, asset)
        return self._preview(
            action="CREATE_ASSET_TRANSFER",
            transfer=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_create(record, transfers, asset),
        )

    def commit_create(
        self,
        request: FixedAssetTransferCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_ASSET_TRANSFER")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        transfer = preview["preview"]["transfer"]
        context = self._context("CREATE_ASSET_TRANSFER", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=transfer["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                **self._result_summary(transfer),
                "numbering_sequence_code": preview["preview"].get("numbering_sequence", {}).get("sequence_code", ""),
                "generated_document_number": preview["preview"].get("numbering_sequence", {}).get("document_number", ""),
                "reason_code_source": preview["preview"].get("reason_code_source", {}).get("source", ""),
            },
            timestamp=timestamp,
        )
        record = self._stamp_transfer(
            transfer,
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        self._write_transfers([*self._read_transfers_without_mutation(), record])
        numbering = self._consume_numbering_sequence(
            preview,
            actor=actor,
            operation_id=audit_event["operation_id"],
            default_sequence_code=TRANSFER_SEQUENCE_CODE,
            source_workflow=TRANSFER_WORKFLOW,
        )
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"fixed_asset_transfer": self._public_transfer(record), "numbering_sequence": numbering},
        )

    def preview_update(
        self,
        fixed_asset_transfer_id: str,
        request: FixedAssetTransferUpdateRequest,
    ) -> dict[str, Any]:
        transfers = self._read_transfers_without_mutation()
        current = self._find_transfer(transfers, fixed_asset_transfer_id)
        if not current:
            raise HTTPException(
                status_code=404,
                detail=f"Fixed asset transfer not found: {fixed_asset_transfer_id}",
            )
        asset = self._request_asset(
            request.asset_id or current["asset_id"],
            request.asset_number or current["asset_number"],
        )
        record = self._updated_transfer(current, request, asset)
        return self._preview(
            action="UPDATE_ASSET_TRANSFER",
            transfer=record,
            status_before=current["status"],
            request_summary={"fixed_asset_transfer_id": fixed_asset_transfer_id, **request.model_dump()},
            validation_errors=self._validate_update(record, current, asset),
        )

    def commit_update(
        self,
        fixed_asset_transfer_id: str,
        request: FixedAssetTransferUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_ASSET_TRANSFER")
        preview = self.preview_update(fixed_asset_transfer_id, request)
        self._raise_for_invalid_preview(preview)

        transfers = self._read_transfers_without_mutation()
        current = self._find_transfer(transfers, fixed_asset_transfer_id)
        if not current:
            raise HTTPException(
                status_code=404,
                detail=f"Fixed asset transfer not found: {fixed_asset_transfer_id}",
            )
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        transfer = preview["preview"]["transfer"]
        context = self._context("UPDATE_ASSET_TRANSFER", current["fixed_asset_transfer_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=transfer["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(transfer),
            timestamp=timestamp,
        )
        record = self._stamp_transfer(
            {**transfer, "created_at": current["created_at"], "created_by": current["created_by"]},
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        self._replace_transfer(transfers, current["fixed_asset_transfer_id"], record)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"fixed_asset_transfer": self._public_transfer(record)},
        )

    def preview_action(
        self,
        fixed_asset_transfer_id: str,
        action_key: str,
        request: FixedAssetLifecycleActionRequest,
    ) -> dict[str, Any]:
        action_prefix, target_status = self._action_definition(action_key)
        transfers = self._read_transfers_without_mutation()
        current = self._find_transfer(transfers, fixed_asset_transfer_id)
        if not current:
            raise HTTPException(
                status_code=404,
                detail=f"Fixed asset transfer not found: {fixed_asset_transfer_id}",
            )
        asset = self._request_asset(current["asset_id"], current["asset_number"])
        record = self._action_transfer(current, action_key, target_status, request)
        return self._preview(
            action=f"{action_prefix}_ASSET_TRANSFER",
            transfer=record,
            status_before=current["status"],
            request_summary={
                "fixed_asset_transfer_id": fixed_asset_transfer_id,
                "action": action_key,
                **request.model_dump(),
            },
            validation_errors=self._validate_action(current, record, action_key, request, asset),
        )

    def commit_action(
        self,
        fixed_asset_transfer_id: str,
        action_key: str,
        request: FixedAssetLifecycleActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action_prefix, _target_status = self._action_definition(action_key)
        action = f"{action_prefix}_ASSET_TRANSFER"
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_action(fixed_asset_transfer_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        transfers = self._read_transfers_without_mutation()
        current = self._find_transfer(transfers, fixed_asset_transfer_id)
        if not current:
            raise HTTPException(
                status_code=404,
                detail=f"Fixed asset transfer not found: {fixed_asset_transfer_id}",
            )
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        transfer = preview["preview"]["transfer"]
        context = self._context(action, current["fixed_asset_transfer_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=transfer["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(transfer),
            timestamp=timestamp,
        )
        record = self._stamp_transfer(
            {
                **transfer,
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        self._replace_transfer(transfers, current["fixed_asset_transfer_id"], record)
        if action_key == "post":
            self._apply_transfer_posting(record, audit_event["operation_id"], timestamp, actor)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"fixed_asset_transfer": self._public_transfer(record)},
        )

    def _read_transfers_without_mutation(self) -> list[dict[str, Any]]:
        if not self.transfers_path.exists():
            return []
        return [self._from_csv(row) for row in read_erp_csv(self.transfers_path)]

    def _write_transfers(self, transfers: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.transfers_path,
            [self._to_csv(transfer) for transfer in transfers],
            FIXED_ASSET_TRANSFER_FIELDS,
        )

    def _replace_transfer(
        self,
        transfers: list[dict[str, Any]],
        fixed_asset_transfer_id: str,
        record: dict[str, Any],
    ) -> None:
        self._write_transfers(
            [
                record if transfer["fixed_asset_transfer_id"] == fixed_asset_transfer_id else transfer
                for transfer in transfers
            ]
        )

    def _request_asset(self, asset_id: str, asset_number: str) -> dict[str, Any] | None:
        lookup = asset_id.strip() or asset_number.strip()
        if not lookup:
            return None
        active_matches = self.fixed_assets_service.active_fixed_asset_lookup(lookup)
        if active_matches:
            return active_matches[0]
        assets = self.fixed_assets_service._read_assets_without_mutation()
        asset = self.fixed_assets_service._find_by_id_or_number(assets, lookup)
        return self.fixed_assets_service._public_asset(asset) if asset else None

    def _new_transfer(
        self,
        request: FixedAssetTransferCreateRequest,
        asset: dict[str, Any] | None,
    ) -> dict[str, Any]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.transfer_number,
            sequence_code=TRANSFER_SEQUENCE_CODE,
            module="Fixed Assets",
            document_type="Fixed Asset Transfer",
        )
        transfer_number = numbering["document_number"]
        asset_id = asset["asset_id"] if asset else request.asset_id.strip()
        asset_number = asset["asset_number"] if asset else request.asset_number.strip()
        from_location = asset.get("location", "") if asset else ""
        from_department = asset.get("department", "") if asset else ""
        from_custodian = asset.get("custodian", "") if asset else ""
        record = {
            "fixed_asset_transfer_id": self._transfer_id(transfer_number),
            "transfer_number": transfer_number,
            "asset_id": asset_id,
            "asset_number": asset_number,
            "asset_name": asset.get("asset_name", "") if asset else "",
            "transfer_date": request.transfer_date.strip(),
            "status": "Draft",
            "approval_status": "Draft",
            "from_location": from_location,
            "to_location": request.to_location.strip() or from_location,
            "from_department": from_department,
            "to_department": request.to_department.strip() or from_department,
            "from_custodian": from_custodian,
            "to_custodian": request.to_custodian.strip() or from_custodian,
            "reason_code": request.reason_code.strip(),
            "notes": request.notes.strip(),
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "rejection_reason": "",
            "posted_at": "",
            "posted_by": "",
            "voided_at": "",
            "voided_by": "",
            "void_reason": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": TRANSFER_WORKFLOW,
            "source_operation_id": "",
        }
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        return record

    def _updated_transfer(
        self,
        current: dict[str, Any],
        request: FixedAssetTransferUpdateRequest,
        asset: dict[str, Any] | None,
    ) -> dict[str, Any]:
        create_request = FixedAssetTransferCreateRequest(
            transfer_number=current["transfer_number"],
            asset_id=request.asset_id or current["asset_id"],
            asset_number=request.asset_number or current["asset_number"],
            transfer_date=request.transfer_date,
            to_location=request.to_location,
            to_department=request.to_department,
            to_custodian=request.to_custodian,
            reason_code=request.reason_code,
            notes=request.notes,
            actor=request.actor,
        )
        record = self._new_transfer(create_request, asset)
        return {
            **record,
            "fixed_asset_transfer_id": current["fixed_asset_transfer_id"],
            "status": current["status"],
            "approval_status": current["approval_status"],
            "submitted_at": current["submitted_at"],
            "submitted_by": current["submitted_by"],
            "approved_at": current["approved_at"],
            "approved_by": current["approved_by"],
            "rejected_at": current["rejected_at"],
            "rejected_by": current["rejected_by"],
            "rejection_reason": current["rejection_reason"],
            "posted_at": current["posted_at"],
            "posted_by": current["posted_by"],
            "voided_at": current["voided_at"],
            "voided_by": current["voided_by"],
            "void_reason": current["void_reason"],
        }

    def _action_transfer(
        self,
        current: dict[str, Any],
        action_key: str,
        target_status: str,
        request: FixedAssetLifecycleActionRequest,
    ) -> dict[str, Any]:
        record = {**current, "status": target_status}
        if target_status in {"Pending Approval", "Approved", "Rejected", "Voided"}:
            record["approval_status"] = target_status
        if target_status == "Posted":
            record["approval_status"] = "Approved"
        if action_key == "reject":
            record["rejection_reason"] = request.reason.strip()
        if action_key == "void":
            record["void_reason"] = request.reason.strip()
        return record

    def _validate_create(
        self,
        record: dict[str, Any],
        transfers: list[dict[str, Any]],
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = self._validate_transfer(record, asset)
        if record["transfer_number"] and self._find_by_number(transfers, record["transfer_number"]):
            errors.append(
                validation_error(
                    field="transfer_number",
                    code="duplicate",
                    message="Transfer number must be unique.",
                    value=record["transfer_number"],
                )
            )
        return errors

    def _validate_update(
        self,
        record: dict[str, Any],
        current: dict[str, Any],
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = self._validate_transfer(record, asset)
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Only Draft fixed asset transfers can be edited.",
                    value=current["status"],
                )
            )
        if current["status"] in {"Posted", "Voided"}:
            errors.append(
                validation_error(
                    field="status",
                    code="terminal_status",
                    message="Posted and Voided fixed asset transfers are immutable.",
                    value=current["status"],
                )
            )
        return errors

    def _validate_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        action_key: str,
        request: FixedAssetLifecycleActionRequest,
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = self._validate_status_transition(current["status"], record["status"])
        if action_key in {"reject", "void"} and not request.reason.strip():
            errors.append(
                validation_error(
                    field="reason",
                    code="required",
                    message="A reason is required for reject and void actions.",
                )
            )
        if action_key in {"reject", "void"}:
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.reason,
                    module="Fixed Assets",
                    workflow=TRANSFER_WORKFLOW,
                    reason_type="Reject" if action_key == "reject" else "Void",
                    field="reason",
                )
            )
        if action_key == "post":
            errors.extend(self._validate_asset(asset, require_identifier=True))
        return errors

    def _validate_transfer(self, record: dict[str, Any], asset: dict[str, Any] | None) -> list[dict[str, Any]]:
        errors = []
        for field in ["transfer_number", "transfer_date", "reason_code"]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        if record.get("transfer_date") and self._parse_date(record["transfer_date"]) is None:
            errors.append(
                validation_error(
                    field="transfer_date",
                    code="invalid_date",
                    message="Transfer date must use YYYY-MM-DD.",
                    value=record["transfer_date"],
                )
            )
        errors.extend(self._validate_asset(asset, require_identifier=bool(record["asset_id"] or record["asset_number"])))
        errors.extend(
            self.config_resolver_service.validate_active_reason_code(
                record["reason_code"],
                module="Fixed Assets",
                workflow=TRANSFER_WORKFLOW,
                reason_type="Transfer",
                field="reason_code",
            )
        )
        if not any(
            [
                record["from_location"] != record["to_location"],
                record["from_department"] != record["to_department"],
                record["from_custodian"] != record["to_custodian"],
            ]
        ):
            errors.append(
                validation_error(
                    field="to_location",
                    code="no_transfer_change",
                    message="At least one of location, department, or custodian must change.",
                )
            )
        return errors

    def _validate_asset(self, asset: dict[str, Any] | None, *, require_identifier: bool) -> list[dict[str, Any]]:
        errors = []
        if not require_identifier:
            return [
                validation_error(
                    field="asset_id",
                    code="required",
                    message="Asset ID or asset number is required.",
                )
            ]
        if not asset:
            return [
                validation_error(
                    field="asset_id",
                    code="asset_not_found",
                    message="Fixed asset must exist.",
                )
            ]
        if asset["status"] in {"Disposed", "Retired"}:
            errors.append(
                validation_error(
                    field="asset_id",
                    code="terminal_asset_status",
                    message="Disposed or Retired assets cannot be transferred.",
                    value=asset["status"],
                )
            )
        if asset["status"] != "Active":
            errors.append(
                validation_error(
                    field="asset_id",
                    code="asset_not_active",
                    message="Fixed asset must be Active.",
                    value=asset["status"],
                )
            )
        if asset["capitalization_status"] != "Capitalized":
            errors.append(
                validation_error(
                    field="asset_id",
                    code="asset_not_capitalized",
                    message="Fixed asset must be Capitalized.",
                    value=asset["capitalization_status"],
                )
            )
        return errors

    def _validate_status_transition(self, current_status: str, target_status: str) -> list[dict[str, Any]]:
        errors = []
        if target_status not in LIFECYCLE_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Pending Approval, Approved, Posted, Rejected, or Voided.",
                    value=target_status,
                )
            )
            return errors
        if current_status in {"Posted", "Voided"}:
            errors.append(
                validation_error(
                    field="status",
                    code="terminal_status",
                    message="Posted and Voided lifecycle records are immutable.",
                    value=current_status,
                )
            )
            return errors
        if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_status_transition",
                    message=f"Cannot transition fixed asset transfer from {current_status} to {target_status}.",
                    value=target_status,
                )
            )
        return errors

    def _apply_transfer_posting(
        self,
        transfer: dict[str, Any],
        operation_id: str,
        timestamp: str,
        actor: str,
    ) -> None:
        assets = self.fixed_assets_service._read_assets_without_mutation()
        asset = self.fixed_assets_service._find_asset(assets, transfer["asset_id"])
        if not asset:
            raise HTTPException(status_code=404, detail=f"Fixed asset not found: {transfer['asset_id']}")
        updated_asset = {
            **asset,
            "location": transfer["to_location"],
            "department": transfer["to_department"],
            "custodian": transfer["to_custodian"],
            "updated_at": timestamp,
            "updated_by": actor,
            "source_operation_id": operation_id,
        }
        self.fixed_assets_service._write_assets(
            [updated_asset if row["asset_id"] == asset["asset_id"] else row for row in assets]
        )

    def _preview(
        self,
        *,
        action: str,
        transfer: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        public_transfer = self._public_transfer(transfer)
        return build_preview_response(
            context=self._context(action, public_transfer["fixed_asset_transfer_id"]),
            request_summary=request_summary,
            preview_payload={
                "transfer": public_transfer,
                "status_before": status_before,
                "status_after": public_transfer["status"],
                "transfer_effect": {
                    "asset_id": public_transfer["asset_id"],
                    "asset_number": public_transfer["asset_number"],
                    "from_location": public_transfer["from_location"],
                    "to_location": public_transfer["to_location"],
                    "from_department": public_transfer["from_department"],
                    "to_department": public_transfer["to_department"],
                    "from_custodian": public_transfer["from_custodian"],
                    "to_custodian": public_transfer["to_custodian"],
                },
                "numbering_sequence": transfer.get("_numbering_sequence", {}),
                "reason_code_source": self.config_resolver_service.reason_code_source(
                    public_transfer.get("reason_code", ""),
                    module="Fixed Assets",
                    workflow=TRANSFER_WORKFLOW,
                    reason_type="Transfer",
                ),
            },
            impact_summary={
                "transfer_records_to_write": 1 if not validation_errors else 0,
                "fixed_asset_update": public_transfer["status"] == "Posted" and not validation_errors,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
            },
            validation_errors=validation_errors,
        )

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _consume_numbering_sequence(
        self,
        preview: dict[str, Any],
        *,
        actor: str,
        operation_id: str,
        default_sequence_code: str,
        source_workflow: str,
    ) -> dict[str, Any]:
        numbering = preview["preview"].get("numbering_sequence", {})
        if numbering.get("source") != "sequence":
            return {"consumed": False, "source": numbering.get("source", "manual")}
        return self.config_resolver_service.consume_next_document_number_on_commit(
            sequence_code=numbering.get("sequence_code", default_sequence_code),
            expected_document_number=numbering.get("document_number", ""),
            actor=actor,
            operation_id=operation_id,
            source_workflow=source_workflow,
        )

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Fixed Assets",
            workflow=TRANSFER_WORKFLOW,
            action=action,
            record_type="fixed_asset_transfer",
            record_id=record_id,
        )

    def _stamp_transfer(
        self,
        transfer: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_transfer(transfer),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": TRANSFER_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        if record["status"] == "Pending Approval" and not record["submitted_at"]:
            record["submitted_at"] = timestamp
            record["submitted_by"] = actor
        if record["status"] == "Approved" and not record["approved_at"]:
            record["approved_at"] = timestamp
            record["approved_by"] = actor
        if record["status"] == "Rejected" and not record["rejected_at"]:
            record["rejected_at"] = timestamp
            record["rejected_by"] = actor
        if record["status"] == "Posted" and not record["posted_at"]:
            record["posted_at"] = timestamp
            record["posted_by"] = actor
        if record["status"] == "Voided" and not record["voided_at"]:
            record["voided_at"] = timestamp
            record["voided_by"] = actor
        return record

    def _result_summary(self, transfer: dict[str, Any]) -> dict[str, Any]:
        return {
            "transfer_number": transfer["transfer_number"],
            "asset_id": transfer["asset_id"],
            "asset_number": transfer["asset_number"],
            "status": transfer["status"],
            "approval_status": transfer["approval_status"],
            "from_location": transfer["from_location"],
            "to_location": transfer["to_location"],
            "from_department": transfer["from_department"],
            "to_department": transfer["to_department"],
            "from_custodian": transfer["from_custodian"],
            "to_custodian": transfer["to_custodian"],
        }

    def _find_transfer(
        self,
        transfers: list[dict[str, Any]],
        fixed_asset_transfer_id: str,
    ) -> dict[str, Any] | None:
        return next(
            (
                transfer
                for transfer in transfers
                if transfer["fixed_asset_transfer_id"] == fixed_asset_transfer_id
            ),
            None,
        )

    def _find_by_number(
        self,
        transfers: list[dict[str, Any]],
        transfer_number: str,
    ) -> dict[str, Any] | None:
        lookup = transfer_number.strip().lower()
        return next(
            (transfer for transfer in transfers if transfer["transfer_number"].lower() == lookup),
            None,
        )

    def _action_definition(self, action_key: str) -> tuple[str, str]:
        try:
            return LIFECYCLE_ACTIONS[action_key]
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Unsupported transfer action: {action_key}") from exc

    def _transfer_id(self, transfer_number: str) -> str:
        safe_number = "".join(ch if ch.isalnum() else "-" for ch in transfer_number.upper()).strip("-")
        return f"FAT-{safe_number or 'TRANSFER'}"

    def _parse_date(self, value: Any) -> date | None:
        try:
            return date.fromisoformat(str(value or ""))
        except ValueError:
            return None

    def _public_transfer(self, transfer: dict[str, Any]) -> dict[str, Any]:
        return {field: transfer.get(field, "") for field in FIXED_ASSET_TRANSFER_FIELDS}

    def _from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in FIXED_ASSET_TRANSFER_FIELDS}

    def _to_csv(self, transfer: dict[str, Any]) -> dict[str, str]:
        return {field: str(transfer.get(field, "")) for field in FIXED_ASSET_TRANSFER_FIELDS}


class FixedAssetDisposalsService:
    def __init__(
        self,
        *,
        disposals_path: Path = ERP_DATA_ROOT / "fixed_asset_disposals.csv",
        fixed_assets_service: FixedAssetsService | None = None,
        depreciation_service: FixedAssetsDepreciationService | None = None,
        accounts_service: ChartOfAccountsService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.disposals_path = disposals_path
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=disposals_path.parent,
            workflow_operations_path=workflow_operations_path,
        )
        self.fixed_assets_service = fixed_assets_service or FixedAssetsService(
            config_resolver_service=self.config_resolver_service,
            workflow_operations_path=workflow_operations_path
        )
        self.depreciation_service = depreciation_service
        self.accounts_service = accounts_service or ChartOfAccountsService(
            workflow_operations_path=workflow_operations_path
        )
        self.fiscal_periods_service = fiscal_periods_service or FiscalPeriodsService(
            workflow_operations_path=workflow_operations_path
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_disposals_file(self) -> None:
        if not self.disposals_path.exists():
            write_erp_csv(self.disposals_path, [], FIXED_ASSET_DISPOSAL_FIELDS)

    def list_disposals(self) -> list[dict[str, Any]]:
        self.ensure_disposals_file()
        return sorted(
            [self._public_disposal(disposal) for disposal in self._read_disposals_without_mutation()],
            key=lambda disposal: (disposal["disposal_date"], disposal["disposal_number"]),
            reverse=True,
        )

    def get_disposal(self, fixed_asset_disposal_id: str) -> dict[str, Any]:
        self.ensure_disposals_file()
        disposal = self._find_disposal(self._read_disposals_without_mutation(), fixed_asset_disposal_id)
        if not disposal:
            raise HTTPException(
                status_code=404,
                detail=f"Fixed asset disposal not found: {fixed_asset_disposal_id}",
            )
        return self._public_disposal(disposal)

    def fixed_asset_disposal_history(self, asset_id_or_number: str = "") -> list[dict[str, Any]]:
        lookup = asset_id_or_number.strip().lower()
        return [
            disposal
            for disposal in self.list_disposals()
            if not lookup
            or disposal["asset_id"].lower() == lookup
            or disposal["asset_number"].lower() == lookup
        ]

    def disposed_asset_register(self) -> list[dict[str, Any]]:
        posted_disposals = [
            disposal
            for disposal in self.list_disposals()
            if disposal["status"] == "Posted"
        ]
        assets_by_id = {
            asset["asset_id"]: asset
            for asset in self.fixed_assets_service.asset_register_reporting_inputs()
        }
        return [
            {
                **disposal,
                "asset_status": assets_by_id.get(disposal["asset_id"], {}).get("status", "Disposed"),
                "current_net_book_value": assets_by_id.get(disposal["asset_id"], {}).get("net_book_value", "0.00"),
            }
            for disposal in posted_disposals
        ]

    def fixed_asset_lifecycle_history(
        self,
        asset_id_or_number: str = "",
        *,
        transfers_service: FixedAssetTransfersService | None = None,
    ) -> list[dict[str, Any]]:
        lookup = asset_id_or_number.strip().lower()
        history: list[dict[str, Any]] = []
        for asset in self.fixed_assets_service.asset_register_reporting_inputs():
            if lookup and asset["asset_id"].lower() != lookup and asset["asset_number"].lower() != lookup:
                continue
            history.append(
                {
                    "event_type": "acquisition",
                    "event_date": asset["acquisition_date"],
                    "asset_id": asset["asset_id"],
                    "asset_number": asset["asset_number"],
                    "summary": "Asset register acquisition",
                    "amount": asset["acquisition_cost"],
                }
            )
        if self.depreciation_service:
            for item in self.depreciation_service.posted_depreciation_by_asset(asset_id_or_number):
                history.append(
                    {
                        "event_type": "depreciation",
                        "event_date": "",
                        "asset_id": item["asset_id"],
                        "asset_number": item["asset_number"],
                        "summary": "Posted depreciation",
                        "amount": item["posted_depreciation_amount"],
                    }
                )
        if transfers_service:
            for transfer in transfers_service.fixed_asset_transfer_history(asset_id_or_number):
                if transfer["status"] != "Posted":
                    continue
                history.append(
                    {
                        "event_type": "transfer",
                        "event_date": transfer["transfer_date"],
                        "asset_id": transfer["asset_id"],
                        "asset_number": transfer["asset_number"],
                        "summary": f"{transfer['from_location']} to {transfer['to_location']}",
                        "amount": "",
                    }
                )
        for disposal in self.fixed_asset_disposal_history(asset_id_or_number):
            if disposal["status"] != "Posted":
                continue
            history.append(
                {
                    "event_type": "disposal",
                    "event_date": disposal["disposal_date"],
                    "asset_id": disposal["asset_id"],
                    "asset_number": disposal["asset_number"],
                    "summary": disposal["disposal_method"],
                    "amount": disposal["gain_loss_amount"],
                }
            )
        return sorted(history, key=lambda event: (event["event_date"], event["event_type"]))

    def pending_close_disposals(self) -> list[dict[str, Any]]:
        return [
            disposal
            for disposal in self.list_disposals()
            if disposal["status"] == "Approved"
        ]

    def fixed_asset_close_readiness(
        self,
        *,
        transfers_service: FixedAssetTransfersService | None = None,
    ) -> dict[str, Any]:
        pending_transfers = transfers_service.pending_close_transfers() if transfers_service else []
        pending_disposals = self.pending_close_disposals()
        depreciation_readiness = (
            self.depreciation_service.fixed_asset_close_readiness()
            if self.depreciation_service
            else {"ready": True, "unposted_approved_count": 0}
        )
        return {
            "ready": not pending_transfers and not pending_disposals and bool(depreciation_readiness["ready"]),
            "pending_transfer_count": len(pending_transfers),
            "pending_disposal_count": len(pending_disposals),
            "pending_transfers": pending_transfers,
            "pending_disposals": pending_disposals,
            "depreciation_readiness": depreciation_readiness,
        }

    def preview_create(self, request: FixedAssetDisposalCreateRequest) -> dict[str, Any]:
        disposals = self._read_disposals_without_mutation()
        asset = self._request_asset(request.asset_id, request.asset_number)
        record = self._new_disposal(request, asset)
        return self._preview(
            action="CREATE_ASSET_DISPOSAL",
            disposal=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_create(record, disposals, asset),
        )

    def commit_create(
        self,
        request: FixedAssetDisposalCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_ASSET_DISPOSAL")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        disposal = preview["preview"]["disposal"]
        context = self._context("CREATE_ASSET_DISPOSAL", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=disposal["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                **self._result_summary(disposal),
                "numbering_sequence_code": preview["preview"].get("numbering_sequence", {}).get("sequence_code", ""),
                "generated_document_number": preview["preview"].get("numbering_sequence", {}).get("document_number", ""),
                "approval_rule_applied": preview["preview"].get("approval_rule_applied", {}).get("rule_code", ""),
            },
            timestamp=timestamp,
        )
        record = self._stamp_disposal(
            disposal,
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        self._write_disposals([*self._read_disposals_without_mutation(), record])
        numbering = self._consume_numbering_sequence(
            preview,
            actor=actor,
            operation_id=audit_event["operation_id"],
            default_sequence_code=DISPOSAL_SEQUENCE_CODE,
            source_workflow=DISPOSAL_WORKFLOW,
        )
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"fixed_asset_disposal": self._public_disposal(record), "numbering_sequence": numbering},
        )

    def preview_update(
        self,
        fixed_asset_disposal_id: str,
        request: FixedAssetDisposalUpdateRequest,
    ) -> dict[str, Any]:
        disposals = self._read_disposals_without_mutation()
        current = self._find_disposal(disposals, fixed_asset_disposal_id)
        if not current:
            raise HTTPException(
                status_code=404,
                detail=f"Fixed asset disposal not found: {fixed_asset_disposal_id}",
            )
        asset = self._request_asset(
            request.asset_id or current["asset_id"],
            request.asset_number or current["asset_number"],
        )
        record = self._updated_disposal(current, request, asset)
        return self._preview(
            action="UPDATE_ASSET_DISPOSAL",
            disposal=record,
            status_before=current["status"],
            request_summary={"fixed_asset_disposal_id": fixed_asset_disposal_id, **request.model_dump()},
            validation_errors=self._validate_update(record, current, asset),
        )

    def commit_update(
        self,
        fixed_asset_disposal_id: str,
        request: FixedAssetDisposalUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_ASSET_DISPOSAL")
        preview = self.preview_update(fixed_asset_disposal_id, request)
        self._raise_for_invalid_preview(preview)

        disposals = self._read_disposals_without_mutation()
        current = self._find_disposal(disposals, fixed_asset_disposal_id)
        if not current:
            raise HTTPException(
                status_code=404,
                detail=f"Fixed asset disposal not found: {fixed_asset_disposal_id}",
            )
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        disposal = preview["preview"]["disposal"]
        context = self._context("UPDATE_ASSET_DISPOSAL", current["fixed_asset_disposal_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=disposal["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(disposal),
            timestamp=timestamp,
        )
        record = self._stamp_disposal(
            {**disposal, "created_at": current["created_at"], "created_by": current["created_by"]},
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        self._replace_disposal(disposals, current["fixed_asset_disposal_id"], record)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"fixed_asset_disposal": self._public_disposal(record)},
        )

    def preview_action(
        self,
        fixed_asset_disposal_id: str,
        action_key: str,
        request: FixedAssetLifecycleActionRequest,
    ) -> dict[str, Any]:
        action_prefix, target_status = self._action_definition(action_key)
        disposals = self._read_disposals_without_mutation()
        current = self._find_disposal(disposals, fixed_asset_disposal_id)
        if not current:
            raise HTTPException(
                status_code=404,
                detail=f"Fixed asset disposal not found: {fixed_asset_disposal_id}",
            )
        asset = self._request_asset(current["asset_id"], current["asset_number"])
        record = self._action_disposal(current, action_key, target_status, request, asset)
        return self._preview(
            action=f"{action_prefix}_ASSET_DISPOSAL",
            disposal=record,
            status_before=current["status"],
            request_summary={
                "fixed_asset_disposal_id": fixed_asset_disposal_id,
                "action": action_key,
                **request.model_dump(),
            },
            validation_errors=self._validate_action(current, record, action_key, request, asset),
        )

    def commit_action(
        self,
        fixed_asset_disposal_id: str,
        action_key: str,
        request: FixedAssetLifecycleActionRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        action_prefix, _target_status = self._action_definition(action_key)
        action = f"{action_prefix}_ASSET_DISPOSAL"
        confirmed = enforce_confirm_generation_header(confirmation_header, action=action)
        preview = self.preview_action(fixed_asset_disposal_id, action_key, request)
        self._raise_for_invalid_preview(preview)

        disposals = self._read_disposals_without_mutation()
        current = self._find_disposal(disposals, fixed_asset_disposal_id)
        if not current:
            raise HTTPException(
                status_code=404,
                detail=f"Fixed asset disposal not found: {fixed_asset_disposal_id}",
            )
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        disposal = preview["preview"]["disposal"]
        context = self._context(action, current["fixed_asset_disposal_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=disposal["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(disposal),
            timestamp=timestamp,
        )
        record = self._stamp_disposal(
            {
                **disposal,
                "created_at": current["created_at"],
                "created_by": current["created_by"],
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        self._replace_disposal(disposals, current["fixed_asset_disposal_id"], record)
        if action_key == "post":
            self._apply_disposal_posting(record, audit_event["operation_id"], timestamp, actor)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"fixed_asset_disposal": self._public_disposal(record)},
        )

    def _read_disposals_without_mutation(self) -> list[dict[str, Any]]:
        if not self.disposals_path.exists():
            return []
        return [self._from_csv(row) for row in read_erp_csv(self.disposals_path)]

    def _write_disposals(self, disposals: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.disposals_path,
            [self._to_csv(disposal) for disposal in disposals],
            FIXED_ASSET_DISPOSAL_FIELDS,
        )

    def _replace_disposal(
        self,
        disposals: list[dict[str, Any]],
        fixed_asset_disposal_id: str,
        record: dict[str, Any],
    ) -> None:
        self._write_disposals(
            [
                record if disposal["fixed_asset_disposal_id"] == fixed_asset_disposal_id else disposal
                for disposal in disposals
            ]
        )

    def _request_asset(self, asset_id: str, asset_number: str) -> dict[str, Any] | None:
        lookup = asset_id.strip() or asset_number.strip()
        if not lookup:
            return None
        active_matches = self.fixed_assets_service.active_fixed_asset_lookup(lookup)
        if active_matches:
            return active_matches[0]
        assets = self.fixed_assets_service._read_assets_without_mutation()
        asset = self.fixed_assets_service._find_by_id_or_number(assets, lookup)
        return self.fixed_assets_service._public_asset(asset) if asset else None

    def _new_disposal(
        self,
        request: FixedAssetDisposalCreateRequest,
        asset: dict[str, Any] | None,
    ) -> dict[str, Any]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.disposal_number,
            sequence_code=DISPOSAL_SEQUENCE_CODE,
            module="Fixed Assets",
            document_type="Fixed Asset Disposal",
        )
        disposal_number = numbering["document_number"]
        proceeds = self._parse_money(request.disposal_proceeds)
        costs = self._parse_money(request.disposal_costs)
        book_value = self._book_value_for_asset(asset)
        net_book_value = self._parse_money(book_value.get("net_book_value", "0.00")) or ZERO_MONEY
        gain_loss = (proceeds or ZERO_MONEY) - (costs or ZERO_MONEY) - net_book_value
        record = {
            "fixed_asset_disposal_id": self._disposal_id(disposal_number),
            "disposal_number": disposal_number,
            "asset_id": asset["asset_id"] if asset else request.asset_id.strip(),
            "asset_number": asset["asset_number"] if asset else request.asset_number.strip(),
            "asset_name": asset.get("asset_name", "") if asset else "",
            "disposal_date": request.disposal_date.strip(),
            "posting_date": request.posting_date.strip(),
            "period_id": request.period_id.strip(),
            "disposal_method": request.disposal_method.strip(),
            "status": "Draft",
            "approval_status": "Draft",
            "acquisition_cost": book_value.get("acquisition_cost", "0.00"),
            "accumulated_depreciation": book_value.get("accumulated_depreciation", "0.00"),
            "net_book_value_before_disposal": book_value.get("net_book_value", "0.00"),
            "disposal_proceeds": self._format_money(proceeds or ZERO_MONEY),
            "disposal_costs": self._format_money(costs or ZERO_MONEY),
            "gain_loss_amount": self._format_money(gain_loss),
            "asset_account_code": request.asset_account_code.strip(),
            "accumulated_depreciation_account_code": request.accumulated_depreciation_account_code.strip(),
            "gain_loss_account_code": request.gain_loss_account_code.strip(),
            "cash_or_receivable_account_code": request.cash_or_receivable_account_code.strip(),
            "journal_id": "",
            "buyer_or_recipient": request.buyer_or_recipient.strip(),
            "reference_number": request.reference_number.strip(),
            "notes": request.notes.strip(),
            "submitted_at": "",
            "submitted_by": "",
            "approved_at": "",
            "approved_by": "",
            "rejected_at": "",
            "rejected_by": "",
            "rejection_reason": "",
            "posted_at": "",
            "posted_by": "",
            "voided_at": "",
            "voided_by": "",
            "void_reason": "",
            "created_at": "",
            "created_by": "",
            "updated_at": "",
            "updated_by": "",
            "source_workflow": DISPOSAL_WORKFLOW,
            "source_operation_id": "",
            "_disposal_proceeds_valid": proceeds is not None,
            "_disposal_costs_valid": costs is not None,
        }
        record["_numbering_sequence"] = numbering["numbering_sequence"]
        return record

    def _updated_disposal(
        self,
        current: dict[str, Any],
        request: FixedAssetDisposalUpdateRequest,
        asset: dict[str, Any] | None,
    ) -> dict[str, Any]:
        create_request = FixedAssetDisposalCreateRequest(
            disposal_number=current["disposal_number"],
            asset_id=request.asset_id or current["asset_id"],
            asset_number=request.asset_number or current["asset_number"],
            disposal_date=request.disposal_date,
            posting_date=request.posting_date,
            period_id=request.period_id,
            disposal_method=request.disposal_method,
            disposal_proceeds=request.disposal_proceeds,
            disposal_costs=request.disposal_costs,
            asset_account_code=request.asset_account_code,
            accumulated_depreciation_account_code=request.accumulated_depreciation_account_code,
            gain_loss_account_code=request.gain_loss_account_code,
            cash_or_receivable_account_code=request.cash_or_receivable_account_code,
            buyer_or_recipient=request.buyer_or_recipient,
            reference_number=request.reference_number,
            notes=request.notes,
            actor=request.actor,
        )
        record = self._new_disposal(create_request, asset)
        return {
            **record,
            "fixed_asset_disposal_id": current["fixed_asset_disposal_id"],
            "status": current["status"],
            "approval_status": current["approval_status"],
            "journal_id": current["journal_id"],
            "submitted_at": current["submitted_at"],
            "submitted_by": current["submitted_by"],
            "approved_at": current["approved_at"],
            "approved_by": current["approved_by"],
            "rejected_at": current["rejected_at"],
            "rejected_by": current["rejected_by"],
            "rejection_reason": current["rejection_reason"],
            "posted_at": current["posted_at"],
            "posted_by": current["posted_by"],
            "voided_at": current["voided_at"],
            "voided_by": current["voided_by"],
            "void_reason": current["void_reason"],
        }

    def _action_disposal(
        self,
        current: dict[str, Any],
        action_key: str,
        target_status: str,
        request: FixedAssetLifecycleActionRequest,
        asset: dict[str, Any] | None,
    ) -> dict[str, Any]:
        record = {**current, "status": target_status}
        if target_status in {"Pending Approval", "Approved", "Rejected", "Voided"}:
            record["approval_status"] = target_status
        if target_status == "Posted":
            record["approval_status"] = "Approved"
            record = self._refresh_disposal_book_values(record, asset)
            record["posting_date"] = request.posting_date.strip() or record["posting_date"]
            record["period_id"] = request.period_id.strip() or record["period_id"]
        if action_key == "reject":
            record["rejection_reason"] = request.reason.strip()
        if action_key == "void":
            record["void_reason"] = request.reason.strip()
        return record

    def _refresh_disposal_book_values(
        self,
        disposal: dict[str, Any],
        asset: dict[str, Any] | None,
    ) -> dict[str, Any]:
        book_value = self._book_value_for_asset(asset)
        proceeds = self._parse_money(disposal["disposal_proceeds"]) or ZERO_MONEY
        costs = self._parse_money(disposal["disposal_costs"]) or ZERO_MONEY
        net_book_value = self._parse_money(book_value.get("net_book_value", "0.00")) or ZERO_MONEY
        return {
            **disposal,
            "acquisition_cost": book_value.get("acquisition_cost", "0.00"),
            "accumulated_depreciation": book_value.get("accumulated_depreciation", "0.00"),
            "net_book_value_before_disposal": book_value.get("net_book_value", "0.00"),
            "gain_loss_amount": self._format_money(proceeds - costs - net_book_value),
        }

    def _validate_create(
        self,
        record: dict[str, Any],
        disposals: list[dict[str, Any]],
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = self._validate_disposal(record, asset)
        if record["disposal_number"] and self._find_by_number(disposals, record["disposal_number"]):
            errors.append(
                validation_error(
                    field="disposal_number",
                    code="duplicate",
                    message="Disposal number must be unique.",
                    value=record["disposal_number"],
                )
            )
        return errors

    def _validate_update(
        self,
        record: dict[str, Any],
        current: dict[str, Any],
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = self._validate_disposal(record, asset)
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Only Draft fixed asset disposals can be edited.",
                    value=current["status"],
                )
            )
        if current["status"] in {"Posted", "Voided"}:
            errors.append(
                validation_error(
                    field="status",
                    code="terminal_status",
                    message="Posted and Voided fixed asset disposals are immutable.",
                    value=current["status"],
                )
            )
        return errors

    def _validate_action(
        self,
        current: dict[str, Any],
        record: dict[str, Any],
        action_key: str,
        request: FixedAssetLifecycleActionRequest,
        asset: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        errors = self._validate_status_transition(current["status"], record["status"])
        if action_key in {"reject", "void"} and not request.reason.strip():
            errors.append(
                validation_error(
                    field="reason",
                    code="required",
                    message="A reason is required for reject and void actions.",
                )
            )
        if action_key in {"reject", "void"}:
            errors.extend(
                self.config_resolver_service.validate_active_reason_code(
                    request.reason,
                    module="Fixed Assets",
                    workflow=DISPOSAL_WORKFLOW,
                    reason_type="Reject" if action_key == "reject" else "Void",
                    field="reason",
                )
            )
        if action_key == "post":
            errors.extend(self._validate_asset(asset, require_identifier=True))
            errors.extend(self._validate_posting(record))
            errors.extend(self._validate_unposted_depreciation(record))
        return errors

    def _validate_disposal(self, record: dict[str, Any], asset: dict[str, Any] | None) -> list[dict[str, Any]]:
        errors = []
        for field in ["disposal_number", "disposal_date", "disposal_method"]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        if record.get("disposal_date") and self._parse_date(record["disposal_date"]) is None:
            errors.append(
                validation_error(
                    field="disposal_date",
                    code="invalid_date",
                    message="Disposal date must use YYYY-MM-DD.",
                    value=record["disposal_date"],
                )
            )
        if record.get("posting_date") and self._parse_date(record["posting_date"]) is None:
            errors.append(
                validation_error(
                    field="posting_date",
                    code="invalid_date",
                    message="Posting date must use YYYY-MM-DD.",
                    value=record["posting_date"],
                )
            )
        if record.get("disposal_method") and record["disposal_method"] not in DISPOSAL_METHODS:
            errors.append(
                validation_error(
                    field="disposal_method",
                    code="unsupported_disposal_method",
                    message="Disposal method must be Sale, Scrap, Donation, Retirement, Trade-In, Loss/Theft, or Other.",
                    value=record["disposal_method"],
                )
            )
        errors.extend(self._validate_asset(asset, require_identifier=bool(record["asset_id"] or record["asset_number"])))
        errors.extend(self._validate_amounts(record))
        errors.extend(self._validate_accounts(record))
        return errors

    def _validate_asset(self, asset: dict[str, Any] | None, *, require_identifier: bool) -> list[dict[str, Any]]:
        errors = []
        if not require_identifier:
            return [
                validation_error(
                    field="asset_id",
                    code="required",
                    message="Asset ID or asset number is required.",
                )
            ]
        if not asset:
            return [
                validation_error(
                    field="asset_id",
                    code="asset_not_found",
                    message="Fixed asset must exist.",
                )
            ]
        if asset["status"] in {"Disposed", "Retired"}:
            errors.append(
                validation_error(
                    field="asset_id",
                    code="terminal_asset_status",
                    message="Disposed or Retired assets cannot be disposed again.",
                    value=asset["status"],
                )
            )
        if asset["status"] != "Active":
            errors.append(
                validation_error(
                    field="asset_id",
                    code="asset_not_active",
                    message="Fixed asset must be Active.",
                    value=asset["status"],
                )
            )
        if asset["capitalization_status"] != "Capitalized":
            errors.append(
                validation_error(
                    field="asset_id",
                    code="asset_not_capitalized",
                    message="Fixed asset must be Capitalized.",
                    value=asset["capitalization_status"],
                )
            )
        return errors

    def _validate_amounts(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        proceeds = self._parse_money(record.get("disposal_proceeds", ""))
        costs = self._parse_money(record.get("disposal_costs", ""))
        net_book_value = self._parse_money(record.get("net_book_value_before_disposal", ""))
        if not record.get("_disposal_proceeds_valid", True) or proceeds is None:
            errors.append(
                validation_error(
                    field="disposal_proceeds",
                    code="invalid_money",
                    message="Disposal proceeds must be numeric.",
                    value=record.get("disposal_proceeds", ""),
                )
            )
        elif proceeds < ZERO_MONEY:
            errors.append(
                validation_error(
                    field="disposal_proceeds",
                    code="negative_amount",
                    message="Disposal proceeds must be greater than or equal to zero.",
                    value=record["disposal_proceeds"],
                )
            )
        if not record.get("_disposal_costs_valid", True) or costs is None:
            errors.append(
                validation_error(
                    field="disposal_costs",
                    code="invalid_money",
                    message="Disposal costs must be numeric.",
                    value=record.get("disposal_costs", ""),
                )
            )
        elif costs < ZERO_MONEY:
            errors.append(
                validation_error(
                    field="disposal_costs",
                    code="negative_amount",
                    message="Disposal costs must be greater than or equal to zero.",
                    value=record["disposal_costs"],
                )
            )
        expected_gain_loss = (proceeds or ZERO_MONEY) - (costs or ZERO_MONEY) - (net_book_value or ZERO_MONEY)
        if self._parse_money(record.get("gain_loss_amount", "")) != expected_gain_loss:
            errors.append(
                validation_error(
                    field="gain_loss_amount",
                    code="gain_loss_mismatch",
                    message="Gain/loss must equal proceeds minus costs minus net book value.",
                    value=record.get("gain_loss_amount", ""),
                )
            )
        return errors

    def _validate_accounts(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        account_fields = [
            "asset_account_code",
            "accumulated_depreciation_account_code",
            "gain_loss_account_code",
            "cash_or_receivable_account_code",
        ]
        supplied_account_codes = [
            str(record.get(field, "")).strip()
            for field in account_fields
            if str(record.get(field, "")).strip()
        ]
        if not supplied_account_codes:
            return errors
        accounts = self.accounts_service._read_accounts_without_mutation()
        account_by_code = {account["account_code"].lower(): account for account in accounts}
        for field in account_fields:
            account_code = str(record.get(field, "")).strip()
            if not account_code:
                continue
            account = account_by_code.get(account_code.lower())
            if not account:
                errors.append(
                    validation_error(
                        field=field,
                        code="account_not_found",
                        message="GL account code must exist.",
                        value=account_code,
                    )
                )
                continue
            if account["status"] != "Active" or not account["is_posting_account"]:
                errors.append(
                    validation_error(
                        field=field,
                        code="account_not_posting",
                        message="GL account must be an Active posting account.",
                        value=account_code,
                    )
                )
        return errors

    def _validate_posting(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        if not record.get("posting_date"):
            errors.append(
                validation_error(
                    field="posting_date",
                    code="required",
                    message="Posting date is required for disposal posting.",
                )
            )
        if not record.get("period_id"):
            errors.append(
                validation_error(
                    field="period_id",
                    code="required",
                    message="Fiscal period is required for disposal posting.",
                )
            )
        if record.get("posting_date"):
            open_period = self.fiscal_periods_service.get_open_posting_period(record["posting_date"])
            if not open_period:
                errors.append(
                    validation_error(
                        field="posting_date",
                        code="posting_period_not_open",
                        message="Posting date must resolve to an Open fiscal period.",
                        value=record["posting_date"],
                    )
                )
            elif record.get("period_id") and open_period["period_id"] != record["period_id"]:
                errors.append(
                    validation_error(
                        field="period_id",
                        code="period_mismatch",
                        message="Fiscal period must match the Open period for the disposal posting date.",
                        value=record["period_id"],
                    )
                )
        return errors

    def _validate_unposted_depreciation(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        if not self.depreciation_service:
            return []
        unposted = [
            schedule
            for schedule in self.depreciation_service._read_schedules_without_mutation()
            if schedule["asset_id"] == record["asset_id"] and schedule["status"] == "Approved"
        ]
        if not unposted:
            return []
        return [
            validation_error(
                field="asset_id",
                code="approved_depreciation_unposted",
                message="Approved but unposted depreciation schedules must be posted or voided before disposal posting.",
                value=[schedule["schedule_number"] for schedule in unposted],
            )
        ]

    def _validate_status_transition(self, current_status: str, target_status: str) -> list[dict[str, Any]]:
        errors = []
        if target_status not in LIFECYCLE_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Pending Approval, Approved, Posted, Rejected, or Voided.",
                    value=target_status,
                )
            )
            return errors
        if current_status in {"Posted", "Voided"}:
            errors.append(
                validation_error(
                    field="status",
                    code="terminal_status",
                    message="Posted and Voided lifecycle records are immutable.",
                    value=current_status,
                )
            )
            return errors
        if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_status_transition",
                    message=f"Cannot transition fixed asset disposal from {current_status} to {target_status}.",
                    value=target_status,
                )
            )
        return errors

    def _apply_disposal_posting(
        self,
        disposal: dict[str, Any],
        operation_id: str,
        timestamp: str,
        actor: str,
    ) -> None:
        assets = self.fixed_assets_service._read_assets_without_mutation()
        asset = self.fixed_assets_service._find_asset(assets, disposal["asset_id"])
        if not asset:
            raise HTTPException(status_code=404, detail=f"Fixed asset not found: {disposal['asset_id']}")
        updated_asset = {
            **asset,
            "status": "Disposed",
            "disposed_at": timestamp,
            "disposed_by": actor,
            "net_book_value": "0.00",
            "updated_at": timestamp,
            "updated_by": actor,
            "source_operation_id": operation_id,
        }
        self.fixed_assets_service._write_assets(
            [updated_asset if row["asset_id"] == asset["asset_id"] else row for row in assets]
        )

    def _book_value_for_asset(self, asset: dict[str, Any] | None) -> dict[str, Any]:
        if not asset:
            return {
                "acquisition_cost": "0.00",
                "accumulated_depreciation": "0.00",
                "net_book_value": "0.00",
            }
        if self.depreciation_service:
            book_value = self.depreciation_service.fixed_asset_net_book_value(asset["asset_id"])
            if book_value:
                return book_value
        return self.fixed_assets_service.asset_book_value(asset["asset_id"]) or {
            "acquisition_cost": asset.get("acquisition_cost", "0.00"),
            "accumulated_depreciation": asset.get("accumulated_depreciation", "0.00"),
            "net_book_value": asset.get("net_book_value", "0.00"),
        }

    def _preview(
        self,
        *,
        action: str,
        disposal: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        public_disposal = self._public_disposal(disposal)
        return build_preview_response(
            context=self._context(action, public_disposal["fixed_asset_disposal_id"]),
            request_summary=request_summary,
            preview_payload={
                "disposal": public_disposal,
                "status_before": status_before,
                "status_after": public_disposal["status"],
                "book_value": {
                    "acquisition_cost": public_disposal["acquisition_cost"],
                    "accumulated_depreciation": public_disposal["accumulated_depreciation"],
                    "net_book_value_before_disposal": public_disposal["net_book_value_before_disposal"],
                    "net_book_value_after_disposal": "0.00"
                    if public_disposal["status"] == "Posted"
                    else public_disposal["net_book_value_before_disposal"],
                },
                "accounting_impact": self._accounting_impact(public_disposal),
                "numbering_sequence": disposal.get("_numbering_sequence", {}),
                "approval_rule_applied": self.config_resolver_service.approval_rule_applied(
                    module="Fixed Assets",
                    workflow=DISPOSAL_WORKFLOW,
                    amount=public_disposal.get("disposal_proceeds", "0.00"),
                    currency="",
                ),
            },
            impact_summary={
                "disposal_records_to_write": 1 if not validation_errors else 0,
                "fixed_asset_update": public_disposal["status"] == "Posted" and not validation_errors,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "gl_journal": "future_work",
            },
            validation_errors=validation_errors,
        )

    def _accounting_impact(self, disposal: dict[str, Any]) -> dict[str, Any]:
        return {
            "asset_account_code": disposal["asset_account_code"],
            "accumulated_depreciation_account_code": disposal["accumulated_depreciation_account_code"],
            "gain_loss_account_code": disposal["gain_loss_account_code"],
            "cash_or_receivable_account_code": disposal["cash_or_receivable_account_code"],
            "acquisition_cost_credit": disposal["acquisition_cost"],
            "accumulated_depreciation_debit": disposal["accumulated_depreciation"],
            "proceeds_debit": disposal["disposal_proceeds"],
            "disposal_costs_debit": disposal["disposal_costs"],
            "gain_loss_amount": disposal["gain_loss_amount"],
            "journal_creation": "not_implemented",
        }

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _consume_numbering_sequence(
        self,
        preview: dict[str, Any],
        *,
        actor: str,
        operation_id: str,
        default_sequence_code: str,
        source_workflow: str,
    ) -> dict[str, Any]:
        numbering = preview["preview"].get("numbering_sequence", {})
        if numbering.get("source") != "sequence":
            return {"consumed": False, "source": numbering.get("source", "manual")}
        return self.config_resolver_service.consume_next_document_number_on_commit(
            sequence_code=numbering.get("sequence_code", default_sequence_code),
            expected_document_number=numbering.get("document_number", ""),
            actor=actor,
            operation_id=operation_id,
            source_workflow=source_workflow,
        )

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Fixed Assets",
            workflow=DISPOSAL_WORKFLOW,
            action=action,
            record_type="fixed_asset_disposal",
            record_id=record_id,
        )

    def _stamp_disposal(
        self,
        disposal: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_disposal(disposal),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": DISPOSAL_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        if record["status"] == "Pending Approval" and not record["submitted_at"]:
            record["submitted_at"] = timestamp
            record["submitted_by"] = actor
        if record["status"] == "Approved" and not record["approved_at"]:
            record["approved_at"] = timestamp
            record["approved_by"] = actor
        if record["status"] == "Rejected" and not record["rejected_at"]:
            record["rejected_at"] = timestamp
            record["rejected_by"] = actor
        if record["status"] == "Posted" and not record["posted_at"]:
            record["posted_at"] = timestamp
            record["posted_by"] = actor
        if record["status"] == "Voided" and not record["voided_at"]:
            record["voided_at"] = timestamp
            record["voided_by"] = actor
        return record

    def _result_summary(self, disposal: dict[str, Any]) -> dict[str, Any]:
        return {
            "disposal_number": disposal["disposal_number"],
            "asset_id": disposal["asset_id"],
            "asset_number": disposal["asset_number"],
            "disposal_method": disposal["disposal_method"],
            "status": disposal["status"],
            "approval_status": disposal["approval_status"],
            "acquisition_cost": disposal["acquisition_cost"],
            "accumulated_depreciation": disposal["accumulated_depreciation"],
            "net_book_value_before_disposal": disposal["net_book_value_before_disposal"],
            "disposal_proceeds": disposal["disposal_proceeds"],
            "disposal_costs": disposal["disposal_costs"],
            "gain_loss_amount": disposal["gain_loss_amount"],
            "posting_date": disposal["posting_date"],
            "period_id": disposal["period_id"],
            "journal_id": disposal["journal_id"],
        }

    def _find_disposal(
        self,
        disposals: list[dict[str, Any]],
        fixed_asset_disposal_id: str,
    ) -> dict[str, Any] | None:
        return next(
            (
                disposal
                for disposal in disposals
                if disposal["fixed_asset_disposal_id"] == fixed_asset_disposal_id
            ),
            None,
        )

    def _find_by_number(
        self,
        disposals: list[dict[str, Any]],
        disposal_number: str,
    ) -> dict[str, Any] | None:
        lookup = disposal_number.strip().lower()
        return next(
            (disposal for disposal in disposals if disposal["disposal_number"].lower() == lookup),
            None,
        )

    def _action_definition(self, action_key: str) -> tuple[str, str]:
        try:
            return LIFECYCLE_ACTIONS[action_key]
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Unsupported disposal action: {action_key}") from exc

    def _disposal_id(self, disposal_number: str) -> str:
        safe_number = "".join(ch if ch.isalnum() else "-" for ch in disposal_number.upper()).strip("-")
        return f"FAD-{safe_number or 'DISPOSAL'}"

    def _parse_money(self, value: Any) -> Decimal | None:
        try:
            return Decimal(str(value or "0")).quantize(ZERO_MONEY)
        except (InvalidOperation, ValueError):
            return None

    def _parse_date(self, value: Any) -> date | None:
        try:
            return date.fromisoformat(str(value or ""))
        except ValueError:
            return None

    def _format_money(self, value: Decimal) -> str:
        return format(value.quantize(ZERO_MONEY), "f")

    def _public_disposal(self, disposal: dict[str, Any]) -> dict[str, Any]:
        return {field: disposal.get(field, "") for field in FIXED_ASSET_DISPOSAL_FIELDS}

    def _from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in FIXED_ASSET_DISPOSAL_FIELDS}

    def _to_csv(self, disposal: dict[str, Any]) -> dict[str, str]:
        return {field: str(disposal.get(field, "")) for field in FIXED_ASSET_DISPOSAL_FIELDS}
