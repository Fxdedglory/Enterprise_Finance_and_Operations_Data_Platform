"""Generate SAP HANA-like manufacturing and operations source extracts."""

from __future__ import annotations

import argparse
import os
import random
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.simulator_common import (  # noqa: E402
    SITES,
    day,
    timestamp,
    utc_now,
    with_metadata,
    write_csv,
)

SOURCE_SYSTEM = "SAP_HANA_OPERATIONS"

MATERIALS = [
    ("MAT-ALLO-001", "Cortical Allograft Matrix", "FINISHED_GOOD", "Allograft", "EA", 365),
    ("MAT-ALLO-002", "Demineralized Bone Fiber", "FINISHED_GOOD", "Allograft", "EA", 365),
    ("MAT-XENO-001", "Porcine Collagen Scaffold", "FINISHED_GOOD", "Xenograft", "EA", 270),
    ("MAT-WIP-001", "Sterilized Intermediate Matrix", "WIP", "Intermediate", "EA", 90),
    ("MAT-RAW-001", "Sterile Buffer Reagent", "RAW", "Reagent", "L", 180),
    ("MAT-PKG-001", "Validated Cold-Chain Shipper", "PACKAGING", "Packaging", "EA", 730),
]

OPERATIONS = [
    ("OP-010", "Receipt and quarantine", "Receiving", 45, 0, 99.0),
    ("OP-020", "Aseptic preparation", "Cleanroom", 120, 60, 96.0),
    ("OP-030", "Processing and shaping", "Processing", 180, 150, 94.0),
    ("OP-040", "Sterilization release", "Quality", 75, 45, 98.0),
    ("OP-050", "Packaging and labeling", "Packaging", 60, 30, 99.5),
]

PLANT_PROFILES = {
    "PLT-001": {
        "preferred_materials": ["MAT-ALLO-001", "MAT-ALLO-002"],
        "capacity_bias": 1.15,
        "quality_event_rate": 0.18,
        "yield_floor": 0.93,
        "status_summary": "Released orders",
    },
    "PLT-002": {
        "preferred_materials": ["MAT-ALLO-002", "MAT-WIP-001"],
        "capacity_bias": 1.0,
        "quality_event_rate": 0.22,
        "yield_floor": 0.9,
        "status_summary": "Material watch",
    },
    "PLT-003": {
        "preferred_materials": ["MAT-XENO-001", "MAT-PKG-001"],
        "capacity_bias": 0.9,
        "quality_event_rate": 0.16,
        "yield_floor": 0.94,
        "status_summary": "Distribution",
    },
    "PLT-004": {
        "preferred_materials": ["MAT-WIP-001", "MAT-ALLO-001"],
        "capacity_bias": 0.8,
        "quality_event_rate": 0.28,
        "yield_floor": 0.87,
        "status_summary": "Constrained",
    },
    "PLT-005": {
        "preferred_materials": ["MAT-XENO-001", "MAT-RAW-001"],
        "capacity_bias": 0.85,
        "quality_event_rate": 0.34,
        "yield_floor": 0.84,
        "status_summary": "QA hold watch",
    },
    "PLT-006": {
        "preferred_materials": ["MAT-PKG-001", "MAT-ALLO-001"],
        "capacity_bias": 0.95,
        "quality_event_rate": 0.2,
        "yield_floor": 0.91,
        "status_summary": "Normal",
    },
    "PLT-007": {
        "preferred_materials": ["MAT-ALLO-001", "MAT-XENO-001"],
        "capacity_bias": 0.75,
        "quality_event_rate": 0.31,
        "yield_floor": 0.85,
        "status_summary": "Cold-chain constraint",
    },
}


def _metadata(
    rows_by_table: dict[str, tuple[str, list[dict[str, object]]]],
    batch_id: str,
    extracted_at: str,
) -> dict[str, list[dict[str, object]]]:
    return {
        table: with_metadata(
            rows,
            source_system=SOURCE_SYSTEM,
            source_table=table,
            primary_key_field=pk,
            batch_id=batch_id,
            extracted_at=extracted_at,
        )
        for table, (pk, rows) in rows_by_table.items()
    }


def build_sap_rows(seed: int = 42, scale: int = 1) -> dict[str, list[dict[str, object]]]:
    rng = random.Random(seed + 1200)
    extracted_at = utc_now()
    batch_id = f"seed-sap-{seed}-{scale}"

    plants = [
        {
            "plant_id": f"PLT-{idx + 1:03d}",
            "plant_code": f"P{idx + 1:03d}",
            "plant_name": site["site_name"],
            "site_id": site["site_id"],
            "city": site["city"],
            "state_region": site["state_region"],
            "country": site["country"],
            "timezone": site["timezone"],
            "plant_status": "Active",
        }
        for idx, site in enumerate(SITES)
    ]

    storage_locations = []
    for plant in plants:
        for suffix, name, storage_type, temp_controlled in [
            ("RAW", "Raw Material Quarantine", "Quarantine", True),
            ("WIP", "Work in Process", "Production", True),
            ("FG", "Finished Goods", "Distribution", True),
            ("BLK", "Blocked Quality Hold", "Quality Hold", True),
        ]:
            storage_locations.append(
                {
                    "storage_location_id": f"{plant['plant_id']}-{suffix}",
                    "plant_id": plant["plant_id"],
                    "storage_location_code": suffix,
                    "storage_location_name": name,
                    "storage_type": storage_type,
                    "temperature_controlled": str(temp_controlled).lower(),
                    "status": "Active",
                }
            )

    material_master = [
        {
            "material_id": material_id,
            "material_number": material_id.replace("MAT-", ""),
            "material_description": description,
            "material_type": material_type,
            "product_family": family,
            "biomaterial_category": family,
            "base_uom": uom,
            "batch_managed": "true",
            "shelf_life_days": str(shelf_life),
            "cold_chain_required": str(family in {"Allograft", "Xenograft", "Intermediate"}).lower(),
            "standard_cost": f"{rng.uniform(45, 1350):.2f}",
            "status": "Active",
        }
        for material_id, description, material_type, family, uom, shelf_life in MATERIALS
    ]

    units_of_measure = [
        {"uom_id": "UOM-EA", "uom_code": "EA", "uom_description": "Each", "base_conversion_factor": "1"},
        {"uom_id": "UOM-L", "uom_code": "L", "uom_description": "Liter", "base_conversion_factor": "1"},
        {"uom_id": "UOM-HR", "uom_code": "HR", "uom_description": "Hour", "base_conversion_factor": "1"},
        {"uom_id": "UOM-KG", "uom_code": "KG", "uom_description": "Kilogram", "base_conversion_factor": "1"},
    ]

    work_centers = []
    for plant in plants:
        for idx, (_, _, work_center_type, _, _, _) in enumerate(OPERATIONS, start=1):
            work_centers.append(
                {
                    "work_center_id": f"WC-{plant['plant_code']}-{idx:02d}",
                    "plant_id": plant["plant_id"],
                    "work_center_code": f"{work_center_type[:3].upper()}-{idx:02d}",
                    "work_center_name": f"{plant['plant_code']} {work_center_type}",
                    "work_center_type": work_center_type,
                    "capacity_hours_per_day": str(rng.choice([16, 20, 24])),
                    "status": "Active",
                }
            )

    cost_centers = [
        {
            "cost_center_id": f"CC-{plant['plant_code']}",
            "cost_center_code": f"CC{plant['plant_code']}",
            "cost_center_name": f"{plant['plant_name']} Operations",
            "plant_id": plant["plant_id"],
            "department_id": "DEP-MFG",
            "status": "Active",
        }
        for plant in plants
    ]

    profit_centers = [
        {
            "profit_center_id": f"PC-{family.upper()}",
            "profit_center_code": f"PC{idx + 1:03d}",
            "profit_center_name": f"{family} Profit Center",
            "product_family": family,
            "region": "Global",
            "status": "Active",
        }
        for idx, family in enumerate(["Allograft", "Xenograft", "Service", "Packaging"])
    ]

    batches_lots = []
    for idx, material in enumerate(material_master):
        plant = plants[idx % len(plants)]
        manufacture_offset = -30 - idx
        shelf_life = int(material["shelf_life_days"])
        batches_lots.append(
            {
                "batch_id": f"BATCH-{idx + 1:06d}",
                "batch_number": f"LOT-{plant['plant_code']}-{2026000 + idx}",
                "material_id": material["material_id"],
                "plant_id": plant["plant_id"],
                "manufacture_date": day(manufacture_offset),
                "expiration_date": day(manufacture_offset + shelf_life),
                "batch_status": "Released",
                "donor_screening_status": "Cleared"
                if material["product_family"] in {"Allograft", "Xenograft"}
                else "Not Required",
                "sterilization_status": "Complete",
                "release_status": "Released",
            }
        )

    for plant in plants:
        for material_id in PLANT_PROFILES[plant["plant_id"]]["preferred_materials"]:
            if any(
                batch["material_id"] == material_id and batch["plant_id"] == plant["plant_id"]
                for batch in batches_lots
            ):
                continue
            material = next(row for row in material_master if row["material_id"] == material_id)
            shelf_life = int(material["shelf_life_days"])
            batch_sequence = len(batches_lots) + 1
            batches_lots.append(
                {
                    "batch_id": f"BATCH-{batch_sequence:06d}",
                    "batch_number": f"LOT-{plant['plant_code']}-{material_id.replace('MAT-', '')}",
                    "material_id": material_id,
                    "plant_id": plant["plant_id"],
                    "manufacture_date": day(-20 - batch_sequence),
                    "expiration_date": day(-20 - batch_sequence + shelf_life),
                    "batch_status": "Released",
                    "donor_screening_status": "Cleared"
                    if material["product_family"] in {"Allograft", "Xenograft"}
                    else "Not Required",
                    "sterilization_status": "Complete",
                    "release_status": "Released",
                }
            )

    for idx in range(scale * 24):
        material = rng.choice(material_master)
        plant = rng.choice(plants)
        manufacture_offset = -rng.randint(5, 120)
        shelf_life = int(material["shelf_life_days"])
        batches_lots.append(
            {
                "batch_id": f"BATCH-{idx + len(material_master) + 1:06d}",
                "batch_number": f"LOT-{plant['plant_code']}-{2026100 + idx}",
                "material_id": material["material_id"],
                "plant_id": plant["plant_id"],
                "manufacture_date": day(manufacture_offset),
                "expiration_date": day(manufacture_offset + shelf_life),
                "batch_status": rng.choice(["Unrestricted", "Quality Hold", "Blocked", "Released"]),
                "donor_screening_status": rng.choice(["Cleared", "Not Required", "Pending"]),
                "sterilization_status": rng.choice(["Complete", "Pending", "Not Required"]),
                "release_status": rng.choice(["Released", "Pending QA", "Rejected"]),
            }
        )

    routings = []
    routing_operations = []
    materials_by_id = {material["material_id"]: material for material in material_master}
    for plant in plants:
        profile = PLANT_PROFILES[plant["plant_id"]]
        for material_id in profile["preferred_materials"]:
            material = materials_by_id[material_id]
            routing_id = f"RTG-{material['material_id']}-{plant['plant_code']}"
            routings.append(
                {
                    "routing_id": routing_id,
                    "material_id": material["material_id"],
                    "plant_id": plant["plant_id"],
                    "routing_version": "1",
                    "status": "Active",
                    "effective_start_date": "2026-01-01",
                    "effective_end_date": "",
                }
            )
            plant_work_centers = [wc for wc in work_centers if wc["plant_id"] == plant["plant_id"]]
            for op_idx, (op_code, op_name, _, labor, machine, expected_yield) in enumerate(OPERATIONS, start=1):
                routing_operations.append(
                    {
                        "routing_operation_id": f"{routing_id}-OP{op_idx:03d}",
                        "routing_id": routing_id,
                        "operation_sequence": str(op_idx * 10),
                        "operation_code": op_code,
                        "operation_description": op_name,
                        "work_center_id": plant_work_centers[(op_idx - 1) % len(plant_work_centers)][
                            "work_center_id"
                        ],
                        "standard_labor_minutes": str(round(labor / profile["capacity_bias"])),
                        "standard_machine_minutes": str(round(machine / profile["capacity_bias"])),
                        "expected_yield_percent": f"{max(expected_yield, profile['yield_floor'] * 100):.2f}",
                    }
                )

    production_orders = []
    production_order_operations = []
    goods_receipts = []
    goods_issues = []
    inventory_movements = []
    inspection_lots = []
    quality_results = []
    nonconformance_events = []

    weighted_routings = [
        routing
        for routing in routings
        for _ in range(max(1, round(PLANT_PROFILES[routing["plant_id"]]["capacity_bias"] * 4)))
    ]

    for idx in range(scale * 28):
        routing = rng.choice(weighted_routings)
        material = next(m for m in material_master if m["material_id"] == routing["material_id"])
        plant = next(p for p in plants if p["plant_id"] == routing["plant_id"])
        plant_batches = [
            b
            for b in batches_lots
            if b["material_id"] == material["material_id"] and b["plant_id"] == plant["plant_id"]
        ]
        batch = rng.choice(plant_batches)
        order_id = f"POPR-{700000 + idx}"
        profile = PLANT_PROFILES[plant["plant_id"]]
        planned_qty = round(rng.randint(25, 400) * profile["capacity_bias"])
        expected_scrap_ceiling = max(1, round(planned_qty * (1 - profile["yield_floor"])))
        scrap_qty = rng.randint(0, expected_scrap_ceiling)
        rework_qty = rng.randint(0, max(1, expected_scrap_ceiling // 2))
        good_qty = planned_qty - scrap_qty
        status = rng.choice(["Released", "In Process", "Technically Complete", "Closed"])
        cost_center = next(c for c in cost_centers if c["plant_id"] == plant["plant_id"])
        profit_center = rng.choice(profit_centers)
        production_orders.append(
            {
                "production_order_id": order_id,
                "production_order_number": order_id,
                "material_id": material["material_id"],
                "batch_id": batch["batch_id"],
                "plant_id": plant["plant_id"],
                "routing_id": routing["routing_id"],
                "order_status": status,
                "planned_start_date": day(idx % 35),
                "planned_finish_date": day((idx % 35) + 5),
                "actual_start_at": timestamp(idx % 35, 7),
                "actual_finish_at": timestamp((idx % 35) + 5, 16) if status in {"Closed", "Technically Complete"} else "",
                "planned_quantity": str(planned_qty),
                "actual_good_quantity": str(good_qty),
                "scrap_quantity": str(scrap_qty),
                "rework_quantity": str(rework_qty),
                "base_uom": material["base_uom"],
                "cost_center_id": cost_center["cost_center_id"],
                "profit_center_id": profit_center["profit_center_id"],
            }
        )

        ops = [op for op in routing_operations if op["routing_id"] == routing["routing_id"]]
        for op_idx, op in enumerate(ops, start=1):
            operation_status = "Complete" if status in {"Closed", "Technically Complete"} else "In Process"
            production_order_operations.append(
                {
                    "production_order_operation_id": f"{order_id}-OP{op_idx:03d}",
                    "production_order_id": order_id,
                    "routing_operation_id": op["routing_operation_id"],
                    "operation_sequence": op["operation_sequence"],
                    "work_center_id": op["work_center_id"],
                    "operation_status": operation_status,
                    "planned_start_at": timestamp((idx % 35) + op_idx, 7),
                    "planned_finish_at": timestamp((idx % 35) + op_idx, 15),
                    "actual_start_at": timestamp((idx % 35) + op_idx, 8),
                    "actual_finish_at": timestamp((idx % 35) + op_idx, 16) if operation_status == "Complete" else "",
                    "actual_labor_minutes": str(int(op["standard_labor_minutes"]) + rng.randint(-12, 25)),
                    "actual_machine_minutes": str(int(op["standard_machine_minutes"]) + rng.randint(-8, 20)),
                    "yield_quantity": str(max(good_qty - op_idx, 0)),
                    "scrap_quantity": str(scrap_qty if op_idx == len(ops) else 0),
                    "rework_quantity": str(rework_qty if op_idx == len(ops) else 0),
                }
            )

        raw_sloc = f"{plant['plant_id']}-RAW"
        fg_sloc = f"{plant['plant_id']}-FG"
        receipt_id = f"GR-{800000 + idx}"
        issue_id = f"GI-{810000 + idx}"
        goods_receipts.append(
            {
                "goods_receipt_id": receipt_id,
                "movement_document_number": receipt_id,
                "movement_date": day((idx % 35) + 6),
                "plant_id": plant["plant_id"],
                "storage_location_id": fg_sloc,
                "material_id": material["material_id"],
                "batch_id": batch["batch_id"],
                "quantity": str(good_qty),
                "uom_code": material["base_uom"],
                "receipt_source": "Production Order",
                "purchase_order_id": "",
                "production_order_id": order_id,
            }
        )
        goods_issues.append(
            {
                "goods_issue_id": issue_id,
                "movement_document_number": issue_id,
                "movement_date": day((idx % 35) + 1),
                "plant_id": plant["plant_id"],
                "storage_location_id": raw_sloc,
                "material_id": "MAT-RAW-001",
                "batch_id": batch["batch_id"],
                "quantity": str(max(planned_qty // 8, 1)),
                "uom_code": "L",
                "issue_reason": "Production Consumption",
                "production_order_id": order_id,
                "cost_center_id": cost_center["cost_center_id"],
            }
        )

        for movement_type, movement_id, quantity, sloc in [
            ("101", receipt_id, good_qty, fg_sloc),
            ("261", issue_id, max(planned_qty // 8, 1), raw_sloc),
        ]:
            inventory_movements.append(
                {
                    "inventory_movement_id": f"IM-{movement_id}",
                    "movement_document_number": movement_id,
                    "movement_line_number": "1",
                    "movement_type": movement_type,
                    "movement_date": day((idx % 35) + 6),
                    "plant_id": plant["plant_id"],
                    "storage_location_id": sloc,
                    "material_id": material["material_id"] if movement_type == "101" else "MAT-RAW-001",
                    "batch_id": batch["batch_id"],
                    "quantity": str(quantity),
                    "uom_code": material["base_uom"] if movement_type == "101" else "L",
                    "debit_credit_indicator": "Debit" if movement_type == "101" else "Credit",
                    "valuation_amount": f"{quantity * float(material['standard_cost']):.2f}",
                    "currency": "USD",
                    "reference_document_type": "Production Order",
                    "reference_document_id": order_id,
                }
            )

        lot_id = f"IL-{900000 + idx}"
        quality_draw = rng.random()
        if quality_draw < profile["quality_event_rate"] * 0.18:
            usage_decision = "Rejected"
        elif quality_draw < profile["quality_event_rate"]:
            usage_decision = "Accepted with Deviation"
        else:
            usage_decision = "Accepted"
        inspection_lots.append(
            {
                "inspection_lot_id": lot_id,
                "inspection_lot_number": lot_id,
                "material_id": material["material_id"],
                "batch_id": batch["batch_id"],
                "plant_id": plant["plant_id"],
                "inspection_type": "Final Release",
                "lot_created_at": timestamp((idx % 35) + 6, 10),
                "sample_quantity": str(max(good_qty // 20, 1)),
                "inspection_status": "Complete",
                "usage_decision": usage_decision,
                "usage_decision_at": timestamp((idx % 35) + 8, 15),
            }
        )
        quality_results.append(
            {
                "quality_result_id": f"QR-{900000 + idx}",
                "inspection_lot_id": lot_id,
                "characteristic_code": "BIOBURDEN",
                "characteristic_name": "Bioburden Result",
                "result_value": f"{rng.uniform(0, 8):.2f}",
                "result_uom": "CFU",
                "lower_spec_limit": "0",
                "upper_spec_limit": "10",
                "result_status": "Pass" if usage_decision != "Rejected" else "Fail",
                "recorded_at": timestamp((idx % 35) + 7, 12),
            }
        )
        if usage_decision != "Accepted":
            nonconformance_events.append(
                {
                    "nonconformance_event_id": f"NC-{950000 + idx}",
                    "event_number": f"NC-{950000 + idx}",
                    "plant_id": plant["plant_id"],
                    "material_id": material["material_id"],
                    "batch_id": batch["batch_id"],
                    "production_order_id": order_id,
                    "inspection_lot_id": lot_id,
                    "event_type": rng.choice(["Yield Variance", "Bioburden Alert", "Label Review", "Cold Chain Excursion"]),
                    "severity": "Major" if usage_decision == "Rejected" else "Minor",
                    "event_status": rng.choice(["Open", "Under Review", "Closed"]),
                    "detected_at": timestamp((idx % 35) + 7, 13),
                    "disposition": "Rework" if usage_decision != "Rejected" else "Scrap",
                    "capa_required": str(usage_decision == "Rejected").lower(),
                    "estimated_quality_cost": f"{rng.uniform(1200, 24000) * (1.4 if profile['quality_event_rate'] > 0.3 else 1):.2f}",
                }
            )

    material_cost_records = [
        {
            "material_cost_record_id": f"MCR-{material['material_id']}",
            "material_id": material["material_id"],
            "plant_id": plants[idx % len(plants)]["plant_id"],
            "fiscal_period": "2026-05",
            "standard_cost": material["standard_cost"],
            "actual_cost": f"{float(material['standard_cost']) * rng.uniform(0.96, 1.12):.2f}",
            "currency": "USD",
            "price_variance_amount": f"{rng.uniform(-5000, 8500):.2f}",
            "usage_variance_amount": f"{rng.uniform(-2500, 6500):.2f}",
            "scrap_cost_amount": f"{rng.uniform(0, 3500):.2f}",
            "rework_cost_amount": f"{rng.uniform(0, 4500):.2f}",
        }
        for idx, material in enumerate(material_master)
    ]

    site_operations_status = [
        {
            "site_operations_status_id": f"OPS-{plant['plant_id']}-20260528",
            "plant_id": plant["plant_id"],
            "status_date": "2026-05-28",
            "production_capacity_percent": str(
                min(99, max(60, round(rng.randint(76, 94) * PLANT_PROFILES[plant["plant_id"]]["capacity_bias"])))
            ),
            "open_production_orders": str(rng.randint(4, 22)),
            "overdue_orders": str(rng.randint(0, 4)),
            "inventory_hold_count": str(rng.randint(0, 8)),
            "open_quality_events": str(rng.randint(0, 6)),
            "staffing_constraint_flag": str(
                rng.random() < (0.28 if PLANT_PROFILES[plant["plant_id"]]["capacity_bias"] < 0.85 else 0.12)
            ).lower(),
            "equipment_constraint_flag": str(
                rng.random() < (0.3 if PLANT_PROFILES[plant["plant_id"]]["quality_event_rate"] > 0.3 else 0.16)
            ).lower(),
            "status_summary": PLANT_PROFILES[plant["plant_id"]]["status_summary"],
        }
        for plant in plants
    ]

    rows_by_table = {
        "plants": ("plant_id", plants),
        "storage_locations": ("storage_location_id", storage_locations),
        "material_master": ("material_id", material_master),
        "units_of_measure": ("uom_id", units_of_measure),
        "batches_lots": ("batch_id", batches_lots),
        "work_centers": ("work_center_id", work_centers),
        "routings": ("routing_id", routings),
        "routing_operations": ("routing_operation_id", routing_operations),
        "production_orders": ("production_order_id", production_orders),
        "production_order_operations": (
            "production_order_operation_id",
            production_order_operations,
        ),
        "goods_receipts": ("goods_receipt_id", goods_receipts),
        "goods_issues": ("goods_issue_id", goods_issues),
        "inventory_movements": ("inventory_movement_id", inventory_movements),
        "inspection_lots": ("inspection_lot_id", inspection_lots),
        "quality_results": ("quality_result_id", quality_results),
        "nonconformance_events": ("nonconformance_event_id", nonconformance_events),
        "cost_centers": ("cost_center_id", cost_centers),
        "profit_centers": ("profit_center_id", profit_centers),
        "material_cost_records": ("material_cost_record_id", material_cost_records),
        "site_operations_status": ("site_operations_status_id", site_operations_status),
    }
    return _metadata(rows_by_table, batch_id, extracted_at)


def generate_sap(output_root: Path, seed: int = 42, scale: int = 1) -> dict[str, int]:
    rows_by_table = build_sap_rows(seed=seed, scale=scale)
    target_dir = output_root / "sap_hana"
    for table, rows in rows_by_table.items():
        write_csv(target_dir / f"{table}.csv", rows)
    return {table: len(rows) for table, rows in rows_by_table.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scale", type=int, default=1)
    args = parser.parse_args()

    counts = generate_sap(args.output_root, seed=args.seed, scale=args.scale)
    for table, count in sorted(counts.items()):
        print(f"sap_hana.{table}: {count}")


if __name__ == "__main__":
    main()
