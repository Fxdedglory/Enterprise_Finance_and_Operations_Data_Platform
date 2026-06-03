# Azure App Service Deployment Package

Status: packaging guidance only. Do not provision Azure resources from this repo without an explicit deployment ACK.

## Recommended Hosting Shape

Use the simplest Azure shape first:

```text
One Azure App Service for FastAPI backend + built Vite frontend assets
One Azure Database for PostgreSQL Flexible Server for durable simulator source records
Optional Azure Storage Account later for export artifacts
Optional Application Insights for monitoring
```

The backend serves API routes under `/api/*` and serves the Vite production build from:

```text
app/frontend/dist
```

This means the frontend can use same-origin API calls in production by leaving `VITE_API_BASE_URL` empty at build time.

## Production Build Commands

Build the frontend:

```powershell
Set-Location app/frontend
$env:VITE_API_BASE_URL=""
npm ci
npm run build
```

Install backend dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Local production-style smoke start:

```powershell
$env:SIMULATOR_SERVE_FRONTEND="true"
$env:SIMULATOR_FRONTEND_DIST="app/frontend/dist"
python scripts/start_app_service.py
```

Startup import check without binding a port:

```powershell
python scripts/start_app_service.py --check
```

Azure App Service startup command:

```bash
python scripts/start_app_service.py
```

Equivalent explicit command:

```bash
python -m uvicorn app.backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers
```

## Frontend Strategy

Default production strategy:

```text
Single App Service, same-origin frontend + API
SIMULATOR_SERVE_FRONTEND=true
SIMULATOR_FRONTEND_DIST=app/frontend/dist
VITE_API_BASE_URL=
SIMULATOR_CORS_ORIGINS=https://<app-name>.azurewebsites.net
```

Split-hosting option later:

```text
Frontend on Static Web Apps or another App Service
Backend on App Service
VITE_API_BASE_URL=https://<api-app-name>.azurewebsites.net
SIMULATOR_CORS_ORIGINS=https://<frontend-hostname>
```

## PostgreSQL Production Data Flow

Initialize schema:

```powershell
$env:SIMULATOR_STORAGE_BACKEND="postgresql"
$env:SIMULATOR_DATABASE_URL="<set in App Service settings or local shell only>"
python scripts/init_source_database.py
```

Generate and load seed data:

```powershell
python scripts/load_seed_data_to_database.py --generate-first --truncate --seed 42 --scale 1
```

Run continuous simulator mode for an operator-owned demo process:

```powershell
python scripts/run_continuous_generation.py --interval-seconds 60 --seed 42 --scale 1 --cycles 10
```

`--cycles 0` is rejected unless an operator explicitly adds `--allow-infinite`. Keep `SIMULATOR_ALLOW_INFINITE_CONTINUOUS=false` for Azure App Service.

Export database-backed source batches:

```powershell
python scripts/export_database_batches.py --export-root data/synthetic/exports
```

Verify health:

```powershell
Invoke-RestMethod https://<app-name>.azurewebsites.net/api/health
Invoke-RestMethod https://<app-name>.azurewebsites.net/api/simulator/status
Invoke-RestMethod https://<app-name>.azurewebsites.net/api/dashboard/summary
```

Run local preflight before packaging:

```powershell
python scripts/preflight_check.py
```

Create the Azure deployment package with POSIX archive paths from Windows:

```powershell
python scripts/package_app_service_zip.py --output build/erp-app-service.zip
```

The helper packages tracked source files plus the ignored `app/frontend/dist`
build output, excludes local secrets and generated database files, and writes
archive entries with forward slashes for Linux App Service extraction.

## Notes

- App settings are injected into App Service as environment variables.
- Azure Database for PostgreSQL requires TLS for client connections; include `sslmode=require` unless a later approved networking setup requires a different validated option.
- Do not commit `app/frontend/dist`; build it during packaging/deployment.
- Do not commit generated seed data or export batches.

## Microsoft References

- Azure App Service Python configuration: https://learn.microsoft.com/en-us/azure/app-service/configure-language-python
- Azure App Service app settings: https://learn.microsoft.com/en-us/azure/app-service/configure-common
- Azure Database for PostgreSQL TLS: https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/security-connect-tls
