# Azure Quota Unblock Plan

Status: planning only. Do not retry App Service creation until quota is confirmed available.

Date: 2026-05-29

## Exact Quota Issue

Azure deployment is blocked by subscription quota, not by the ERP simulator application.

Observed failure:

```text
Operation cannot be completed without additional quota.
Current Limit (Total VMs): 0
Current Usage: 0
Amount required for this deployment (Total VMs): 1
Minimum new limit required: 1
```

Context:

```text
Service: Azure App Service
Operation: Linux App Service Plan creation
Plan name: teem-erp-sim-plan
Resource group: teem-erp-sim-rg
SKU attempted: F1
Regions attempted: eastus, eastus2
Subscriptions checked:
  f2070e9d-afc1-4f89-accb-0ad1b3fbb84c
  27369a6a-a680-44e3-b04f-244b3e920d6c
```

Cleanup status:

```text
No App Service Plan was created.
No Web App was created.
No PostgreSQL flexible server was created.
No Storage Account was created.
No Application Insights resource was created.
No generated data or deployment package was committed.
Temporary empty teem-erp-sim-rg resource groups were deleted and verified absent.
```

Local app checks passed before Azure provisioning was attempted:

```text
pytest: 27 passed, 1 existing Starlette/httpx deprecation warning
ruff: passed
npm run build: passed
preflight: passed
App Service startup check: passed
```

## Primary Fix

Request an Azure App Service quota increase for `Total VMs` from `0` to at least `1` in the desired subscription and region.

Recommended target:

```text
Subscription: choose one approved subscription
Region: eastus or another approved region with available quota
Provider/service: Microsoft.Web / Azure App Service
Quota: Total VMs
Requested limit: 1 minimum
Preferred buffer: 2 if Azure permits it, to allow one App Service plan plus room for replacement/testing
```

Requesting quota does not itself create billable resources. Cost starts when resources such as App Service Plans or PostgreSQL servers are created.

## Azure Portal Steps

Use the Azure Portal if the CLI quota API does not expose the App Service quota cleanly.

1. Sign in to the Azure Portal.
2. Search for `Quotas`.
3. Open the `Quotas` service.
4. Select the intended subscription.
5. Filter by provider/service for `App Service`, `Microsoft.Web`, or the relevant Web/App Service quota provider label shown in the portal.
6. Filter by region, for example `East US` or the approved deployment region.
7. Find the quota row whose quota name or description matches `Total VMs`.
8. Select the editable pencil/request action if available.
9. Set the new quota to at least `1`; use `2` if a small buffer is allowed.
10. Submit the request and wait for approval.
11. If the portal marks the quota as non-adjustable or cannot fulfill it automatically, create the support request offered by the portal.
12. After approval, rerun the verification commands below before retrying deployment.

Microsoft Learn notes that Azure quota increases can be requested from `My quotas`; adjustable quotas expose an edit/pencil action, and requests are often reviewed within a few minutes. If the quota is non-adjustable, the portal routes to a support request.

## Azure CLI Verification Commands

Install or update the quota extension if needed:

```bash
az extension add --name quota --upgrade
az provider register --namespace Microsoft.Quota
```

Confirm active subscription:

```bash
az account show --query "{subscription:name, subscriptionId:id, tenantId:tenantId, isDefault:isDefault}" --output table
```

Set variables:

```bash
SUBSCRIPTION_ID="<approved-subscription-id>"
REGION="eastus"
SCOPE="/subscriptions/$SUBSCRIPTION_ID/providers/Microsoft.Web/locations/$REGION"
```

List Microsoft.Web quotas and discover the exact quota resource name:

```bash
az quota list \
  --scope "$SCOPE" \
  --output table

az quota list \
  --scope "$SCOPE" \
  --query "[?contains(tolower(properties.name.localizedValue), 'total') || contains(tolower(name.value), 'total')]" \
  --output json
```

If the quota list includes a `Total VMs` row, use the returned quota resource name in the next commands. Do not assume the resource name; discover it from the list output.

Show the specific quota after discovering the name:

```bash
az quota show \
  --scope "$SCOPE" \
  --resource-name "<discovered-total-vms-resource-name>" \
  --output json
```

Show usage:

```bash
az quota usage show \
  --scope "$SCOPE" \
  --resource-name "<discovered-total-vms-resource-name>" \
  --output json
```

If the CLI reports that Microsoft.Web quotas are unsupported or returns `BadRequest`, use the Azure Portal `Quotas` flow above and confirm the result by retrying the App Service Plan `show/list` and then the create command only after approval.

Optional CLI quota request if Microsoft.Web exposes the quota as adjustable:

```bash
az quota update \
  --scope "$SCOPE" \
  --resource-name "<discovered-total-vms-resource-name>" \
  --limit-object value=1 \
  --resource-type dedicated
```

Check request status:

```bash
az quota request status list \
  --scope "$SCOPE" \
  --output table
```

## Deployment Retry Gate

Do not retry App Service creation until all of these are true:

```text
[ ] Approved subscription is confirmed.
[ ] Approved region is confirmed.
[ ] App Service `Total VMs` quota is at least 1 in that subscription/region.
[ ] `az appservice plan list` confirms no duplicate teem-erp-sim-plan exists.
[ ] `az webapp list` confirms no duplicate teem-erp-sim-app exists.
[ ] Local preflight passes.
[ ] The deployment plan is rerun from inventory, not from the failed create step.
```

Verification before retry:

```bash
az appservice plan list --query "[].{name:name, resourceGroup:resourceGroup, location:location, sku:sku.name}" --output table
az webapp list --query "[].{name:name, resourceGroup:resourceGroup, state:state, hostNames:defaultHostName}" --output table
az group list --query "[?name=='teem-erp-sim-rg'].{name:name, location:location}" --output table
```

## Cost Controls

```text
Request only the quota needed to unblock the demo.
Prefer F1 if available and acceptable for smoke/demo use.
Use B1 only when a steadier portfolio demo is explicitly approved.
Do not create PostgreSQL until App Service can be created or a compatible existing App Service plan is identified.
Do not create Storage until export artifact persistence is implemented and needed.
Do not create duplicate resources across subscriptions.
Stop/delete demo resources when not actively needed.
```

## References

- Azure Portal quota increase quickstart: https://learn.microsoft.com/en-us/azure/quotas/quickstart-increase-quota-portal
- Azure quotas overview: https://learn.microsoft.com/en-us/azure/quotas/quotas-overview
- Azure subscription and service limits: https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits
