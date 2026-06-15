# ERP RC1 Release Notes

Date: 2026-06-15

Release candidate: ERP RC1

Status: Automated/Fallback QA Passed; Manual Browser DOM QA Pending

## Major Modules Completed

- General Ledger
- Procurement
- Accounts Payable
- Accounts Receivable
- Inventory
- Fixed Assets
- Cash Management
- Budget Management
- Forecast Management
- Financial Reporting
- ERP Administration
- Audit Log
- Analytics Readiness
- Accounting Configuration Diagnostics
- Accounting Configuration Guided Remediation
- Enterprise Configuration Resolvers
- Subledger Posting Workbench
- Existing source-system simulator functionality

## Key Workflows Completed

- Chart of Accounts
- Fiscal Periods
- Journal Entries
- Vendors
- Purchase Requisitions
- Purchase Orders
- Receiving
- AP Invoices
- AP Payment Runs
- Items and Warehouses
- Inventory Transactions
- Cycle Counts
- Customers
- AR Invoices
- Cash Receipts
- Fixed Asset Register and Acquisitions
- Depreciation Schedules and Posting
- Fixed Asset Transfers
- Fixed Asset Disposals
- Bank Accounts
- Cash Ledger
- Bank Statements
- Bank Reconciliation
- Budget Versions and Lines
- Forecast Versions, Lines, and Assumptions
- Financial Close readiness, Soft Close, and Final Close controls
- Accounting Configuration Diagnostics and Remediation
- Subledger-to-GL Posting

## Key Reports Completed

- Trial Balance
- GL Detail
- Journal Register
- Income Statement
- Balance Sheet
- Cash Flow Statement
- AP Aging
- Vendor Balances
- AR Aging
- Customer Balances
- Inventory Valuation
- Fixed Asset Register
- Depreciation Forecast
- Disposal Register
- Cash Position
- Bank Reconciliation Status
- Budget vs Actual
- Forecast vs Budget/Actual
- Financial Close Dashboard

## Admin, Security, Audit, And Analytics

- Local header based ERP role context with `X-ERP-User` and `X-ERP-Role`.
- RBAC enforcement for ERP commit/action routes and read-protected admin/audit surfaces.
- Auditor read behavior and mutating denial behavior verified in release regression and smoke tests.
- Workflow audit events append to `metadata/workflow_operations.json`.
- Audit Log supports older and newer event schemas.
- Analytics Readiness reads workflow events, module coverage, data-quality issues, and lineage evidence.
- Data-quality checks include practical orphan and missing-source metadata coverage.

## Configuration Integration

- Active configuration resolver catalogs for currencies, payment terms, tax codes, reason codes, numbering sequences, posting rules, approval rules, and module settings.
- Non-mutating next-number preview.
- Generated-number commit behavior consumes sequences only after successful parent record creation.
- Manual document-number override compatibility remains supported.
- Due-date, tax-calculation, reason-code source, approval-rule, posting-rule, and module-setting lookup evidence is available through Administration surfaces.

## Known Limitations

- Manual browser DOM QA is still pending.
- No browser automation dependency exists in the repository.
- File-backed CSV/JSON persistence is suitable for local demos and internal RC validation, not durable hosted production persistence.
- Azure App Service deployment is documented but currently blocked by subscription App Service Total VMs quota 0.
- Optional PostgreSQL source persistence exists for simulator source records, but ERP operational CSV/JSON records remain local-file based in this RC.
- Azure Storage export writing is planned but not fully implemented for general export persistence.
- Application Insights settings are documented but SDK instrumentation is not wired.
- External integrations, payment files, external bank feeds, analytics warehouse, BI, Snowflake, dbt, and Power BI implementation are out of RC1 scope.
- Advanced future workflows such as journal reversals, AP/AR reversals, customer statements, FIFO/Average Cost costing, posted depreciation reversal, workforce planning, and external forecasting engines remain future work.

## Known Warnings

- Vite large chunk-size warning during frontend build.
- Starlette TestClient deprecation warning during pytest.

## Validation Command Results

ERP-16-02 baseline:

```text
preflight: passed
pytest: 624 passed, 1 known warning
npm --prefix app/frontend run build: passed with known Vite warning
git diff --check: passed
git diff --cached --check: passed before commit
```

ERP-16-03 closure validation must rerun:

```powershell
.\.venv\Scripts\python.exe scripts\preflight_check.py
.\.venv\Scripts\python.exe -m pytest
npm --prefix app/frontend run build
git diff --check
git diff --cached --check
```
