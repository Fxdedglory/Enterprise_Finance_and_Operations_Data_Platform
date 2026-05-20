from __future__ import annotations

import csv
from pathlib import Path

from scripts.generate_synthetic_sources import generate


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_generator_creates_core_source_files(tmp_path: Path) -> None:
    generate(tmp_path, scale=1)

    expected = [
        tmp_path / "erp" / "erp_gl_transactions.csv",
        tmp_path / "crm" / "crm_opportunities.csv",
        tmp_path / "ops" / "ops_inventory.csv",
        tmp_path / "qms" / "qms_capa.csv",
        tmp_path / "sharepoint" / "manual_forecasts.csv",
    ]
    for path in expected:
        assert path.exists(), path
        assert read_rows(path), path


def test_generated_invoices_have_business_columns(tmp_path: Path) -> None:
    generate(tmp_path, scale=1)
    rows = read_rows(tmp_path / "erp" / "erp_invoices.csv")
    assert {"invoice_id", "customer_id", "due_date", "invoice_amount", "invoice_status"}.issubset(rows[0])

