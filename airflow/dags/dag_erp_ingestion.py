from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import PythonOperator
from include.alerts import notify_failure

from airflow import DAG
from pipelines.common.csv_source import validate_files
from pipelines.erp.ingest_erp import TABLE_FILES

DATA_ROOT = Path("/opt/airflow/data/source")


def validate_erp_sources() -> None:
    validate_files(DATA_ROOT, TABLE_FILES)


default_args = {
    "owner": "data-platform-engineering",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "on_failure_callback": notify_failure,
}


with DAG(
    dag_id="erp_finance_bronze_ingestion",
    description="Extract ERP finance exports and load Snowflake Bronze tables.",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 1, 1, tz="America/New_York"),
    schedule="0 5 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["finance", "bronze", "dlt", "snowflake"],
) as dag:
    start = EmptyOperator(task_id="start")

    extract_source_files = BashOperator(
        task_id="extract_source_files",
        bash_command="python /opt/airflow/scripts/generate_synthetic_sources.py --output-root /opt/airflow/data/source --scale 3",
    )

    validate_source_files = PythonOperator(
        task_id="validate_source_files",
        python_callable=validate_erp_sources,
    )

    load_bronze = BashOperator(
        task_id="load_bronze",
        bash_command="python -m pipelines.erp.ingest_erp --data-root /opt/airflow/data/source",
        env={"DATA_ROOT": "/opt/airflow/data/source"},
        append_env=True,
    )

    validate_bronze_contract = BashOperator(
        task_id="validate_bronze_contract",
        bash_command="python /opt/airflow/scripts/validate_project_structure.py",
    )

    notify_success = EmptyOperator(task_id="notify_success")

    start >> extract_source_files >> validate_source_files >> load_bronze >> validate_bronze_contract >> notify_success
