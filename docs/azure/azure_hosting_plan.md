# Azure Hosting Plan

Status: deployment notes only. No Azure infrastructure is created in this pass.

## Recommended Azure Architecture

Use simple Azure hosting without Docker or Kubernetes:

```text
Azure App Service
Azure Database for PostgreSQL
Azure Storage Account for export artifacts if needed
Application Insights for application monitoring
Log Analytics workspace only if needed for centralized logs
```

Recommended first hosted shape:

```text
single App Service for backend/API and optional static frontend
single managed database for simulator persistence
single Storage Account container for export batches
single Application Insights resource connected to the App Service
```

## No Duplicate Resource Strategy

Before deployment:

1. List existing resource groups.
2. Reuse an existing portfolio/demo resource group when appropriate.
3. Reuse an existing App Service Plan if sizing and region match.
4. Reuse an existing database server if it is intended for portfolio simulator apps.
5. Reuse an existing Storage Account only if naming, lifecycle, and access boundaries are clear.
6. Create new resources only when reuse would mix unrelated ownership or risk deleting another app's data.

Recommended naming pattern if new resources are required:

```text
rg-erp-simulator-dev
app-erp-simulator-dev
plan-portfolio-dev
pg-portfolio-dev or sql-portfolio-dev
stportfoliosimdev
appi-erp-simulator-dev
```

## Database Choice

Preferred:

```text
Azure Database for PostgreSQL Flexible Server
```

Why:

- Good fit for relational source-system simulation.
- Strong local-to-cloud portability with SQLAlchemy.
- Supports the implemented `simulator_source.source_records` JSONB source ledger.
- Lower friction for app development than warehouse-first design.

Alternative:

```text
Azure SQL Database
```

Use Azure SQL if portfolio alignment with SQL Server is more important than PostgreSQL portability.

Current implementation note:

```text
SIMULATOR_STORAGE_BACKEND=postgresql
SIMULATOR_DATABASE_URL=postgresql+psycopg://...
```

Azure SQL is not implemented yet.

## Frontend Hosting Choice

Options:

```text
App Service serves built frontend assets through the backend
Azure Static Web Apps for frontend plus App Service for API
```

Start with the simplest choice:

```text
App Service for web app/API
```

Split to Static Web Apps only if the frontend becomes substantial and needs separate deployment.

Current implementation:

```text
FastAPI serves app/frontend/dist when SIMULATOR_SERVE_FRONTEND=true
Use VITE_API_BASE_URL empty for same-origin production builds
```

## Backend/API Hosting Choice

Use Azure App Service for the Python API.

Expected runtime:

```text
Python 3.11 or 3.12
FastAPI or similar lightweight API framework
gunicorn/uvicorn startup command
```

Do not use containers.

## Environment Variable Strategy

Use App Service application settings for:

```text
SIMULATOR_ENV
SIMULATOR_DATA_ROOT
SIMULATOR_EXPORT_ROOT
SIMULATOR_DEFAULT_SEED
SIMULATOR_STORAGE_BACKEND
SIMULATOR_DATABASE_URL
SIMULATOR_CORS_ORIGINS
SIMULATOR_SERVE_FRONTEND
SIMULATOR_FRONTEND_DIST
AZURE_STORAGE_CONNECTION_STRING
APPINSIGHTS_CONNECTION_STRING
```

Local `.env` remains untracked. `.env.example` should contain placeholders only.

Secrets should be stored in App Service settings or Key Vault if the project later needs stronger separation. Do not commit credentials.

## Logging Strategy

Local:

```text
logs/
```

Hosted:

```text
Application Insights traces
App Service logs
optional Log Analytics workspace
```

Simulator should log:

```text
generation run start/end/failure
row counts
export batch creation
source freshness updates
schema drift events
data quality issues
API errors
```

## Export Artifact Strategy

Local exports:

```text
data/synthetic/exports/
```

Hosted exports:

```text
Azure Storage container
```

Use lifecycle policies for old export batches if needed.

## Deployment Checklist

```text
[ ] Confirm no Dockerfile or compose file is required
[ ] Confirm no Kubernetes or AKS assets exist
[ ] Confirm requirements.txt installs cleanly
[ ] Confirm local tests pass
[ ] Confirm no secrets are staged
[ ] Confirm `VITE_API_BASE_URL` points at the intended API host for frontend builds
[ ] Confirm `VITE_API_BASE_URL` is empty for single-App-Service same-origin builds
[ ] Confirm `SIMULATOR_CORS_ORIGINS` contains exact frontend hostnames
[ ] Confirm `SIMULATOR_SERVE_FRONTEND=true` for single-App-Service hosting
[ ] Confirm database migration path exists
[ ] Confirm PostgreSQL DDL initialization script has run once
[ ] Confirm seed data load script targets the intended simulator database
[ ] Confirm App Service startup command is documented
[ ] Confirm environment variables are set
[ ] Confirm Application Insights is connected
[ ] Confirm export storage is configured if enabled
[ ] Confirm README includes current local and hosted commands
```

See `docs/azure/app_service_deployment_notes.md` for concrete startup commands and App Service settings.

## Cost-Control Notes

- Use a low-cost App Service Plan for demo workloads.
- Pause or scale down database resources when not actively used if practical.
- Set storage lifecycle rules for generated exports.
- Avoid duplicate databases for each iteration.
- Avoid always-on background generation unless actively demonstrating the simulator.
- Keep generated sample data out of Git when it becomes large.

## Explicit Non-Goals

Do not deploy:

```text
AKS
Helm
Kubernetes manifests
Docker containers
Snowflake resources
dbt jobs
Power BI refresh infrastructure
SharePoint Reverse ETL
```
