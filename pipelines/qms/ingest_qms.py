from __future__ import annotations

import argparse
from pathlib import Path

from pipelines.common.csv_source import run_csv_ingestion

TABLE_FILES = {
    "bronze_qms_capa": "qms/qms_capa.csv",
    "bronze_qms_deviations": "qms/qms_deviations.csv",
    "bronze_qms_audits": "qms/qms_audits.csv",
    "bronze_qms_quality_events": "qms/qms_quality_events.csv",
}


def run(data_root: Path | None = None) -> int:
    return run_csv_ingestion(
        source_system="QMS",
        table_files=TABLE_FILES,
        pipeline_name="quality_bronze_ingestion",
        data_root=data_root,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, default=None)
    args = parser.parse_args()
    rows_loaded = run(args.data_root)
    print(f"QMS ingestion completed: {rows_loaded} source rows processed.")


if __name__ == "__main__":
    main()

