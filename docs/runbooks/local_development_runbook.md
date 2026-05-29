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

Export source batch:

```powershell
python scripts/export_source_batches.py --batch-date 2026-05-28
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

Expected health check:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

Operational API checks:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/dashboard/summary
Invoke-RestMethod http://127.0.0.1:8000/api/validation/results
Invoke-RestMethod http://127.0.0.1:8000/api/exports/files
Invoke-RestMethod http://127.0.0.1:8000/api/samples/netsuite/invoices
Invoke-RestMethod http://127.0.0.1:8000/api/samples/sap/inventory_movements
```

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
export batches
view logs
view freshness
view schema drift
view data quality issues
```

## Environment Variables

`.env.example` focuses on simulator hosting:

```text
SIMULATOR_ENV=local
SIMULATOR_DATA_ROOT=data/synthetic
SIMULATOR_EXPORT_ROOT=data/synthetic/exports
SIMULATOR_DEFAULT_SEED=42
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_DATABASE_URL=
SIMULATOR_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
VITE_API_BASE_URL=http://127.0.0.1:8000
APPINSIGHTS_CONNECTION_STRING=
AZURE_STORAGE_CONNECTION_STRING=
```

Old downstream platform variables are intentionally absent.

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
- If `SIMULATOR_STORAGE_BACKEND` is not `csv`, the database-backed store is not implemented yet.
