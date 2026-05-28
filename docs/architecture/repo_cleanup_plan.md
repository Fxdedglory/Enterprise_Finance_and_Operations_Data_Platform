# Repo Cleanup Plan

Status: implementation ACK received on 2026-05-28. Old downstream-platform assets were removed after preserving useful notes in this document.

## Goal

Rebuild this repository into a source-system simulator for a multi-site regenerative medicine manufacturing company. The repo should generate realistic NetSuite-like finance data and SAP HANA-like operations data, persist source-shaped records, expose simulator APIs, and provide an internal admin UI.

This repo should not own Snowflake ingestion, dbt transformations, Power BI, SharePoint Reverse ETL, or downstream workspace orchestration. Those concerns belong in `E:\Data_Platform_Engineer_Cloud_Platform`.

## Current Structure Audit

Current top-level structure:

```text
.github/
airflow/
dashboards/
data/
dbt/
docker/
docs/
logs/
pipelines/
scripts/
tests/
tree/
.env.example
.gitignore
docker-compose.yml
pyproject.toml
README.md
uv.lock
```

The current repo is closer to a downstream analytics platform than an ERP simulator. It contains Airflow DAGs, dlt ingestion code, Snowflake setup SQL, dbt models, Power BI semantic model notes, SharePoint ingestion code, Docker Compose, and uv lock files.

## Files and Areas Likely Obsolete for the New Scope

These were removed after approval:

```text
airflow/
dashboards/
dbt/
docker/
pipelines/
docker-compose.yml
uv.lock
scripts/snowflake_setup.sql
scripts/export_dbt_quality_results.py
scripts/refresh_powerbi.py
docs/sop/
docs/architecture/medallion_architecture.md
docs/architecture/ingestion_flow.md
docs/architecture/snowflake_schema.md
docs/architecture/powerbi_relationships.md
```

Reason: they implement or document downstream orchestration, warehouse modeling, reporting refresh, or containerized Airflow. Those are explicitly out of scope for this repo.

## Docker Files to Remove After Approval

Removed Docker-related files:

```text
docker-compose.yml
docker/airflow/Dockerfile
docker/airflow/requirements.txt
```

Current README and docs also contain Docker instructions. These references should be removed or replaced with local venv and Azure App Service guidance.

## uv Files to Remove or Replace After Approval

Removed uv-specific files and references:

```text
uv.lock
pyproject.toml
.github/workflows/platform-ci.yml
README.md
```

The project can keep `pyproject.toml` only if it remains tool-neutral, but the first implementation pass should add a plain `requirements.txt` and switch setup instructions to:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Scripts Worth Preserving

Potentially reusable:

```text
scripts/generate_synthetic_sources.py
scripts/validate_project_structure.py
pipelines/common/run_logging.py
```

Notes:

- `scripts/generate_synthetic_sources.py` already has deterministic synthetic generation patterns and can inform the future seed generators.
- Its current domains are broad ERP, CRM, ops, QMS, and SharePoint. It should be replaced or split into simulator-specific scripts:
  - `scripts/generate_seed_data.py`
  - `scripts/generate_netsuite_finance_data.py`
  - `scripts/generate_sap_operations_data.py`
  - `scripts/generate_incremental_events.py`
  - `scripts/export_source_batches.py`
  - `scripts/validate_erp_data.py`
- `pipelines/common/run_logging.py` has useful JSONL logging ideas, but Snowflake mirroring should be removed.

## Data Worth Preserving

Current generated CSVs are small and may be useful as reference examples:

```text
data/source/erp/
data/source/ops/
data/source/qms/
```

These should be moved or regenerated into the target structure:

```text
data/reference/
data/synthetic/netsuite/
data/synthetic/sap_hana/
data/synthetic/exports/
```

Current CRM and SharePoint source data are out of scope except as future downstream handoff examples.

## Docs Worth Preserving

Potentially reusable as reference only:

```text
docs/data_quality_framework.md
docs/screenshots.md
```

The existing architecture and SOP docs are mostly downstream-platform oriented. Keep them only until the simulator docs replace them, then remove or move them to the downstream repo if desired.

## Preserved Legacy Notes Before Deletion

Useful ideas retained from the old implementation:

- Deterministic synthetic generation is valuable for repeatable demos and tests.
- Generated records should include business dates plus technical watermarks such as `created_at`, `updated_at`, and extraction timestamps.
- Row-count validation should be part of local checks and CI.
- Data quality examples worth carrying forward:
  - duplicate invoices
  - orphaned account IDs
  - invalid statuses
  - negative invoice amounts
  - quality due dates before opened dates
  - stale source extracts
  - missing relationship keys
- Local JSONL-style run logs are useful for development, but Snowflake mirroring is out of scope.
- Existing ERP, operations, and QMS CSV examples were small and useful as conceptual references, but the new simulator should regenerate source-shaped NetSuite and SAP HANA data under `data/synthetic/` instead of preserving the old `data/source/` layout.
- CI should preserve the spirit of the old checks while dropping uv, Docker, dbt, Snowflake, Airflow, Power BI, dlt, and SharePoint assumptions.

## Secrets and Config Risks

Findings:

- `.env` exists locally and is ignored by Git.
- `.env.example` is tracked and contains placeholder Snowflake, Airflow, Slack, email, and Power BI values.
- No tracked `.env` file was found.
- Local `logs/` exists and is ignored by Git.
- `scripts/__pycache__/` exists locally and is ignored by Git.

Risks and actions:

- If `.env` ever contained real Snowflake credentials, rotate them before publishing the repo.
- Replace `.env.example` with simulator-specific variables such as `SIMULATOR_DATABASE_URL`, `SIMULATOR_DATA_ROOT`, and `APPINSIGHTS_CONNECTION_STRING`.
- Remove Snowflake, Power BI, Slack, and Airflow variables from this repo after approval.

## README Gaps

The existing README describes Snowflake, dbt, dlt, Airflow, Docker, and Power BI. It should be reset to describe:

- ERP simulator scope.
- NetSuite-like finance source data.
- SAP HANA-like operations source data.
- Admin UI and API plans.
- Local development with venv and pip.
- Azure App Service hosting readiness.
- Explicit non-goals for downstream analytics.

## GitHub Hygiene Issues

Current GitHub workflow:

```text
.github/workflows/platform-ci.yml
```

Issues:

- Installs uv.
- Runs uv commands.
- Generates source data into `data/source`.
- Parses dbt.
- Assumes downstream platform shape.

Recommended replacement after approval:

- Python setup with `actions/setup-python`.
- `pip install -r requirements.txt`.
- Run simulator unit tests.
- Run schema validation.
- Check generated data size.
- Check for secrets.
- Avoid Docker services.

## Azure Readiness Gaps

Current repo has no simple Azure App Service deployment plan. Existing assets are Docker/Airflow/Snowflake oriented.

Needed:

- App Service compatible backend entry point.
- Plain requirements file.
- Database connection contract for Azure SQL or Azure Database for PostgreSQL.
- Export artifact strategy using local disk for development and Azure Storage for hosted runs.
- Application Insights logging strategy.
- Environment variable plan.
- No Docker, no Kubernetes, no duplicate resource creation.

## Target Structure

Target structure after implementation approval:

```text
app/
  backend/
  frontend/
data/
  synthetic/
    netsuite/
    sap_hana/
    exports/
  reference/
docs/
  architecture/
  contracts/
  mappings/
  runbooks/
  azure/
scripts/
  generate_seed_data.py
  generate_netsuite_finance_data.py
  generate_sap_operations_data.py
  generate_incremental_events.py
  export_source_batches.py
  validate_erp_data.py
sql/
  source_ddl/
  sample_queries/
tests/
logs/
tree/
requirements.txt
README.md
```

## Cleanup Sequence Completed / Remaining

1. Completed: created `requirements.txt` and simulator-specific `.env.example`.
2. Completed: preserved useful notes from downstream-only docs.
3. Completed: removed Docker assets.
4. Completed: removed uv lock and uv workflow usage.
5. Completed: removed Airflow, dbt, dlt, Snowflake, Power BI, and SharePoint implementation code from this repo.
6. Completed: created simulator source directories.
7. Completed: replaced tests with simulator structure and contract tests.
8. Completed: updated CI to venv/pip only.
9. Completed: added backend, frontend, data generator, validation, and export scaffolds.

## Stop Point

Next cleanup should be limited to small follow-up fixes found by tests, linting, or user review.
