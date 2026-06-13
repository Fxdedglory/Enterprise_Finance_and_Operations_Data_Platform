"""Fixed Assets read-only report services."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from typing import Any

from fastapi import HTTPException

from app.backend.erp_depreciation import FixedAssetsDepreciationService
from app.backend.erp_fixed_asset_lifecycle import (
    FixedAssetDisposalsService,
    FixedAssetTransfersService,
)
from app.backend.erp_fixed_assets import FixedAssetsService
from app.backend.erp_workflow import normalize_timestamp

ZERO_MONEY = Decimal("0.00")
ONE_CENT = Decimal("0.01")


@dataclass(frozen=True)
class FixedAssetReportFilters:
    as_of_date: str = ""
    asset_id: str = ""
    asset_number: str = ""
    asset_category: str = ""
    asset_type: str = ""
    status: str = ""
    capitalization_status: str = ""
    department: str = ""
    location: str = ""
    custodian: str = ""
    depreciation_method: str = ""
    disposal_method: str = ""
    approval_status: str = ""
    start_date: str = ""
    end_date: str = ""
    include_disposed: bool = False
    include_retired: bool = False
    include_zero_book_value: bool = False


class FixedAssetReportsService:
    def __init__(
        self,
        *,
        fixed_assets_service: FixedAssetsService,
        depreciation_service: FixedAssetsDepreciationService,
        transfers_service: FixedAssetTransfersService,
        disposals_service: FixedAssetDisposalsService,
    ) -> None:
        self.fixed_assets_service = fixed_assets_service
        self.depreciation_service = depreciation_service
        self.transfers_service = transfers_service
        self.disposals_service = disposals_service

    def build_asset_register_report(
        self,
        filters: FixedAssetReportFilters | None = None,
    ) -> dict[str, Any]:
        active_filters = filters or FixedAssetReportFilters()
        self._validate_filters(active_filters)

        posted_depreciation = self._posted_depreciation_amounts()
        latest_transfer_dates = self._latest_posted_transfer_dates()
        posted_disposals = self._latest_posted_disposals()
        rows = []
        for asset in self.fixed_assets_service._read_assets_without_mutation():
            disposal = posted_disposals.get(asset["asset_id"])
            row = self._asset_register_row(
                asset,
                posted_depreciation=posted_depreciation.get(asset["asset_id"], ZERO_MONEY),
                last_transfer_date=latest_transfer_dates.get(asset["asset_id"], ""),
                disposal=disposal,
            )
            if self._asset_register_matches_filters(row, active_filters):
                rows.append(row)

        rows.sort(key=lambda row: (row["asset_number"], row["asset_id"]))
        totals = self._asset_register_totals(rows)
        return {
            "report": "Fixed Asset Register",
            "status": "ok",
            "rows": rows,
            "row_count": len(rows),
            **totals,
            "generated_at": normalize_timestamp(),
            "as_of_date": active_filters.as_of_date,
            "filters_applied": self._filters_applied(active_filters),
            "read_only": True,
            "audit_behavior": "Report GET requests do not append workflow operation events.",
        }

    def build_depreciation_forecast_report(
        self,
        filters: FixedAssetReportFilters | None = None,
    ) -> dict[str, Any]:
        active_filters = filters or FixedAssetReportFilters()
        self._validate_filters(active_filters)

        posted_depreciation = self._posted_depreciation_amounts()
        rows = []
        for asset in self.fixed_assets_service._read_assets_without_mutation():
            if not self._forecast_asset_matches_filters(asset, active_filters):
                continue
            rows.extend(
                self._forecast_rows_for_asset(
                    asset,
                    active_filters,
                    posted_depreciation.get(asset["asset_id"], ZERO_MONEY),
                )
            )

        rows.sort(key=lambda row: (row["forecast_date"], row["asset_number"], row["forecast_period_id"]))
        totals = self._depreciation_forecast_totals(rows)
        return {
            "report": "Depreciation Forecast",
            "status": "ok",
            "rows": rows,
            "row_count": len(rows),
            **totals,
            "generated_at": normalize_timestamp(),
            "as_of_date": active_filters.as_of_date,
            "filters_applied": self._filters_applied(active_filters),
            "read_only": True,
            "audit_behavior": "Report GET requests do not append workflow operation events.",
        }

    def build_disposal_register_report(
        self,
        filters: FixedAssetReportFilters | None = None,
    ) -> dict[str, Any]:
        active_filters = filters or FixedAssetReportFilters()
        self._validate_filters(active_filters)

        assets_by_id = {
            asset["asset_id"]: asset
            for asset in self.fixed_assets_service._read_assets_without_mutation()
        }
        rows = []
        for disposal in self.disposals_service._read_disposals_without_mutation():
            asset = assets_by_id.get(disposal["asset_id"], {})
            row = self._disposal_register_row(disposal, asset)
            if self._disposal_register_matches_filters(row, active_filters):
                rows.append(row)

        rows.sort(
            key=lambda row: (
                row["disposal_date"],
                row["disposal_number"],
                row["fixed_asset_disposal_id"],
            ),
            reverse=True,
        )
        totals = self._disposal_register_totals(rows)
        return {
            "report": "Fixed Asset Disposal Register",
            "status": "ok",
            "rows": rows,
            "row_count": len(rows),
            **totals,
            "generated_at": normalize_timestamp(),
            "filters_applied": self._filters_applied(active_filters),
            "read_only": True,
            "audit_behavior": "Report GET requests do not append workflow operation events.",
        }

    def _asset_register_row(
        self,
        asset: dict[str, Any],
        *,
        posted_depreciation: Decimal,
        last_transfer_date: str,
        disposal: dict[str, Any] | None,
    ) -> dict[str, Any]:
        acquisition_cost = self._parse_money(asset.get("acquisition_cost", ""))
        salvage_value = self._parse_money(asset.get("salvage_value", ""))
        depreciable_basis = self._parse_money(asset.get("depreciable_basis", ""))
        recorded_accumulated = self._parse_money(asset.get("accumulated_depreciation", ""))
        accumulated = max(recorded_accumulated, posted_depreciation)
        if asset.get("status") == "Disposed":
            net_book_value = self._parse_money(asset.get("net_book_value", ""))
        else:
            net_book_value = max(acquisition_cost - accumulated, salvage_value)
        book_value = self.fixed_assets_service.asset_book_value(asset["asset_id"]) or {}
        if book_value and recorded_accumulated >= posted_depreciation:
            accumulated = self._parse_money(book_value.get("accumulated_depreciation", ""))
            net_book_value = self._parse_money(book_value.get("net_book_value", ""))
        return {
            "asset_id": asset["asset_id"],
            "asset_number": asset["asset_number"],
            "asset_name": asset["asset_name"],
            "asset_category": asset["asset_category"],
            "asset_type": asset["asset_type"],
            "capitalization_status": asset["capitalization_status"],
            "status": asset["status"],
            "acquisition_date": asset["acquisition_date"],
            "placed_in_service_date": asset["placed_in_service_date"],
            "acquisition_cost": self._format_money(acquisition_cost),
            "salvage_value": self._format_money(salvage_value),
            "depreciable_basis": self._format_money(depreciable_basis),
            "accumulated_depreciation": self._format_money(accumulated),
            "net_book_value": self._format_money(net_book_value),
            "depreciation_method": asset["depreciation_method"],
            "useful_life_months": asset["useful_life_months"],
            "depreciation_start_date": asset["depreciation_start_date"],
            "location": asset["location"],
            "department": asset["department"],
            "custodian": asset["custodian"],
            "vendor_id": asset["vendor_id"],
            "ap_invoice_id": asset["ap_invoice_id"],
            "po_id": asset["po_id"],
            "last_transfer_date": last_transfer_date,
            "disposal_date": disposal.get("disposal_date", "") if disposal else asset.get("disposed_at", ""),
            "disposal_method": disposal.get("disposal_method", "") if disposal else "",
            "gain_loss_amount": disposal.get("gain_loss_amount", "0.00") if disposal else "0.00",
            "lifecycle_note": self._asset_lifecycle_note(asset, disposal, last_transfer_date),
        }

    def _forecast_rows_for_asset(
        self,
        asset: dict[str, Any],
        filters: FixedAssetReportFilters,
        posted_depreciation: Decimal,
    ) -> list[dict[str, Any]]:
        acquisition_cost = self._parse_money(asset.get("acquisition_cost", ""))
        salvage_value = self._parse_money(asset.get("salvage_value", ""))
        depreciable_basis = self._parse_money(asset.get("depreciable_basis", ""))
        recorded_accumulated = self._parse_money(asset.get("accumulated_depreciation", ""))
        accumulated = max(recorded_accumulated, posted_depreciation)
        remaining = max(depreciable_basis - accumulated, ZERO_MONEY)
        useful_life = self._parse_int(asset.get("useful_life_months", ""))
        if remaining <= ZERO_MONEY and not filters.include_zero_book_value:
            return []
        if useful_life <= 0 or asset.get("depreciation_method") == "None":
            return []

        monthly_amount = (depreciable_basis / Decimal(useful_life)).quantize(ONE_CENT)
        if monthly_amount <= ZERO_MONEY:
            return []
        remaining_life_months = int((remaining / monthly_amount).to_integral_value(rounding=ROUND_CEILING))
        posted_line_count = self._posted_line_count(asset["asset_id"])
        start_date = self._parse_date(asset.get("depreciation_start_date", "")) or self._parse_date(
            asset.get("placed_in_service_date", "")
        )
        if start_date is None:
            return []
        forecast_start = self.depreciation_service._add_months(start_date, posted_line_count)
        as_of = self._parse_date(filters.as_of_date)
        if as_of and forecast_start < as_of:
            forecast_start = as_of

        rows = []
        projected_accumulated = accumulated
        remaining_to_forecast = remaining
        max_lines = max(remaining_life_months, 0)
        for index in range(max_lines):
            if remaining_to_forecast <= ZERO_MONEY:
                break
            forecast_date = self.depreciation_service._add_months(forecast_start, index)
            if not self._date_in_range(forecast_date.isoformat(), filters.start_date, filters.end_date):
                continue
            amount = min(monthly_amount, remaining_to_forecast)
            if remaining_to_forecast - amount < ONE_CENT:
                amount = remaining_to_forecast
            projected_accumulated += amount
            remaining_to_forecast -= amount
            period = self.depreciation_service._period_for_date(forecast_date)
            projected_nbv = max(acquisition_cost - projected_accumulated, salvage_value)
            rows.append(
                {
                    "asset_id": asset["asset_id"],
                    "asset_number": asset["asset_number"],
                    "asset_name": asset["asset_name"],
                    "asset_category": asset["asset_category"],
                    "asset_type": asset["asset_type"],
                    "depreciation_method": asset["depreciation_method"],
                    "depreciation_start_date": asset["depreciation_start_date"],
                    "useful_life_months": asset["useful_life_months"],
                    "acquisition_cost": self._format_money(acquisition_cost),
                    "salvage_value": self._format_money(salvage_value),
                    "depreciable_basis": self._format_money(depreciable_basis),
                    "accumulated_depreciation": self._format_money(accumulated),
                    "net_book_value": self._format_money(max(acquisition_cost - accumulated, salvage_value)),
                    "remaining_depreciable_amount": self._format_money(remaining),
                    "remaining_life_months": str(max_lines),
                    "forecast_period_id": period.get("period_id", f"FP-{forecast_date.year}-{forecast_date.month}"),
                    "forecast_period_name": period.get("period_name", f"FY{forecast_date.year} P{forecast_date.month}"),
                    "forecast_date": forecast_date.isoformat(),
                    "forecast_depreciation_amount": self._format_money(amount),
                    "projected_accumulated_depreciation": self._format_money(projected_accumulated),
                    "projected_net_book_value": self._format_money(projected_nbv),
                    "forecast_note": "Straight-line forecast from committed fixed asset book values.",
                }
            )
        return rows

    def _disposal_register_row(
        self,
        disposal: dict[str, Any],
        asset: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "fixed_asset_disposal_id": disposal["fixed_asset_disposal_id"],
            "disposal_number": disposal["disposal_number"],
            "asset_id": disposal["asset_id"],
            "asset_number": disposal["asset_number"],
            "asset_name": disposal["asset_name"] or asset.get("asset_name", ""),
            "asset_category": asset.get("asset_category", ""),
            "asset_type": asset.get("asset_type", ""),
            "disposal_date": disposal["disposal_date"],
            "posting_date": disposal["posting_date"],
            "period_id": disposal["period_id"],
            "disposal_method": disposal["disposal_method"],
            "status": disposal["status"],
            "approval_status": disposal["approval_status"],
            "acquisition_cost": self._format_money(self._parse_money(disposal["acquisition_cost"])),
            "accumulated_depreciation": self._format_money(
                self._parse_money(disposal["accumulated_depreciation"])
            ),
            "net_book_value_before_disposal": self._format_money(
                self._parse_money(disposal["net_book_value_before_disposal"])
            ),
            "disposal_proceeds": self._format_money(self._parse_money(disposal["disposal_proceeds"])),
            "disposal_costs": self._format_money(self._parse_money(disposal["disposal_costs"])),
            "gain_loss_amount": self._format_money(self._parse_money(disposal["gain_loss_amount"])),
            "journal_id": disposal["journal_id"],
            "buyer_or_recipient": disposal["buyer_or_recipient"],
            "reference_number": disposal["reference_number"],
            "posted_at": disposal["posted_at"],
            "posted_by": disposal["posted_by"],
            "department": asset.get("department", ""),
            "location": asset.get("location", ""),
            "custodian": asset.get("custodian", ""),
        }

    def _asset_register_matches_filters(
        self,
        row: dict[str, Any],
        filters: FixedAssetReportFilters,
    ) -> bool:
        if not self._asset_identity_matches(row, filters):
            return False
        if filters.status:
            if row["status"].lower() != filters.status.lower():
                return False
        elif row["status"] == "Disposed" and not filters.include_disposed:
            return False
        elif row["status"] == "Retired" and not filters.include_retired:
            return False
        if filters.capitalization_status:
            if row["capitalization_status"].lower() != filters.capitalization_status.lower():
                return False
        elif row["capitalization_status"] != "Capitalized":
            return False
        if not self._asset_dimension_matches(row, filters):
            return False
        if not self._date_in_range(row["acquisition_date"], filters.start_date, filters.end_date):
            return False
        as_of = self._parse_date(filters.as_of_date)
        acquisition_date = self._parse_date(row["acquisition_date"])
        return not (as_of and acquisition_date and acquisition_date > as_of)

    def _forecast_asset_matches_filters(
        self,
        asset: dict[str, Any],
        filters: FixedAssetReportFilters,
    ) -> bool:
        if not self._asset_identity_matches(asset, filters):
            return False
        if filters.status:
            if asset["status"].lower() != filters.status.lower():
                return False
        elif asset["status"] in {"Disposed", "Retired"}:
            return False
        if filters.capitalization_status:
            if asset["capitalization_status"].lower() != filters.capitalization_status.lower():
                return False
        elif asset["capitalization_status"] != "Capitalized":
            return False
        if asset["depreciation_method"] == "None":
            return False
        if filters.depreciation_method and asset["depreciation_method"].lower() != filters.depreciation_method.lower():
            return False
        return self._asset_dimension_matches(asset, filters)

    def _disposal_register_matches_filters(
        self,
        row: dict[str, Any],
        filters: FixedAssetReportFilters,
    ) -> bool:
        if not self._asset_identity_matches(row, filters):
            return False
        if not self._asset_dimension_matches(row, filters):
            return False
        if filters.disposal_method and row["disposal_method"].lower() != filters.disposal_method.lower():
            return False
        if filters.status and row["status"].lower() != filters.status.lower():
            return False
        if filters.approval_status and row["approval_status"].lower() != filters.approval_status.lower():
            return False
        if not self._date_in_range(row["disposal_date"], filters.start_date, filters.end_date):
            return False
        as_of = self._parse_date(filters.as_of_date)
        disposal_date = self._parse_date(row["disposal_date"])
        return not (as_of and disposal_date and disposal_date > as_of)

    def _asset_identity_matches(
        self,
        row: dict[str, Any],
        filters: FixedAssetReportFilters,
    ) -> bool:
        if filters.asset_id and row.get("asset_id", "").lower() != filters.asset_id.lower():
            return False
        if filters.asset_number and row.get("asset_number", "").lower() != filters.asset_number.lower():
            return False
        return True

    def _asset_dimension_matches(
        self,
        row: dict[str, Any],
        filters: FixedAssetReportFilters,
    ) -> bool:
        if filters.asset_category and row.get("asset_category", "").lower() != filters.asset_category.lower():
            return False
        if filters.asset_type and row.get("asset_type", "").lower() != filters.asset_type.lower():
            return False
        if filters.department and row.get("department", "").lower() != filters.department.lower():
            return False
        if filters.location and row.get("location", "").lower() != filters.location.lower():
            return False
        if filters.custodian and row.get("custodian", "").lower() != filters.custodian.lower():
            return False
        return True

    def _asset_register_totals(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "asset_count": len(rows),
            "active_asset_count": sum(1 for row in rows if row["status"] == "Active"),
            "disposed_asset_count": sum(1 for row in rows if row["status"] == "Disposed"),
            "retired_asset_count": sum(1 for row in rows if row["status"] == "Retired"),
            "total_acquisition_cost": self._sum_money(rows, "acquisition_cost"),
            "total_depreciable_basis": self._sum_money(rows, "depreciable_basis"),
            "total_accumulated_depreciation": self._sum_money(rows, "accumulated_depreciation"),
            "total_net_book_value": self._sum_money(rows, "net_book_value"),
        }

    def _depreciation_forecast_totals(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        asset_ids = {row["asset_id"] for row in rows}
        remaining_by_asset = {
            row["asset_id"]: self._parse_money(row["remaining_depreciable_amount"])
            for row in rows
        }
        return {
            "forecast_line_count": len(rows),
            "asset_count": len(asset_ids),
            "total_remaining_depreciable_amount": self._format_money(sum(remaining_by_asset.values(), ZERO_MONEY)),
            "total_forecast_depreciation_amount": self._sum_money(rows, "forecast_depreciation_amount"),
        }

    def _disposal_register_totals(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "disposal_count": len(rows),
            "posted_disposal_count": sum(1 for row in rows if row["status"] == "Posted"),
            "total_acquisition_cost": self._sum_money(rows, "acquisition_cost"),
            "total_accumulated_depreciation": self._sum_money(rows, "accumulated_depreciation"),
            "total_net_book_value_before_disposal": self._sum_money(rows, "net_book_value_before_disposal"),
            "total_disposal_proceeds": self._sum_money(rows, "disposal_proceeds"),
            "total_disposal_costs": self._sum_money(rows, "disposal_costs"),
            "total_gain_loss_amount": self._sum_money(rows, "gain_loss_amount"),
        }

    def _posted_depreciation_amounts(self) -> dict[str, Decimal]:
        return {
            item["asset_id"]: self._parse_money(item["posted_depreciation_amount"])
            for item in self.depreciation_service.posted_depreciation_by_asset()
        }

    def _posted_line_count(self, asset_id: str) -> int:
        return sum(
            1
            for line in self.depreciation_service._read_lines_without_mutation()
            if line["asset_id"] == asset_id and line["status"] == "Posted"
        )

    def _latest_posted_transfer_dates(self) -> dict[str, str]:
        latest: dict[str, str] = {}
        for transfer in self.transfers_service._read_transfers_without_mutation():
            if transfer["status"] != "Posted":
                continue
            asset_id = transfer["asset_id"]
            transfer_date = transfer["transfer_date"]
            if transfer_date and transfer_date > latest.get(asset_id, ""):
                latest[asset_id] = transfer_date
        return latest

    def _latest_posted_disposals(self) -> dict[str, dict[str, Any]]:
        latest: dict[str, dict[str, Any]] = {}
        for disposal in self.disposals_service._read_disposals_without_mutation():
            if disposal["status"] != "Posted":
                continue
            asset_id = disposal["asset_id"]
            if disposal["disposal_date"] >= latest.get(asset_id, {}).get("disposal_date", ""):
                latest[asset_id] = disposal
        return latest

    def _asset_lifecycle_note(
        self,
        asset: dict[str, Any],
        disposal: dict[str, Any] | None,
        last_transfer_date: str,
    ) -> str:
        if disposal:
            return f"Disposed by {disposal['disposal_method']} on {disposal['disposal_date']}."
        if asset.get("status") == "Retired":
            return f"Retired on {asset.get('retired_at', '') or 'unknown date'}."
        if last_transfer_date:
            return f"Latest posted transfer on {last_transfer_date}."
        if asset.get("depreciation_method") == "None":
            return "Capitalized non-depreciable asset."
        if asset.get("capitalization_status") == "Capitalized":
            return "Active fixed asset register record."
        return "Draft or not-capitalized asset record."

    def _validate_filters(self, filters: FixedAssetReportFilters) -> None:
        for field in ["as_of_date", "start_date", "end_date"]:
            value = getattr(filters, field)
            if value and self._parse_date(value) is None:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "field": field,
                        "code": "invalid_date",
                        "message": f"{field.replace('_', ' ').title()} must use YYYY-MM-DD.",
                    },
                )
        start_date = self._parse_date(filters.start_date)
        end_date = self._parse_date(filters.end_date)
        if start_date and end_date and start_date > end_date:
            raise HTTPException(
                status_code=422,
                detail={
                    "field": "end_date",
                    "code": "invalid_range",
                    "message": "Start date must be before or equal to end date.",
                },
            )

    def _date_in_range(self, value: str, start: str, end: str) -> bool:
        parsed_value = self._parse_date(value)
        start_date = self._parse_date(start)
        end_date = self._parse_date(end)
        if start_date and (parsed_value is None or parsed_value < start_date):
            return False
        if end_date and (parsed_value is None or parsed_value > end_date):
            return False
        return True

    def _filters_applied(self, filters: FixedAssetReportFilters) -> dict[str, Any]:
        applied = {}
        for field in [
            "as_of_date",
            "asset_id",
            "asset_number",
            "asset_category",
            "asset_type",
            "status",
            "capitalization_status",
            "department",
            "location",
            "custodian",
            "depreciation_method",
            "disposal_method",
            "approval_status",
            "start_date",
            "end_date",
        ]:
            value = getattr(filters, field)
            if value:
                applied[field] = value
        for field in ["include_disposed", "include_retired", "include_zero_book_value"]:
            if getattr(filters, field):
                applied[field] = True
        return applied

    def _sum_money(self, rows: list[dict[str, Any]], field: str) -> str:
        return self._format_money(sum((self._parse_money(row.get(field, "")) for row in rows), ZERO_MONEY))

    def _parse_money(self, value: Any) -> Decimal:
        try:
            return Decimal(str(value or "0")).quantize(ZERO_MONEY)
        except (InvalidOperation, ValueError):
            return ZERO_MONEY

    def _parse_int(self, value: Any) -> int:
        try:
            if str(value or "").strip() == "":
                return 0
            return int(str(value).strip())
        except ValueError:
            return 0

    def _format_money(self, value: Decimal) -> str:
        return format(value.quantize(ZERO_MONEY), "f")

    def _parse_date(self, value: str) -> date | None:
        if not value:
            return None
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            return None
