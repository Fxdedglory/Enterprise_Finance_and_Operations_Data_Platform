# ERP Site Integration Handoff

Task: `ERP-MANIFEST-00`

Status: site integration manifest ready for teemails app launcher ingestion.

## Platform Summary

The ERP Finance and Operations Platform is a FastAPI plus Vite/React internal operations console for an enterprise ERP simulator. It supports finance, procurement, inventory, fixed assets, cash, planning, reporting, administration, audit, analytics readiness, and synthetic NetSuite/SAP HANA-style simulator operations.

Recommended launcher URL:

```text
https://erp.teemails.com
```

The URL is a recommendation only. No DNS record, deployment, TLS binding, proxy route, iframe, or live launch action is created by ERP-MANIFEST-00.

## Completed Capability Summary

ERP RC1 evidence documents the completed ERP-00 through ERP-16 implementation line:

| Area | Capability summary |
| --- | --- |
| General Ledger | Chart of Accounts, Fiscal Periods, Journal Entries, Trial Balance, GL Detail, Journal Register, Financial Statements, Financial Close Dashboard, and Subledger Posting Workbench. |
| Procurement and AP | Vendors, Purchase Requisitions, Purchase Orders, Receiving, AP Invoices, AP Payment Runs, AP Aging, and Vendor Balances. |
| Inventory | Items, Warehouses, Inventory Transactions, Stock Balances, Cycle Counts, and Inventory Valuation. |
| Accounts Receivable | Customers, AR Invoices, Cash Receipts, AR Aging, and Customer Balances. |
| Fixed Assets | Asset Register, Acquisitions, Depreciation, Transfers, Disposals, and Fixed Asset reports. |
| Cash | Bank Accounts, Cash Ledger, Cash Position, Bank Statements, Bank Reconciliation, and Bank Reconciliation Status. |
| Planning | Budget Versions, Budget Lines, Budget vs Actual, Forecast Versions, Forecast Lines, Forecast Assumptions, and Forecast vs Budget/Actual. |
| Administration | ERP Config, RBAC Matrix, Audit Log, Analytics Readiness, Accounting Configuration Diagnostics, Accounting Configuration Remediation, and Configuration Resolvers. |
| Simulator | Source-system simulator API, generation, validation, export, monitoring, and admin UI routes remain in scope. |

## Manifest

Created manifest:

```text
docs/erp/erp-site-integration-manifest.json
```

Key manifest fields:

| Field | Value |
| --- | --- |
| `app_name` | `ERP Finance and Operations Platform` |
| `app_slug` | `erp` |
| `recommended_url` | `https://erp.teemails.com` |
| `local_frontend_url` | `http://127.0.0.1:5173` |
| `local_backend_url` | `http://127.0.0.1:8000` |
| `health_endpoint` | `/api/health` |
| `monitoring_health_endpoint` | `/api/monitoring/health` |
| `deployment_status` | `local_build_run_ready_azure_app_service_quota_blocked` |
| `site_wide_integration_status` | `manifest_ready` |
| `recommended_launcher_status` | `Manifest ready` |
| `launch_action_state` | `disabled_until_hosting_dns_approved` |
| `release_baseline_commit` | `a35c7fb docs(erp): capture manual browser qa results` |

## Route Inventory

Frontend is a Vite/React SPA served from the FastAPI app when `SIMULATOR_SERVE_FRONTEND=true`. The current route map comes from `app/frontend/src/App.jsx`.

Primary ERP routes:

| Route | Section |
| --- | --- |
| `/erp-dashboard` | ERP Dashboard |
| `/finance/general-ledger` | General Ledger |
| `/finance/subledger-posting` | Subledger Posting |
| `/finance/cash-management` | Cash Management |
| `/finance/accounts-payable` | Accounts Payable |
| `/finance/accounts-receivable` | Accounts Receivable |
| `/procurement` | Procurement |
| `/inventory` | Inventory |
| `/finance/fixed-assets` | Fixed Assets |
| `/reporting` | Financial Reporting |
| `/planning/budget-management` | Budget Management |
| `/planning/forecast-management` | Forecast Management |
| `/administration` | ERP Administration |
| `/administration/audit-log` | Audit Log |

Simulator/admin routes retained in the ERP surface:

| Route | Section |
| --- | --- |
| `/dashboard` | Simulator Dashboard |
| `/customers` | Customers |
| `/vendors` | Vendors |
| `/items` | Items |
| `/simulator/inventory` | Simulator Inventory |
| `/production-orders` | Production Orders |
| `/finance` | Simulator Finance |
| `/simulator/procurement` | Simulator Procurement |
| `/quality` | Quality |
| `/exports` | Exports |
| `/health` | Simulator Health |

Compatibility note:

- The frontend detects `/ERP` and `/ERP/*` as a compatibility base path.
- The recommended teemails integration remains the subdomain `erp.teemails.com`.
- Do not use `/ERP` path routing for live launch until path-routing, cookies, CORS, asset fallback, and API routing are explicitly approved.

## API Inventory

The backend is a single FastAPI app in `app/backend/main.py`. `ERP-MANIFEST-00` observed 371 FastAPI route decorators.

Core simulator/API namespaces:

| Namespace | Purpose |
| --- | --- |
| `/api/health` | Primary app health endpoint. |
| `/api/monitoring/health` | Monitoring health and storage status. |
| `/api/simulator/*` | Simulator status, config, and health. |
| `/api/dashboard/*` | ERP dashboard summary. |
| `/api/generation/*` | Seed, incremental, validation, and continuous generation controls. |
| `/api/validation/*` | Validation results. |
| `/api/netsuite/*` | NetSuite-like source browsing. |
| `/api/sap/*` | SAP HANA-like source browsing. |
| `/api/exports/*` | Source export batches and files. |
| `/api/monitoring/*` | Freshness, validation, export manifests, security/user-access placeholders, schema drift, data quality, and run history. |
| `/api/operations/*` | Operator smoke actions such as ADLS upload confirmation. |
| `/api/samples/*` | Sample source table rows. |

ERP domain namespaces:

| Namespace | Purpose |
| --- | --- |
| `/api/erp/gl/*` | General Ledger, fiscal periods, journals, and subledger posting. |
| `/api/erp/reports/*` | Trial balance, GL detail, financial statements, AP/AR aging, inventory valuation, fixed asset, cash, budget, and forecast reports. |
| `/api/erp/admin/*` | ERP configuration, RBAC matrix, audit log, accounting diagnostics, remediation, and configuration resolvers. |
| `/api/erp/analytics/*` | Analytics readiness, taxonomy, workflow events, data quality, lineage, and coverage. |
| `/api/erp/financial-close/*` | Financial close dashboard, readiness, soft close, and final close. |
| `/api/erp/fa/*` | Fixed asset register, depreciation, transfers, and disposals. |
| `/api/erp/ap/*` | Vendors, AP invoices, and payment runs. |
| `/api/erp/ar/*` | Customers, AR invoices, and cash receipts. |
| `/api/erp/cash/*` | Bank accounts, cash ledger, statements, and reconciliation. |
| `/api/erp/budget/*` | Budget versions and budget lines. |
| `/api/erp/forecast/*` | Forecast versions, lines, and assumptions. |
| `/api/erp/procurement/*` | Purchase requisitions, purchase orders, and receiving. |
| `/api/erp/inventory/*` | Items, warehouses, stock balances, transactions, and cycle counts. |

## Deployment Readiness Summary

Evidence from `docs/erp/ERP_DEPLOYMENT_READINESS.md` and `docs/azure/deployment_result.md`:

- Local build/run path is ready.
- Single Azure App Service-style hosting is documented.
- FastAPI can serve built Vite assets from `app/frontend/dist`.
- Startup command is `python scripts/start_app_service.py`.
- Same-origin App Service mode should leave `VITE_API_BASE_URL` empty.
- Default local persistence is CSV/JSON.
- PostgreSQL is the documented durable persistence path when `SIMULATOR_STORAGE_BACKEND=postgresql` and `SIMULATOR_DATABASE_URL` are configured.
- Azure deployment is currently blocked by App Service Total VMs quota 0.
- No App Service, PostgreSQL server, Storage Account, or Application Insights resource exists from this repo deployment attempt.
- Manual browser DOM QA remains pending.

Deployment status for teemails launcher:

```text
local_build_run_ready_azure_app_service_quota_blocked
```

## Local Validation Commands

Run from repository root:

```powershell
.\.venv\Scripts\python.exe scripts\preflight_check.py
.\.venv\Scripts\python.exe -m pytest
npm --prefix app/frontend run build
git diff --check
git diff --cached --check
```

Ruff is required for Python changes. ERP-MANIFEST-00 is documentation/manifest plus a lightweight JSON guard test.

## Production Environment Needs

Required App Service settings for production-style single-host mode:

```text
SIMULATOR_ENV=azure
SIMULATOR_APP_VERSION=0.1.0
SIMULATOR_BUILD_SHA=<deployment commit or build id>
SIMULATOR_STORAGE_BACKEND=postgresql
SIMULATOR_DATABASE_URL=<PostgreSQL connection string>
SIMULATOR_DATA_ROOT=/home/site/wwwroot/data/synthetic
SIMULATOR_EXPORT_ROOT=/home/site/wwwroot/data/synthetic/exports
SIMULATOR_DEFAULT_SEED=42
SIMULATOR_CONTINUOUS_INTERVAL_SECONDS=60
SIMULATOR_MIN_CONTINUOUS_INTERVAL_SECONDS=30
SIMULATOR_MAX_CONTINUOUS_CYCLES=96
SIMULATOR_ALLOW_INFINITE_CONTINUOUS=false
SIMULATOR_SERVE_FRONTEND=true
SIMULATOR_FRONTEND_DIST=app/frontend/dist
SIMULATOR_CORS_ORIGINS=https://erp.teemails.com
VITE_API_BASE_URL=
```

Secrets and sensitive settings must live in App Service settings, GitHub secrets, or Key Vault:

- `SIMULATOR_DATABASE_URL` when PostgreSQL is enabled.
- `APPINSIGHTS_CONNECTION_STRING` if Application Insights is enabled.
- `AZURE_STORAGE_CONNECTION_STRING` if Azure Storage export integration is enabled.

Optional ADLS/export settings are documented in `.env.example`.

## DNS And Domain Recommendation

Recommended public URL:

```text
https://erp.teemails.com
```

Recommended approach:

- Use the subdomain model for first launch.
- Keep `/apps/erp` in teemails.com as the informational launcher/detail page.
- Do not activate the production launch link until hosting, DNS, TLS, health checks, and Product/Security/Ops signoff are complete.
- Do not path-route ERP through `teemails.com/erp` until SPA fallback, asset routing, API routing, CORS, cookie/session behavior, and future SSO behavior are explicitly tested and approved.

## teemails Launcher Card Copy

Suggested card:

| Field | Copy |
| --- | --- |
| Title | ERP Finance and Operations Platform |
| Status | Manifest ready |
| Summary | Finance, procurement, inventory, fixed assets, cash, planning, reporting, administration, audit, and simulator operations are available for internal ERP RC1 handoff. |
| Recommended URL | `https://erp.teemails.com` |
| CTA state | Launch pending |
| Disabled reason | Hosting, DNS, TLS, health checks, and Product/Security/Ops signoff are not approved. |

## Known Blockers

| Blocker | Status |
| --- | --- |
| Azure App Service Total VMs quota is 0 in checked subscriptions | Open deployment blocker. |
| `erp.teemails.com` hosting/DNS/TLS is not provisioned | Open integration blocker. |
| Product/Security/Ops signoff is not complete | Open launch blocker. |
| Manual browser DOM QA remains pending | Open evidence blocker for full manual UI acceptance. |
| No live launcher link is approved | Keep launch action disabled. |

Known non-blocking warnings:

- Vite large chunk-size warning during frontend build.
- Starlette TestClient deprecation warning during pytest.

## Site-Wide Next Steps

Recommended sequence:

1. `SITE-WIDE-03B`: ingest `docs/erp/erp-site-integration-manifest.json` into `E:\teemails_website`.
2. Keep ERP launcher card as `Manifest ready` with launch action disabled.
3. ERP deployment provisioning: unblock Azure App Service quota or provide an approved hosting target/resource group.
4. Bind `erp.teemails.com` only after hosting, DNS, TLS, health checks, and owner approvals are complete.
5. `SITE-WIDE-PROD-00`: production readiness review across dependency security, Product/Security/Ops exceptions, launcher state, and cross-app signoff.

## Source-Control Protection

ERP-MANIFEST-00 preserves the pre-existing untracked protected file:

```text
erp_data_expansion_result.md
```

It must remain unmodified, unstaged, and uncommitted.
