# Pipeline Restart Procedures

## Bronze Ingestion

1. Confirm the failed Airflow task and source file path in the task logs.
2. Review `logs/pipeline_run_history.jsonl` or `CORE_DB.OBSERVABILITY.pipeline_run_history`.
3. Correct missing or malformed source files under `data/source`.
4. Clear the failed Airflow task and rerun from `validate_source_files`.
5. If duplicate Bronze rows were loaded, leave Bronze immutable and rely on staging deduplication by natural key and `updated_at`.

## dbt Transformations

1. Run `dbt source freshness` to confirm Bronze availability.
2. Rerun the failing model and downstream dependencies with `dbt build --select failing_model+`.
3. Review `target/run_results.json` and exported quality results.
4. For incremental models with bad business logic, fix the model and run `dbt build --full-refresh --select model_name+`.

## Reporting Refresh

1. Confirm Gold mart tests pass with `dbt test --select path:models/gold`.
2. Retry the Power BI refresh after Snowflake marts are validated.
3. Escalate persistent refresh failures to the semantic model owner with the dataset refresh request ID.

