from __future__ import annotations

import argparse
from pathlib import Path

from pipelines.common.csv_source import run_csv_ingestion

TABLE_FILES = {
    "bronze_sharepoint_manual_forecasts": "sharepoint/manual_forecasts.csv",
    "bronze_sharepoint_inventory_adjustments": "sharepoint/inventory_adjustments.csv",
    "bronze_sharepoint_site_targets": "sharepoint/site_targets.csv",
}


def run(data_root: Path | None = None) -> int:
    return run_csv_ingestion(
        source_system="SHAREPOINT",
        table_files=TABLE_FILES,
        pipeline_name="sharepoint_bronze_ingestion",
        data_root=data_root,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, default=None)
    args = parser.parse_args()
    rows_loaded = run(args.data_root)
    print(f"SharePoint ingestion completed: {rows_loaded} source rows processed.")


if __name__ == "__main__":
    main()

