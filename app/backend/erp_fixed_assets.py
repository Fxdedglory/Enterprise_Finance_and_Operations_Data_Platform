"""Fixed Assets asset register and acquisition workflow service."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from app.backend.erp_chart_of_accounts import ChartOfAccountsService
from app.backend.erp_config_resolver import ERPConfigurationResolverService
from app.backend.erp_fiscal_periods import FiscalPeriodsService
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

FIXED_ASSET_FIELDS = [
    "asset_id",
    "asset_number",
    "asset_name",
    "asset_category",
    "asset_type",
    "description",
    "acquisition_date",
    "placed_in_service_date",
    "posting_date",
    "period_id",
    "acquisition_cost",
    "salvage_value",
    "depreciable_basis",
    "useful_life_months",
    "depreciation_method",
    "depreciation_start_date",
    "accumulated_depreciation",
    "net_book_value",
    "capitalization_status",
    "status",
    "location",
    "department",
    "custodian",
    "vendor_id",
    "ap_invoice_id",
    "po_id",
    "serial_number",
    "manufacturer",
    "model",
    "asset_account_code",
    "accumulated_depreciation_account_code",
    "depreciation_expense_account_code",
    "gain_loss_account_code",
    "notes",
    "capitalized_at",
    "capitalized_by",
    "retired_at",
    "retired_by",
    "disposed_at",
    "disposed_by",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
    "source_workflow",
    "source_operation_id",
]

ASSET_TYPES = {
    "Equipment",
    "Vehicle",
    "Furniture",
    "Building",
    "Leasehold Improvement",
    "Software",
    "Other",
}
DEPRECIATION_METHODS = {"Straight Line", "None"}
CAPITALIZATION_STATUSES = {"Draft", "Capitalized", "Not Capitalized"}
ASSET_STATUSES = {"Draft", "Active", "Impaired", "Retired", "Disposed"}
ALLOWED_STATUS_TRANSITIONS = {
    "Draft": {"Retired"},
    "Active": {"Impaired", "Retired"},
    "Impaired": {"Active", "Retired"},
    "Retired": set(),
    "Disposed": set(),
}
SOURCE_WORKFLOW = "Asset Register and Acquisition"
NUMBERING_SEQUENCE_CODE = "FIXED_ASSET"
DEFAULT_ACTOR = "fixed.assets@example.com"
ZERO_MONEY = Decimal("0.00")


class FixedAssetCreateRequest(BaseModel):
    asset_number: str = ""
    asset_name: str = ""
    asset_category: str = ""
    asset_type: str = "Equipment"
    description: str = ""
    acquisition_date: str = ""
    placed_in_service_date: str = ""
    posting_date: str = ""
    period_id: str = ""
    acquisition_cost: str = "0.00"
    salvage_value: str = "0.00"
    useful_life_months: str = ""
    depreciation_method: str = "Straight Line"
    depreciation_start_date: str = ""
    location: str = ""
    department: str = ""
    custodian: str = ""
    vendor_id: str = ""
    ap_invoice_id: str = ""
    po_id: str = ""
    serial_number: str = ""
    manufacturer: str = ""
    model: str = ""
    asset_account_code: str = ""
    accumulated_depreciation_account_code: str = ""
    depreciation_expense_account_code: str = ""
    gain_loss_account_code: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class FixedAssetUpdateRequest(BaseModel):
    asset_name: str = ""
    asset_category: str = ""
    asset_type: str = "Equipment"
    description: str = ""
    acquisition_date: str = ""
    placed_in_service_date: str = ""
    posting_date: str = ""
    period_id: str = ""
    acquisition_cost: str = "0.00"
    salvage_value: str = "0.00"
    useful_life_months: str = ""
    depreciation_method: str = "Straight Line"
    depreciation_start_date: str = ""
    location: str = ""
    department: str = ""
    custodian: str = ""
    vendor_id: str = ""
    ap_invoice_id: str = ""
    po_id: str = ""
    serial_number: str = ""
    manufacturer: str = ""
    model: str = ""
    asset_account_code: str = ""
    accumulated_depreciation_account_code: str = ""
    depreciation_expense_account_code: str = ""
    gain_loss_account_code: str = ""
    notes: str = ""
    actor: str = DEFAULT_ACTOR


class FixedAssetCapitalizationRequest(BaseModel):
    actor: str = DEFAULT_ACTOR
    placed_in_service_date: str = ""
    posting_date: str = ""
    period_id: str = ""


class FixedAssetStatusRequest(BaseModel):
    status: str
    actor: str = DEFAULT_ACTOR
    retired_date: str = ""


class FixedAssetsService:
    def __init__(
        self,
        *,
        assets_path: Path = ERP_DATA_ROOT / "fixed_assets.csv",
        accounts_service: ChartOfAccountsService | None = None,
        fiscal_periods_service: FiscalPeriodsService | None = None,
        config_resolver_service: ERPConfigurationResolverService | None = None,
        workflow_operations_path: Path = WORKFLOW_OPERATIONS_PATH,
    ) -> None:
        self.assets_path = assets_path
        self.accounts_service = accounts_service or ChartOfAccountsService(
            workflow_operations_path=workflow_operations_path
        )
        self.fiscal_periods_service = fiscal_periods_service or FiscalPeriodsService(
            workflow_operations_path=workflow_operations_path
        )
        self.config_resolver_service = config_resolver_service or ERPConfigurationResolverService(
            data_root=assets_path.parent,
            accounts_path=self.accounts_service.accounts_path,
            workflow_operations_path=workflow_operations_path,
        )
        self.workflow_operations_path = workflow_operations_path

    def ensure_fixed_assets_file(self) -> None:
        if not self.assets_path.exists():
            write_erp_csv(self.assets_path, [], FIXED_ASSET_FIELDS)

    def list_fixed_assets(self) -> list[dict[str, Any]]:
        self.ensure_fixed_assets_file()
        return sorted(
            [self._public_asset(asset) for asset in self._read_assets_without_mutation()],
            key=lambda asset: (asset["acquisition_date"], asset["asset_number"]),
            reverse=True,
        )

    def get_fixed_asset(self, asset_id: str) -> dict[str, Any]:
        self.ensure_fixed_assets_file()
        asset = self._find_asset(self._read_assets_without_mutation(), asset_id)
        if not asset:
            raise HTTPException(status_code=404, detail=f"Fixed asset not found: {asset_id}")
        return self._public_asset(asset)

    def is_depreciable_asset_eligible(self, asset_id_or_number: str) -> bool:
        asset = self._find_by_id_or_number(self._read_assets_without_mutation(), asset_id_or_number)
        return bool(asset and self._is_depreciable_asset(asset))

    def active_fixed_asset_lookup(self, asset_id_or_number: str = "") -> list[dict[str, Any]]:
        lookup = asset_id_or_number.strip().lower()
        return [
            self._public_asset(asset)
            for asset in self._read_assets_without_mutation()
            if asset["status"] == "Active"
            and (
                not lookup
                or asset["asset_id"].lower() == lookup
                or asset["asset_number"].lower() == lookup
            )
        ]

    def asset_book_value(self, asset_id_or_number: str) -> dict[str, Any] | None:
        asset = self._find_by_id_or_number(self._read_assets_without_mutation(), asset_id_or_number)
        if not asset:
            return None
        return {
            "asset_id": asset["asset_id"],
            "asset_number": asset["asset_number"],
            "acquisition_cost": asset["acquisition_cost"],
            "salvage_value": asset["salvage_value"],
            "depreciable_basis": asset["depreciable_basis"],
            "accumulated_depreciation": asset["accumulated_depreciation"],
            "net_book_value": asset["net_book_value"],
            "depreciation_method": asset["depreciation_method"],
            "depreciation_ready": self._is_depreciable_asset(asset),
        }

    def asset_register_reporting_inputs(self) -> list[dict[str, Any]]:
        return [
            {
                "asset_id": asset["asset_id"],
                "asset_number": asset["asset_number"],
                "asset_name": asset["asset_name"],
                "asset_category": asset["asset_category"],
                "asset_type": asset["asset_type"],
                "acquisition_date": asset["acquisition_date"],
                "placed_in_service_date": asset["placed_in_service_date"],
                "capitalization_status": asset["capitalization_status"],
                "status": asset["status"],
                "acquisition_cost": asset["acquisition_cost"],
                "accumulated_depreciation": asset["accumulated_depreciation"],
                "net_book_value": asset["net_book_value"],
                "location": asset["location"],
                "department": asset["department"],
                "custodian": asset["custodian"],
            }
            for asset in self._read_assets_without_mutation()
        ]

    def preview_create(self, request: FixedAssetCreateRequest) -> dict[str, Any]:
        assets = self._read_assets_without_mutation()
        record = self._new_asset(request)
        return self._preview(
            action="CREATE_FIXED_ASSET",
            asset=record,
            request_summary=request.model_dump(),
            validation_errors=self._validate_create(record, assets),
        )

    def commit_create(
        self,
        request: FixedAssetCreateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CREATE_FIXED_ASSET")
        preview = self.preview_create(request)
        self._raise_for_invalid_preview(preview)

        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        asset = preview["preview"]["asset"]
        context = self._context("CREATE_FIXED_ASSET", preview["record_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before="",
            status_after=asset["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary={
                **self._result_summary(asset),
                "numbering_sequence_code": preview["preview"].get("numbering_sequence", {}).get("sequence_code", ""),
                "generated_document_number": preview["preview"].get("numbering_sequence", {}).get("document_number", ""),
            },
            timestamp=timestamp,
        )
        record = self._stamp_asset(
            asset,
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
            created=True,
        )
        self._write_assets([*self._read_assets_without_mutation(), record])
        numbering = self._consume_numbering_sequence(preview, actor, audit_event["operation_id"])
        if numbering.get("consumed"):
            audit_event["result_summary"]["numbering_sequence_consumed"] = numbering
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"fixed_asset": self._public_asset(record), "numbering_sequence": numbering},
        )

    def preview_update(self, asset_id: str, request: FixedAssetUpdateRequest) -> dict[str, Any]:
        assets = self._read_assets_without_mutation()
        current = self._find_asset(assets, asset_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Fixed asset not found: {asset_id}")
        record = self._updated_asset(current, request)
        return self._preview(
            action="UPDATE_FIXED_ASSET",
            asset=record,
            status_before=current["status"],
            request_summary={"asset_id": asset_id, **request.model_dump()},
            validation_errors=self._validate_update(record, current),
        )

    def commit_update(
        self,
        asset_id: str,
        request: FixedAssetUpdateRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="UPDATE_FIXED_ASSET")
        preview = self.preview_update(asset_id, request)
        self._raise_for_invalid_preview(preview)

        assets = self._read_assets_without_mutation()
        current = self._find_asset(assets, asset_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Fixed asset not found: {asset_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        asset = preview["preview"]["asset"]
        context = self._context("UPDATE_FIXED_ASSET", current["asset_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=asset["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(asset),
            timestamp=timestamp,
        )
        record = self._stamp_asset(
            {**asset, "created_at": current["created_at"], "created_by": current["created_by"]},
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        self._replace_asset(assets, current["asset_id"], record)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"fixed_asset": self._public_asset(record)},
        )

    def preview_capitalize(
        self,
        asset_id: str,
        request: FixedAssetCapitalizationRequest,
    ) -> dict[str, Any]:
        assets = self._read_assets_without_mutation()
        current = self._find_asset(assets, asset_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Fixed asset not found: {asset_id}")
        record = self._capitalized_asset(current, request)
        return self._preview(
            action="CAPITALIZE_FIXED_ASSET",
            asset=record,
            status_before=current["status"],
            request_summary={"asset_id": asset_id, **request.model_dump()},
            validation_errors=self._validate_capitalization(record, current),
        )

    def commit_capitalize(
        self,
        asset_id: str,
        request: FixedAssetCapitalizationRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CAPITALIZE_FIXED_ASSET")
        preview = self.preview_capitalize(asset_id, request)
        self._raise_for_invalid_preview(preview)

        assets = self._read_assets_without_mutation()
        current = self._find_asset(assets, asset_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Fixed asset not found: {asset_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        asset = preview["preview"]["asset"]
        context = self._context("CAPITALIZE_FIXED_ASSET", current["asset_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=asset["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(asset),
            timestamp=timestamp,
        )
        record = self._stamp_asset(
            {
                **asset,
                "created_at": current["created_at"],
                "created_by": current["created_by"],
                "capitalized_at": timestamp,
                "capitalized_by": actor,
            },
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        self._replace_asset(assets, current["asset_id"], record)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"fixed_asset": self._public_asset(record)},
        )

    def preview_status_change(self, asset_id: str, request: FixedAssetStatusRequest) -> dict[str, Any]:
        assets = self._read_assets_without_mutation()
        current = self._find_asset(assets, asset_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Fixed asset not found: {asset_id}")
        target_status = request.status.strip()
        record = {**current, "status": target_status}
        if target_status == "Retired":
            record["retired_at"] = request.retired_date.strip() or date.today().isoformat()
        return self._preview(
            action="CHANGE_FIXED_ASSET_STATUS",
            asset=record,
            status_before=current["status"],
            request_summary={"asset_id": asset_id, **request.model_dump()},
            validation_errors=self._validate_status_change(current, target_status),
        )

    def commit_status_change(
        self,
        asset_id: str,
        request: FixedAssetStatusRequest,
        *,
        confirmation_header: str | None,
    ) -> dict[str, Any]:
        confirmed = enforce_confirm_generation_header(confirmation_header, action="CHANGE_FIXED_ASSET_STATUS")
        preview = self.preview_status_change(asset_id, request)
        self._raise_for_invalid_preview(preview)

        assets = self._read_assets_without_mutation()
        current = self._find_asset(assets, asset_id)
        if not current:
            raise HTTPException(status_code=404, detail=f"Fixed asset not found: {asset_id}")
        timestamp = normalize_timestamp()
        actor = request.actor or DEFAULT_ACTOR
        asset = preview["preview"]["asset"]
        context = self._context("CHANGE_FIXED_ASSET_STATUS", current["asset_id"])
        audit_event = create_audit_event(
            context=context,
            actor=actor,
            status_before=current["status"],
            status_after=asset["status"],
            confirm_generation=confirmed,
            preview_hash=preview["preview_hash"],
            request_summary=preview["request_summary"],
            result_summary=self._result_summary(asset),
            timestamp=timestamp,
        )
        record = self._stamp_asset(
            {**asset, "created_at": current["created_at"], "created_by": current["created_by"]},
            timestamp=timestamp,
            actor=actor,
            operation_id=audit_event["operation_id"],
        )
        if record["status"] == "Retired" and not record["retired_by"]:
            record["retired_by"] = actor
        self._replace_asset(assets, current["asset_id"], record)
        append_audit_event(audit_event, workflow_operations_path=self.workflow_operations_path)
        return build_commit_response(
            context=context,
            audit_event=audit_event,
            result_summary={"fixed_asset": self._public_asset(record)},
        )

    def _read_assets_without_mutation(self) -> list[dict[str, Any]]:
        if not self.assets_path.exists():
            return []
        return [self._from_csv(row) for row in read_erp_csv(self.assets_path)]

    def _write_assets(self, assets: list[dict[str, Any]]) -> None:
        write_erp_csv(
            self.assets_path,
            [self._to_csv(asset) for asset in assets],
            FIXED_ASSET_FIELDS,
        )

    def _replace_asset(self, assets: list[dict[str, Any]], asset_id: str, record: dict[str, Any]) -> None:
        self._write_assets([record if asset["asset_id"] == asset_id else asset for asset in assets])

    def _new_asset(self, request: FixedAssetCreateRequest) -> dict[str, Any]:
        numbering = self.config_resolver_service.resolve_document_number(
            request.asset_number,
            sequence_code=NUMBERING_SEQUENCE_CODE,
            module="Fixed Assets",
            document_type="Fixed Asset",
        )
        asset_number = numbering["document_number"]
        acquisition_cost = self._parse_money(request.acquisition_cost)
        salvage_value = self._parse_money(request.salvage_value)
        depreciation_method = request.depreciation_method.strip() or "Straight Line"
        placed_date = request.placed_in_service_date.strip()
        depreciation_start = request.depreciation_start_date.strip() or (
            placed_date if depreciation_method != "None" and placed_date else ""
        )
        asset = self._asset_with_amounts(
            {
                "asset_id": self._asset_id(asset_number),
                "asset_number": asset_number,
                "asset_name": request.asset_name.strip(),
                "asset_category": request.asset_category.strip(),
                "asset_type": request.asset_type.strip(),
                "description": request.description.strip(),
                "acquisition_date": request.acquisition_date.strip(),
                "placed_in_service_date": placed_date,
                "posting_date": request.posting_date.strip(),
                "period_id": request.period_id.strip(),
                "acquisition_cost": self._format_money(acquisition_cost or ZERO_MONEY),
                "salvage_value": self._format_money(salvage_value or ZERO_MONEY),
                "depreciable_basis": "0.00",
                "useful_life_months": request.useful_life_months.strip(),
                "depreciation_method": depreciation_method,
                "depreciation_start_date": depreciation_start,
                "accumulated_depreciation": "0.00",
                "net_book_value": self._format_money(acquisition_cost or ZERO_MONEY),
                "capitalization_status": "Draft",
                "status": "Draft",
                "location": request.location.strip(),
                "department": request.department.strip(),
                "custodian": request.custodian.strip(),
                "vendor_id": request.vendor_id.strip(),
                "ap_invoice_id": request.ap_invoice_id.strip(),
                "po_id": request.po_id.strip(),
                "serial_number": request.serial_number.strip(),
                "manufacturer": request.manufacturer.strip(),
                "model": request.model.strip(),
                "asset_account_code": request.asset_account_code.strip(),
                "accumulated_depreciation_account_code": request.accumulated_depreciation_account_code.strip(),
                "depreciation_expense_account_code": request.depreciation_expense_account_code.strip(),
                "gain_loss_account_code": request.gain_loss_account_code.strip(),
                "notes": request.notes.strip(),
                "capitalized_at": "",
                "capitalized_by": "",
                "retired_at": "",
                "retired_by": "",
                "disposed_at": "",
                "disposed_by": "",
                "created_at": "",
                "created_by": "",
                "updated_at": "",
                "updated_by": "",
                "source_workflow": SOURCE_WORKFLOW,
                "source_operation_id": "",
                "_acquisition_cost_valid": acquisition_cost is not None,
                "_salvage_value_valid": salvage_value is not None,
                "_useful_life_valid": self._parse_int(request.useful_life_months) is not None
                if request.useful_life_months.strip()
                else depreciation_method == "None",
            }
        )
        asset["_numbering_sequence"] = numbering["numbering_sequence"]
        return asset

    def _updated_asset(self, current: dict[str, Any], request: FixedAssetUpdateRequest) -> dict[str, Any]:
        asset = self._new_asset(
            FixedAssetCreateRequest(
                asset_number=current["asset_number"],
                asset_name=request.asset_name,
                asset_category=request.asset_category,
                asset_type=request.asset_type,
                description=request.description,
                acquisition_date=request.acquisition_date,
                placed_in_service_date=request.placed_in_service_date,
                posting_date=request.posting_date,
                period_id=request.period_id,
                acquisition_cost=request.acquisition_cost,
                salvage_value=request.salvage_value,
                useful_life_months=request.useful_life_months,
                depreciation_method=request.depreciation_method,
                depreciation_start_date=request.depreciation_start_date,
                location=request.location,
                department=request.department,
                custodian=request.custodian,
                vendor_id=request.vendor_id,
                ap_invoice_id=request.ap_invoice_id,
                po_id=request.po_id,
                serial_number=request.serial_number,
                manufacturer=request.manufacturer,
                model=request.model,
                asset_account_code=request.asset_account_code,
                accumulated_depreciation_account_code=request.accumulated_depreciation_account_code,
                depreciation_expense_account_code=request.depreciation_expense_account_code,
                gain_loss_account_code=request.gain_loss_account_code,
                notes=request.notes,
                actor=request.actor,
            )
        )
        return {
            **asset,
            "asset_id": current["asset_id"],
            "asset_number": current["asset_number"],
            "capitalization_status": current["capitalization_status"],
            "status": current["status"],
            "capitalized_at": current["capitalized_at"],
            "capitalized_by": current["capitalized_by"],
            "retired_at": current["retired_at"],
            "retired_by": current["retired_by"],
            "disposed_at": current["disposed_at"],
            "disposed_by": current["disposed_by"],
        }

    def _capitalized_asset(
        self,
        current: dict[str, Any],
        request: FixedAssetCapitalizationRequest,
    ) -> dict[str, Any]:
        placed_date = request.placed_in_service_date.strip() or current["placed_in_service_date"]
        posting_date = request.posting_date.strip() or current["posting_date"]
        period_id = request.period_id.strip() or current["period_id"]
        depreciation_start = current["depreciation_start_date"] or (
            placed_date if current["depreciation_method"] != "None" else ""
        )
        return {
            **current,
            "placed_in_service_date": placed_date,
            "posting_date": posting_date,
            "period_id": period_id,
            "depreciation_start_date": depreciation_start,
            "capitalization_status": "Capitalized",
            "status": "Active",
        }

    def _asset_with_amounts(self, asset: dict[str, Any]) -> dict[str, Any]:
        acquisition_cost = self._parse_money(asset["acquisition_cost"]) or ZERO_MONEY
        salvage_value = self._parse_money(asset["salvage_value"]) or ZERO_MONEY
        depreciable_basis = acquisition_cost - salvage_value
        return {
            **asset,
            "acquisition_cost": self._format_money(acquisition_cost),
            "salvage_value": self._format_money(salvage_value),
            "depreciable_basis": self._format_money(depreciable_basis if depreciable_basis > ZERO_MONEY else ZERO_MONEY),
            "accumulated_depreciation": self._format_money(ZERO_MONEY),
            "net_book_value": self._format_money(acquisition_cost),
        }

    def _validate_create(
        self,
        record: dict[str, Any],
        assets: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        errors = self._validate_asset(record)
        if record["asset_number"] and self._find_by_number(assets, record["asset_number"]):
            errors.append(
                validation_error(
                    field="asset_number",
                    code="duplicate",
                    message="Asset number must be unique.",
                    value=record["asset_number"],
                )
            )
        return errors

    def _validate_update(self, record: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
        errors = self._validate_asset(record)
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="immutable_status",
                    message="Only Draft fixed assets can be edited through the draft edit workflow.",
                    value=current["status"],
                )
            )
        if current["status"] in {"Retired", "Disposed"}:
            errors.append(
                validation_error(
                    field="status",
                    code="terminal_status",
                    message="Retired and Disposed assets are immutable.",
                    value=current["status"],
                )
            )
        return errors

    def _validate_asset(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        for field in ["asset_number", "asset_name", "asset_category", "asset_type", "acquisition_date", "depreciation_method"]:
            if not str(record.get(field, "")).strip():
                errors.append(
                    validation_error(
                        field=field,
                        code="required",
                        message=f"{field.replace('_', ' ').title()} is required.",
                    )
                )
        errors.extend(self._validate_type_and_method(record))
        errors.extend(self._validate_dates(record, capitalization=False))
        errors.extend(self._validate_amounts(record))
        errors.extend(self._validate_accounts(record))
        return errors

    def _validate_type_and_method(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        if record["asset_type"] not in ASSET_TYPES:
            errors.append(
                validation_error(
                    field="asset_type",
                    code="unsupported_asset_type",
                    message="Asset type must be Equipment, Vehicle, Furniture, Building, Leasehold Improvement, Software, or Other.",
                    value=record["asset_type"],
                )
            )
        if record["depreciation_method"] not in DEPRECIATION_METHODS:
            errors.append(
                validation_error(
                    field="depreciation_method",
                    code="unsupported_depreciation_method",
                    message="Depreciation method must be Straight Line or None.",
                    value=record["depreciation_method"],
                )
            )
        useful_life = self._parse_int(record.get("useful_life_months", ""))
        if record["depreciation_method"] != "None":
            if not str(record.get("useful_life_months", "")).strip():
                errors.append(
                    validation_error(
                        field="useful_life_months",
                        code="required",
                        message="Useful life months is required for depreciable assets.",
                    )
                )
            elif useful_life is None or useful_life <= 0:
                errors.append(
                    validation_error(
                        field="useful_life_months",
                        code="invalid_useful_life",
                        message="Useful life months must be greater than zero for depreciable assets.",
                        value=record.get("useful_life_months", ""),
                    )
                )
        return errors

    def _validate_dates(self, record: dict[str, Any], *, capitalization: bool) -> list[dict[str, Any]]:
        errors = []
        for field in ["acquisition_date", "placed_in_service_date", "posting_date", "depreciation_start_date"]:
            if not record.get(field):
                continue
            if self._parse_date(record[field]) is None:
                errors.append(
                    validation_error(
                        field=field,
                        code="invalid_date",
                        message=f"{field.replace('_', ' ').title()} must use YYYY-MM-DD.",
                        value=record[field],
                    )
                )
        if capitalization and record["depreciation_method"] != "None" and not record.get("placed_in_service_date"):
            errors.append(
                validation_error(
                    field="placed_in_service_date",
                    code="required",
                    message="Placed in service date is required before capitalization for depreciable assets.",
                )
            )
        return errors

    def _validate_amounts(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        acquisition_cost = self._parse_money(record.get("acquisition_cost", ""))
        salvage_value = self._parse_money(record.get("salvage_value", ""))
        if not record.get("_acquisition_cost_valid", True) or acquisition_cost is None:
            errors.append(
                validation_error(
                    field="acquisition_cost",
                    code="invalid_money",
                    message="Acquisition cost must be numeric.",
                    value=record.get("acquisition_cost", ""),
                )
            )
        elif acquisition_cost < ZERO_MONEY:
            errors.append(
                validation_error(
                    field="acquisition_cost",
                    code="negative_amount",
                    message="Acquisition cost must be greater than or equal to zero.",
                    value=record.get("acquisition_cost", ""),
                )
            )
        if not record.get("_salvage_value_valid", True) or salvage_value is None:
            errors.append(
                validation_error(
                    field="salvage_value",
                    code="invalid_money",
                    message="Salvage value must be numeric.",
                    value=record.get("salvage_value", ""),
                )
            )
        elif salvage_value < ZERO_MONEY:
            errors.append(
                validation_error(
                    field="salvage_value",
                    code="negative_amount",
                    message="Salvage value must be greater than or equal to zero.",
                    value=record.get("salvage_value", ""),
                )
            )
        if acquisition_cost is not None and salvage_value is not None and salvage_value > acquisition_cost:
            errors.append(
                validation_error(
                    field="salvage_value",
                    code="salvage_exceeds_cost",
                    message="Salvage value cannot exceed acquisition cost.",
                    value=record.get("salvage_value", ""),
                )
            )
        expected_basis = max((acquisition_cost or ZERO_MONEY) - (salvage_value or ZERO_MONEY), ZERO_MONEY)
        if self._parse_money(record.get("depreciable_basis", "")) != expected_basis:
            errors.append(
                validation_error(
                    field="depreciable_basis",
                    code="basis_mismatch",
                    message="Depreciable basis must equal acquisition cost minus salvage value.",
                    value=record.get("depreciable_basis", ""),
                )
            )
        if self._parse_money(record.get("accumulated_depreciation", "")) != ZERO_MONEY:
            errors.append(
                validation_error(
                    field="accumulated_depreciation",
                    code="initial_value_required",
                    message="Accumulated depreciation must initialize to zero.",
                    value=record.get("accumulated_depreciation", ""),
                )
            )
        if acquisition_cost is not None and self._parse_money(record.get("net_book_value", "")) != acquisition_cost:
            errors.append(
                validation_error(
                    field="net_book_value",
                    code="initial_value_required",
                    message="Net book value must initialize to acquisition cost.",
                    value=record.get("net_book_value", ""),
                )
            )
        return errors

    def _validate_accounts(self, record: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        supplied_account_codes = [
            str(record.get(field, "")).strip()
            for field in [
                "asset_account_code",
                "accumulated_depreciation_account_code",
                "depreciation_expense_account_code",
                "gain_loss_account_code",
            ]
            if str(record.get(field, "")).strip()
        ]
        if not supplied_account_codes:
            return errors
        accounts = self.accounts_service._read_accounts_without_mutation()
        account_by_code = {account["account_code"].lower(): account for account in accounts}
        for field in [
            "asset_account_code",
            "accumulated_depreciation_account_code",
            "depreciation_expense_account_code",
            "gain_loss_account_code",
        ]:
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

    def _validate_capitalization(self, record: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
        errors = []
        if current["status"] != "Draft":
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_status_transition",
                    message="Only Draft assets can be capitalized into Active status.",
                    value=current["status"],
                )
            )
        if current["status"] in {"Retired", "Disposed"}:
            errors.append(
                validation_error(
                    field="status",
                    code="terminal_status",
                    message="Retired and Disposed assets are immutable.",
                    value=current["status"],
                )
            )
        errors.extend(self._validate_asset(record))
        errors.extend(self._validate_dates(record, capitalization=True))
        if not record.get("posting_date"):
            errors.append(
                validation_error(
                    field="posting_date",
                    code="required",
                    message="Posting date is required for capitalization.",
                )
            )
        if not record.get("period_id"):
            errors.append(
                validation_error(
                    field="period_id",
                    code="required",
                    message="Fiscal period is required for capitalization.",
                )
            )
        if record.get("posting_date"):
            open_period = self._open_posting_period(record["posting_date"])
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
                        message="Fiscal period must match the Open period for the capitalization posting date.",
                        value=record["period_id"],
                    )
                )
        return errors

    def _open_posting_period(self, posting_date: str) -> dict[str, Any] | None:
        parsed_posting_date = self._parse_date(posting_date)
        if not parsed_posting_date:
            return None
        for period in self.fiscal_periods_service._read_periods_without_mutation():
            start_date = self._parse_date(period.get("start_date", ""))
            end_date = self._parse_date(period.get("end_date", ""))
            if period.get("status") == "Open" and start_date and end_date and start_date <= parsed_posting_date <= end_date:
                return period
        return None

    def _validate_status_change(self, current: dict[str, Any], target_status: str) -> list[dict[str, Any]]:
        errors = []
        if target_status not in ASSET_STATUSES:
            errors.append(
                validation_error(
                    field="status",
                    code="unsupported_status",
                    message="Status must be Draft, Active, Impaired, Retired, or Disposed.",
                    value=target_status,
                )
            )
        if target_status == current["status"]:
            errors.append(
                validation_error(
                    field="status",
                    code="no_change",
                    message="Target status must differ from current status.",
                    value=target_status,
                )
            )
        if current["status"] in {"Retired", "Disposed"}:
            errors.append(
                validation_error(
                    field="status",
                    code="terminal_status",
                    message="Retired and Disposed assets are terminal in this workflow.",
                    value=current["status"],
                )
            )
        if target_status == "Disposed":
            errors.append(
                validation_error(
                    field="status",
                    code="future_disposal_workflow",
                    message="Disposed status is reserved for a future disposal workflow with accounting support.",
                    value=target_status,
                )
            )
        if not errors and target_status not in ALLOWED_STATUS_TRANSITIONS.get(current["status"], set()):
            errors.append(
                validation_error(
                    field="status",
                    code="invalid_status_transition",
                    message=f"Cannot transition fixed asset from {current['status']} to {target_status}.",
                    value=target_status,
                )
            )
        return errors

    def _preview(
        self,
        *,
        action: str,
        asset: dict[str, Any],
        request_summary: dict[str, Any],
        validation_errors: list[dict[str, Any]],
        status_before: str = "",
    ) -> dict[str, Any]:
        public_asset = self._public_asset(asset)
        return build_preview_response(
            context=self._context(action, public_asset["asset_id"]),
            request_summary=request_summary,
            preview_payload={
                "asset": public_asset,
                "status_before": status_before,
                "status_after": public_asset["status"],
                "capitalization_status_after": public_asset["capitalization_status"],
                "book_value": self.asset_book_value(public_asset["asset_id"]) or self._book_value_from_asset(public_asset),
                "depreciation_readiness": self._depreciation_readiness(public_asset),
                "accounting_impact": self._accounting_impact(public_asset),
                "numbering_sequence": asset.get("_numbering_sequence", {}),
            },
            impact_summary={
                "records_to_write": 1 if not validation_errors else 0,
                "audit_event": "will_append_on_commit" if not validation_errors else "not_applicable",
                "depreciation_schedule": "future_work",
                "gl_journal": "future_work",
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

    def _accounting_impact(self, asset: dict[str, Any]) -> dict[str, Any]:
        return {
            "posting_date": asset.get("posting_date", ""),
            "period_id": asset.get("period_id", ""),
            "asset_account_code": asset.get("asset_account_code", ""),
            "accumulated_depreciation_account_code": asset.get("accumulated_depreciation_account_code", ""),
            "depreciation_expense_account_code": asset.get("depreciation_expense_account_code", ""),
            "gain_loss_account_code": asset.get("gain_loss_account_code", ""),
            "capitalized_cost": asset.get("acquisition_cost", "0.00"),
            "depreciable_basis": asset.get("depreciable_basis", "0.00"),
            "journal_creation": "not_implemented",
        }

    def _depreciation_readiness(self, asset: dict[str, Any]) -> dict[str, Any]:
        return {
            "depreciable": asset["depreciation_method"] != "None",
            "eligible_after_capitalization": self._is_depreciable_asset(asset),
            "method": asset["depreciation_method"],
            "useful_life_months": asset["useful_life_months"],
            "depreciation_start_date": asset["depreciation_start_date"],
            "schedule_generation": "future_work",
        }

    def _raise_for_invalid_preview(self, preview: dict[str, Any]) -> None:
        if preview["validation"]["valid"]:
            return
        raise HTTPException(status_code=422, detail=preview["validation"])

    def _context(self, action: str, record_id: str) -> WorkflowContext:
        return WorkflowContext(
            module="ERP",
            domain="Fixed Assets",
            workflow=SOURCE_WORKFLOW,
            action=action,
            record_type="fixed_asset",
            record_id=record_id,
        )

    def _stamp_asset(
        self,
        asset: dict[str, Any],
        *,
        timestamp: str,
        actor: str,
        operation_id: str,
        created: bool = False,
    ) -> dict[str, Any]:
        record = {
            **self._public_asset(asset),
            "updated_at": timestamp,
            "updated_by": actor,
            "source_workflow": SOURCE_WORKFLOW,
            "source_operation_id": operation_id,
        }
        if created:
            record["created_at"] = timestamp
            record["created_by"] = actor
        return record

    def _result_summary(self, asset: dict[str, Any]) -> dict[str, Any]:
        return {
            "asset_number": asset["asset_number"],
            "asset_name": asset["asset_name"],
            "asset_category": asset["asset_category"],
            "asset_type": asset["asset_type"],
            "acquisition_cost": asset["acquisition_cost"],
            "salvage_value": asset["salvage_value"],
            "depreciable_basis": asset["depreciable_basis"],
            "useful_life_months": asset["useful_life_months"],
            "depreciation_method": asset["depreciation_method"],
            "capitalization_status": asset["capitalization_status"],
            "net_book_value": asset["net_book_value"],
            "status": asset["status"],
        }

    def _book_value_from_asset(self, asset: dict[str, Any]) -> dict[str, Any]:
        return {
            "asset_id": asset["asset_id"],
            "asset_number": asset["asset_number"],
            "acquisition_cost": asset["acquisition_cost"],
            "salvage_value": asset["salvage_value"],
            "depreciable_basis": asset["depreciable_basis"],
            "accumulated_depreciation": asset["accumulated_depreciation"],
            "net_book_value": asset["net_book_value"],
            "depreciation_method": asset["depreciation_method"],
            "depreciation_ready": self._is_depreciable_asset(asset),
        }

    def _is_depreciable_asset(self, asset: dict[str, Any]) -> bool:
        return (
            asset.get("status") == "Active"
            and asset.get("capitalization_status") == "Capitalized"
            and asset.get("depreciation_method") != "None"
            and (self._parse_money(asset.get("depreciable_basis", "")) or ZERO_MONEY) > ZERO_MONEY
            and (self._parse_int(asset.get("useful_life_months", "")) or 0) > 0
        )

    def _find_asset(self, assets: list[dict[str, Any]], asset_id: str) -> dict[str, Any] | None:
        return next((asset for asset in assets if asset["asset_id"] == asset_id), None)

    def _find_by_number(self, assets: list[dict[str, Any]], asset_number: str) -> dict[str, Any] | None:
        lookup = asset_number.strip().lower()
        return next((asset for asset in assets if asset["asset_number"].lower() == lookup), None)

    def _find_by_id_or_number(
        self,
        assets: list[dict[str, Any]],
        asset_id_or_number: str,
    ) -> dict[str, Any] | None:
        lookup = asset_id_or_number.strip().lower()
        return next(
            (
                asset
                for asset in assets
                if asset["asset_id"].lower() == lookup or asset["asset_number"].lower() == lookup
            ),
            None,
        )

    def _asset_id(self, asset_number: str) -> str:
        safe_number = "".join(ch if ch.isalnum() else "-" for ch in asset_number.upper()).strip("-")
        return f"FA-{safe_number or 'ASSET'}"

    def _parse_money(self, value: Any) -> Decimal | None:
        try:
            return Decimal(str(value or "0")).quantize(ZERO_MONEY)
        except (InvalidOperation, ValueError):
            return None

    def _parse_int(self, value: Any) -> int | None:
        try:
            if str(value or "").strip() == "":
                return None
            return int(str(value).strip())
        except ValueError:
            return None

    def _parse_date(self, value: Any) -> date | None:
        try:
            return date.fromisoformat(str(value or ""))
        except ValueError:
            return None

    def _format_money(self, value: Decimal) -> str:
        return format(value.quantize(ZERO_MONEY), "f")

    def _public_asset(self, asset: dict[str, Any]) -> dict[str, Any]:
        return {field: asset.get(field, "") for field in FIXED_ASSET_FIELDS}

    def _from_csv(self, row: dict[str, str]) -> dict[str, Any]:
        return {field: row.get(field, "") for field in FIXED_ASSET_FIELDS}

    def _to_csv(self, asset: dict[str, Any]) -> dict[str, str]:
        return {field: str(asset.get(field, "")) for field in FIXED_ASSET_FIELDS}
