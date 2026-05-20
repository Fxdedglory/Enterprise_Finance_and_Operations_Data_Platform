"""Validate key platform files before publishing or handing over."""

from __future__ import annotations

from pathlib import Path

REQUIRED_PATHS = [
    "README.md",
    "docker-compose.yml",
    ".env.example",
    "scripts/snowflake_setup.sql",
    "scripts/generate_synthetic_sources.py",
    "pipelines/common/csv_source.py",
    "pipelines/erp/ingest_erp.py",
    "pipelines/crm/ingest_crm.py",
    "pipelines/ops/ingest_ops.py",
    "pipelines/qms/ingest_qms.py",
    "pipelines/sharepoint/ingest_sharepoint.py",
    "airflow/dags/dag_erp_ingestion.py",
    "airflow/dags/dag_dbt_transformations.py",
    "airflow/dags/dag_reporting_refresh.py",
    "dbt/dbt_project.yml",
    "dbt/profiles.yml",
    "dbt/models/staging/sources.yml",
    "dbt/models/gold/finance/mart_finance_monthly_close.sql",
    "dashboards/powerbi/measures.dax",
    "docs/sop/pipeline_restart_procedures.md",
]


def main() -> None:
    missing = [path for path in REQUIRED_PATHS if not Path(path).exists()]
    if missing:
        formatted = "\n".join(f"- {path}" for path in missing)
        raise SystemExit(f"Missing required platform files:\n{formatted}")
    print(f"Validated {len(REQUIRED_PATHS)} required project artifacts.")


if __name__ == "__main__":
    main()

