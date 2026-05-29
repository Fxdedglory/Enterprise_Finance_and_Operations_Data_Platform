# Local Development Runbook

Status: current simulator workflow.

## Intended Local Setup

Use plain Python virtual environments and pip.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Do not use Docker, Docker Compose, uv, Kubernetes, AKS, or Helm.

## Simulator Commands

Seed generation:

```powershell
python scripts/generate_seed_data.py --seed 42 --scale 1 --output-root data/synthetic
```

NetSuite-like finance generation:

```powershell
python scripts/generate_netsuite_finance_data.py --seed 42 --output-root data/synthetic/netsuite
```

SAP HANA-like operations generation:

```powershell
python scripts/generate_sap_operations_data.py --seed 42 --output-root data/synthetic/sap_hana
```

Daily incremental generation:

```powershell
python scripts/generate_incremental_events.py --business-date 2026-05-28
```

Continuous local generation:

```powershell
python scripts/run_continuous_generation.py --interval-seconds 60 --seed 42 --scale 1 --cycles 5 --seed-on-start
```

Request a continuous runner stop:

```powershell
python scripts/run_continuous_generation.py --request-stop
```

Export source batch:

```powershell
python scripts/export_source_batches.py
```

Optional PostgreSQL source database initialization:

```powershell
python scripts/init_source_database.py --database-url $env:SIMULATOR_DATABASE_URL
```

Optional PostgreSQL seed load:

```powershell
python scripts/load_seed_data_to_database.py --generate-first --truncate --seed 42 --scale 1
```

Optional PostgreSQL-backed export:

```powershell
python scripts/export_database_batches.py --export-root data/synthetic/exports
```

Validate generated source data:

```powershell
python scripts/validate_erp_data.py
python -m pytest
```

## Backend/API Commands

Development server:

```powershell
uvicorn app.backend.main:app --reload
```

Production-style local server:

```powershell
$env:SIMULATOR_SERVE_FRONTEND="true"
$env:SIMULATOR_FRONTEND_DIST="app/frontend/dist"
python scripts/start_app_service.py
```

Expected health check:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

Operational API checks:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/dashboard/summary
Invoke-RestMethod http://127.0.0.1:8000/api/generation/status
Invoke-RestMethod http://127.0.0.1:8000/api/generation/logs
Invoke-RestMethod http://127.0.0.1:8000/api/validation/results
Invoke-RestMethod http://127.0.0.1:8000/api/exports/files
Invoke-RestMethod http://127.0.0.1:8000/api/samples/netsuite/invoices
Invoke-RestMethod http://127.0.0.1:8000/api/samples/sap/inventory_movements
```

Local API controls:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/generation/seed -Body '{"seed":42,"scale":1,"confirm":true}' -ContentType 'application/json'
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/generation/incremental -Body '{"business_date":"2026-05-28","seed":42,"confirm":true}' -ContentType 'application/json'
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/generation/validation -Body '{}' -ContentType 'application/json'
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/exports/batches -Body '{"confirm":true}' -ContentType 'application/json'
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/generation/continuous/stop -Body '{}' -ContentType 'application/json'
```

`/api/generation/continuous/start` is guarded by design. Start continuous generation from a terminal so the long-running process has an explicit operator-owned lifecycle.
Seed, incremental, and export API actions require `confirm=true` because they write generated source/export files.

## Frontend Commands

```powershell
Set-Location app/frontend
npm install
npm run dev
```

UI capabilities:

```text
dashboard cards for row counts, generation runs, source freshness, validation status
Finance, Inventory, Manufacturing, Quality, Vendors, Customers, Exports, and Simulator Health views
view row counts
view simulator status
run seed generation
run incremental generation
run validation
export batches
view logs
view latest run result
view latest validation result
view freshness
view schema drift
view data quality issues
```

## Environment Variables

`.env.example` focuses on simulator hosting:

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

Old downstream platform variables are intentionally absent.

## PostgreSQL Persistence Mode

CSV remains the local default. To use PostgreSQL:

```powershell
$env:SIMULATOR_STORAGE_BACKEND="postgresql"
$env:SIMULATOR_DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
python scripts/init_source_database.py
python scripts/load_seed_data_to_database.py --generate-first --truncate
uvicorn app.backend.main:app --reload
```

The database path stores source records in `simulator_source.source_records` with indexed source namespace, table, business key, watermark, batch, and JSONB payload fields. This preserves schema drift and CSV export compatibility. Local tests use mocks/in-memory stores and do not require PostgreSQL.

## Export Manifests

Full export batches and incremental batches write `manifest.json` under the batch folder. Each table entry includes:

```text
extraction_batch_id
source_system
source_table
file_path
row_count
generated_at
checksum_sha256
```

These manifests are source-system extraction metadata for future handoff only. They are not Snowflake, dbt, Power BI, or SharePoint implementation artifacts.

## Safety Notes

- Generated seed data is staged, validated, and then published into the active CSV source folders.
- CSV and JSON writes use temp files followed by atomic replace to avoid partial files.
- Continuous generation writes cycle logs to `data/synthetic/simulator_control/generation_cycles.jsonl`.
- The stop-file path is exposed by `/api/generation/status`; the stop API and `--request-stop` command create that file.
- Generated data and exports remain ignored by Git.
- Continuous runs are bounded by default; use `--cycles 0 --allow-infinite` only for a supervised local process.

## Demo Walkthrough

```powershell
python scripts/generate_seed_data.py --output-root data/synthetic --seed 42 --scale 1
python scripts/validate_erp_data.py --output-root data/synthetic
uvicorn app.backend.main:app --reload
```

In a second terminal:

```powershell
Set-Location app/frontend
npm install
npm run dev
```

Open the admin UI, review the ERP Simulator dashboard, run validation, and create an export batch from the guarded controls.

For a single-App-Service smoke:

```powershell
Set-Location app/frontend
npm run build
Set-Location ../..
python scripts/start_app_service.py --check
python scripts/preflight_check.py
```

## Local Validation Checklist

```text
[ ] .env is present locally and not tracked
[ ] requirements.txt install succeeds
[ ] seed generation succeeds
[ ] incremental generation succeeds
[ ] validation script succeeds
[ ] tests pass
[ ] frontend build succeeds
[ ] generated data size is reasonable
[ ] no secrets are staged
[ ] README commands match reality
```

## Troubleshooting Principles

- If data generation fails, rerun with a fixed seed and smaller scale.
- If validation fails, inspect the reported table and relationship first.
- If the backend cannot connect to the database, check `SIMULATOR_DATABASE_URL`.
- If exports are missing, check `SIMULATOR_EXPORT_ROOT` and the generation run status.
- If hosted logs are needed, use Application Insights rather than local files.
- If the frontend cannot call the API, check `VITE_API_BASE_URL` and `SIMULATOR_CORS_ORIGINS`.
- If `SIMULATOR_STORAGE_BACKEND` is `postgresql`, verify `SIMULATOR_DATABASE_URL` and initialize the source schema before loading seed data.
