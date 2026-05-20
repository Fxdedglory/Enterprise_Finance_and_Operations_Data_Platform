# Enterprise Finance & Operations Data Platform

Production-style ELT platform simulating a regulated regenerative medicine / biotech manufacturing organization modernizing ERP analytics, operational reporting, and executive KPI delivery.

The project is built to resemble an internal enterprise analytics platform, not a tutorial. It includes governed source contracts, Snowflake medallion layers, dbt dimensional models, dlt ingestion, Airflow orchestration, data quality checks, operational observability, and Power BI semantic model guidance.

## Architecture

```text
Mock Enterprise Sources
  -> dlt ingestion pipelines
  -> RAW_DB.BRONZE
  -> dbt staging models in CORE_DB.STAGING
  -> dbt silver models in CORE_DB.SILVER
  -> dbt gold facts, dimensions, and marts in MART_DB.GOLD
  -> Power BI dashboards
```

Detailed diagrams live in `docs/architecture/`:

- `ingestion_flow.md`
- `medallion_architecture.md`
- `snowflake_schema.md`
- `powerbi_relationships.md`

## Business Domains

- ERP finance: GL activity, chart of accounts, vendors, customers, purchase orders, invoices.
- CRM sales: customers, opportunities, pipeline stages, sales activities.
- Operations: production batches, inventory, shipments, work orders, sites.
- Quality: CAPAs, deviations, audits, quality events.
- SharePoint uploads: manual forecasts, inventory adjustments, site targets.

## Repository Layout

```text
airflow/      Airflow DAGs and alert helpers
dashboards/   Power BI semantic model notes and DAX measures
data/         Synthetic source extracts
dbt/          dbt project, models, tests, macros, snapshots, seeds
docker/       Airflow/dbt container definitions
docs/         Architecture diagrams, SOPs, data quality framework
pipelines/    Python dlt ingestion pipelines
scripts/      Source generation, Snowflake setup, validation helpers
tests/        Lightweight local validation tests
tree/         Project structure reference
```

## Setup

1. Install Python dependencies:

   ```powershell
   uv sync --extra dev
   ```

2. Copy environment values:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Update `.env` with Snowflake credentials and optional alerting settings.

4. Bootstrap Snowflake as a privileged role:

   ```sql
   -- Run scripts/snowflake_setup.sql in Snowflake
   ```

5. Generate synthetic source extracts:

   ```powershell
   uv run python scripts/generate_synthetic_sources.py --output-root data/source --scale 3
   ```

6. Run dlt ingestion:

   ```powershell
   uv run python -m pipelines.erp.ingest_erp --data-root data/source
   uv run python -m pipelines.crm.ingest_crm --data-root data/source
   uv run python -m pipelines.ops.ingest_ops --data-root data/source
   uv run python -m pipelines.qms.ingest_qms --data-root data/source
   uv run python -m pipelines.sharepoint.ingest_sharepoint --data-root data/source
   ```

7. Run dbt:

   ```powershell
   Set-Location dbt
   uv run dbt debug
   uv run dbt source freshness
   uv run dbt build
   ```

8. Start Airflow locally:

   ```powershell
   docker compose up airflow-init
   docker compose up airflow-webserver airflow-scheduler
   ```

   Airflow UI: `http://localhost:8080`, username `admin`, password `admin`.

## Airflow DAGs

- `erp_finance_bronze_ingestion`: generates local source extracts, validates ERP files, loads Bronze via dlt, and validates platform structure.
- `dbt_medallion_transformations`: runs source freshness, staging, Silver, Gold, dbt tests, and exports test results.
- `power_bi_reporting_refresh`: validates Gold marts and triggers the Power BI refresh placeholder.

## Snowflake Design

Databases:

- `RAW_DB`: immutable source-shaped Bronze tables.
- `CORE_DB`: staging, Silver models, and observability.
- `MART_DB`: Gold facts, dimensions, and marts.

Warehouses:

- `INGEST_WH`
- `TRANSFORM_WH`
- `REPORTING_WH`

Roles:

- `DATA_ENGINEER`
- `FINANCE_ANALYST`
- `OPERATIONS_ANALYST`
- `EXECUTIVE_READER`

## dbt Layers

- Staging models standardize source naming, types, deduplication, and freshness.
- Silver models conform customers, sites, products, accounts, vendors, and core business entities.
- Gold models expose star schema dimensions/facts and KPI marts for Power BI.

Incremental Silver models use Snowflake `merge` strategy and `updated_at` watermarks.

## Data Quality

Quality controls include:

- dbt source freshness checks.
- `unique`, `not_null`, `accepted_values`, and `relationships` tests.
- Singular business-rule tests for invoice amounts, GL account integrity, and quality due dates.
- Pipeline observability tables:
  - `CORE_DB.OBSERVABILITY.pipeline_run_history`
  - `CORE_DB.OBSERVABILITY.pipeline_alerts`
  - `CORE_DB.OBSERVABILITY.data_quality_results`

## Power BI Delivery

Power BI assets are documented under `dashboards/powerbi/`.

Dashboards:

- Executive: revenue, operating margin, fulfillment, late shipments, open CAPAs, SLA compliance.
- Operations: throughput, inventory risk, yield, production trends, quality incidents.
- Finance: GL activity, spend by vendor, invoice aging, monthly close trends.
- Quality: CAPA aging, open deviations, SLA breaches, audit closure time.

## Operational SOPs

Runbooks live in `docs/sop/`:

- Pipeline restart procedures.
- dbt deployment steps.
- Airflow troubleshooting.
- Snowflake role management.

## Local Validation

Run lightweight checks:

```powershell
uv run python scripts/validate_project_structure.py
uv run pytest
```

## Resume Alignment

This project supports resume bullets around Snowflake warehouse engineering, dbt medallion modeling, dlt ingestion, Airflow orchestration, Power BI semantic modeling, enterprise KPI reporting, data quality monitoring, and pipeline observability.

