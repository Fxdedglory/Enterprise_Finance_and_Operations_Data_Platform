# ERP Regression Matrix

Date: 2026-06-14

This matrix defines the internal release-candidate regression surface for ERP-16-01. It combines existing workflow/report test coverage with the cross-cutting release suite in `tests/test_erp_release_regression.py`.

## General Ledger

| Capability | Regression focus | Automated evidence | RC status |
| --- | --- | --- | --- |
| Chart of Accounts | Preview safety, commit confirmation, validation, audit append, postability rules | Existing Chart of Accounts tests | Covered |
| Fiscal Periods | Single open period, reopen rules, posting eligibility, closed-period guard | Existing Fiscal Period and release regression tests | Covered |
| Journal Entries | Balanced lines, approval/post lifecycle, open-period posting, audit append | Existing Journal Entry and release regression tests | Covered |
| Trial Balance | Posted-journal-only aggregation, source-linked subledger journals, read-only/non-auditing behavior | Existing report tests and release API smoke | Covered |
| GL Detail | Posted journal detail, source-linked subledger journals, read-only/non-auditing behavior | Existing report tests and release API smoke | Covered |
| Journal Register | Posted/unposted journal visibility, filters, read-only/non-auditing behavior | Existing report tests and release API smoke | Covered |
| Financial Statements | Posted GL basis, income statement, balance sheet, cash flow, close-period basis | Existing report tests and release API smoke | Covered |
| Subledger Posting | Duplicate prevention, balanced journal creation, GL links, operation ID uniqueness | Existing Subledger Posting and release regression tests | Covered |

## Procurement/AP

| Capability | Regression focus | Automated evidence | RC status |
| --- | --- | --- | --- |
| Vendors | Numbering preview/commit idempotency, manual override, RBAC, audit append | Existing vendor tests and release regression tests | Covered |
| Requisitions | Preview/commit safety, approval metadata, PO conversion eligibility | Existing procurement and configuration integration tests | Covered |
| Purchase Orders | Requisition conversion, issue lifecycle, tax/payment terms metadata | Existing procurement and configuration integration tests | Covered |
| Receiving | Receipt-backed matching, PO received quantity updates, void reversal | Existing Receiving tests | Covered |
| AP Invoices | PO-backed matching, approval/post/void transitions, payment eligibility | Existing AP Invoice and configuration integration tests | Covered |
| AP Payment Runs | Eligible invoice selection, lifecycle transitions, invoice payment status updates | Existing Payment Run tests | Covered |
| AP Aging | Posted invoice basis, payment run effects, read-only/non-auditing behavior | Existing report tests and release API smoke | Covered |
| Vendor Balances | Vendor master join, currency totals, read-only/non-auditing behavior | Existing report tests and release API smoke | Covered |

## Inventory

| Capability | Regression focus | Automated evidence | RC status |
| --- | --- | --- | --- |
| Items | Master data validation, transaction eligibility helpers, audit append | Existing Inventory tests | Covered |
| Warehouses | Warehouse validation, transaction eligibility helpers, audit append | Existing Inventory tests | Covered |
| Inventory Transactions | Receipt/issue/transfer/adjustment lifecycle, stock balances, valuation inputs | Existing Inventory Transaction tests | Covered |
| Stock Balances | Derived quantity behavior from posted transactions | Existing Inventory Transaction and Valuation tests | Covered |
| Cycle Counts | System quantity derivation, approval/post adjustments, variance handling | Existing Cycle Count tests | Covered |
| Inventory Valuation | Posted transaction basis, cycle count adjustments, read-only/non-auditing behavior | Existing valuation tests and release API smoke | Covered |

## Accounts Receivable

| Capability | Regression focus | Automated evidence | RC status |
| --- | --- | --- | --- |
| Customers | Customer validation, credit hold helper, balance scaffold, audit append | Existing Customer tests | Covered |
| AR Invoices | Credit-hold controls, approval/post/void lifecycle, open balance helpers | Existing AR Invoice tests | Covered |
| Cash Receipts | Invoice application, posted balance updates, void reversal, unapplied cash helper | Existing Cash Receipt tests | Covered |
| AR Aging | Posted invoice and receipt effects, read-only/non-auditing behavior | Existing report tests and release API smoke | Covered |
| Customer Balances | Customer master join, currency totals, read-only/non-auditing behavior | Existing report tests and release API smoke | Covered |

## Fixed Assets

| Capability | Regression focus | Automated evidence | RC status |
| --- | --- | --- | --- |
| Asset Register | Acquisition validation, capitalization, book value helpers, audit append | Existing Fixed Asset tests | Covered |
| Depreciation | Schedule generation, approval/posting lifecycle, close readiness | Existing Depreciation tests | Covered |
| Transfers | Lifecycle transitions, posted transfer updates, audit append | Existing Transfer tests | Covered |
| Disposals | Gain/loss calculation, posted disposal status and net book value updates | Existing Disposal tests | Covered |
| Fixed Asset Reports | Register, depreciation forecast, disposal register read-only behavior | Existing report tests and release API smoke | Covered |

## Cash

| Capability | Regression focus | Automated evidence | RC status |
| --- | --- | --- | --- |
| Bank Accounts | Chart of Accounts validation, cash management eligibility, audit append | Existing Cash Management tests | Covered |
| Cash Ledger | Fiscal period posting eligibility, posted cash activity basis | Existing Cash Management tests | Covered |
| Cash Position | Posted cash activity only, read-only/non-auditing behavior | Existing report tests and release API smoke | Covered |
| Bank Statements | Statement lifecycle, matching eligibility, audit append | Existing Bank Reconciliation tests | Covered |
| Bank Reconciliation | Exact/manual matching, approval/post/reopen controls, ledger reconciliation updates | Existing Bank Reconciliation tests | Covered |
| Bank Reconciliation Status | Reconciliation status read-only/non-auditing behavior | Existing report tests and release API smoke | Covered |

## Planning

| Capability | Regression focus | Automated evidence | RC status |
| --- | --- | --- | --- |
| Budget Versions | Lifecycle, activation/locking, one-active rule, RBAC | Existing Budget tests | Covered |
| Budget Lines | Account/period validation, duplicate line combinations, draft mutation rules | Existing Budget tests | Covered |
| Budget vs Actual | Posted GL actuals only, variance calculation, read-only/non-auditing behavior | Existing Budget report tests and release API smoke | Covered |
| Forecast Versions | Lifecycle, activation/locking, one-active rule, RBAC | Existing Forecast tests | Covered |
| Forecast Lines | Driver validation, account/period validation, duplicate combinations | Existing Forecast tests | Covered |
| Forecast vs Budget/Actual | Posted GL actuals only, forecast/budget variance calculation, read-only/non-auditing behavior | Existing Forecast report tests and release API smoke | Covered |

## Administration

| Capability | Regression focus | Automated evidence | RC status |
| --- | --- | --- | --- |
| ERP Config | Configuration CRUD, empty-configuration fallback, active/inactive validation | Existing Admin Config and release regression tests | Covered |
| RBAC Matrix | Role permissions for Auditor, Controller, ERP Admin, AP, AR, Inventory, Fixed Assets | Existing RBAC tests and release regression tests | Covered |
| Audit Log | Older/newer event schema compatibility, role metadata, read authorization | Existing Audit Log and release regression tests | Covered |
| Analytics Readiness | Workflow events, module coverage, header-only files, orphan records, data-quality checks | Existing Analytics and release regression tests | Covered |
| Accounting Configuration Diagnostics | Posting-rule coverage, evidence persistence, close readiness blockers/warnings | Existing Accounting Configuration tests | Covered |
| Accounting Configuration Remediation | Template mapping, plan generation/application, RBAC, audit append | Existing Remediation tests | Covered |
| Configuration Resolvers | Read-only catalogs, next-number preview, due-date/tax/reason/module settings | Existing resolver tests and release API smoke | Covered |

## Release Gate

The matrix is release-candidate complete when preflight, full pytest, frontend build, diff whitespace checks, staged diff whitespace checks, and changed-file Ruff checks pass with no open P0/P1 defects.
