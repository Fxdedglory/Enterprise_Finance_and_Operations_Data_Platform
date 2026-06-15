# ERP Release Readiness

Date: 2026-06-14

Status: RC1 Automated/Fallback QA Passed; Manual Browser DOM QA Pending; Product Owner tag decision required.

Manual Browser QA Results: Pending in `docs/erp/ERP_MANUAL_BROWSER_QA_RESULTS.md`.

## Release Scope

ERP-16-01 is not a new business workflow sprint. It hardens the completed ERP-00 through ERP-15-02 platform for an internal release candidate by verifying preview and commit safety, RBAC enforcement, audit compatibility, configuration resolver behavior, numbering idempotency, report read-only behavior, subledger posting integrity, financial close readiness, analytics/data quality readiness, frontend build stability, and source-control hygiene.

## Completed Capability Map

| Area | Completed capability status |
| --- | --- |
| General Ledger | Chart of Accounts, Fiscal Periods, Journal Entries, Trial Balance, GL Detail, Journal Register, Financial Statements, Financial Close Dashboard, and Subledger Posting are implemented. |
| Procurement/AP | Vendors, Purchase Requisitions, Purchase Orders, Receiving, AP Invoices, Payment Runs, AP Aging, and Vendor Balances are implemented. |
| Inventory | Items, Warehouses, Inventory Transactions, Stock Balances, Cycle Counts, and Inventory Valuation are implemented. |
| Accounts Receivable | Customers, AR Invoices, Cash Receipts, AR Aging, and Customer Balances are implemented. |
| Fixed Assets | Asset Register, Acquisitions, Depreciation, Transfers, Disposals, and Fixed Asset reports are implemented. |
| Cash | Bank Accounts, Cash Ledger, Cash Position, Bank Statements, Bank Reconciliation, and Bank Reconciliation Status are implemented. |
| Planning | Budget Versions, Budget Lines, Budget vs Actual, Forecast Versions, Forecast Lines, Forecast Assumptions, and Forecast vs Budget/Actual are implemented. |
| Administration | ERP Config, RBAC Matrix, Audit Log, Analytics Readiness, Accounting Configuration Diagnostics, Accounting Configuration Remediation, and Configuration Resolvers are implemented. |
| Simulator | Existing source-system simulator routes and generated-data behavior remain in scope and must continue to pass validation. |

## Critical Regression Areas

- Preview endpoints must remain non-mutating.
- Commit endpoints must require `X-Confirm-Generation: true`.
- Auditor and other read-only roles must be blocked from mutating workflows.
- Default local-dev role behavior must remain compatible with existing workflows.
- Resolver and report GET endpoints must remain read-only and non-auditing.
- Numbering sequence previews and failed commits must not increment sequence state.
- Successful generated-number commits must increment sequence state exactly once.
- Manual document-number overrides must remain supported with duplicate checks.
- Subledger duplicate posting prevention must continue to protect source documents.
- Financial Close must block final close when hard blockers exist, and closed-period posting guards must still work.
- Audit Log must tolerate older events that do not include newer role and permission metadata.
- Analytics Readiness data-quality checks must handle header-only files and practical orphan records.
- Frontend route imports and build output must remain stable.
- Preflight source-control guardrails must remain clean.

## Automated Evidence

ERP-16-01 adds `tests/test_erp_release_regression.py` as a cross-cutting release regression suite. It verifies representative API smoke GETs, non-auditing reports and resolvers, RBAC denial for mutating attempts, local-dev System Admin compatibility, numbering idempotency, manual document numbers, subledger duplicate prevention, posted subledger journal visibility in reports, financial close hard blockers, closed-period posting guards, audit schema compatibility, and Analytics Readiness data-quality behavior.

The release-candidate gate remains the full repository validation stack:

```powershell
.\.venv\Scripts\python.exe scripts\preflight_check.py
.\.venv\Scripts\python.exe -m pytest
npm --prefix app/frontend run build
git diff --check
git diff --cached --check
```

Ruff should also be run against changed backend and test files when available.

## RC Acceptance Criteria

- No open P0 or P1 defects.
- Any P2 or P3 findings are documented in `docs/erp/ERP_RC_DEFECT_LOG.md`.
- Preflight passes.
- Full pytest passes.
- Frontend build passes.
- `git diff --check` passes.
- `git diff --cached --check` passes before commit.
- Ruff passes against changed backend/test files when the tool is available.
- `erp_data_expansion_result.md` remains unmodified and unstaged.
- No Docker, Docker Compose, uv, Kubernetes, AKS, Helm, container deployment, downstream warehouse, BI, or unrelated integration artifacts are introduced.

## Known Non-Blocking Warnings

| Warning | Status | RC decision |
| --- | --- | --- |
| Vite large chunk-size warning during frontend build | Known existing build warning | Non-blocking P3. Keep documented; consider targeted route-level splitting in a future UI performance sprint. |
| Starlette TestClient deprecation warning during pytest | Known existing test dependency warning | Non-blocking P3. Keep documented; address during future FastAPI/Starlette/httpx compatibility maintenance. |

## Open Defects

No open P0, P1, or P2 defects are known after ERP-16-02 browser smoke fallback execution. Non-blocking P3 warnings are tracked in `docs/erp/ERP_RC_DEFECT_LOG.md`.

## ERP-16-02 Browser Smoke Evidence

ERP-16-02 executed the browser smoke plan using the strongest available repository-consistent fallback because no browser automation tooling exists in the project.

Evidence:

- Frontend build passed with the existing Vite chunk-size warning.
- Local FastAPI/Uvicorn served the built SPA from `app/frontend/dist`.
- 16 primary SPA routes returned HTTP 200 with the built app shell and no raw JSON response.
- 2 built frontend assets returned HTTP 200.
- 32 representative ERP API GET endpoints returned expected status codes.
- 3 RBAC smoke checks returned expected allow/deny responses.
- No P0/P1/P2 defects were found.
- No code remediation was required.
- Screenshots were not captured because no browser automation tooling exists and binary screenshot artifacts are not an established committed repository artifact.

Manual browser DOM checks still remain for click navigation, table/card rendering, modal opening, preview rendering, validation display, browser console inspection, and responsive overflow review. These are documented in `docs/erp/ERP_BROWSER_SMOKE_RESULTS.md`.

## Release Decision

ERP-16-03 closes the RC1 handoff package when the validation commands above pass and no P0/P1 defects are present. RC1 remains appropriate for internal handoff as automated/fallback-QA-passed, but it is not a fully manually accepted UI release until `docs/erp/ERP_MANUAL_BROWSER_QA_CHECKLIST.md` is executed.

## ERP-16-03 RC1 Closure Package

ERP-16-03 adds the RC1 closure and handoff package:

- `docs/erp/ERP_RC1_CLOSURE_REPORT.md`
- `docs/erp/ERP_RC1_RELEASE_NOTES.md`
- `docs/erp/ERP_RC1_HANDOFF_CHECKLIST.md`
- `docs/erp/ERP_DEPLOYMENT_READINESS.md`
- `docs/erp/ERP_ROLLBACK_PLAN.md`
- `docs/erp/ERP_MANUAL_BROWSER_QA_CHECKLIST.md`

The closure package documents release scope, validation evidence, deployment assumptions, known warnings, rollback guidance, source-control hygiene, manual QA requirements, and recommended future tag commands. No tag is created by ERP-16-03.

## ERP-16-04 Final Acceptance Gate

ERP-16-04 adds `docs/erp/ERP_RC1_FINAL_ACCEPTANCE_GATE.md` for Product Owner tag-readiness review.

Current gate status:

- Automated/fallback QA passed.
- Browser smoke fallback passed.
- Manual browser DOM QA remains pending.
- No open P0/P1/P2 defects are documented.
- Known P3 warnings remain Vite chunk-size and Starlette TestClient deprecation warnings.
- Product Owner approval is required before creating `erp-rc1`.
- No tag is created by ERP-16-04.

Product Owner decision options:

- Approve RC1 tag after manual browser QA.
- Approve RC1 tag with manual browser QA pending.
- Hold RC1 for remediation.

## ERP-16-05 Manual Browser QA Results

ERP-16-05 adds `docs/erp/ERP_MANUAL_BROWSER_QA_RESULTS.md`.

Manual browser QA evidence status:

- No signed manual browser DOM QA evidence is available in the repository.
- Route-level manual checks are recorded as Not Tested, not Pass.
- RC1 status remains Automated/Fallback QA Passed; Manual Browser DOM QA Pending.
- No new P0/P1/P2 defects are documented from manual QA because no manual QA execution evidence was available.
- Product Owner manual browser QA remains required before full manual UI acceptance.
- No git tag is created by ERP-16-05.
