from __future__ import annotations

from pathlib import Path

from scripts.generate_incremental_events import generate_incremental_events
from scripts.generate_seed_data import generate_seed_data
from scripts.simulator_common import METADATA_FIELDS, SITES, read_csv


def test_seed_generation_creates_netsuite_and_sap_tables(tmp_path: Path) -> None:
    counts = generate_seed_data(tmp_path, seed=42, scale=1)

    assert counts["netsuite"]["transactions"] > 0
    assert counts["netsuite"]["sales_orders"] > 0
    assert counts["sap_hana"]["production_orders"] > 0
    assert counts["sap_hana"]["inventory_movements"] > 0

    invoice_rows = read_csv(tmp_path / "netsuite" / "invoices.csv")
    movement_rows = read_csv(tmp_path / "sap_hana" / "inventory_movements.csv")

    assert set(METADATA_FIELDS).issubset(invoice_rows[0])
    assert set(METADATA_FIELDS).issubset(movement_rows[0])
    assert invoice_rows[0]["source_created_at"].startswith("2026-")
    assert invoice_rows[0]["extraction_batch_id"]


def test_seed_generation_uses_conformed_site_ids(tmp_path: Path) -> None:
    generate_seed_data(tmp_path, seed=42, scale=1)

    expected_sites = {row["site_id"] for row in SITES}
    locations = read_csv(tmp_path / "netsuite" / "locations.csv")
    plants = read_csv(tmp_path / "sap_hana" / "plants.csv")
    sales_order_lines = read_csv(tmp_path / "netsuite" / "sales_order_lines.csv")

    assert {row["site_id"] for row in locations} == expected_sites
    assert {row["site_id"] for row in plants} == expected_sites
    assert "SITE-EP" in expected_sites
    assert "SITE-EDEN" not in expected_sites
    assert {row["location_id"] for row in sales_order_lines if row["location_id"]} <= {
        row["location_id"] for row in locations
    }


def test_seed_generation_is_deterministic_for_business_keys(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"

    generate_seed_data(first, seed=99, scale=1)
    generate_seed_data(second, seed=99, scale=1)

    first_orders = read_csv(first / "netsuite" / "sales_orders.csv")
    second_orders = read_csv(second / "netsuite" / "sales_orders.csv")

    assert [row["sales_order_id"] for row in first_orders] == [
        row["sales_order_id"] for row in second_orders
    ]


def test_profile_generation_and_incremental_watermark(tmp_path: Path) -> None:
    generate_seed_data(
        tmp_path,
        seed=42,
        profile="demo",
        start_date="2026-01-01",
        end_date="2026-05-29",
    )

    invoices = read_csv(tmp_path / "netsuite" / "invoices.csv")
    assert {row["source_record_id"] for row in invoices}
    assert max(row["source_updated_at"][:10] for row in invoices) <= "2026-05-29"

    batch_root = generate_incremental_events(tmp_path, seed=43, scale=2)
    manifest = batch_root / "manifest.json"
    assert manifest.exists()
    incremental_invoices = read_csv(batch_root / "netsuite" / "invoices.csv")
    assert len(incremental_invoices) == 2


def test_historical_business_dates_span_requested_window(tmp_path: Path) -> None:
    generate_seed_data(
        tmp_path,
        seed=42,
        profile="demo",
        start_date="2024-06-01",
        end_date="2026-05-31",
    )

    transactions = read_csv(tmp_path / "netsuite" / "transactions.csv")
    inventory_movements = read_csv(tmp_path / "sap_hana" / "inventory_movements.csv")
    accounting_periods = read_csv(tmp_path / "netsuite" / "accounting_periods.csv")

    assert min(row["transaction_date"] for row in transactions) == "2024-06-01"
    assert max(row["transaction_date"] for row in transactions) == "2026-05-31"
    assert min(row["movement_date"] for row in inventory_movements) == "2024-06-01"
    assert max(row["movement_date"] for row in inventory_movements) == "2026-05-31"
    assert len({row["transaction_date"][:7] for row in transactions}) >= 24
    assert len({row["movement_date"][:7] for row in inventory_movements}) >= 24
    assert len(accounting_periods) == 24
    assert (tmp_path / "simulator_control" / "historical_semantics_manifest.json").exists()
