"""Generate deterministic enterprise source extracts for local development.

The generated files mimic operational exports from ERP, CRM, manufacturing,
quality, and SharePoint-owned business uploads. Values are deterministic by
default so dbt tests and dashboard snapshots remain stable across rebuilds.
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

BASE_DATE = date(2026, 4, 30)
RNG = random.Random(2405)


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"No rows supplied for {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def iso_day(offset: int) -> str:
    return (BASE_DATE + timedelta(days=offset)).isoformat()


def iso_ts(offset: int, hour: int = 8) -> str:
    value = datetime.combine(BASE_DATE + timedelta(days=offset), datetime.min.time())
    return value.replace(hour=hour, minute=RNG.choice([0, 15, 30, 45])).isoformat()


def erp_rows(scale: int) -> dict[str, list[dict[str, object]]]:
    accounts = [
        ("4000", "Revenue - Product Sales", "Revenue"),
        ("4010", "Revenue - Service Contracts", "Revenue"),
        ("5000", "Cost of Goods Sold", "Expense"),
        ("6100", "Manufacturing Supplies", "Expense"),
        ("6200", "Quality Assurance Expense", "Expense"),
        ("7000", "Research and Development", "Expense"),
        ("1100", "Accounts Receivable", "Asset"),
        ("2100", "Accounts Payable", "Liability"),
    ]
    vendors = [
        ("V-1001", "Aster Biologics Supply", "Critical Materials"),
        ("V-1002", "Northstar Cold Chain", "Logistics"),
        ("V-1003", "Keystone Lab Services", "Quality Services"),
        ("V-1004", "Mosaic Cleanroom Systems", "Facilities"),
        ("V-1005", "Helix Packaging Co", "Packaging"),
    ]
    customers = [
        ("C-2001", "Beacon Health Network", "Hospital Network", "Northeast"),
        ("C-2002", "Meridian Specialty Clinics", "Clinic Group", "Midwest"),
        ("C-2003", "Sierra Research Institute", "Research", "West"),
        ("C-2004", "Summit Cell Therapy Center", "Treatment Center", "South"),
        ("C-2005", "Pioneer Medical Partners", "Distributor", "Northeast"),
    ]

    account_rows = [
        {
            "account_id": account_id,
            "account_name": account_name,
            "account_type": account_type,
            "is_active": "true",
            "updated_at": iso_ts(-35),
        }
        for account_id, account_name, account_type in accounts
    ]
    vendor_rows = [
        {
            "vendor_id": vendor_id,
            "vendor_name": vendor_name,
            "vendor_category": vendor_category,
            "payment_terms": RNG.choice(["Net 30", "Net 45", "Due on Receipt"]),
            "is_critical_supplier": str(vendor_category in {"Critical Materials", "Quality Services"}).lower(),
            "updated_at": iso_ts(-30),
        }
        for vendor_id, vendor_name, vendor_category in vendors
    ]
    customer_rows = [
        {
            "customer_id": customer_id,
            "customer_name": customer_name,
            "customer_segment": segment,
            "region": region,
            "status": "Active",
            "updated_at": iso_ts(-28),
        }
        for customer_id, customer_name, segment, region in customers
    ]

    gl_rows: list[dict[str, object]] = []
    invoice_rows: list[dict[str, object]] = []
    po_rows: list[dict[str, object]] = []
    periods = [date(2026, month, 1) for month in range(1, 5)]
    for i in range(scale * 40):
        account_id, _, account_type = RNG.choice(accounts)
        amount = round(RNG.uniform(1200, 85000), 2)
        if account_type == "Expense":
            amount *= -1
        txn_date = periods[i % len(periods)] + timedelta(days=RNG.randint(0, 26))
        gl_rows.append(
            {
                "transaction_id": f"GL-{100000 + i}",
                "account_id": account_id,
                "customer_id": RNG.choice(customers)[0] if account_type == "Revenue" else "",
                "vendor_id": RNG.choice(vendors)[0] if account_type == "Expense" else "",
                "transaction_date": txn_date.isoformat(),
                "accounting_period": txn_date.strftime("%Y-%m"),
                "transaction_type": RNG.choice(["Invoice", "Bill", "Journal Entry", "Credit Memo"]),
                "amount": f"{amount:.2f}",
                "currency_code": "USD",
                "memo": RNG.choice(["Month-end accrual", "Commercial shipment", "Supplier bill", "R&D allocation"]),
                "updated_at": iso_ts(-RNG.randint(1, 18), 9),
            }
        )

    for i in range(scale * 18):
        invoice_date = BASE_DATE - timedelta(days=RNG.randint(5, 95))
        due_date = invoice_date + timedelta(days=RNG.choice([30, 45, 60]))
        paid_flag = RNG.random() < 0.58
        invoice_rows.append(
            {
                "invoice_id": f"INV-{30000 + i}",
                "customer_id": RNG.choice(customers)[0],
                "invoice_date": invoice_date.isoformat(),
                "due_date": due_date.isoformat(),
                "invoice_status": "Paid" if paid_flag else RNG.choice(["Open", "Past Due"]),
                "invoice_amount": f"{RNG.uniform(9000, 160000):.2f}",
                "paid_date": (due_date - timedelta(days=RNG.randint(0, 10))).isoformat() if paid_flag else "",
                "updated_at": iso_ts(-RNG.randint(1, 12), 10),
            }
        )

    for i in range(scale * 16):
        order_date = BASE_DATE - timedelta(days=RNG.randint(4, 80))
        po_rows.append(
            {
                "purchase_order_id": f"PO-{50000 + i}",
                "vendor_id": RNG.choice(vendors)[0],
                "site_id": RNG.choice(["S-01", "S-02", "S-03"]),
                "order_date": order_date.isoformat(),
                "expected_receipt_date": (order_date + timedelta(days=RNG.randint(5, 28))).isoformat(),
                "po_status": RNG.choice(["Open", "Partially Received", "Closed"]),
                "po_amount": f"{RNG.uniform(5000, 130000):.2f}",
                "updated_at": iso_ts(-RNG.randint(1, 10), 11),
            }
        )

    return {
        "erp_chart_of_accounts": account_rows,
        "erp_vendors": vendor_rows,
        "erp_customers": customer_rows,
        "erp_gl_transactions": gl_rows,
        "erp_invoices": invoice_rows,
        "erp_purchase_orders": po_rows,
    }


def crm_rows(scale: int) -> dict[str, list[dict[str, object]]]:
    customers = [
        ("CRM-9001", "Beacon Health Network", "Enterprise", "Northeast"),
        ("CRM-9002", "Meridian Specialty Clinics", "Mid Market", "Midwest"),
        ("CRM-9003", "Sierra Research Institute", "Research", "West"),
        ("CRM-9004", "Summit Cell Therapy Center", "Enterprise", "South"),
        ("CRM-9005", "Pioneer Medical Partners", "Channel", "Northeast"),
    ]
    stages = [
        ("Prospecting", 0.15),
        ("Qualified", 0.3),
        ("Proposal", 0.55),
        ("Contract Review", 0.75),
        ("Closed Won", 1.0),
        ("Closed Lost", 0.0),
    ]
    customer_rows = [
        {
            "crm_customer_id": crm_id,
            "customer_name": name,
            "customer_segment": segment,
            "region": region,
            "lifecycle_stage": RNG.choice(["Customer", "Opportunity", "Expansion"]),
            "created_at": iso_ts(-RNG.randint(70, 320), 8),
            "updated_at": iso_ts(-RNG.randint(1, 18), 12),
        }
        for crm_id, name, segment, region in customers
    ]
    pipeline_rows = [
        {
            "stage_name": stage,
            "stage_probability": probability,
            "stage_sort_order": index + 1,
            "is_closed_stage": str(stage.startswith("Closed")).lower(),
            "updated_at": iso_ts(-12),
        }
        for index, (stage, probability) in enumerate(stages)
    ]
    opportunities = []
    activities = []
    for i in range(scale * 20):
        stage, probability = RNG.choice(stages)
        created_at = BASE_DATE - timedelta(days=RNG.randint(20, 140))
        close_date = created_at + timedelta(days=RNG.randint(45, 170))
        opportunity_id = f"OPP-{70000 + i}"
        opportunities.append(
            {
                "opportunity_id": opportunity_id,
                "crm_customer_id": RNG.choice(customers)[0],
                "opportunity_name": RNG.choice(["New Therapy Program", "Clinical Expansion", "Manufacturing Scale-Up", "Renewal"]),
                "stage_name": stage,
                "amount": f"{RNG.uniform(50000, 900000):.2f}",
                "created_at": created_at.isoformat(),
                "expected_close_date": close_date.isoformat(),
                "closed_at": close_date.isoformat() if stage.startswith("Closed") else "",
                "owner": RNG.choice(["A. Singh", "M. Chen", "R. Carter"]),
                "updated_at": iso_ts(-RNG.randint(1, 10), 13),
            }
        )
        for j in range(RNG.randint(1, 4)):
            activities.append(
                {
                    "activity_id": f"ACT-{i:04d}-{j}",
                    "opportunity_id": opportunity_id,
                    "activity_type": RNG.choice(["Call", "Email", "Demo", "Contract Review"]),
                    "activity_date": (created_at + timedelta(days=RNG.randint(1, 35))).isoformat(),
                    "owner": RNG.choice(["A. Singh", "M. Chen", "R. Carter"]),
                    "updated_at": iso_ts(-RNG.randint(1, 10), 14),
                }
            )
    return {
        "crm_customers": customer_rows,
        "crm_pipeline": pipeline_rows,
        "crm_opportunities": opportunities,
        "crm_sales_activities": activities,
    }


def ops_rows(scale: int) -> dict[str, list[dict[str, object]]]:
    sites = [
        ("S-01", "Cambridge Cell Therapy", "MA", "Manufacturing"),
        ("S-02", "Raleigh Fill Finish", "NC", "Manufacturing"),
        ("S-03", "Phoenix Distribution", "AZ", "Distribution"),
    ]
    products = [
        ("P-100", "AlloStem Matrix", "Cell Therapy"),
        ("P-200", "RegenPatch", "Tissue Scaffold"),
        ("P-300", "CryoCell Kit", "Ancillary Kit"),
    ]
    site_rows = [
        {
            "site_id": site_id,
            "site_name": name,
            "state_code": state,
            "site_type": site_type,
            "is_active": "true",
            "updated_at": iso_ts(-30),
        }
        for site_id, name, state, site_type in sites
    ]
    inventory = []
    batches = []
    shipments = []
    work_orders = []
    for i in range(scale * 25):
        site_id = RNG.choice(sites)[0]
        product_id, product_name, family = RNG.choice(products)
        inventory.append(
            {
                "inventory_id": f"INVTRY-{80000 + i}",
                "site_id": site_id,
                "product_id": product_id,
                "product_name": product_name,
                "product_family": family,
                "lot_number": f"LOT-{202600 + i}",
                "quantity_on_hand": RNG.randint(10, 1500),
                "reorder_point": RNG.randint(120, 340),
                "expiration_date": iso_day(RNG.randint(10, 260)),
                "inventory_status": RNG.choice(["Available", "Quarantine", "Allocated", "Expired"]),
                "updated_at": iso_ts(-RNG.randint(0, 8), 7),
            }
        )
    for i in range(scale * 18):
        product_id, product_name, family = RNG.choice(products)
        start_date = BASE_DATE - timedelta(days=RNG.randint(5, 70))
        units_started = RNG.randint(100, 1000)
        units_released = int(units_started * RNG.uniform(0.72, 0.98))
        batches.append(
            {
                "batch_id": f"BATCH-{90000 + i}",
                "site_id": RNG.choice(sites[:2])[0],
                "product_id": product_id,
                "product_name": product_name,
                "product_family": family,
                "batch_start_date": start_date.isoformat(),
                "batch_release_date": (start_date + timedelta(days=RNG.randint(5, 18))).isoformat(),
                "batch_status": RNG.choice(["Released", "In Process", "Rejected"]),
                "units_started": units_started,
                "units_released": units_released,
                "quality_hold_flag": str(RNG.random() < 0.16).lower(),
                "updated_at": iso_ts(-RNG.randint(0, 9), 15),
            }
        )
    for i in range(scale * 22):
        ship_date = BASE_DATE - timedelta(days=RNG.randint(2, 80))
        promised_date = ship_date - timedelta(days=RNG.randint(-4, 5))
        shipments.append(
            {
                "shipment_id": f"SHP-{60000 + i}",
                "customer_id": RNG.choice(["C-2001", "C-2002", "C-2003", "C-2004", "C-2005"]),
                "site_id": RNG.choice(sites)[0],
                "shipment_date": ship_date.isoformat(),
                "promised_date": promised_date.isoformat(),
                "shipment_status": RNG.choice(["Delivered", "In Transit", "Delayed"]),
                "units_shipped": RNG.randint(5, 400),
                "cold_chain_excursion_flag": str(RNG.random() < 0.08).lower(),
                "updated_at": iso_ts(-RNG.randint(0, 8), 16),
            }
        )
    for i in range(scale * 12):
        work_orders.append(
            {
                "work_order_id": f"WO-{40000 + i}",
                "site_id": RNG.choice(sites[:2])[0],
                "product_id": RNG.choice(products)[0],
                "scheduled_start_date": iso_day(-RNG.randint(1, 40)),
                "work_order_status": RNG.choice(["Scheduled", "In Process", "Completed", "On Hold"]),
                "planned_units": RNG.randint(200, 1200),
                "updated_at": iso_ts(-RNG.randint(0, 8), 17),
            }
        )
    return {
        "ops_sites": site_rows,
        "ops_inventory": inventory,
        "ops_production_batches": batches,
        "ops_shipments": shipments,
        "ops_work_orders": work_orders,
    }


def qms_rows(scale: int) -> dict[str, list[dict[str, object]]]:
    capa = []
    deviations = []
    audits = []
    events = []
    for i in range(scale * 12):
        opened = BASE_DATE - timedelta(days=RNG.randint(10, 150))
        due = opened + timedelta(days=RNG.choice([30, 45, 60, 90]))
        status = RNG.choice(["Open", "In Review", "Closed", "Overdue"])
        capa.append(
            {
                "capa_id": f"CAPA-{10000 + i}",
                "site_id": RNG.choice(["S-01", "S-02", "S-03"]),
                "quality_event_id": f"QE-{20000 + RNG.randint(0, scale * 14)}",
                "capa_status": status,
                "severity": RNG.choice(["Low", "Medium", "High", "Critical"]),
                "opened_date": opened.isoformat(),
                "due_date": due.isoformat(),
                "closed_date": (due - timedelta(days=RNG.randint(0, 12))).isoformat() if status == "Closed" else "",
                "owner": RNG.choice(["Quality Ops", "Manufacturing", "Supply Chain"]),
                "updated_at": iso_ts(-RNG.randint(0, 9), 9),
            }
        )
    for i in range(scale * 14):
        detected = BASE_DATE - timedelta(days=RNG.randint(1, 120))
        deviations.append(
            {
                "deviation_id": f"DEV-{12000 + i}",
                "site_id": RNG.choice(["S-01", "S-02", "S-03"]),
                "deviation_type": RNG.choice(["Batch Record", "Environmental Monitoring", "Supplier", "Temperature Excursion"]),
                "deviation_status": RNG.choice(["Open", "Under Investigation", "Closed"]),
                "severity": RNG.choice(["Low", "Medium", "High", "Critical"]),
                "detected_date": detected.isoformat(),
                "target_close_date": (detected + timedelta(days=RNG.choice([15, 30, 45]))).isoformat(),
                "closed_date": (detected + timedelta(days=RNG.randint(5, 48))).isoformat() if RNG.random() < 0.55 else "",
                "updated_at": iso_ts(-RNG.randint(0, 9), 10),
            }
        )
    for i in range(scale * 8):
        start = BASE_DATE - timedelta(days=RNG.randint(12, 180))
        audits.append(
            {
                "audit_id": f"AUD-{15000 + i}",
                "site_id": RNG.choice(["S-01", "S-02", "S-03"]),
                "audit_type": RNG.choice(["Internal", "Supplier", "Regulatory Readiness"]),
                "audit_status": RNG.choice(["Scheduled", "In Progress", "Closed"]),
                "audit_start_date": start.isoformat(),
                "audit_close_date": (start + timedelta(days=RNG.randint(3, 45))).isoformat() if RNG.random() < 0.72 else "",
                "findings_count": RNG.randint(0, 9),
                "updated_at": iso_ts(-RNG.randint(0, 9), 11),
            }
        )
    for i in range(scale * 15):
        occurred = BASE_DATE - timedelta(days=RNG.randint(1, 150))
        events.append(
            {
                "quality_event_id": f"QE-{20000 + i}",
                "site_id": RNG.choice(["S-01", "S-02", "S-03"]),
                "event_type": RNG.choice(["Complaint", "Deviation", "CAPA", "Audit Finding"]),
                "event_status": RNG.choice(["Open", "Triaged", "Closed"]),
                "severity": RNG.choice(["Low", "Medium", "High", "Critical"]),
                "occurred_date": occurred.isoformat(),
                "sla_due_date": (occurred + timedelta(days=RNG.choice([7, 15, 30]))).isoformat(),
                "closed_date": (occurred + timedelta(days=RNG.randint(2, 35))).isoformat() if RNG.random() < 0.6 else "",
                "updated_at": iso_ts(-RNG.randint(0, 9), 12),
            }
        )
    return {
        "qms_capa": capa,
        "qms_deviations": deviations,
        "qms_audits": audits,
        "qms_quality_events": events,
    }


def sharepoint_rows(scale: int) -> dict[str, list[dict[str, object]]]:
    forecasts = []
    adjustments = []
    targets = []
    for month in range(1, 7):
        for site_id in ["S-01", "S-02", "S-03"]:
            forecasts.append(
                {
                    "forecast_id": f"FCST-{month:02d}-{site_id}",
                    "site_id": site_id,
                    "forecast_month": f"2026-{month:02d}-01",
                    "forecast_revenue": f"{RNG.uniform(750000, 2400000):.2f}",
                    "forecast_units": RNG.randint(800, 3600),
                    "submitted_by": RNG.choice(["Finance Planning", "Operations Planning"]),
                    "updated_at": iso_ts(-RNG.randint(1, 20), 13),
                }
            )
    for i in range(scale * 8):
        adjustments.append(
            {
                "adjustment_id": f"ADJ-{30000 + i}",
                "site_id": RNG.choice(["S-01", "S-02", "S-03"]),
                "product_id": RNG.choice(["P-100", "P-200", "P-300"]),
                "lot_number": f"LOT-{202600 + RNG.randint(0, scale * 25)}",
                "adjustment_date": iso_day(-RNG.randint(1, 45)),
                "adjustment_quantity": RNG.randint(-50, 75),
                "adjustment_reason": RNG.choice(["Cycle Count", "Quarantine Release", "Scrap", "Manual Correction"]),
                "updated_at": iso_ts(-RNG.randint(1, 15), 14),
            }
        )
    for site_id in ["S-01", "S-02", "S-03"]:
        targets.append(
            {
                "site_id": site_id,
                "target_month": "2026-04-01",
                "target_yield_pct": f"{RNG.uniform(0.83, 0.96):.4f}",
                "target_fulfillment_pct": f"{RNG.uniform(0.88, 0.98):.4f}",
                "target_capa_closure_days": RNG.choice([30, 45, 60]),
                "updated_at": iso_ts(-18, 10),
            }
        )
    return {
        "manual_forecasts": forecasts,
        "inventory_adjustments": adjustments,
        "site_targets": targets,
    }


def generate(output_root: Path, scale: int) -> None:
    outputs = {
        "erp": erp_rows(scale),
        "crm": crm_rows(scale),
        "ops": ops_rows(scale),
        "qms": qms_rows(scale),
        "sharepoint": sharepoint_rows(scale),
    }
    for source, tables in outputs.items():
        for table_name, rows in tables.items():
            write_csv(output_root / source / f"{table_name}.csv", rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic enterprise source extracts.")
    parser.add_argument("--output-root", type=Path, default=Path("data/source"))
    parser.add_argument("--scale", type=int, default=3, help="Controls row volume per subject area.")
    args = parser.parse_args()
    generate(args.output_root, args.scale)
    print(f"Generated synthetic sources under {args.output_root.resolve()}")


if __name__ == "__main__":
    main()

