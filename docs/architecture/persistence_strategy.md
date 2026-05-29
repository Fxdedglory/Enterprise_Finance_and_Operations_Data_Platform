# Persistence Strategy

Status: Azure-readiness scaffold. File-backed storage is implemented; database-backed persistence is planned but not implemented.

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

`SIMULATOR_STORAGE_BACKEND=csv` is the only implemented backend today.

## Storage Abstraction

The backend now uses a small `SourceStore` protocol in `app/backend/storage.py`.

Implemented:

```text
CsvSourceStore
```

Planned:

```text
DatabaseSourceStore
```

The API handlers call the store for row counts and table samples. This keeps endpoint code insulated from the future move to PostgreSQL or Azure SQL.

## Future PostgreSQL / Azure SQL Plan

Recommended future target:

```text
Azure Database for PostgreSQL Flexible Server
```

Alternative:

```text
Azure SQL Database
```

Planned implementation steps:

1. Add SQLAlchemy and Alembic dependencies.
2. Create ORM/table metadata for NetSuite-like, SAP HANA-like, and simulator control tables.
3. Implement `DatabaseSourceStore`.
4. Add seed generation writers that can target CSV or database.
5. Add migrations for source-shaped persistence tables.
6. Add tests that run against SQLite locally or a temporary PostgreSQL test database.
7. Keep CSV exports as a first-class output for downstream handoff.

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
