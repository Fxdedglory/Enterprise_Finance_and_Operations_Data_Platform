# ERP Screenshot Alignment

Date: 2026-06-13

## Visual Reference Status

No screenshot, Figma, PDF, or image reference assets were found under:

```text
docs/
app/
data/
```

This alignment is therefore based on the approved roadmap text and the existing frontend implementation in `app/frontend/src/App.jsx` and `app/frontend/src/styles.css`.

## Existing UI Shape

Current UI after ERP-15-02:

- Single-page React admin console.
- Dark left sidebar.
- Light workspace.
- ERP Dashboard and transactional placeholder pages.
- General Ledger page with active Chart of Accounts, Fiscal Periods, and Journal Entries tables, create/edit/status modals, validation display, preview summary, and confirmed commit controls.
- Subledger Posting Workbench page with eligible source documents, setup readiness indicator, diagnostic check code references, posting runs, posting exceptions, GL links, module/document/period/status filters, create posting run modal, source selector, accounting preview, post and cancel modals, balanced indicator, validation display, and confirmed commit controls.
- Cash Management page with active Bank Accounts, Cash Ledger, Cash Position, Bank Statements, Bank Reconciliations, and Bank Reconciliation Status sections; bank account create/edit/status modals; cash ledger create/post/void modals; statement create/edit/submit/void modals; reconciliation create/edit/match/submit/approve/reject/post/reopen/void modals; Chart of Accounts and Fiscal Period selectors; Cash Position and Bank Reconciliation Status filters/totals; validation display; preview summary; and confirmed commit controls.
- Accounts Payable page with active Vendor Management, AP Invoices, and Payment Runs tables; vendor create/edit/status modal; AP invoice create/edit/action modal; payment run create/edit/action modal; eligible invoice selector; line-entry grids; live invoice and payment totals; PO-backed matching preview; accounting and cash impact previews; validation display; and confirmed commit controls.
- Accounts Receivable page with active Customer Management, AR Invoices, and Cash Receipts tables; customer create/edit/status modal; AR invoice create/edit/action modal; cash receipt create/edit/action modal; customer and eligible invoice selectors; line/application grids; live invoice totals and applied/unapplied cash totals; credit hold warning; accounting and cash impact previews; validation display; preview summary; and confirmed commit controls.
- Procurement page with active Purchase Requisitions, Purchase Orders, and Receiving tables; create/edit/action/void modals; line-entry grids; receipt remaining quantity display; live totals; validation display; preview summary; confirmed commit controls; approved requisition to PO conversion; and PO received quantity visibility.
- Inventory page with active Item Master, Warehouses, Inventory Transactions, Stock Balances, and Cycle Counts sections; create/edit/status/post/void/results/action modals; item and warehouse selectors; transaction and count line grids; stock availability warning; live variance summaries; status badges; validation display; preview summary; confirmed commit controls; and a Stock Balances link to Inventory Valuation.
- Fixed Assets page with active Asset Register, Acquisition, Depreciation Schedules, Depreciation Posting, Asset Transfers, and Asset Disposals workflows; asset table; depreciation schedule table; transfer table; disposal table; create/edit/capitalize/status/generate/submit/approve/reject/post/void modals; Chart of Accounts selectors; Fiscal Period capitalization and posting fields; transfer before/after preview; disposal book value and gain/loss preview; accounting impact previews; generated depreciation line preview; depreciation readiness indicators; accumulated depreciation and net book value display; validation display; capitalization status badges; schedule/transfer/disposal status badges; approval status badges; empty states; and confirmed commit controls.
- Financial Reporting page with active Financial Close Dashboard, Income Statement, Balance Sheet, Cash Flow Statement, Trial Balance, GL Detail, Journal Register, Inventory Valuation, AP Aging, Vendor Balance, AR Aging, Customer Balance, Fixed Asset Register, Depreciation Forecast, and Disposal Register filters, close readiness controls, close evidence table, statement basis notes, cash-flow mapping notes, report totals, currency-grouped AP/AR totals, balanced/out-of-balance, cash reconciliation, and missing-cost indicators, status summaries, report tables, error states, empty states, and links to Forecast Management.
- Budget Management page with active Budget Versions, Budget Lines, and Budget vs Actual sections; create/edit/action/void modals; Chart of Accounts and Fiscal Period selectors; budget totals; variance summary cards; validation display; preview summary; confirmed commit controls; status badges; and links back to General Ledger, Financial Reporting, and Financial Close surfaces.
- Forecast Management page with active Forecast Versions, Forecast Lines, Forecast Assumptions, and Forecast vs Budget/Actual sections; create/edit/action/void modals; Chart of Accounts, Fiscal Period, Budget Version, Forecast Version, and assumption selectors; forecast totals; variance summary cards; validation display; preview summary; confirmed commit controls; status badges; approval status display; and links back to General Ledger, Budget Management, Financial Reporting, and Financial Close surfaces.
- ERP Administration page with active configuration sections for Approval Rules, Payment Terms, Tax Codes, Numbering Sequences, Reason Codes, Posting Rules, Currencies, and Module Settings; status metrics; per-section tables; empty states; create/edit/status modals; validation display; preview summary; confirmed commit controls; local `X-ERP-User`/`X-ERP-Role` topbar controls; restricted-role admin commit messaging; read-only role matrix; Analytics Readiness section with taxonomy, coverage, data-quality, workflow event, and lineage views; Accounting Configuration Diagnostics with coverage, resolver, remediation plan generation/application, posting-rule templates, filters, preview, commit, remediation, evidence references, and links to Posting Rules and Subledger Posting; and an Enterprise Configuration Resolver panel for active catalogs, next-number preview, payment-terms due-date preview, tax calculation preview, approval lookup, reason-code source lookup, posting-rule lookup, and module-setting lookup.
- Audit Log page with filters, operation table, confirmation indicator, authorization summary, empty state, and error state over `metadata/workflow_operations.json`.
- Simulator dashboard, domain sample pages, exports page, and health page remain available under the simulator group.
- Reusable components for panels, metrics, snapshots, lists, and data tables.
- Action buttons for seed generation, incremental generation, validation, export batch, and continuous runner controls.

Current navigation:

```text
ERP Home
  ERP Dashboard

Finance
  General Ledger
  Subledger Posting
  Cash Management
  Accounts Payable
  Accounts Receivable
  Fixed Assets

Procurement
  Procurement

Inventory
  Inventory

Reporting
  Financial Reporting
  Budget Management
  Forecast Management

Administration
  ERP Administration
  Audit Log

Simulator
Simulator Dashboard
Customers
Vendors
Items
Simulator Inventory
Production Orders
Simulator Finance
Simulator Procurement
Quality
Exports
Simulator Health
```

Target roadmap navigation:

```text
ERP Home

Finance
  General Ledger
  Accounts Payable
  Accounts Receivable
  Fixed Assets
  Cash Management

Procurement
  Vendors
  Requisitions
  Purchase Orders
  Receiving
  Invoice Matching

Inventory
  Item Master
  Warehouses
  Inventory Transactions
  Transfers
  Cycle Counts

Reporting
  Trial Balance
  GL Detail
  Journal Register
  AP Aging
  Vendor Balance
  AR Aging
  Inventory Valuation
  Asset Register
  Financial Statements

Administration
  Fiscal Calendar
  Approval Rules
  Tax Codes
  Numbering Sequences
  Roles & Permissions
  Workflow Configuration
  Audit Log
```

## Alignment Findings

| Area | Existing UI | Roadmap Target | Alignment |
| --- | --- | --- | --- |
| Shell | Dark sidebar and light workspace | Navy/white/blue enterprise ERP shell | Partial |
| Navigation | Grouped ERP module navigation plus simulator group | ERP module hierarchy | Aligned for shell |
| Tables | Generic sample data tables plus GL Chart of Accounts, Fiscal Periods, Journal Entries, Subledger Posting, Cash Management Bank Accounts, Cash Ledger, Cash Position, Bank Statements, Bank Reconciliations, Bank Reconciliation Status, Budget Versions, Budget Lines, Budget vs Actual, Forecast Versions, Forecast Lines, Forecast Assumptions, Forecast vs Budget/Actual, AP Vendor Management, AP Invoices, Payment Runs, AR Customer Management, AR Invoices, Cash Receipts, Procurement Purchase Requisitions, Purchase Orders, Receiving, Inventory Item Master, Warehouses, Inventory Transactions, Stock Balances, Cycle Counts, Fixed Assets Asset Register, Depreciation Schedules, Asset Transfers, Asset Disposals, ERP Administration configuration, Trial Balance, GL Detail, Journal Register, Inventory Valuation, AP Aging, Vendor Balance, AR Aging, Customer Balance, Fixed Asset Register, Depreciation Forecast, and Disposal Register tables exist | Domain records, configuration, and reports | Partial |
| Actions | GL, Subledger Posting, Cash Management, Budget Management, Forecast Management, ERP Administration configuration, AP Vendor Management, AP Invoices, Payment Runs, AR Customer Management, AR Invoices, Cash Receipts, Purchase Requisitions, Purchase Orders, Receiving, Item Master, Warehouses, Inventory Transactions, Cycle Counts, Fixed Assets, Depreciation Schedules, Asset Transfers, and Asset Disposals use modal workflow actions; simulator still uses toolbar/browser confirms | Modal-first workflows with preview | Partial |
| Forms | GL, Subledger Posting, Cash Management, Budget Management, Forecast Management, ERP Administration configuration, AP Vendor Management, AP Invoices, Payment Runs, AR Customer Management, AR Invoices, Cash Receipts, Purchase Requisitions, Purchase Orders, Receiving, Item Master, Warehouses, Inventory Transactions, Cycle Counts, Fixed Assets, Depreciation Schedules, Asset Transfers, and Asset Disposals create/edit/status/action/results/capitalize/posting modals exist | Modal forms per workflow | Partial |
| Preview | GL, Subledger Posting, Cash Management, Budget Management, Forecast Management, ERP Administration configuration, AP Vendor Management, AP Invoices, Payment Runs, AR Customer Management, AR Invoices, Cash Receipts, Purchase Requisitions, Purchase Orders, Receiving, Item Master, Warehouses, Inventory Transactions, Cycle Counts, Fixed Assets, Depreciation Schedules, Asset Transfers, and Asset Disposals preview summaries exist | Preview before commit | Partial |
| Audit visibility | Audit Log reads and filters `metadata/workflow_operations.json` with event and authorization columns | Filterable ERP audit log | Aligned for local audit browsing |
| Admin | ERP Administration configuration console includes local role context, disabled restricted commits, and read-only RBAC matrix | Role-aware ERP Administration | Partial until identity-provider integration |
| Analytics readiness | ERP Administration includes read-only analytics readiness cards, filters, module coverage, data quality, workflow events, and lineage lookup over `data/erp` and `metadata/workflow_operations.json` | Analytics foundation for governance and dashboards | Aligned for readiness foundation |
| Enterprise configuration | ERP Administration Accounting Configuration Diagnostics includes a compact resolver panel for active currencies, payment terms, tax codes, reason codes, sequence preview, approval lookup, posting-rule lookup, and module setting lookup | Centralized configuration visibility for modal workflows | Aligned for Phase 1 |
| Accounting configuration | ERP Administration includes Accounting Configuration Diagnostics, Remediation Plan, and Posting Rule Templates; Subledger Posting includes setup readiness, diagnostic code references, and remediation template flags; GL and Financial Reporting include lightweight Accounting Config links | Posting setup diagnostics, guided remediation, and subledger readiness | Aligned for diagnostics/remediation foundation |
| Reporting | Financial Close Dashboard previews and commits readiness, Soft Close, and Final Close; Income Statement, Balance Sheet, and Cash Flow Statement read posted General Ledger activity by default and surface close-period basis notes; Cash Flow also surfaces mapping basis and cash reconciliation; Budget vs Actual reads Budget Lines and Posted General Ledger activity; Forecast vs Budget/Actual reads Forecast Lines, Budget Lines, and Posted General Ledger activity; Cash Position reads Cash Management bank accounts and Posted cash ledger entries; Bank Reconciliation Status reads submitted statements, posted ledger activity, and reconciliation evidence; Trial Balance and GL Detail read posted journals only by default; Journal Register includes all journal statuses; Inventory Valuation reads posted inventory transactions only and shows Standard Cost value plus missing-cost state; AP Aging and Vendor Balance reports read Posted AP invoices and payment run effects; AR Aging and Customer Balance reports read Posted AR invoices and cash receipt effects; Fixed Asset reports read committed assets, posted depreciation, transfers, and disposals without audit append | Financial reporting and close package | Partial |
| Visual assets | No screenshots/assets found | Approved screenshots/Figma should drive final alignment | Missing input |
| Responsive base | CSS includes responsive shell/table patterns | All ERP pages should preserve layout on mobile/desktop | Partial |

## Design System Observations

Current CSS tokens:

```text
background: #f4f6f8
surface: #ffffff
sidebar: #192124
line: #d8e0e3
primary accent: #117c7a
muted text: #65737b
```

The current UI is clean and enterprise-appropriate, but it reads more teal/charcoal than the roadmap's navy/white/blue direction. Future implementation should move primary actions and active states toward blue while preserving the restrained internal-tool style.

## Modal Workflow Requirements

For each future workflow page, align the UI to the pattern now used by General Ledger, Cash Management, Budget Management, Forecast Management, Financial Close, ERP Administration configuration, AP Vendor Management, AP Invoices, AP Payment Runs, AR Customer Management, AR Invoices, AR Cash Receipts, Procurement Purchase Requisitions, Procurement Purchase Orders, Receiving, Inventory Item Master, Warehouses, Inventory Transactions, Cycle Counts, Fixed Assets, Depreciation Schedules, Asset Transfers, and Asset Disposals:

```text
List/table view
-> Add/Edit/Action button
-> Modal form
-> Validate inline
-> Preview panel or preview modal state
-> Commit button
-> API commit with X-Confirm-Generation: true
-> Updated table state
-> Audit event visible in Audit Log
```

Avoid using browser `window.confirm` for ERP domain workflows. Chart of Accounts, Fiscal Periods, Journal Entries, Cash Management, Budget Management, Forecast Management, Financial Close, ERP Administration configuration, AP Vendor Management, AP Invoices, AP Payment Runs, AR Customer Management, AR Invoices, AR Cash Receipts, Purchase Requisitions, Purchase Orders, Receiving, Item Master, Warehouses, Inventory Transactions, Cycle Counts, Fixed Assets, Depreciation Schedules, Asset Transfers, and Asset Disposals already use in-app preview and confirmed commit flows. Browser confirmation remains acceptable for the existing simulator controls until they are intentionally redesigned.

## Screenshot Needs

Before pixel-level alignment, obtain or create approved references for:

- ERP Home dashboard.
- Finance General Ledger list/detail.
- Chart of Accounts modal and preview state.
- Fiscal Periods modal and preview state.
- Journal Entry modal and balanced/unbalanced validation states.
- Journal approval and posting action preview states.
- Subledger Posting Workbench eligible document filters, source selector, accounting preview, hard-error exception state, post/cancel modals, GL Links table, close-readiness reference links, and mobile table/form layout.
- Cash Management Bank Accounts table, create/edit/status modals, GL account selector, opening balance validation, closed-account state, and mobile table/form layout.
- Cash Management Cash Ledger table, create modal, post action modal, void action modal, bank selector, Fiscal Period posting validation, cash effect preview, status badges, unreconciled status, and mobile table/form layout.
- Cash Management Bank Statements table, statement line-entry grid, submit/void actions, line validation, matched/unmatched status display, and mobile table/form layout.
- Cash Management Bank Reconciliation table, suggested match display, manual match controls, approval/post/reopen/void actions, reconciliation difference indicator, Bank Reconciliation Status report, and mobile table/form layout.
- Cash Position report with active-only default, include-inactive/zero-balance filters, opening/inflow/outflow/net/cash-balance totals, no-data state, AP/AR reference note, and Financial Reporting embedded view.
- AP Vendor Management table, create/edit modal, banking-reference change preview, and status-action preview states.
- AP Invoices table, Non-PO create/edit modal, PO-backed create/edit modal, matching preview, Match Exception state, accounting impact preview, submit/approve/reject/post/void action preview states, and mobile line grid.
- AP Payment Runs table, create/edit modal, eligible invoice selector, discount and net payment line grid, submit/approve/reject/schedule/mark-paid/cancel/void action preview states, cash impact preview, payment reference validation, invoice payment status changes, and mobile line grid.
- AR Customer Management table, create/edit modal, billing/shipping address fields, credit-limit validation, invoice eligibility indicator, credit hold status-action preview, and mobile table/form layout.
- AR Invoices table, create/edit modal, customer selector, line-entry grid, live subtotal/tax/shipping/discount/total/open amount display, credit hold warning, accounting impact preview, submit/approve/reject/post/void action preview states, and mobile line grid.
- AR Cash Receipts table, create/edit modal, customer selector, eligible invoice selector, application grid, live receipt/applied/unapplied totals, open-before/open-after display, partial/full payment preview, accounting impact preview, post/void action preview states, validation display, and mobile application grid.
- Purchase Requisition table, create/edit modal, line validation, approval threshold display, submit/approve/reject/cancel action preview states, and mobile line grid.
- Purchase Order table, direct create modal, approved requisition conversion modal, line validation, subtotal/tax/shipping/total display, submit/approve/reject/issue/cancel action preview states, and mobile line grid.
- Receiving table, create receipt modal, PO selector limited to receiving-eligible POs, receipt line grid, remaining quantity display, void receipt modal, validation states, and mobile line grid.
- Inventory Item Master table, create/edit modal, status-action modal, GL account selectors, track-inventory validation, standard-cost validation, preview state, and mobile table/form layout.
- Inventory Warehouses table, create/edit modal, status-action modal, address fields, allow-negative-stock validation, preview state, and mobile table/form layout.
- Inventory Transactions table, create/edit modal, post/void action modals, line grid, transaction type selector, item/warehouse selectors, stock availability warning, stock effect preview, and mobile table/form layout.
- Stock Balances table with item, warehouse, quantity on hand, inventory value, and last transaction date.
- Cycle Counts table, create/edit modal, start/results/submit/approve/reject/post-adjustments/cancel action modals, line grid, warehouse selector, system quantity display, counted quantity entry, variance reason validation, adjustment effect preview, zero-variance posted state, and mobile table/form layout.
- Fixed Assets Asset Register table, create/edit modal, capitalization action modal, status action modal, GL account selectors, Fiscal Period posting eligibility fields, accounting impact preview, depreciation readiness indicators, capitalization status badges, asset status badges, validation states, and mobile table/form layout.
- Depreciation Schedules table, schedule generation modal, draft edit modal, submit/approve/reject/post/void action modals, eligible asset selector, generated line preview, straight-line depreciation summary, prior accumulated depreciation, net book value before/after, accounting impact preview, Open Fiscal Period posting validation, status badges, approval status badges, and mobile table/form layout.
- Asset Transfers table, create/edit modal, submit/approve/reject/post/void action modals, Active capitalized asset selector, current and target location/department/custodian display, transfer before/after preview, status badges, approval status badges, and mobile table/form layout.
- Asset Disposals table, create/edit modal, submit/approve/reject/post/void action modals, Active capitalized asset selector, Open Fiscal Period posting fields, disposal proceeds/costs, book value preview, gain/loss preview, disposal accounting impact preview, status badges, approval status badges, and mobile table/form layout.
- Trial Balance report with no data, balanced, out-of-balance filtered, and mobile table states.
- GL Detail report with no data, posted-only default, include-unposted warning, account/dimension filters, balanced/out-of-balance totals, journal status badges, and mobile table states.
- Journal Register report with no data, all-status summary, status/journal/actor filters, lifecycle actor columns, and mobile table states.
- Income Statement report with no data, posted-only default, revenue and expense rows, period/YTD totals, close-period basis note, include-unposted warning, account/dimension filters, and mobile table states.
- Balance Sheet report with no data, posted-only default, asset/liability/equity rows, current-period net income reconciliation, accounting equation balanced/out-of-balance indicator, close-period basis note, account/dimension filters, and mobile table states.
- Cash Flow Statement report with no data, missing/incomplete cash mapping warning, posted-only default, operating/investing/financing/unclassified rows, beginning/ending cash totals, reconciliation indicator, internal cash-transfer row, close-period basis note, include-unposted warning, cash-account/date/section/dimension filters, and mobile table states.
- Inventory Valuation report with no data, posted stock, missing Standard Cost warning, zero-quantity inclusion, as-of/date filtered, cycle-count-adjusted, and mobile table states.
- AP Aging and Vendor Balance reports with filters, bucket/balance totals, scheduled payment visibility, paid-run balance reduction examples, vendor hold/blocked indicators, currency-grouped totals, empty states, error states, Accounts Payable page report link, and mobile table states.
- AR Aging and Customer Balance reports with filters, bucket/balance totals, currency-grouped totals, credit hold indicators, unapplied cash visibility, empty states, error states, Accounts Receivable page report link, and mobile table states.
- Fixed Asset Register, Depreciation Forecast, and Disposal Register reports with filters, totals, empty states, error states, Fixed Assets page report link, posted depreciation/transfer/disposal examples, and mobile table states.
- Budget Management page with Budget Versions table, Budget Lines table, create/edit/action/void modals, Chart of Accounts and Fiscal Period selector states, validation errors, preview summaries, active/locked/archived badges, Budget vs Actual filters, variance totals, favorable/unfavorable variance rows, zero-budget actual rows, and mobile table/form layout.
- Forecast Management page with Forecast Versions table, Forecast Lines table, Forecast Assumptions table, create/edit/action/void modals, Chart of Accounts, Fiscal Period, Budget Version, and Forecast Version selector states, driver value/rate validation, validation errors, preview summaries, pending/approved/active/locked/archived badges, Forecast vs Budget/Actual filters, variance totals, favorable/unfavorable variance rows, zero-budget/zero-forecast/zero-actual rows, and mobile table/form layout.
- Financial Close Dashboard with empty state, readiness preview, blocked readiness, warning-only readiness, committed readiness, Subledger Posting warning/blocker examples, Soft Close valid/invalid preview, Final Close valid/invalid preview, close evidence table, module checklist, validation display, and links from GL/Subledger Posting/Cash/AP/AR/Inventory/Fixed Assets pages.
- ERP Administration page with configuration metrics, all eight configuration sections, Enterprise Configuration Resolver lookup states for active catalogs, next-number, payment-terms due-date, tax calculation, approval rule, reason-code source, posting rule, and module setting, Accounting Configuration Diagnostics coverage/resolver/run states, Remediation Plan account-selection/apply/skip/cancel states, Posting Rule Templates, empty states, populated tables, create/edit modals, validation errors, preview summaries, confirmed commit controls, and status transition previews for Draft, Active, Inactive, and Retired records.
- ERP Administration Analytics Readiness section with clean header-only files, populated workflow events, filtered events, data-quality errors, module coverage scores, lineage lookup with matched source event, lineage lookup with missing source metadata, Auditor access, and denied-role state.
- Subledger Posting Workbench setup readiness indicator, diagnostic check code columns, remediation text, and linked Accounting Configuration diagnostic examples.
- Audit Log page with populated, filtered, empty, older-event, and denied-role states.
- Mobile sidebar/table behavior.

## Implementation Guidance

Reuse the current shell and table components where practical. ERP-02-01 added grouped navigation and shell placeholders. ERP-03 added General Ledger modal workflows and the first Financial Reporting view. ERP-04 added AP Vendor Management, Procurement Purchase Requisitions, Purchase Orders, and Receiving. ERP-05 added AP Invoices, PO/receipt matching, and Payment Runs on the Accounts Payable page. ERP-06 added Inventory Item Master, Warehouses, Inventory Transactions, Stock Balances, Cycle Counts, and Inventory Valuation. ERP-07 added AR Customer Management, AR Invoices, and Cash Receipts. ERP-08 added Fixed Assets Asset Register, Acquisition, Depreciation Schedules, Depreciation Posting, Asset Transfers, Asset Disposals, and Fixed Asset reporting. ERP-09 added AP Aging, Vendor Balance, GL Detail, Journal Register reporting, Financial Close Dashboard/Period Close controls, Income Statement/Balance Sheet reporting, and Cash Flow Statement reporting. ERP-10 added ERP Administration configuration sections, generic modal workflow controls, local RBAC role context, Audit Log browsing, and Analytics Readiness. ERP-11 added Cash Management Bank Accounts, Cash Ledger, Cash Position, Bank Statements, Bank Reconciliations, and Bank Reconciliation Status. ERP-12 added Budget Management, Forecast Management, Budget vs Actual, and Forecast vs Budget/Actual. ERP-13 added the Subledger Posting Workbench with source document discovery, exception handling, source-linked GL journal posting, GL links, and close-readiness references. ERP-14 added Accounting Configuration Diagnostics and Guided Remediation in ERP Administration plus setup-readiness/remediation references in Subledger Posting, General Ledger, and Financial Reporting. ERP-15 added Enterprise Configuration Resolver visibility in ERP Administration, Phase 2 lookup forms, and selected workflow preview metadata. Future UI work should add:

- Shared modal, form field, and preview summary components if another workflow repeats the General Ledger patterns.
- Receiving-to-inventory integration, FIFO/Average Cost costing, and warehouse-specific inventory clearing screens only after their backend workflows exist.
- Fixed Assets posted depreciation reversal, lifecycle reversal, impairment, rolling forecasts, workforce planning integration, and advanced close analytics only after their backend workflows exist.
- Audit log table component.
- Identity-provider-backed role context once local `X-ERP-Role` headers are replaced by real authentication.
