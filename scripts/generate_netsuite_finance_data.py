"""Generate NetSuite-like finance and ERP source extracts."""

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

SOURCE_SYSTEM = "NETSUITE_ERP"

ACCOUNTS = [
    ("1000", "Cash", "Asset", "Debit"),
    ("1100", "Accounts Receivable", "Asset", "Debit"),
    ("1200", "Inventory", "Asset", "Debit"),
    ("2000", "Accounts Payable", "Liability", "Credit"),
    ("2150", "Sales Tax Payable", "Liability", "Credit"),
    ("3000", "Intercompany Clearing", "Equity", "Credit"),
    ("4000", "Product Revenue", "Revenue", "Credit"),
    ("4010", "Service Revenue", "Revenue", "Credit"),
    ("5000", "Cost of Goods Sold", "Expense", "Debit"),
    ("6100", "Manufacturing Supplies", "Expense", "Debit"),
    ("6200", "Quality Assurance Expense", "Expense", "Debit"),
    ("7000", "Research and Development", "Expense", "Debit"),
]

DEPARTMENTS = [
    ("DEP-FIN", "Finance", "Corporate"),
    ("DEP-MFG", "Manufacturing", "Operations"),
    ("DEP-QA", "Quality Assurance", "Quality"),
    ("DEP-SC", "Supply Chain", "Operations"),
    ("DEP-COM", "Commercial Operations", "Commercial"),
]

CLASSES = [
    ("CLS-ALLOGRAFT", "Allograft Biologics", "Biomaterials"),
    ("CLS-XENOGRAFT", "Xenograft Matrices", "Biomaterials"),
    ("CLS-SURGICAL", "Surgical Repair Products", "Medical Devices"),
    ("CLS-SERVICE", "Processing Services", "Services"),
]

CUSTOMERS = [
    ("CUST-1001", "Beacon Health Network", "Hospital Network", "Northeast"),
    ("CUST-1002", "Meridian Specialty Clinics", "Clinic Group", "Midwest"),
    ("CUST-1003", "Sierra Research Institute", "Research", "West"),
    ("CUST-1004", "Summit Cell Therapy Center", "Treatment Center", "South"),
    ("CUST-1005", "Pioneer Medical Partners", "Distributor", "Northeast"),
]

VENDORS = [
    ("VEND-1001", "Aster Biologics Supply", "Critical Materials", "High"),
    ("VEND-1002", "Northstar Cold Chain", "Logistics", "Medium"),
    ("VEND-1003", "Keystone Lab Services", "Quality Services", "Medium"),
    ("VEND-1004", "Mosaic Cleanroom Systems", "Facilities", "Low"),
    ("VEND-1005", "Helix Packaging Co", "Packaging", "Medium"),
]

ITEMS = [
    ("ITEM-ALLO-001", "MAT-ALLO-001", "Cortical Allograft Matrix", "Finished Good", "Allograft", "EA", True),
    ("ITEM-ALLO-002", "MAT-ALLO-002", "Demineralized Bone Fiber", "Finished Good", "Allograft", "EA", True),
    ("ITEM-XENO-001", "MAT-XENO-001", "Porcine Collagen Scaffold", "Finished Good", "Xenograft", "EA", True),
    ("ITEM-SVC-001", "", "Aseptic Processing Service", "Service", "Processing", "HR", False),
    ("ITEM-RAW-001", "MAT-RAW-001", "Sterile Buffer Reagent", "Raw Material", "Reagents", "L", True),
]

MATERIAL_FULFILLMENT = {
    "MAT-ALLO-001": ("BATCH-000001", "PLT-001", "LOC-ALACHUA"),
    "MAT-ALLO-002": ("BATCH-000002", "PLT-002", "LOC-WLAF"),
    "MAT-XENO-001": ("BATCH-000003", "PLT-003", "LOC-EDEN"),
    "MAT-RAW-001": ("BATCH-000005", "PLT-005", "LOC-NEUNK"),
}

REVENUE_ACCOUNT_ID = "ACC-4000"
AR_ACCOUNT_ID = "ACC-1100"
INVENTORY_ACCOUNT_ID = "ACC-1200"
AP_ACCOUNT_ID = "ACC-2000"
TAX_ACCOUNT_ID = "ACC-2150"
COGS_ACCOUNT_ID = "ACC-5000"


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


def build_netsuite_rows(seed: int = 42, scale: int = 1) -> dict[str, list[dict[str, object]]]:
    rng = random.Random(seed)
    extracted_at = utc_now()
    batch_id = f"seed-netsuite-{seed}-{scale}"

    subsidiaries = [
        {
            "subsidiary_id": f"SUB-{idx + 1:03d}",
            "parent_subsidiary_id": "" if idx == 0 else "SUB-001",
            "subsidiary_name": f"{site['country']} Operating Subsidiary",
            "country": site["country"],
            "base_currency": site["currency"],
            "is_elimination": "false",
            "status": "Active",
        }
        for idx, site in enumerate(SITES)
    ]

    accounting_periods = [
        {
            "accounting_period_id": f"PER-2026-{month:02d}",
            "fiscal_year": "2026",
            "period_name": f"2026-{month:02d}",
            "period_start_date": f"2026-{month:02d}-01",
            "period_end_date": day(month * 28 - 1),
            "is_adjustment_period": "false",
            "period_status": "Closed" if month < 5 else "Open",
            "ap_locked": str(month < 5).lower(),
            "ar_locked": str(month < 5).lower(),
            "gl_locked": str(month < 5).lower(),
            "closed_at": timestamp(month * 28, 18) if month < 5 else "",
        }
        for month in range(1, 6)
    ]

    accounts = [
        {
            "account_id": f"ACC-{number}",
            "account_number": number,
            "account_name": name,
            "account_type": account_type,
            "normal_balance": normal_balance,
            "parent_account_id": "",
            "is_posting": "true",
            "is_active": "true",
        }
        for number, name, account_type, normal_balance in ACCOUNTS
    ]

    departments = [
        {
            "department_id": dept_id,
            "department_name": name,
            "department_group": group,
            "status": "Active",
        }
        for dept_id, name, group in DEPARTMENTS
    ]

    classes = [
        {
            "class_id": class_id,
            "class_name": name,
            "product_family": family,
            "status": "Active",
        }
        for class_id, name, family in CLASSES
    ]

    locations = [
        {
            "location_id": f"LOC-{site['site_id'].replace('SITE-', '')}",
            "site_id": site["site_id"],
            "location_name": site["site_name"],
            "city": site["city"],
            "state_region": site["state_region"],
            "country": site["country"],
            "location_type": "Manufacturing" if idx in {0, 1, 4, 6} else "Distribution",
            "status": "Active",
        }
        for idx, site in enumerate(SITES)
    ]

    customers = [
        {
            "customer_id": customer_id,
            "customer_name": name,
            "customer_type": customer_type,
            "market_segment": region,
            "country": "United States",
            "credit_limit": str(250000 + idx * 75000),
            "payment_terms": rng.choice(["Net 30", "Net 45", "Net 60"]),
            "status": "Active",
        }
        for idx, (customer_id, name, customer_type, region) in enumerate(CUSTOMERS)
    ]

    vendors = [
        {
            "vendor_id": vendor_id,
            "vendor_name": name,
            "vendor_category": category,
            "risk_tier": risk,
            "country": rng.choice(["United States", "Germany", "United Kingdom"]),
            "payment_terms": rng.choice(["Net 30", "Net 45", "Due on Receipt"]),
            "qualified_supplier_status": "Qualified",
            "status": "Active",
        }
        for vendor_id, name, category, risk in VENDORS
    ]

    items = [
        {
            "item_id": item_id,
            "material_id": material_id,
            "item_number": item_id.replace("ITEM-", ""),
            "item_name": name,
            "item_type": item_type,
            "product_family": family,
            "biomaterial_category": family,
            "base_uom": uom,
            "lot_controlled": str(lot_controlled).lower(),
            "serial_controlled": "false",
            "cold_chain_required": str(family in {"Allograft", "Xenograft"}).lower(),
            "standard_cost": f"{rng.uniform(85, 1600):.2f}",
            "status": "Active",
        }
        for item_id, material_id, name, item_type, family, uom, lot_controlled in ITEMS
    ]

    transactions: list[dict[str, object]] = []
    transaction_lines: list[dict[str, object]] = []
    sales_orders: list[dict[str, object]] = []
    sales_order_lines: list[dict[str, object]] = []
    invoices: list[dict[str, object]] = []
    invoice_lines: list[dict[str, object]] = []
    payments: list[dict[str, object]] = []
    purchase_orders: list[dict[str, object]] = []
    purchase_order_lines: list[dict[str, object]] = []
    vendor_bills: list[dict[str, object]] = []
    vendor_bill_lines: list[dict[str, object]] = []
    journal_entries: list[dict[str, object]] = []
    journal_entry_lines: list[dict[str, object]] = []
    sellable_items = [item for item in items if item["item_type"] in {"Finished Good", "Service"}]
    procurement_items = [item for item in items if item["item_type"] != "Service"]

    for idx in range(scale * 18):
        customer = rng.choice(customers)
        location = rng.choice(locations)
        subsidiary = subsidiaries[SITES.index(next(s for s in SITES if s["site_id"] == location["site_id"]))]
        period = accounting_periods[idx % len(accounting_periods)]
        order_id = f"SO-{100000 + idx}"
        order_total = 0.0
        current_order_lines: list[dict[str, object]] = []
        order_status = rng.choice(["Pending Fulfillment", "Partially Fulfilled", "Billed"])
        sales_orders.append(
            {
                "sales_order_id": order_id,
                "transaction_id": f"NS-TXN-SO-{100000 + idx}",
                "customer_id": customer["customer_id"],
                "sales_order_number": order_id,
                "order_date": day(idx % 45),
                "requested_ship_date": day((idx % 45) + rng.randint(3, 14)),
                "sales_order_status": order_status,
                "currency": subsidiary["base_currency"],
                "backorder_flag": str(idx % 7 == 0).lower(),
                "cold_chain_required": str(idx % 4 == 0).lower(),
                "total_amount": "0.00",
            }
        )

        for line_idx in range(1, rng.randint(2, 4)):
            item = rng.choice(sellable_items)
            quantity = rng.randint(1, 12)
            unit_price = float(item["standard_cost"]) * rng.uniform(1.4, 2.2)
            amount = round(quantity * unit_price, 2)
            batch_id, fulfillment_plant_id, line_location_id = MATERIAL_FULFILLMENT.get(
                item["material_id"],
                ("", "", location["location_id"]),
            )
            order_total += amount
            order_line = {
                "sales_order_line_id": f"{order_id}-L{line_idx}",
                "sales_order_id": order_id,
                "line_number": str(line_idx),
                "item_id": item["item_id"],
                "material_id": item["material_id"],
                "batch_id": batch_id,
                "fulfillment_plant_id": fulfillment_plant_id,
                "quantity_ordered": str(quantity),
                "quantity_fulfilled": str(quantity if order_status == "Billed" else max(quantity - 1, 0)),
                "unit_price": f"{unit_price:.2f}",
                "extended_amount": f"{amount:.2f}",
                "location_id": line_location_id,
                "department_id": "DEP-COM",
                "class_id": rng.choice(classes)["class_id"],
            }
            sales_order_lines.append(order_line)
            current_order_lines.append(order_line)

        sales_orders[-1]["total_amount"] = f"{order_total:.2f}"
        transactions.append(
            {
                "transaction_id": sales_orders[-1]["transaction_id"],
                "transaction_number": order_id,
                "transaction_type": "Sales Order",
                "transaction_status": order_status,
                "subsidiary_id": subsidiary["subsidiary_id"],
                "accounting_period_id": period["accounting_period_id"],
                "transaction_date": sales_orders[-1]["order_date"],
                "posting_date": "",
                "currency": subsidiary["base_currency"],
                "exchange_rate": "1.0000",
                "entity_id": customer["customer_id"],
                "memo": "Customer biologics order",
            }
        )

        if order_status == "Billed":
            invoice_id = f"INV-{200000 + idx}"
            invoice_total = order_total
            invoice_transaction_id = f"NS-TXN-INV-{200000 + idx}"
            tax_amount = round(invoice_total * 0.03, 2)
            total_amount = invoice_total + tax_amount
            invoices.append(
                {
                    "invoice_id": invoice_id,
                    "transaction_id": invoice_transaction_id,
                    "sales_order_id": order_id,
                    "customer_id": customer["customer_id"],
                    "invoice_number": invoice_id,
                    "invoice_date": day((idx % 45) + 2),
                    "due_date": day((idx % 45) + 32),
                    "invoice_status": rng.choice(["Open", "Paid", "Partially Paid"]),
                    "currency": subsidiary["base_currency"],
                    "subtotal_amount": f"{invoice_total:.2f}",
                    "tax_amount": f"{tax_amount:.2f}",
                    "total_amount": f"{total_amount:.2f}",
                    "amount_remaining": f"{0 if idx % 3 else invoice_total * 0.33:.2f}",
                }
            )
            transactions.append(
                {
                    "transaction_id": invoice_transaction_id,
                    "transaction_number": invoice_id,
                    "transaction_type": "Invoice",
                    "transaction_status": invoices[-1]["invoice_status"],
                    "subsidiary_id": subsidiary["subsidiary_id"],
                    "accounting_period_id": period["accounting_period_id"],
                    "transaction_date": invoices[-1]["invoice_date"],
                    "posting_date": invoices[-1]["invoice_date"],
                    "currency": subsidiary["base_currency"],
                    "exchange_rate": "1.0000",
                    "entity_id": customer["customer_id"],
                    "memo": "Posted customer invoice",
                }
            )
            for invoice_line_idx, order_line in enumerate(current_order_lines, start=1):
                invoice_lines.append(
                    {
                        "invoice_line_id": f"{invoice_id}-L{invoice_line_idx}",
                        "invoice_id": invoice_id,
                        "sales_order_line_id": order_line["sales_order_line_id"],
                        "item_id": order_line["item_id"],
                        "material_id": order_line["material_id"],
                        "batch_id": order_line["batch_id"],
                        "quantity": order_line["quantity_ordered"],
                        "unit_price": order_line["unit_price"],
                        "extended_amount": order_line["extended_amount"],
                        "department_id": "DEP-COM",
                        "class_id": order_line["class_id"],
                        "location_id": order_line["location_id"],
                    }
                )
            transaction_lines.extend(
                [
                    {
                        "transaction_line_id": f"TL-{invoice_id}-AR",
                        "transaction_id": invoice_transaction_id,
                        "line_number": "1",
                        "item_id": "",
                        "account_id": AR_ACCOUNT_ID,
                        "department_id": "DEP-COM",
                        "class_id": "CLS-SERVICE",
                        "location_id": current_order_lines[0]["location_id"],
                        "quantity": "0",
                        "unit_price": "0.00",
                        "debit_amount": f"{total_amount:.2f}",
                        "credit_amount": "0.00",
                        "net_amount": f"{total_amount:.2f}",
                        "tax_amount": "0.00",
                        "memo": "Invoice accounts receivable",
                    },
                    {
                        "transaction_line_id": f"TL-{invoice_id}-REV",
                        "transaction_id": invoice_transaction_id,
                        "line_number": "2",
                        "item_id": "",
                        "account_id": REVENUE_ACCOUNT_ID,
                        "department_id": "DEP-COM",
                        "class_id": "CLS-ALLOGRAFT",
                        "location_id": current_order_lines[0]["location_id"],
                        "quantity": "0",
                        "unit_price": "0.00",
                        "debit_amount": "0.00",
                        "credit_amount": f"{invoice_total:.2f}",
                        "net_amount": f"{-invoice_total:.2f}",
                        "tax_amount": "0.00",
                        "memo": "Invoice product revenue",
                    },
                    {
                        "transaction_line_id": f"TL-{invoice_id}-TAX",
                        "transaction_id": invoice_transaction_id,
                        "line_number": "3",
                        "item_id": "",
                        "account_id": TAX_ACCOUNT_ID,
                        "department_id": "DEP-FIN",
                        "class_id": "CLS-SERVICE",
                        "location_id": current_order_lines[0]["location_id"],
                        "quantity": "0",
                        "unit_price": "0.00",
                        "debit_amount": "0.00",
                        "credit_amount": f"{tax_amount:.2f}",
                        "net_amount": f"{-tax_amount:.2f}",
                        "tax_amount": f"{tax_amount:.2f}",
                        "memo": "Invoice tax liability",
                    },
                ]
            )
            payments.append(
                {
                    "payment_id": f"PAY-{300000 + idx}",
                    "customer_id": customer["customer_id"],
                    "invoice_id": invoice_id,
                    "payment_date": day((idx % 45) + 18),
                    "payment_method": rng.choice(["ACH", "Wire", "Check"]),
                    "payment_status": "Applied",
                    "payment_amount": f"{invoice_total * 0.7:.2f}",
                    "currency": subsidiary["base_currency"],
                }
            )

    for idx in range(scale * 14):
        vendor = rng.choice(vendors)
        location = rng.choice(locations)
        item = rng.choice(procurement_items)
        po_id = f"PO-{400000 + idx}"
        quantity = rng.randint(8, 80)
        unit_cost = float(item["standard_cost"]) * rng.uniform(0.75, 1.15)
        amount = quantity * unit_cost
        batch_id, receipt_plant_id, receipt_location_id = MATERIAL_FULFILLMENT.get(
            item["material_id"],
            ("", "", location["location_id"]),
        )
        purchase_orders.append(
            {
                "purchase_order_id": po_id,
                "transaction_id": f"NS-TXN-PO-{400000 + idx}",
                "vendor_id": vendor["vendor_id"],
                "po_number": po_id,
                "po_date": day(idx % 40),
                "expected_receipt_date": day((idx % 40) + rng.randint(5, 20)),
                "po_status": rng.choice(["Pending Receipt", "Partially Received", "Billed"]),
                "buyer": rng.choice(["A. Patel", "M. Chen", "J. Rivera"]),
                "currency": "USD",
                "total_amount": f"{amount:.2f}",
                "receipt_plant_id": receipt_plant_id,
            }
        )
        purchase_order_lines.append(
            {
                "purchase_order_line_id": f"{po_id}-L1",
                "purchase_order_id": po_id,
                "item_id": item["item_id"],
                "material_id": item["material_id"],
                "batch_id": batch_id,
                "quantity_ordered": str(quantity),
                "quantity_received": str(quantity - rng.randint(0, 3)),
                "unit_cost": f"{unit_cost:.2f}",
                "extended_cost": f"{amount:.2f}",
                "location_id": receipt_location_id,
                "department_id": "DEP-SC",
                "class_id": rng.choice(classes)["class_id"],
            }
        )

        if idx % 2 == 0:
            bill_id = f"VB-{500000 + idx}"
            bill_transaction_id = f"NS-TXN-VB-{500000 + idx}"
            tax_amount = round(amount * 0.02, 2)
            total_amount = amount + tax_amount
            vendor_bills.append(
                {
                    "vendor_bill_id": bill_id,
                    "transaction_id": bill_transaction_id,
                    "purchase_order_id": po_id,
                    "vendor_id": vendor["vendor_id"],
                    "bill_number": bill_id,
                    "bill_date": day((idx % 40) + 7),
                    "due_date": day((idx % 40) + 37),
                    "bill_status": rng.choice(["Open", "Approved", "Paid"]),
                    "subtotal_amount": f"{amount:.2f}",
                    "tax_amount": f"{tax_amount:.2f}",
                    "total_amount": f"{total_amount:.2f}",
                    "amount_remaining": f"{0 if idx % 4 == 0 else total_amount:.2f}",
                }
            )
            transactions.append(
                {
                    "transaction_id": bill_transaction_id,
                    "transaction_number": bill_id,
                    "transaction_type": "Vendor Bill",
                    "transaction_status": vendor_bills[-1]["bill_status"],
                    "subsidiary_id": subsidiaries[idx % len(subsidiaries)]["subsidiary_id"],
                    "accounting_period_id": accounting_periods[idx % len(accounting_periods)][
                        "accounting_period_id"
                    ],
                    "transaction_date": vendor_bills[-1]["bill_date"],
                    "posting_date": vendor_bills[-1]["bill_date"],
                    "currency": "USD",
                    "exchange_rate": "1.0000",
                    "entity_id": vendor["vendor_id"],
                    "memo": "Posted supplier bill",
                }
            )
            vendor_bill_lines.append(
                {
                    "vendor_bill_line_id": f"{bill_id}-L1",
                    "vendor_bill_id": bill_id,
                    "purchase_order_line_id": f"{po_id}-L1",
                    "item_id": item["item_id"],
                    "material_id": item["material_id"],
                    "batch_id": batch_id,
                    "quantity": str(quantity),
                    "unit_cost": f"{unit_cost:.2f}",
                    "extended_cost": f"{amount:.2f}",
                    "department_id": "DEP-SC",
                    "class_id": purchase_order_lines[-1]["class_id"],
                    "location_id": receipt_location_id,
                }
            )
            debit_account_id = (
                INVENTORY_ACCOUNT_ID if item["item_type"] in {"Raw Material", "Finished Good"} else COGS_ACCOUNT_ID
            )
            transaction_lines.extend(
                [
                    {
                        "transaction_line_id": f"TL-{bill_id}-DR",
                        "transaction_id": bill_transaction_id,
                        "line_number": "1",
                        "item_id": item["item_id"],
                        "account_id": debit_account_id,
                        "department_id": "DEP-SC",
                        "class_id": purchase_order_lines[-1]["class_id"],
                        "location_id": receipt_location_id,
                        "quantity": str(quantity),
                        "unit_price": f"{unit_cost:.2f}",
                        "debit_amount": f"{total_amount:.2f}",
                        "credit_amount": "0.00",
                        "net_amount": f"{total_amount:.2f}",
                        "tax_amount": f"{tax_amount:.2f}",
                        "memo": "Vendor bill inventory or expense",
                    },
                    {
                        "transaction_line_id": f"TL-{bill_id}-AP",
                        "transaction_id": bill_transaction_id,
                        "line_number": "2",
                        "item_id": "",
                        "account_id": AP_ACCOUNT_ID,
                        "department_id": "DEP-FIN",
                        "class_id": purchase_order_lines[-1]["class_id"],
                        "location_id": receipt_location_id,
                        "quantity": "0",
                        "unit_price": "0.00",
                        "debit_amount": "0.00",
                        "credit_amount": f"{total_amount:.2f}",
                        "net_amount": f"{-total_amount:.2f}",
                        "tax_amount": "0.00",
                        "memo": "Vendor bill accounts payable",
                    },
                ]
            )

    for idx in range(scale * 8):
        journal_id = f"JE-{600000 + idx}"
        debit_account = rng.choice([a for a in accounts if a["normal_balance"] == "Debit"])
        credit_account = rng.choice([a for a in accounts if a["normal_balance"] == "Credit"])
        amount = round(rng.uniform(2500, 95000), 2)
        subsidiary = rng.choice(subsidiaries)
        period = accounting_periods[idx % len(accounting_periods)]
        transactions.append(
            {
                "transaction_id": f"NS-TXN-JE-{600000 + idx}",
                "transaction_number": journal_id,
                "transaction_type": "Journal",
                "transaction_status": "Posted",
                "subsidiary_id": subsidiary["subsidiary_id"],
                "accounting_period_id": period["accounting_period_id"],
                "transaction_date": day((idx % 28) + 1),
                "posting_date": day((idx % 28) + 1),
                "currency": subsidiary["base_currency"],
                "exchange_rate": "1.0000",
                "entity_id": "",
                "memo": "Month-end simulator entry",
            }
        )
        journal_entries.append(
            {
                "journal_entry_id": journal_id,
                "transaction_id": f"NS-TXN-JE-{600000 + idx}",
                "journal_source": rng.choice(["Month End Close", "Inventory Accrual", "Intercompany"]),
                "approval_status": "Approved",
                "reversal_journal_entry_id": "",
                "created_by_role": "Controller",
            }
        )
        for line_idx, account, debit, credit in [
            (1, debit_account, amount, 0),
            (2, credit_account, 0, amount),
        ]:
            journal_entry_lines.append(
                {
                    "journal_entry_line_id": f"{journal_id}-L{line_idx}",
                    "journal_entry_id": journal_id,
                    "account_id": account["account_id"],
                    "department_id": rng.choice(departments)["department_id"],
                    "class_id": rng.choice(classes)["class_id"],
                    "location_id": rng.choice(locations)["location_id"],
                    "debit_amount": f"{debit:.2f}",
                    "credit_amount": f"{credit:.2f}",
                    "line_memo": "Simulator close entry",
                }
            )

    for line in journal_entry_lines:
        transaction_lines.append(
            {
                "transaction_line_id": line["journal_entry_line_id"].replace("JE-", "TL-JE-"),
                "transaction_id": journal_entries[int(line["journal_entry_id"].split("-")[1]) - 600000][
                    "transaction_id"
                ],
                "line_number": line["journal_entry_line_id"].split("L")[-1],
                "item_id": "",
                "account_id": line["account_id"],
                "department_id": line["department_id"],
                "class_id": line["class_id"],
                "location_id": line["location_id"],
                "quantity": "0",
                "unit_price": "0.00",
                "debit_amount": line["debit_amount"],
                "credit_amount": line["credit_amount"],
                "net_amount": f"{float(line['debit_amount']) - float(line['credit_amount']):.2f}",
                "tax_amount": "0.00",
                "memo": line["line_memo"],
            }
        )

    budget_versions = [
        {
            "budget_version_id": "BUD-2026-BOARD",
            "version_name": "FY2026 Board Approved",
            "scenario": "Budget",
            "fiscal_year": "2026",
            "status": "Approved",
            "approved_at": timestamp(-45, 17),
        }
    ]
    forecast_versions = [
        {
            "forecast_version_id": "FCST-2026-Q2",
            "version_name": "Q2 Rolling Forecast",
            "forecast_cycle": "Q2",
            "fiscal_year": "2026",
            "status": "Submitted",
            "submitted_at": timestamp(-10, 17),
        }
    ]
    budget_actuals = []
    for idx, account in enumerate(accounts[:8]):
        location = locations[idx % len(locations)]
        budget_actuals.append(
            {
                "budget_actual_id": f"BA-2026-{idx:03d}",
                "accounting_period_id": "PER-2026-05",
                "account_id": account["account_id"],
                "subsidiary_id": subsidiaries[idx % len(subsidiaries)]["subsidiary_id"],
                "department_id": departments[idx % len(departments)]["department_id"],
                "class_id": classes[idx % len(classes)]["class_id"],
                "location_id": location["location_id"],
                "budget_version_id": "BUD-2026-BOARD",
                "forecast_version_id": "FCST-2026-Q2",
                "actual_amount": f"{rng.uniform(100000, 800000):.2f}",
                "budget_amount": f"{rng.uniform(100000, 800000):.2f}",
                "forecast_amount": f"{rng.uniform(100000, 800000):.2f}",
            }
        )

    fiscal_close_status = [
        {
            "close_status_id": f"CLS-{period['accounting_period_id']}-{sub['subsidiary_id']}",
            "accounting_period_id": period["accounting_period_id"],
            "subsidiary_id": sub["subsidiary_id"],
            "ap_close_status": "Closed" if period["period_status"] == "Closed" else "In Progress",
            "ar_close_status": "Closed" if period["period_status"] == "Closed" else "In Progress",
            "inventory_close_status": "Closed" if period["period_status"] == "Closed" else "Open",
            "gl_close_status": period["period_status"],
            "controller_review_status": "Complete" if period["period_status"] == "Closed" else "Pending",
            "close_owner": "Regional Controller",
            "closed_at": period["closed_at"],
        }
        for period in accounting_periods
        for sub in subsidiaries[:2]
    ]

    rows_by_table = {
        "subsidiaries": ("subsidiary_id", subsidiaries),
        "accounting_periods": ("accounting_period_id", accounting_periods),
        "chart_of_accounts": ("account_id", accounts),
        "departments": ("department_id", departments),
        "classes": ("class_id", classes),
        "locations": ("location_id", locations),
        "customers": ("customer_id", customers),
        "vendors": ("vendor_id", vendors),
        "items": ("item_id", items),
        "transactions": ("transaction_id", transactions),
        "transaction_lines": ("transaction_line_id", transaction_lines),
        "journal_entries": ("journal_entry_id", journal_entries),
        "journal_entry_lines": ("journal_entry_line_id", journal_entry_lines),
        "sales_orders": ("sales_order_id", sales_orders),
        "sales_order_lines": ("sales_order_line_id", sales_order_lines),
        "invoices": ("invoice_id", invoices),
        "invoice_lines": ("invoice_line_id", invoice_lines),
        "payments": ("payment_id", payments),
        "purchase_orders": ("purchase_order_id", purchase_orders),
        "purchase_order_lines": ("purchase_order_line_id", purchase_order_lines),
        "vendor_bills": ("vendor_bill_id", vendor_bills),
        "vendor_bill_lines": ("vendor_bill_line_id", vendor_bill_lines),
        "budget_versions": ("budget_version_id", budget_versions),
        "forecast_versions": ("forecast_version_id", forecast_versions),
        "budget_actuals": ("budget_actual_id", budget_actuals),
        "fiscal_close_status": ("close_status_id", fiscal_close_status),
    }
    return _metadata(rows_by_table, batch_id, extracted_at)


def generate_netsuite(output_root: Path, seed: int = 42, scale: int = 1) -> dict[str, int]:
    rows_by_table = build_netsuite_rows(seed=seed, scale=scale)
    target_dir = output_root / "netsuite"
    for table, rows in rows_by_table.items():
        write_csv(target_dir / f"{table}.csv", rows)
    return {table: len(rows) for table, rows in rows_by_table.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scale", type=int, default=1)
    args = parser.parse_args()

    counts = generate_netsuite(args.output_root, seed=args.seed, scale=args.scale)
    for table, count in sorted(counts.items()):
        print(f"netsuite.{table}: {count}")


if __name__ == "__main__":
    main()
