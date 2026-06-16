# ERP Frontend Manual Browser QA

Task: `ERP-FRONTEND-QA-00`
Date: 2026-06-15 local / 2026-06-16 UTC evidence capture
Status: rendered route and workflow probe remediation complete

## ERP-QA-REMEDIATION-01 Update

`ERP-QA-REMEDIATION-01` reconciled the five remaining workflow probe gaps.

| Evidence | Result |
| --- | --- |
| Focused browser QA | 15 route/viewport checks and 5 workflow probes passed with 0 failures and 0 console events. |
| Full rendered browser QA | 78 route/viewport checks and modal/workflow probes passed with 0 failures and 0 console events after the temporary QA harness used stable probe hooks. |
| Subledger create run | Classified as intentionally gated; button is present and disabled when no unlinked Ready or Skipped source documents exist, with helper text visible. |
| AR, Procurement, Budget, Admin probes | Modals open with Preview and Commit controls visible. |

## ERP-QA-REMEDIATION-00 Update

`ERP-QA-REMEDIATION-00` fixed the three blank lazy routes identified below and reran focused and full Chrome/CDP browser QA.

| Evidence | Result |
| --- | --- |
| Focused browser QA | `/finance/cash-management`, `/reporting`, and `/administration/audit-log` passed desktop/tablet/mobile checks with 0 failures and 0 console events. |
| Full rendered browser QA | 78 route/viewport checks passed with 0 route failures and 0 console events. |
| Inventory modal probe | Prior `itemTypes` ReferenceError fixed. |
| Remaining modal probes | 0 unresolved after `ERP-QA-REMEDIATION-01`; Subledger is intentionally data-gated. |

## QA Environment

| Item | Result |
| --- | --- |
| Repository | `E:\Enterprise_Finance_and_Operations_Data_Platform` |
| Browser plugin | Not available. |
| Browser fallback | Installed Chrome through CDP. |
| Frontend | Original QA used `http://127.0.0.1:5295`; remediation rerun used `http://127.0.0.1:5298`. |
| Backend | Original QA used `http://127.0.0.1:8035`; remediation rerun used `http://127.0.0.1:8037`. |
| Viewports | Desktop `1440x1000`, tablet `820x1180`, mobile `390x844`. |
| Evidence directory | `metadata/visual_audit/erp/frontend_qa/current/` |
| Manifest | `metadata/visual_audit/erp/frontend_qa/current/manifest.json` |
| Screenshots | 86 PNG screenshots generated locally. |

Generated screenshot metadata is local evidence output and was not staged. No heavy browser dependency was installed.

## Findings

| Severity | Finding | Evidence | Status |
| --- | --- | --- | --- |
| High | `/finance/cash-management` originally rendered a blank page across desktop, tablet, and mobile. | Screenshots `erp-finance-cash-management-*`; console `ReferenceError: vendorCurrencies is not defined` in `CashManagementPage.jsx`. | Fixed in `ERP-QA-REMEDIATION-00`. |
| High | `/reporting` originally rendered a blank page across desktop, tablet, and mobile. | Screenshots `erp-reporting-*`; console `ReferenceError: vendorCurrencies is not defined` in `FinancialReportingPage.jsx`. | Fixed in `ERP-QA-REMEDIATION-00`. |
| High | `/administration/audit-log` originally rendered a blank page across desktop, tablet, and mobile. | Screenshots `erp-administration-audit-log-*`; console `ReferenceError: CheckCircle2 is not defined` in `AuditLogPage.jsx`. | Fixed in `ERP-QA-REMEDIATION-00`. |
| Medium | Five workflow probes previously did not find/open expected modal actions. | `modal-subledger-create-run-desktop.png`, `modal-ar-create-customer-desktop.png`, `modal-procurement-create-requisition-desktop.png`, `modal-budget-create-version-desktop.png`, `modal-admin-create-config-desktop.png`. | Resolved or classified in `ERP-QA-REMEDIATION-01`. |

## Checklist

| # | Area | Expected evidence | Result | Notes |
| ---: | --- | --- | --- | --- |
| 1 | Shell/navigation | App shell, sidebar, topbar, route context, and nav groups render without blank shell. | Pass | Full rendered rerun passed 78 route/viewport checks. |
| 2 | Route headers and module context | Each route shows meaningful heading/context. | Pass | Cash Management, Financial Reporting, and Audit Log now render headings after remediation. |
| 3 | Production-disabled messaging | ERP launch remains disabled and no `erp.teemails.com` activation is introduced. | Pass | Dashboard/module routes keep disabled-state messaging; no deployment performed. |
| 4 | Dense tables and workbenches | Tables remain readable, wrapped, or horizontally contained. | Pass | Full rendered rerun found no page-level horizontal overflow on captured routes. |
| 5 | Mobile responsive layout | Header, nav, chips, action bars, tables, and cards stack at mobile width. | Pass | Full rendered rerun passed at `390x844` after lazy-route remediation. |
| 6 | General Ledger workflows | GL tables render and create journal modal exposes Preview and Commit. | Pass | `Create Journal Entry` modal captured with Preview and Commit controls. |
| 7 | Subledger posting workflows | Workbench renders and posting run workflow is findable/openable when eligible. | Pass with gated workflow | `Create Posting Run` is present but disabled because no selectable source documents exist; helper text explains the gate. |
| 8 | AP/AR workflows | AP and AR routes render; create/edit workflows are visible. | Pass | AP Create Vendor and AR Create Customer modals expose Preview and Commit controls. |
| 9 | Procurement and receiving workflows | Procurement route renders and receiving/requisition workflows remain visible. | Pass | `Create Requisition` modal exposes Preview and Commit controls. |
| 10 | Inventory and fixed asset workflows | Inventory/fixed assets routes render and lifecycle workflows are usable. | Pass | Fixed Assets renders; Inventory `Create Item` probe no longer fails after inventory option lists were localized. |
| 11 | Cash management and bank reconciliation workflows | Cash management route renders bank/reconciliation content. | Pass | `vendorCurrencies` scope fixed; route renders across desktop/tablet/mobile. |
| 12 | Budget and forecast workflows | Budget/forecast routes render planning views and workflows. | Pass | `Create Version` opens `Create Budget Version` with Preview and Commit controls. |
| 13 | Reporting and exports | Reporting route renders close/reporting content; Exports route renders export evidence. | Pass | Static reporting option lists localized; route renders across desktop/tablet/mobile. |
| 14 | Administration, RBAC, and audit log | Admin/RBAC and audit ledger render. | Pass | `CheckCircle2` import fixed; Audit Log route renders across desktop/tablet/mobile. |
| 15 | Modal Preview to Commit clarity | Representative modals show Preview and Commit controls. | Pass | GL, AP, AR, Procurement, Budget, Admin, and Inventory modal probes pass; Subledger is intentionally gated. |
| 16 | Status badge consistency | Status indicators render consistently on module and simulator routes. | Pass | Full rendered rerun found remediated route status indicators visible. |
| 17 | Loading/empty/error states | Routes avoid stale loading, hidden errors, or raw browser error overlays. | Pass | Full rendered rerun found 0 route failures and 0 console events. |
| 18 | Keyboard/focus/disabled states | Visible controls remain focusable and disabled states are not hidden. | Follow-up | No automated focus traversal was added; disabled launch state remains visible. |
| 19 | No raw JSON visible to normal users | No standalone raw JSON or `[object Object]` appears in rendered body/modal text. | Pass | Refined text audit found no visible raw JSON samples on rendered routes/modals. |
| 20 | Lazy route/module loading behavior | Lazy chunks load and render after route navigation. | Pass | Focused and full rendered reruns passed after route-module scope fixes. |

## Responsive QA Summary

| Behavior | Result |
| --- | --- |
| Route header stacking | Pass after remediation rerun. |
| Module chip wrapping | Pass on rendered routes. |
| Action-bar wrapping | Pass on rendered routes. |
| Mobile table/card behavior | Pass on rendered routes; no page-level horizontal overflow detected. |
| Modal body scroll | Pass for representative modal probes; Subledger has no modal while gated. |
| Workflow panel readability | Pass on rendered routes, including remediated cash/report/audit pages. |
| Planning/report/export cards | Budget, Forecast, Reporting, and Exports render. |
| Admin/audit table usability | Administration and Audit Log render after remediation. |
| No horizontal page overflow | Pass for captured rendered routes. |

## Performance/Lazy-Route QA Summary

The production build still passes under Vite 8.0.16 and emits lazy chunks without the previous Vite large chunk warning. Browser QA was rerun after remediation and now reports 0 rendered route failures. Build and HTTP smoke remain necessary but are no longer the only evidence for these three routes.

## Validation Results

| Command | Result |
| --- | --- |
| `..\.venv\Scripts\python.exe scripts\preflight_check.py` | Failed because parent `..\.venv` path does not exist from this repo. |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed; repo-local `.venv` used. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests, 1 known Starlette deprecation warning. |
| `npm --prefix app/frontend run build` | Passed under Vite 8.0.16; no large chunk warning. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed startup target check: `app.backend.main:app`. |
| `npm --prefix app/frontend run check` | Failed as expected: no `check` script is defined. |
| Local Vite preview route smoke | Passed for all 26 requested routes with HTTP 200 and SPA root. |
| Browser/CDP route QA | Remediation-01 rerun passed rendered routes and workflow probes; Subledger classified as gated. |

`ruff check .` was not run for this QA documentation task; known unrelated ruff/Python/import issues remain carried forward and were not fixed.

## QA Decision

The rendered lazy-route exceptions and workflow probe gaps are fixed or classified. Do not treat ERP as fully deployment-ready until the broader deployment approval gates are satisfied.

Recommended next step:

```text
ERP accessibility/focus QA or ERP deployment provisioning after required approvals
```
