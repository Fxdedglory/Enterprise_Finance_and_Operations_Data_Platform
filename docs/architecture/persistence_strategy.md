# Persistence Strategy

Status: CSV storage is the default local mode. PostgreSQL source persistence is implemented as an optional mode.

## Current Pattern

The simulator currently stores generated source data as CSV and JSON files under:

```text
data/synthetic/
  netsuite/
  sap_hana/
  simulator_control/
  exports/
```

This pattern is intentional for local development:

- No Docker required.
- No local database required.
- Generated data is easy to inspect.
- Generated bulk data stays ignored by Git.
- Export batches remain source-shaped for future downstream extraction.
- CSV and JSON writes use temp files followed by atomic replace.
- Seed cycles can stage and validate data before publishing to the active source folders.

## Runtime Configuration

The backend reads configuration from environment variables through `app/backend/config.py`.

Current storage variables:

```text
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_DATA_ROOT=data/synthetic
SIMULATOR_EXPORT_ROOT=data/synthetic/exports
SIMULATOR_CONTINUOUS_INTERVAL_SECONDS=60
SIMULATOR_DATABASE_URL=
```

Implemented backends:

```text
csv
postgresql
postgres
```

`azure_sql` remains a documented future option and is intentionally not enabled yet.

## Storage Abstraction

The backend now uses a small `SourceStore` protocol in `app/backend/storage.py`.

Implemented:

```text
CsvSourceStore
DatabaseSourceStore for PostgreSQL source_records
```

Current PostgreSQL pattern:

```text
simulator_source.source_records
simulator_source.generation_runs
simulator_source.validation_results
simulator_source.database_load_runs
simulator_source.export_manifests
```

The API handlers call the store for row counts and table samples. This keeps endpoint code insulated from whether data is read from CSV files or PostgreSQL.

## Future PostgreSQL / Azure SQL Plan

Recommended future target:

```text
Azure Database for PostgreSQL Flexible Server
```

Alternative:

```text
Azure SQL Database
```

Implemented first steps:

1. Added SQLAlchemy and psycopg dependencies.
2. Added PostgreSQL DDL in `sql/source_ddl/postgresql_source_database.sql`.
3. Implemented `DatabaseSourceStore` against `simulator_source.source_records`.
4. Added init, seed-load, and DB-export scripts.
5. Added storage abstraction tests that run without external services.
6. Kept CSV exports as a first-class output for downstream handoff.

Future improvements:

1. Add Alembic migrations after the DDL stabilizes.
2. Add optional typed source-table projections/views for high-value entities.
3. Add hosted integration tests against an approved Azure Database for PostgreSQL test database.
4. Add Azure Storage export writing after storage account reuse is approved.

## Azure App Service Implications

File-backed CSV storage is acceptable for local demos and short-lived App Service demos, but it is not durable enough for production-like hosted usage. App Service file storage can be recycled or scaled in ways that make file-backed state awkward.

For a longer-lived hosted simulator:

- Use PostgreSQL or Azure SQL for source persistence.
- Use Azure Storage for export artifacts.
- Keep `data/synthetic` as a local-only default.
- Set `SIMULATOR_DATABASE_URL` and `SIMULATOR_STORAGE_BACKEND` only after database persistence is implemented.

## Guardrails

Do not add:

```text
Snowflake loaders
dbt models
Power BI artifacts
SharePoint Reverse ETL
Docker Compose
Kubernetes manifests
```
