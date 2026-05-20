from __future__ import annotations

import argparse
from pathlib import Path

from pipelines.common.csv_source import run_csv_ingestion

TABLE_FILES = {
    "bronze_ops_production_batches": "ops/ops_production_batches.csv",
    "bronze_ops_inventory": "ops/ops_inventory.csv",
    "bronze_ops_shipments": "ops/ops_shipments.csv",
    "bronze_ops_work_orders": "ops/ops_work_orders.csv",
    "bronze_ops_sites": "ops/ops_sites.csv",
}


def run(data_root: Path | None = None) -> int:
    return run_csv_ingestion(
        source_system="OPS",
        table_files=TABLE_FILES,
        pipeline_name="operations_bronze_ingestion",
        data_root=data_root,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, default=None)
    args = parser.parse_args()
    rows_loaded = run(args.data_root)
    print(f"Operations ingestion completed: {rows_loaded} source rows processed.")


if __name__ == "__main__":
    main()

