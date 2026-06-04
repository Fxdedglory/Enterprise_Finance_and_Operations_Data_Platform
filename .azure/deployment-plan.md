# ERP External Scheduler Deployment Plan

Status: Complete

## Objective

Deploy the first ERP operational job outside App Service startup using Azure
Container Apps Jobs.

## Scope

- ERP only.
- Reuse existing ERP generation, validation, export, and Monitor publishing
  logic where available.
- Create a dedicated job entrypoint.
- Build and deploy a dev Container Apps Job.
- Execute one manual run and verify ERP and Monitor evidence.

## Constraints

- Do not modify Power BI, Snowflake models, dbt models, SharePoint, Clinical, or
  HR scheduler behavior.
- Do not expose secrets.
- Do not run scheduled generation from App Service startup.

## Target Azure Context

- Subscription: `27369a6a-a680-44e3-b04f-244b3e920d6c`
- Resource group: `rg-teemails-portfolio-dev-wcus`
- Region: West Central US

## Deployment Mode

- Azure CLI for Container Apps Job provisioning and manual execution.
- Container image source will be determined from existing Azure/container
  registry availability during implementation.

## Verification

- Container Apps Job manual execution succeeds.
- ERP dashboard and API health remain healthy.
- Monitor live runs shows an ERP `scheduled_generation_export` execution.
- Monitor telemetry reports `scheduled_generation_runs > 0`.

## Result

- ACR: `acrteemailserpdevwcus`
- Container Apps environment: `cae-teemails-ops-dev-wcus`
- Job: `job-teemails-erp-gen-dev`
- User-assigned identity: `id-teemails-erp-job-dev-wcus`
- Successful execution: `job-teemails-erp-gen-dev-fppoj3e`
- Image: `acrteemailserpdevwcus.azurecr.io/erp-scheduled-job:v2-4b-20260604-02`
