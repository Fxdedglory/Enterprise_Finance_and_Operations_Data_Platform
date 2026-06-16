# ERP-FE-PERF-03 Cash Management and Procurement Split

Task: `ERP-FE-PERF-03`
Date: 2026-06-15
Status: safe route module extraction implemented

## Boundaries

This sprint further reduced the ERP frontend root bundle by moving the Cash Management and Procurement route renderers out of `App.jsx` and into lazy route modules.

No deployment, DNS, `erp.teemails.com` activation, backend workflow logic changes, database schema changes, backend API contracts, package changes, dependency remediation, new UI libraries, screenshot tooling, or unrelated ruff fixes were performed.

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

## Extraction Inventory

| Candidate | Route path | State used | Helpers used | Callbacks / API behavior | Extraction decision |
| --- | --- | --- | --- | --- | --- |
| `CashManagementPage` | `/finance/cash-management` | Bank accounts, cash ledger entries, bank statements, bank reconciliations, cash position report, reconciliation status report, modal forms, previews, errors, loading/busy flags, chart accounts, fiscal periods. | Local copies of `formatNumber`, `formatMoney`, `StatusBadge`, `ValidationErrors`, `Panel`, `Metric`, `ReadinessCards`; route-local tables; local `React.lazy` references to `BankReconciliationWorkflow.jsx` components. | Uses callbacks supplied by `App.jsx` for refresh, create/edit/action, preview, commit, reconciliation matching, report filters, and navigation to Financial Reporting. No API call shape changed. | Extracted to `app/frontend/src/CashManagementPage.jsx`; risk medium-low because state/callback ownership stayed in `App.jsx` and existing bank workflow split was preserved. |
| `ProcurementPage` | `/procurement` | Purchase requisitions, purchase orders, receipts, vendors, chart accounts, modal forms, previews, errors, loading/busy flags. | Local copies of display primitives plus procurement-only option lists and UI calculation helpers for requisition totals, PO totals, and receipt remaining quantities; route-local tables and modals. | Uses callbacks supplied by `App.jsx` for refresh, create/edit/status/action, PO-from-requisition, receiving, preview, commit, line edits, and void receipt. No API call shape changed. | Extracted to `app/frontend/src/ProcurementPage.jsx`; risk medium-low because request body/workflow path behavior remained encapsulated by `App.jsx` callbacks. |
| Procurement simulator page | `/simulator/procurement` | Generated source sample rows from the simulator `DomainPage`. | Generic simulator `DomainPage`, `DataTable`, and source sample helpers in `App.jsx`. | Uses existing simulator sample loading from `App.jsx`. | Deferred; it is separate from transactional Procurement and not tightly coupled to the extracted route. |

## Implementation

Files intentionally changed:

| File | Purpose |
| --- | --- |
| `app/frontend/src/App.jsx` | Added lazy `CashManagementPage` and `ProcurementPage` route loading; removed the in-file route renderers and procurement modals from the initial bundle. |
| `app/frontend/src/CashManagementPage.jsx` | New route module for bank accounts, cash ledger, cash position, statements, reconciliations, and nested bank workflow lazy components. |
| `app/frontend/src/ProcurementPage.jsx` | New route module for purchase requisitions, purchase orders, receiving, and related modals. |
| `docs/erp/ERP_FE_PERF_03_CASH_PROCUREMENT_SPLIT.md` | Sprint evidence, extraction inventory, chunk metrics, validation matrix, and follow-up plan. |
| `docs/erp/ERP_FE_PERF_CHUNK_SIZE_REVIEW.md` | Added PERF-03 metrics and remaining warning analysis. |
| `docs/erp/ERP_FRONTEND_MODIFICATION_BASELINE.md` | Recorded PERF-03 completion. |
| `docs/erp/ERP_FRONTEND_MODIFICATION_BACKLOG.md` | Updated remaining performance backlog. |

Preserved:

- Route paths `/finance/cash-management`, `/procurement`, and `/simulator/procurement`.
- All state ownership, API fetch callbacks, workflow callbacks, and backend contracts in `App.jsx`.
- Preview-to-Commit workflow behavior and confirmed commit headers.
- Existing `BankReconciliationWorkflow.jsx` lazy split.
- FE-01 route polish and FE-02 mobile dense-table behavior.
- Production-disabled launch state.

## Chunk Metrics

Before `ERP-FE-PERF-03`:

```text
dist/assets/index-B0SJvz2l.js   611.23 kB | gzip: 132.95 kB
```

After `ERP-FE-PERF-03` implementation build:

```text
dist/assets/index-DhzFpNu5.js             545.63 kB | gzip: 123.75 kB
dist/assets/CashManagementPage-CH73U6Z-.js 25.84 kB | gzip:   5.49 kB
dist/assets/ProcurementPage-CO9uw2Nr.js    43.43 kB | gzip:   7.37 kB
```

Improvement:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Main JS chunk | 611.23 kB | 545.63 kB | -65.60 kB |
| Main JS gzip | 132.95 kB | 123.75 kB | -9.20 kB |

The Vite large chunk warning remains. The root bundle is now much closer to the 500 kB warning threshold but still contains AP, AR, General Ledger, Administration/Audit, and simulator route renderers.

## Validation Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests, 1 known Starlette TestClient deprecation warning. |
| `npm --prefix app/frontend run build` | Passed under Vite 8.0.16. Main chunk reduced to 545.63 kB; warning remains. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed startup target check: `app.backend.main:app`. |
| Local Vite preview route smoke | Passed for every requested ERP and simulator route; each returned HTTP 200. |
| `git diff --check` | Passed. |
| `git diff --cached --check` | Passed before commit. |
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
ERP-FE-PERF-04 - Split AP, AR, General Ledger, and Administration/Audit route modules
```

Likely scope:

- Extract Accounts Payable and Accounts Receivable route modules with their route-local modal renderers.
- Extract General Ledger route module if the dependency boundary remains clean.
- Extract Administration and Audit modules if needed to eliminate the Vite warning.
- Keep API state and workflow commit handlers in `App.jsx` unless a deeper state-management decision is approved.

Production deployment, DNS, TLS, SSO, durable production persistence, and `erp.teemails.com` activation remain outside this frontend performance track.

## ERP-QA-REMEDIATION-00 Cash Management Follow-Up

The `/finance/cash-management` lazy route split from `ERP-FE-PERF-03` was retested after browser QA found a rendered `vendorCurrencies is not defined` exception. `ERP-QA-REMEDIATION-00` passed `vendorCurrencies` from `App.jsx` into `CashManagementPage.jsx` while preserving state ownership and API callbacks in `App.jsx`.

Remediation result:

| Check | Result |
| --- | --- |
| Focused `/finance/cash-management` desktop/tablet/mobile QA | Passed; `Cash Management` heading rendered on all three viewports. |
| Full rendered QA rerun | Passed with 0 route failures and 0 console events. |
| Package/backend/deployment boundaries | Preserved; no package files, backend workflow logic, schema, DNS, or launch links changed. |

The Procurement route from this split continues to render; its remaining follow-up is the `Create Requisition` modal probe label/state review in `ERP-QA-REMEDIATION-01`.
