# Azure App Settings Reference

Status: reference only. Store real values in App Service settings, GitHub secrets, or Key Vault, not in Git.

## Local CSV Mode

```text
SIMULATOR_ENV=local
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_DATABASE_URL=
SIMULATOR_DATA_ROOT=data/synthetic
SIMULATOR_EXPORT_ROOT=data/synthetic/exports
SIMULATOR_DEFAULT_SEED=42
SIMULATOR_CONTINUOUS_INTERVAL_SECONDS=60
SIMULATOR_SERVE_FRONTEND=true
SIMULATOR_FRONTEND_DIST=app/frontend/dist
SIMULATOR_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Azure Single App Service Mode

```text
SIMULATOR_ENV=azure
SIMULATOR_STORAGE_BACKEND=postgresql
SIMULATOR_DATABASE_URL=postgresql+psycopg://USER:CREDENTIAL@HOST:5432/DBNAME?sslmode=require
SIMULATOR_DATA_ROOT=/home/site/wwwroot/data/synthetic
SIMULATOR_EXPORT_ROOT=/home/site/wwwroot/data/synthetic/exports
SIMULATOR_DEFAULT_SEED=42
SIMULATOR_CONTINUOUS_INTERVAL_SECONDS=60
SIMULATOR_SERVE_FRONTEND=true
SIMULATOR_FRONTEND_DIST=app/frontend/dist
SIMULATOR_CORS_ORIGINS=https://<app-name>.azurewebsites.net
VITE_API_BASE_URL=
APPINSIGHTS_CONNECTION_STRING=<optional App Service setting>
AZURE_STORAGE_CONNECTION_STRING=<optional App Service setting>
```

## Split Frontend/API Mode

```text
VITE_API_BASE_URL=https://<api-app-name>.azurewebsites.net
SIMULATOR_CORS_ORIGINS=https://<frontend-hostname>
SIMULATOR_SERVE_FRONTEND=false
```

## Setting Notes

```text
SIMULATOR_STORAGE_BACKEND
  csv for local file-backed mode.
  postgresql for Azure Database for PostgreSQL-backed source records.

SIMULATOR_DATABASE_URL
  Required only when SIMULATOR_STORAGE_BACKEND=postgresql.
  Must not be committed.

SIMULATOR_DATA_ROOT
  Local CSV source root. Still used by generation scripts and temporary exports.

SIMULATOR_EXPORT_ROOT
  Local export batch root. Azure Storage export writing is planned but not enabled yet.

SIMULATOR_CORS_ORIGINS
  Comma-separated exact frontend origins. Avoid wildcards in Azure.

VITE_API_BASE_URL
  Empty for same-origin App Service hosting.
  Backend URL for split frontend/API hosting.
```
