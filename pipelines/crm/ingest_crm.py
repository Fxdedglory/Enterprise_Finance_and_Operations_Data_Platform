from __future__ import annotations

import argparse
from pathlib import Path

from pipelines.common.csv_source import run_csv_ingestion

TABLE_FILES = {
    "bronze_crm_customers": "crm/crm_customers.csv",
    "bronze_crm_opportunities": "crm/crm_opportunities.csv",
    "bronze_crm_pipeline": "crm/crm_pipeline.csv",
    "bronze_crm_sales_activities": "crm/crm_sales_activities.csv",
}


def run(data_root: Path | None = None) -> int:
    return run_csv_ingestion(
        source_system="CRM",
        table_files=TABLE_FILES,
        pipeline_name="crm_sales_bronze_ingestion",
        data_root=data_root,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, default=None)
    args = parser.parse_args()
    rows_loaded = run(args.data_root)
    print(f"CRM ingestion completed: {rows_loaded} source rows processed.")


if __name__ == "__main__":
    main()

