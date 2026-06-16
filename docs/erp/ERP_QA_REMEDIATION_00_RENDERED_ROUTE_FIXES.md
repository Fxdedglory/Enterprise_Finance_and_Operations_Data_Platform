# ERP QA Remediation 00 Rendered Route Fixes

Task: `ERP-QA-REMEDIATION-00`
Date: 2026-06-16
Status: rendered lazy-route exceptions fixed; workflow probes reconciled by `ERP-QA-REMEDIATION-01`

## Scope And Boundaries

This remediation fixed rendered frontend exceptions found by `ERP-FRONTEND-QA-00` without deploying ERP, creating DNS records, activating `erp.teemails.com`, modifying `teemails_website`, modifying Clinical or HR repositories, changing backend ERP workflow logic, changing database schema, adding backend API contracts, introducing UI libraries, modifying package files, or fixing unrelated ruff/Python/import findings.

`erp_data_expansion_result.md` remained a protected untracked local file and was not modified, formatted, staged, or committed.

Generated screenshot evidence under `metadata/visual_audit/` remained untracked local evidence and was not staged.

## Initial Source-Control State

Initial command:

```powershell
git status --short
```

Initial result:

```text
?? erp_data_expansion_result.md
?? metadata/visual_audit/
```

Package state before changes:

```powershell
git diff -- app/frontend/package.json
git diff -- app/frontend/package-lock.json
```

Both package diffs were empty. Package files remained unchanged by this task.

`AGENTS.md` is not present in this repository.

## Root Causes

| Failure | Root cause | Fix |
| --- | --- | --- |
| `/finance/cash-management` blank page | `CashManagementPage.jsx` referenced `vendorCurrencies` after the route-module split, but the value remained scoped to `App.jsx`. | Passed `vendorCurrencies` explicitly from `App.jsx` into `CashManagementPage`. |
| `/reporting` blank page | `FinancialReportingPage.jsx` and its module-level report filter helpers referenced static dropdown arrays that had remained in `App.jsx` during route extraction. | Added module-local static report option lists in `FinancialReportingPage.jsx` and removed the stale `vendorCurrencies` prop shadow. |
| `/administration/audit-log` blank page | `AuditLogPage.jsx` used `CheckCircle2` in the metric helper without importing the icon. | Added `CheckCircle2` to the `lucide-react` import. |
| Inventory modal ReferenceError during full browser QA | `InventoryPage.jsx` modal/filter helpers referenced static inventory option lists that had remained in `App.jsx`. | Added module-local static inventory option lists in `InventoryPage.jsx`. |

## Files Fixed

| File | Purpose |
| --- | --- |
| `app/frontend/src/App.jsx` | Supplies `vendorCurrencies` to the lazy Cash Management route. |
| `app/frontend/src/CashManagementPage.jsx` | Accepts the explicit `vendorCurrencies` prop for cash-position filters. |
| `app/frontend/src/FinancialReportingPage.jsx` | Owns static reporting dropdown constants required by module-level helper components. |
| `app/frontend/src/AuditLogPage.jsx` | Imports `CheckCircle2` used by audit metrics. |
| `app/frontend/src/InventoryPage.jsx` | Owns static inventory dropdown constants required by modal/helper components. |

Route paths, lazy loading, API request shapes, workflow callbacks, RBAC behavior, production-disabled messaging, package files, backend contracts, and deployment state were preserved.

## Browser QA Rerun

Focused rendered browser QA used installed Chrome through CDP, with no Playwright install or new browser tooling.

Focused evidence:

```text
metadata/visual_audit/erp/qa_remediation_00/current/
```

Focused result:

| Route | Desktop | Tablet | Mobile | Result |
| --- | --- | --- | --- | --- |
| `/finance/cash-management` | Rendered `Cash Management` | Rendered `Cash Management` | Rendered `Cash Management` | Pass |
| `/reporting` | Rendered `Financial Reporting` | Rendered `Financial Reporting` | Rendered `Financial Reporting` | Pass |
| `/administration/audit-log` | Rendered `Audit Log` | Rendered `Audit Log` | Rendered `Audit Log` | Pass |

Focused summary:

| Metric | Result |
| --- | --- |
| Route/viewport checks | 9 |
| Screenshots | 9 |
| Route failures | 0 |
| Console events | 0 |
| Raw JSON findings | 0 |
| Framework overlays | 0 |

Full rendered QA was also rerun with the QA-00 CDP capture harness:

```text
metadata/visual_audit/erp/frontend_qa/current/
```

Full rendered QA result:

| Metric | Result |
| --- | --- |
| Route/viewport checks | 78 |
| Screenshots | 86 |
| Route failures | 0 |
| Console events | 0 |
| Modal probe failures | 5 |

The prior Inventory `Create Item` modal ReferenceError was fixed during this task. The remaining modal probe failures are label/state follow-ups, not rendered route failures.

## Workflow Probe Follow-Up Status

`ERP-QA-REMEDIATION-01` reconciled the five remaining workflow probe gaps without backend contract changes.

| Probe | Status after `ERP-QA-REMEDIATION-01` |
| --- | --- |
| Subledger `Create Posting Run` | Button present but intentionally disabled when no selectable unlinked Ready or Skipped source documents exist; helper text added. |
| AR `Create Customer` | Modal opens with Preview and Commit controls; stable probe metadata added. |
| Procurement `Create Requisition` | Modal opens with Preview and Commit controls; stable probe metadata added. |
| Budget `Create Version` | `Create Budget Version` modal opens with Preview and Commit controls; stable probe metadata added. |
| Admin `Create Config` | Label clarified from generic `Create`; modal opens with Preview and Commit controls; RBAC gate preserved. |

No backend contracts or workflow actions were added.

## Validation Results

| Command | Result |
| --- | --- |
| `..\.venv\Scripts\python.exe scripts\preflight_check.py` | Failed because parent `..\.venv` path does not exist from this repo. |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests, 1 known Starlette deprecation warning. |
| `npm --prefix app/frontend run build` | Passed under Vite 8.0.16; no large chunk warning. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed startup target check: `app.backend.main:app`. |
| `npm --prefix app/frontend run check` | Not defined; npm reported missing `check` script. |
| Vite preview route smoke | Passed all 26 requested routes with HTTP 200 and SPA root. |
| Focused rendered browser QA | Passed 9 route/viewport checks with 0 failures and 0 console events. |
| Full rendered browser QA | Passed 78 route/viewport checks with 0 route failures and 0 console events; workflow probes reconciled by `ERP-QA-REMEDIATION-01`. |

`ruff check .` was not run; known unrelated ruff/Python/import findings remain deferred.

## Next Step

Recommended next task:

```text
ERP accessibility/focus QA or ERP deployment provisioning after required approvals
```
