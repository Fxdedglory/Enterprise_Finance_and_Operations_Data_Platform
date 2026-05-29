# Enterprise ERP Simulator Contract

Status: implementation scaffold current as of the pre-Azure hardening pass.

## Purpose

This repository will simulate source-system data and operating behavior for a NetSuite plus SAP HANA-style ERP landscape at a regenerative medicine manufacturing CDMO. It should feel like a realistic enterprise source environment that a downstream data platform can later extract from.

## In Scope

```text
ERP simulator
Synthetic data generation
Source-system-like database
Simulator backend/API
Simulator frontend/admin UI
Source freshness and data quality monitoring
Schema drift simulation
Export batches for downstream extraction
Azure hosting readiness
GitHub iteration
```

## Out of Scope

```text
Snowflake loading
dbt models
Power BI reports
SharePoint Reverse ETL
Clinical donor platform
HR platform
teemails.com domain integration
Other E:\ directories
```

## Sites and Entities

Required sites:

```text
Alachua, Florida
West Lafayette, Indiana
Eden Prairie, Minnesota
Glencoe, Minnesota
Neunkirchen, Germany
Glasgow, United Kingdom
Marton, New Zealand
```

The simulator should support multi-subsidiary accounting, site-specific operations, and cross-site manufacturing constraints.

## Source Systems

Planned logical source systems:

```text
NETSUITE_ERP
SAP_HANA_OPERATIONS
SIMULATOR_CONTROL
```

`NETSUITE_ERP` owns finance and order-to-cash/procure-to-pay source tables. `SAP_HANA_OPERATIONS` owns manufacturing, inventory, quality, and plant operations source tables. `SIMULATOR_CONTROL` owns generation runs, freshness, schema drift, data quality issues, and export manifests.

## Backend/API Contract

Route groups:

```text
GET  /api/health
GET  /api/simulator/status
GET  /api/simulator/config
GET  /api/simulator/health
GET  /api/dashboard/summary
GET  /api/generation/status
GET  /api/generation/runs
GET  /api/generation/logs
POST /api/generation/seed
POST /api/generation/incremental
POST /api/generation/validation
POST /api/generation/continuous/start
POST /api/generation/continuous/stop
GET  /api/row-counts
GET  /api/netsuite/*
GET  /api/sap/*
GET  /api/exports/*
POST /api/exports/batches
GET  /api/monitoring/source-freshness
GET  /api/monitoring/schema-drift-events
GET  /api/monitoring/data-quality-issues
GET  /api/validation/results
GET  /api/samples/{source}/{entity}
```

Implementation is read-heavy by default. Seed, incremental, and export endpoints run synchronously in local mode and require an explicit `confirm=true` payload because they write generated source/export files. Continuous process start remains guarded and operator-owned from a terminal.

## Frontend/Admin UI Contract

The UI should look like an internal enterprise operations platform, not a clone of SAP or NetSuite.

Required sections:

```text
Simulator Dashboard
Finance Activity
GL Activity
Sales Orders
Purchase Orders
Inventory
Manufacturing Orders
Quality Events
Sites
Vendors
Customers
Generation Jobs
Source Freshness
Schema Drift Events
Data Quality Issues
```

Required capabilities:

```text
View generated data
View row counts
View simulator status
Run seed generation
Run incremental generation
Run validation
Start and stop continuous fake activity when feasible
Export batches
View generation logs
View latest run result
View latest validation result
View source freshness
View schema drift events
View data quality issues
```

## Synthetic Data Behavior

Generation modes:

```text
full seed generation
daily incremental generation
continuous fake activity mode
deterministic seed mode
```

Data behaviors:

```text
late-arriving records
source updates
soft deletes
order cancellations
schema drift events
source freshness metadata
realistic row volumes
primary keys
foreign keys
created_at watermarks
updated_at watermarks
source_system fields
ingestion_batch_id fields
extraction timestamp fields
```

## Standard Metadata Fields

Every generated source table should include these fields where appropriate:

```text
source_system
source_table
source_primary_key
created_at
updated_at
is_deleted
deleted_at
ingestion_batch_id
extracted_at
schema_version
record_hash
```

Operational event tables may also include:

```text
event_id
event_type
event_status
event_at
site_id
```

## Storage Contract

Development storage defaults to file-backed CSV/JSON for portability and deterministic local demos. PostgreSQL is implemented as an optional database-backed mode through `SIMULATOR_STORAGE_BACKEND=postgresql`.

Implemented storage modes:

```text
csv
postgresql
postgres
```

PostgreSQL source records are stored in:

```text
simulator_source.source_records
```

The record ledger stores source namespace, source table, source primary key, batch/watermark metadata, and a JSONB payload so source schema drift can be preserved without breaking exports.

Exports should be written under:

```text
data/synthetic/exports/
```

Export batches should include:

```text
manifest.json
source table files
row counts
watermarks
schema version
generation run ID
extraction batch ID
checksums
```

## Quality and Monitoring Contract

The simulator should create monitoring records for:

```text
generation run status
source freshness
row count deltas
schema drift events
data quality issues
late-arriving records
soft deletes and cancellations
failed export attempts
```

Examples of simulated issues:

```text
stale SAP inventory movement feed
late NetSuite vendor bill update
new nullable field added to invoice lines
unexpected unit of measure value
negative inventory balance at a storage location
quality inspection result missing disposition
production order actual quantity below yield threshold
```

## Acceptance Criteria for Implementation

The implementation phase should not begin until this first-pass planning work is acknowledged.

First production implementation should be accepted when:

```text
Local venv setup works
No Docker files remain
No uv workflow remains
Seed data generation works
Incremental generation works
Backend health and status endpoints work
Admin UI shows row counts and simulator status
Export batch manifest is created
Tests validate key relationships and metadata fields
README reflects actual commands
```
