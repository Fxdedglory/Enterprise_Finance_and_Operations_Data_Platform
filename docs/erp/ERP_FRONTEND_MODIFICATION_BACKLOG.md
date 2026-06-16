# ERP Frontend Modification Backlog

Task: `ERP-FRONTEND-MOD-00`
Date: 2026-06-15
Status: recommended backlog for future ERP frontend implementation sprints

## Classification

| Class | Meaning |
| --- | --- |
| `safe_now` | Frontend-only, preserves route/API contracts, suitable for the next sprint. |
| `needs_backend_contract` | Requires API, persistence, workflow, or schema agreement before UI implementation. |
| `needs_design_decision` | Requires product/design decision before implementation. |
| `needs_auth_or_deployment_approval` | Requires approved auth, hosting, DNS, TLS, environment, or production launch decision. |
| `blocked_by_dirty_worktree` | Must not depend on protected local/untracked files or unrelated dirty state. |
| `defer` | Valuable later, but not needed for the next frontend polish sprint. |

## Prioritized Backlog

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Route heading and module context pass | `safe_now` | Add consistent route eyebrow, module purpose, readiness, and workflow boundary copy. |
| 2 | Sidebar and simulator boundary polish | `safe_now` | Keep all routes visible; clarify ERP module vs legacy simulator sections. |
| 3 | Dense table usability pass | `safe_now` | Improve scroll affordances, mobile behavior, cell wrapping, action alignment, and table notes. |
| 4 | Status badge vocabulary alignment | `safe_now` | Normalize status token handling across `App.jsx` and module files without adding statuses. |
| 5 | Modal copy and preview summary consistency | `safe_now` | Standardize Preview -> Commit headings, validation summaries, and dependency messages. |
| 6 | GL page refinement | `safe_now` | Improve Chart of Accounts, Fiscal Periods, and Journal Entries scan hierarchy. |
| 7 | Subledger Posting workbench refinement | `safe_now` | Clarify eligible/skipped/linked source states, setup readiness, and exception severity. |
| 8 | Cash Management route polish | `safe_now` | Improve bank account, cash ledger, statement, reconciliation, and cash position grouping. |
| 9 | AP route polish | `safe_now` | Clarify vendor eligibility, invoice matching, payment run stages, and cash impact previews. |
| 10 | AR route polish | `safe_now` | Clarify customer eligibility, credit hold, invoice totals, cash application, and open balance states. |
| 11 | Procurement route polish | `safe_now` | Improve requisition, PO, receiving, conversion, and remaining quantity readability. |
| 12 | Inventory route polish | `safe_now` | Improve item/warehouse actions, stock warnings, transaction line grids, and cycle count states. |
| 13 | Fixed Assets route polish | `safe_now` | Improve capitalization, depreciation, transfer, disposal, book value, and approval-state hierarchy. |
| 14 | Financial Reporting route polish | `safe_now` | Tighten report tabs/filters, close dashboard state, statement basis notes, and empty states. |
| 15 | Budget Management route polish | `safe_now` | Improve budget version/line states, Budget vs Actual filters, and variance labels. |
| 16 | Forecast Management route polish | `safe_now` | Improve forecast version/line/assumption states and variance report labels. |
| 17 | ERP Administration organization pass | `safe_now` | Visually separate configuration, RBAC, analytics readiness, diagnostics, remediation, and resolver areas. |
| 18 | Audit Log usability pass | `safe_now` | Improve filter grouping, empty states, authorization labels, and event scanability. |
| 19 | Export and simulator page copy review | `safe_now` | Clarify simulator operations and generated-data write behavior without hiding controls. |
| 20 | Deployment/launch-disabled messaging | `needs_design_decision` | Add in-app wording only after Product decides exact launch-gating copy. |
| 21 | Mobile compact card alternatives for very wide tables | `needs_design_decision` | Current tables can scroll; converting dense finance tables to mobile cards needs approved pattern. |
| 22 | Browser screenshot/visual-regression workflow | `needs_design_decision` | Existing repo has no browser automation or committed screenshot policy. |
| 23 | Dependency remediation for Vite/esbuild audit | `safe_now` | Completed by `ERP-FRONTEND-SEC-00`; Vite and plugin-react were updated and `npm audit --audit-level=high` now reports 0 vulnerabilities. |
| 24 | Production SSO/RBAC/session UI | `needs_auth_or_deployment_approval` | Local header role switcher is not production identity. |
| 25 | Activate `https://erp.teemails.com` launcher behavior | `needs_auth_or_deployment_approval` | Requires hosting, DNS, TLS, health checks, environment/persistence approval, and signoff. |
| 26 | Durable production persistence/environment status controls | `needs_backend_contract` | Requires approved persistence/environment contract and production health endpoints. |
| 27 | New ERP detail routes or drill-down tabs | `needs_backend_contract` | Requires route/API/product contract for record detail surfaces. |
| 28 | Backend workflow changes for unsupported actions | `needs_backend_contract` | Out of frontend polish scope. |
| 29 | Split `App.jsx` into route modules | `defer` | Valuable maintainability and code-splitting work, but broad before UI polish stabilizes. |
| 30 | Route-level dynamic imports/code splitting | `defer` | Build passes but warns on 979.00 kB JS chunk; consider after route modularization. |
| 31 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local file; not part of committed frontend baseline. |

## Recommended Sprint Sequence

| Sprint | Recommended scope |
| --- | --- |
| `ERP-FE-01` | Route-level refinement and dense module usability polish: headings, navigation, tables, statuses, modals, empty/loading/error states. |
| `ERP-FE-02` | Mobile dense-route interaction pass after product decides compact table/card behavior. |
| `ERP-FE-03` | Workflow modal consistency across GL, subledger, AP, AR, procurement, inventory, fixed assets, cash, budget, forecast, and admin. |
| `ERP-FE-04` | Administration, Analytics Readiness, Accounting Configuration Diagnostics, resolver, RBAC, and audit-log usability hardening. |
| `ERP-FE-05` | Financial reporting and close package polish across statements, reports, filters, and close evidence. |
| `ERP-FRONTEND-SEC-00` | Completed targeted Vite/plugin-react remediation for npm audit high findings. |
| `ERP-QA-01` | Browser automation or manual screenshot evidence workflow if Product approves tooling and artifact policy. |
| `ERP-CONTRACT-01` | Backend/product contract pass for record detail routes, production persistence/environment signals, and any new workflow actions. |
| `ERP-LAUNCH-01` | Hosting, DNS, TLS, CORS/session, persistence, health-check, and launch-link activation after approvals. |

## Recommended ERP-FE-01 Scope

`ERP-FE-01` should be a frontend-only sprint with the following acceptance criteria:

- All current routes remain visible and route-smokeable.
- No production launch links are activated.
- No DNS, deployment, SSO, backend workflow logic, database schema, package, or dependency changes are introduced.
- Existing screenshot-visible and workflow-visible actions remain present.
- Unavailable or gated workflows are labeled with clear operational copy rather than hidden.
- Route headings, table wrappers, modal copy, status badges, and empty/loading/error states become more consistent.
- Preflight, pytest, frontend build, npm audit, startup check, route smoke, ruff where appropriate, and diff checks are rerun and documented.

## Current Blockers To Carry Forward

| Blocker | Impact |
| --- | --- |
| Frontend npm audit high findings | Resolved by `ERP-FRONTEND-SEC-00`; audit now reports 0 vulnerabilities. |
| `ruff check .` reports 3 existing unrelated Python/import issues | Blocks a fully clean ruff baseline; not fixed in frontend docs scope. |
| Manual browser DOM QA remains pending | Route fallback smoke passes, but click flows, modal rendering, console health, and responsive visual states still need manual or approved automation evidence. |
| `erp.teemails.com` hosting/DNS/TLS/approvals missing | ERP launch action must remain disabled in the site-wide launcher. |
| Protected untracked `erp_data_expansion_result.md` | Must remain unmodified and unstaged unless explicitly scoped later. |

## ERP-FE-01 Completion Update

Task: `ERP-FE-01`
Date: 2026-06-15
Status: route-level polish implemented

Completed from this backlog:

| Backlog item | Completion notes |
| --- | --- |
| Route heading and module context pass | Added route group, path, workflow mode, helper text, and launch-disabled boundary copy to the shared topbar. |
| Dense table usability pass | Added shared `table-wrap`, `table-scroll`, and `data-table` treatment for wrapping, scanability, compact tables, and horizontal overflow. |
| Status badge vocabulary alignment | Normalized status token generation across app/module files and added multi-word ERP status styles. |
| Modal copy and preview summary consistency | Added shared modal header, wide modal, preview panel, preview grid, selector list, and validation-list styling. |
| Budget Management route polish | Improved shared form, action-bar, status, table, and responsive behavior used by the route. |
| Forecast Management route polish | Improved shared form, action-bar, status, table, and responsive behavior used by the route. |
| Subledger Posting workbench refinement | Added shared module hero, metric cards, table, action, modal, and selector styling. |
| ERP Administration organization pass | Added shared diagnostics/admin table, metric, action, status, and preview styling. |
| Audit Log usability pass | Improved shared route context and dense filter/action styling used by admin/audit surfaces. |

Remaining recommended backlog after `ERP-FE-01`:

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Mobile dense-route interaction pass | `needs_design_decision` | Decide whether wide finance/planning tables should remain horizontal-scroll tables or gain compact card/summary alternatives. |
| 2 | Workflow modal deep consistency pass | `safe_now` | Review each module modal title, confirmation language, validation ordering, and preview summary content now that the shared shell is aligned. |
| 3 | Route modularization and code splitting | `defer` | Vite build passes, but the large JS chunk warning remains at 986.75 kB; dedicate `ERP-FE-PERF` to safe dynamic imports. |
| 4 | Browser DOM QA or screenshot evidence workflow | `needs_design_decision` | Route smoke passes, but click/modal/responsive browser evidence still needs approved tooling or manual QA artifact policy. |
| 5 | Production SSO/RBAC/session UI | `needs_auth_or_deployment_approval` | Local role headers remain a simulation; production identity requires a separate approved architecture. |
| 6 | Activate `https://erp.teemails.com` launcher behavior | `needs_auth_or_deployment_approval` | Still blocked by hosting, DNS, TLS, health checks, environment/persistence approval, and Product/Security/Ops signoff. |
| 7 | Durable production persistence/environment status controls | `needs_backend_contract` | Requires approved production environment and persistence contract. |
| 8 | Fix unrelated ruff/Python/import baseline issues | `defer` | Existing issues are outside frontend scope but still block a fully clean ruff baseline. |
| 9 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local evidence file remains out of scope. |

Recommended next sprint:

```text
ERP-FE-02 - Mobile dense-route interaction and compact table/card decision
```

Alternative next sprint:

```text
ERP-FE-PERF - Chunk-size review and route-level code splitting
```

## ERP-FE-02 Completion Update

Task: `ERP-FE-02`
Date: 2026-06-15
Status: mobile dense-route polish implemented

Completed from this backlog:

| Backlog item | Completion notes |
| --- | --- |
| Mobile dense-route interaction pass | Added narrow-screen route/header wrapping, table card behavior, action wrapping, and modal scrolling improvements. |
| Mobile compact card alternatives for very wide tables | Implemented a safe CSS-driven labeled table-card pattern under 720px while preserving all columns and actions. |
| Planning/report/export mobile clarity | Metric, snapshot, readiness, module, and preview grids collapse predictably; report/filter controls inherit mobile wrapping. |
| Admin/RBAC/audit mobile clarity | Admin, diagnostics, audit, and RBAC surfaces inherit labeled mobile table cards and action/filter wrapping. |
| Modal mobile usability | Workflow modal headers and action footers stay understandable in bounded mobile scrolling contexts. |

Remaining recommended backlog after `ERP-FE-02`:

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Route modularization and code splitting | `defer` | Vite build passes, but the large JS chunk warning remains at 987.51 kB; dedicate `ERP-FE-PERF` to safe dynamic imports. |
| 2 | Workflow modal deep consistency pass | `safe_now` | Review each module modal title, confirmation language, validation ordering, and preview summary content after mobile shell/table polish. |
| 3 | Browser DOM QA or screenshot evidence workflow | `needs_design_decision` | Route smoke passes, but browser screenshot/click evidence still needs approved tooling or manual artifact policy. |
| 4 | Production SSO/RBAC/session UI | `needs_auth_or_deployment_approval` | Local role headers remain a simulation; production identity requires a separate approved architecture. |
| 5 | Activate `https://erp.teemails.com` launcher behavior | `needs_auth_or_deployment_approval` | Still blocked by hosting, DNS, TLS, health checks, environment/persistence approval, and Product/Security/Ops signoff. |
| 6 | Durable production persistence/environment status controls | `needs_backend_contract` | Requires approved production environment and persistence contract. |
| 7 | Fix unrelated ruff/Python/import baseline issues | `defer` | Existing issues are outside frontend scope but still block a fully clean ruff baseline. |
| 8 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local evidence file remains out of scope. |

Recommended next sprint:

```text
ERP-FE-PERF - Chunk-size review and route-level code splitting
```

## ERP-FE-PERF-00 Completion Update

Task: `ERP-FE-PERF-00`
Date: 2026-06-15
Status: safe partial performance improvement implemented

Completed from this backlog:

| Backlog item | Completion notes |
| --- | --- |
| Route-level dynamic imports/code splitting | Added `React.lazy` splitting for separate route/module files imported by `App.jsx`. |
| Chunk-size review | Captured before/after chunk inventory and documented remaining main-bundle contributors. |
| Route smoke after performance change | Vite preview route smoke remains required for all ERP and simulator routes. |

Chunk-size result:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Largest JS chunk | 987.51 kB | 825.19 kB | -162.32 kB |
| Largest JS gzip | 189.68 kB | 161.24 kB | -28.44 kB |

Remaining recommended backlog after `ERP-FE-PERF-00`:

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Split large in-file `App.jsx` route components into route modules | `defer` | Needed to further reduce the 825.19 kB root chunk; broader because route components share state, handlers, constants, and helpers. |
| 2 | Workflow modal deep consistency pass | `safe_now` | Review each module modal title, confirmation language, validation ordering, and preview summary content after performance split stabilizes. |
| 3 | Browser DOM QA or screenshot evidence workflow | `needs_design_decision` | Route smoke passes, but browser screenshot/click evidence still needs approved tooling or manual artifact policy. |
| 4 | Production SSO/RBAC/session UI | `needs_auth_or_deployment_approval` | Local role headers remain a simulation; production identity requires a separate approved architecture. |
| 5 | Activate `https://erp.teemails.com` launcher behavior | `needs_auth_or_deployment_approval` | Still blocked by hosting, DNS, TLS, health checks, environment/persistence approval, and Product/Security/Ops signoff. |
| 6 | Durable production persistence/environment status controls | `needs_backend_contract` | Requires approved production environment and persistence contract. |
| 7 | Fix unrelated ruff/Python/import baseline issues | `defer` | Existing issues are outside frontend scope but still block a fully clean ruff baseline. |
| 8 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local evidence file remains out of scope. |

Recommended next performance sprint:

```text
ERP-FE-PERF-01 - Split large in-file App.jsx route components into lazy route modules
```

## ERP-FE-PERF-01 Completion Update

Task: `ERP-FE-PERF-01`
Date: 2026-06-15
Status: safe route module extraction implemented

Completed from this backlog:

| Backlog item | Completion notes |
| --- | --- |
| Split large in-file `App.jsx` route components into route modules | Extracted `FinancialReportingPage` into `app/frontend/src/FinancialReportingPage.jsx` and lazy-loaded `/reporting`. |
| Chunk-size review | Captured before/after build metrics and documented remaining large root-bundle contributors. |
| Preserve package/backend boundaries | Package files, backend workflow logic, database schema, API contracts, deployment, DNS, and launch links were not changed. |

Chunk-size result:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Largest JS chunk | 825.19 kB | 718.69 kB | -106.50 kB |
| Largest JS gzip | 161.24 kB | 148.03 kB | -13.21 kB |

Remaining recommended backlog after `ERP-FE-PERF-01`:

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Extract `InventoryPage` into a lazy route module | `safe_now` | High bundle value, but requires careful handling of item, warehouse, transaction, stock balance, and cycle count modal/editor helpers. |
| 2 | Extract `FixedAssetsPage` into a lazy route module | `safe_now` | High bundle value, but requires careful handling of asset, depreciation, transfer, disposal, and account-field helpers. |
| 3 | Consider Administration/Audit route split | `defer` | Lower bundle impact than Inventory/Fixed Assets; useful after larger operational modules are split. |
| 4 | Workflow modal deep consistency pass | `safe_now` | Review each module modal title, confirmation language, validation ordering, and preview summary content after performance splits stabilize. |
| 5 | Browser DOM QA or screenshot evidence workflow | `needs_design_decision` | Route smoke passes, but browser screenshot/click evidence still needs approved tooling or manual artifact policy. |
| 6 | Production SSO/RBAC/session UI | `needs_auth_or_deployment_approval` | Local role headers remain a simulation; production identity requires a separate approved architecture. |
| 7 | Activate `https://erp.teemails.com` launcher behavior | `needs_auth_or_deployment_approval` | Still blocked by hosting, DNS, TLS, health checks, environment/persistence approval, and Product/Security/Ops signoff. |
| 8 | Durable production persistence/environment status controls | `needs_backend_contract` | Requires approved production environment and persistence contract. |
| 9 | Fix unrelated ruff/Python/import baseline issues | `defer` | Existing issues are outside frontend scope but still block a fully clean ruff baseline. |
| 10 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local evidence file remains out of scope. |

Recommended next performance sprint:

```text
ERP-FE-PERF-02 - Split Inventory and Fixed Assets route modules
```

## ERP-FE-PERF-02 Completion Update

Task: `ERP-FE-PERF-02`
Date: 2026-06-15
Status: safe route module extraction implemented

Completed from this backlog:

| Backlog item | Completion notes |
| --- | --- |
| Extract `InventoryPage` into a lazy route module | Extracted transactional Inventory into `app/frontend/src/InventoryPage.jsx` while preserving state/callback ownership in `App.jsx`. |
| Extract `FixedAssetsPage` into a lazy route module | Extracted Fixed Assets into `app/frontend/src/FixedAssetsPage.jsx` while preserving state/callback ownership in `App.jsx`. |
| Chunk-size review | Captured before/after build metrics and documented remaining large root-bundle contributors. |
| Preserve package/backend boundaries | Package files, backend workflow logic, database schema, API contracts, deployment, DNS, and launch links were not changed. |

Chunk-size result:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Largest JS chunk | 718.69 kB | 611.23 kB | -107.46 kB |
| Largest JS gzip | 148.03 kB | 132.95 kB | -15.08 kB |

Remaining recommended backlog after `ERP-FE-PERF-02`:

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Extract `CashManagementPage` into a lazy route module | `safe_now` | High remaining bundle value; keep existing `BankReconciliationWorkflow` lazy chunks and preserve cash/report callback ownership. |
| 2 | Extract `ProcurementPage` into a lazy route module | `safe_now` | Moderate/high bundle value; isolate requisition, purchase order, and receipt renderers without changing workflow callbacks. |
| 3 | Consider Administration/Audit route split | `defer` | Lower bundle impact than Cash/Procurement; useful after larger operational modules are split. |
| 4 | Consider AP/AR/GL route split | `defer` | Smaller than Inventory/Fixed Assets but still contributes to the 611.23 kB root bundle. |
| 5 | Browser DOM QA or screenshot evidence workflow | `needs_design_decision` | Route smoke passes, but browser screenshot/click evidence still needs approved tooling or manual artifact policy. |
| 6 | Production SSO/RBAC/session UI | `needs_auth_or_deployment_approval` | Local role headers remain a simulation; production identity requires a separate approved architecture. |
| 7 | Activate `https://erp.teemails.com` launcher behavior | `needs_auth_or_deployment_approval` | Still blocked by hosting, DNS, TLS, health checks, environment/persistence approval, and Product/Security/Ops signoff. |
| 8 | Durable production persistence/environment status controls | `needs_backend_contract` | Requires approved production environment and persistence contract. |
| 9 | Fix unrelated ruff/Python/import baseline issues | `defer` | Existing issues are outside frontend scope but still block a fully clean ruff baseline. |
| 10 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local evidence file remains out of scope. |

Recommended next performance sprint:

```text
ERP-FE-PERF-03 - Split Cash Management and Procurement route modules
```

## ERP-FE-PERF-03 Completion Update

Task: `ERP-FE-PERF-03`
Date: 2026-06-15
Status: safe route module extraction implemented

Completed from this backlog:

| Backlog item | Completion notes |
| --- | --- |
| Extract `CashManagementPage` into a lazy route module | Extracted Cash Management into `app/frontend/src/CashManagementPage.jsx` while preserving state/callback ownership in `App.jsx` and the existing bank workflow lazy split. |
| Extract `ProcurementPage` into a lazy route module | Extracted Procurement into `app/frontend/src/ProcurementPage.jsx` while preserving state/callback ownership in `App.jsx`. |
| Chunk-size review | Captured before/after build metrics and documented remaining large root-bundle contributors. |
| Preserve package/backend boundaries | Package files, backend workflow logic, database schema, API contracts, deployment, DNS, and launch links were not changed. |

Chunk-size result:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Largest JS chunk | 611.23 kB | 545.63 kB | -65.60 kB |
| Largest JS gzip | 132.95 kB | 123.75 kB | -9.20 kB |

Remaining recommended backlog after `ERP-FE-PERF-03`:

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Extract Accounts Payable route module | `safe_now` | Remaining finance route; include route-local AP invoice/payment modal renderers if dependency boundaries stay clean. |
| 2 | Extract Accounts Receivable route module | `safe_now` | Remaining finance route; include route-local customer, AR invoice, and cash receipt modal renderers if dependency boundaries stay clean. |
| 3 | Extract General Ledger route module | `safe_now` | Smaller route but useful for crossing the 500 kB Vite threshold. |
| 4 | Extract Administration/Audit route modules | `safe_now` | Useful if AP/AR/GL do not fully eliminate the warning; analytics/diagnostics helpers need careful inventory. |
| 5 | Consider simulator route split | `defer` | Simulator pages are smaller but may be useful after operational route modules are extracted. |
| 6 | Browser DOM QA or screenshot evidence workflow | `needs_design_decision` | Route smoke passes, but browser screenshot/click evidence still needs approved tooling or manual artifact policy. |
| 7 | Production SSO/RBAC/session UI | `needs_auth_or_deployment_approval` | Local role headers remain a simulation; production identity requires a separate approved architecture. |
| 8 | Activate `https://erp.teemails.com` launcher behavior | `needs_auth_or_deployment_approval` | Still blocked by hosting, DNS, TLS, health checks, environment/persistence approval, and Product/Security/Ops signoff. |
| 9 | Durable production persistence/environment status controls | `needs_backend_contract` | Requires approved production environment and persistence contract. |
| 10 | Fix unrelated ruff/Python/import baseline issues | `defer` | Existing issues are outside frontend scope but still block a fully clean ruff baseline. |
| 11 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local evidence file remains out of scope. |

Recommended next performance sprint:

```text
ERP-FE-PERF-04 - Split AP, AR, General Ledger, and Administration/Audit route modules
```

## ERP-FE-PERF-04 Completion Update

Task: `ERP-FE-PERF-04`
Date: 2026-06-15
Status: safe route module extraction implemented

Completed from this backlog:

| Backlog item | Completion notes |
| --- | --- |
| Extract Accounts Payable route module | Extracted AP into `app/frontend/src/AccountsPayablePage.jsx` while preserving state/callback ownership in `App.jsx`. |
| Extract Accounts Receivable route module | Extracted AR into `app/frontend/src/AccountsReceivablePage.jsx` while preserving state/callback ownership in `App.jsx`. |
| Extract General Ledger route module | Extracted GL into `app/frontend/src/GeneralLedgerPage.jsx` while preserving chart account, fiscal period, and journal callbacks in `App.jsx`. |
| Extract Administration/Audit route modules | Extracted Administration and Audit Log into lazy route modules while preserving RBAC, analytics, diagnostics, and audit behavior. |
| Chunk-size review | Captured before/after build metrics and documented warning elimination. |
| Preserve package/backend boundaries | Package files, backend workflow logic, database schema, API contracts, deployment, DNS, and launch links were not changed. |

Chunk-size result:

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Largest JS chunk | 545.63 kB | 388.70 kB | -156.93 kB |
| Largest JS gzip | 123.75 kB | 102.19 kB | -21.56 kB |

Remaining recommended backlog after `ERP-FE-PERF-04`:

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Monitor future bundle growth | `safe_now` | The Vite warning is eliminated; add simulator route splitting only if warning returns or route evidence shows user-facing latency. |
| 2 | Browser DOM QA or screenshot evidence workflow | `needs_design_decision` | Route smoke passes, but browser screenshot/click evidence still needs approved tooling or manual artifact policy. |
| 3 | Production SSO/RBAC/session UI | `needs_auth_or_deployment_approval` | Local role headers remain a simulation; production identity requires a separate approved architecture. |
| 4 | Activate `https://erp.teemails.com` launcher behavior | `needs_auth_or_deployment_approval` | Still blocked by hosting, DNS, TLS, health checks, environment/persistence approval, and Product/Security/Ops signoff. |
| 5 | Durable production persistence/environment status controls | `needs_backend_contract` | Requires approved production environment and persistence contract. |
| 6 | Fix unrelated ruff/Python/import baseline issues | `defer` | Existing issues are outside frontend scope but still block a fully clean ruff baseline. |
| 7 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local evidence file remains out of scope. |

Recommended next step:

```text
ERP frontend route split performance track can pause; proceed to visual QA evidence, deployment provisioning, or site-wide follow-up when approved.
```

## ERP-FRONTEND-QA-00 Backlog Update

Task: `ERP-FRONTEND-QA-00`
Date: 2026-06-15 local / 2026-06-16 UTC evidence capture
Status: QA evidence captured; remediation required

Completed from the backlog:

| Backlog item | Completion notes |
| --- | --- |
| Browser DOM QA or screenshot evidence workflow | Completed with installed Chrome through CDP, without adding Playwright or other browser dependencies. |
| Screenshot evidence index | Added `docs/erp/ERP_FRONTEND_SCREENSHOT_EVIDENCE_INDEX.md`; generated local screenshots are under `metadata/visual_audit/erp/frontend_qa/current/`. |
| Route matrix | Added `docs/erp/ERP_FRONTEND_QA_ROUTE_MATRIX.md` for all 26 requested routes. |
| Manual browser QA checklist | Added `docs/erp/ERP_FRONTEND_MANUAL_BROWSER_QA.md` with the 20 requested QA areas. |

New or updated backlog:

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Fix blank Cash Management lazy route | `safe_now` | Browser QA found `ReferenceError: vendorCurrencies is not defined` in `CashManagementPage.jsx`; route blanks across desktop/tablet/mobile. |
| 2 | Fix blank Financial Reporting lazy route | `safe_now` | Browser QA found `ReferenceError: vendorCurrencies is not defined` in `FinancialReportingPage.jsx`; route blanks across desktop/tablet/mobile. |
| 3 | Fix blank Audit Log lazy route | `safe_now` | Browser QA found `ReferenceError: CheckCircle2 is not defined` in `AuditLogPage.jsx`; route blanks across desktop/tablet/mobile. |
| 4 | Reconcile workflow modal probe labels/states | `safe_now` | GL and AP representative modals pass; Subledger, AR, Procurement, Inventory, Budget, and Admin probes require review. |
| 5 | Rerun browser/CDP route QA after remediation | `safe_now` | Build and HTTP route smoke pass, but rendered browser evidence must be clean before deployment readiness. |
| 6 | Commit or archive screenshot binaries only after artifact policy decision | `needs_design_decision` | Current screenshots are local generated evidence and were not staged. |
| 7 | Activate `https://erp.teemails.com` launcher behavior | `needs_auth_or_deployment_approval` | Still blocked by hosting, DNS, TLS, health checks, environment/persistence approval, and Product/Security/Ops signoff. |
| 8 | Fix unrelated ruff/Python/import baseline issues | `defer` | Existing unrelated issues remain outside this frontend QA evidence task. |
| 9 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local evidence file remains out of scope. |

Recommended next step:

```text
ERP-QA-REMEDIATION-00 - Completed rendered lazy route exception remediation
```

## ERP-QA-REMEDIATION-00 Backlog Update

Task: `ERP-QA-REMEDIATION-00`
Date: 2026-06-16
Status: rendered route remediation complete; workflow probe follow-up superseded by `ERP-QA-REMEDIATION-01`

Completed from the backlog:

| Backlog item | Completion notes |
| --- | --- |
| Fix blank Cash Management lazy route | Fixed by passing `vendorCurrencies` from `App.jsx` into `CashManagementPage.jsx`. |
| Fix blank Financial Reporting lazy route | Fixed by localizing static report filter option lists in `FinancialReportingPage.jsx`. |
| Fix blank Audit Log lazy route | Fixed by importing `CheckCircle2` in `AuditLogPage.jsx`. |
| Rerun browser/CDP route QA after remediation | Focused QA passed 9 route/viewport checks; full rendered QA passed 78 route/viewport checks with 0 route failures and 0 console events. |
| Fix inventory modal runtime exception | Fixed by localizing inventory option lists in `InventoryPage.jsx`; prior `itemTypes` ReferenceError no longer appears in full QA. |

Remaining backlog:

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | Reconcile remaining workflow modal probe labels/states | `safe_now` | Completed by `ERP-QA-REMEDIATION-01`; Subledger is intentionally gated and AR/Procurement/Budget/Admin modal probes pass. |
| 2 | Commit or archive screenshot binaries only after artifact policy decision | `needs_design_decision` | Current screenshots are local generated evidence and were not staged. |
| 3 | Activate `https://erp.teemails.com` launcher behavior | `needs_auth_or_deployment_approval` | Still blocked by hosting, DNS, TLS, health checks, environment/persistence approval, and Product/Security/Ops signoff. |
| 4 | Fix unrelated ruff/Python/import baseline issues | `defer` | Existing unrelated issues remain outside this frontend QA remediation task. |
| 5 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local evidence file remains out of scope. |

Recommended next step:

```text
ERP-QA-REMEDIATION-01 - Completed workflow modal probe reconciliation
```

## ERP-QA-REMEDIATION-01 Backlog Update

Task: `ERP-QA-REMEDIATION-01`
Date: 2026-06-16
Status: workflow probe backlog closed

Completed from the backlog:

| Backlog item | Completion notes |
| --- | --- |
| Reconcile remaining workflow modal probe labels/states | Completed. AR, Procurement, Budget, and Admin modal probes pass; Subledger is intentionally gated by source-document state. |
| Add stable workflow probe hooks | Added `data-workflow-probe` metadata and accessible labels for the affected frontend actions. |
| Clarify Admin config create label | Generic per-area `Create` label now reads `Create Config`; RBAC gating remains unchanged. |
| Clarify Subledger gated state | Disabled `Create Posting Run` state now includes visible helper copy when no selectable source documents exist. |
| Rerun rendered workflow QA | Focused and full CDP rendered QA pass with 0 route failures, 0 workflow failures, and 0 console events. |

Remaining backlog:

| Priority | Item | Class | Notes |
| --- | --- | --- | --- |
| 1 | ERP accessibility/focus QA | `safe_now` | Keyboard traversal and focus-return behavior were not fully automated in this task. |
| 2 | Screenshot artifact policy | `needs_design_decision` | Generated QA screenshots remain local/untracked evidence. |
| 3 | ERP deployment provisioning | `needs_auth_or_deployment_approval` | Still blocked by deployment approvals, hosting/DNS/TLS/environment decisions, and production persistence signoff. |
| 4 | Fix unrelated ruff/Python/import baseline issues | `defer` | Existing unrelated issues remain outside this frontend QA remediation task. |
| 5 | Use or commit `erp_data_expansion_result.md` | `blocked_by_dirty_worktree` | Protected untracked local evidence file remains out of scope. |

Recommended next step:

```text
ERP accessibility/focus QA or ERP deployment provisioning after required Product/Security/Ops approvals
```
