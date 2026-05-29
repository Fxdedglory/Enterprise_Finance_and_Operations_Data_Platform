# Azure App Service Deployment Notes

Status: preparation notes only. No Azure resources are created by this repo.

## Recommended App Service Pattern

Start simple:

```text
Backend/API: Azure App Service, Python 3.12
Frontend: built Vite assets served by the FastAPI backend from `app/frontend/dist`
Persistence: CSV for local demos, Azure Database for PostgreSQL for durable source state
Exports: local CSV for demos, Azure Storage planned
Monitoring: Application Insights planned
```

Do not use Docker, Kubernetes, AKS, Helm, or container deployment configs.

## Backend Startup Command

For Azure App Service Python runtime:

```bash
python scripts/start_app_service.py
```

The helper uses the App Service `PORT` environment variable and starts Uvicorn with proxy headers enabled.

If using a production process manager later:

```bash
python -m gunicorn app.backend.main:app -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

`gunicorn` is not currently required by `requirements.txt`; add it only when using that startup path.

## Frontend Build

Local production build:

```powershell
Set-Location app/frontend
npm ci
npm run build
```

The frontend reads the API base from:

```text
VITE_API_BASE_URL
```

For same-origin hosting, leave `VITE_API_BASE_URL` empty at build time and route `/api/*` to the backend. For split frontend/API hosting, set it to the backend App Service URL.

## Required App Settings

Backend App Service settings:

```text
SIMULATOR_ENV=azure
SIMULATOR_DATA_ROOT=/home/site/wwwroot/data/synthetic
SIMULATOR_EXPORT_ROOT=/home/site/wwwroot/data/synthetic/exports
SIMULATOR_DEFAULT_SEED=42
SIMULATOR_CONTINUOUS_INTERVAL_SECONDS=60
SIMULATOR_STORAGE_BACKEND=postgresql
SIMULATOR_DATABASE_URL=<Azure Database for PostgreSQL connection string, set in App Settings>
SIMULATOR_CORS_ORIGINS=https://<frontend-hostname>
SIMULATOR_SERVE_FRONTEND=true
SIMULATOR_FRONTEND_DIST=app/frontend/dist
APPINSIGHTS_CONNECTION_STRING=<set in Azure, do not commit>
AZURE_STORAGE_CONNECTION_STRING=<optional, set in Azure, do not commit>
```

Local/demo file-backed settings:

```text
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_DATABASE_URL=
```

Frontend build setting for split hosting:

```text
VITE_API_BASE_URL=https://<api-app-service-name>.azurewebsites.net
```

For the recommended single-App-Service pattern, build with `VITE_API_BASE_URL` empty.

## CORS Notes

Local development defaults:

```text
http://localhost:5173
http://127.0.0.1:5173
```

For Azure, set `SIMULATOR_CORS_ORIGINS` to exact frontend hostnames. Avoid wildcard origins once hosted.

## Frontend Serving

The FastAPI app serves the built frontend when these settings are enabled:

```text
SIMULATOR_SERVE_FRONTEND=true
SIMULATOR_FRONTEND_DIST=app/frontend/dist
```

Build before deployment packaging:

```powershell
Set-Location app/frontend
$env:VITE_API_BASE_URL=""
npm ci
npm run build
```

## Health Checks

Use these endpoints after deployment:

```text
GET /api/health
GET /api/simulator/status
GET /api/simulator/health
GET /api/dashboard/summary
GET /api/generation/status
GET /api/validation/results
```

Expected readiness:

```text
/api/health -> status ok
/api/simulator/health -> status healthy or attention with validation details
/api/dashboard/summary -> status ready after seed data exists
/api/simulator/status -> database_connectivity.status ok when DB mode is enabled
```

## PostgreSQL Deployment Preparation

Do not provision resources from this repo yet. Before a future deployment:

```text
[ ] Confirm whether an existing Azure Database for PostgreSQL Flexible Server can be reused.
[ ] Confirm database name, firewall/private networking, and SSL settings.
[ ] Store SIMULATOR_DATABASE_URL only in App Service settings, GitHub secrets, or Key Vault.
[ ] Run python scripts/init_source_database.py from an approved deployment context.
[ ] Run python scripts/load_seed_data_to_database.py --generate-first --truncate only against the intended simulator database.
[ ] Keep generated exports out of Git; use Azure Storage only after account reuse is approved.
```

## GitHub Actions

The current workflow is non-destructive:

```text
install Python dependencies
generate local ignored seed data
validate generated data
run pytest
run ruff
npm ci
npm run build
```

It does not log in to Azure, provision resources, or deploy.

## Known Limitations

- File-backed generated data is not durable production persistence.
- PostgreSQL source persistence is implemented as an optional path.
- Azure Storage export writing is planned but not implemented.
- Application Insights variables are documented but SDK instrumentation is not yet wired.
- Continuous generation is a local operator process today. Hosted scheduling should wait for durable database/storage persistence.

## Resource Reuse Checklist

Before future deployment:

```text
[ ] Confirm target subscription and region.
[ ] Reuse an existing resource group if appropriate.
[ ] Reuse an existing App Service Plan if sizing and region match.
[ ] Reuse existing database/server only if ownership is clear.
[ ] Reuse Storage Account only if lifecycle rules and access boundaries fit.
[ ] Do not create duplicate resources without explicit approval.
```
