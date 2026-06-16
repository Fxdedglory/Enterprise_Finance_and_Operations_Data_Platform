# ERP-FE-PERF-00 Chunk Size Review

Task: `ERP-FE-PERF-00`
Date: 2026-06-15
Status: safe partial improvement implemented

## Scope

`ERP-FE-PERF-00` reviewed the ERP frontend bundle warning and implemented safe route/module-level code splitting for separate frontend modules already imported by `App.jsx`.

No deployment, DNS, `erp.teemails.com` activation, backend workflow logic changes, database schema changes, backend API contracts, package changes, dependency remediation, or new UI libraries were introduced.

The protected local file `erp_data_expansion_result.md` remained unmodified, unstaged, and uncommitted.

## Initial Source-Control State

Initial command:

```powershell
git status --short
```

Initial result:

```text
?? erp_data_expansion_result.md
```

Package state before changes:

```powershell
git diff -- app/frontend/package.json
git diff -- app/frontend/package-lock.json
```

Both package diffs were empty. No package files were modified by this sprint.

`AGENTS.md` was not present in this repository.

## Before Build Metrics

Command:

```powershell
npm --prefix app/frontend run build
```

Before result:

```text
dist/assets/index-DkLeyMCd.js   987.51 kB | gzip: 189.68 kB
```

Vite emitted the large chunk warning for the initial app bundle. The bundle was initial-route related because `App.jsx` statically imported several separate route/module files into the root application graph.

Static import contributors identified:

| Static module | Use |
| --- | --- |
| `ErpDashboardPage.jsx` | ERP dashboard route. |
| `SubledgerPostingWorkbenchPage.jsx` | Subledger Posting route. |
| `BudgetManagementPage.jsx` | Budget Management route. |
| `ForecastManagementPage.jsx` | Forecast Management route. |
| `AccountingConfigurationDiagnosticsSection.jsx` | ERP Administration diagnostics section. |
| `BankReconciliationWorkflow.jsx` | Cash Management bank statements, reconciliation tables, and modals. |

## Code-Splitting Approach

Implemented:

- Added `React.lazy` and `Suspense` to `App.jsx`.
- Added a small `lazyNamed` helper for existing named exports.
- Lazy-loaded the separate module files listed above.
- Added a lightweight route-module loading fallback using existing `StatusNotice` styling.
- Wrapped route content in a shared `Suspense` boundary.

Preserved:

- Existing route paths and navigation behavior.
- Existing workflow props, Preview-to-Commit contracts, RBAC behavior, audit behavior, and reporting behavior.
- FE-01 route metadata/status/modal polish.
- FE-02 mobile dense-table/card behavior.
- Production-disabled messaging and inactive `erp.teemails.com` state.

Not attempted:

- Moving large in-file route components out of `App.jsx`.
- Splitting simulator-heavy pages embedded inside `App.jsx`.
- Changing Vite config or package settings.
- Adding dependencies or tooling.

## After Build Metrics

Command:

```powershell
npm --prefix app/frontend run build
```

After result:

```text
dist/assets/index-CWmTrF8l.js                                      825.19 kB | gzip: 161.24 kB
dist/assets/ForecastManagementPage-BDVA9A0Q.js                      43.34 kB | gzip:   8.42 kB
dist/assets/BankReconciliationWorkflow-6M5_EdjN.js                  34.70 kB | gzip:   5.00 kB
dist/assets/AccountingConfigurationDiagnosticsSection-DWOfNggP.js   31.57 kB | gzip:   7.29 kB
dist/assets/BudgetManagementPage-CYMe4oPR.js                        30.63 kB | gzip:   6.84 kB
dist/assets/SubledgerPostingWorkbenchPage-_wHXb_vB.js               21.78 kB | gzip:   5.22 kB
dist/assets/ErpDashboardPage-DNpssjEy.js                             3.83 kB | gzip:   1.44 kB
dist/assets/link-kdPY-MpU.js                                         0.24 kB | gzip:   0.19 kB
```

Improvement:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Largest JS chunk | 987.51 kB | 825.19 kB | -162.32 kB |
| Largest JS gzip | 189.68 kB | 161.24 kB | -28.44 kB |

The Vite warning remains because the in-file `App.jsx` route implementation still contains many large ERP route components, workflows, tables, reports, and simulator views in the root bundle.

## Remaining Performance Backlog

Recommended follow-up:

```text
ERP-FE-PERF-01 - Split large in-file App.jsx route components into lazy route modules
```

Likely candidates:

- `GeneralLedgerPage`
- `CashManagementPage`
- `FinancialReportingPage`
- `AccountsPayablePage`
- `AccountsReceivablePage`
- `ProcurementPage`
- `InventoryPage`
- `FixedAssetsPage`
- `ErpAdministrationPage`
- Simulator dashboard/domain/export/health pages

This follow-up is broader because those components currently share state, handlers, constants, and helpers inside `App.jsx`.

## Validation Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `npm --prefix app/frontend run build` | Passed under Vite 8.0.16; large chunk warning remains with largest JS chunk at 825.19 kB. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed startup target check: `app.backend.main:app`. |
| `npm --prefix app/frontend run check` | Not defined; npm reported missing `check` script. |
| `.\.venv\Scripts\python.exe -m ruff check .` | Failed on known unrelated issues in `app/backend/monitor_publisher.py`, `scripts/historical_date_semantics.py`, and `tests/test_erp_site_integration_manifest.py`; not fixed here. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests passed, 1 known Starlette TestClient deprecation warning, 86.03s. |
| Local Vite preview route smoke | Passed for every requested ERP and simulator route; each returned HTTP 200. |
| `git diff --check` | Passed. |

Route smoke result:

```text
/ -> 200
/erp-dashboard -> 200
/finance/general-ledger -> 200
/finance/subledger-posting -> 200
/finance/cash-management -> 200
/finance/accounts-payable -> 200
/finance/accounts-receivable -> 200
/procurement -> 200
/inventory -> 200
/finance/fixed-assets -> 200
/reporting -> 200
/planning/budget-management -> 200
/planning/forecast-management -> 200
/administration -> 200
/administration/audit-log -> 200
/dashboard -> 200
/customers -> 200
/vendors -> 200
/items -> 200
/simulator/inventory -> 200
/production-orders -> 200
/finance -> 200
/simulator/procurement -> 200
/quality -> 200
/exports -> 200
/health -> 200
```

## ERP-FE-PERF-01 Update

Task: `ERP-FE-PERF-01`
Date: 2026-06-15
Status: safe route module extraction implemented

`ERP-FE-PERF-01` moved the large in-file `FinancialReportingPage` renderer out of `App.jsx` and into `app/frontend/src/FinancialReportingPage.jsx`, loaded with the existing `React.lazy` route module pattern.

Preserved:

- Route path `/reporting`.
- Report state and API fetch callbacks in `App.jsx`.
- Report tables, filters, close dashboard rendering, and navigation callbacks.
- Preview-to-Commit workflow behavior and backend contracts.
- Package files, deployment state, DNS state, and inactive `erp.teemails.com` launch state.

Before:

```text
dist/assets/index-CWmTrF8l.js   825.19 kB | gzip: 161.24 kB
```

After implementation build:

```text
dist/assets/index-DdMgWewo.js                       718.69 kB | gzip: 148.03 kB
dist/assets/FinancialReportingPage-BD6ZCYl5.js      108.41 kB | gzip:  13.41 kB
```

Improvement:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Largest JS chunk | 825.19 kB | 718.69 kB | -106.50 kB |
| Largest JS gzip | 161.24 kB | 148.03 kB | -13.21 kB |

The Vite large chunk warning remains. Remaining root-bundle contributors include `FixedAssetsPage`, `InventoryPage`, `CashManagementPage`, `ProcurementPage`, `ErpAdministrationPage`, `AuditLogPage`, and simulator route renderers still embedded in `App.jsx`.

Recommended follow-up:

```text
ERP-FE-PERF-02 - Split Inventory and Fixed Assets route modules
```

## ERP-FE-PERF-02 Update

Task: `ERP-FE-PERF-02`
Date: 2026-06-15
Status: safe route module extraction implemented

`ERP-FE-PERF-02` moved the large in-file `InventoryPage` and `FixedAssetsPage` renderers out of `App.jsx` and into lazy modules:

- `app/frontend/src/InventoryPage.jsx`
- `app/frontend/src/FixedAssetsPage.jsx`

Preserved:

- Route paths `/inventory`, `/finance/fixed-assets`, and `/simulator/inventory`.
- State and workflow callback ownership in `App.jsx`.
- Inventory and fixed-asset tables, modals, Preview-to-Commit flows, status badges, and mobile table behavior.
- Backend contracts, package files, deployment state, DNS state, and inactive `erp.teemails.com` launch state.

Before:

```text
dist/assets/index-DdMgWewo.js   718.69 kB | gzip: 148.03 kB
```

After implementation build:

```text
dist/assets/index-B0SJvz2l.js              611.23 kB | gzip: 132.95 kB
dist/assets/InventoryPage-HlFqFiGR.js       52.20 kB | gzip:   8.28 kB
dist/assets/FixedAssetsPage-CRCBYark.js     57.21 kB | gzip:   8.46 kB
```

Improvement:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Largest JS chunk | 718.69 kB | 611.23 kB | -107.46 kB |
| Largest JS gzip | 148.03 kB | 132.95 kB | -15.08 kB |

The Vite large chunk warning remains. Remaining root-bundle contributors include `CashManagementPage`, `ProcurementPage`, `ErpAdministrationPage`, `AuditLogPage`, AP/AR/GL route renderers, and simulator route renderers still embedded in `App.jsx`.

Recommended follow-up:

```text
ERP-FE-PERF-03 - Split Cash Management and Procurement route modules
```

## ERP-FE-PERF-03 Update

Task: `ERP-FE-PERF-03`
Date: 2026-06-15
Status: safe route module extraction implemented

`ERP-FE-PERF-03` moved the large in-file `CashManagementPage` and `ProcurementPage` renderers out of `App.jsx` and into lazy modules:

- `app/frontend/src/CashManagementPage.jsx`
- `app/frontend/src/ProcurementPage.jsx`

Preserved:

- Route paths `/finance/cash-management`, `/procurement`, and `/simulator/procurement`.
- State and workflow callback ownership in `App.jsx`.
- Cash management and procurement tables, modals, Preview-to-Commit flows, status badges, and mobile table behavior.
- Existing `BankReconciliationWorkflow.jsx` lazy split for cash-management nested components.
- Backend contracts, package files, deployment state, DNS state, and inactive `erp.teemails.com` launch state.

Before:

```text
dist/assets/index-B0SJvz2l.js   611.23 kB | gzip: 132.95 kB
```

After implementation build:

```text
dist/assets/index-DhzFpNu5.js              545.63 kB | gzip: 123.75 kB
dist/assets/CashManagementPage-CH73U6Z-.js  25.84 kB | gzip:   5.49 kB
dist/assets/ProcurementPage-CO9uw2Nr.js     43.43 kB | gzip:   7.37 kB
```

Improvement:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Largest JS chunk | 611.23 kB | 545.63 kB | -65.60 kB |
| Largest JS gzip | 132.95 kB | 123.75 kB | -9.20 kB |

The Vite large chunk warning remains. Remaining root-bundle contributors include AP, AR, General Ledger, Administration/Audit, and simulator route renderers still embedded in `App.jsx`.

Recommended follow-up:

```text
ERP-FE-PERF-04 - Split AP, AR, General Ledger, and Administration/Audit route modules
```

## ERP-FE-PERF-04 Update

Task: `ERP-FE-PERF-04`
Date: 2026-06-15
Status: safe route module extraction implemented

`ERP-FE-PERF-04` moved the in-file AP, AR, General Ledger, Administration, and Audit Log route renderers out of `App.jsx` and into lazy modules:

- `app/frontend/src/GeneralLedgerPage.jsx`
- `app/frontend/src/AccountsPayablePage.jsx`
- `app/frontend/src/AccountsReceivablePage.jsx`
- `app/frontend/src/AdministrationPage.jsx`
- `app/frontend/src/AuditLogPage.jsx`

Preserved:

- Route paths `/finance/general-ledger`, `/finance/accounts-payable`, `/finance/accounts-receivable`, `/administration`, and `/administration/audit-log`.
- State and workflow callback ownership in `App.jsx`.
- GL, AP, AR, admin configuration, RBAC, analytics readiness, and audit log rendering behavior.
- Preview-to-Commit flows, status badges, modal behavior, and mobile table behavior.
- Backend contracts, package files, deployment state, DNS state, and inactive `erp.teemails.com` launch state.

Before:

```text
dist/assets/index-DhzFpNu5.js   545.63 kB | gzip: 123.75 kB
```

After implementation build:

```text
dist/assets/index-CMZKfj5I.js                         388.70 kB | gzip: 102.19 kB
dist/assets/AuditLogPage-BZKoj_iw.js                    7.11 kB | gzip:   1.83 kB
dist/assets/AdministrationPage-CGykOZUM.js              30.20 kB | gzip:   7.59 kB
dist/assets/GeneralLedgerPage-BeTgcXeA.js               32.21 kB | gzip:   5.97 kB
dist/assets/AccountsPayablePage-BDTGPj9W.js             47.92 kB | gzip:   8.61 kB
dist/assets/AccountsReceivablePage-C4ka__yj.js          51.24 kB | gzip:   8.53 kB
```

Improvement:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Largest JS chunk | 545.63 kB | 388.70 kB | -156.93 kB |
| Largest JS gzip | 123.75 kB | 102.19 kB | -21.56 kB |

The Vite large chunk warning is eliminated. Remaining performance follow-up should focus on monitoring future bundle growth and splitting simulator routes only if the warning returns.

## ERP-FRONTEND-QA-00 Lazy Route Evidence Update

The `ERP-FRONTEND-QA-00` browser/CDP pass confirmed that the build still emits lazy chunks and the Vite large chunk warning remains eliminated:

```text
dist/assets/index-CMZKfj5I.js                                      388.70 kB | gzip: 102.19 kB
dist/assets/CashManagementPage-CmVU7mPj.js                          26.17 kB | gzip:   5.61 kB
dist/assets/AuditLogPage-BZKoj_iw.js                                 7.11 kB | gzip:   1.83 kB
dist/assets/FinancialReportingPage-D0wJk8-8.js                     108.50 kB | gzip:  13.46 kB
```

However, rendered browser QA found lazy-route runtime failures that HTTP route smoke did not catch:

| Route | Lazy module result | Runtime evidence |
| --- | --- | --- |
| `/finance/cash-management` | Blank page across all viewports. | `vendorCurrencies is not defined` in `CashManagementPage.jsx`. |
| `/reporting` | Blank page across all viewports. | `vendorCurrencies is not defined` in `FinancialReportingPage.jsx`. |
| `/administration/audit-log` | Blank page across all viewports. | `CheckCircle2 is not defined` in `AuditLogPage.jsx`. |

Performance acceptance should remain paused at "build warning eliminated, rendered lazy-route remediation required" until these exceptions are fixed and screenshot QA is rerun.
