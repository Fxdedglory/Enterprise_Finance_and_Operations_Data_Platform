# ERP-FE-01 Route Polish Summary

Task: `ERP-FE-01`
Date: 2026-06-15
Status: implemented and validated

## Scope

`ERP-FE-01` implemented targeted frontend route-level refinement and dense module usability polish. The sprint preserved all existing ERP and simulator routes, avoided backend workflow logic changes, avoided database schema changes, did not add backend API contracts, did not introduce UI libraries, did not deploy, did not create DNS records, and did not activate `erp.teemails.com` links.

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

## Routes Polished

The shared route header/context treatment covers:

```text
/
/erp-dashboard
/finance/general-ledger
/finance/subledger-posting
/finance/cash-management
/finance/accounts-payable
/finance/accounts-receivable
/procurement
/inventory
/finance/fixed-assets
/reporting
/planning/budget-management
/planning/forecast-management
/administration
/administration/audit-log
/dashboard
/customers
/vendors
/items
/simulator/inventory
/production-orders
/finance
/simulator/procurement
/quality
/exports
/health
```

Route headers now show the nav group, route path, workflow mode, route helper text, and ERP production launch boundary where relevant.

## Frontend Changes

| Area | Change |
| --- | --- |
| Route headers | Added consistent route metadata, helper text, route path, workflow mode, and launch-disabled boundary copy. |
| Dense tables | Improved `table-wrap`, `table-scroll`, and `data-table` density, wrapping, hover scanability, horizontal scrolling, and compact table support. |
| Action bars | Normalized wrapping and alignment for `table-actions`, `modal-actions`, `row-actions`, `hero-actions`, `action-row`, and compact control grids. |
| Status badges | Normalized multi-word status tokens and added styles for draft, pending approval, active, approved, posted, locked, archived, read-only, ready, linked, exception, warning, hard blocker, failed, exported, and configuration states. |
| Modals | Added shared styling for `modal-header`, wide workflow modals, preview panels, preview grids, selector lists, and clearer validation list behavior. |
| Forms and filters | Added shared compact form grid and label/input/textarea styling for module filters and modal forms. |
| Empty states | Added direct title/message styling for empty states used by newer modules. |
| Accessibility and responsive behavior | Added visible focus states, touch-friendly mobile control sizing, wrapping route chips, mobile action wrapping, and responsive module heroes/two-column grids. |
| Shared table values | Generic data tables now render booleans as Yes/No, arrays as item counts, and objects as `Structured value` instead of raw object output. |

## Finance, Planning, Reporting, And Admin Clarity

Finance, planning, reporting, and admin routes now receive clearer shared route context and consistent action/filter/table styling without changing backend behavior:

- General Ledger, Subledger Posting, Cash Management, AP, AR, Procurement, Inventory, Fixed Assets, Budget Management, Forecast Management, Financial Reporting, ERP Administration, and Audit Log remain visible and navigable.
- Preview-to-Commit controls remain visible and guarded by existing backend confirmation behavior.
- Admin/RBAC and audit routes continue to present local role context without changing production identity or permission policy.
- Deployment launch copy remains informational only and does not add or activate external links.

## Deferred Items

| Item | Reason |
| --- | --- |
| Broad code splitting | Build still passes with the known large chunk warning; route modularization belongs in a dedicated performance sprint. |
| Mobile compact table/card replacement | Current work improves scrolling and wrapping; replacing dense tables with card views needs a design decision. |
| Production `erp.teemails.com` activation | Requires hosting, DNS, TLS, health checks, persistence/environment approval, and Product/Security/Ops signoff. |
| Production SSO/RBAC/session behavior | Requires separate auth and deployment approval. |
| Unrelated ruff fixes | Existing Python/import issues are outside this frontend sprint. |
| Browser screenshot tooling | No approved screenshot tooling or committed screenshot artifact pattern exists in the repo. |

## Validation Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `npm --prefix app/frontend run check` | Not defined; npm reported missing `check` script. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed startup target check: `app.backend.main:app`. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests passed, 1 known Starlette TestClient deprecation warning, 78.55s. |
| `npm --prefix app/frontend run build` | Passed under Vite 8.0.16. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe -m ruff check .` | Failed on known unrelated issues in `app/backend/monitor_publisher.py`, `scripts/historical_date_semantics.py`, and `tests/test_erp_site_integration_manifest.py`; not fixed here. |
| Local Vite preview route smoke | Passed for every route listed above; each returned HTTP 200. |

Build warning:

```text
Some chunks are larger than 500 kB after minification.
Largest JS chunk observed: 986.75 kB.
```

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

## Remaining Backlog

Recommended next work:

1. `ERP-FE-02`: mobile dense-route interaction and compact table/card design decision.
2. `ERP-FE-PERF`: chunk-size review, route modularization, and safe dynamic imports.
3. `ERP-FE-03`: deeper workflow modal consistency after route polish stabilizes.
4. ERP deployment provisioning only after hosting, DNS, TLS, persistence/environment, and owner approvals.
5. Site-wide follow-up only after ERP launch activation is explicitly approved.

## ERP-FRONTEND-QA-00 Evidence Update

Browser/CDP QA added route and screenshot evidence for the FE-01 polished surfaces. Most FE-01 route-context, table, status, and disabled-launch shell behavior remains visible on rendered routes, but QA found three rendered lazy-route failures after the later performance splits:

| Route | Result | Evidence |
| --- | --- | --- |
| `/finance/cash-management` | Blank page across desktop/tablet/mobile. | `vendorCurrencies is not defined` in `CashManagementPage.jsx`. |
| `/reporting` | Blank page across desktop/tablet/mobile. | `vendorCurrencies is not defined` in `FinancialReportingPage.jsx`. |
| `/administration/audit-log` | Blank page across desktop/tablet/mobile. | `CheckCircle2 is not defined` in `AuditLogPage.jsx`. |

GL and AP representative Preview-to-Commit modal evidence passed. Several other workflow probes need label/state review. Deployment, DNS, launch-link activation, package changes, and unrelated ruff fixes were not performed.
