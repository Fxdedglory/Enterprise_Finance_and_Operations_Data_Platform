# Final Azure Deployment Execution Plan

Status: execution plan only. Do not run create, update, deploy, or delete commands until a separate Azure deployment ACK confirms the subscription, region, resource names, and cost guardrails.

## Deployment Guardrails

```text
No Docker.
No uv.
No Kubernetes.
No Snowflake/dbt/Power BI/SharePoint implementation.
No duplicate Azure resources.
No committed secrets.
No committed generated datasets or deployment ZIPs.
Every create command must be preceded by a list/show/check command.
Every update command should be preceded by a current-state show/list command.
```

## Recommended Names

Use one lowercase prefix for the portfolio/demo environment.

```text
Prefix: teem-erp-sim
Resource group: teem-erp-sim-rg
App Service plan: teem-erp-sim-plan
Web app/App Service: teem-erp-sim-app
PostgreSQL flexible server: teem-erp-sim-pg
PostgreSQL database: erp_simulator
Application Insights: teem-erp-sim-ai
Log Analytics workspace, optional: teem-erp-sim-law
Storage account, optional: teemerpsimst<unique-suffix>
```

Storage account names must be globally unique, lowercase, alphanumeric, and 3-24 characters. Use a short suffix such as initials plus a date or random number.

## Minimal-Cost Option

Recommended demo posture:

```text
App Service: Free F1 Linux plan for temporary smoke demos if acceptable.
App Service fallback: Basic B1 Linux plan for a steadier public portfolio demo.
PostgreSQL: Azure Database for PostgreSQL Flexible Server, Burstable B1ms, smallest approved storage, no HA.
Storage: skip at first; use App Service/local export filesystem until Azure Storage export writing is implemented.
Application Insights: optional; create only when monitoring is needed, set a conservative retention/daily-cap policy.
```

Cost notes:

```text
Free/Shared App Service tiers are for development and testing and have CPU quotas.
Basic B1 costs more but is a better always-available demo host.
Burstable PostgreSQL is intended for idle or low-baseline workloads; monitor CPU credits if the simulator runs often.
PostgreSQL Flexible Server supports stop/start, which is useful for demo cost control.
Do not enable PostgreSQL high availability for this portfolio demo unless explicitly approved.
```

## Local Variables For A Future Deployment Session

Use these only after confirming the Azure subscription and region.

```powershell
$SUBSCRIPTION_ID="<subscription-id>"
$LOCATION="eastus"
$PREFIX="teem-erp-sim"
$RG="teem-erp-sim-rg"
$PLAN="teem-erp-sim-plan"
$APP="teem-erp-sim-app"
$PG="teem-erp-sim-pg"
$PG_DB="erp_simulator"
$PG_ADMIN="<admin-user>"
$AI="teem-erp-sim-ai"
$LAW="teem-erp-sim-law"
$STORAGE="teemerpsimst<unique-suffix>"
$APP_URL="https://$APP.azurewebsites.net"
```

## Existing Azure Inventory Commands

Read-only commands to run before choosing reuse or create.

```bash
az account show --query "{subscription:name, subscriptionId:id, tenantId:tenantId}" --output table
az account list-locations --query "[].{name:name, displayName:displayName}" --output table
az group list --query "[].{name:name, location:location, tags:tags}" --output table
az appservice plan list --query "[].{name:name, resourceGroup:resourceGroup, location:location, os:reserved, sku:sku.name}" --output table
az webapp list --query "[].{name:name, resourceGroup:resourceGroup, state:state, hostNames:defaultHostName, plan:serverFarmId}" --output table
az postgres flexible-server list --query "[].{name:name, resourceGroup:resourceGroup, location:location, version:version, sku:sku.name, state:state}" --output table
az storage account list --query "[].{name:name, resourceGroup:resourceGroup, location:primaryLocation, sku:sku.name}" --output table
az resource list --resource-type "Microsoft.Insights/components" --query "[].{name:name, resourceGroup:resourceGroup, location:location}" --output table
az monitor log-analytics workspace list --query "[].{name:name, resourceGroup:resourceGroup, location:location}" --output table
```

Application Insights CLI extension option:

```bash
az monitor app-insights component show --output table
az monitor app-insights component show --resource-group teem-erp-sim-rg --app teem-erp-sim-ai --output table
```

## Final Local Verification Commands

Run these from the repo root immediately before packaging.

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
Set-Location app/frontend
npm ci
npm run build
Set-Location ../..
.\.venv\Scripts\python.exe scripts/preflight_check.py
.\.venv\Scripts\python.exe scripts/start_app_service.py --check
```

## Deployment Steps

### 1. Confirm Subscription

Read-only:

```bash
az account show --output table
az account set --subscription "<subscription-id>"
az account show --query "{subscription:name, subscriptionId:id, tenantId:tenantId}" --output table
```

### 2. Create Or Reuse Resource Group

Check first:

```bash
az group show --name teem-erp-sim-rg --output table
az group list --query "[?name=='teem-erp-sim-rg']" --output table
```

Create only after explicit approval if no suitable group exists:

```bash
az group create \
  --name teem-erp-sim-rg \
  --location eastus \
  --tags project=erp-simulator environment=demo owner=portfolio cost-control=manual
```

### 3. Create Or Reuse App Service Plan

Check first:

```bash
az appservice plan show --resource-group teem-erp-sim-rg --name teem-erp-sim-plan --output table
az appservice plan list --resource-group teem-erp-sim-rg --query "[].{name:name, location:location, sku:sku.name, os:reserved}" --output table
```

Create only after explicit approval:

```bash
az appservice plan create \
  --resource-group teem-erp-sim-rg \
  --name teem-erp-sim-plan \
  --location eastus \
  --is-linux \
  --sku F1
```

Use `--sku B1` instead of `F1` only when a steadier public demo is approved.

### 4. Create Or Reuse Web App

Check first:

```bash
az webapp show --resource-group teem-erp-sim-rg --name teem-erp-sim-app --output table
az webapp list --resource-group teem-erp-sim-rg --query "[].{name:name, state:state, hostNames:defaultHostName}" --output table
```

Create only after explicit approval:

```bash
az webapp create \
  --resource-group teem-erp-sim-rg \
  --plan teem-erp-sim-plan \
  --name teem-erp-sim-app \
  --runtime "PYTHON:3.12"
```

Show before configuration update:

```bash
az webapp config show --resource-group teem-erp-sim-rg --name teem-erp-sim-app --output table
```

Configure startup only after explicit approval:

```bash
az webapp config set \
  --resource-group teem-erp-sim-rg \
  --name teem-erp-sim-app \
  --startup-file "python scripts/start_app_service.py"
```

### 5. Create Or Reuse PostgreSQL Flexible Server

Check first:

```bash
az postgres flexible-server show --resource-group teem-erp-sim-rg --name teem-erp-sim-pg --output table
az postgres flexible-server list --resource-group teem-erp-sim-rg --query "[].{name:name, location:location, sku:sku.name, state:state, version:version}" --output table
```

Create only after explicit approval:

```bash
az postgres flexible-server create \
  --resource-group teem-erp-sim-rg \
  --name teem-erp-sim-pg \
  --location eastus \
  --tier Burstable \
  --sku-name Standard_B1ms \
  --version 16 \
  --storage-size 32 \
  --database-name erp_simulator \
  --admin-user "<admin-user>" \
  --admin-password "<strong-password>" \
  --public-access "<approved-admin-ip>"
```

Firewall rules must be restrictive. Do not use broad public access for a long-lived demo.

Check App Service outbound IPs before adding firewall rules:

```bash
az webapp show \
  --resource-group teem-erp-sim-rg \
  --name teem-erp-sim-app \
  --query "{outboundIpAddresses:outboundIpAddresses, possibleOutboundIpAddresses:possibleOutboundIpAddresses}" \
  --output table

az postgres flexible-server firewall-rule list \
  --resource-group teem-erp-sim-rg \
  --name teem-erp-sim-pg \
  --output table
```

Create firewall rules only for approved IPs:

```bash
az postgres flexible-server firewall-rule create \
  --resource-group teem-erp-sim-rg \
  --name teem-erp-sim-pg \
  --rule-name allow-app-outbound-001 \
  --start-ip-address "<app-outbound-ip>" \
  --end-ip-address "<app-outbound-ip>"
```

### 6. Create Or Reuse Application Insights

Check first:

```bash
az resource list --resource-type "Microsoft.Insights/components" --query "[?name=='teem-erp-sim-ai']" --output table
az monitor app-insights component show --resource-group teem-erp-sim-rg --app teem-erp-sim-ai --output table
```

Create only after explicit approval:

```bash
az monitor app-insights component create \
  --resource-group teem-erp-sim-rg \
  --app teem-erp-sim-ai \
  --location eastus \
  --application-type web \
  --retention-time 30
```

Capture the connection string without committing it:

```bash
az monitor app-insights component show \
  --resource-group teem-erp-sim-rg \
  --app teem-erp-sim-ai \
  --query connectionString \
  --output tsv
```

### 7. Optional Storage Account

Skip this for the first deployment unless export artifact persistence is explicitly approved.

Check first:

```bash
az storage account check-name --name teemerpsimst<unique-suffix>
az storage account show --resource-group teem-erp-sim-rg --name teemerpsimst<unique-suffix> --output table
az storage account list --resource-group teem-erp-sim-rg --query "[].{name:name, sku:sku.name, location:primaryLocation}" --output table
```

Create only after explicit approval:

```bash
az storage account create \
  --resource-group teem-erp-sim-rg \
  --name teemerpsimst<unique-suffix> \
  --location eastus \
  --sku Standard_LRS \
  --kind StorageV2 \
  --access-tier Hot \
  --https-only true
```

### 8. Configure App Settings

Show current settings first:

```bash
az webapp config appsettings list \
  --resource-group teem-erp-sim-rg \
  --name teem-erp-sim-app \
  --output table
```

Set non-secret settings only after explicit approval:

```bash
az webapp config appsettings set \
  --resource-group teem-erp-sim-rg \
  --name teem-erp-sim-app \
  --settings \
    SIMULATOR_ENV=azure \
    SIMULATOR_APP_VERSION=0.1.0 \
    SIMULATOR_BUILD_SHA="<commit-sha>" \
    SIMULATOR_STORAGE_BACKEND=postgresql \
    SIMULATOR_DATA_ROOT=/home/site/wwwroot/data/synthetic \
    SIMULATOR_EXPORT_ROOT=/home/site/wwwroot/data/synthetic/exports \
    SIMULATOR_DEFAULT_SEED=42 \
    SIMULATOR_CONTINUOUS_INTERVAL_SECONDS=60 \
    SIMULATOR_MIN_CONTINUOUS_INTERVAL_SECONDS=30 \
    SIMULATOR_MAX_CONTINUOUS_CYCLES=96 \
    SIMULATOR_ALLOW_INFINITE_CONTINUOUS=false \
    SIMULATOR_SERVE_FRONTEND=true \
    SIMULATOR_FRONTEND_DIST=app/frontend/dist \
    SIMULATOR_CORS_ORIGINS=https://teem-erp-sim-app.azurewebsites.net \
    VITE_API_BASE_URL=
```

Set secrets separately from a secure terminal session or Key Vault-backed process:

```bash
az webapp config appsettings set \
  --resource-group teem-erp-sim-rg \
  --name teem-erp-sim-app \
  --settings \
    SIMULATOR_DATABASE_URL="<postgresql+psycopg-url-with-sslmode-require>" \
    APPINSIGHTS_CONNECTION_STRING="<application-insights-connection-string>"
```

### 9. Initialize Database

Run from a trusted local terminal with approved network access to the PostgreSQL server.

```powershell
$env:SIMULATOR_STORAGE_BACKEND="postgresql"
$env:SIMULATOR_DATABASE_URL="<postgresql+psycopg-url-with-sslmode-require>"
.\.venv\Scripts\python.exe scripts/init_source_database.py
.\.venv\Scripts\python.exe scripts/load_seed_data_to_database.py --generate-first --truncate --seed 42 --scale 1
```

Verify source records loaded:

```powershell
$env:SIMULATOR_STORAGE_BACKEND="postgresql"
$env:SIMULATOR_DATABASE_URL="<postgresql+psycopg-url-with-sslmode-require>"
.\.venv\Scripts\python.exe scripts/export_database_batches.py --export-root data/synthetic/exports
```

### 10. Package And Deploy App

Build frontend locally:

```powershell
Set-Location app/frontend
$env:VITE_API_BASE_URL=""
npm ci
npm run build
Set-Location ../..
```

Create a deployment ZIP that includes tracked source plus the ignored frontend build output:

```powershell
Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force build/package | Out-Null
git archive --format=zip --output build/source.zip HEAD
Expand-Archive build/source.zip build/package -Force
New-Item -ItemType Directory -Force build/package/app/frontend/dist | Out-Null
Copy-Item -Recurse app/frontend/dist/* build/package/app/frontend/dist/
Compress-Archive -Path build/package/* -DestinationPath build/erp-simulator.zip -Force
```

Show app before deployment:

```bash
az webapp show --resource-group teem-erp-sim-rg --name teem-erp-sim-app --output table
```

Deploy only after explicit approval:

```bash
az webapp deploy \
  --resource-group teem-erp-sim-rg \
  --name teem-erp-sim-app \
  --src-path build/erp-simulator.zip \
  --type zip
```

### 11. Verify Health Endpoint

```powershell
Invoke-RestMethod https://teem-erp-sim-app.azurewebsites.net/api/health
Invoke-RestMethod https://teem-erp-sim-app.azurewebsites.net/api/simulator/status
Invoke-RestMethod https://teem-erp-sim-app.azurewebsites.net/api/simulator/config
Invoke-RestMethod https://teem-erp-sim-app.azurewebsites.net/api/dashboard/summary
```

Expected:

```text
/api/health status = ok
storage_backend = postgresql
database_configured = true
frontend_build_available = true
```

### 12. Verify Frontend Loads

```powershell
Invoke-WebRequest https://teem-erp-sim-app.azurewebsites.net/ -UseBasicParsing
```

Then open:

```text
https://teem-erp-sim-app.azurewebsites.net/
```

Confirm the ERP Simulator dashboard loads, row-count cards render, and the Simulator Health page shows the active storage backend.

### 13. Verify Simulator Generation Works

Run guarded API actions:

```powershell
Invoke-RestMethod `
  -Method Post `
  https://teem-erp-sim-app.azurewebsites.net/api/generation/seed `
  -Body '{"seed":42,"scale":1,"confirm":true}' `
  -ContentType 'application/json'

Invoke-RestMethod `
  -Method Post `
  https://teem-erp-sim-app.azurewebsites.net/api/generation/validation `
  -Body '{}' `
  -ContentType 'application/json'

Invoke-RestMethod `
  -Method Post `
  https://teem-erp-sim-app.azurewebsites.net/api/exports/batches `
  -Body '{"confirm":true}' `
  -ContentType 'application/json'
```

Then recheck:

```powershell
Invoke-RestMethod https://teem-erp-sim-app.azurewebsites.net/api/generation/runs
Invoke-RestMethod https://teem-erp-sim-app.azurewebsites.net/api/validation/results
Invoke-RestMethod https://teem-erp-sim-app.azurewebsites.net/api/exports/batches
```

Do not start infinite continuous generation in App Service. Continuous mode remains an operator-owned local process.

## Rollback And Cleanup Notes

Stop the app without deleting resources:

```bash
az webapp show --resource-group teem-erp-sim-rg --name teem-erp-sim-app --output table
az webapp stop --resource-group teem-erp-sim-rg --name teem-erp-sim-app
```

Restart later:

```bash
az webapp start --resource-group teem-erp-sim-rg --name teem-erp-sim-app
```

Stop PostgreSQL to reduce cost when not demoing:

```bash
az postgres flexible-server show --resource-group teem-erp-sim-rg --name teem-erp-sim-pg --output table
az postgres flexible-server stop --resource-group teem-erp-sim-rg --name teem-erp-sim-pg
```

Start PostgreSQL:

```bash
az postgres flexible-server start --resource-group teem-erp-sim-rg --name teem-erp-sim-pg
```

Delete individual optional resources only after confirming they are not reused:

```bash
az storage account show --resource-group teem-erp-sim-rg --name teemerpsimst<unique-suffix> --output table
az storage account delete --resource-group teem-erp-sim-rg --name teemerpsimst<unique-suffix>

az monitor app-insights component show --resource-group teem-erp-sim-rg --app teem-erp-sim-ai --output table
az monitor app-insights component delete --resource-group teem-erp-sim-rg --app teem-erp-sim-ai
```

Delete the whole resource group only if this resource group is dedicated to the simulator:

```bash
az group show --name teem-erp-sim-rg --output table
az resource list --resource-group teem-erp-sim-rg --query "[].{name:name, type:type}" --output table
az group delete --name teem-erp-sim-rg
```

## Final Approval Gate

Before any future execution, confirm:

```text
[ ] Subscription ID is approved.
[ ] Region is approved.
[ ] App Service total VM quota is at least 1 for the chosen subscription and region.
[ ] Resource names are approved and checked for duplicates.
[ ] App Service tier is approved.
[ ] PostgreSQL tier/storage/backup posture is approved.
[ ] Public network/firewall posture is approved.
[ ] Application Insights and Storage are approved or intentionally skipped.
[ ] Local verification commands passed.
[ ] No generated data, build output, secrets, or ZIP packages are staged.
```

## Microsoft References

- Azure App Service plan tiers and billing: https://learn.microsoft.com/en-us/azure/app-service/overview-hosting-plans
- Azure Database for PostgreSQL Flexible Server overview and stop/start cost controls: https://learn.microsoft.com/en-us/azure/postgresql/overview
- Azure Database for PostgreSQL compute tiers and Burstable guidance: https://learn.microsoft.com/en-us/azure/postgresql/compute-storage/concepts-compute
- Azure Storage account naming rules: https://learn.microsoft.com/en-us/azure/azure-resource-manager/troubleshooting/error-storage-account-name
- Azure App Service ZIP deployment: https://learn.microsoft.com/en-us/azure/app-service/deploy-run-package
- Azure CLI Application Insights component commands: https://learn.microsoft.com/en-gb/cli/azure/monitor/app-insights/component
