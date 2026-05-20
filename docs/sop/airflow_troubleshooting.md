# Airflow Troubleshooting

## Scheduler Not Picking Up DAGs

- Confirm the containers are healthy with `docker compose ps`.
- Check import errors in the Airflow UI or scheduler logs.
- Ensure `PYTHONPATH=/opt/airflow` is present so DAGs can import `pipelines` and `include` modules.

## dlt Task Fails

- Confirm Snowflake credentials and role grants.
- Check source files exist under `/opt/airflow/data/source`.
- Review local run logs in `/opt/airflow/platform_logs`.

## dbt Task Fails

- Run the failing command manually in the `dbt-runner` service.
- Review `dbt/target/run_results.json`.
- Use `dbt build --select model_name+` after fixing the upstream issue.

## Alerting Fails

- Validate `SLACK_WEBHOOK_URL` and `ALERT_EMAIL_TO`.
- Airflow email requires SMTP configuration in the deployment environment.

