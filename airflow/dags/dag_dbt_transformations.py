from __future__ import annotations

from datetime import timedelta

import pendulum
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator
from include.alerts import notify_failure

from airflow import DAG

DBT_DIR = "/opt/airflow/dbt"

default_args = {
    "owner": "data-platform-engineering",
    "retries": 1,
    "retry_delay": timedelta(minutes=10),
    "on_failure_callback": notify_failure,
}


def dbt_cmd(command: str) -> str:
    return f"cd {DBT_DIR} && {command}"


with DAG(
    dag_id="dbt_medallion_transformations",
    description="Run dbt staging, silver, gold transformations and data quality tests.",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 1, 1, tz="America/New_York"),
    schedule="30 5 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["dbt", "silver", "gold", "quality"],
) as dag:
    start = EmptyOperator(task_id="start")

    dbt_deps = BashOperator(task_id="dbt_deps", bash_command=dbt_cmd("dbt deps"))

    source_freshness = BashOperator(
        task_id="source_freshness",
        bash_command=dbt_cmd("dbt source freshness"),
    )

    run_staging = BashOperator(
        task_id="run_staging",
        bash_command=dbt_cmd("dbt run --select path:models/staging"),
    )

    run_silver = BashOperator(
        task_id="run_silver",
        bash_command=dbt_cmd("dbt run --select path:models/silver"),
    )

    run_gold = BashOperator(
        task_id="run_gold",
        bash_command=dbt_cmd("dbt run --select path:models/gold"),
    )

    test_models = BashOperator(
        task_id="test_models",
        bash_command=dbt_cmd("dbt test --select path:models/staging path:models/silver path:models/gold"),
    )

    export_quality_results = BashOperator(
        task_id="export_quality_results",
        bash_command="python /opt/airflow/scripts/export_dbt_quality_results.py --dbt-target-dir /opt/airflow/dbt/target",
    )

    end = EmptyOperator(task_id="end")

    start >> dbt_deps >> source_freshness >> run_staging >> run_silver >> run_gold >> test_models >> export_quality_results >> end

