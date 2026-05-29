# Azure Deployment Plan

Status: Deployment packaging complete - no provisioning performed

## Scope

Prepare the ERP simulator for a future Azure App Service deployment without provisioning Azure resources and without adding Docker, uv, Kubernetes, Snowflake, dbt, Power BI, or SharePoint implementation.

## Current Application

- Backend: FastAPI app under `app/backend`.
- Frontend: React/Vite admin UI under `app/frontend`; production build can be served by FastAPI from `app/frontend/dist`.
- Current persistence: file-based CSV/JSON under `data/synthetic`, ignored by Git.
- Generated exports: `data/synthetic/exports`, ignored by Git.

## Target Azure Shape

- Single Azure App Service for backend/API and built frontend assets.
- Azure Database for PostgreSQL for durable simulator source persistence.
- Azure Storage Account for future export artifacts.
- Application Insights for monitoring.

## No-Provisioning Guardrail

This pass does not create, update, or delete Azure resources. It only prepares configuration, docs, tests, and code seams needed for a future deployment.

## Planned Readiness Work

1. Completed: centralized backend settings and documented environment variables.
2. Completed: added storage abstraction scaffolding for current CSV/JSON storage and future database-backed persistence.
3. Completed: ensured CORS and frontend API base URL are environment driven.
4. Completed: documented local and Azure startup/build commands.
5. Completed: kept GitHub Actions simple and non-destructive.
6. Completed: added endpoint tests for health, dashboard, validation, exports, config, and samples.
7. Completed: verified generated data and build artifacts remain ignored.
8. Completed: documented continuous local generation as an operator-owned process, not an Azure scheduler.
9. Completed: added optional PostgreSQL source persistence path without provisioning Azure resources.
10. Completed: packaged a single-App-Service deployment path with static frontend serving.
11. Completed: documented Azure CLI no-duplicate-resource checks without executing provisioning.
12. Completed: added production readiness smoke tests and startup helper.
13. Completed: added final Azure deployment execution checklist at `docs/azure/final_azure_deployment_execution_plan.md`.
14. Current: first Azure execution attempt is blocked by App Service total VM quota 0; see `docs/azure/deployment_result.md`.

## Deployment Approval

Future resource provisioning requires an explicit deployment ACK and Azure context confirmation before any `az`, `azd`, Terraform, Bicep, or portal-driven resource creation.
