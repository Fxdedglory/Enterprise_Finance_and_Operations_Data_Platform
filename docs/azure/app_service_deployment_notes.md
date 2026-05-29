# Azure App Service Deployment Notes

Status: preparation notes only. No Azure resources are created by this repo.

## Recommended App Service Pattern

Start simple:

```text
Backend/API: Azure App Service, Python 3.12
Frontend: built Vite assets served separately or by a future backend static route
Persistence: local CSV for demos, PostgreSQL/Azure SQL planned
Exports: local CSV for demos, Azure Storage planned
Monitoring: Application Insights planned
```

Do not use Docker, Kubernetes, AKS, Helm, or container deployment configs.

## Backend Startup Command

For Azure App Service Python runtime:

```bash
python -m uvicorn app.backend.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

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
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_CORS_ORIGINS=https://<frontend-hostname>
APPINSIGHTS_CONNECTION_STRING=<set in Azure, do not commit>
AZURE_STORAGE_CONNECTION_STRING=<optional, set in Azure, do not commit>
```

Future database settings after database persistence is implemented:

```text
SIMULATOR_STORAGE_BACKEND=postgresql
SIMULATOR_DATABASE_URL=<set in Azure, do not commit>
```

Frontend build setting:

```text
VITE_API_BASE_URL=https://<api-app-service-name>.azurewebsites.net
```

## CORS Notes

Local development defaults:

```text
http://localhost:5173
http://127.0.0.1:5173
```

For Azure, set `SIMULATOR_CORS_ORIGINS` to exact frontend hostnames. Avoid wildcard origins once hosted.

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
- Database persistence is scaffolded as a seam but not implemented.
- Azure Storage export writing is planned but not implemented.
- Application Insights variables are documented but SDK instrumentation is not yet wired.
- Frontend static serving from the backend is not yet implemented.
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
