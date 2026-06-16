# ERP Frontend QA Route Matrix

Task: `ERP-FRONTEND-QA-00`
Date: 2026-06-15 local / 2026-06-16 UTC evidence capture
Status: rendered route exceptions and workflow probe gaps remediated through `ERP-QA-REMEDIATION-01`

## Scope And Boundaries

This QA package verifies the current ERP frontend shell after `ERP-FE-02` and `ERP-FE-PERF-04`. It does not deploy ERP, create DNS records, activate `erp.teemails.com`, modify `teemails_website`, modify Clinical or HR repositories, change backend workflow logic, change database schema, add UI libraries, modify package files, or fix unrelated ruff/Python/import findings.

`erp_data_expansion_result.md` remains a protected untracked local file and was not modified, formatted, staged, or committed.

## Source-Control Baseline

Initial command:

```powershell
git status --short
```

Initial result:

```text
?? erp_data_expansion_result.md
?? metadata/visual_audit/
```

Package state:

```powershell
git diff -- app/frontend/package.json
git diff -- app/frontend/package-lock.json
```

Both package diffs were empty. Generated browser evidence under `metadata/visual_audit/` is local screenshot/manifest output and is not part of the staged source change set.

`AGENTS.md` is not present in this repository.

## Browser Evidence Summary

Capture location:

```text
metadata/visual_audit/erp/frontend_qa/current/
```

Capture method:

| Item | Result |
| --- | --- |
| Browser plugin | Not available in this session. |
| Browser fallback | Installed Chrome through CDP; remediation rerun used `http://127.0.0.1:9237`. |
| Frontend under test | Original QA used `http://127.0.0.1:5295`; remediation rerun used `http://127.0.0.1:5298`. |
| Backend for app data | Original QA used `http://127.0.0.1:8035`; remediation rerun used `http://127.0.0.1:8037`. |
| Viewports | Desktop `1440x1000`, tablet `820x1180`, mobile `390x844`. |
| Route/viewport checks | 78 checks across 26 routes and 3 viewports. |
| Screenshots captured | 86 PNG files. |
| Visible raw JSON check | Passed for rendered content; no route or modal had standalone visible JSON samples. |
| Page-level horizontal overflow | Passed for captured routes. |
| Framework overlay check | No Vite/framework overlay was visible. |
| Original rendered route failures | 9 failures: 3 routes failed on desktop, tablet, and mobile during QA-00. |
| Remediation rendered route failures | 0 failures after `ERP-QA-REMEDIATION-00` focused and full CDP reruns. |
| Workflow probe gaps after `ERP-QA-REMEDIATION-01` | 0 unresolved gaps; Subledger posting-run creation is intentionally gated by source-document state. |

Critical rendered findings:

| Route | User-visible result | Console/runtime evidence | Status |
| --- | --- | --- | --- |
| `/finance/cash-management` | Originally blank; now renders. | `vendorCurrencies` is passed explicitly from `App.jsx`. | Fixed |
| `/reporting` | Originally blank; now renders. | Static report filter option lists are module-local in `FinancialReportingPage.jsx`. | Fixed |
| `/administration/audit-log` | Originally blank; now renders. | `CheckCircle2` is imported in `AuditLogPage.jsx`. | Fixed |

These failures are not deployment/DNS issues and are not caught by HTTP route smoke because the SPA shell still returns HTTP 200.

## Route Matrix

| Route | Expected page title/context | Expected primary content and actions | Status indicators, disabled messaging, dense behavior | Expected modal/empty/responsive behavior | QA status | Notes/blockers |
| --- | --- | --- | --- | --- | --- | --- |
| `/` | ERP Dashboard redirect/replacement context. | Dashboard module launcher, workflow readiness cards, visible navigation to ERP modules. | Production launch remains disabled; module readiness/status cards visible. | Desktop/tablet/mobile shell stacks without page overflow. | Pass | Redirects to `/erp-dashboard`; screenshots captured as `erp-root-*`. |
| `/erp-dashboard` | ERP Dashboard. | Module launcher cards and workflow foundation summary. | Production launch-disabled copy visible; status cards visible. | Responsive card wrapping and shell navigation pass. | Pass | No raw JSON detected. |
| `/finance/general-ledger` | General Ledger. | Chart accounts, fiscal periods, journal entries, GL action buttons. | Finance status badges and guarded workflow state visible. | Create Journal modal opens with Preview and Commit controls; responsive route screenshots pass. | Pass | Modal evidence captured in `modal-gl-create-journal-desktop.png`. |
| `/finance/subledger-posting` | Subledger Posting. | Eligible documents, posting runs, exceptions, GL links. | Posting readiness/status indicators visible. | Dense workbench renders across viewports; `Create Posting Run` is disabled with helper text when no selectable documents exist. | Pass with gated workflow | Intentional data gate preserved; no backend posting behavior added. |
| `/finance/cash-management` | Cash Management. | Bank accounts, cash ledger, cash position, statements, bank reconciliation. | Cash/reconciliation status indicators visible after remediation. | Desktop/tablet/mobile render without blank page, framework overlay, raw JSON, or page overflow. | Pass | Fixed by passing `vendorCurrencies` into the lazy route. |
| `/finance/accounts-payable` | Accounts Payable. | Vendors, AP invoices, payment runs, matching/payment workflows. | AP status badges and guarded workflow state visible. | Create Vendor modal opens with Preview and Commit controls; responsive route screenshots pass. | Pass | Modal evidence captured in `modal-ap-create-vendor-desktop.png`. |
| `/finance/accounts-receivable` | Accounts Receivable. | Customers, AR invoices, cash receipts, cash application workflows. | AR status badges and guarded workflow state visible. | `Create Customer` modal opens with Preview and Commit controls. | Pass | Stable workflow probe metadata added. |
| `/procurement` | Procurement. | Purchase requisitions, purchase orders, receiving workflows. | Procurement status indicators visible. | `Create Requisition` modal opens with Preview and Commit controls. | Pass | Stable workflow probe metadata added. |
| `/inventory` | Inventory. | Items, warehouses, inventory transactions, balances, cycle counts. | Inventory status indicators visible. | Route renders across viewports; `Create Item` probe no longer produces a runtime exception after remediation. | Pass | Prior `itemTypes` scope issue fixed by localizing inventory option lists in `InventoryPage.jsx`. |
| `/finance/fixed-assets` | Fixed Assets. | Asset register, depreciation, transfers, disposals, capitalization lifecycle. | Asset lifecycle/status indicators visible. | Responsive dense table/card behavior pass. | Pass | No raw JSON or horizontal overflow detected. |
| `/reporting` | Financial Reporting. | Close dashboard, statements, GL/AP/AR/inventory/fixed asset reports. | Reporting/close status indicators visible after remediation. | Desktop/tablet/mobile render without blank page, framework overlay, raw JSON, or page overflow. | Pass | Fixed by localizing static reporting filter option lists. |
| `/planning/budget-management` | Budget Management. | Budget versions, budget lines, Budget vs Actual, approval actions. | Planning status indicators visible. | `Create Version` opens `Create Budget Version` with Preview and Commit controls. | Pass | Stable workflow probe metadata added. |
| `/planning/forecast-management` | Forecast Management. | Forecast versions, lines, assumptions, Forecast vs Budget/Actual. | Planning status indicators visible. | Responsive planning cards/forms pass. | Pass | No raw JSON or horizontal overflow detected. |
| `/administration` | ERP Administration. | Configuration records, RBAC, analytics readiness, accounting diagnostics. | Admin/RBAC/diagnostic status indicators visible. | `Create Config` opens the admin configuration modal with Preview and Commit controls when role permits. | Pass | Generic `Create` label clarified as `Create Config`; RBAC gate preserved. |
| `/administration/audit-log` | Audit Log. | Workflow audit ledger, filters, actor/status/reason details. | Audit/RBAC status indicators visible after remediation. | Desktop/tablet/mobile render without blank page, framework overlay, raw JSON, or page overflow. | Pass | Fixed by importing `CheckCircle2` in `AuditLogPage.jsx`. |
| `/dashboard` | Simulator Dashboard. | Synthetic generation, validation, export, source status controls. | Simulator status indicators visible. | Dense simulator shell renders across viewports. | Pass | Legacy simulator route remains visible and navigable. |
| `/customers` | Customers. | Customer and sales order sample lists. | Source/sample status indicators visible. | Table/card behavior pass on mobile. | Pass | No raw JSON detected. |
| `/vendors` | Vendors. | Vendor and purchase order sample lists. | Source/sample status indicators visible. | Table/card behavior pass on mobile. | Pass | No raw JSON detected. |
| `/items` | Items. | Material master and material cost sample lists. | Source/sample status indicators visible. | Table/card behavior pass on mobile. | Pass | No raw JSON detected. |
| `/simulator/inventory` | Simulator Inventory. | Inventory movement and batch/lot samples. | Source/sample status indicators visible. | Table/card behavior pass on mobile. | Pass | No raw JSON detected. |
| `/production-orders` | Production Orders. | Production order and site status samples. | Source/sample status indicators visible. | Table/card behavior pass on mobile. | Pass | No raw JSON detected. |
| `/finance` | Simulator Finance. | Invoice and GL line sample lists. | Source/sample status indicators visible. | Table/card behavior pass on mobile. | Pass | Distinct from production finance module routes. |
| `/simulator/procurement` | Simulator Procurement. | Purchase order and vendor bill samples. | Source/sample status indicators visible. | Table/card behavior pass on mobile. | Pass | No raw JSON detected. |
| `/quality` | Quality. | Nonconformance and inspection lot samples. | Source/sample status indicators visible. | Table/card behavior pass on mobile. | Pass | No raw JSON detected. |
| `/exports` | Exports. | Latest manifest, export batches, export file list. | Export/source status indicators visible. | Table/card behavior pass on mobile. | Pass | No deployment activation performed. |
| `/health` | Simulator Health. | Health, validation issues, generation logs. | Health status indicators visible. | Empty/loading/error messaging renders without page overflow. | Pass | No raw JSON detected. |

## Workflow Modal Probe Matrix

| Probe | Route | Expected behavior | Captured result | QA status |
| --- | --- | --- | --- | --- |
| GL create journal | `/finance/general-ledger` | Create Journal workflow opens, Preview and Commit controls visible. | Opened `Create Journal Entry`; Preview and Commit detected. | Pass |
| Subledger create run | `/finance/subledger-posting` | Posting-run workflow opens when eligible state allows it. | Button present but disabled because no selectable source documents exist; helper text explains the gate. | Pass with gated workflow |
| AP create vendor | `/finance/accounts-payable` | Create Vendor workflow opens, Preview and Commit controls visible. | Opened `Create Vendor`; Preview and Commit detected. | Pass |
| AR create customer | `/finance/accounts-receivable` | Customer workflow opens when action is available. | `Create Customer` modal opens; Preview and Commit detected. | Pass |
| Procurement create requisition | `/procurement` | Requisition workflow opens when action is available. | `Create Requisition` modal opens; Preview and Commit detected. | Pass |
| Inventory create item | `/inventory` | Item workflow opens when action is available. | Prior `itemTypes` ReferenceError fixed; probe no longer fails in full rendered QA. | Pass |
| Budget create version | `/planning/budget-management` | Budget version workflow opens when action is available. | `Create Budget Version` modal opens; Preview and Commit detected. | Pass |
| Admin create config | `/administration` | Admin config workflow opens for authorized/admin state. | `Create Config` modal opens; Preview and Commit detected. | Pass |

## QA Decision

Rendered route QA and workflow probe QA are now clean after `ERP-QA-REMEDIATION-01`. Full browser QA reports 0 route failures, 0 modal/workflow failures, and 0 console events. ERP deployment readiness still depends on the broader deployment approval gates.

Recommended next step:

```text
ERP accessibility/focus QA or ERP deployment provisioning after required approvals
```
