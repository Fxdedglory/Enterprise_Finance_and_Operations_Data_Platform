# Alternate Hosting Options

Status: planning only. Do not execute these alternatives until the user explicitly approves a new hosting target.

## Current Blocker

The primary Azure App Service path is blocked because available subscriptions report:

```text
App Service Plan creation quota failure
Current Limit (Total VMs): 0
Minimum required: 1
```

The application itself passed local checks. No Azure resources were left behind.

## Preferred Order

```text
1. Fix App Service quota and deploy the prepared App Service + PostgreSQL path.
2. Reuse another subscription or existing compatible Linux App Service plan with quota available.
3. Consider Static Web Apps + Azure Functions only if the architecture change is acceptable.
4. Consider an Azure VM only if quota/cost is favorable and managed PaaS options remain blocked.
5. Keep the local demo temporarily if Azure quota cannot be resolved quickly.
```

## Option 1: Another Subscription With App Service Quota

Use when:

```text
An approved subscription already has App Service Total VMs quota >= 1.
An existing Linux App Service plan can be reused without mixing unrelated workloads.
The no-duplicate-resource rule can still be followed.
```

Inventory commands:

```bash
az account list --output table
az account set --subscription "<subscription-id>"
az group list --query "[].{name:name, location:location}" --output table
az appservice plan list --query "[].{name:name, resourceGroup:resourceGroup, location:location, sku:sku.name, os:reserved}" --output table
az webapp list --query "[].{name:name, resourceGroup:resourceGroup, state:state, hostNames:defaultHostName}" --output table
```

Pros:

```text
Keeps the current backend/frontend deployment architecture.
Minimal code or packaging changes.
Can still use Azure Database for PostgreSQL.
```

Cons:

```text
Requires explicit subscription approval.
May still encounter PostgreSQL or network/firewall quotas.
Must avoid reusing unrelated production resources.
```

Cost posture:

```text
Reuse an existing compatible App Service plan if appropriate.
Otherwise use F1 for smoke/demo if allowed, or B1 only after cost approval.
```

## Option 2: Azure Static Web Apps Frontend + Azure Functions API

Use when:

```text
App Service quota remains blocked.
Static Web Apps and Functions quota are available.
The user accepts splitting the deployment into frontend and API components.
The backend can be adapted from FastAPI routes into Functions or wrapped behind Functions-compatible ASGI hosting.
```

Possible shape:

```text
Azure Static Web Apps Free plan for React/Vite frontend.
Azure Functions Flex Consumption or Consumption-style serverless API where available.
Azure Database for PostgreSQL only after API hosting is confirmed.
```

Important fit notes:

```text
This is an architecture change and should not be done silently.
FastAPI App Service static serving would be replaced by Static Web Apps hosting.
API route packaging and startup would need a Functions-specific scaffold.
Long-running continuous generation should remain local/operator-owned, not a Function loop.
```

Pros:

```text
Static Web Apps has a Free plan.
Functions can be pay-per-execution/serverless when available.
Good for a light portfolio demo.
```

Cons:

```text
Requires refactoring/deployment scaffolding.
Function hosting has its own quotas and timeout/runtime constraints.
The current backend is FastAPI, not Functions-native.
```

Cost posture:

```text
Use Static Web Apps Free plan first.
Use the lowest serverless Functions plan that supports the Python runtime and HTTP API needs.
Avoid PostgreSQL until API hosting is working.
```

## Option 3: Azure VM

Use only if:

```text
App Service quota cannot be fixed.
Functions/Static Web Apps are unsuitable or blocked.
VM quota is available.
The user accepts VM patching, OS maintenance, and process supervision.
```

Possible shape:

```text
Small B-series Linux VM.
Python venv + pip.
systemd service for FastAPI.
Nginx reverse proxy if public HTTPS is needed.
PostgreSQL local to the VM only for temporary demo use, or Azure Database for PostgreSQL if available.
```

Pros:

```text
Most flexible runtime.
May bypass App Service-specific quota.
Can run the current FastAPI/Vite build with minimal code changes.
```

Cons:

```text
Higher operational burden than App Service.
Requires OS security updates and firewall/NSG management.
May require static public IP and managed disk costs.
VM quota may also be limited.
Not the preferred Azure portfolio shape for this repo.
```

Cost posture:

```text
Use the smallest suitable B-series VM only after checking VM quota and pricing.
Stop/deallocate when not demoing.
Avoid premium disks unless required.
```

## Option 4: Temporary Local Demo

Use when:

```text
Azure quota cannot be resolved immediately.
The portfolio/demo can be shown from a local machine.
The priority is preserving a clean Azure deployment story without creating workaround resources.
```

Local demo commands:

```powershell
.\.venv\Scripts\python.exe scripts/generate_seed_data.py --output-root data/synthetic --seed 42 --scale 1
.\.venv\Scripts\python.exe scripts/validate_erp_data.py --output-root data/synthetic
Set-Location app/frontend
npm run build
Set-Location ../..
.\.venv\Scripts\python.exe scripts/start_app_service.py
```

Pros:

```text
Zero Azure cost.
No quota dependency.
Uses the same production-style FastAPI static frontend serving path.
```

Cons:

```text
Not publicly hosted.
Requires local machine availability for demos.
Does not prove Azure runtime deployment until quota is fixed.
```

## No-Duplicate-Resource Rule

Before any alternate hosting path creates a resource:

```text
Run a subscription/resource inventory.
Run the exact matching show/list/check command.
Reuse compatible resources first.
Do not modify unrelated existing resource groups.
Do not create PostgreSQL until compute hosting is confirmed.
Do not create Storage until export persistence is approved and implemented.
```

## References

- Azure Static Web Apps plans: https://learn.microsoft.com/en-us/azure/static-web-apps/plans
- Azure Functions hosting options: https://learn.microsoft.com/en-gb/azure/azure-functions/functions-scale
- Azure B-series virtual machines: https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/general-purpose/b-family
- Azure App Service plan limits: https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits
