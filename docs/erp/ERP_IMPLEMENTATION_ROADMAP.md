# ERP Implementation Roadmap

Date: 2026-06-13

Repository: `E:\Enterprise_Finance_and_Operations_Data_Platform`

## Roadmap Position

Discovery found that this repository is currently a working ERP source-system simulator. It generates NetSuite-like finance/ERP extracts and SAP HANA-like operations/manufacturing extracts, then exposes them through a FastAPI backend and Vite/React admin console.

The target product is different: a modal-first transactional ERP platform with controlled user workflows, preview before commit, `X-Confirm-Generation: true`, operational CSV/JSON persistence, workflow audit events, role-aware administration, and enterprise-grade validation.

The implementation roadmap should therefore build platform workflow foundations before adding domain features.

## Current Baseline

Already present:

- FastAPI backend and Vite/React admin UI.
- Generated NetSuite-like and SAP HANA-like source tables.
- CSV/JSON local persistence for generated data.
- Optional PostgreSQL source-record store.
- Generator, validation, export, monitoring, and packaging scripts.
- Tests for simulator generation, validation, exports, storage abstraction, API shape, and Azure packaging.
- ERP-01-01 workflow/audit foundation utilities in `app/backend/erp_workflow.py`.
- `data/erp/` root for future operational ERP records.
- `metadata/workflow_operations.json` audit ledger initialized as an empty JSON array.
- ERP-02-01 transactional platform shell and grouped navigation.
- ERP Dashboard plus active General Ledger, Accounts Payable, Accounts Receivable, Procurement, Inventory, Fixed Assets, Financial Reporting, ERP Administration, and Audit Log pages.
- Financial Reporting page with the ERP-09-03 Financial Close Dashboard, ERP-09-04 Income Statement and Balance Sheet reports, ERP-09-05 Cash Flow Statement report, ERP-03-04 Trial Balance report, ERP-09-02 GL Detail and Journal Register reports, ERP-06-04 Inventory Valuation report, ERP-07-04 AR Aging and Customer Balance reports, ERP-08-04 Fixed Asset reports, and ERP-09-01 AP Aging and Vendor Balance reports.
- ERP-03-01 General Ledger Chart of Accounts workflow with modal preview, confirmed commit, CSV persistence, and audit append.
- ERP-03-02 General Ledger Fiscal Periods workflow with single-open-period validation, explicit reopen, posting-date eligibility helper, CSV persistence, and audit append.
- ERP-03-03 General Ledger Journal Entries workflow with balanced line validation, approval transitions, open-period posting guard, CSV persistence, and audit append.
- ERP-03-04 General Ledger Trial Balance report with posted-journal-only aggregation and read-only report API/UI.
- ERP-09-02 General Ledger GL Detail and Journal Register read-only reports over journal headers, lines, accounts, and fiscal periods.
- ERP-09-04 Financial Statement read-only reports for Income Statement and Balance Sheet over posted General Ledger activity with close-period basis notes.
- ERP-09-05 Cash Flow Statement read-only report over posted General Ledger cash-account activity with configurable statement mapping, cash reconciliation, internal transfer handling, and close-period basis notes.
- ERP-04-01 Accounts Payable Vendor Management workflow with modal preview, confirmed commit, CSV persistence, Active-only transaction eligibility helper, and audit append.
- ERP-04-02 Procurement Purchase Requisitions workflow with header/line CSV persistence, approval threshold scaffold, modal preview, confirmed commit, audit append, and PO-conversion eligibility helper.
- ERP-04-03 Procurement Purchase Orders workflow with header/line CSV persistence, approved requisition conversion, issue transition, receiving/invoice-matching eligibility helpers, modal preview, confirmed commit, and audit append.
- ERP-04-04 Procurement Receiving workflow with receipt header/line CSV persistence, Issued/Partially Received PO eligibility, PO line received quantity updates, void reversal, receipt-backed matching helper, modal preview, confirmed commit, and audit append.
- ERP-05-01 Accounts Payable AP Invoices workflow with Non-PO invoices, PO-backed receipt matching, match detail persistence, approval/post/void transitions, payment eligibility helper, modal preview, confirmed commit, and audit append.
- ERP-05-02 Accounts Payable Payment Runs workflow with eligible Posted invoice selection, header/line CSV persistence, submit/approve/reject/schedule/paid/cancel/void transitions, invoice payment status updates, future Cash Management obligation helper, modal preview, confirmed commit, and audit append.
- ERP-09-01 Accounts Payable AP Aging and Vendor Balance read-only reports over Posted AP invoices, vendor master data, payment statuses, scheduled and paid payment run effects, and currency-grouped totals.
- ERP-06-01 Inventory Item Master and Warehouses workflows with modal preview, confirmed commit, CSV persistence, transaction-eligibility helpers, and audit append.
- ERP-06-02 Inventory Transactions workflow with receipt, issue, transfer, adjustment, post, void, derived stock balances, valuation input helper, modal preview, confirmed commit, CSV persistence, and audit append.
- ERP-06-03 Inventory Cycle Counts workflow with stock-balance-derived system quantities, count result entry, submit/approve/reject/cancel/post-adjustments transitions, adjustment transaction posting for approved variances, CSV persistence, modal preview, confirmed commit, audit append, and reporting helper surfaces.
- ERP-06-04 Inventory Valuation read-only report with posted-transaction-only quantity derivation, Standard Cost valuation, cycle-count adjustment inclusion through posted adjustment transactions, Financial Reporting UI, and Inventory page link.
- ERP-07-01 Accounts Receivable Customer Management workflow with modal preview, confirmed commit, CSV persistence, invoice-eligibility and credit-hold helpers, balance scaffold, and audit append.
- ERP-07-02 Accounts Receivable AR Invoices workflow with modal preview, confirmed commit, header/line/distribution CSV persistence, approval/post/void transitions, credit-hold posting controls, open-balance helpers, AR aging input helper, and audit append.
- ERP-07-03 Accounts Receivable Cash Receipts workflow with modal preview, confirmed commit, header/application CSV persistence, eligible invoice application, posted invoice balance updates, void reversal, unapplied cash helper, and audit append.
- ERP-07-04 Accounts Receivable AR Aging and Customer Balance read-only reports over Posted AR invoices, customer master data, cash receipt effects, unapplied cash, and currency-grouped totals.
- ERP-08-01 Fixed Assets Asset Register and Acquisition workflow with modal preview, confirmed commit, CSV persistence, Chart of Accounts validation, Fiscal Period posting eligibility for capitalization, capitalization/activation, book value helpers, asset register reporting inputs, and audit append.
- ERP-08-02 Fixed Assets Depreciation Schedules and Posting workflow with Straight Line schedule generation, header/line CSV persistence, approval/posting lifecycle, Fiscal Period posting eligibility, fixed asset accumulated depreciation and net book value updates, close readiness helper, and audit append.
- ERP-08-03 Fixed Assets Transfer and Disposal workflows with header CSV persistence, submit/approve/reject/post/void lifecycle, transfer posting updates to location/department/custodian, disposal gain/loss calculation, disposal posting to Disposed status and zero active net book value, lifecycle helper surfaces, and audit append.
- ERP-08-04 Fixed Assets read-only reports for Fixed Asset Register, Depreciation Forecast, and Disposal Register over committed Fixed Assets, depreciation, transfer, and disposal data.
- ERP-09-03 Financial Close Dashboard and Period Close workflow with readiness checks across GL, AP, AR, Inventory, and Fixed Assets; readiness/soft-close/final-close preview and commit endpoints; close run/check CSV persistence; fiscal period status updates; and workflow audit append.
- ERP-10-01 ERP Administration configuration foundation with approval rules, payment terms, tax codes, numbering sequences, reason codes, posting rules, currencies, module settings, modal preview, confirmed commit, CSV/JSON persistence, helper surfaces, and audit append.
- ERP-10-02 Enterprise RBAC and Audit Log hardening with role definitions, `data/erp/rbac_matrix.json`, `X-ERP-User`/`X-ERP-Role` local headers, middleware enforcement for ERP commit/action routes and audit-log read, authorization metadata on future audit events, `GET /api/erp/admin/audit-log`, and filterable Audit Log UI.
- ERP-10-03 Analytics Readiness foundation with `data/erp/analytics_event_taxonomy.json`, read-only analytics APIs, normalized workflow event reads, data-quality checks, record lineage lookup, module coverage scoring, and ERP Administration Analytics Readiness UI.
- ERP-11-01 Cash Management foundation with Bank Accounts, Cash Ledger, Cash Position report, Chart of Accounts validation, Fiscal Period posting eligibility, AP/AR helper references, RBAC permissions, analytics taxonomy coverage, and Cash Management UI.
- ERP-11-02 Bank Reconciliation workflow with Bank Statements, Bank Reconciliations, exact/manual matching, approval/post/reopen controls, Bank Reconciliation Status report, RBAC permissions, audit append, and Cash Management UI.
- ERP-14-01 Accounting Configuration Diagnostics with posting rule metadata extension, setup coverage, posting-rule resolver, persisted diagnostic evidence, Subledger Posting diagnostic references, Financial Close blockers/warnings, RBAC, analytics taxonomy, and ERP Administration UI.
- ERP-14-02 Accounting Configuration Guided Remediation with posting-rule templates, remediation run/action persistence, generate/apply/skip/cancel preview and commit workflows, safe posting-rule updates, RBAC, analytics taxonomy, and ERP Administration wizard UI.
- ERP-15-01 Enterprise Configuration Integration Phase 1 with shared configuration resolver helpers, read-only resolver endpoints, safe document-number previews, confirmed-commit sequence consumption, Active configuration validation, approval-rule metadata, posting-rule resolver visibility, ERP Administration diagnostics panel, and analytics taxonomy coverage.
- ERP-15-02 Enterprise Configuration Integration Phase 2 with broader safe numbering coverage, payment terms due-date metadata, tax code lookup/calculation preview, reason-code source metadata, module setting default/configured evidence, expanded approval-rule metadata, and richer audit summary configuration evidence.
- ERP-16-01 Enterprise Regression Hardening and Release Candidate Readiness with cross-cutting API smoke coverage, preview/commit safety checks, RBAC verification, audit schema compatibility, numbering idempotency, subledger duplicate prevention, financial close guard checks, analytics/data-quality readiness checks, RC documentation, and defect log.
- ERP-16-02 Browser Smoke QA and RC Defect Remediation with local HTTP SPA route fallback smoke, built asset smoke, representative API smoke, RBAC smoke, smoke results documentation, and no P0/P1/P2 defects found.
- ERP-16-03 RC1 Closure and Handoff Package with closure report, release notes, handoff checklist, deployment readiness notes, rollback guidance, manual browser QA checklist, and current RC defect/readiness updates.
- ERP-16-04 RC1 Final Acceptance Gate and Tag Readiness Review with final acceptance gate documentation, source-control hygiene evidence, manual browser QA pending status, Product Owner decision options, and tag command guidance without creating a tag.
- ERP-16-05 Manual Browser QA Results Capture with pending manual browser DOM QA results documentation, route-level Not Tested evidence where manual proof is unavailable, RC readiness updates, and no tag creation.

Not present yet:

- Vendor payment files, external bank feeds, check printing, and automated AP/AR-to-cash-ledger posting.
- Collections, customer statements, Inventory receiving integration, FIFO/Average Cost operational costing, warehouse-specific inventory clearing, posted depreciation reversal, fixed asset lifecycle reversal, rolling forecasts, workforce planning integration, and external BI/warehouse integration.

## Implementation Principles

Every ERP workflow should follow this product contract:

```text
user action
-> modal form
-> validation
-> preview payload
-> user confirmation
-> commit with X-Confirm-Generation: true
-> write operational ERP record
-> append workflow audit event
-> return updated table/dashboard state
```

Generated source-system files under `data/synthetic` should remain separate from committed ERP workflow records under `data/erp`.

## Sprint ERP-01: Workflow and Audit Foundation

Status: implemented as ERP-01-01 foundation utilities. Domain workflows remain intentionally unimplemented.

Implemented:

- `data/erp/` root.
- `metadata/workflow_operations.json`.
- Shared preview response shape.
- Stable preview hash generation.
- Commit confirmation dependency requiring `X-Confirm-Generation: true`.
- Atomic CSV/JSON helpers for operational ERP records.
- Append-only workflow audit helper.
- Common validation error shape.

Tested:

- Preview does not mutate files.
- Commit without `X-Confirm-Generation: true` is rejected.
- Commit with valid header succeeds.
- Commit appends one audit operation.
- Audit operation IDs are unique across repeated commits.
- Invalid payloads return structured validation errors.
- JSON and CSV persistence helpers write safely.

Remaining foundation-adjacent work before broad domain expansion:

- Identity-provider actor/auth integration beyond local ERP headers.
- Status transition validators where future domains introduce new lifecycle rules.

## Sprint ERP-02: ERP Shell and Administration Skeleton

Status: shell implemented as ERP-02-01. ERP Administration configuration was implemented later in ERP-10-01; Audit Log browsing was implemented later in ERP-10-02.

Implemented:

- ERP Home route.
- Finance, Procurement, Inventory, Reporting, and Administration navigation groups.
- ERP Dashboard with high-level module readiness cards.
- Placeholder shell pages were created for General Ledger, Accounts Payable, Accounts Receivable, Procurement, Inventory, Fixed Assets, Financial Reporting, ERP Administration, and Audit Log; General Ledger, Accounts Payable, Accounts Receivable, Procurement, Inventory, Fixed Assets, Financial Reporting, and ERP Administration now host implemented workflows, reports, or configuration screens.
- Audit Log route that reads and filters `metadata/workflow_operations.json` through the ERP-10-02 audit service.
- Existing simulator dashboard, sample tables, exports, and health views preserved under a simulator navigation group.

Still pending:

- Modal workflow screens beyond implemented General Ledger, Financial Close, ERP Administration configuration, AP, AR, Procurement, Inventory, and Fixed Assets workflows.
- Domain API routes beyond implemented General Ledger, Financial Close, ERP Administration configuration, AP, AR, Procurement, Inventory, and Fixed Assets workflows.
- Remaining modal workflow screens and API routes are for future domain expansion, not shell hardening.

## Sprint ERP-03: General Ledger Foundations

Status: Chart of Accounts implemented as ERP-03-01. Fiscal Periods implemented as ERP-03-02. Journal Entries implemented as ERP-03-03. Trial Balance implemented as ERP-03-04.

ERP-03-01 implemented:

- `data/erp/chart_of_accounts.csv`.
- `app/backend/erp_chart_of_accounts.py` service.
- `GET /api/erp/gl/chart-of-accounts`.
- Preview and commit endpoints for create, update, and status change.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- General Ledger page with Chart of Accounts table, create/edit/status modal, validation errors, preview state, and confirmed commit.

ERP-03-01 validation:

- Account code is required and unique.
- Account name, type, and normal balance are required.
- Parent account code must exist if supplied.
- Retired parent accounts are rejected.
- Draft, Active, Blocked, and Retired statuses are supported.
- Invalid status transitions are rejected.
- Retired accounts cannot be reactivated by the current supported transition map.
- Blocked and Retired accounts are not postable.
- Preview paths do not mutate `data/erp/chart_of_accounts.csv`.

ERP-03-02 implemented:

- `data/erp/fiscal_periods.csv`.
- `app/backend/erp_fiscal_periods.py` service.
- `GET /api/erp/gl/fiscal-periods`.
- Preview and commit endpoints for create, update, and status change.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- General Ledger page with Fiscal Periods table, create/edit/status modal, validation errors, preview state, and confirmed commit.
- Posting-date helper: `FiscalPeriodsService.is_posting_date_open`.

ERP-03-02 validation:

- Fiscal year, period number, period name, start date, and end date are required.
- Period number is unique within fiscal year.
- Start date must be before or equal to end date.
- Period date ranges cannot overlap within the same fiscal year.
- Only one fiscal period may be Open per fiscal year.
- Closed periods cannot be edited unless explicitly reopened.
- Future, Open, Soft Closed, and Closed statuses are supported.
- Closed to Open requires an explicit reopen action and audit event.
- Preview paths do not mutate `data/erp/fiscal_periods.csv`.

ERP-03-03 implemented:

- `data/erp/journal_entries.csv`.
- `data/erp/journal_entry_lines.csv`.
- `app/backend/erp_journal_entries.py` service.
- `GET /api/erp/gl/journal-entries` and detail `GET /api/erp/gl/journal-entries/{journal_id}`.
- Preview and commit endpoints for create, update draft, submit, approve, reject, post, void, and return-to-draft.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- General Ledger page with Journal Entries table, create/edit/action modal, line-entry grid, live balance indicator, validation errors, preview state, and confirmed commit.

ERP-03-03 validation:

- Journal number is required and unique.
- Journal date, posting date, fiscal period, and description are required.
- Journals require at least two lines.
- Total debit must equal total credit and totals must be greater than zero.
- Lines require existing Chart of Accounts codes.
- Lines require Active posting accounts; Blocked, Retired, and non-posting accounts are rejected.
- Each line may have debit or credit, but not both.
- Posting date must resolve to the selected Open fiscal period through the fiscal-period helper.
- Only Draft journals may be edited.
- Supported transitions are Draft to Pending Approval or Voided, Pending Approval to Approved or Rejected, Rejected to Draft or Voided, and Approved to Posted.
- Posting rechecks open-period eligibility at post time.
- Posted and Voided journals are immutable.
- Preview paths do not mutate journal header or line CSV data.

ERP-03-04 implemented:

- `app/backend/erp_trial_balance.py` read-only report service.
- `GET /api/erp/reports/trial-balance`.
- Financial Reporting page with Trial Balance filters, run/reset actions, report totals, balanced/out-of-balance indicator, table, empty state, and error state.
- General Ledger page includes a lightweight link to the Trial Balance report.

ERP-03-04 calculation rules:

- Reads Chart of Accounts, Fiscal Periods, posted Journal Entries, and Journal Entry Lines from `data/erp`.
- Includes only journals with `status = Posted`.
- Excludes Draft, Pending Approval, Approved, Rejected, and Voided journals.
- Aggregates debit and credit line values by account.
- Derives net debit or net credit from debit total minus credit total.
- Excludes zero-activity accounts by default; optional `include_zero_activity=true` includes matching zero rows.
- Supports filters for fiscal year, fiscal period, posting date range, account code, and account type.
- GET report calls do not mutate CSV files or append workflow audit events.
- CSV export is a near-term follow-up and is not implemented in ERP-03-04.

Explicitly not implemented in ERP-03:

- GL Detail and Journal Register reporting, implemented later in ERP-09-02.
- Posted journal reversal workflow.
- Subledger workflows.
- Broader reporting workflows beyond Trial Balance.

## Sprint ERP-04: Accounts Payable Foundations

Status: Vendor Management implemented as ERP-04-01. Purchase Requisitions implemented as ERP-04-02. Purchase Orders implemented as ERP-04-03. Receiving implemented as ERP-04-04. AP Invoices are implemented in ERP-05-01. Payment Runs are implemented in ERP-05-02.

ERP-04-01 implemented:

- `data/erp/vendors.csv`.
- `app/backend/erp_vendors.py` service.
- `GET /api/erp/ap/vendors`.
- Preview and commit endpoints for create, update, and status change.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Accounts Payable page with Vendor Management table, create/edit/status modal, validation errors, preview state, and confirmed commit.
- Vendor transaction eligibility helper: `VendorManagementService.is_vendor_transaction_eligible`.
- Procurement placeholder copy now acknowledges AP vendor eligibility as a future purchase workflow dependency.

ERP-04-01 validation:

- Vendor number is required and unique.
- Vendor name, vendor type, payment terms, and default currency are required.
- Default currency is normalized to uppercase and must be a three-letter code.
- Contact email must be valid when supplied.
- Supported statuses are Draft, Active, On Hold, Blocked, and Inactive.
- Only Active vendors are eligible for AP invoice and procurement transactions.
- Invalid status transitions are rejected.
- Inactive-to-Active reactivation is deferred to a future explicit workflow.
- Banking reference changes are highlighted in audit request/result summaries.
- Preview paths do not mutate `data/erp/vendors.csv`.

Explicitly not implemented in ERP-04-01:

- AP invoices, implemented later in ERP-05-01.
- Payment runs, implemented later in ERP-05-02.
- Procurement workflows beyond requisitions and purchase orders.
- Inventory, AR, Fixed Assets Asset Register, Depreciation, Transfer/Disposal, reporting package, Financial Close Dashboard, and Financial Statements were implemented later; advanced close analytics remain future work.

ERP-04-02 implemented:

- `data/erp/requisitions.csv`.
- `data/erp/requisition_lines.csv`.
- `app/backend/erp_purchase_requisitions.py` service.
- `GET /api/erp/procurement/requisitions` and detail `GET /api/erp/procurement/requisitions/{requisition_id}`.
- Preview and commit endpoints for create, update Draft, submit, approve, reject, and cancel.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Procurement page with Purchase Requisitions table, create/edit/action modal, line-entry grid, live total, validation errors, preview state, and confirmed commit.
- Static approval-threshold scaffold documented for future ERP Admin configuration.
- PO-conversion eligibility helper: `PurchaseRequisitionsService.is_requisition_po_conversion_eligible`.

ERP-04-02 validation:

- Requisition number is required and unique.
- Requester, requested date, needed-by date, business justification, and currency are required.
- Department or cost center is required.
- Needed-by date cannot be before requested date.
- At least one line is required.
- Quantity must be greater than zero.
- Unit price must be greater than or equal to zero.
- Line amount equals quantity multiplied by unit price; blank line amount is computed.
- Total amount equals the sum of line amounts.
- Currency is normalized to uppercase and must be a three-letter code.
- Preferred vendor is optional but must reference an Active vendor when supplied.
- GL account code is optional but must reference an Active posting account when supplied.
- Only Draft requisitions may be edited.
- Supported transitions are Draft to Pending Approval, Pending Approval to Approved or Rejected, Draft to Canceled, and Rejected to Canceled.
- Approved to Converted to PO is performed by the Purchase Orders conversion workflow rather than a requisition status action.
- Rejected resubmission is deferred to a future explicit workflow.
- Converted to PO and Canceled requisitions are immutable.
- Preview paths do not mutate requisition header or line CSV data.

Explicitly not implemented in ERP-04-02:

- Receiving.
- AP invoice matching, implemented later in ERP-05-01.
- Payment runs, implemented later in ERP-05-02.
- Inventory, AR, Fixed Assets Asset Register, Depreciation, Transfer/Disposal, reporting package, Financial Close Dashboard, and Financial Statements were implemented later; advanced close analytics remain future work.

ERP-04-03 implemented:

- `data/erp/purchase_orders.csv`.
- `data/erp/purchase_order_lines.csv`.
- `app/backend/erp_purchase_orders.py` service.
- `GET /api/erp/procurement/purchase-orders` and detail `GET /api/erp/procurement/purchase-orders/{po_id}`.
- Preview and commit endpoints for direct create, Approved requisition conversion, Draft update, submit, approve, reject, issue, and cancel.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Procurement page with Purchase Orders table, direct create modal, create-from-requisition flow, edit/action modal, line-entry grid, live subtotal/tax/shipping/total, validation errors, preview state, and confirmed commit.
- Conversion commit creates PO records and updates the source requisition to Converted to PO.
- Receiving helper: `PurchaseOrdersService.is_purchase_order_receiving_eligible`.
- AP Invoice Matching helper: `PurchaseOrdersService.is_purchase_order_invoice_matching_eligible`.

ERP-04-03 validation:

- PO number is required and unique.
- Vendor is required and must be Active through AP Vendor Management eligibility.
- Buyer, order date, expected delivery date, payment terms, and currency are required.
- Department or cost center is required.
- Expected delivery date cannot be before order date.
- At least one line is required.
- Quantity ordered must be greater than zero.
- Quantity received initializes to zero.
- Unit price, tax, and shipping must be greater than or equal to zero.
- Line amount equals quantity ordered multiplied by unit price; blank line amount is computed.
- Subtotal equals the sum of line amounts.
- Total equals subtotal plus tax and shipping.
- Source requisition, when supplied, must be Approved and PO-conversion eligible.
- GL account code is optional but must reference an Active posting account when supplied.
- Only Draft POs may be edited.
- Supported transitions are Draft to Pending Approval, Pending Approval to Approved or Rejected, Approved to Issued, Draft to Canceled, Rejected to Canceled, and Approved to Canceled.
- Issued and Partially Received POs are eligible for Receiving. Receipt commits update PO line `quantity_received` and recalculate Partially Received or Received status.
- Manual close and revisions are reserved for future workflows.
- Partially Received, Received, Closed, and Canceled POs are immutable.
- Preview paths do not mutate PO or requisition CSV data.

Explicitly not implemented in ERP-04-03:

- Payment runs, implemented later in ERP-05-02, and vendor payments.
- PO revision and manual close workflows.
- Inventory, AR, Fixed Assets Asset Register, Depreciation, Transfer/Disposal, reporting package, Financial Close Dashboard, and Financial Statements were implemented later; advanced close analytics remain future work.

ERP-04-04 implemented:

- `data/erp/receipts.csv`.
- `data/erp/receipt_lines.csv`.
- `app/backend/erp_receiving.py` service.
- `GET /api/erp/procurement/receipts` and detail `GET /api/erp/procurement/receipts/{receipt_id}`.
- `GET /api/erp/procurement/receipts/po/{po_id}/matching-quantities` for AP invoice matching.
- Preview and commit endpoints for create receipt and void receipt.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Receipt commits write receipt header/line records, update PO line `quantity_received`, and recalculate PO status.
- Void commits mark posted receipts Voided, reverse PO line received quantities, and recalculate PO status.
- Procurement page now includes Purchase Requisitions, Purchase Orders with received quantity visibility, and Receiving with receipt table/create/void modal workflows.

ERP-04-04 validation:

- Receipt number is required and unique.
- Purchase order is required and must exist.
- Only Issued and Partially Received POs are eligible for new receipts.
- Draft, Pending Approval, Approved, Rejected, Canceled, Closed, and Received POs are rejected for new receiving.
- Received date and receiver are required.
- At least one receipt line is required.
- Each receipt line must reference an existing PO line on the selected PO.
- Quantity received must be greater than zero.
- Accepted plus rejected quantity must equal received quantity.
- Received quantity cannot exceed remaining ordered quantity.
- Over-receipt tolerance is documented as future ERP Administration configuration.
- Void requires a Posted receipt and a void reason.
- Preview paths do not mutate receipt CSV files or purchase order CSV files.

Explicitly not implemented in ERP-04-04:

- Payment runs, implemented later in ERP-05-02, and vendor payments.
- Inventory Item Master and Warehouses, implemented later in ERP-06-01, and inventory transactions.
- PO revision and manual close workflows.
- AR, Fixed Assets Asset Register, Depreciation, Transfer/Disposal, reporting package beyond Trial Balance, Financial Close Dashboard, and Financial Statements were implemented later; advanced close analytics remain future work.

## Sprint ERP-05: Accounts Payable Invoices and Payment Runs

Status: AP Invoices and PO/Receipt Matching implemented as ERP-05-01. Payment Runs implemented as ERP-05-02.

ERP-05-01 implemented:

- `data/erp/ap_invoices.csv`.
- `data/erp/ap_invoice_lines.csv`.
- `data/erp/ap_invoice_matches.csv`.
- `app/backend/erp_ap_invoices.py` service.
- `GET /api/erp/ap/invoices` and detail `GET /api/erp/ap/invoices/{ap_invoice_id}`.
- Preview and commit endpoints for create, Draft update, match, submit, approve, reject, post, and void.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Non-PO invoices with line-level GL distributions.
- PO-backed invoices that validate against Active vendors, PO invoice-matching eligibility, receipt-backed quantities, and remaining uninvoiced received quantities.
- Match detail persistence with quantity and price variance fields.
- Accounting impact preview that summarizes AP liability credit and line/tax/shipping debit distributions; automated GL journal creation is deferred.
- Payment eligibility helper: `APInvoicesService.is_invoice_payment_eligible`.
- Accounts Payable page now includes Vendor Management and AP Invoices with invoice table, create/edit/action modal, matching preview, accounting impact preview, and status/match/payment visibility.

ERP-05-01 validation:

- Invoice number is required and unique.
- Vendor is required and must be Active.
- Vendor invoice number is required and unique per vendor.
- Invoice type supports Non-PO and PO-Backed.
- Invoice date and due date are required; due date cannot be before invoice date.
- Currency is normalized to uppercase and must be a three-letter code.
- At least one invoice line is required.
- Quantity invoiced must be greater than zero.
- Unit price, tax, and shipping must be greater than or equal to zero.
- Line amount equals quantity invoiced multiplied by unit price.
- Subtotal equals line totals; total equals subtotal plus tax and shipping.
- Non-PO invoice lines require Active posting GL accounts.
- Supplied GL account codes must reference Active posting accounts.
- PO-backed invoices require an invoice-matching-eligible PO and matching vendor.
- PO-backed invoice quantities cannot exceed received or remaining uninvoiced receipt quantities.
- Matching preview shows quantity and price variance and does not mutate invoice, PO, receipt, or match CSV data.
- Posting requires posting date and an Open fiscal period matching that date.
- Posted, Voided, Payment Scheduled, and Paid invoices are immutable.

Explicitly not implemented in ERP-05-01:

- Payment runs, implemented later in ERP-05-02, and vendor payments.
- Automated GL journal entry creation for AP invoice posting.
- Posted invoice reversal or credit memo workflow.
- AP Aging and Vendor Balance reports, implemented later in ERP-09-01; vendor statements remain future work.
- AR Customer Management, implemented later in ERP-07-01, AR invoices, implemented later in ERP-07-02, Inventory Item Master and Warehouses, implemented later in ERP-06-01, inventory transactions, Fixed Assets Asset Register, implemented later in ERP-08-01, depreciation and transfer/disposal workflows, and Financial Close Dashboard, implemented later in ERP-09-03.

ERP-05-02 implemented:

- `data/erp/payment_runs.csv`.
- `data/erp/payment_run_lines.csv`.
- `app/backend/erp_payment_runs.py` service.
- `GET /api/erp/ap/payment-runs`, detail `GET /api/erp/ap/payment-runs/{payment_run_id}`, and eligible invoice `GET /api/erp/ap/payment-runs/eligible-invoices`.
- `GET /api/erp/ap/payment-runs/cash-management-obligations` helper surface for future Cash Management to read Scheduled and Paid AP obligations.
- Preview and commit endpoints for create, Draft update, submit, approve, reject, schedule, mark paid, cancel, and void.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Payment run header and line persistence with source workflow and source operation linkage.
- Eligible invoice selection using the AP invoice payment eligibility helper and Active vendor status validation.
- Scheduled payment run commits update included AP invoice `payment_status` values to `Payment Scheduled`.
- Paid payment run commits require a payment reference and update included AP invoice `payment_status` values to `Paid`.
- Scheduled void commits revert invoice payment status where no later active payment run owns the invoice.
- Accounts Payable page now includes Vendor Management, AP Invoices, and Payment Runs with table, create/edit/action modal, eligible invoice selector, live totals, preview state, status badges, validation display, and confirmed commit.

ERP-05-02 validation:

- Payment run number is required and unique.
- Payment date, payment method, currency, actor, and at least one line are required.
- Currency is normalized to uppercase and must be a three-letter code.
- Payment method must be one of ACH, Check, Wire, Virtual Card, or Manual.
- Selected invoices must be Posted, unpaid, unheld, not Voided, vendor Active, and not already in another active Scheduled or Paid payment run.
- Payment amounts must be greater than zero and cannot exceed the open invoice amount.
- Discounts must be non-negative and less than the payment amount.
- Net payment amount equals payment amount minus discount amount, and total payment amount equals the line net total.
- Draft payment runs may be edited; Pending Approval, Scheduled, Paid, Voided, and Canceled runs are protected by workflow transitions.
- Supported transitions include Draft to Pending Approval or Canceled, Pending Approval to Approved or Rejected, Approved to Scheduled or Canceled, Scheduled to Paid or Voided.
- Paid, Voided, and Canceled payment runs are immutable.
- Preview paths do not mutate payment run, payment run line, AP invoice, or audit files.

Explicitly not implemented in ERP-05-02:

- Cash Management bank ledger posting and bank account master data, implemented later in ERP-11-01; bank reconciliation implemented later in ERP-11-02.
- Automated General Ledger journal entry creation for AP payments.
- Vendor payment file generation, positive pay, and remittance advice output.
- Paid payment reversal workflow.
- Rejected payment run resubmission to Draft.
- AP Aging and Vendor Balance reports, implemented later in ERP-09-01.

## Sprint ERP-06: Inventory Foundations

Status: Item Master and Warehouses implemented as ERP-06-01. Inventory Transactions implemented as ERP-06-02. Cycle Counts implemented as ERP-06-03. Inventory Valuation read-only reporting implemented as ERP-06-04. Inventory valuation postings, receiving-to-inventory movement integration, FIFO/Average Cost operational costing, reservations, and lot/batch/serial tracking remain unimplemented.

ERP-06-01 implemented:

- `data/erp/items.csv`.
- `data/erp/warehouses.csv`.
- `app/backend/erp_inventory.py` service.
- `GET /api/erp/inventory/items`.
- Preview and commit endpoints for item create, Draft update, and status change.
- `GET /api/erp/inventory/warehouses`.
- Preview and commit endpoints for warehouse create, Draft update, and status change.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Inventory page with Item Master and Warehouses tables, create/edit/status modals, validation errors, preview state, and confirmed commit.
- Item helper surfaces for transaction eligibility, inventory tracking, and standard cost lookup.
- Warehouse helper surface for transaction eligibility.

ERP-06-01 validation:

- Item number is required and unique.
- Item name, item type, category, and unit of measure are required.
- Item type supports Inventory, Non-Inventory, Service, and Consumable.
- Track-inventory values must be boolean-compatible.
- Standard cost must be non-negative when supplied.
- Tracked items require a supported valuation method: Standard Cost, Average Cost, or FIFO.
- Active tracked items require standard cost and valuation method.
- Optional item GL account codes must reference Active posting Chart of Accounts records.
- Item statuses support Draft, Active, Blocked, Inactive, and Retired.
- Blocked, Inactive, and Retired items are not transaction eligible.
- Warehouse code is required and unique.
- Warehouse name, warehouse type, site code, and country are required.
- Warehouse type supports Main, Regional, Production, Distribution, and Virtual.
- Allow-negative-stock values must be boolean-compatible.
- Warehouse statuses support Draft, Active, Blocked, Inactive, and Retired.
- Blocked, Inactive, and Retired warehouses are not transaction eligible.
- Invalid item and warehouse status transitions are rejected.
- Preview paths do not mutate `data/erp/items.csv`, `data/erp/warehouses.csv`, or audit files.

Explicitly not implemented in ERP-06-01:

- Inventory transactions or on-hand balance records, implemented later in ERP-06-02.
- Inventory valuation reporting, implemented later in ERP-06-04, and source-linked GL posting, implemented later in ERP-13-02.
- Receiving integration that creates inventory movements.
- Cycle counts, physical counts, or reservations.
- Lot, batch, or serial tracking workflows.

ERP-06-02 implemented:

- `data/erp/inventory_transactions.csv`.
- `data/erp/inventory_transaction_lines.csv`.
- `app/backend/erp_inventory_transactions.py` service.
- `GET /api/erp/inventory/transactions` and detail `GET /api/erp/inventory/transactions/{inventory_transaction_id}`.
- `GET /api/erp/inventory/stock-balances` and item/warehouse balance lookup.
- Preview and commit endpoints for transaction create and Draft update.
- Preview and commit endpoints for post and void actions.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Receipt, Issue, Transfer, and Adjustment transaction types.
- Draft, Posted, and Voided statuses.
- Derived stock balances from Posted transaction lines only.
- Draft and Voided transactions excluded from stock balances.
- Inventory page with Inventory Transactions table, create/edit/post/void modal, line-entry grid, stock availability warnings, preview state, Stock Balances table, and confirmed commit.
- Reusable helpers for current stock balance, stock availability, transaction history, and standard-cost valuation input.

ERP-06-02 validation:

- Transaction number is required and unique.
- Transaction type and transaction date are required.
- At least one transaction line is required.
- Lines require an existing Active inventory-tracked item.
- Lines require Active warehouses for source and destination references.
- Quantity must be greater than zero.
- Unit cost must be greater than or equal to zero.
- Blank unit cost defaults from Item Master standard cost.
- Total cost equals quantity multiplied by unit cost.
- Receipt requires destination warehouse.
- Issue requires source warehouse.
- Transfer requires source and destination warehouses, and they cannot match.
- Adjustment requires reason code and Increase or Decrease movement direction.
- Issue, Transfer, and Decrease Adjustment reject insufficient stock unless the relevant warehouse allows negative stock.
- Draft transactions may be edited and posted.
- Posted transactions may be voided but not edited or posted again.
- Voided transactions are immutable and do not affect stock balances.
- Preview paths do not mutate transaction CSVs, stock balances, or audit files.

Explicitly not implemented in ERP-06-02:

- Cycle counts or count variance approval.
- Procurement Receiving auto-creation of inventory transactions.
- Inventory valuation reporting, implemented later in ERP-06-04.
- Automated General Ledger journal entry creation for inventory movements.
- Lot, batch, serial, reservation, or allocation workflows.

ERP-06-03 implemented:

- `data/erp/cycle_counts.csv`.
- `data/erp/cycle_count_lines.csv`.
- `app/backend/erp_cycle_counts.py` service.
- `GET /api/erp/inventory/cycle-counts` and detail `GET /api/erp/inventory/cycle-counts/{cycle_count_id}`.
- Preview and commit endpoints for create, Draft update, start, enter results, submit, approve, reject, post adjustments, and cancel.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Cycle, Full, Spot, and ABC count types.
- Draft, Counting, Pending Review, Approved, Posted, Rejected, and Canceled statuses.
- System quantities derived from posted stock balances at create/start time.
- Variance quantity and value calculation from counted quantity, system quantity, and Item Master standard cost.
- Approved variance posting creates and posts an Inventory Transaction of type Adjustment where variances exist.
- Zero-variance approved counts can be posted without creating an adjustment transaction.
- Inventory page with Cycle Counts table, create/edit/results/action modal, line-entry grid, live variance summary, status badges, validation display, preview state, and confirmed commit.
- Reusable helpers for cycle count variance history, open cycle count summary, and posted adjustment linkage summary.

ERP-06-03 validation:

- Count number is required and unique.
- Count type, warehouse, count date, and at least one line are required.
- Warehouses must exist and be Active.
- Counted items must exist, be Active, and be inventory-tracked.
- Blocked, Inactive, Retired, and non-inventory-tracked items are rejected.
- Duplicate item lines for the same warehouse are rejected.
- Counted quantity may remain blank in Draft or Counting, but is required before submit.
- Counted quantity cannot be negative.
- Variance quantity must equal counted quantity minus system quantity.
- Variance value must equal variance quantity multiplied by unit cost.
- Variance reason code is required when variance quantity is non-zero.
- Supported transitions are Draft to Counting, Counting to Pending Review or Canceled, Pending Review to Approved or Rejected, Approved to Posted, and Rejected to Canceled.
- Rejected-to-Counting recount behavior is documented as future work and is not implemented.
- Posted and Canceled counts are immutable.
- Preview paths do not mutate cycle count CSV files, inventory transaction CSV files, stock balances, or audit files.

Explicitly not implemented in ERP-06-03:

- Procurement Receiving auto-creation of inventory transactions.
- Inventory valuation reports, implemented later in ERP-06-04.
- Automated General Ledger journal entry creation for count adjustments.
- Recount workflow from Rejected back to Counting.
- Lot, batch, serial, reservation, or allocation workflows.

ERP-06-04 implemented:

- `app/backend/erp_inventory_valuation.py` read-only report service.
- `GET /api/erp/reports/inventory-valuation`.
- Reads Item Master, Warehouses, Inventory Transactions, Inventory Transaction Lines, and Cycle Count files without mutating CSV data.
- Includes only Posted inventory transactions; Draft and Voided inventory transactions are excluded.
- Derives receipt, issue, transfer, and adjustment quantities by item and warehouse.
- Reflects Cycle Count variance effects through posted Inventory Transaction Adjustment records.
- Uses Item Master Standard Cost as the report valuation basis.
- Surfaces missing or invalid Standard Cost through row-level `has_missing_cost`, report-level `missing_cost_count`, and valuation notes without crashing.
- Supports filters for as-of date, item, warehouse, category, item type, valuation method, and zero-quantity inclusion.
- Financial Reporting page now renders Inventory Valuation alongside Trial Balance, with filters, totals, missing-cost warning, table, error state, and empty state.
- Inventory page Stock Balances panel links to the Inventory Valuation report.

ERP-06-04 validation:

- Empty report returns 200 and does not create data files.
- Draft and Voided inventory transactions are excluded.
- Posted receipts, issues, transfers, and adjustments affect report quantities as expected.
- Cycle-count-posted adjustment transactions are reflected in valuation.
- Quantity, inventory value, and report total value calculate from Standard Cost.
- Item number, warehouse code, category, as-of date, and include-zero-quantity filters are covered.
- Missing Standard Cost is visible and non-breaking.
- Report GET does not mutate operational CSV files and does not append workflow audit events.

Explicitly not implemented in ERP-06-04:

- FIFO or Average Cost operational costing.
- Automatic Procurement Receiving inventory movement integration.
- General Ledger inventory posting or inventory valuation journal entries.
- Lot, batch, serial, reservation, or allocation workflows.
- CSV export; this remains a near-term reporting follow-up.

## Sprint ERP-07: Accounts Receivable Foundations

Status: Customer Management implemented as ERP-07-01. AR Invoices implemented as ERP-07-02. Cash Receipts implemented as ERP-07-03. AR Aging and Customer Balance reports implemented as ERP-07-04. Collections, credit memos/reversals, and full customer statements remain unimplemented.

ERP-07-01 implemented:

- `data/erp/customers.csv`.
- `app/backend/erp_customers.py` service.
- `GET /api/erp/ar/customers`.
- Preview and commit endpoints for customer create, update, and status change.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Draft, Active, Credit Hold, Blocked, and Inactive statuses.
- Customer invoice eligibility helper for AR invoices.
- Customer credit-hold helper for future invoice posting and collections controls.
- Customer balance scaffold remains zero-balance while AR Invoices expose posted open balances for Cash Receipts.
- Accounts Receivable page with Customer Management table, create/edit/status modal, validation errors, preview state, invoice eligibility indicator, credit hold indicator, status badges, and confirmed commit.

ERP-07-01 validation:

- Customer number is required and unique.
- Customer name, customer type, payment terms, default currency, and billing country are required.
- Default currency is normalized to uppercase three-letter currency format.
- Credit limit must be valid and greater than or equal to zero.
- Contact email must be valid when supplied.
- Active customers are eligible for AR invoice creation.
- Credit Hold, Draft, Blocked, and Inactive customers are not eligible for new invoices.
- Supported transitions are Draft to Active or Inactive, Active to Credit Hold/Blocked/Inactive, Credit Hold to Active/Blocked/Inactive, and Blocked to Credit Hold/Inactive.
- Inactive-to-Active requires a future explicit reactivation workflow and is rejected.
- Preview paths do not mutate `data/erp/customers.csv` or audit files.

Explicitly not implemented in ERP-07-01:

- AR invoice entry, approval, posting, voiding, and balance updates, implemented later in ERP-07-02.
- Cash receipt entry or cash application, implemented later in ERP-07-03.
- AR aging, implemented later in ERP-07-04; customer statements, collections, and credit override workflow remain future work.
- General Ledger posting for AR subledger activity.

ERP-07-02 implemented:

- `data/erp/ar_invoices.csv`.
- `data/erp/ar_invoice_lines.csv`.
- `data/erp/ar_invoice_distributions.csv`.
- `app/backend/erp_ar_invoices.py` service.
- `GET /api/erp/ar/invoices` and detail `GET /api/erp/ar/invoices/{ar_invoice_id}`.
- Preview and commit endpoints for create, Draft update, submit, approve, reject, post, and void.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Customer invoice eligibility and credit-hold checks through Customer Management helpers.
- Optional revenue account validation through Chart of Accounts when line account codes are supplied.
- Posting-date validation through the Fiscal Periods Open-period helper.
- Accounting impact preview and persisted AR invoice distribution rows for debit receivables and credit revenue/tax/shipping plus discount offsets.
- Open AR invoice balance helper, customer open balance helper, cash receipt application eligibility helper, and AR aging input helper for Cash Receipts and ERP-07-04 AR Aging reports.
- Accounts Receivable page with Customer Management and AR Invoices sections, invoice table, create/edit/action modal, line-entry grid, live totals, accounting preview, credit-hold warning, validation errors, preview state, and confirmed commit.

ERP-07-02 validation:

- Invoice number is required and unique.
- Customer is required, must exist, and must be Active for invoice creation.
- Credit Hold customers block posting unless an explicit override and reason are supplied.
- Draft, Blocked, and Inactive customers are rejected.
- Invoice date and due date are required; due date cannot be before invoice date.
- Currency is normalized to uppercase three-letter format.
- At least one invoice line is required.
- Quantity must be greater than zero.
- Unit price, tax, shipping, and discount must be greater than or equal to zero.
- Line amount equals quantity multiplied by unit price; blank line amount is computed.
- Subtotal equals line totals; total equals subtotal plus tax and shipping minus discount.
- Revenue account code is optional, but supplied codes must reference Active posting accounts.
- Draft invoices may be edited.
- Pending Approval invoices may be approved or rejected.
- Approved invoices may be posted after Open-period validation.
- Draft and Rejected invoices may be voided.
- Posted and Voided invoices are immutable.
- Posted invoices expose `open_amount` for Cash Receipts.
- Preview paths do not mutate AR invoice header, line, distribution, or audit files.

Explicitly not implemented in ERP-07-02:

- Cash receipt entry or cash application, implemented later in ERP-07-03.
- AR aging report UI/API beyond the helper input surface, implemented later in ERP-07-04.
- Customer statements, collections workflows, credit memos, and posted invoice reversal workflows.
- Automated General Ledger journal entry creation for AR invoice posting.

ERP-07-03 implemented:

- `data/erp/cash_receipts.csv`.
- `data/erp/cash_receipt_applications.csv`.
- `app/backend/erp_cash_receipts.py` service.
- `GET /api/erp/ar/cash-receipts`, detail `GET /api/erp/ar/cash-receipts/{cash_receipt_id}`, and eligible invoice `GET /api/erp/ar/cash-receipts/eligible-invoices`.
- Preview and commit endpoints for create, Draft update, Draft application replacement, post, and void.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Active-customer validation through Customer Management helpers.
- Eligible AR invoice selection through AR Invoice Posted open-balance helpers.
- Draft cash receipts persist without mutating AR invoices.
- Posting validates posting date and period through the Fiscal Periods Open-period helper, then reduces AR invoice `open_amount` and sets payment status to `Partially Paid` or `Paid`.
- Voiding posted receipts restores invoice open amount and payment status when the invoice balance still matches the posted application state.
- Unapplied cash helper, customer cash receipt history helper, customer balance reporting helper, and AR aging adjusted input helper.
- Accounts Receivable page with Cash Receipts section, receipt table, create/edit/action modal, eligible invoice selector, application grid, live applied/unapplied totals, accounting-impact preview, validation errors, preview state, status badges, and confirmed commit.

ERP-07-03 validation:

- Receipt number is required and unique.
- Customer is required, must exist, and must be Active.
- Receipt date is required.
- Posting date and period are required for posting and must resolve to an Open fiscal period.
- Payment method is required; ACH, Check, Wire, Card, and Electronic receipts require a payment reference.
- Currency is normalized to uppercase three-letter format.
- Receipt amount must be greater than zero.
- Application lines are optional for fully unapplied cash.
- Application lines must reference Posted AR invoices for the same customer and matching currency.
- Application amount must be greater than zero and cannot exceed invoice open amount.
- Discount and writeoff amounts must be greater than or equal to zero.
- Invoice open amount after application equals open amount before minus application, discount, and writeoff.
- Applied amount sums cash application amounts only; discounts and writeoffs reduce invoice balance but do not consume receipt cash.
- Unapplied amount equals receipt amount minus applied cash and cannot be negative.
- Draft receipts may be edited; Posted receipts are immutable except void; Voided receipts are immutable.
- Preview paths do not mutate cash receipt, application, AR invoice, or audit files.

Explicitly not implemented in ERP-07-03:

- AR aging report UI/API beyond the adjusted helper input surface, implemented later in ERP-07-04.
- Collections workflows, customer statements, credit memos, and posted AR invoice reversal workflows.
- Bank reconciliation, bank deposit matching, and Cash Management ledger posting.
- Automated General Ledger journal entry creation for cash receipt posting.

ERP-07-04 implemented:

- `app/backend/erp_ar_reports.py` read-only reporting service.
- `GET /api/erp/reports/ar-aging`.
- `GET /api/erp/reports/customer-balances`.
- Financial Reporting page AR Aging section with as-of date, customer, status, currency, aging bucket, and zero-balance filters; bucket totals; table; empty state; and error state.
- Financial Reporting page Customer Balance section with as-of date, customer, status, currency, zero-balance, and unapplied-cash filters; balance totals; table; empty state; and error state.
- Accounts Receivable page link to AR reports.
- Posted AR invoice inclusion only; Draft, Pending Approval, Approved, Rejected, and Voided AR invoices excluded.
- Paid zero-open invoice inclusion only when requested.
- Cash Receipt effects reflected through invoice `open_amount` and `payment_status`.
- Unapplied Posted cash shown separately and used in Customer Balance net balance when requested.
- Currency-grouped totals to prevent silent multi-currency mixing.
- Read-only GET behavior with no CSV mutation and no workflow audit append.

ERP-07-04 validation:

- Empty AR Aging and Customer Balance reports return HTTP 200.
- Non-Posted AR invoice statuses are excluded.
- Posted unpaid, Partially Paid, and optional Paid zero-open invoices report correctly.
- Voided cash receipts do not reduce AR balances.
- Days past due, Current, 1-30, 31-60, 61-90, and Over 90 buckets calculate correctly.
- AR Aging bucket totals, Customer Balance aggregation, unapplied cash, net balance, customer/status/currency/as-of filters, multi-currency totals, report immutability, and no-audit behavior are covered in `tests/test_erp_ar_reports.py`.

Explicitly not implemented in ERP-07-04:

- Collections workflows.
- Customer statements.
- Credit memos or posted AR invoice reversal workflows.
- Bank reconciliation, bank deposit matching, and Cash Management ledger posting.
- Posted depreciation reversal and fixed asset lifecycle reversal; Financial Close Dashboard was implemented later in ERP-09-03.
- CSV export; this remains a near-term reporting follow-up.

## Sprint ERP-08: Fixed Assets Foundations

Status: Fixed Assets Asset Register and Acquisition implemented as ERP-08-01. Depreciation Schedules and Depreciation Posting implemented as ERP-08-02. Asset Transfers and Asset Disposals implemented as ERP-08-03. Fixed Asset reports implemented as ERP-08-04. Depreciation journal posting, posted depreciation reversal, transfer/disposal reversal, and impairment accounting remain unimplemented. Financial Close Dashboard was implemented later in ERP-09-03.

ERP-08-01 implemented:

- `data/erp/fixed_assets.csv`.
- `app/backend/erp_fixed_assets.py` service.
- `GET /api/erp/fa/fixed-assets` and detail `GET /api/erp/fa/fixed-assets/{asset_id}`.
- Preview and commit endpoints for fixed asset create, Draft update, capitalization/activation, and status change.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Chart of Accounts validation for supplied asset, accumulated depreciation, depreciation expense, and gain/loss account codes.
- Fiscal Period Open-period validation for capitalization when posting date and period are supplied.
- Accounting impact preview with asset account coding and book value scaffold.
- Depreciation readiness indicators for future schedule generation.
- Depreciable asset eligibility helper, Active fixed asset lookup helper, asset book value helper, and asset register reporting input helper.
- Fixed Assets page with Asset Register table, create/edit/capitalize/status modal, validation errors, preview state, capitalization status badges, asset status badges, and confirmed commit.

ERP-08-01 validation:

- Asset number is required and unique.
- Asset name, asset category, asset type, acquisition date, and depreciation method are required.
- Acquisition cost and salvage value must be greater than or equal to zero.
- Salvage value cannot exceed acquisition cost.
- Depreciable basis equals acquisition cost minus salvage value.
- Useful life months are required and greater than zero for depreciable assets.
- Accumulated depreciation initializes to zero and net book value initializes to acquisition cost.
- Supplied GL account codes must reference Active posting accounts.
- Capitalization requires placed-in-service date for depreciable assets and validates Open Fiscal Period posting eligibility when posting fields are supplied.
- Draft assets may be edited; Active assets are not editable through the draft edit workflow; Retired and Disposed assets are immutable.
- Invalid status transitions are rejected, including direct Draft to Active outside capitalization and Active to Disposed without a future disposal workflow.
- Preview paths do not mutate fixed asset CSV data or workflow audit files.

Explicitly not implemented in ERP-08-01:

- Depreciation schedule generation and posting, implemented later in ERP-08-02.
- Depreciation journal posting.
- Automated GL journal entry creation for acquisition or capitalization.
- Asset transfer workflow, implemented later in ERP-08-03.
- Asset disposal workflow, implemented later in ERP-08-03.
- Impairment accounting.
- Fixed asset close checks.

ERP-08-02 implemented:

- `data/erp/depreciation_schedules.csv`.
- `data/erp/depreciation_schedule_lines.csv`.
- `app/backend/erp_depreciation.py` service.
- `GET /api/erp/fa/depreciation-schedules` and detail `GET /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}`.
- Preview and commit endpoints for schedule generation, Draft update, submit, approve, reject, post, and void.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Straight Line monthly schedule generation with final-line rounding adjustment.
- Open Fiscal Period validation for depreciation posting.
- Active posting Chart of Accounts validation for asset depreciation expense and accumulated depreciation account codes.
- Posting updates schedule status, line statuses, fixed asset accumulated depreciation, and fixed asset net book value.
- Depreciation forecast helper, posted depreciation by asset helper, fixed asset net book value helper, and fixed asset close readiness helper.
- Fixed Assets page with Depreciation Schedules table, generate/edit/action modal, generated line preview, accounting impact preview, status badges, approval display, and confirmed commit.

ERP-08-02 validation:

- Schedule number is required and unique.
- Asset ID or asset number is required, and the asset must exist.
- Asset must be Active, Capitalized, depreciable, and Straight Line.
- Depreciation method `None` assets are rejected for schedule generation.
- Acquisition cost, salvage value, depreciable basis, useful life months, depreciation start date, and placed-in-service date relationships are validated.
- Total scheduled depreciation cannot exceed remaining depreciable basis, and generated lines cannot exceed useful life months.
- Draft schedules may be edited and submitted; Pending Approval schedules may be approved or rejected; Approved schedules may be posted; Draft and Rejected schedules may be voided.
- Posting requires posting date, period ID, Open Fiscal Period validation, and depreciation GL account coding.
- Posted and Voided schedules are immutable.
- Preview paths do not mutate schedule, line, fixed asset, or audit files.

Explicitly not implemented in ERP-08-02:

- Automated General Ledger journal entry creation for depreciation posting.
- Posted depreciation reversal.
- Asset transfer workflow, implemented later in ERP-08-03.
- Asset disposal workflow, implemented later in ERP-08-03.
- Impairment accounting.
- Financial Close Dashboard, implemented later in ERP-09-03.

ERP-08-03 implemented:

- `data/erp/fixed_asset_transfers.csv`.
- `data/erp/fixed_asset_disposals.csv`.
- `app/backend/erp_fixed_asset_lifecycle.py` transfer and disposal services.
- `GET /api/erp/fa/fixed-asset-transfers` and detail `GET /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}`.
- `GET /api/erp/fa/fixed-asset-disposals` and detail `GET /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}`.
- Preview and commit endpoints for transfer and disposal create, Draft update, submit, approve, reject, post, and void.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- Transfer posting updates fixed asset location, department, and custodian.
- Disposal posting calculates gain/loss from current book value, marks the asset Disposed, sets active net book value to zero, and preserves disposal book-value details.
- Disposal posting validates Open Fiscal Period eligibility and supplied disposal GL account codes.
- Approved unposted depreciation schedules block disposal posting.
- Transfer history, disposal history, disposed asset register, lifecycle history, and fixed asset close readiness helper surfaces.
- Fixed Assets page with Asset Transfers and Asset Disposals tables, create/edit/action modals, before/after preview, book value and gain/loss preview, status badges, approval display, validation errors, and confirmed commit.

ERP-08-03 validation:

- Transfer and disposal numbers are required and unique.
- Asset ID or asset number is required, and the asset must exist.
- Assets must be Active and Capitalized.
- Retired and Disposed assets cannot be transferred or disposed again.
- Transfers require transfer date, reason code, and at least one changed location, department, or custodian.
- Disposals require disposal date, disposal method, non-negative proceeds/costs, and calculated gain/loss.
- Disposal posting requires posting date, period ID, Open Fiscal Period validation, and no Approved unposted depreciation schedules for the asset.
- Draft records may be edited and submitted; Pending Approval records may be approved or rejected; Approved records may be posted; Draft and Rejected records may be voided.
- Posted and Voided records are immutable.
- Preview paths do not mutate transfer, disposal, fixed asset, or audit files.

Explicitly not implemented in ERP-08-03:

- Source-linked General Ledger journal creation for depreciation or disposal.
- Posted transfer reversal.
- Posted disposal reversal.
- Posted depreciation reversal.
- Impairment accounting.
- Financial Close Dashboard, implemented later in ERP-09-03.

ERP-08-04 implemented:

- `app/backend/erp_fixed_asset_reports.py` read-only Fixed Assets reporting service.
- `GET /api/erp/reports/fixed-asset-register`.
- `GET /api/erp/reports/depreciation-forecast`.
- `GET /api/erp/reports/fixed-asset-disposals`.
- Fixed Asset Register report over committed asset records, posted depreciation effects, latest posted transfer dates, and posted disposal context.
- Depreciation Forecast report over Active, Capitalized, depreciable assets with remaining depreciable amount, remaining life, projected depreciation, projected accumulated depreciation, and projected net book value.
- Disposal Register report over fixed asset disposal workflow records with posted/non-posted status visibility, book value before disposal, proceeds, costs, and gain/loss totals.
- Financial Reporting page sections for Fixed Asset Register, Depreciation Forecast, and Disposal Register with filters, run/reset actions, totals, tables, empty states, and error states.
- Fixed Assets page includes a lightweight link to the Fixed Assets reports.

ERP-08-04 calculation and audit rules:

- Fixed Asset Register includes Capitalized assets by default and excludes Disposed and Retired assets unless requested.
- Posted depreciation schedules are reflected in accumulated depreciation and net book value.
- Latest posted transfers are reflected through the current asset location/department/custodian and `last_transfer_date`.
- Depreciation Forecast excludes Disposed, Retired, and non-depreciable assets by default.
- Disposal Register includes disposal workflow records and reports Posted counts separately from Draft/Pending/Approved/Rejected/Voided records.
- Report GET calls are read-only, do not mutate CSV data, and do not append workflow operation audit events.
- CSV export remains a near-term reporting follow-up.

ERP-08-04 validation:

- Empty Fixed Asset Register, Depreciation Forecast, and Disposal Register endpoints return HTTP 200 with clean empty report payloads.
- Asset Register active/capitalized inclusion, disposed exclusion/inclusion, posted depreciation, latest transfer fields, totals, and filters are covered in `tests/test_erp_fixed_asset_reports.py`.
- Depreciation Forecast non-depreciable/disposed/retired exclusions, remaining amount, forecast amounts, filters, and read-only/no-audit behavior are covered in `tests/test_erp_fixed_asset_reports.py`.
- Disposal Register posted/non-posted visibility, status/approval filters, gain/loss totals, disposal method, asset category, location, and date-range filters are covered in `tests/test_erp_fixed_asset_reports.py`.

Explicitly not implemented in ERP-08-04:

- Impairment accounting.
- Financial Close Dashboard, implemented later in ERP-09-03.
- Enterprise RBAC hardening, implemented later in ERP-10-02.
- Cash Management, implemented later in ERP-11-01, and Bank Reconciliation, implemented later in ERP-11-02.
- Source-linked General Ledger journal creation or posted lifecycle reversals.

## Sprint ERP-09: Accounts Payable and General Ledger Reporting

Status: AP Aging and Vendor Balance reports implemented as ERP-09-01. GL Detail and Journal Register reports implemented as ERP-09-02. Financial Close Dashboard and Period Close workflow implemented as ERP-09-03. Income Statement and Balance Sheet implemented as ERP-09-04. Cash Flow Statement implemented as ERP-09-05. Enterprise RBAC hardening was implemented later in ERP-10-02. Cash Management was implemented later in ERP-11-01. Bank Reconciliation was implemented later in ERP-11-02. Budget vs Actual was implemented later in ERP-12-01. Payment files and automated payment journals remain unimplemented.

ERP-09-01 implemented:

- `app/backend/erp_ap_reports.py` read-only AP reporting service.
- `GET /api/erp/reports/ap-aging`.
- `GET /api/erp/reports/vendor-balances`.
- AP Aging report over Posted AP invoices, payment status, vendor status, scheduled payment exposure, paid payment effects, due-date aging, and currency-grouped totals.
- Vendor Balance report over Posted AP invoices, vendor master data, payment terms, hold/blocked state, scheduled payments, paid amounts, net payable balance, and currency-grouped totals.
- AP invoice helper surfaces for open invoice balances, vendor open balances, AP aging inputs, and vendor balance reporting.
- Payment Runs scheduled AP obligations helper for Scheduled-only obligations.
- Financial Reporting page sections for AP Aging and Vendor Balances with filters, run/reset actions, totals, tables, empty states, and error states.
- Accounts Payable page includes a lightweight link to the AP report sections.

ERP-09-01 calculation and audit rules:

- Reports include Posted AP invoices only and exclude Draft, Pending Match, Match Exception, Pending Approval, Approved, Rejected, and Voided invoices.
- Payment Scheduled invoices remain open and show scheduled amount separately.
- Paid payment runs reduce open AP balance.
- Voided or Canceled payment runs do not reduce open AP balance.
- Paid zero-open invoices are excluded by default and included only when `include_zero_balance=true`.
- Vendor Balance `net_payable_balance` equals `total_open_amount`.
- Report totals are grouped by currency through `totals_by_currency`; top-level money totals are populated only for single-currency result sets.
- Report GET calls are read-only, do not mutate CSV data, and do not append workflow operation audit events.
- CSV export remains a near-term reporting follow-up.

ERP-09-01 validation:

- Empty AP Aging and Vendor Balance endpoints return HTTP 200 with clean empty report payloads.
- Non-Posted AP invoice status exclusions, Posted unpaid inclusion, scheduled payment visibility, paid payment reductions, voided/canceled payment exclusion, aging buckets, vendor balance aggregation, filters, multi-currency totals, helper surfaces, and read-only/no-audit behavior are covered in `tests/test_erp_ap_reports.py`.

ERP-09-02 implemented:

- `app/backend/erp_gl_reports.py` read-only GL reporting service.
- `GET /api/erp/reports/gl-detail`.
- `GET /api/erp/reports/journal-register`.
- GL Detail report over journal headers, journal lines, Chart of Accounts, and Fiscal Periods.
- Journal Register report over journal headers, line counts, lifecycle actors, status counts, and document totals.
- Financial Reporting page sections for GL Detail and Journal Register with filters, run/reset actions, totals, balanced/out-of-balance state, status summary, tables, empty states, and error states.
- General Ledger page includes a lightweight link to the broader GL report sections.

ERP-09-02 calculation and audit rules:

- GL Detail defaults to Posted journals only.
- Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded from posted ledger totals by default.
- `include_unposted=true` includes unposted rows, exposes `journal_status`, and sets `report_basis` to `posted_and_unposted_journals`.
- GL Detail date filters use `posting_date`; Journal Register date filters use `journal_date` as the document basis.
- Journal Register includes all supported journal statuses by default and supports status, journal number, source, fiscal, date, creator, approver, and poster filters.
- Posted GL Detail totals reconcile to Trial Balance source data.
- Voided journals are not included in posted ledger totals.
- Report GET calls are read-only, do not create missing CSV files, do not mutate CSV data, and do not append workflow operation audit events.
- CSV export remains a near-term reporting follow-up.

ERP-09-02 validation:

- Empty GL Detail and Journal Register endpoints return HTTP 200 with clean empty report payloads.
- GL Detail posted-only default, include-unposted basis, posting-date filters, account/dimension filters, Trial Balance reconciliation, and read-only/no-audit behavior are covered in `tests/test_erp_gl_reports.py`.
- Journal Register all-status default, status counts, totals, actor/status/journal-number filters, and read-only/no-audit behavior are covered in `tests/test_erp_gl_reports.py`.

ERP-09-03 implemented:

- `data/erp/financial_close_runs.csv`.
- `data/erp/financial_close_check_results.csv`.
- `app/backend/erp_financial_close.py` service.
- `GET /api/erp/financial-close/dashboard`.
- `GET /api/erp/financial-close/runs`.
- `GET /api/erp/financial-close/runs/{close_run_id}`.
- Preview and commit endpoints for readiness checks, Soft Close, and Final Close.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json` with domain `Financial Close`, workflow `Period Close`, and record type `financial_close_run`.
- Reuse of Fiscal Period status changes for Soft Close and Final Close.
- Reuse of Trial Balance, Inventory Valuation, and Fixed Asset report/helper surfaces where practical.
- Helper surfaces for period close readiness, subledger close summary, closed-period posting guard, and financial close evidence.
- Financial Reporting page Financial Close Dashboard with fiscal year/period selectors, readiness preview/commit, Soft Close, Final Close, summary cards, module checklist, validation display, and evidence table.
- Lightweight Financial Close Dashboard links from General Ledger, Accounts Payable, Accounts Receivable, Inventory, and Fixed Assets pages.

ERP-09-03 readiness and audit rules:

- General Ledger checks cover fiscal period existence/status, balanced Trial Balance, Approved unposted journals, Pending Approval journals, and voided journal exclusion.
- Accounts Payable checks cover Pending Match/Match Exception invoices, Approved unposted invoices, Pending Approval invoices, and Scheduled unpaid payment runs as warnings.
- Accounts Receivable checks cover Approved unposted invoices, Pending Approval invoices, Draft cash receipts, and open AR balance summary.
- Inventory checks cover Draft inventory transactions, Approved/Pending Review cycle counts, Inventory Valuation execution, and negative stock warning or hard blocker based on warehouse policy.
- Fixed Assets checks cover Approved unposted depreciation schedules, transfers, disposals, active disposed assets, and depreciation forecast warnings.
- Readiness commits create close run and check result records without changing fiscal period status.
- Soft Close commits require no hard blockers and transition an Open fiscal period to Soft Closed.
- Final Close commits require no hard blockers and transition a Soft Closed fiscal period to Closed.
- Closed fiscal periods continue to reject future journal postings through the existing open-period posting guard.

ERP-09-03 validation:

- Close run number, fiscal year, and period ID are required.
- Close run number must be unique.
- Period ID must resolve within the selected fiscal year.
- Readiness preview, Soft Close preview, and Final Close preview do not mutate CSV or audit data.
- Commit endpoints require `X-Confirm-Generation: true`.
- Soft Close and Final Close are blocked when hard blockers exist.
- Invalid period status transitions are rejected.
- Close dashboard, GL/AP/AR/Inventory/Fixed Assets readiness checks, audit append, close evidence helper, Soft Close, Final Close, and closed-period posting guard behavior are covered in `tests/test_erp_financial_close.py`.

ERP-09-04 implemented:

- `app/backend/erp_financial_statements.py` read-only Financial Statements reporting service.
- `GET /api/erp/reports/income-statement`.
- `GET /api/erp/reports/balance-sheet`.
- Income Statement over Chart of Accounts, Fiscal Periods, Posted Journal Entries, and Journal Entry Lines.
- Balance Sheet over cumulative posted General Ledger balances through an as-of date, selected fiscal period, or selected cutoff date.
- Account type normalization maps Revenue and Expense to Income Statement sections, and Asset, Liability, and Equity to Balance Sheet sections.
- Income Statement period and year-to-date debit, credit, amount, activity count, first posting date, and last posting date row fields.
- Balance Sheet debit balance, credit balance, balance amount, normal balance, activity count, first posting date, and last posting date row fields.
- Financial close period status and latest close run status surfaced in report basis metadata when a fiscal period is selected.
- Balance Sheet reconciles assets to liabilities plus equity plus current-period net income as a visible reconciliation component because retained earnings close is not implemented.
- Financial Reporting page sections for Income Statement and Balance Sheet with filters, run/reset actions, basis notes, totals cards, statement tables, empty states, and error states.
- General Ledger page includes a lightweight Financial Statements link through Financial Reporting.

ERP-09-04 calculation and audit rules:

- Reports default to Posted Journal Entries only.
- Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded by default.
- `include_unposted=true` includes non-voided unposted journals and sets `report_basis` to `posted_and_unposted_journals`.
- Income Statement revenue presents credit activity as positive revenue; expenses present debit activity as positive expense; net income equals revenue minus expense.
- Balance Sheet assets present debit balances as positive; liabilities and equity present credit balances as positive.
- GET report calls are read-only, do not create missing CSV files, do not mutate CSV data, and do not append workflow operation audit events.

ERP-09-04 validation:

- Empty Income Statement and Balance Sheet endpoints return HTTP 200 with clean empty report payloads.
- Posted-only defaults, unposted/voided exclusions, Income Statement revenue/expense/net income totals, fiscal period/date/YTD filters, Balance Sheet asset/liability/equity totals, current-period net income reconciliation, balanced indicator, account type filters, department/project filters, closed-period report basis, and read-only/no-audit behavior are covered in `tests/test_erp_financial_statements.py`.

ERP-09-05 implemented:

- `data/erp/financial_statement_mappings.json` lightweight statement mapping scaffold.
- `GET /api/erp/reports/cash-flow-statement`.
- Cash Flow Statement over Chart of Accounts, Fiscal Periods, Posted Journal Entries, Journal Entry Lines, and Financial Close metadata.
- Cash account identification from explicit `cash_account_codes` and cash/bank/checking/savings account patterns.
- Cash-account-activity calculation with beginning cash, period operating/investing/financing/unclassified cash flow, net change in cash, ending cash, calculated ending cash, and reconciliation difference.
- Counterpart-account classification using configurable mapping plus safe defaults: Revenue/Expense default to Operating, Asset defaults to Investing unless cash or working-capital-related, and Liability/Equity default to Financing unless mapped otherwise.
- Internal cash-to-cash transfers are surfaced as internal-transfer rows with zero report net cash flow so operating, investing, and financing totals are not inflated.
- Financial Reporting page Cash Flow Statement section with filters, run/reset actions, basis note, mapping note, reconciliation totals, table, empty state, and error state.
- General Ledger and Financial Close/Report Controls cards include lightweight Cash Flow Statement references.

ERP-09-05 calculation and audit rules:

- Report defaults to Posted Journal Entries only.
- Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded by default; Voided journals never contribute.
- Cash debit activity increases cash; cash credit activity decreases cash.
- Missing or incomplete cash account mapping returns a clean report message instead of raising an error.
- GET report calls are read-only, do not create missing CSV files, do not mutate source CSV files, and do not append workflow operation audit events.
- The mapping scaffold is not Cash Management, bank account master data, or bank reconciliation. Detailed GAAP cash flow classification requires explicit account mapping.

ERP-09-05 validation:

- Empty Cash Flow Statement, missing cash mapping, posted-only defaults, excluded unposted/voided journal statuses, debit/credit cash math, beginning/ending cash, net change, reconciliation, operating/investing/financing/unclassified classification, internal cash transfers, filters, closed-period basis, and read-only/no-audit behavior are covered in `tests/test_erp_financial_statements.py`.

Explicitly not implemented in ERP-09:

- Cash Management, implemented later in ERP-11-01; bank reconciliation implemented later in ERP-11-02; payment files and automated payment journals remain future work.
- Budget vs actual reporting, implemented later in ERP-12-01.
- Reopen period close workflow; this remains a future controlled workflow pending explicit reopen product rules.
- Enterprise RBAC hardening, implemented later in ERP-10-02.

## Sprint ERP-10: ERP Administration and Audit Hardening

Status: ERP Administration configuration foundation implemented as ERP-10-01. Enterprise RBAC and Audit Log hardening implemented as ERP-10-02. Analytics Readiness implemented as ERP-10-03.

ERP-10-01 implemented:

- `app/backend/erp_admin_config.py` shared Administration configuration service.
- `data/erp/approval_rules.csv`.
- `data/erp/payment_terms.csv`.
- `data/erp/tax_codes.csv`.
- `data/erp/numbering_sequences.csv`.
- `data/erp/reason_codes.csv`.
- `data/erp/posting_rules.csv`.
- `data/erp/currencies.csv`.
- `data/erp/module_settings.json`.
- `GET /api/erp/admin/config` plus per-area list endpoints.
- Generic preview and commit endpoints for create, update, and status changes.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Administration audit events appended to `metadata/workflow_operations.json`.
- Helper surfaces for Active payment terms, tax codes, currencies, reason codes, posting rules, approval rules, module settings, and numbering sequence previews.
- ERP Administration page with status metrics, configuration sections, tables, empty states, create/edit/status modals, validation display, preview summary, and confirmed commit controls.

ERP-10-01 validation:

- Preview paths do not mutate CSV, JSON, or audit files.
- Commit without `X-Confirm-Generation: true` is rejected.
- Commit writes the target configuration file and appends an Administration audit event.
- Duplicate codes, invalid currency codes, negative/nonnumeric numeric fields, and invalid posting-rule accounts are rejected.
- Module settings can be created and updated by module/setting key.
- Active-only helper surfaces exclude Retired records.

ERP-10-02 implemented:

- `app/backend/erp_rbac.py` role matrix and authorization helper.
- `data/erp/rbac_matrix.json` baseline role/permission matrix.
- Local `X-ERP-User` and `X-ERP-Role` header context with missing headers defaulting to System Admin.
- FastAPI middleware enforcement for ERP Administration configuration commits, GL/AP/AR/Procurement/Inventory/Fixed Assets commit/action routes, Financial Close commits, and Audit Log reads.
- Clear HTTP 403 denial shape for unauthorized ERP requests.
- Audit event enhancement for future guarded commits with `role`, `permission_checked`, and `authorization_result`.
- `app/backend/erp_audit_log.py` read-only Audit Log service over `metadata/workflow_operations.json`.
- `GET /api/erp/admin/audit-log` with practical filters for module, domain, workflow, action, record type/id, actor, date range, confirmation, and status before/after.
- `GET /api/erp/admin/rbac-matrix` for role matrix visibility.
- ERP Administration UI role matrix and local role header selector.
- Audit Log UI with filters, event table, confirmation indicator, authorization summary, empty state, and error state.

ERP-10-02 validation:

- Default missing role/user headers preserve System Admin local development behavior.
- Auditor can read reports and audit log but is denied mutating commits.
- ERP Admin can commit Administration configuration; non-admin roles are denied.
- Controller can reach Financial Close; unauthorized final close is denied.
- AP, AR, Procurement, Inventory, and Fixed Asset roles are constrained to their domain commit scopes.
- Audit Log filtering is read-only, does not append events, and handles older audit records safely.

ERP-10-03 implemented:

- `app/backend/erp_analytics.py` read-only analytics readiness service.
- `data/erp/analytics_event_taxonomy.json` with GL, AP, Procurement, Inventory, AR, Fixed Assets, Financial Close, Administration, and Reporting subject areas.
- `GET /api/erp/analytics/event-taxonomy`.
- `GET /api/erp/analytics/workflow-events`.
- `GET /api/erp/analytics/workflow-summary`.
- `GET /api/erp/analytics/data-quality`.
- `GET /api/erp/analytics/record-lineage`.
- `GET /api/erp/analytics/module-coverage`.
- RBAC enforcement through existing `report.read` permission.
- ERP Administration Analytics Readiness section with coverage, data-quality, event, and lineage views.

ERP-10-03 validation:

- Analytics reads do not mutate operational CSV files and do not append audit events.
- Auditor can read analytics endpoints; unknown roles are denied by RBAC.
- Older workflow events normalize missing RBAC metadata.
- Header-only ERP files are clean while records with duplicate keys, missing source metadata, orphan line rows, and missing audit references are flagged.

Explicitly not implemented in ERP-10:

- Retrofitting existing domain workflows to consume the new helper surfaces.
- Cash Management, implemented later in ERP-11-01.
- Bank reconciliation, Budget, or advanced bank automation workflows.

## Sprint ERP-11: Cash Management

Status: Cash Management foundation implemented as ERP-11-01; Bank Reconciliation implemented as ERP-11-02.

ERP-11-01 implemented:

- `app/backend/erp_cash_management.py` service.
- `data/erp/bank_accounts.csv`.
- `data/erp/cash_ledger_entries.csv`.
- Bank Accounts preview and commit endpoints for create, update, and status changes.
- Cash Ledger preview and commit endpoints for create, post, and void actions.
- `GET /api/erp/reports/cash-position`.
- `X-Confirm-Generation: true` enforcement on all Cash Management commit endpoints.
- Audit events appended to `metadata/workflow_operations.json` for bank account and cash ledger commits.
- Chart of Accounts validation for active bank GL mappings and ledger debit/credit accounts.
- Fiscal Period posting eligibility validation for cash ledger posting.
- Helper surfaces for active bank accounts, cash GL mappings, cash balances, unreconciled activity, cash close readiness, AP payment obligation references, and AR unapplied cash references.
- Finance navigation entry and Cash Management page with Bank Accounts, Cash Ledger, and Cash Position sections.
- Lightweight links from AP, AR, Financial Reporting, and Financial Close Dashboard to Cash Management.
- RBAC permissions for Cash Management commit, post, and void/reverse actions.
- Analytics readiness coverage for `bank_account` and `cash_ledger_entry` records.

ERP-11-01 validation:

- Preview paths do not mutate Cash Management CSV files.
- Commits require `X-Confirm-Generation: true`.
- Bank account create commits write CSV records and append audit events.
- Duplicate bank account codes, invalid currency, and invalid GL account mappings are rejected.
- Closed bank accounts cannot be used for posting.
- Cash ledger create commits write CSV records and append audit events.
- Duplicate cash entry numbers are rejected.
- Posting requires an Open fiscal period.
- Cash Position includes Posted entries and excludes Draft and Voided entries.
- RBAC allows read-only access and denies unauthorized Cash Management commits/actions.

Explicitly not implemented in ERP-11-01:

- Bank reconciliation.
- External bank feeds.
- Payment file generation.
- Check printing.
- Automated AP/AR-to-cash-ledger posting.
- Budget vs Actual, implemented later in ERP-12-01.
- New analytics warehouse integration.

ERP-11-02 implemented:

- `app/backend/erp_bank_reconciliation.py` service.
- `data/erp/bank_statements.csv`.
- `data/erp/bank_statement_lines.csv`.
- `data/erp/bank_reconciliations.csv`.
- `data/erp/bank_reconciliation_matches.csv`.
- Bank Statement preview and commit endpoints for create, update draft, submit, and void actions.
- Bank Reconciliation preview and commit endpoints for create, update draft, match, submit, approve, reject, post, reopen, and void actions.
- `GET /api/erp/reports/bank-reconciliation-status`.
- Exact match suggestions and manual match records over Submitted statement lines and Posted Unreconciled cash ledger entries.
- Reconciliation posting updates matched cash ledger entries to Reconciled; reopen releases them to Unreconciled where safe.
- Cash close readiness helper enhancement for unmatched statement lines and pending reconciliations.
- Cash Management page sections for Bank Statements, Bank Reconciliations, and Bank Reconciliation Status.
- Lightweight reconciliation references from Cash Position, Financial Reporting, and Financial Close Dashboard.
- RBAC permission `cash.approve` plus existing Cash Management commit/post/void-reverse gates for reconciliation actions.
- Analytics readiness coverage for bank statement and bank reconciliation records.

ERP-11-02 validation:

- Statement and reconciliation previews do not mutate CSV files.
- Commit endpoints require `X-Confirm-Generation: true`.
- Statement commits write header/line records and append audit events.
- Reconciliation commits write header/match records and append audit events.
- Duplicate statements, invalid/inactive bank accounts, invalid statement date ranges, invalid line amounts, invalid statements, duplicate matches, and non-Posted/non-Unreconciled ledger matches are rejected.
- Matching commits do not mark ledger entries Reconciled before reconciliation posting.
- Reconciliation posting requires zero difference and updates matched ledger entries to Reconciled.
- Bank Reconciliation Status is read-only and non-auditing.
- Auditor can read reconciliation status while mutating reconciliation actions are denied; Controller can approve/post.

Explicitly not implemented in ERP-11-02:

- External bank feeds.
- Payment file generation.
- Check printing.
- Automated AP/AR-to-cash-ledger posting.
- Budget vs Actual, implemented later in ERP-12-01.
- New analytics warehouse integration.

ERP-12-01 implemented:

- `app/backend/erp_budget_management.py` service.
- `data/erp/budget_versions.csv`.
- `data/erp/budget_lines.csv`.
- Budget Version preview and commit endpoints for create, update draft, submit, approve, reject, activate, lock, and archive actions.
- Budget Line preview and commit endpoints for create, update draft, and void actions.
- `GET /api/erp/reports/budget-vs-actual`.
- Posted General Ledger actual comparison for active or selected budget versions.
- Budget helper surfaces for active version lookup, budget line lookup, budget amount by account/period, Budget vs Actual inputs, and budget close readiness.
- Budget Management page with version table, line table, modal previews, status actions, Budget vs Actual filters, totals, and variance rows.
- Lightweight Budget Management references from ERP Dashboard, General Ledger, Financial Reporting, and Financial Close Dashboard.
- RBAC permissions for budget draft commits, approval, activation/locking, and reject/archive/void actions.
- Analytics readiness coverage for Budget Versions, Budget Lines, and Budget vs Actual.

ERP-12-01 validation:

- Budget version and line previews do not mutate CSV data.
- Commit endpoints require `X-Confirm-Generation: true`.
- Budget version and line commits write CSV records and append audit events.
- Duplicate budget version codes, invalid currencies, unsupported planning scenarios, invalid periods, invalid accounts, non-posting accounts, duplicate line combinations, and non-Draft line mutations are rejected.
- Only one Active budget version is allowed per fiscal year, scenario, and currency.
- Locked and Archived budget versions are immutable.
- Budget vs Actual uses Posted journal entries only, excludes unposted/voided journals, calculates budget, actual, variance amount, and variance percent, and is read-only/non-auditing.
- Controller can approve/activate/lock budget versions; Auditor can read Budget vs Actual but cannot commit budget changes.

Explicitly not implemented in ERP-12-01:

- Rolling forecasts.
- Workforce planning integration.
- External BI integration.
- New analytics warehouse integration.

ERP-12-02 implemented:

- `app/backend/erp_forecast_management.py` service.
- `data/erp/forecast_versions.csv`.
- `data/erp/forecast_lines.csv`.
- `data/erp/forecast_assumptions.csv`.
- Forecast Version preview and commit endpoints for create, update draft, submit, approve, reject, activate, lock, and archive actions.
- Forecast Line preview and commit endpoints for create, update draft, and void actions.
- Forecast Assumption preview and commit endpoints for create and update.
- `GET /api/erp/reports/forecast-vs-budget-actual`.
- Forecast helper surfaces for active version lookup, line lookup, amount by account/period, assumptions, report inputs, and planning close readiness.
- Forecast Management page with versions, lines, assumptions, lifecycle actions, driver fields, baseline budget selection, and Forecast vs Budget/Actual reporting.
- Lightweight Forecast Management references from ERP Dashboard, General Ledger, Budget Management, Financial Reporting, and Financial Close Dashboard.
- RBAC permissions for forecast draft commits, approval, activation/locking, and reject/archive/void actions.
- Analytics readiness coverage for Forecast Versions, Forecast Lines, Forecast Assumptions, and Forecast vs Budget/Actual.

ERP-12-02 validation:

- Forecast previews do not mutate CSV data.
- Forecast commits require `X-Confirm-Generation: true`.
- Forecast commits write CSV records and append audit events.
- Duplicate forecast version codes, invalid currencies, invalid baseline budgets, unsupported/future scenarios, invalid periods, invalid accounts, non-posting accounts, duplicate line combinations, driver mismatches, inactive assumptions, and non-Draft line mutations are rejected.
- Only one Active forecast version is allowed per fiscal year, scenario, forecast cycle, and currency.
- Locked and Archived forecast versions are immutable.
- Forecast vs Budget/Actual uses Posted journal entries only, excludes unposted/voided journals, calculates budget, forecast, actual, Forecast vs Budget, Actual vs Forecast, and Actual vs Budget metrics, and is read-only/non-auditing.
- Controller can approve/activate/lock forecast versions; Auditor can read Forecast vs Budget/Actual but cannot commit forecast changes.

Explicitly not implemented in ERP-12-02:

- Workforce planning integration.
- External forecasting engines.
- ML forecasting.
- External BI or warehouse integration.
- New analytics warehouse integration.

## ERP-13-01 Subledger Posting Workbench

ERP-13-01 implemented:

- `app/backend/erp_subledger_posting.py` service.
- `data/erp/subledger_posting_runs.csv`.
- `data/erp/subledger_posting_run_lines.csv`.
- `data/erp/subledger_gl_links.csv`.
- `data/erp/subledger_posting_exceptions.csv`.
- `GET /api/erp/gl/subledger-posting/eligible-documents`.
- Posting run list/detail, link, and exception APIs.
- Posting run create preview/commit, post preview/commit, and cancel preview/commit endpoints.
- One balanced Posted GL journal per ready source document.
- Source-linked journal lineage through Subledger GL Links.
- Duplicate posting prevention through `subledger_gl_links.csv`.
- Financial Close readiness checks for unlinked eligible subledger documents and hard Subledger Posting exceptions.
- Subledger Posting Workbench frontend route and ERP Dashboard card.
- Analytics readiness coverage for General Ledger Subledger Posting.

ERP-13-01 validation:

- Eligible discovery covers AP Invoices, AP Payment Runs, AR Invoices, Cash Receipts, Cash Ledger Entries, and Fixed Asset Depreciation Schedules.
- Create and post previews do not mutate posting, link, or journal files.
- Commit endpoints require `X-Confirm-Generation: true`.
- Create commits write run, line, exception, and audit records.
- Post commits create balanced Posted GL journals, write GL links, update run and line statuses, and append audit events.
- Missing posting rules and invalid GL accounts surface as persisted exceptions.
- Hard Error exceptions block posting.
- Already linked source documents are excluded by default and rejected on duplicate posting attempts.
- GL Detail, Trial Balance, and Financial Statements include source-linked Posted journals.
- Controller can post Subledger Posting runs; Auditor can read but cannot commit.

Explicitly not implemented in ERP-13-01:

- Auto-posting inside AP, AR, Cash, Inventory, or Fixed Asset source workflows.
- Inventory transaction posting.
- Fixed Asset disposal posting.
- External payment, bank, warehouse, or accounting integrations.

## ERP-13-02 Subledger Posting Source Extensions

ERP-13-02 implemented:

- Posted Inventory Transaction eligibility for Receipt, Issue, Adjustment, and Transfer source documents.
- Inventory Receipt, Issue, and Adjustment accounting previews that validate item GL accounts, posting rules, open periods, and balanced debit/credit results.
- Inventory Transfer No GL Impact handling for same-account warehouse transfers; the workbench writes a Skipped Subledger GL Link without creating an artificial journal.
- Posted Fixed Asset Disposal eligibility and deterministic disposal accounting for accumulated depreciation, asset cost removal, cash/receivable proceeds, disposal costs, and gain/loss.
- Duplicate posting prevention for Inventory Transaction and Fixed Asset Disposal sources through `data/erp/subledger_gl_links.csv`.
- GL Detail, Trial Balance, Financial Statements, Financial Close readiness, and Analytics Readiness visibility for the new source-linked journals and links.
- Frontend source filters and lightweight Inventory, Fixed Assets, and Financial Close Dashboard links to the existing Subledger Posting Workbench.

ERP-13-02 validation:

- Eligible discovery includes posted Inventory Transactions and posted Fixed Asset Disposals while excluding Draft/Voided/non-posted source records.
- Create previews do not mutate posting, link, source, or journal files.
- Post commits require `X-Confirm-Generation: true`, create Posted GL journals for ready sources, and append Subledger Posting audit events.
- Same-account Inventory Transfers commit as Skipped/No GL Impact links without journal rows.
- Invalid inventory accounts, missing disposal accounts, hard exceptions, and duplicate source posting attempts are rejected.
- GL reports, Financial Close readiness, and Analytics lineage include the new source links.

Explicitly not implemented in ERP-13-02:

- Auto-posting inside Inventory or Fixed Asset source workflows.
- Warehouse-specific inventory clearing, lot/batch/serial costing, FIFO/Average Cost operational costing, or receiving-to-inventory integration.
- Disposal reversal, impairment accounting, posted depreciation reversal, or external accounting integrations.

## ERP-14-01 Accounting Configuration Diagnostics

ERP-14-01 adds Accounting Configuration Integration and Diagnostics as an enterprise hardening layer around Subledger Posting.

Implemented:

- `app/backend/erp_accounting_configuration.py` service with live diagnostics, coverage, posting-rule resolver, non-mutating preview, confirmed commit, audit append, and close-readiness helper behavior.
- `data/erp/accounting_configuration_diagnostics.csv` diagnostic evidence persistence.
- Backward-compatible optional posting rule columns for source document type, accounting event, account roles, priority, effective date, and retired date.
- Active posting-rule lookup by module, workflow, source document type, and accounting event.
- Chart of Accounts validation for Active posting accounts across posting rules, bank accounts, item accounts, fixed asset accounts, and disposal accounts.
- Subledger Posting exception and eligible-document readiness references using diagnostic check codes where practical.
- Financial Close readiness checks for Accounting Configuration hard blockers and warnings.
- Analytics taxonomy coverage for Administration / Accounting Configuration Diagnostics.
- RBAC permission `accounting.configuration.run` for diagnostic evidence commits while posting-rule mapping changes remain protected by `admin.configuration`.
- ERP Administration Accounting Configuration Diagnostics UI with coverage, resolver, filters, preview, commit, remediation, evidence references, and links to Posting Rules and Subledger Posting.

Validation:

- Diagnostic GET endpoints return clean payloads with minimal setup.
- Diagnostic preview does not mutate data.
- Diagnostic commit requires `X-Confirm-Generation: true`.
- Diagnostic commit writes evidence and appends audit.
- Missing AP/AR posting rules, invalid bank mappings, missing item accounts, invalid inventory adjustment rules, fixed asset/disposal gaps, retired/non-posting accounts, resolver success/miss, RBAC, Financial Close, Analytics, and Subledger Posting diagnostic code behavior are covered by backend tests.

Explicitly not implemented in ERP-14-01:

- Auto-posting inside AP, AR, Cash, Inventory, or Fixed Asset source workflows.
- External bank, payment, warehouse, accounting, or analytics warehouse integrations.
- Source workflow rewrites.

## ERP-14-02 Accounting Configuration Guided Remediation

ERP-14-02 implemented:

- `data/erp/posting_rule_templates.json`.
- `data/erp/accounting_remediation_runs.csv`.
- `data/erp/accounting_remediation_actions.csv`.
- Remediation plan generate preview/commit APIs.
- Remediation apply, skip, and cancel preview/commit APIs.
- Safe posting-rule create/update behavior with Active posting Chart of Accounts validation.
- ERP Administration Remediation Plan and Posting Rule Templates UI.
- Subledger Posting remediation template availability references.
- Financial Close warning for open remediation actions.
- RBAC permissions for remediation generation and application.
- Analytics taxonomy version `ERP-14-02` with Accounting Configuration Remediation coverage.

ERP-14-02 validation:

- Templates, empty lists, non-mutating previews, confirmation enforcement, run/action persistence, audit append, AP/AR/Inventory/Fixed Asset diagnostic mapping, missing/invalid/non-posting account rejection, posting rule creation, action skip/cancel, immutability, RBAC, analytics, and Subledger remediation flags are covered by tests.

Explicitly not implemented in ERP-14-02:

- Auto-posting or automatic remediation during source workflows or Subledger Posting.
- External integrations, database persistence, or analytics warehouse integration.
- Direct mutation of source workflow documents from remediation actions.

## ERP-15-01 Enterprise Configuration Integration

ERP-15-01 implemented:

- `app/backend/erp_config_resolver.py` as a shared read-only resolver over ERP Administration configuration.
- Resolver GET endpoints for Active currencies, payment terms, tax codes, reason codes, numbering sequences, next-number preview, approval rule lookup, posting rule lookup, and module setting lookup.
- Numbering sequence integration for GL Journal Entries, AP Invoices, AR Invoices, Purchase Orders, Cash Ledger Entries, Budget Versions, Forecast Versions, and Subledger Posting Runs.
- Commit-time sequence consumption only after successful parent record creation, with parent audit `result_summary` metadata.
- Active currency, payment terms, and reason-code validation where practical while retaining manual behavior when no Active configuration exists.
- Approval-rule metadata in selected workflow previews without replacing existing approval lifecycles.
- Posting-rule resolver visibility in Subledger Posting, Accounting Configuration Diagnostics, and the ERP Administration resolver panel.
- Analytics taxonomy version `ERP-15-01` with Administration / Configuration Resolvers coverage.

ERP-15-01 validation:

- Focused resolver and workflow integration tests pass for read-only resolver endpoints, Active-only filtering, non-mutating next-number preview, approval/posting lookup, numbering preview/commit/manual/failure behavior, and configured currency/payment-term validation.
- Existing manually supplied document numbers remain supported and duplicate-number checks still run.
- Resolver endpoints do not append workflow audit events.

Explicitly not implemented in ERP-15-01:

- Full workflow rewrites or external integration.
- Automatic source workflow posting.
- Analytics warehouse or BI integration.
- New RBAC permissions beyond the existing local-header role model.

## ERP-15-02 Enterprise Configuration Integration Phase 2

ERP-15-02 implemented:

- Resolver helper hardening for empty-configuration fallback behavior, inactive/retired rejection where configuration exists, payment terms due-date suggestions, active tax code validation, tax amount preview calculations, reason-code source lookup, approval-rule summary fields, and module-setting configured/default source metadata.
- Read-only resolver endpoints for payment-term due-date preview, tax calculation preview, and reason-code source lookup in addition to the Phase 1 catalog, next-number, approval, posting-rule, and module-setting endpoints.
- Expanded safe numbering sequence support for Vendors, Customers, Purchase Requisitions, Receipts, Bank Statements, Bank Reconciliations, Fixed Assets, Depreciation Schedules, Fixed Asset Transfers, Fixed Asset Disposals, Accounting Diagnostics Runs, and Remediation Runs.
- Optional `tax_code` validation and tax calculation preview metadata for AP Invoices, AR Invoices, and Purchase Orders while preserving user-supplied `tax_amount`.
- Payment terms metadata and due-date suggestions for Vendor, Customer, Purchase Order, AP Invoice, and AR Invoice previews without overwriting supplied due dates.
- Reason-code source metadata for selected Inventory, Cash/Bank, and Fixed Asset lifecycle paths that already carry reason fields.
- Low-risk module setting metadata for negative stock, credit hold override, direct final close, paid-run payment reference, bank statement approval, and subledger-before-close behavior.
- ERP Administration resolver panel lookup forms for next number, payment terms due date, tax calculation, approval rule, reason-code source, module setting, and posting rule without exposing raw JSON.
- Audit `result_summary` evidence where practical for numbering sequence code/number, currency validation source, payment terms source, tax code applied, reason-code source, approval rule applied, and module settings applied.

ERP-15-02 validation:

- Focused resolver tests cover read-only resolver endpoints, empty configuration fallbacks, configured/inactive payment terms, tax code, reason code, module-setting behavior, vendor numbering preview/commit/failure/manual/duplicate behavior, and purchase requisition approval-rule audit evidence.
- Existing workflow and simulator validation remains required through preflight, pytest, frontend build, and whitespace checks.
- RBAC permissions remain unchanged; resolver endpoints are read-only and mutating Administration changes remain protected by the existing ERP Admin permissions.

Explicitly not implemented in ERP-15-02:

- Full workflow rewrites, external integrations, database persistence, analytics warehouse integration, or removal of valid manual override behavior.
- Automatic approval routing or auto-posting changes beyond metadata visibility.
- Broad workflow UI replacement; workflow form selector upgrades remain future targeted UX work.

## ERP-16-01 Enterprise Regression Hardening and Release Candidate Readiness

ERP-16-01 implemented:

- `tests/test_erp_release_regression.py` cross-cutting release regression suite.
- Representative API smoke coverage for health, ERP shell fallback, GL/AP/AR/Inventory/Fixed Asset/Cash/Planning reports, Financial Close, Admin Config, Audit Log, Analytics Readiness, Configuration Resolvers, and Subledger Posting Workbench endpoints.
- RC documentation in `docs/erp/ERP_RELEASE_READINESS.md`, `docs/erp/ERP_REGRESSION_MATRIX.md`, `docs/erp/ERP_BROWSER_SMOKE_PLAN.md`, and `docs/erp/ERP_RC_DEFECT_LOG.md`.
- Regression evidence for preview non-mutation, commit confirmation enforcement, Auditor commit denial, default local-dev System Admin compatibility, read-only/non-auditing resolver and report GETs, numbering idempotency, manual document numbers, subledger duplicate posting prevention, financial close hard blockers, closed-period posting guards, audit schema compatibility, and Analytics Readiness data-quality behavior.

ERP-16-01 validation focus:

- Preflight source-control and artifact guardrails.
- Full backend pytest suite.
- Frontend production build through `npm --prefix app/frontend run build`.
- Whitespace checks through `git diff --check` and staged diff checks before commit.
- Ruff checks for changed backend/test files when Ruff is available.

Known non-blocking warnings:

- Existing Vite large chunk-size build warning is documented as P3.
- Existing Starlette TestClient deprecation warning is documented as P3.

Explicitly not implemented in ERP-16-01:

- New ERP business workflows.
- Broad module rewrites.
- External integrations, database persistence, analytics warehouse integration, or UI route rewrites.

## ERP-16-02 Browser Smoke QA and RC Defect Remediation

ERP-16-02 implemented:

- `docs/erp/ERP_BROWSER_SMOKE_RESULTS.md` with route, API, RBAC, screenshot, defect, and manual-browser evidence.
- Browser smoke plan route correction for Budget Management and Forecast Management to match actual `/planning/...` navigation paths.
- RC readiness and defect log updates for browser smoke execution.

ERP-16-02 validation evidence:

- Browser automation tooling was not present, so no new dependency was added.
- Local FastAPI/Uvicorn served the built SPA from `app/frontend/dist`.
- 16 primary SPA routes returned the built app shell with no raw JSON response.
- 2 built frontend assets returned HTTP 200.
- 32 representative ERP API GET endpoints returned expected status codes.
- 3 RBAC checks returned expected allow/deny responses.
- No P0/P1/P2 defects were found and no code remediation was required.

Manual checks still required:

- Browser click navigation, DOM rendering, modal open/close behavior, preview and validation rendering, runtime console inspection, screenshots, and responsive overflow review require a future browser automation or manual visual pass.

Explicitly not implemented in ERP-16-02:

- New ERP business workflows.
- Browser automation dependency installation.
- Broad UI rewrites, external integrations, database persistence, analytics warehouse integration, or feature-code remediation.

## ERP-16-03 RC1 Closure and Handoff Package

ERP-16-03 implemented:

- `docs/erp/ERP_RC1_CLOSURE_REPORT.md`.
- `docs/erp/ERP_RC1_RELEASE_NOTES.md`.
- `docs/erp/ERP_RC1_HANDOFF_CHECKLIST.md`.
- `docs/erp/ERP_DEPLOYMENT_READINESS.md`.
- `docs/erp/ERP_ROLLBACK_PLAN.md`.
- `docs/erp/ERP_MANUAL_BROWSER_QA_CHECKLIST.md`.
- RC readiness, defect log, and roadmap updates for RC1 handoff status.

ERP-16-03 status:

- RC1 is positioned as Automated/Fallback QA Passed; Manual Browser DOM QA Pending.
- The closure package documents local build/run assumptions, Azure App Service readiness notes, quota blocker status, rollback guidance, and future tag commands.
- `erp_data_expansion_result.md` remains a pre-existing untracked file that is intentionally untouched.

Explicitly not implemented in ERP-16-03:

- New ERP business workflows.
- Browser automation dependency installation.
- External integrations, database persistence, analytics warehouse integration, or deployment/tag creation.

## ERP-16-04 RC1 Final Acceptance Gate and Tag Readiness Review

ERP-16-04 implemented:

- `docs/erp/ERP_RC1_FINAL_ACCEPTANCE_GATE.md`.
- RC readiness update for Product Owner tag-readiness decision.
- RC defect log update confirming no known P0/P1/P2 defects, preserving manual browser DOM QA as a pending evidence item, and recording that no tag was created.

ERP-16-04 status:

- Automated/fallback QA passed.
- Browser smoke fallback passed.
- Manual browser DOM QA remains pending.
- Product Owner tag decision options are documented: approve after manual browser QA, approve with manual browser QA pending, or hold for remediation.
- Recommended tag commands are documented only; no tag is created.
- `erp_data_expansion_result.md` remains a pre-existing untracked file that is intentionally untouched.

Explicitly not implemented in ERP-16-04:

- New ERP business workflows.
- Browser automation dependency installation.
- External integrations, database persistence, analytics warehouse integration, or git tag creation.

## ERP-16-05 Manual Browser QA Results Capture

ERP-16-05 implemented:

- `docs/erp/ERP_MANUAL_BROWSER_QA_RESULTS.md`.
- RC readiness update preserving Manual Browser DOM QA Pending status.
- RC defect log update confirming no known P0/P1/P2 defects from available evidence and recording manual QA as an open evidence item.
- Final acceptance gate update linking the manual QA results document.

ERP-16-05 status:

- Manual browser QA evidence was not available.
- Route-level manual browser checks are recorded as Not Tested, not Pass.
- RC1 remains Automated/Fallback QA Passed; Manual Browser DOM QA Pending.
- Product Owner or QA owner manual browser execution is still required before full manual UI acceptance.
- No tag is created.
- `erp_data_expansion_result.md` remains a pre-existing untracked file that is intentionally untouched.

Explicitly not implemented in ERP-16-05:

- New ERP business workflows.
- Browser automation dependency installation.
- External integrations, database persistence, analytics warehouse integration, or git tag creation.

## Later Domain Sprints

After workflow foundation, shell, GL workflows, GL reports, Subledger Posting, Accounting Configuration Diagnostics and Remediation, Enterprise Configuration Integration Phase 2, Enterprise Regression Hardening and Release Candidate Readiness, Browser Smoke QA and RC Defect Remediation, RC1 Closure and Handoff Package, RC1 Final Acceptance Gate and Tag Readiness Review, Manual Browser QA Results Capture, AP Vendor Management, Procurement workflows, Receiving, AP Invoices, Payment Runs, AP reports, Inventory, AR, Fixed Assets, Financial Close, Financial Statements, ERP Administration configuration, RBAC hardening, Audit Log browsing, Analytics Readiness, Cash Management foundation, Bank Reconciliation, Budget Management, and Forecast Management are stable:

1. Posted journal reversal workflow.
2. Vendor payment files, external bank feeds, and AP payment reversals.
3. Receiving-to-inventory integration, FIFO/Average Cost operational costing, warehouse-specific inventory clearing, and lot/batch/serial controls.
4. Customer statements, collections, credit memos, posted AR invoice reversals, and automated AR-to-cash-ledger posting.
5. Posted depreciation reversal, fixed asset lifecycle reversals, impairment accounting, and fixed asset close checks.
6. Rolling forecasts, workforce planning integration, external forecasting engines, and close analytics beyond the Period Close dashboard.
7. Operational dashboards, analytics exports, and cross-module governance reporting that consume the ERP-10-03 readiness foundation.

## Guardrails

- Do not write domain feature code before workflow/audit foundation.
- Do not write committed ERP workflow records into `data/synthetic`.
- Do not reintroduce Docker, Docker Compose, uv, Kubernetes, AKS, Helm, or container deployment artifacts.
- Do not add downstream Snowflake, dbt, Power BI, SharePoint, or clinical/HR platform implementation code.
- Keep generated data, frontend build output, local secrets, and packaged artifacts out of Git.
