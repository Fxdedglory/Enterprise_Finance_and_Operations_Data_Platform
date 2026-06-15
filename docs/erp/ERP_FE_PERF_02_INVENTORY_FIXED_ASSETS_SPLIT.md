# ERP-FE-PERF-02 Inventory and Fixed Assets Split

Task: `ERP-FE-PERF-02`
Date: 2026-06-15
Status: safe route module extraction implemented

## Boundaries

This sprint further reduced the ERP frontend root bundle by moving the Inventory and Fixed Assets route renderers out of `App.jsx` and into lazy route modules.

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
| `InventoryPage` | `/inventory` | Items, warehouses, inventory transactions, stock balances, cycle counts, modal forms, previews, errors, loading/busy flags, chart accounts. | Local copies of `formatNumber`, `formatMoney`, `StatusBadge`, `ValidationErrors`, `Panel`, `Metric`, `ReadinessCards`, `AccountCodeField`; route-local tables, modals, line editors, and stock warnings. | Uses callbacks supplied by `App.jsx` for refresh, create/edit/action, preview, commit, line edit, and navigation to reporting/subledger routes. No API call shape changed. | Extracted to `app/frontend/src/InventoryPage.jsx`; risk medium-low because state/callback ownership stayed in `App.jsx`. |
| `FixedAssetsPage` | `/finance/fixed-assets` | Fixed assets, depreciation schedules, transfers, disposals, fiscal periods, modal forms, previews, errors, loading/busy flags, chart accounts. | Local copies of `formatNumber`, `formatMoney`, `StatusBadge`, `ValidationErrors`, `Panel`, `Metric`, `ReadinessCards`, `AccountCodeField`; route-local tables and lifecycle modals. | Uses callbacks supplied by `App.jsx` for refresh, create/edit/status/action, generate depreciation, preview, commit, and navigation to reporting/subledger routes. No API call shape changed. | Extracted to `app/frontend/src/FixedAssetsPage.jsx`; risk medium-low because state/callback ownership stayed in `App.jsx`. |
| Simulator inventory page | `/simulator/inventory` | Source sample rows from simulator `DomainPage`. | `DomainPage`, `DataTable`, and generic simulator helpers in `App.jsx`. | Uses existing simulator sample loading from `App.jsx`. | Deferred; it is smaller, separate from transactional Inventory, and not tightly coupled to this split. |

## Implementation

Files intentionally changed:

| File | Purpose |
| --- | --- |
| `app/frontend/src/App.jsx` | Added lazy `InventoryPage` and `FixedAssetsPage` route loading and removed the in-file route renderers from the initial bundle. |
| `app/frontend/src/InventoryPage.jsx` | New route module for item/warehouse master data, inventory transactions, stock balances, cycle counts, and related modals. |
| `app/frontend/src/FixedAssetsPage.jsx` | New route module for asset register, depreciation schedules, transfers, disposals, and lifecycle modals. |
| `docs/erp/ERP_FE_PERF_02_INVENTORY_FIXED_ASSETS_SPLIT.md` | Sprint evidence, extraction inventory, chunk metrics, validation matrix, and follow-up plan. |
| `docs/erp/ERP_FE_PERF_CHUNK_SIZE_REVIEW.md` | Added PERF-02 metrics and remaining warning analysis. |
| `docs/erp/ERP_FRONTEND_MODIFICATION_BASELINE.md` | Recorded PERF-02 completion. |
| `docs/erp/ERP_FRONTEND_MODIFICATION_BACKLOG.md` | Updated remaining performance backlog. |

Preserved:

- Route paths `/inventory`, `/finance/fixed-assets`, and `/simulator/inventory`.
- All state ownership, API fetch callbacks, workflow callbacks, and backend contracts in `App.jsx`.
- Preview-to-Commit workflow behavior and confirmed commit headers.
- FE-01 route polish and FE-02 mobile dense-table behavior.
- Production-disabled launch state.

## Chunk Metrics

Before `ERP-FE-PERF-02`:

```text
dist/assets/index-DdMgWewo.js   718.69 kB | gzip: 148.03 kB
```

After `ERP-FE-PERF-02` implementation build:

```text
dist/assets/index-B0SJvz2l.js              611.23 kB | gzip: 132.95 kB
dist/assets/InventoryPage-HlFqFiGR.js       52.20 kB | gzip:   8.28 kB
dist/assets/FixedAssetsPage-CRCBYark.js     57.21 kB | gzip:   8.46 kB
```

Improvement:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Main JS chunk | 718.69 kB | 611.23 kB | -107.46 kB |
| Main JS gzip | 148.03 kB | 132.95 kB | -15.08 kB |

The Vite large chunk warning remains. The root bundle is closer to the 500 kB warning threshold but still contains large in-file route renderers for Cash Management, Procurement, Administration/Audit, AP/AR/GL, and simulator views.

## Validation Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests, 1 known Starlette TestClient deprecation warning. |
| `npm --prefix app/frontend run build` | Passed under Vite 8.0.16. Main chunk reduced to 611.23 kB; warning remains. |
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
ERP-FE-PERF-03 - Split Cash Management and Procurement route modules
```

Likely scope:

- Extract `CashManagementPage` while leaving existing `BankReconciliationWorkflow` lazy chunks intact.
- Extract `ProcurementPage` with requisition, purchase order, and receipt renderers.
- Consider Administration/Audit or simulator splits after Cash/Procurement.
- Keep API state and workflow commit handlers in `App.jsx` unless a deeper state-management decision is approved.

Production deployment, DNS, TLS, SSO, durable production persistence, and `erp.teemails.com` activation remain outside this frontend performance track.
