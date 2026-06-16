# ERP-FE-PERF-04 AP, AR, GL, Admin, and Audit Split

Task: `ERP-FE-PERF-04`
Date: 2026-06-15
Status: safe route module extraction implemented

## Boundaries

This sprint reduced the ERP frontend root bundle by moving the Accounts Payable, Accounts Receivable, General Ledger, Administration, and Audit Log route renderers out of `App.jsx` and into lazy route modules.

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
| `GeneralLedgerPage` | `/finance/general-ledger` | Chart accounts, fiscal periods, journal entries, modal forms, previews, validation errors, loading and busy flags. | Local copies of display primitives, status badges, GL option lists, journal totals, chart account tables, fiscal period tables, journal tables, and GL modals. | Uses callbacks supplied by `App.jsx` for refresh, create/edit/status/action, preview, commit, line edits, and navigation to Budget, Forecast, Administration, and Reporting. | Extracted to `app/frontend/src/GeneralLedgerPage.jsx`; risk low because state/callback ownership stayed in `App.jsx`. |
| `AccountsPayablePage` | `/finance/accounts-payable` | Vendors, AP invoices, payment runs, eligible payment invoices, purchase orders, receipts, chart accounts, fiscal periods, modal forms, previews, errors, loading and busy flags. | Local copies of display primitives, AP/vendor option lists, AP invoice totals, payment run totals, vendor/AP invoice/payment run tables, and AP modals. | Uses callbacks supplied by `App.jsx` for vendor, AP invoice, and payment run workflows. No API call shape changed. | Extracted to `app/frontend/src/AccountsPayablePage.jsx`; risk medium-low because request builders and workflow paths remained in `App.jsx`. |
| `AccountsReceivablePage` | `/finance/accounts-receivable` | Customers, AR invoices, cash receipts, eligible cash receipt invoices, chart accounts, fiscal periods, modal forms, previews, errors, loading and busy flags. | Local copies of display primitives, AR/customer option lists, AR invoice totals, cash receipt totals, customer/AR invoice/cash receipt tables, and AR modals. | Uses callbacks supplied by `App.jsx` for customer, AR invoice, and cash receipt workflows. No API call shape changed. | Extracted to `app/frontend/src/AccountsReceivablePage.jsx`; risk medium-low because request builders and workflow paths remained in `App.jsx`. |
| `AdministrationPage` | `/administration` | Admin configuration records, modal form, previews, role, can-manage flag, analytics readiness data, filters, lineage form, loading and busy flags. | Local copies of display primitives, admin config areas/options, RBAC matrix, analytics tables, admin config modals, and nested diagnostics lazy import. | Uses callbacks supplied by `App.jsx` for admin config refresh/create/edit/status/preview/commit and analytics refresh/filter/lineage actions. No API call shape changed. | Extracted to `app/frontend/src/AdministrationPage.jsx`; risk medium because analytics and configuration helper islands are larger, but state and backend contracts stayed unchanged. |
| `AuditLogPage` | `/administration/audit-log` | Audit events, filters, role, loading flag, and error text. | Local copies of display primitives, status badges, audit filters, audit table, timestamp formatting, and authorization label helper. | Uses callbacks supplied by `App.jsx` for refresh, reset, and filter changes. No API call shape changed. | Extracted to `app/frontend/src/AuditLogPage.jsx`; risk low because the page is read-only. |

## Implementation

Files intentionally changed:

| File | Purpose |
| --- | --- |
| `app/frontend/src/App.jsx` | Added lazy route bindings for AP, AR, GL, Administration, and Audit Log; removed the moved in-file renderers from the root bundle. |
| `app/frontend/src/GeneralLedgerPage.jsx` | New route module for Chart of Accounts, Fiscal Periods, Journal Entries, and GL modals. |
| `app/frontend/src/AccountsPayablePage.jsx` | New route module for Vendor Management, AP Invoices, Payment Runs, and related modals. |
| `app/frontend/src/AccountsReceivablePage.jsx` | New route module for Customer Management, AR Invoices, Cash Receipts, and related modals. |
| `app/frontend/src/AdministrationPage.jsx` | New route module for ERP Administration configuration, RBAC matrix, analytics readiness, and accounting diagnostics. |
| `app/frontend/src/AuditLogPage.jsx` | New route module for read-only workflow audit log filters and table. |
| `docs/erp/ERP_FE_PERF_04_AP_AR_GL_ADMIN_SPLIT.md` | Sprint evidence, extraction inventory, chunk metrics, validation matrix, and follow-up plan. |
| `docs/erp/ERP_FE_PERF_CHUNK_SIZE_REVIEW.md` | Added PERF-04 metrics and warning-elimination result. |
| `docs/erp/ERP_FRONTEND_MODIFICATION_BASELINE.md` | Recorded PERF-04 completion. |
| `docs/erp/ERP_FRONTEND_MODIFICATION_BACKLOG.md` | Updated remaining performance backlog. |

Preserved:

- Route paths `/finance/general-ledger`, `/finance/accounts-payable`, `/finance/accounts-receivable`, `/administration`, and `/administration/audit-log`.
- State ownership, API fetch callbacks, workflow callbacks, and backend contracts in `App.jsx`.
- Preview-to-Commit workflow behavior and confirmed commit headers.
- RBAC display behavior, analytics readiness behavior, and read-only audit log behavior.
- FE-01 route polish and FE-02 mobile dense-table behavior.
- Package files, deployment state, DNS state, and inactive `erp.teemails.com` launch state.

## Chunk Metrics

Before `ERP-FE-PERF-04`:

```text
dist/assets/index-DhzFpNu5.js   545.63 kB | gzip: 123.75 kB
```

After `ERP-FE-PERF-04` implementation build:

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
| Main JS chunk | 545.63 kB | 388.70 kB | -156.93 kB |
| Main JS gzip | 123.75 kB | 102.19 kB | -21.56 kB |

The Vite large chunk warning is eliminated. Build also emitted small shared icon chunks (`x`, `ban`, `lock`, `lock-open`, `eye`, `save`, `plus`) as part of the route-module split.

## Validation Results

| Command | Result |
| --- | --- |
| `npm --prefix app/frontend run build` before changes | Passed under Vite 8.0.16. Main chunk was 545.63 kB gzip 123.75 kB; warning remained. |
| `npm --prefix app/frontend run build` after implementation | Passed under Vite 8.0.16. Main chunk reduced to 388.70 kB gzip 102.19 kB; warning eliminated. |
| `npm --prefix app/frontend run check` | Not defined in `app/frontend/package.json`; no tooling invented. |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests, 1 known Starlette TestClient deprecation warning. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed startup target check: `app.backend.main:app`. |
| Local Vite preview route smoke | Passed for every requested ERP and simulator route; each returned HTTP 200. |
| `git diff --check` | Passed; Git reported only LF/CRLF normalization warnings for touched files. |
| `git diff --cached --check` | Passed before commit. |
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

Recommended next frontend performance follow-up:

```text
ERP-FE-PERF-05 - Review simulator route split only if future bundle growth reintroduces warnings
```

Current status:

- The Vite large chunk warning is eliminated.
- `App.jsx` remains the state and route orchestration shell.
- Remaining embedded simulator pages can stay in `App.jsx` unless new performance evidence shows they should be split.
- Manual browser DOM/screenshot QA remains pending by approved evidence policy.
- Production deployment, DNS, TLS, SSO, durable production persistence, and `erp.teemails.com` activation remain outside this frontend performance track.

## ERP-FRONTEND-QA-00 Rendered Lazy Route Follow-Up And ERP-QA-REMEDIATION-00 Resolution

Browser/CDP QA for the PERF-04 lazy-route baseline initially found three runtime failures. `ERP-QA-REMEDIATION-00` fixed those rendered route exceptions and one additional inventory modal scope issue found during the full rerun.

| Route or probe | PERF split relationship | Initial browser result | Remediation result |
| --- | --- | --- | --- |
| `/finance/cash-management` | Split in `ERP-FE-PERF-03`, verified after PERF-04. | Blank page across desktop/tablet/mobile; `vendorCurrencies is not defined` in `CashManagementPage.jsx`. | Passed after `vendorCurrencies` was supplied to the lazy route. |
| `/reporting` | Split in `ERP-FE-PERF-01`, verified after PERF-04. | Blank page across desktop/tablet/mobile; `vendorCurrencies is not defined` in `FinancialReportingPage.jsx`. | Passed after report filter option lists were localized in `FinancialReportingPage.jsx`. |
| `/administration/audit-log` | Split in `ERP-FE-PERF-04`. | Blank page across desktop/tablet/mobile; `CheckCircle2 is not defined` in `AuditLogPage.jsx`. | Passed after `CheckCircle2` was imported in `AuditLogPage.jsx`. |
| Inventory `Create Item` modal probe | Split in `ERP-FE-PERF-02`, verified after PERF-04. | Full QA rerun exposed a route-module option-list scope issue. | Passed after inventory option lists were localized in `InventoryPage.jsx`. |

Focused remediation QA passed 9 route/viewport checks with 0 failures and 0 console events. Full rendered QA passed 78 route/viewport checks with 0 route failures and 0 console events. The Vite large chunk warning remains eliminated.

The remaining follow-up is limited to the five workflow modal probe label/state gaps in `ERP-QA-REMEDIATION-01`.
