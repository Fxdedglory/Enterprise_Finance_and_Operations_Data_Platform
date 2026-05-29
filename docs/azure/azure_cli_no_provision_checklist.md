# Azure CLI No-Provision Checklist

Status: checklist only. Do not run create/update/delete commands without explicit user confirmation.

The final step-by-step execution checklist lives in `docs/azure/final_azure_deployment_execution_plan.md`.

## Read-Only Context Checks

Use these commands during a future deployment planning session to avoid duplicate resources.

```bash
az account show --query "{subscription:name, subscriptionId:id, tenantId:tenantId}" --output table
az group list --query "[].{name:name, location:location}" --output table
az appservice plan list --query "[].{name:name, resourceGroup:resourceGroup, location:location, sku:sku.name}" --output table
az webapp list --query "[].{name:name, resourceGroup:resourceGroup, state:state, hostNames:defaultHostName}" --output table
az postgres flexible-server list --query "[].{name:name, resourceGroup:resourceGroup, location:location, version:version}" --output table
az storage account list --query "[].{name:name, resourceGroup:resourceGroup, location:primaryLocation, sku:sku.name}" --output table
az resource list --resource-type "Microsoft.Insights/components" --query "[].{name:name, resourceGroup:resourceGroup, location:location}" --output table
az monitor log-analytics workspace list --query "[].{name:name, resourceGroup:resourceGroup, location:location}" --output table
```

## Existing Resource Reuse Questions

Confirm these before provisioning anything:

```text
[ ] Which subscription is approved for this simulator?
[ ] Which region is approved?
[ ] Is there an existing portfolio/demo resource group to reuse?
[ ] Is there an existing App Service Plan in the same region?
[ ] Is there an existing App Service that should host this app?
[ ] Is there an existing Azure Database for PostgreSQL Flexible Server to reuse?
[ ] Is there an existing Storage Account appropriate for export artifacts?
[ ] Who owns lifecycle/cost control for each reused resource?
```

## Commands Requiring Explicit Confirmation

Do not run any of these until the user gives a deployment ACK with subscription, region, resource group, and naming decisions:

```bash
az group create
az appservice plan create
az webapp create
az webapp up
az webapp deploy
az postgres flexible-server create
az postgres flexible-server db create
az storage account create
az deployment group create
azd up
azd deploy
terraform apply
```

## Non-Destructive App Setting Preview

Prepare values in a local note first. Apply only after confirmation.

```bash
az webapp config appsettings list \
  --resource-group <resource-group> \
  --name <app-name> \
  --output table
```

Potential future set command, not to run without ACK:

```bash
az webapp config appsettings set \
  --resource-group <resource-group> \
  --name <app-name> \
  --settings \
    SIMULATOR_ENV=azure \
    SIMULATOR_APP_VERSION=0.1.0 \
    SIMULATOR_BUILD_SHA=<commit-sha> \
    SIMULATOR_STORAGE_BACKEND=postgresql \
    SIMULATOR_DATA_ROOT=/home/site/wwwroot/data/synthetic \
    SIMULATOR_EXPORT_ROOT=/home/site/wwwroot/data/synthetic/exports \
    SIMULATOR_MIN_CONTINUOUS_INTERVAL_SECONDS=30 \
    SIMULATOR_MAX_CONTINUOUS_CYCLES=96 \
    SIMULATOR_ALLOW_INFINITE_CONTINUOUS=false \
    SIMULATOR_SERVE_FRONTEND=true \
    SIMULATOR_FRONTEND_DIST=app/frontend/dist \
    SIMULATOR_CORS_ORIGINS=https://<app-name>.azurewebsites.net
```

Set `SIMULATOR_DATABASE_URL` separately from a secret store or secure terminal session. Do not place it in a committed script.
