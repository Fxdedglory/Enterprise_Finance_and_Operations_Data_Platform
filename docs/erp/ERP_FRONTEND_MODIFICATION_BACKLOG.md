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
| 23 | Dependency remediation for Vite/esbuild audit | `needs_design_decision` | `npm audit` reports 2 high findings; remediation requires explicit package-change scope. |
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
| `ERP-FRONTEND-SEC-00` | Explicit dependency remediation sprint for Vite/esbuild audit findings if Product approves package changes. |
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
| `npm audit --audit-level=high` reports 2 high findings via Vite/esbuild | Blocks a clean frontend security baseline until an approved dependency remediation sprint runs. |
| `ruff check .` reports 3 existing unrelated Python/import issues | Blocks a fully clean ruff baseline; not fixed in frontend docs scope. |
| Manual browser DOM QA remains pending | Route fallback smoke passes, but click flows, modal rendering, console health, and responsive visual states still need manual or approved automation evidence. |
| `erp.teemails.com` hosting/DNS/TLS/approvals missing | ERP launch action must remain disabled in the site-wide launcher. |
| Protected untracked `erp_data_expansion_result.md` | Must remain unmodified and unstaged unless explicitly scoped later. |
