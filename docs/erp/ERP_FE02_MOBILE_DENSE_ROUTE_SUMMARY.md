# ERP-FE-02 Mobile Dense Route Summary

Task: `ERP-FE-02`
Date: 2026-06-15
Status: implemented and validated

## Scope

`ERP-FE-02` implemented frontend-only mobile dense-route interaction polish. The sprint preserved existing desktop layouts while improving small-screen route headers, dense tables, action bars, modal scrolling, and touch usability.

No deployment, DNS, `erp.teemails.com` activation, backend workflow logic changes, database schema changes, backend API contracts, dependency remediation, or new UI libraries were introduced.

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

## Routes Reviewed And Polished

Mobile/responsive behavior was reviewed for the full ERP route set:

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

## Frontend Changes

| Area | Change |
| --- | --- |
| Responsive shell | Added page-level overflow protection and tighter narrow-screen route/header constraints. |
| Route context | Route chips, helper text, role switcher, toolbar status, and production-disabled messaging now wrap within the mobile viewport. |
| Dense tables | Added a generic table label annotator and CSS mobile card treatment below 720px for `.table-wrap` and `.table-scroll` tables. |
| Compact card/table decision | Implemented CSS-driven labeled table cards on narrow screens instead of removing finance/compliance columns or adding backend pagination. |
| Action bars | Table, row, hero, panel, and modal actions align left and wrap predictably on narrow screens. |
| Planning/reporting/admin cards | Metric, snapshot, readiness, module, and preview grids collapse to one column on narrow screens. |
| Modals | Workflow modal headers and action footers become sticky on small screens, and modal bodies respect `100dvh` bounds. |
| Preview-to-Commit | Existing preview/commit buttons remain visible, disabled/enabled states are preserved, and no backend confirmation behavior changed. |
| Admin/RBAC/audit | Audit/admin tables and filters inherit the same mobile table card, action wrapping, and configuration card stacking rules. |
| Accessibility and interaction | Touch target sizing from FE-01 is preserved; table cards add visible labels so mobile users are not relying on hidden table headers. |

## Table/Card Approach

Decision:

```text
Use CSS-driven labeled table cards under 720px, preserve standard tables on desktop/tablet, and keep all existing data/actions rendered.
```

Implementation details:

- `App.jsx` annotates rendered table cells with `data-label` values derived from visible table headers.
- A small `MutationObserver` keeps labels current when child route state loads or modals render new tables.
- `styles.css` converts `.table-wrap` and `.table-scroll` tables into labeled row cards on narrow screens.
- Critical finance/compliance/action columns are not removed.
- Raw JSON remains avoided; FE-01's `Structured value` fallback remains in place.

## Deferred Items

| Item | Reason |
| --- | --- |
| Browser screenshot artifacts | Browser plugin is unavailable and Playwright is not installed/configured without fetching packages; no screenshot artifact policy exists. |
| Deep click/modal DOM QA | Route smoke passes, but interactive browser evidence remains a manual QA or approved tooling item. |
| Broad code splitting | Vite build still passes with the known large chunk warning; defer to `ERP-FE-PERF`. |
| Production launch activation | Requires ERP hosting, DNS, TLS, health checks, persistence/environment approval, and Product/Security/Ops signoff. |
| Unrelated ruff fixes | Existing Python/import findings are outside this frontend scope. |

## Validation Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `npm --prefix app/frontend run check` | Not defined; npm reported missing `check` script. |
| `npm --prefix app/frontend run build` | Passed under Vite 8.0.16. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed startup target check: `app.backend.main:app`. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests passed, 1 known Starlette TestClient deprecation warning, 77.34s. |
| `.\.venv\Scripts\python.exe -m ruff check .` | Failed on known unrelated issues in `app/backend/monitor_publisher.py`, `scripts/historical_date_semantics.py`, and `tests/test_erp_site_integration_manifest.py`; not fixed here. |
| `npx --no-install playwright --version` | Playwright not installed/configured; npm refused missing package fetch under `--no-install`. |
| Local Vite preview route smoke | Passed for every route listed above; each returned HTTP 200. |

Build warning:

```text
Some chunks are larger than 500 kB after minification.
Largest JS chunk observed: 987.51 kB.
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

1. `ERP-FE-PERF`: chunk-size review, route modularization, and safe dynamic imports.
2. ERP deployment provisioning only after hosting, DNS, TLS, persistence/environment, and owner approvals.
3. Site-wide follow-up only after ERP launch activation is explicitly approved.
4. Browser DOM QA or screenshot evidence workflow after Product approves tooling and artifact policy.

## ERP-FRONTEND-QA-00 Evidence Update

Browser/CDP QA captured desktop, tablet, and mobile screenshots for all 26 requested routes. The FE-02 mobile dense-table/card treatment passed on rendered routes: no page-level horizontal overflow was detected and no visible raw JSON samples were found.

Responsive QA is blocked for three routes because they render blank at all captured viewports:

| Route | Mobile/tablet/desktop result | Runtime evidence |
| --- | --- | --- |
| `/finance/cash-management` | Blank page. | `vendorCurrencies is not defined` in `CashManagementPage.jsx`. |
| `/reporting` | Blank page. | `vendorCurrencies is not defined` in `FinancialReportingPage.jsx`. |
| `/administration/audit-log` | Blank page. | `CheckCircle2 is not defined` in `AuditLogPage.jsx`. |

Generated screenshots remain local under `metadata/visual_audit/erp/frontend_qa/current/` and were not staged. Deployment, DNS, launch-link activation, package changes, and unrelated ruff fixes were not performed.
