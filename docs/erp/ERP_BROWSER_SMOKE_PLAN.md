# ERP Browser And API Smoke Plan

Date: 2026-06-14

This smoke plan supports the ERP-16-01 internal release candidate. It pairs a lightweight automated API smoke suite with a manual browser route check. The goal is to verify that the platform shell, implemented ERP modules, reports, Administration surfaces, and simulator routes load without runtime errors after the full frontend build.

## Preconditions

- Run `.\.venv\Scripts\python.exe scripts\preflight_check.py`.
- Run `.\.venv\Scripts\python.exe -m pytest`.
- Run `npm --prefix app/frontend run build`.
- Start the application using the repository's standard local backend/frontend workflow.
- Use local ERP headers where needed for role-specific checks, such as `X-ERP-Role: Auditor`, `Controller`, `ERP Admin`, `AP Specialist`, `AR Specialist`, `Inventory Manager`, or `Fixed Asset Manager`.

## Automated API Smoke

`tests/test_erp_release_regression.py` verifies representative GET endpoints return `200` and do not append workflow audit events.

| API area | Representative endpoint coverage |
| --- | --- |
| Health | `/api/health` |
| ERP shell fallback | `/erp-dashboard` |
| GL reports | Trial Balance, GL Detail, Journal Register, Income Statement, Balance Sheet, Cash Flow |
| AP reports | AP Aging, Vendor Balances |
| AR reports | AR Aging, Customer Balances |
| Inventory reports | Inventory Valuation |
| Fixed Asset reports | Fixed Asset Register, Depreciation Forecast, Disposal Register |
| Cash reports | Cash Position, Bank Reconciliation Status |
| Planning reports | Budget vs Actual, Forecast vs Budget/Actual |
| Financial Close | Financial Close Dashboard |
| Administration | ERP Config, Audit Log |
| Analytics | Data Quality, Module Coverage |
| Configuration resolvers | Currency catalog, payment-term due date, tax calculation, reason-code source |
| Subledger Posting | Eligible Documents, Posting Runs |

## Manual Browser Routes

Open each route in the built application. Confirm that the page renders, navigation works, no obvious console/runtime error is shown, implemented tables or empty states display, and normal users do not see raw JSON dumps.

| Route | Expected smoke result |
| --- | --- |
| `/dashboard` | Existing simulator dashboard loads. |
| `/health` | Existing health view loads if routed through the frontend. |
| `/erp-dashboard` | ERP module cards and navigation affordances load. |
| `/finance/general-ledger` | General Ledger workflows and report links render. |
| `/finance/subledger-posting` | Subledger Posting Workbench renders. |
| `/finance/cash-management` | Cash Management and Bank Reconciliation surfaces render. |
| `/finance/accounts-payable` | AP workflows and reports render. |
| `/finance/accounts-receivable` | AR workflows and reports render. |
| `/finance/fixed-assets` | Fixed Asset workflows and reports render. |
| `/procurement` | Procurement workflows render. |
| `/inventory` | Inventory workflows and reports render. |
| `/reporting` | Financial Reporting page and report selectors render. |
| `/reporting/budget-management` | Budget Management page renders. |
| `/reporting/forecast-management` | Forecast Management page renders. |
| `/administration` | ERP Administration configuration, diagnostics, remediation, resolver, analytics links, and RBAC-related surfaces render. |
| `/administration/audit-log` | Audit Log table and filters render against `metadata/workflow_operations.json`. |

## Role Smoke

| Role | Smoke expectation |
| --- | --- |
| Auditor | Can read reports, audit log, analytics readiness, and resolver/reference views; mutating commit attempts return a clear unauthorized response. |
| Controller | Can perform GL/close/subledger controller actions where existing permissions allow. |
| ERP Admin | Can use Administration configuration and resolver surfaces. |
| AP Specialist | Can access AP workflow reads and permitted AP commits. |
| AR Specialist | Can access AR workflow reads and permitted AR commits. |
| Inventory Manager | Can access Inventory workflow reads and permitted Inventory commits. |
| Fixed Asset Manager | Can access Fixed Asset workflow reads and permitted Fixed Asset commits. |

## Known Browser/Build Warning

The frontend build may emit the existing Vite large chunk-size warning. This is documented as a non-blocking P3 release note in `docs/erp/ERP_RC_DEFECT_LOG.md`; it should not block the RC unless it becomes a hard build failure or route-level runtime issue.
