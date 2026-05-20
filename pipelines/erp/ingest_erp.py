from __future__ import annotations

import argparse
from pathlib import Path

from pipelines.common.csv_source import run_csv_ingestion

TABLE_FILES = {
    "bronze_erp_gl_transactions": "erp/erp_gl_transactions.csv",
    "bronze_erp_chart_of_accounts": "erp/erp_chart_of_accounts.csv",
    "bronze_erp_vendors": "erp/erp_vendors.csv",
    "bronze_erp_customers": "erp/erp_customers.csv",
    "bronze_erp_purchase_orders": "erp/erp_purchase_orders.csv",
    "bronze_erp_invoices": "erp/erp_invoices.csv",
}


def run(data_root: Path | None = None) -> int:
    return run_csv_ingestion(
        source_system="ERP",
        table_files=TABLE_FILES,
        pipeline_name="erp_finance_bronze_ingestion",
        data_root=data_root,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, default=None)
    args = parser.parse_args()
    rows_loaded = run(args.data_root)
    print(f"ERP ingestion completed: {rows_loaded} source rows processed.")


if __name__ == "__main__":
    main()

