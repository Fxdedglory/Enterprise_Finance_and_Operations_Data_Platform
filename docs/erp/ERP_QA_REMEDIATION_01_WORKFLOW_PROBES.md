# ERP QA Remediation 01 Workflow Probes

Task: `ERP-QA-REMEDIATION-01`
Date: 2026-06-16
Status: workflow probe gaps reconciled; Subledger classified as intentionally gated by data state

## Scope And Boundaries

This task reconciled the five remaining frontend workflow probe gaps from browser QA without deploying ERP, creating DNS records, activating `erp.teemails.com`, modifying other repositories, changing backend workflow logic, changing database schema, adding backend API contracts, weakening RBAC, adding UI libraries, modifying package files, or fixing unrelated ruff/Python/import findings.

`erp_data_expansion_result.md` remained protected, unmodified, unstaged, and uncommitted. Generated QA evidence under `metadata/visual_audit/` remained untracked local evidence and was not staged.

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

## Probe Reconciliation Summary

| Workflow | Prior probe gap | Root cause | Outcome |
| --- | --- | --- | --- |
| Subledger | `Create Posting Run` did not open a modal. | The button exists but is correctly disabled when no unlinked Ready or Skipped source documents are available. The old probe treated that valid data gate as a missing workflow. | Classified as intentionally gated. Added stable probe metadata and visible helper copy explaining the prerequisite. |
| Accounts Receivable | `Create Customer` was reported as not found. | The button and modal were correct; the prior text-only probe was brittle against rendered route timing and below-fold workflow controls. | Added stable probe metadata and accessible label; focused QA opens `Create Customer` with Preview and Commit controls. |
| Procurement | `Create Requisition` was reported as not found. | The button and modal were correct; the prior text-only probe was brittle against rendered route timing and below-fold workflow controls. | Added stable probe metadata and accessible label; focused QA opens `Create Requisition` with Preview and Commit controls. |
| Budget | `Create Version` was reported as not found. | The button and modal were correct; the prior text-only probe was brittle against rendered route timing and below-fold workflow controls. | Added stable probe metadata and accessible label; focused QA opens `Create Budget Version` with Preview and Commit controls. |
| Administration | `Create Config` was reported as not found. | Admin config areas used generic `Create` labels, while the probe expected the shared configuration workflow label. | Changed the visible label to `Create Config`, added stable probe metadata, and preserved role/RBAC gating. Focused QA opens the admin config modal with Preview and Commit controls. |

## Files Changed

| File | Purpose |
| --- | --- |
| `app/frontend/src/SubledgerPostingWorkbenchPage.jsx` | Added stable probe metadata and visible gated-state helper text for disabled posting-run creation. |
| `app/frontend/src/AccountsReceivablePage.jsx` | Added stable probe metadata and accessible label for `Create Customer`. |
| `app/frontend/src/ProcurementPage.jsx` | Added stable probe metadata and accessible label for `Create Requisition`. |
| `app/frontend/src/BudgetManagementPage.jsx` | Added stable probe metadata and accessible label for `Create Version`. |
| `app/frontend/src/AdministrationPage.jsx` | Clarified admin create buttons as `Create Config` and added stable probe metadata/accessibility labels. |

Route paths, backend contracts, request payloads, Preview-to-Commit behavior, `X-Confirm-Generation: true` requirements, RBAC, package files, deployment state, DNS, and launch links were preserved.

## Browser QA Results

Focused evidence:

```text
metadata/visual_audit/erp/qa_remediation_01/current/
```

Focused rendered QA used installed Chrome through CDP, with no Playwright install or new browser dependency.

| Metric | Result |
| --- | --- |
| Routes checked | 5 affected workflow routes |
| Viewports | Desktop, tablet, mobile |
| Route/viewport checks | 15 |
| Workflow probes | 5 |
| Screenshots | 20 |
| Route failures | 0 |
| Workflow failures | 0 |
| Console events | 0 |

Focused workflow result:

| Workflow | Result |
| --- | --- |
| Subledger `Create Posting Run` | Button present and disabled because no selectable source documents exist; helper text is visible. |
| AR `Create Customer` | Modal opens; Preview and Commit controls visible. |
| Procurement `Create Requisition` | Modal opens; Preview and Commit controls visible. |
| Budget `Create Version` | `Create Budget Version` modal opens; Preview and Commit controls visible. |
| Admin `Create Config` | Admin config modal opens; Preview and Commit controls visible. |

Full rendered QA was rerun with the temporary CDP harness updated to use the stable probe hooks and classify Subledger as a gated state:

| Metric | Result |
| --- | --- |
| Route/viewport checks | 78 |
| Screenshots | 86 |
| Route failures | 0 |
| Modal/workflow failures | 0 |
| Console events | 0 |

## Validation Results

| Command | Result |
| --- | --- |
| `..venv\Scripts\python.exe scripts\preflight_check.py` | Failed because `..venv` is not a valid environment path from this repository. |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests, 1 known Starlette TestClient deprecation warning. |
| `npm --prefix app/frontend run build` | Passed under Vite 8.0.16; no large chunk warning. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed startup target check. |
| `npm --prefix app/frontend run check` | Not defined; npm reported missing `check` script. |
| Built Vite preview route smoke | Passed all 26 requested routes with HTTP 200 and SPA root. |
| Focused rendered browser QA | Passed 15 route/viewport checks and 5 workflow probes. |
| Full rendered browser QA | Passed 78 route/viewport checks and all modal/workflow probes after Subledger was classified as gated. |

`ruff check .` was not run for this focused frontend QA task; known unrelated ruff/Python/import findings remain deferred.

## Remaining Gaps

No remaining ERP-QA-REMEDIATION-01 workflow probe gaps are open. Subledger posting-run creation remains intentionally gated until eligible unlinked Ready or Skipped source documents exist.

Recommended next step:

```text
ERP accessibility/focus QA or ERP deployment provisioning after required Product/Security/Ops approvals
```
