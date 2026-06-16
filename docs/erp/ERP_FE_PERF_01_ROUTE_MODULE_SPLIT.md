# ERP-FE-PERF-01 Route Module Split

Task: `ERP-FE-PERF-01`
Date: 2026-06-15
Status: safe route module extraction implemented

## Boundaries

This sprint further reduced the ERP frontend root bundle by moving a large in-file route renderer out of `App.jsx` and into a lazy route module.

No deployment, DNS, `erp.teemails.com` activation, backend workflow logic changes, database schema changes, backend API contracts, package changes, dependency remediation, new UI libraries, or unrelated ruff fixes were performed.

`erp_data_expansion_result.md` remained a protected untracked local file and was not modified, formatted, staged, or committed.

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

Both package diffs were empty. No package files were modified.

`AGENTS.md` was not present in this repository.

## Before-State Inventory

Large in-file route candidates were reviewed from `app/frontend/src/App.jsx`.

| Candidate | Route(s) | Purpose | Dependency shape | Decision |
| --- | --- | --- | --- | --- |
| `FinancialReportingPage` | `/reporting` | Financial close dashboard, statements, GL/AP/AR/inventory/fixed asset reports, report filters, report tables. | Receives report state and callbacks from `App.jsx`; rendering helpers are local and self-contained. | Extracted. |
| `FixedAssetsPage` | `/finance/fixed-assets` | Asset register, depreciation, transfers, disposals, lifecycle modals. | Deeply tied to shared account fields, modal helpers, workflow handlers, and cross-module state. | Deferred to `ERP-FE-PERF-02`. |
| `InventoryPage` | `/inventory` | Items, warehouses, stock balances, transactions, cycle counts, modal editors. | Large modal/editor graph and shared helper dependencies. | Deferred to `ERP-FE-PERF-02`. |
| `CashManagementPage` | `/finance/cash-management` | Bank accounts, cash ledger, cash position, statements, reconciliation readiness. | Some reconciliation pieces are already lazy; remaining page still shares table/modal helpers. | Deferred. |
| `ProcurementPage` | `/procurement` | Requisitions, purchase orders, receipts. | Moderate size but shares vendor/order/receipt workflow helpers. | Deferred. |
| `ErpAdministrationPage` and `AuditLogPage` | `/administration`, `/administration/audit-log` | Configuration, RBAC, analytics readiness, diagnostics, audit ledger. | Administration config constants and analytics helpers are shared with app state. | Deferred; lower bundle impact than reporting. |
| Simulator pages | `/dashboard`, `/customers`, `/vendors`, `/items`, `/simulator/*`, `/exports`, `/health` | Generated data simulator views. | Smaller renderers with lower immediate bundle-size impact. | Deferred. |

## Implementation

Files intentionally changed:

| File | Purpose |
| --- | --- |
| `app/frontend/src/App.jsx` | Added a lazy `FinancialReportingPage` route import and removed the in-file reporting renderer from the initial bundle. |
| `app/frontend/src/FinancialReportingPage.jsx` | New self-contained reporting route module with local presentation primitives and report table/filter renderers. |
| `docs/erp/ERP_FE_PERF_01_ROUTE_MODULE_SPLIT.md` | Sprint evidence, inventory, chunk metrics, and validation summary. |
| `docs/erp/ERP_FE_PERF_CHUNK_SIZE_REVIEW.md` | Added PERF-01 metrics and remaining warning analysis. |
| `docs/erp/ERP_FRONTEND_MODIFICATION_BASELINE.md` | Recorded PERF-01 completion. |
| `docs/erp/ERP_FRONTEND_MODIFICATION_BACKLOG.md` | Updated remaining performance backlog and recommended next step. |

Preserved:

- All route paths and navigation labels.
- All report props, state ownership, API fetch callbacks, and backend contracts.
- Preview-to-Commit workflow behavior and `X-Confirm-Generation: true` commit guards.
- FE-01 route polish and FE-02 mobile dense-table behavior.
- Production-disabled launch state.

## Chunk Metrics

Before `ERP-FE-PERF-01`:

```text
dist/assets/index-CWmTrF8l.js   825.19 kB | gzip: 161.24 kB
```

After `ERP-FE-PERF-01`:

```text
dist/assets/index-DdMgWewo.js                       718.69 kB | gzip: 148.03 kB
dist/assets/FinancialReportingPage-BD6ZCYl5.js      108.41 kB | gzip:  13.41 kB
```

Improvement:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Main JS chunk | 825.19 kB | 718.69 kB | -106.50 kB |
| Main JS gzip | 161.24 kB | 148.03 kB | -13.21 kB |

The Vite large chunk warning remains because `App.jsx` still owns large Inventory, Fixed Assets, Cash Management, Procurement, Administration, Audit, and simulator route renderers.

## Validation Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests, 1 known Starlette TestClient deprecation warning. |
| `npm --prefix app/frontend run build` | Passed under Vite 8.0.16. Main chunk reduced to 718.69 kB; warning remains. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed startup target check: `app.backend.main:app`. |
| Local Vite preview route smoke | Passed for every requested ERP and simulator route; each returned HTTP 200. |
| `git diff --check` | Passed. |
| `git diff --cached --check` | Pending before commit. |
| `npm --prefix app/frontend run check` | Not defined in `app/frontend/package.json`; no tooling invented. |
| `.\.venv\Scripts\python.exe -m ruff check .` | Not run for this frontend/docs-only sprint; known unrelated failures remain carried forward from `app/backend/monitor_publisher.py`, `scripts/historical_date_semantics.py`, and `tests/test_erp_site_integration_manifest.py`. |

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

## Remaining Performance Backlog

Recommended next sprint:

```text
ERP-FE-PERF-02 - Split Inventory and Fixed Assets route modules
```

Likely scope:

- Extract `InventoryPage` with item, warehouse, transaction, stock balance, and cycle count renderers.
- Extract `FixedAssetsPage` with asset, depreciation, transfer, disposal, and register renderers.
- Consider an Administration/Audit split after the two larger operational modules.
- Keep API state and workflow commit handlers in `App.jsx` unless a deeper state-management decision is approved.

Production deployment, DNS, TLS, SSO, durable production persistence, and `erp.teemails.com` activation remain outside this frontend performance track.

## ERP-QA-REMEDIATION-00 Reporting Follow-Up

The `/reporting` lazy route split from `ERP-FE-PERF-01` was retested after browser QA found a rendered `vendorCurrencies is not defined` exception. `ERP-QA-REMEDIATION-00` localized the report filter option lists inside `FinancialReportingPage.jsx` and removed stale prop shadowing.

Remediation result:

| Check | Result |
| --- | --- |
| Focused `/reporting` desktop/tablet/mobile QA | Passed; `Financial Reporting` heading rendered on all three viewports. |
| Full rendered QA rerun | Passed with 0 route failures and 0 console events. |
| Package/backend/deployment boundaries | Preserved; no package files, backend workflow logic, schema, DNS, or launch links changed. |

Remaining follow-up is limited to non-reporting workflow modal probe label/state reconciliation in `ERP-QA-REMEDIATION-01`.
