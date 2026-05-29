# Enterprise Finance & Operations ERP Simulator

Standalone NetSuite + SAP HANA-style ERP simulator for a regenerative medicine manufacturing CDMO scenario. The repo generates realistic synthetic source data, exposes a backend/API, and includes an internal admin UI scaffold for monitoring and operating the simulator.

## Scope

This repo owns:

```text
ERP simulator
Synthetic data generation
Source-system-like database
Simulator frontend/admin UI
Simulator backend/API
Azure hosting readiness
GitHub iteration
```

This repo does not own:

```text
Snowflake loading
dbt models
Power BI reports
SharePoint Reverse ETL
Clinical donor platform
HR platform
teemails.com domain integration
other E:\ directories
```

Downstream ingestion, transformation, reporting, and reverse ETL belong later in:

```text
E:\Data_Platform_Engineer_Cloud_Platform
```

## Guardrails

Do not use:

```text
Docker
Docker Compose
uv
Kubernetes
AKS
Helm
container deployment configs
```

Preferred local setup:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Business Scenario

The simulator models a multi-site regenerative medicine manufacturing company with finance, procurement, inventory, production, quality, customer order, and site operations activity.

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

## Source Domains

NetSuite-like finance and ERP:

```text
subsidiaries
accounting periods
chart of accounts
departments
classes
locations
customers
vendors
items
transactions and transaction lines
journal entries and journal entry lines
sales orders and invoices
payments
purchase orders and vendor bills
budget and forecast versions
fiscal close status
```

SAP HANA-like manufacturing and operations:

```text
plants
storage locations
material master
units of measure
batches/lots
work centers
routings and operations
production orders and operations
goods receipts and goods issues
inventory movements
inspection lots
quality results
nonconformance events
cost centers
profit centers
material cost records
site operations status
```

## App/API

The admin UI is an internal enterprise operations console with these sections:

```text
Simulator Dashboard
Finance
Inventory
Manufacturing
Quality
Vendors
Customers
Exports
Simulator Health
```

Backend route groups:

```text
/api/health
/api/simulator/status
/api/simulator/health
/api/simulator/config
/api/dashboard/summary
/api/generation/status
/api/generation/runs
/api/generation/logs
/api/generation/seed
/api/generation/incremental
/api/generation/validation
/api/generation/continuous/start
/api/generation/continuous/stop
/api/validation/results
/api/netsuite/*
/api/sap/*
/api/exports/*
/api/monitoring/*
/api/samples/*
```

Frontend scaffold:

```text
app/frontend/
```

Backend scaffold:

```text
app/backend/
```

## Configuration

Copy `.env.example` to `.env` for local overrides. Keep `.env` untracked.

Key variables:

```text
SIMULATOR_ENV=local
SIMULATOR_APP_VERSION=0.1.0
SIMULATOR_BUILD_SHA=local
SIMULATOR_DATA_ROOT=data/synthetic
SIMULATOR_EXPORT_ROOT=data/synthetic/exports
SIMULATOR_DEFAULT_SEED=42
SIMULATOR_CONTINUOUS_INTERVAL_SECONDS=60
SIMULATOR_MIN_CONTINUOUS_INTERVAL_SECONDS=5
SIMULATOR_MAX_CONTINUOUS_CYCLES=96
SIMULATOR_ALLOW_INFINITE_CONTINUOUS=false
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_DATABASE_URL=
SIMULATOR_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
SIMULATOR_SERVE_FRONTEND=true
SIMULATOR_FRONTEND_DIST=app/frontend/dist
VITE_API_BASE_URL=http://127.0.0.1:8000
APPINSIGHTS_CONNECTION_STRING=
AZURE_STORAGE_CONNECTION_STRING=
```

`SIMULATOR_STORAGE_BACKEND=csv` is the default local mode. `SIMULATOR_STORAGE_BACKEND=postgresql` enables the optional PostgreSQL-backed source-record store when `SIMULATOR_DATABASE_URL` is set.

## Local Commands

Generate seed data:

```powershell
python scripts/generate_seed_data.py --output-root data/synthetic --seed 42 --scale 1
```

Validate generated data:

```powershell
python scripts/validate_erp_data.py --output-root data/synthetic
```

Generate an incremental batch:

```powershell
python scripts/generate_incremental_events.py --business-date 2026-05-28
```

Run the local continuous simulator loop:

```powershell
python scripts/run_continuous_generation.py --interval-seconds 60 --seed 42 --scale 1 --cycles 5 --seed-on-start
```

Request a local continuous runner stop:

```powershell
python scripts/run_continuous_generation.py --request-stop
```

Export a source batch:

```powershell
python scripts/export_source_batches.py
```

Initialize a PostgreSQL source database:

```powershell
python scripts/init_source_database.py --database-url $env:SIMULATOR_DATABASE_URL
```

Generate/load seed data into PostgreSQL:

```powershell
python scripts/load_seed_data_to_database.py --generate-first --truncate --seed 42 --scale 1
```

Export PostgreSQL-backed source data:

```powershell
python scripts/export_database_batches.py --export-root data/synthetic/exports
```

Run backend/API:

```powershell
uvicorn app.backend.main:app --reload
```

Run backend in production-style App Service mode:

```powershell
python scripts/start_app_service.py
```

Useful local API checks:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/dashboard/summary
Invoke-RestMethod http://127.0.0.1:8000/api/generation/status
Invoke-RestMethod http://127.0.0.1:8000/api/validation/results
Invoke-RestMethod http://127.0.0.1:8000/api/samples/netsuite/invoices
Invoke-RestMethod http://127.0.0.1:8000/api/samples/sap/production_orders
```

Local API control examples:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/generation/seed -Body '{"seed":42,"scale":1,"confirm":true}' -ContentType 'application/json'
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/generation/incremental -Body '{"business_date":"2026-05-28","seed":42,"confirm":true}' -ContentType 'application/json'
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/generation/validation -Body '{}' -ContentType 'application/json'
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/exports/batches -Body '{"confirm":true}' -ContentType 'application/json'
```

Seed, incremental, and export API actions intentionally require `confirm=true` because they write generated source or export files.

Run tests:

```powershell
python -m pytest
ruff check .
```

Run frontend:

```powershell
Set-Location app/frontend
npm install
npm run dev
```

The admin UI includes:

```text
Simulator Dashboard
Finance
Inventory
Manufacturing
Quality
Vendors
Customers
Exports
Simulator Health
```

The dashboard exposes operator controls for seed generation, incremental batch generation, validation, latest run status, latest validation status, source freshness, and export batches.

Production frontend build:

```powershell
Set-Location app/frontend
npm ci
npm run build
```

## Demo Walkthrough

1. Generate deterministic seed data:

```powershell
python scripts/generate_seed_data.py --output-root data/synthetic --seed 42 --scale 1
```

2. Validate the generated ERP source relationships:

```powershell
python scripts/validate_erp_data.py --output-root data/synthetic
```

3. Start the backend/API:

```powershell
uvicorn app.backend.main:app --reload
```

4. Start the admin UI:

```powershell
Set-Location app/frontend
npm install
npm run dev
```

5. Open the dashboard at the Vite URL, review row-count cards, source freshness, latest generation run, validation status, and export manifests.

6. Use the guarded dashboard controls to run validation or create an export batch. Seed and incremental actions show a confirmation prompt before writing generated source files.

7. For a production-style single App Service smoke test, build the frontend and start the backend static-file server:

```powershell
Set-Location app/frontend
npm run build
Set-Location ../..
python scripts/start_app_service.py --check
python scripts/start_app_service.py
```

Screenshot placeholders for portfolio polish can be added under `docs/screenshots/` later; screenshots are not required for the current pre-Azure hardening pass.

## Preflight Check

Run the local pre-Azure checklist after building the frontend:

```powershell
python scripts/preflight_check.py
```

It verifies the frontend build, required backend files, documented environment variables, Git ignore rules for generated data, absence of Docker/uv/Kubernetes artifacts, and staged-file hygiene for secrets, generated files, and large files.

## Export Manifests

Export batches and incremental batches write `manifest.json` metadata under `data/synthetic/exports/<batch_id>/`.

Each manifest records:

```text
batch_id
extraction_batch_id
generated_at
source_table
row_count
checksum_sha256
total_row_count
```

Generated exports are ignored by Git. Only placeholder `.gitkeep` files should be tracked under generated-data folders.

## Generation Safety

CSV and JSON writes use same-directory temp files followed by atomic replace. Seed cycles run into a staging folder first, validate the staged dataset, and then publish source CSVs into the active data root. Continuous mode is a local Python process with a stop-file mechanism; the API reports status and can request stop, but starting long-running processes is intentionally operator-owned from a terminal. Continuous runs are bounded by default through `SIMULATOR_MAX_CONTINUOUS_CYCLES`, `SIMULATOR_MIN_CONTINUOUS_INTERVAL_SECONDS`, and `SIMULATOR_ALLOW_INFINITE_CONTINUOUS=false`.

## Documentation

Planning docs created for this reset:

```text
docs/architecture/repo_cleanup_plan.md
docs/architecture/no_docker_no_uv_migration.md
docs/architecture/implementation_backlog.md
docs/architecture/persistence_strategy.md
docs/contracts/enterprise_erp_simulator_contract.md
docs/mappings/netsuite_like_domain_model.md
docs/mappings/sap_hana_like_domain_model.md
docs/mappings/future_source_to_snowflake_handoff.md
docs/runbooks/local_development_runbook.md
docs/runbooks/downstream_handoff_to_data_platform.md
docs/azure/azure_hosting_plan.md
docs/azure/app_service_deployment_notes.md
docs/azure/app_service_deployment_package.md
docs/azure/app_settings_reference.md
docs/azure/azure_cli_no_provision_checklist.md
docs/azure/final_azure_deployment_execution_plan.md
docs/azure/deployment_result.md
docs/azure/quota_unblock_plan.md
docs/azure/alternate_hosting_options.md
```

## Repository Structure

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
  generation_service.py
  run_continuous_generation.py
  preflight_check.py
  start_app_service.py
  init_source_database.py
  load_seed_data_to_database.py
  export_database_batches.py
  export_source_batches.py
  validate_erp_data.py
sql/
  source_ddl/
    postgresql_source_database.sql
  sample_queries/
tests/
logs/
tree/
requirements.txt
README.md
```

## Azure Direction

Preferred hosting pattern:

```text
Azure App Service for web app/API
Azure Database for PostgreSQL or Azure SQL for simulator persistence
Azure Storage for export/log artifacts if needed
Application Insights for monitoring
```

No Docker and no Kubernetes.

Azure deployment preparation:

```text
Backend startup: python scripts/start_app_service.py
Frontend build: VITE_API_BASE_URL= npm ci && npm run build from app/frontend
CORS: set SIMULATOR_CORS_ORIGINS to exact hosted frontend origins
API base: leave VITE_API_BASE_URL empty for same-origin App Service hosting; set it to the backend URL for split hosting
Frontend serving: SIMULATOR_SERVE_FRONTEND=true and SIMULATOR_FRONTEND_DIST=app/frontend/dist
Persistence: use csv locally; use postgresql with SIMULATOR_DATABASE_URL for Azure Database for PostgreSQL
Exports: local filesystem now; Azure Storage is planned, not implemented
Final execution checklist: docs/azure/final_azure_deployment_execution_plan.md
Current deployment result: blocked by App Service Total VMs quota 0; see docs/azure/deployment_result.md
Quota unblock plan: docs/azure/quota_unblock_plan.md
Alternate hosting options: docs/azure/alternate_hosting_options.md
```

The GitHub Actions workflow is intentionally non-destructive. It installs dependencies, generates ignored local seed data, validates data, runs tests/lint, and builds the frontend. It does not log in to Azure or provision resources.

## Known Limitations

```text
File-backed CSV/JSON data is local-demo persistence, not durable hosted persistence.
Azure SQL is documented as a possible future option; PostgreSQL is the implemented database-backed path.
Azure Storage export writing is planned but not implemented.
Application Insights settings are documented but SDK instrumentation is not wired yet.
Continuous generation is local-process based and bounded by default; hosted scheduling is intentionally not implemented yet.
PostgreSQL source persistence is implemented as an optional path; local smoke tests do not require a running database.
```
