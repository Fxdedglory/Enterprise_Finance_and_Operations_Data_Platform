# Azure Deployment Result

Status: blocked before deployment.

Date: 2026-05-29

## Outcome

The Azure deployment did not complete because both enabled Azure subscriptions available in the CLI session have App Service regional VM quota set to zero for Linux App Service plan creation.

No App Service, PostgreSQL server, Application Insights resource, Storage Account, or deployment package remains deployed from this attempt.

## Azure Context Checked

Default subscription checked first:

```text
Subscription name: Azure subscription 1
Subscription ID: f2070e9d-afc1-4f89-accb-0ad1b3fbb84c
Tenant ID: 88e660ff-8d3d-44c9-b2a4-9d1ee29a39da
```

Second enabled subscription checked after the default subscription was blocked:

```text
Subscription name: Azure subscription 1
Subscription ID: 27369a6a-a680-44e3-b04f-244b3e920d6c
Tenant ID: ff89e0a2-9051-451c-bea2-4653067decf1
```

The original default subscription was restored at the end of the attempt:

```text
f2070e9d-afc1-4f89-accb-0ad1b3fbb84c
```

## Inventory Result

The default subscription had no existing compatible resources to reuse:

```text
Resource groups: none
App Service plans: none
Web apps: none
PostgreSQL flexible servers: none
Storage accounts: none
Application Insights resources: none
Log Analytics workspaces: none
```

The second enabled subscription had one existing resource group:

```text
rg-dpecp-dev-eus
```

That existing resource group was not modified because it appeared unrelated to this standalone ERP simulator deployment.

## Local Checks Passed

These checks passed before resource creation was attempted:

```text
pytest: 27 passed, 1 existing Starlette/httpx deprecation warning
ruff: passed
npm run build: passed
preflight: passed
App Service startup check: passed
```

## Resources Attempted

The plan followed the documented no-duplicate-resource rule:

```text
az group show/list ran before resource group create
az appservice plan show/list ran before App Service plan create
```

Temporary resource groups created during the attempt:

```text
teem-erp-sim-rg in subscription f2070e9d-afc1-4f89-accb-0ad1b3fbb84c
teem-erp-sim-rg in subscription 27369a6a-a680-44e3-b04f-244b3e920d6c
```

Both resource groups were empty after App Service plan creation failed. Both were deleted and verified absent.

## Blocker

App Service plan creation failed in both subscriptions with:

```text
Operation cannot be completed without additional quota.
Current Limit (Total VMs): 0
Current Usage: 0
Amount required for this deployment (Total VMs): 1
Minimum new limit required: 1
```

The failure occurred while trying to create:

```text
Resource group: teem-erp-sim-rg
App Service plan: teem-erp-sim-plan
SKU: F1
OS: Linux
Locations tried: eastus, eastus2
```

## Deployed URL

No deployed URL exists yet.

Expected future URL after quota is available:

```text
https://teem-erp-sim-app.azurewebsites.net/
```

## Storage Backend

No hosted storage backend was configured because App Service provisioning was blocked before application deployment.

Expected future target:

```text
SIMULATOR_STORAGE_BACKEND=postgresql
Azure Database for PostgreSQL Flexible Server
```

## Known Issues

```text
Azure App Service plan creation requires at least one App Service VM quota in the selected subscription/region.
The available subscriptions currently report Total VMs quota 0 for the attempted App Service plan creation.
No PostgreSQL server was created because the web hosting layer was blocked.
No Application Insights resource was created because the app was not deployed.
```

## Next Steps

1. Request an App Service quota increase to at least `1` total VM for the preferred subscription and region.
2. Alternatively, provide a subscription/resource group that already has App Service quota or an existing compatible Linux App Service plan.
3. Re-run `docs/azure/final_azure_deployment_execution_plan.md` from the inventory step.
4. Reuse the existing `teem-erp-sim-*` names if still available.
5. Create PostgreSQL only after App Service hosting can be created or reused.

Detailed unblock and alternate-hosting docs:

```text
docs/azure/quota_unblock_plan.md
docs/azure/alternate_hosting_options.md
```

## Cleanup Verification

The deployment attempt left no simulator resource group behind in either checked subscription:

```text
teem-erp-sim-rg absent in f2070e9d-afc1-4f89-accb-0ad1b3fbb84c
teem-erp-sim-rg absent in 27369a6a-a680-44e3-b04f-244b3e920d6c
```
