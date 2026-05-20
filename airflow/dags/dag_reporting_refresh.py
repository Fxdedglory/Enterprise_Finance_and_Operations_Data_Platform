from __future__ import annotations

from datetime import timedelta

import pendulum
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator
from include.alerts import notify_failure

from airflow import DAG

DBT_DIR = "/opt/airflow/dbt"

default_args = {
    "owner": "analytics-engineering",
    "retries": 1,
    "retry_delay": timedelta(minutes=15),
    "on_failure_callback": notify_failure,
}


with DAG(
    dag_id="power_bi_reporting_refresh",
    description="Validate marts and trigger Power BI semantic model refresh.",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 1, 1, tz="America/New_York"),
    schedule="15 6 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["reporting", "power-bi", "gold"],
) as dag:
    start = EmptyOperator(task_id="start")

    validate_marts = BashOperator(
        task_id="validate_marts",
        bash_command=f"cd {DBT_DIR} && dbt test --select path:models/gold",
    )

    refresh_power_bi = BashOperator(
        task_id="refresh_power_bi",
        bash_command="python /opt/airflow/scripts/refresh_powerbi.py",
    )

    alert_status = EmptyOperator(task_id="alert_status")

    start >> validate_marts >> refresh_power_bi >> alert_status

