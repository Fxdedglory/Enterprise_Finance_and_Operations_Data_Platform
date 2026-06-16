# ERP Frontend Manual Browser QA

Task: `ERP-FRONTEND-QA-00`
Date: 2026-06-15 local / 2026-06-16 UTC evidence capture
Status: manual/CDP browser QA evidence captured; remediation required

## QA Environment

| Item | Result |
| --- | --- |
| Repository | `E:\Enterprise_Finance_and_Operations_Data_Platform` |
| Browser plugin | Not available. |
| Browser fallback | Installed Chrome through CDP. |
| Frontend | `http://127.0.0.1:5295` Vite dev server. |
| Backend | `http://127.0.0.1:8035` FastAPI dev server. |
| Viewports | Desktop `1440x1000`, tablet `820x1180`, mobile `390x844`. |
| Evidence directory | `metadata/visual_audit/erp/frontend_qa/current/` |
| Manifest | `metadata/visual_audit/erp/frontend_qa/current/manifest.json` |
| Screenshots | 86 PNG screenshots generated locally. |

Generated screenshot metadata is local evidence output and was not staged. No heavy browser dependency was installed.

## Findings

| Severity | Finding | Evidence | Recommended owner |
| --- | --- | --- | --- |
| High | `/finance/cash-management` renders a blank page across desktop, tablet, and mobile. | Screenshots `erp-finance-cash-management-*`; console `ReferenceError: vendorCurrencies is not defined` in `CashManagementPage.jsx`. | ERP frontend remediation |
| High | `/reporting` renders a blank page across desktop, tablet, and mobile. | Screenshots `erp-reporting-*`; console `ReferenceError: vendorCurrencies is not defined` in `FinancialReportingPage.jsx`. | ERP frontend remediation |
| High | `/administration/audit-log` renders a blank page across desktop, tablet, and mobile. | Screenshots `erp-administration-audit-log-*`; console `ReferenceError: CheckCircle2 is not defined` in `AuditLogPage.jsx`. | ERP frontend remediation |
| Medium | Several workflow probes did not find/open expected modal actions. | `modal-subledger-create-run-desktop.png`, `modal-ar-create-customer-desktop.png`, `modal-procurement-create-requisition-desktop.png`, `modal-inventory-create-item-desktop.png`, `modal-budget-create-version-desktop.png`, `modal-admin-create-config-desktop.png`. | ERP frontend/manual workflow QA |

## Checklist

| # | Area | Expected evidence | Result | Notes |
| ---: | --- | --- | --- | --- |
| 1 | Shell/navigation | App shell, sidebar, topbar, route context, and nav groups render without blank shell. | Fail | 23 of 26 routes render; 3 lazy routes blank the app root. |
| 2 | Route headers and module context | Each route shows meaningful heading/context. | Fail | Missing on cash management, reporting, and audit log due runtime exceptions. |
| 3 | Production-disabled messaging | ERP launch remains disabled and no `erp.teemails.com` activation is introduced. | Pass | Dashboard/module routes keep disabled-state messaging; no deployment performed. |
| 4 | Dense tables and workbenches | Tables remain readable, wrapped, or horizontally contained. | Pass with exceptions | Passing rendered routes show no page-level horizontal overflow; failed routes could not be assessed. |
| 5 | Mobile responsive layout | Header, nav, chips, action bars, tables, and cards stack at mobile width. | Pass with exceptions | Passing routes render at `390x844`; failed routes blank on mobile. |
| 6 | General Ledger workflows | GL tables render and create journal modal exposes Preview and Commit. | Pass | `Create Journal Entry` modal captured with Preview and Commit controls. |
| 7 | Subledger posting workflows | Workbench renders and posting run workflow is findable/openable when eligible. | Follow-up | Route renders; probe did not find `Create Posting Run`. |
| 8 | AP/AR workflows | AP and AR routes render; create/edit workflows are visible. | Pass with follow-up | AP Create Vendor passes; AR create customer probe did not find a button. |
| 9 | Procurement and receiving workflows | Procurement route renders and receiving/requisition workflows remain visible. | Follow-up | Route renders; `Create Requisition` probe did not find a button. |
| 10 | Inventory and fixed asset workflows | Inventory/fixed assets routes render and lifecycle workflows are usable. | Pass with follow-up | Fixed Assets renders; Inventory `Create Item` button clicked but no modal detected. |
| 11 | Cash management and bank reconciliation workflows | Cash management route renders bank/reconciliation content. | Fail | Cash route is blank due `vendorCurrencies` runtime exception. |
| 12 | Budget and forecast workflows | Budget/forecast routes render planning views and workflows. | Pass with follow-up | Both routes render; Budget create-version probe did not find a button. |
| 13 | Reporting and exports | Reporting route renders close/reporting content; Exports route renders export evidence. | Fail | Exports passes; Reporting route is blank due `vendorCurrencies` runtime exception. |
| 14 | Administration, RBAC, and audit log | Admin/RBAC and audit ledger render. | Fail | Administration route passes; Audit Log route is blank due missing `CheckCircle2`. |
| 15 | Modal Preview to Commit clarity | Representative modals show Preview and Commit controls. | Pass with follow-up | GL and AP pass; remaining probes require label/state review. |
| 16 | Status badge consistency | Status indicators render consistently on module and simulator routes. | Pass with exceptions | Passing routes show status indicators; failed routes could not be assessed. |
| 17 | Loading/empty/error states | Routes avoid stale loading, hidden errors, or raw browser error overlays. | Fail | Failed routes blank without visible user-facing error or boundary. |
| 18 | Keyboard/focus/disabled states | Visible controls remain focusable and disabled states are not hidden. | Follow-up | No automated focus traversal was added; disabled launch state remains visible. |
| 19 | No raw JSON visible to normal users | No standalone raw JSON or `[object Object]` appears in rendered body/modal text. | Pass | Refined text audit found no visible raw JSON samples on rendered routes/modals. |
| 20 | Lazy route/module loading behavior | Lazy chunks load and render after route navigation. | Fail | Three lazy route modules throw runtime exceptions despite HTTP route smoke passing. |

## Responsive QA Summary

| Behavior | Result |
| --- | --- |
| Route header stacking | Pass on rendered routes; not assessable on blank routes. |
| Module chip wrapping | Pass on rendered routes. |
| Action-bar wrapping | Pass on rendered routes. |
| Mobile table/card behavior | Pass on rendered routes; no page-level horizontal overflow detected. |
| Modal body scroll | Pass for GL/AP representative modals; other modal probes require follow-up. |
| Workflow panel readability | Pass on rendered routes; failed lazy routes block cash/report/audit assessment. |
| Planning/report/export cards | Budget, Forecast, and Exports render; Reporting fails. |
| Admin/audit table usability | Administration renders; Audit Log fails. |
| No horizontal page overflow | Pass for captured rendered routes. |

## Performance/Lazy-Route QA Summary

The production build still passes under Vite 8.0.16 and emits lazy chunks without the previous Vite large chunk warning. However, browser QA found runtime failures in three lazy route modules. This means build and HTTP smoke are insufficient evidence for deployment readiness until rendered lazy-route QA is rerun after remediation.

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
| Browser/CDP route QA | Failed on 3 rendered routes and 6 modal probes. |

`ruff check .` was not run for this QA documentation task; known unrelated ruff/Python/import issues remain carried forward and were not fixed.

## QA Decision

The frontend is mechanically buildable and testable, but rendered QA is not clean. Do not treat ERP as deployment-ready until the blank lazy routes are fixed and the modal-probe follow-ups are either remediated or documented as intentionally gated workflow states.

Recommended next step:

```text
ERP-QA-REMEDIATION-00 - Fix rendered lazy route exceptions and rerun browser QA evidence
```
