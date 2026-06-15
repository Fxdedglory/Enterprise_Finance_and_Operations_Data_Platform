# ERP Browser Smoke Results

Date: 2026-06-14

Task: ERP-16-02 Execute Browser Smoke QA and RC Defect Remediation

## Summary

Browser automation tooling was not present in the repository. The frontend package does not include Playwright, Cypress, Puppeteer, Selenium, Vitest, or a DOM testing dependency, and ERP-16-02 did not add a new dependency.

The strongest available fallback was executed:

- Built the frontend with `npm --prefix app/frontend run build`.
- Started the FastAPI application locally with Uvicorn and served `app/frontend/dist`.
- Verified SPA route fallbacks over HTTP.
- Verified built JS/CSS assets over HTTP.
- Verified representative ERP API GET endpoints over HTTP.
- Verified representative RBAC allow/deny behavior over HTTP.

Result: Pass for local HTTP route fallback, asset, API, and RBAC smoke. No P0/P1/P2 defects were found. No code remediation was required.

## Tooling And Evidence

| Item | Result |
| --- | --- |
| Browser automation dependency present | No |
| New browser dependency added | No |
| Local frontend build | Pass |
| Local FastAPI/Uvicorn smoke server | Pass |
| SPA route fallback probe | 16 routes, 0 failures |
| Built asset probe | 2 assets, 0 failures |
| API smoke probe | 32 endpoints, 0 failures |
| RBAC smoke probe | 3 checks, 0 failures |
| Screenshots captured | No |
| Screenshot reason | No browser automation tooling exists, and binary screenshot artifacts are not an established committed repository artifact. |
| Local smoke command evidence | Uvicorn on ephemeral localhost port; final clean run reported `routes=16 route_failures=0 assets=2 asset_failures=0 apis=32 api_failures=0 rbac_checks=3 rbac_failures=0`. |

## Route Smoke Results

These checks verified that each route returned the built SPA shell, included a module script, did not return raw JSON, and could fetch the built frontend assets.

| UI area | Route tested | Status | Notes | Defect ID | Screenshot path |
| --- | --- | --- | --- | --- | --- |
| ERP Dashboard | `/erp-dashboard` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| General Ledger | `/finance/general-ledger` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| Accounts Payable | `/finance/accounts-payable` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| Accounts Receivable | `/finance/accounts-receivable` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| Procurement | `/procurement` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| Inventory | `/inventory` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| Fixed Assets | `/finance/fixed-assets` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| Cash Management | `/finance/cash-management` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| Budget Management | `/planning/budget-management` | Pass | SPA shell and assets loaded over local HTTP. Smoke plan route corrected to match actual navigation. | None | Not captured |
| Forecast Management | `/planning/forecast-management` | Pass | SPA shell and assets loaded over local HTTP. Smoke plan route corrected to match actual navigation. | None | Not captured |
| Financial Reporting | `/reporting` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| ERP Administration | `/administration` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| Audit Log | `/administration/audit-log` | Pass | SPA shell and assets loaded over local HTTP. | None | Not captured |
| Analytics Readiness | `/administration` | Pass | Hosted inside ERP Administration; route shell and analytics APIs passed. | None | Not captured |
| Accounting Configuration Diagnostics | `/administration` | Pass | Hosted inside ERP Administration; route shell and diagnostics API passed. | None | Not captured |
| Accounting Configuration Remediation | `/administration` | Pass | Hosted inside ERP Administration; route shell and remediation API passed. | None | Not captured |
| Subledger Posting Workbench | `/finance/subledger-posting` | Pass | SPA shell and assets loaded over local HTTP; Subledger Posting APIs passed. | None | Not captured |
| Financial Close Dashboard | `/reporting` | Pass | Hosted inside Financial Reporting; route shell and dashboard API passed. | None | Not captured |

Additional simulator routes verified:

| Route tested | Status | Notes |
| --- | --- | --- |
| `/dashboard` | Pass | Existing simulator dashboard route fallback loaded. |
| `/health` | Pass | Existing simulator health route fallback loaded. |

## API Smoke Results

| Area | Endpoint coverage | Role | Status |
| --- | --- | --- | --- |
| Health | `/api/health` | None | Pass |
| GL reports | Trial Balance, GL Detail, Journal Register, Income Statement, Balance Sheet, Cash Flow | Auditor | Pass |
| AP reports | AP Aging, Vendor Balances | Auditor | Pass |
| AR reports | AR Aging, Customer Balances | Auditor | Pass |
| Inventory reports | Inventory Valuation | Auditor | Pass |
| Fixed Asset reports | Fixed Asset Register, Depreciation Forecast, Fixed Asset Disposals | Auditor | Pass |
| Cash reports | Cash Position, Bank Reconciliation Status | Auditor | Pass |
| Budget/Forecast reports | Budget vs Actual, Forecast vs Budget/Actual | Auditor | Pass |
| Financial Close dashboard | `/api/erp/financial-close/dashboard` | Controller | Pass |
| ERP Admin config | `/api/erp/admin/config` | ERP Admin | Pass |
| Audit Log | `/api/erp/admin/audit-log` | Auditor | Pass |
| Analytics readiness | Data Quality, Module Coverage | Auditor | Pass |
| Accounting Configuration | Diagnostics, Remediation Runs | ERP Admin | Pass |
| Configuration resolvers | Currencies, payment-term due date, tax calculation, reason-code source | ERP Admin | Pass |
| Subledger Posting | Eligible Documents, Posting Runs | Controller | Pass |

## RBAC Smoke Results

| Check | Expected | Status |
| --- | --- | --- |
| Auditor can read reports, audit log, and analytics readiness APIs | HTTP 200 | Pass |
| Auditor cannot commit AP Vendor mutating workflow | HTTP 403 | Pass |
| Controller can read Financial Close dashboard | HTTP 200 | Pass |
| Unauthorized role cannot read Audit Log | HTTP 403 | Pass |

## UI Criteria Status

The local HTTP fallback verifies route and API stability but cannot replace a real browser DOM interaction pass.

| Smoke criterion | Status | Evidence or limitation |
| --- | --- | --- |
| Route loads without crash | Pass | All primary SPA route fallbacks returned HTTP 200 and built app shell. |
| Navigation link works | Not Automated | Route map was verified in source and route fallbacks passed, but no browser click automation exists. |
| Tables/cards render | Not Automated | Requires browser DOM rendering check. |
| Empty states render cleanly | Not Automated | Requires browser DOM rendering check. |
| Create/edit/action modal opens where applicable | Not Automated | Requires browser interaction tooling. |
| Preview state renders where applicable | Not Automated | Requires browser interaction tooling. |
| Validation errors display cleanly | Not Automated | Requires browser interaction tooling. |
| No raw JSON appears to normal users | Pass for route fallback; Not Automated for every interactive state | Primary UI routes returned HTML shell, not JSON. Interactive error states require browser DOM review. |
| No obvious layout-breaking overflow | Not Automated | Requires browser viewport rendering check. |
| No console/build-breaking frontend import errors | Pass for build/import; Not Automated for runtime console | Vite build passed and built assets loaded. Browser console inspection requires browser tooling. |

## Defects And Warnings

| Severity | Count | Notes |
| --- | ---: | --- |
| P0 | 0 | No release blockers found. |
| P1 | 0 | No critical release blockers found. |
| P2 | 0 | No major defects found. |
| P3 | 2 | Existing Vite chunk-size warning and Starlette TestClient deprecation warning remain documented in `ERP_RC_DEFECT_LOG.md`. |

Documentation correction made:

- `docs/erp/ERP_BROWSER_SMOKE_PLAN.md` now uses `/planning/budget-management` and `/planning/forecast-management`, matching the actual frontend route map.

## Manual Browser Checks Still Required

Before external release sign-off, run a real browser pass or add an approved browser automation dependency in a future sprint to verify:

- Sidebar click navigation.
- Card/table/empty-state rendering.
- Modal open/close interactions.
- Preview and validation states.
- Runtime browser console output.
- Responsive layout and overflow behavior.
- Optional screenshots under `metadata/browser_smoke/erp/current/` if the repository adopts a screenshot evidence policy.
