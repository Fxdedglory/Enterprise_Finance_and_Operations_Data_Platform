# ERP Manual Browser QA Checklist

Date: 2026-06-15

Release candidate: ERP RC1

Status: Pending manual execution.

Use this checklist in a real browser after the application is running with the production frontend build. Browser automation is not currently present in the repository.

Recommended local startup:

```powershell
npm --prefix app/frontend run build
$env:SIMULATOR_SERVE_FRONTEND="true"
$env:SIMULATOR_FRONTEND_DIST="app/frontend/dist"
.\.venv\Scripts\python.exe scripts\start_app_service.py
```

For each route, fill `Pass/Fail` and `Notes`.

| Area | Route path | Expected page title/section | Navigation check | Table/card render check | Modal open check | Preview state check | Validation error check | No raw JSON check | Overflow/layout check | Pass/Fail | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ERP Dashboard | `/erp-dashboard` | ERP Dashboard | [ ] Sidebar link opens route | [ ] Module cards render | N/A | N/A | N/A | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| General Ledger | `/finance/general-ledger` | General Ledger | [ ] Sidebar link opens route | [ ] Accounts, periods, journals, and report links render | [ ] Create/edit/action modal opens | [ ] Preview renders for applicable modal | [ ] Required-field validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Accounts Payable | `/finance/accounts-payable` | Accounts Payable | [ ] Sidebar link opens route | [ ] Vendors, invoices, payment runs, and reports render | [ ] Create/edit/action modal opens | [ ] Preview renders for applicable modal | [ ] Required-field validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Accounts Receivable | `/finance/accounts-receivable` | Accounts Receivable | [ ] Sidebar link opens route | [ ] Customers, invoices, receipts, and reports render | [ ] Create/edit/action modal opens | [ ] Preview renders for applicable modal | [ ] Required-field validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Procurement | `/procurement` | Procurement | [ ] Sidebar link opens route | [ ] Requisitions, purchase orders, and receiving tables render | [ ] Create/edit/action modal opens | [ ] Preview renders for applicable modal | [ ] Required-field validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Inventory | `/inventory` | Inventory | [ ] Sidebar link opens route | [ ] Items, warehouses, transactions, stock, and counts render | [ ] Create/edit/action modal opens | [ ] Preview renders for applicable modal | [ ] Required-field validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Fixed Assets | `/finance/fixed-assets` | Fixed Assets | [ ] Sidebar link opens route | [ ] Assets, depreciation, transfers, disposals, and reports render | [ ] Create/edit/action modal opens | [ ] Preview renders for applicable modal | [ ] Required-field validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Cash Management | `/finance/cash-management` | Cash Management | [ ] Sidebar link opens route | [ ] Bank accounts, ledger, statements, reconciliations, and reports render | [ ] Create/edit/action/match modal opens | [ ] Preview renders for applicable modal | [ ] Required-field validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Budget Management | `/planning/budget-management` | Budget Management | [ ] Sidebar link opens route | [ ] Versions, lines, and Budget vs Actual render | [ ] Create/edit/action modal opens | [ ] Preview renders for applicable modal | [ ] Required-field validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Forecast Management | `/planning/forecast-management` | Forecast Management | [ ] Sidebar link opens route | [ ] Versions, lines, assumptions, and Forecast vs Budget/Actual render | [ ] Create/edit/action modal opens | [ ] Preview renders for applicable modal | [ ] Required-field validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Financial Reporting | `/reporting` | Financial Reporting | [ ] Sidebar link opens route | [ ] Report filters, totals, tables, and close dashboard render | [ ] Close action modal/control opens where applicable | [ ] Report/close preview renders where applicable | [ ] Filter/close validation displays where applicable | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| ERP Administration | `/administration` | ERP Administration | [ ] Sidebar link opens route | [ ] Config sections, metrics, RBAC, analytics, diagnostics, and resolver panels render | [ ] Config create/edit/status modal opens | [ ] Preview renders for config changes | [ ] Required-field validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Audit Log | `/administration/audit-log` | Audit Log | [ ] Sidebar link opens route | [ ] Filters and audit table or empty state render | N/A | N/A | [ ] Filter/error state displays cleanly where applicable | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Analytics Readiness | `/administration` | Analytics Readiness | [ ] Administration navigation exposes section | [ ] Coverage, data quality, workflow events, and lineage sections render | N/A | [ ] Lineage lookup/result renders where applicable | [ ] Empty/error states display cleanly | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Accounting Configuration Diagnostics | `/administration` | Accounting Configuration Diagnostics | [ ] Administration navigation exposes section | [ ] Coverage, resolver, diagnostics, and templates render | [ ] Diagnostic controls are reachable | [ ] Diagnostic preview renders | [ ] Diagnostic validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Accounting Configuration Remediation | `/administration` | Guided Remediation | [ ] Administration navigation exposes section | [ ] Remediation runs/actions render or empty state is clean | [ ] Remediation controls are reachable | [ ] Remediation preview renders | [ ] Account-selection validation displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Subledger Posting Workbench | `/finance/subledger-posting` | Subledger Posting Workbench | [ ] Sidebar link opens route | [ ] Eligible documents, runs, exceptions, and GL links render | [ ] Create/post/cancel modal opens where applicable | [ ] Accounting preview renders | [ ] Hard-error/validation state displays | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |
| Financial Close Dashboard | `/reporting` | Financial Close Dashboard | [ ] Reporting navigation exposes dashboard | [ ] Close readiness cards, checklist, evidence table, and actions render | [ ] Readiness/soft-close/final-close controls open where applicable | [ ] Close preview renders | [ ] Blocker/validation display renders cleanly | [ ] No raw JSON visible | [ ] No obvious overflow |  |  |

## Browser Console Check

For each route:

- [ ] Open browser developer tools.
- [ ] Reload the route.
- [ ] Confirm no release-blocking runtime errors are emitted.
- [ ] Document any warning or error in `docs/erp/ERP_RC_DEFECT_LOG.md`.

## Responsive Check

For each route:

- [ ] Desktop width around 1440 px.
- [ ] Tablet width around 768 px.
- [ ] Mobile width around 390 px.
- [ ] Sidebar and tables remain usable.
- [ ] Text does not visibly overlap controls.
- [ ] Modals remain reachable and scrollable.

## Sign-Off

| Field | Value |
| --- | --- |
| QA owner |  |
| Browser and version |  |
| Test date |  |
| Build/commit tested |  |
| Overall result |  |
| Notes |  |
