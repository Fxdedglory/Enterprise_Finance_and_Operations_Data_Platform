# ERP API Inventory

Date: 2026-06-13

## API Summary

The backend is a single FastAPI app in `app/backend/main.py`. Existing routes include simulator, generation, export, monitoring, validation, sample, frontend-serving, and the dedicated `/api/erp/...` workflow API namespace.

ERP-01-01 added shared ERP workflow utilities in `app/backend/erp_workflow.py`. ERP-03 now uses those utilities for General Ledger Chart of Accounts, Fiscal Periods, and Journal Entries. ERP-03-04 adds a read-only Trial Balance report over posted Journal Entries. ERP-04 adds AP Vendor Management, Procurement Purchase Requisitions, Purchase Orders, and Receiving. ERP-05 adds AP Invoices with Non-PO entry, PO/receipt matching, approval, posting, voiding, payment eligibility helpers, and AP Payment Runs with eligible invoice selection, scheduling, paid status updates, and a future Cash Management obligation helper. ERP-06 adds Inventory Item Master, Warehouses, Inventory Transactions, derived stock balances, standard-cost valuation input helpers, Cycle Counts with approved adjustment posting, and a read-only Inventory Valuation report. ERP-07 adds Accounts Receivable Customer Management with invoice eligibility and credit hold helpers, AR Invoices with approval/posting and open-balance helpers, Cash Receipts with invoice application, posted invoice balance updates, void reversal, unapplied cash helpers, and read-only AR Aging and Customer Balance reports. ERP-08 adds Fixed Assets Asset Register and Acquisition routes, Depreciation Schedule routes, Transfer/Disposal lifecycle routes, and read-only Fixed Asset reports with draft update, submit, approve, reject, post, void, GL account validation where supplied, open-period posting validation for posting actions, CSV persistence, helper surfaces, fixed asset book-value/location/status updates, and workflow audit append for transactional workflows. ERP-09 adds read-only AP Aging and Vendor Balance reports over Posted AP invoices, payment statuses, payment run effects, vendor master data, and currency-grouped totals, read-only GL Detail, Journal Register, Income Statement, Balance Sheet, and Cash Flow Statement reports over General Ledger data, and Financial Close Dashboard/Period Close routes for readiness checks, Soft Close, Final Close, close evidence persistence, fiscal period status updates, and audit append. ERP-10 adds ERP Administration configuration routes for approval rules, payment terms, tax codes, numbering sequences, reason codes, posting rules, currencies, and module settings with preview/commit/status workflows and audit append; ERP-10-02 adds local-header RBAC enforcement and read-only Audit Log APIs; ERP-10-03 adds read-only analytics readiness APIs over workflow events and committed ERP records. ERP-11 adds Cash Management Bank Accounts, Cash Ledger, read-only Cash Position, Bank Statements, Bank Reconciliation, and read-only Bank Reconciliation Status APIs. ERP-12 adds Budget Management version and line workflows, Forecast Management version/line/assumption workflows, Budget vs Actual, and Forecast vs Budget/Actual over Posted General Ledger journals. ERP-13 adds Subledger Posting Workbench APIs that discover eligible posted AP, AR, Cash, Inventory, and Fixed Asset source documents, preview posting exceptions, create posting runs, post balanced source-linked GL journals, write duplicate-control links, handle No GL Impact inventory transfers, and surface close readiness helpers. ERP-14 adds Accounting Configuration Diagnostics and Remediation APIs for setup diagnostics, module coverage, posting-rule resolution, evidence preview/commit, remediation plan generation/application, posting-rule templates, Subledger Posting diagnostic/remediation references, Financial Close readiness integration, RBAC, and analytics taxonomy. External bank feeds, payment files, check printing, collections, customer statements, Inventory receiving integration, FIFO/Average Cost operational costing, posted depreciation reversal, lifecycle reversal, impairment accounting, rolling forecasts, workforce planning integration, ML forecasting, external forecasting engines, and external BI/warehouse integration remain unimplemented.

ERP-15 adds read-only Enterprise Configuration Resolver APIs, selected workflow numbering-sequence consumption, Active configuration validation helpers, payment terms due-date metadata, tax code lookup/calculation preview, reason-code source metadata, approval-rule metadata, module-setting evidence, posting-rule resolver visibility, and ERP Administration resolver UI support.

ERP-02-01 added frontend-only ERP shell routes. ERP-03 added General Ledger Chart of Accounts, Fiscal Periods, Journal Entries, and Trial Balance backend routes. ERP-04 added AP Vendor Management, Purchase Requisitions, Purchase Orders, and Receiving backend routes. ERP-05 added Accounts Payable AP Invoice and Payment Run backend routes. ERP-06 added Inventory Item Master, Warehouse, Inventory Transaction, Stock Balance, Cycle Count, and Inventory Valuation backend routes. ERP-07 added Accounts Receivable Customer Management, AR Invoice, Cash Receipt, AR Aging, and Customer Balance backend routes. ERP-08 added Fixed Assets Asset Register, Acquisition, Depreciation Schedule, Depreciation Posting, Asset Transfer, Asset Disposal, and Fixed Asset report backend routes. ERP-09 added Accounts Payable AP Aging, Vendor Balance, GL Detail, Journal Register, Income Statement, Balance Sheet, Cash Flow Statement, and Financial Close backend routes. ERP-10 added ERP Administration configuration, RBAC matrix, Audit Log, and Analytics Readiness backend routes. ERP-11 added Cash Management and Bank Reconciliation backend routes plus a Cash Management frontend route. ERP-12 added Budget Management and Forecast Management backend routes, Budget vs Actual and Forecast vs Budget/Actual report routes, and Planning & Analytics frontend routes. ERP-13 added Subledger Posting backend routes, Inventory/Fixed Asset source extensions, and a dedicated Finance workbench route. ERP-14 added Accounting Configuration Diagnostics backend routes and ERP Administration/Subledger Posting UI integration. ERP-15 added Enterprise Configuration Resolver backend routes under ERP Administration.

## Request Models

Current request models:

| Model | Fields | Used By |
| --- | --- | --- |
| `SeedRequest` | `seed`, `scale`, `confirm` | `POST /api/generation/seed` |
| `IncrementalRequest` | `business_date`, `seed`, `confirm` | `POST /api/generation/incremental` |
| `ExportRequest` | `batch_id`, `confirm` | `POST /api/exports/batches` |
| `AdlsSmokeUploadRequest` | `confirm` | `POST /api/operations/adls-smoke-upload` |
| `ChartAccountCreateRequest` | `account_code`, `account_name`, `account_type`, `normal_balance`, `parent_account_code`, `is_posting_account`, `status`, `effective_date`, `retired_date`, `actor` | `POST /api/erp/gl/chart-of-accounts/preview`, `POST /api/erp/gl/chart-of-accounts/commit` |
| `ChartAccountUpdateRequest` | `account_name`, `account_type`, `normal_balance`, `parent_account_code`, `is_posting_account`, `effective_date`, `retired_date`, `actor` | `POST /api/erp/gl/chart-of-accounts/{account_id}/preview`, `POST /api/erp/gl/chart-of-accounts/{account_id}/commit` |
| `ChartAccountStatusRequest` | `status`, `actor`, `retired_date` | `POST /api/erp/gl/chart-of-accounts/{account_id}/status/preview`, `POST /api/erp/gl/chart-of-accounts/{account_id}/status/commit` |
| `FiscalPeriodCreateRequest` | `fiscal_year`, `period_number`, `period_name`, `start_date`, `end_date`, `status`, `is_adjustment_period`, `actor` | `POST /api/erp/gl/fiscal-periods/preview`, `POST /api/erp/gl/fiscal-periods/commit` |
| `FiscalPeriodUpdateRequest` | `period_name`, `start_date`, `end_date`, `is_adjustment_period`, `actor` | `POST /api/erp/gl/fiscal-periods/{period_id}/preview`, `POST /api/erp/gl/fiscal-periods/{period_id}/commit` |
| `FiscalPeriodStatusRequest` | `status`, `actor`, `reopen` | `POST /api/erp/gl/fiscal-periods/{period_id}/status/preview`, `POST /api/erp/gl/fiscal-periods/{period_id}/status/commit` |
| `JournalEntryLineRequest` | `account_code`, `department`, `project`, `debit`, `credit`, `memo` | Nested in journal create and update requests |
| `JournalEntryCreateRequest` | `journal_number`, `journal_date`, `posting_date`, `period_id`, `source`, `description`, `lines`, `actor` | `POST /api/erp/gl/journal-entries/preview`, `POST /api/erp/gl/journal-entries/commit` |
| `JournalEntryUpdateRequest` | `journal_date`, `posting_date`, `period_id`, `source`, `description`, `lines`, `actor` | `POST /api/erp/gl/journal-entries/{journal_id}/preview`, `POST /api/erp/gl/journal-entries/{journal_id}/commit` |
| `JournalEntryActionRequest` | `actor`, `reason` | `POST /api/erp/gl/journal-entries/{journal_id}/{action_key}/preview`, `POST /api/erp/gl/journal-entries/{journal_id}/{action_key}/commit` |
| `SubledgerSourceSelection` | `source_document_type`, `source_document_id` | Nested in Subledger Posting create requests |
| `SubledgerPostingRunCreateRequest` | `posting_run_number`, `fiscal_year`, `period_id`, `posting_date`, `notes`, selected source documents, `actor` | `POST /api/erp/gl/subledger-posting/runs/preview`, `POST /api/erp/gl/subledger-posting/runs/commit` |
| `SubledgerPostingRunActionRequest` | `actor`, optional `reason`, optional `void_reason` | `POST /api/erp/gl/subledger-posting/runs/{run_id}/post/preview`, `POST /api/erp/gl/subledger-posting/runs/{run_id}/post/commit`, cancel endpoints |
| `TrialBalanceFilters` | `fiscal_year`, `period_id`, `start_date`, `end_date`, `account_code`, `account_type`, `include_zero_activity` | `GET /api/erp/reports/trial-balance` query parameters |
| `GLReportFilters` | `fiscal_year`, `period_id`, `start_date`, `end_date`, `account_code`, `account_type`, `department`, `project`, `source`, `journal_status`, `journal_number`, `created_by`, `approved_by`, `posted_by`, `include_unposted` | `GET /api/erp/reports/gl-detail`, `GET /api/erp/reports/journal-register` query parameters |
| `FinancialStatementFilters` | `fiscal_year`, `period_id`, `start_date`, `end_date`, `as_of_date`, `department`, `project`, `account_code`, `account_type`, `include_zero_activity`, `include_unposted` | `GET /api/erp/reports/income-statement`, `GET /api/erp/reports/balance-sheet` query parameters |
| `CashFlowStatementFilters` | `fiscal_year`, `period_id`, `start_date`, `end_date`, `as_of_date`, `department`, `project`, `cash_account_code`, `section`, `include_zero_activity`, `include_unposted` | `GET /api/erp/reports/cash-flow-statement` query parameters |
| `APReportFilters` | `as_of_date`, `vendor_id`, `vendor_number`, `vendor_status`, `currency`, `aging_bucket`, `payment_status`, `include_zero_balance`, `include_scheduled_payments` | `GET /api/erp/reports/ap-aging`, `GET /api/erp/reports/vendor-balances` query parameters |
| `ARReportFilters` | `as_of_date`, `customer_id`, `customer_number`, `customer_status`, `currency`, `aging_bucket`, `include_zero_balance`, `include_unapplied_cash` | `GET /api/erp/reports/ar-aging`, `GET /api/erp/reports/customer-balances` query parameters |
| `FixedAssetReportFilters` | `as_of_date`, `asset_id`, `asset_number`, `asset_category`, `asset_type`, `status`, `capitalization_status`, `department`, `location`, `custodian`, `depreciation_method`, `disposal_method`, `approval_status`, `start_date`, `end_date`, `include_disposed`, `include_retired`, `include_zero_book_value` | `GET /api/erp/reports/fixed-asset-register`, `GET /api/erp/reports/depreciation-forecast`, `GET /api/erp/reports/fixed-asset-disposals` query parameters |
| `FinancialCloseReadinessRequest` | `close_run_number`, `fiscal_year`, `period_id`, `actor`, `notes` | `POST /api/erp/financial-close/readiness/preview`, `POST /api/erp/financial-close/readiness/commit` |
| `FinancialCloseActionRequest` | `close_run_number`, `fiscal_year`, `period_id`, `actor`, `notes`, `reason` | `POST /api/erp/financial-close/soft-close/preview`, `POST /api/erp/financial-close/soft-close/commit`, `POST /api/erp/financial-close/final-close/preview`, `POST /api/erp/financial-close/final-close/commit` |
| `AdminConfigRecordRequest` | Shared optional fields for approval rules, payment terms, tax codes, numbering sequences, reason codes, posting rules, currencies, module settings, plus `status` and `actor` | `POST /api/erp/admin/{config_area}/preview`, `POST /api/erp/admin/{config_area}/commit`, `POST /api/erp/admin/{config_area}/{record_id}/preview`, `POST /api/erp/admin/{config_area}/{record_id}/commit` |
| `AdminConfigStatusRequest` | `status`, `actor`, `retired_date` | `POST /api/erp/admin/{config_area}/{record_id}/status/preview`, `POST /api/erp/admin/{config_area}/{record_id}/status/commit` |
| `AccountingDiagnosticsRequest` | `diagnostic_run_number`, `module`, `workflow`, `source_document_type`, `actor` | `POST /api/erp/admin/accounting-configuration/diagnostics/preview`, `POST /api/erp/admin/accounting-configuration/diagnostics/commit` |
| `AccountingRemediationGenerateRequest` | `remediation_run_number`, `diagnostic_run_number`, `module`, `workflow`, `source_document_type`, `notes`, `actor`, `account_selections`, `action_account_updates` | `POST /api/erp/admin/accounting-configuration/remediation-runs/preview`, `POST /api/erp/admin/accounting-configuration/remediation-runs/commit` |
| `AccountingRemediationApplyRequest` | `actor`, `notes`, `selected_action_ids`, `account_selections`, `action_account_updates` | `POST /api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/apply/preview`, `POST /api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/apply/commit` |
| `AccountingRemediationActionRequest` | `actor`, `notes` | Skip and cancel remediation preview/commit routes |
| `VendorCreateRequest` | `vendor_number`, `vendor_name`, `vendor_type`, `tax_id`, `payment_terms`, `default_currency`, `status`, address/contact/banking fields, `actor` | `POST /api/erp/ap/vendors/preview`, `POST /api/erp/ap/vendors/commit` |
| `VendorUpdateRequest` | `vendor_name`, `vendor_type`, `tax_id`, `payment_terms`, `default_currency`, address/contact/banking fields, `actor` | `POST /api/erp/ap/vendors/{vendor_id}/preview`, `POST /api/erp/ap/vendors/{vendor_id}/commit` |
| `VendorStatusRequest` | `status`, `actor` | `POST /api/erp/ap/vendors/{vendor_id}/status/preview`, `POST /api/erp/ap/vendors/{vendor_id}/status/commit` |
| `CustomerCreateRequest` | `customer_number`, `customer_name`, `customer_type`, `tax_id`, `payment_terms`, `default_currency`, `credit_limit`, `status`, billing/shipping/contact fields, `actor` | `POST /api/erp/ar/customers/preview`, `POST /api/erp/ar/customers/commit` |
| `CustomerUpdateRequest` | `customer_name`, `customer_type`, `tax_id`, `payment_terms`, `default_currency`, `credit_limit`, billing/shipping/contact fields, `actor` | `POST /api/erp/ar/customers/{customer_id}/preview`, `POST /api/erp/ar/customers/{customer_id}/commit` |
| `CustomerStatusRequest` | `status`, `actor` | `POST /api/erp/ar/customers/{customer_id}/status/preview`, `POST /api/erp/ar/customers/{customer_id}/status/commit` |
| `ARInvoiceLineRequest` | `item_description`, `category`, `quantity`, `unit_price`, `line_amount`, `revenue_account_code`, `department`, `project`, `memo` | Nested in AR invoice create and update requests |
| `ARInvoiceCreateRequest` | `invoice_number`, `customer_id`, `invoice_date`, `due_date`, `posting_date`, `period_id`, `payment_terms`, `currency`, optional `tax_code`, `tax_amount`, `shipping_amount`, `discount_amount`, `credit_hold_override`, `credit_hold_override_reason`, `notes`, `lines`, `actor` | `POST /api/erp/ar/invoices/preview`, `POST /api/erp/ar/invoices/commit` |
| `ARInvoiceUpdateRequest` | `customer_id`, `invoice_date`, `due_date`, `posting_date`, `period_id`, `payment_terms`, `currency`, optional `tax_code`, `tax_amount`, `shipping_amount`, `discount_amount`, `credit_hold_override`, `credit_hold_override_reason`, `notes`, `lines`, `actor` | `POST /api/erp/ar/invoices/{ar_invoice_id}/preview`, `POST /api/erp/ar/invoices/{ar_invoice_id}/commit` |
| `ARInvoiceActionRequest` | `actor`, `reason`, `posting_date`, `period_id`, `credit_hold_override`, `credit_hold_override_reason` | `POST /api/erp/ar/invoices/{ar_invoice_id}/{action_key}/preview`, `POST /api/erp/ar/invoices/{ar_invoice_id}/{action_key}/commit` |
| `CashReceiptApplicationRequest` | `ar_invoice_id`, `application_amount`, `discount_taken`, `writeoff_amount`, `memo` | Nested in cash receipt create, update, and apply requests |
| `CashReceiptCreateRequest` | `receipt_number`, `customer_id`, `receipt_date`, `posting_date`, `period_id`, `payment_method`, `payment_reference`, `currency`, `receipt_amount`, `notes`, `applications`, `actor` | `POST /api/erp/ar/cash-receipts/preview`, `POST /api/erp/ar/cash-receipts/commit` |
| `CashReceiptUpdateRequest` | `customer_id`, `receipt_date`, `posting_date`, `period_id`, `payment_method`, `payment_reference`, `currency`, `receipt_amount`, `notes`, `applications`, `actor` | `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/preview`, `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/commit` |
| `CashReceiptApplyRequest` | `applications`, `actor` | `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/apply/preview`, `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/apply/commit` |
| `CashReceiptActionRequest` | `actor`, `posting_date`, `period_id`, `void_reason` | `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/{action_key}/preview`, `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/{action_key}/commit` |
| `BankAccountCreateRequest` | `bank_account_code`, `bank_account_name`, `bank_name`, `account_type`, `currency`, `gl_account_code`, `status`, `opening_balance`, `opening_balance_date`, `masked_account_number`, `routing_reference`, `notes`, `actor` | `POST /api/erp/cash/bank-accounts/preview`, `POST /api/erp/cash/bank-accounts/commit` |
| `BankAccountUpdateRequest` | `bank_account_name`, `bank_name`, `account_type`, `currency`, `gl_account_code`, `opening_balance`, `opening_balance_date`, `masked_account_number`, `routing_reference`, `notes`, `actor` | `POST /api/erp/cash/bank-accounts/{bank_account_id}/preview`, `POST /api/erp/cash/bank-accounts/{bank_account_id}/commit` |
| `BankAccountStatusRequest` | `status`, `actor` | `POST /api/erp/cash/bank-accounts/{bank_account_id}/status/preview`, `POST /api/erp/cash/bank-accounts/{bank_account_id}/status/commit` |
| `CashLedgerEntryCreateRequest` | `cash_entry_number`, bank account reference, transaction/posting dates, `period_id`, `transaction_type`, `direction`, source document fields, payment fields, `currency`, `amount`, debit/credit account codes, `memo`, `actor` | `POST /api/erp/cash/ledger-entries/preview`, `POST /api/erp/cash/ledger-entries/commit` |
| `CashLedgerEntryActionRequest` | `actor`, `posting_date`, `period_id`, `void_reason` | `POST /api/erp/cash/ledger-entries/{cash_ledger_entry_id}/{action_key}/preview`, `POST /api/erp/cash/ledger-entries/{cash_ledger_entry_id}/{action_key}/commit` |
| `CashPositionFilters` | `as_of_date`, `bank_account_id`, `bank_account_code`, `currency`, `account_type`, `status`, `include_inactive`, `include_zero_balance` | `GET /api/erp/reports/cash-position` query parameters |
| `BankStatementCreateRequest` | `statement_number`, bank account reference, statement dates, opening/closing balances, `currency`, `source_type`, `notes`, `lines`, `actor` | `POST /api/erp/cash/bank-statements/preview`, `POST /api/erp/cash/bank-statements/commit` |
| `BankStatementUpdateRequest` | statement dates, opening/closing balances, `currency`, `source_type`, `notes`, `lines`, `actor` | `POST /api/erp/cash/bank-statements/{bank_statement_id}/preview`, `POST /api/erp/cash/bank-statements/{bank_statement_id}/commit` |
| `BankStatementActionRequest` | `actor`, `void_reason` | `POST /api/erp/cash/bank-statements/{bank_statement_id}/{action_key}/preview`, `POST /api/erp/cash/bank-statements/{bank_statement_id}/{action_key}/commit` |
| `BankReconciliationCreateRequest` | `reconciliation_number`, bank account reference, `bank_statement_id`, `reconciliation_date`, `actor` | `POST /api/erp/cash/bank-reconciliations/preview`, `POST /api/erp/cash/bank-reconciliations/commit` |
| `BankReconciliationUpdateRequest` | `reconciliation_date`, `actor` | `POST /api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/preview`, `POST /api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/commit` |
| `BankReconciliationMatchRequest` | `actor`, `matches`, `use_suggestions` | `POST /api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/match/preview`, `POST /api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/match/commit` |
| `BankReconciliationActionRequest` | `actor`, `rejection_reason`, `reopen_reason`, `void_reason` | `POST /api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/{action_key}/preview`, `POST /api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/{action_key}/commit` |
| `BankReconciliationStatusFilters` | `as_of_date`, `bank_account_id`, `bank_account_code`, `currency`, `status`, `include_zero_activity` | `GET /api/erp/reports/bank-reconciliation-status` query parameters |
| `APInvoiceLineRequest` | `po_line_id`, `receipt_line_id`, `item_description`, `category`, `quantity_invoiced`, `unit_price`, `line_amount`, `gl_account_code`, `department`, `project`, `memo` | Nested in AP invoice create and update requests |
| `APInvoiceCreateRequest` | `invoice_number`, `vendor_id`, `vendor_invoice_number`, `invoice_type`, `po_id`, `receipt_id`, `invoice_date`, `due_date`, `posting_date`, `period_id`, `payment_terms`, `currency`, optional `tax_code`, `tax_amount`, `shipping_amount`, `hold_reason`, `lines`, `actor` | `POST /api/erp/ap/invoices/preview`, `POST /api/erp/ap/invoices/commit` |
| `APInvoiceUpdateRequest` | `vendor_id`, `vendor_invoice_number`, `invoice_type`, `po_id`, `receipt_id`, `invoice_date`, `due_date`, `posting_date`, `period_id`, `payment_terms`, `currency`, optional `tax_code`, `tax_amount`, `shipping_amount`, `hold_reason`, `lines`, `actor` | `POST /api/erp/ap/invoices/{ap_invoice_id}/preview`, `POST /api/erp/ap/invoices/{ap_invoice_id}/commit` |
| `APInvoiceActionRequest` | `actor`, `reason`, `posting_date`, `period_id` | `POST /api/erp/ap/invoices/{ap_invoice_id}/{action_key}/preview`, `POST /api/erp/ap/invoices/{ap_invoice_id}/{action_key}/commit` |
| `PaymentRunLineRequest` | `ap_invoice_id`, `payment_amount`, `discount_amount`, `memo` | Nested in Payment Run create and update requests |
| `PaymentRunCreateRequest` | `payment_run_number`, `payment_date`, `payment_method`, `currency`, `payment_reference`, `notes`, `lines`, `actor` | `POST /api/erp/ap/payment-runs/preview`, `POST /api/erp/ap/payment-runs/commit` |
| `PaymentRunUpdateRequest` | `payment_date`, `payment_method`, `currency`, `payment_reference`, `notes`, `lines`, `actor` | `POST /api/erp/ap/payment-runs/{payment_run_id}/preview`, `POST /api/erp/ap/payment-runs/{payment_run_id}/commit` |
| `PaymentRunActionRequest` | `actor`, `reason`, `payment_reference` | `POST /api/erp/ap/payment-runs/{payment_run_id}/{action_key}/preview`, `POST /api/erp/ap/payment-runs/{payment_run_id}/{action_key}/commit` |
| `InventoryItemCreateRequest` | `item_number`, `item_name`, `item_type`, `category`, `uom`, `track_inventory`, `standard_cost`, `valuation_method`, item GL account codes, `status`, `effective_date`, `retired_date`, `actor` | `POST /api/erp/inventory/items/preview`, `POST /api/erp/inventory/items/commit` |
| `InventoryItemUpdateRequest` | `item_name`, `item_type`, `category`, `uom`, `track_inventory`, `standard_cost`, `valuation_method`, item GL account codes, `effective_date`, `retired_date`, `actor` | `POST /api/erp/inventory/items/{item_id}/preview`, `POST /api/erp/inventory/items/{item_id}/commit` |
| `InventoryItemStatusRequest` | `status`, `actor`, `retired_date` | `POST /api/erp/inventory/items/{item_id}/status/preview`, `POST /api/erp/inventory/items/{item_id}/status/commit` |
| `WarehouseCreateRequest` | `warehouse_code`, `warehouse_name`, `warehouse_type`, `site_code`, `status`, manager/address fields, `allow_negative_stock`, `actor` | `POST /api/erp/inventory/warehouses/preview`, `POST /api/erp/inventory/warehouses/commit` |
| `WarehouseUpdateRequest` | `warehouse_name`, `warehouse_type`, `site_code`, manager/address fields, `allow_negative_stock`, `actor` | `POST /api/erp/inventory/warehouses/{warehouse_id}/preview`, `POST /api/erp/inventory/warehouses/{warehouse_id}/commit` |
| `WarehouseStatusRequest` | `status`, `actor` | `POST /api/erp/inventory/warehouses/{warehouse_id}/status/preview`, `POST /api/erp/inventory/warehouses/{warehouse_id}/status/commit` |
| `InventoryTransactionLineRequest` | `item_id`, `item_number`, source/destination warehouse IDs/codes, `quantity`, `unit_cost`, `total_cost`, `movement_direction`, `memo` | Nested in Inventory Transaction create and update requests |
| `InventoryTransactionCreateRequest` | `transaction_number`, `transaction_type`, `transaction_date`, `source_document_type`, `source_document_id`, `reason_code`, `memo`, `lines`, `actor` | `POST /api/erp/inventory/transactions/preview`, `POST /api/erp/inventory/transactions/commit` |
| `InventoryTransactionUpdateRequest` | `transaction_type`, `transaction_date`, `source_document_type`, `source_document_id`, `reason_code`, `memo`, `lines`, `actor` | `POST /api/erp/inventory/transactions/{inventory_transaction_id}/preview`, `POST /api/erp/inventory/transactions/{inventory_transaction_id}/commit` |
| `InventoryTransactionActionRequest` | `actor`, `void_reason` | `POST /api/erp/inventory/transactions/{inventory_transaction_id}/post/preview`, `POST /api/erp/inventory/transactions/{inventory_transaction_id}/post/commit`, `POST /api/erp/inventory/transactions/{inventory_transaction_id}/void/preview`, `POST /api/erp/inventory/transactions/{inventory_transaction_id}/void/commit` |
| `CycleCountLineRequest` | `item_id`, `item_number`, `counted_quantity`, `variance_reason_code`, `memo` | Nested in Cycle Count create and update requests |
| `CycleCountCreateRequest` | `count_number`, `count_type`, `warehouse_id`, `warehouse_code`, `count_date`, variance thresholds, `notes`, `lines`, `actor` | `POST /api/erp/inventory/cycle-counts/preview`, `POST /api/erp/inventory/cycle-counts/commit` |
| `CycleCountUpdateRequest` | `count_type`, `warehouse_id`, `warehouse_code`, `count_date`, variance thresholds, `notes`, `lines`, `actor` | `POST /api/erp/inventory/cycle-counts/{cycle_count_id}/preview`, `POST /api/erp/inventory/cycle-counts/{cycle_count_id}/commit` |
| `CycleCountResultsRequest` | `actor`, result `lines` with count line/item reference, `counted_quantity`, `variance_reason_code`, `memo` | `POST /api/erp/inventory/cycle-counts/{cycle_count_id}/results/preview`, `POST /api/erp/inventory/cycle-counts/{cycle_count_id}/results/commit` |
| `CycleCountActionRequest` | `actor`, `reason` | `POST /api/erp/inventory/cycle-counts/{cycle_count_id}/{action_key}/preview`, `POST /api/erp/inventory/cycle-counts/{cycle_count_id}/{action_key}/commit` |
| `FixedAssetCreateRequest` | asset identity/category/type fields, acquisition/service/posting dates, cost/salvage/useful-life/depreciation fields, location/department/custodian, vendor/AP/PO references, serial/manufacturer/model, Fixed Assets GL account codes, notes, `actor` | `POST /api/erp/fa/fixed-assets/preview`, `POST /api/erp/fa/fixed-assets/commit` |
| `FixedAssetUpdateRequest` | editable Draft asset acquisition fields, accounting references, notes, `actor` | `POST /api/erp/fa/fixed-assets/{asset_id}/preview`, `POST /api/erp/fa/fixed-assets/{asset_id}/commit` |
| `FixedAssetCapitalizationRequest` | `actor`, `placed_in_service_date`, `posting_date`, `period_id` | `POST /api/erp/fa/fixed-assets/{asset_id}/capitalize/preview`, `POST /api/erp/fa/fixed-assets/{asset_id}/capitalize/commit` |
| `FixedAssetStatusRequest` | `status`, `actor`, `retired_date` | `POST /api/erp/fa/fixed-assets/{asset_id}/status/preview`, `POST /api/erp/fa/fixed-assets/{asset_id}/status/commit` |
| `DepreciationScheduleGenerateRequest` | `schedule_number`, `asset_id`, `asset_number`, `depreciation_start_date`, `notes`, `actor` | `POST /api/erp/fa/depreciation-schedules/preview`, `POST /api/erp/fa/depreciation-schedules/commit` |
| `DepreciationScheduleUpdateRequest` | Draft schedule `depreciation_start_date`, `notes`, `actor` | `POST /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/preview`, `POST /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/commit` |
| `DepreciationScheduleActionRequest` | `actor`, `reason`, `posting_date`, `period_id` | `POST /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/{action_key}/preview`, `POST /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/{action_key}/commit` |
| `FixedAssetTransferCreateRequest` | `transfer_number`, `asset_id`, `asset_number`, `transfer_date`, target location/department/custodian, `reason_code`, `notes`, `actor` | `POST /api/erp/fa/fixed-asset-transfers/preview`, `POST /api/erp/fa/fixed-asset-transfers/commit` |
| `FixedAssetTransferUpdateRequest` | Draft transfer asset reference, `transfer_date`, target location/department/custodian, `reason_code`, `notes`, `actor` | `POST /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/preview`, `POST /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/commit` |
| `FixedAssetDisposalCreateRequest` | `disposal_number`, asset reference, disposal/posting dates, `period_id`, `disposal_method`, proceeds/costs, disposal GL account codes, buyer/reference/notes, `actor` | `POST /api/erp/fa/fixed-asset-disposals/preview`, `POST /api/erp/fa/fixed-asset-disposals/commit` |
| `FixedAssetDisposalUpdateRequest` | Draft disposal asset reference, disposal/posting dates, `period_id`, `disposal_method`, proceeds/costs, disposal GL account codes, buyer/reference/notes, `actor` | `POST /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/preview`, `POST /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/commit` |
| `FixedAssetLifecycleActionRequest` | `actor`, `reason`, optional `posting_date`, optional `period_id` | `POST /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/{action_key}/preview`, `POST /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/{action_key}/commit`, `POST /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/{action_key}/preview`, `POST /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/{action_key}/commit` |
| `PurchaseRequisitionLineRequest` | `item_description`, `category`, `quantity`, `unit_price`, `line_amount`, `gl_account_code`, `department`, `project`, `memo` | Nested in purchase requisition create and update requests |
| `PurchaseRequisitionCreateRequest` | `requisition_number`, `requester`, `department`, `cost_center`, `requested_date`, `needed_by_date`, `preferred_vendor_id`, `business_justification`, `currency`, `lines`, `actor` | `POST /api/erp/procurement/requisitions/preview`, `POST /api/erp/procurement/requisitions/commit` |
| `PurchaseRequisitionUpdateRequest` | `requester`, `department`, `cost_center`, `requested_date`, `needed_by_date`, `preferred_vendor_id`, `business_justification`, `currency`, `lines`, `actor` | `POST /api/erp/procurement/requisitions/{requisition_id}/preview`, `POST /api/erp/procurement/requisitions/{requisition_id}/commit` |
| `PurchaseRequisitionActionRequest` | `actor`, `reason` | `POST /api/erp/procurement/requisitions/{requisition_id}/{action_key}/preview`, `POST /api/erp/procurement/requisitions/{requisition_id}/{action_key}/commit` |
| `PurchaseOrderLineRequest` | `source_requisition_line_id`, `item_description`, `category`, `quantity_ordered`, `quantity_received`, `unit_price`, `line_amount`, `gl_account_code`, `department`, `project`, `memo` | Nested in purchase order create and update requests |
| `PurchaseOrderCreateRequest` | `po_number`, `source_requisition_id`, `vendor_id`, `buyer`, `department`, `cost_center`, `order_date`, `expected_delivery_date`, `payment_terms`, `currency`, optional `tax_code`, `tax_amount`, `shipping_amount`, `notes`, `lines`, `actor` | `POST /api/erp/procurement/purchase-orders/preview`, `POST /api/erp/procurement/purchase-orders/commit` |
| `PurchaseOrderUpdateRequest` | `vendor_id`, `buyer`, `department`, `cost_center`, `order_date`, `expected_delivery_date`, `payment_terms`, `currency`, optional `tax_code`, `tax_amount`, `shipping_amount`, `notes`, `lines`, `actor` | `POST /api/erp/procurement/purchase-orders/{po_id}/preview`, `POST /api/erp/procurement/purchase-orders/{po_id}/commit` |
| `PurchaseOrderFromRequisitionRequest` | `po_number`, `source_requisition_id`, `vendor_id`, `buyer`, `order_date`, `expected_delivery_date`, `payment_terms`, `currency`, optional `tax_code`, `tax_amount`, `shipping_amount`, `notes`, `actor` | `POST /api/erp/procurement/purchase-orders/from-requisition/preview`, `POST /api/erp/procurement/purchase-orders/from-requisition/commit` |
| `PurchaseOrderActionRequest` | `actor`, `reason` | `POST /api/erp/procurement/purchase-orders/{po_id}/{action_key}/preview`, `POST /api/erp/procurement/purchase-orders/{po_id}/{action_key}/commit` |
| `ReceiptLineRequest` | `po_line_id`, `quantity_received`, `quantity_accepted`, `quantity_rejected`, `rejection_reason`, `memo` | Nested in receipt create requests |
| `ReceiptCreateRequest` | `receipt_number`, `po_id`, `received_date`, `receiver`, `packing_slip_number`, `carrier`, `tracking_number`, `notes`, `lines`, `actor` | `POST /api/erp/procurement/receipts/preview`, `POST /api/erp/procurement/receipts/commit` |
| `ReceiptVoidRequest` | `actor`, `void_reason` | `POST /api/erp/procurement/receipts/{receipt_id}/void/preview`, `POST /api/erp/procurement/receipts/{receipt_id}/void/commit` |
| `BudgetVersionCreateRequest` | `budget_version_code`, `budget_version_name`, `fiscal_year`, `scenario`, `currency`, `description`, `actor` | `POST /api/erp/budget/versions/preview`, `POST /api/erp/budget/versions/commit` |
| `BudgetVersionUpdateRequest` | Draft budget version name, `fiscal_year`, scenario, currency, description, `actor` | `POST /api/erp/budget/versions/{budget_version_id}/preview`, `POST /api/erp/budget/versions/{budget_version_id}/commit` |
| `BudgetVersionActionRequest` | `actor`, `reason` | `POST /api/erp/budget/versions/{budget_version_id}/{action_key}/preview`, `POST /api/erp/budget/versions/{budget_version_id}/{action_key}/commit` |
| `BudgetLineCreateRequest` | `budget_version_id`, account and period references, dimensions, `budget_amount`, `currency`, `memo`, `actor` | `POST /api/erp/budget/lines/preview`, `POST /api/erp/budget/lines/commit` |
| `BudgetLineUpdateRequest` | Draft budget line account/period/dimension/amount fields, `memo`, `actor` | `POST /api/erp/budget/lines/{budget_line_id}/preview`, `POST /api/erp/budget/lines/{budget_line_id}/commit` |
| `BudgetLineActionRequest` | `actor`, `reason` | `POST /api/erp/budget/lines/{budget_line_id}/void/preview`, `POST /api/erp/budget/lines/{budget_line_id}/void/commit` |
| `BudgetVsActualFilters` | `fiscal_year`, `period_id`, `budget_version_id`, `budget_version_code`, `scenario`, `account_code`, `account_type`, `department`, `project`, `currency`, zero-row flags, `variance_threshold_percent` | `GET /api/erp/reports/budget-vs-actual` query parameters |
| `ForecastVersionCreateRequest` | `forecast_version_code`, `forecast_version_name`, `fiscal_year`, `scenario`, `forecast_cycle`, baseline budget reference, `currency`, `description`, `actor` | `POST /api/erp/forecast/versions/preview`, `POST /api/erp/forecast/versions/commit` |
| `ForecastVersionUpdateRequest` | Draft forecast version name, fiscal year, scenario, forecast cycle, baseline budget reference, currency, description, `actor` | `POST /api/erp/forecast/versions/{forecast_version_id}/preview`, `POST /api/erp/forecast/versions/{forecast_version_id}/commit` |
| `ForecastVersionActionRequest` | `actor`, `rejection_reason` | `POST /api/erp/forecast/versions/{forecast_version_id}/{action_key}/preview`, `POST /api/erp/forecast/versions/{forecast_version_id}/{action_key}/commit` |
| `ForecastLineCreateRequest` | `forecast_version_id`, account and period references, dimensions, `forecast_amount`, `currency`, driver fields, `assumption_id`, `memo`, `actor` | `POST /api/erp/forecast/lines/preview`, `POST /api/erp/forecast/lines/commit` |
| `ForecastLineUpdateRequest` | Draft forecast line account/period/dimension/amount, driver, assumption, memo, `actor` | `POST /api/erp/forecast/lines/{forecast_line_id}/preview`, `POST /api/erp/forecast/lines/{forecast_line_id}/commit` |
| `ForecastLineActionRequest` | `actor`, `void_reason` | `POST /api/erp/forecast/lines/{forecast_line_id}/void/preview`, `POST /api/erp/forecast/lines/{forecast_line_id}/void/commit` |
| `ForecastAssumptionRecordRequest` | `forecast_version_id`, assumption code/name/type/value/unit, `status`, `memo`, `actor` | `POST /api/erp/forecast/assumptions/preview`, `POST /api/erp/forecast/assumptions/commit`, update endpoints |
| `ForecastVsBudgetActualFilters` | `fiscal_year`, `period_id`, forecast and budget version references, scenario, cycle, account/dimension/currency filters, zero-row flags, `variance_threshold_percent` | `GET /api/erp/reports/forecast-vs-budget-actual` query parameters |

## Existing Routes

### Health and Simulator Status

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Basic service health and metadata |
| GET | `/api/monitoring/health` | Monitoring health payload |
| GET | `/api/simulator/status` | Simulator row counts, storage, generation, export, validation, and frontend status |
| GET | `/api/simulator/config` | Sanitized runtime configuration |
| GET | `/api/simulator/health` | Aggregate simulator health |

### Dashboard

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/dashboard/summary` | Cached domain summary, row counts, generation, validation, export, and top table metrics |

### Generation

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/generation/runs` | Recent generation run history | None |
| GET | `/api/generation/status` | Current generation status | None |
| GET | `/api/generation/logs` | Recent JSONL generation logs | None |
| POST | `/api/generation/seed` | Run seed generation and replace generated source files | Request body `confirm=true` |
| POST | `/api/generation/incremental` | Run incremental generation | Request body `confirm=true` |
| POST | `/api/generation/validation` | Run source data validation | None |
| POST | `/api/generation/continuous/start` | Return guarded command for local continuous runner | None |
| POST | `/api/generation/continuous/stop` | Request stop for local continuous runner | None |

### Source Data Reads

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/row-counts` | Row counts by source namespace and table |
| GET | `/api/netsuite/{entity}` | NetSuite-like table rows |
| GET | `/api/sap/{entity}` | SAP HANA-like table rows |
| GET | `/api/samples/{source}/{entity}` | Sample table rows with metadata for UI pages |

### Exports

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/exports/batches` | Export manifests | None |
| GET | `/api/exports/files` | Export file inventory | None |
| POST | `/api/exports/batches` | Create export batch | Request body `confirm=true` |

### Monitoring and Validation

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/monitoring/source-freshness` | Source freshness and latest generation/export/validation timestamps |
| GET | `/api/monitoring/validation` | Latest validation summary |
| GET | `/api/monitoring/export-manifest` | Latest export manifest summary |
| GET | `/api/monitoring/run-history` | Recent generation, validation, and export run history |
| GET | `/api/monitoring/security-events` | Empty security event schema placeholder |
| GET | `/api/monitoring/user-access` | Empty user access schema placeholder |
| GET | `/api/monitoring/schema-drift-events` | Schema drift rows from latest export monitoring data |
| GET | `/api/monitoring/data-quality-issues` | Data quality issue rows from latest export monitoring data |
| GET | `/api/validation/results` | Current validation payload |

### Operations and Frontend Serving

| Method | Route | Purpose |
| --- | --- | --- |
| POST | `/api/operations/adls-smoke-upload` | Run/upload tiny ADLS smoke batch after phrase confirmation |
| GET | `/assets/{asset_path:path}` | Serve built frontend assets |
| GET | `/` | Serve frontend root when built frontend exists |
| GET | `/{full_path:path}` | Serve frontend SPA fallback |

### ERP General Ledger Chart of Accounts

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/gl/chart-of-accounts` | List committed operational Chart of Accounts records | None |
| POST | `/api/erp/gl/chart-of-accounts/preview` | Validate and preview account creation | None |
| POST | `/api/erp/gl/chart-of-accounts/commit` | Commit account creation to `data/erp/chart_of_accounts.csv` and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/gl/chart-of-accounts/{account_id}/preview` | Validate and preview account attribute update | None |
| POST | `/api/erp/gl/chart-of-accounts/{account_id}/commit` | Commit account attribute update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/gl/chart-of-accounts/{account_id}/status/preview` | Validate and preview account status transition | None |
| POST | `/api/erp/gl/chart-of-accounts/{account_id}/status/commit` | Commit account status transition and append audit | `X-Confirm-Generation: true` |

Status support is limited to Draft, Active, Blocked, and Retired. Blocked and Retired accounts are treated as non-posting accounts. Retired accounts cannot be reactivated by the current supported transition map.

### ERP General Ledger Fiscal Periods

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/gl/fiscal-periods` | List committed operational fiscal periods | None |
| POST | `/api/erp/gl/fiscal-periods/preview` | Validate and preview fiscal period creation | None |
| POST | `/api/erp/gl/fiscal-periods/commit` | Commit fiscal period creation to `data/erp/fiscal_periods.csv` and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/gl/fiscal-periods/{period_id}/preview` | Validate and preview fiscal period update | None |
| POST | `/api/erp/gl/fiscal-periods/{period_id}/commit` | Commit fiscal period update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/gl/fiscal-periods/{period_id}/status/preview` | Validate and preview fiscal period status transition | None |
| POST | `/api/erp/gl/fiscal-periods/{period_id}/status/commit` | Commit fiscal period status transition and append audit | `X-Confirm-Generation: true` |

Status support is limited to Future, Open, Soft Closed, and Closed. Only one fiscal period may be Open within a fiscal year. Closed-to-Open requires `reopen=true`, which records a `REOPEN_PERIOD` audit event.

### ERP General Ledger Journal Entries

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/gl/journal-entries` | List committed operational journal headers with line counts | None |
| GET | `/api/erp/gl/journal-entries/{journal_id}` | Read one journal header with lines | None |
| POST | `/api/erp/gl/journal-entries/preview` | Validate and preview journal creation | None |
| POST | `/api/erp/gl/journal-entries/commit` | Commit journal header and lines to operational CSVs and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/gl/journal-entries/{journal_id}/preview` | Validate and preview Draft journal update | None |
| POST | `/api/erp/gl/journal-entries/{journal_id}/commit` | Commit Draft journal update and replace its lines | `X-Confirm-Generation: true` |
| POST | `/api/erp/gl/journal-entries/{journal_id}/{action_key}/preview` | Validate and preview submit, approve, reject, post, void, or return-draft action | None |
| POST | `/api/erp/gl/journal-entries/{journal_id}/{action_key}/commit` | Commit submit, approve, reject, post, void, or return-draft action and append audit | `X-Confirm-Generation: true` |

Supported action keys:

```text
submit
approve
reject
post
void
return-draft
```

Status support is limited to Draft, Pending Approval, Approved, Rejected, Posted, and Voided. Journal lines must balance, use Active posting accounts from Chart of Accounts, and post only to the selected Open fiscal period. Posted and Voided journals are immutable. Posted journal reversal is deferred to a future workflow.

### ERP General Ledger Subledger Posting

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/gl/subledger-posting/eligible-documents` | Return eligible final subledger documents not already linked to a GL journal by default | None |
| GET | `/api/erp/gl/subledger-posting/runs` | List Subledger Posting run headers | None |
| GET | `/api/erp/gl/subledger-posting/runs/{run_id}` | Read one posting run with lines and exceptions | None |
| GET | `/api/erp/gl/subledger-posting/links` | List source document to GL journal duplicate-control links | None |
| GET | `/api/erp/gl/subledger-posting/exceptions` | List persisted posting exceptions | None |
| POST | `/api/erp/gl/subledger-posting/runs/preview` | Validate and preview posting run creation, accounting entries, and exceptions | None |
| POST | `/api/erp/gl/subledger-posting/runs/commit` | Commit posting run headers, lines, exceptions, and audit event | `X-Confirm-Generation: true` plus `gl.workflow.commit` role permission |
| POST | `/api/erp/gl/subledger-posting/runs/{run_id}/post/preview` | Preview Posted GL journals and GL links for a Ready posting run | None |
| POST | `/api/erp/gl/subledger-posting/runs/{run_id}/post/commit` | Create source-linked Posted GL journals, write GL links, update run/line statuses, and append audit | `X-Confirm-Generation: true` plus `gl.post` role permission |
| POST | `/api/erp/gl/subledger-posting/runs/{run_id}/cancel/preview` | Preview canceling a Draft, Ready, or Exception posting run | None |
| POST | `/api/erp/gl/subledger-posting/runs/{run_id}/cancel/commit` | Mark a non-posted posting run Canceled and append audit | `X-Confirm-Generation: true` plus `gl.void.reverse` role permission |

Supported source documents are Posted AP Invoices, Paid AP Payment Runs, Posted AR Invoices, Posted Cash Receipts, Posted Cash Ledger Entries, Posted Fixed Asset Depreciation Schedules, Posted Inventory Transactions, and Posted Fixed Asset Disposals. Posting commit creates one Posted GL journal per ready source document and writes `data/erp/subledger_gl_links.csv` to prevent duplicate posting. Same-account Inventory Transfer sources commit as Skipped/No GL Impact links without journal rows. Missing posting rules, inactive/non-posting accounts, invalid source accounting distributions, and unbalanced previews are returned as posting exceptions; Hard Error exceptions block posting commit.

### ERP Reports Trial Balance

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/reports/trial-balance` | Return a read-only Trial Balance over posted General Ledger journal lines | None |

Supported query filters:

```text
fiscal_year
period_id
start_date
end_date
account_code
account_type
include_zero_activity
```

Output row fields:

```text
account_code
account_name
account_type
normal_balance
debit_total
credit_total
net_debit
net_credit
activity_count
first_posting_date
last_posting_date
```

Report-level fields:

```text
total_debits
total_credits
total_net_debits
total_net_credits
is_balanced
generated_at
filters_applied
```

Trial Balance includes only Journal Entries with `status = Posted`. Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded. The endpoint is read-only and does not append workflow operation audit events. CSV export is documented as a near-term follow-up and is not implemented in ERP-03-04.

### ERP Reports General Ledger Detail and Register

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/reports/gl-detail` | Return read-only journal line detail over General Ledger journals, accounts, and fiscal periods | None |
| GET | `/api/erp/reports/journal-register` | Return read-only journal header register with lifecycle actors and status counts | None |

Supported GL Detail query filters:

```text
fiscal_year
period_id
start_date
end_date
account_code
account_type
department
project
source
journal_status
journal_number
created_by
approved_by
posted_by
include_unposted
```

Supported Journal Register query filters:

```text
fiscal_year
period_id
start_date
end_date
source
journal_status
journal_number
created_by
approved_by
posted_by
```

GL Detail row fields include journal id/number/status, journal date, posting date, fiscal period id/year/number, account code/name/type/normal balance, line number, department, project, debit, credit, net debit, net credit, memo, source, description, created by, approved by, posted by, and posted timestamp. Totals include total debits, total credits, total net debits, total net credits, row count, journal count, account count, balanced state, generated timestamp, filters applied, and report basis.

Journal Register row fields include journal id/number, journal date, posting date, period id/year/number, source, description, status, total debit, total credit, line count, created/submitted/approved/rejected/posted/voided timestamps and actors. Totals include journal count, line count, total debits, total credits, counts by supported journal status, generated timestamp, and filters applied.

GL Detail defaults to Posted journals only and uses `posting_date` for date filters. Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded from default ledger totals. `include_unposted=true` includes unposted rows with their `journal_status` visible and sets `report_basis` to `posted_and_unposted_journals`. Journal Register includes all journal statuses by default and uses `journal_date` as the document date filter basis. Both endpoints are read-only, do not create missing CSV files, do not mutate source CSV files, and do not append workflow operation audit events.

### ERP Reports Financial Statements

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/reports/income-statement` | Return a read-only Income Statement over posted General Ledger revenue and expense activity | None |
| GET | `/api/erp/reports/balance-sheet` | Return a read-only Balance Sheet over cumulative posted General Ledger balances | None |
| GET | `/api/erp/reports/cash-flow-statement` | Return a read-only Cash Flow Statement over posted General Ledger cash-account activity and statement mappings | None |

Income Statement and Balance Sheet supported query filters:

```text
fiscal_year
period_id
start_date
end_date
as_of_date
department
project
account_code
account_type
include_zero_activity
include_unposted
```

Cash Flow Statement supported query filters:

```text
fiscal_year
period_id
start_date
end_date
as_of_date
department
project
cash_account_code
section
include_zero_activity
include_unposted
```

Income Statement row fields include account code/name/type, statement section, period debit, period credit, period amount, year-to-date debit, year-to-date credit, year-to-date amount, activity count, first posting date, and last posting date. Totals include total revenue, total expense, gross profit availability, operating income availability, net income, row count, generated timestamp, fiscal year, period id, period status, close status, close run number, filters applied, report basis, report basis note, and account type mapping.

Balance Sheet row fields include account code/name/type, statement section, debit balance, credit balance, balance amount, normal balance, activity count, first posting date, and last posting date. Totals include total assets, total liabilities, total equity, current-period net income, liabilities plus equity, accounting equation difference, balanced state, row count, generated timestamp, as-of date, fiscal year, period id, period status, close status, close run number, filters applied, report basis, report basis note, and account type mapping.

Cash Flow Statement row fields include section, activity type, counterpart account code/name/type, cash account code/name, journal id/number, posting date, period id, description, cash inflow, cash outflow, net cash flow, classification basis, and classification note. Totals include beginning cash balance, operating cash flow, investing cash flow, financing cash flow, unclassified cash flow, net change in cash, ending cash balance, calculated ending cash balance, cash reconciliation difference, reconciled state, row count, cash account count, generated timestamp, fiscal year, period id, start date, end date, filters applied, report basis, report basis note, mapping basis, mapping status, mapping message, and cash account codes.

Financial Statement reports default to Posted Journal Entries only. Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded by default; Voided journals never contribute to Cash Flow Statement totals. `include_unposted=true` includes non-voided unposted journals and sets `report_basis` to `posted_and_unposted_journals`. Income Statement presents Revenue credit activity as positive revenue and Expense debit activity as positive expense. Balance Sheet presents Asset debit balances as positive and Liability/Equity credit balances as positive. Current-period net income is surfaced as a Balance Sheet reconciliation component because retained earnings close is not implemented. Cash Flow Statement identifies cash accounts through `data/erp/financial_statement_mappings.json`, calculates beginning/ending cash from cash-account debit/credit activity, classifies movements through counterpart accounts, and surfaces internal cash-to-cash transfers with zero report net cash flow. The mapping file is a configurable scaffold, not Cash Management, bank master data, or bank reconciliation. GET report calls are read-only, do not create missing CSV files, do not mutate source CSV files, and do not append workflow operation audit events.

### ERP Reports Accounts Payable

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/reports/ap-aging` | Return a read-only AP Aging report over Posted AP invoices, vendor master data, payment status, and payment run effects | None |
| GET | `/api/erp/reports/vendor-balances` | Return a read-only Vendor Balance report over Posted AP invoices, scheduled payments, paid payment runs, and vendor eligibility | None |

Supported query filters:

```text
as_of_date
vendor_id
vendor_number
vendor_status
currency
aging_bucket
payment_status
include_zero_balance
include_scheduled_payments
```

AP Aging row fields include vendor id/number/name/status, AP invoice id/number, vendor invoice number, invoice date, due date, payment terms, currency, total amount, paid amount, scheduled amount, open amount, payment status, days past due, aging bucket, last payment run date/reference, and vendor hold/blocked indicator. Vendor Balance row fields include vendor id/number/name/status, default currency, currency, payment terms, open invoice count, invoice count, total invoice amount, total open amount, current amount, past due amount, scheduled payment amount, paid amount, net payable balance, oldest due date, max days past due, hold/blocked state, and payment eligibility.

AP Aging bucket totals include Current, 1-30, 31-60, 61-90, Over 90, total open amount, total scheduled amount, total paid amount, invoice count, and vendor count. Vendor Balance totals include vendor count, open invoice count, total invoice amount, total open amount, current amount, past due amount, scheduled payment amount, paid amount, net payable balance, and blocked/on-hold vendor count. Payment Scheduled invoices remain open and show scheduled amount separately; Paid payment runs reduce open AP balance; Voided/Canceled payment runs and Voided invoices do not contribute. Totals are grouped by currency through `totals_by_currency`; top-level totals are populated only when a single currency is present. GET report calls are read-only and do not append workflow operation audit events. CSV export is documented as a near-term follow-up and is not implemented in ERP-09-01.

### ERP Reports Accounts Receivable

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/reports/ar-aging` | Return a read-only AR Aging report over Posted AR invoices, current open amounts, customer status, and posted cash receipt history | None |
| GET | `/api/erp/reports/customer-balances` | Return a read-only Customer Balance report over Posted AR invoices, customer master data, and optional unapplied Posted cash receipts | None |

Supported query filters:

```text
as_of_date
customer_id
customer_number
customer_status
currency
aging_bucket
include_zero_balance
include_unapplied_cash
```

AR Aging row fields include customer id/number/name/status, invoice id/number/date/due date, payment terms, currency, total amount, open amount, payment status, days past due, aging bucket, last receipt date, credit hold, and invoice eligibility. Customer Balance row fields include customer id/number/name/status, default currency, currency, credit limit, open invoice count, total invoice amount, total open amount, current amount, past due amount, unapplied cash amount, net balance, oldest due date, max days past due, credit hold, and invoice eligibility.

AR Aging bucket totals include Current, 1-30, 31-60, 61-90, Over 90, total open amount, invoice count, and customer count. Customer Balance totals include customer count, open invoice count, total open amount, current amount, past due amount, unapplied cash amount, net balance, and credit-hold customer count. Totals are grouped by currency through `totals_by_currency`; top-level totals are populated only when a single currency is present. GET report calls are read-only and do not append workflow operation audit events. CSV export is documented as a near-term follow-up and is not implemented in ERP-07-04.

### ERP Reports Fixed Assets

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/reports/fixed-asset-register` | Return a read-only Fixed Asset Register over committed asset records, posted depreciation, latest transfer date, and disposal context | None |
| GET | `/api/erp/reports/depreciation-forecast` | Return a read-only depreciation forecast over Active, Capitalized, depreciable assets | None |
| GET | `/api/erp/reports/fixed-asset-disposals` | Return a read-only disposal register over fixed asset disposal workflow records | None |

Supported query filters:

```text
as_of_date
asset_id
asset_number
asset_category
asset_type
status
capitalization_status
department
location
custodian
depreciation_method
disposal_method
approval_status
start_date
end_date
include_disposed
include_retired
include_zero_book_value
```

Fixed Asset Register row fields include asset identity/name/category/type, capitalization and asset status, acquisition and placed-in-service dates, acquisition cost, salvage value, depreciable basis, accumulated depreciation, net book value, depreciation method, useful life, depreciation start date, location, department, custodian, vendor/AP/PO references, latest transfer date, disposal date/method, gain/loss amount, and lifecycle note. Report totals include asset counts by lifecycle status, acquisition cost, depreciable basis, accumulated depreciation, net book value, generated timestamp, as-of date, and filters applied.

Depreciation Forecast row fields include asset identity/name/category/type, depreciation method and start date, useful life, acquisition cost, salvage value, depreciable basis, accumulated depreciation, net book value, remaining depreciable amount, remaining life months, forecast period/date, forecast depreciation amount, projected accumulated depreciation, projected net book value, and forecast note. Report totals include forecast line count, asset count, total remaining depreciable amount, total forecast depreciation amount, generated timestamp, as-of date, and filters applied.

Disposal Register row fields include disposal identity/number, asset identity/name/category/type, disposal and posting dates, period, disposal method, status, approval status, acquisition cost, accumulated depreciation, net book value before disposal, proceeds, costs, gain/loss amount, journal id placeholder, buyer/recipient, reference number, posted metadata, and current asset dimensions. Report totals include disposal count, posted disposal count, acquisition cost, accumulated depreciation, net book value before disposal, disposal proceeds, disposal costs, gain/loss amount, generated timestamp, and filters applied.

Fixed Asset reports are read-only and do not create CSV files, mutate Fixed Assets operational CSV data, or append workflow operation audit events. Fixed Asset Register includes Capitalized assets by default and excludes Disposed and Retired assets unless requested. Depreciation Forecast excludes Disposed, Retired, and depreciation method `None` assets by default. CSV export is documented as a near-term follow-up and is not implemented in ERP-08-04.

### ERP Financial Close

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/financial-close/dashboard` | Return close dashboard periods, close runs, latest run, latest evidence, and summary counts | None |
| GET | `/api/erp/financial-close/runs` | List committed Financial Close run records | None |
| GET | `/api/erp/financial-close/runs/{close_run_id}` | Return one close run with committed check results | None |
| POST | `/api/erp/financial-close/readiness/preview` | Validate and preview close readiness checks across GL, AP, AR, Inventory, and Fixed Assets | None |
| POST | `/api/erp/financial-close/readiness/commit` | Commit readiness run/check records and append Financial Close audit event | `X-Confirm-Generation: true` |
| POST | `/api/erp/financial-close/soft-close/preview` | Validate and preview Soft Close period action plus readiness checks | None |
| POST | `/api/erp/financial-close/soft-close/commit` | Commit Soft Close run/check records, update Fiscal Period to Soft Closed, and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/financial-close/final-close/preview` | Validate and preview Final Close period action plus readiness checks | None |
| POST | `/api/erp/financial-close/final-close/commit` | Commit Final Close run/check records, update Fiscal Period to Closed, and append audit | `X-Confirm-Generation: true` |

Financial Close writes:

```text
data/erp/financial_close_runs.csv
data/erp/financial_close_check_results.csv
```

Readiness checks cover:

```text
General Ledger: period existence/status, Trial Balance balance, Approved unposted journals, Pending Approval journals, voided exclusion
Accounts Payable: Pending Match/Match Exception invoices, Approved unposted invoices, Pending Approval invoices, Scheduled unpaid payment runs as warnings
Accounts Receivable: Approved unposted invoices, Pending Approval invoices, Draft cash receipts, open AR balance summary
Inventory: Draft inventory transactions, Approved/Pending Review cycle counts, Inventory Valuation execution, negative stock policy
Fixed Assets: Approved unposted depreciation schedules, transfers, disposals, active disposed assets, depreciation forecast warnings
```

Soft Close requires the fiscal period to be Open and no hard blockers. Final Close requires the fiscal period to be Soft Closed and no hard blockers. Both actions reuse the existing Fiscal Period status workflow, so a close action appends a Financial Close audit event and the underlying Fiscal Period status event. Reopen is intentionally not exposed in ERP-09-03.

### ERP Reports Inventory Valuation

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/reports/inventory-valuation` | Return a read-only Inventory Valuation report over posted inventory transaction lines and Item Master Standard Cost | None |

Supported query filters:

```text
as_of_date
item_id
item_number
warehouse_id
warehouse_code
category
item_type
valuation_method
include_zero_quantity
```

Output row fields:

```text
item_id
item_number
item_name
item_type
category
uom
valuation_method
warehouse_id
warehouse_code
warehouse_name
quantity_on_hand
unit_cost
inventory_value
last_transaction_date
last_transaction_number
has_missing_cost
valuation_note
```

Report-level fields:

```text
total_quantity_on_hand
total_inventory_value
row_count
item_count
warehouse_count
missing_cost_count
generated_at
as_of_date
filters_applied
valuation_method_basis
```

Inventory Valuation includes only Inventory Transactions with `status = Posted`. Draft and Voided transactions are excluded. Quantities follow the Inventory Transaction stock effect rules for Receipt, Issue, Transfer, and Adjustment. Cycle Count effects are included through posted Inventory Transaction Adjustment records. The endpoint uses Item Master Standard Cost as the report valuation basis, surfaces missing Standard Cost without failing, is read-only, and does not append workflow operation audit events. CSV export is documented as a near-term follow-up and is not implemented in ERP-06-04.

### ERP Accounts Receivable Customer Management

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/ar/customers` | List committed operational customer records with invoice eligibility and credit-hold indicators | None |
| POST | `/api/erp/ar/customers/preview` | Validate and preview customer creation | None |
| POST | `/api/erp/ar/customers/commit` | Commit customer creation to `data/erp/customers.csv` and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/ar/customers/{customer_id}/preview` | Validate and preview customer attribute update | None |
| POST | `/api/erp/ar/customers/{customer_id}/commit` | Commit customer attribute update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/ar/customers/{customer_id}/status/preview` | Validate and preview customer status transition | None |
| POST | `/api/erp/ar/customers/{customer_id}/status/commit` | Commit customer status transition and append audit | `X-Confirm-Generation: true` |

Status support is limited to Draft, Active, Credit Hold, Blocked, and Inactive. Only Active customers are invoice eligible for AR invoice creation and cash receipt entry. Credit Hold customers are visible through the credit-hold helper and block invoice posting unless the AR invoice posting action supplies an explicit override and reason. Draft, Blocked, and Inactive customers are not invoice eligible. Inactive-to-Active reactivation is deferred to a future explicit workflow. The customer balance helper remains a zero-balance scaffold; posted open invoice balances and unapplied cash are exposed by AR Invoice and Cash Receipt helpers.

### ERP Accounts Receivable AR Invoices

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/ar/invoices` | List committed operational AR invoice records with line count and cash receipt eligibility | None |
| GET | `/api/erp/ar/invoices/{ar_invoice_id}` | Read committed AR invoice header, lines, and accounting distributions | None |
| POST | `/api/erp/ar/invoices/preview` | Validate and preview AR invoice creation | None |
| POST | `/api/erp/ar/invoices/commit` | Commit AR invoice header, lines, distributions, and audit event | `X-Confirm-Generation: true` |
| POST | `/api/erp/ar/invoices/{ar_invoice_id}/preview` | Validate and preview Draft AR invoice update | None |
| POST | `/api/erp/ar/invoices/{ar_invoice_id}/commit` | Commit Draft AR invoice update and replace lines/distributions | `X-Confirm-Generation: true` |
| POST | `/api/erp/ar/invoices/{ar_invoice_id}/{action_key}/preview` | Validate and preview submit, approve, reject, post, or void action | None |
| POST | `/api/erp/ar/invoices/{ar_invoice_id}/{action_key}/commit` | Commit submit, approve, reject, post, or void action and append audit | `X-Confirm-Generation: true` |

Supported action keys are `submit`, `approve`, `reject`, `post`, and `void`. AR invoice posting requires a posting date and matching Open fiscal period. Posted invoices expose `open_amount` for Cash Receipts. ERP-07-03 Cash Receipts update `open_amount` and payment status to `Partially Paid` or `Paid`; those payment statuses are not direct AR invoice user actions. Accounting impact is previewed and persisted as AR invoice distribution rows; automated GL journal creation is deferred.

### ERP Accounts Receivable Cash Receipts

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/ar/cash-receipts` | List committed operational cash receipt records with application count | None |
| GET | `/api/erp/ar/cash-receipts/eligible-invoices` | List Posted open AR invoices eligible for cash application, optionally filtered by `customer_id` | None |
| GET | `/api/erp/ar/cash-receipts/{cash_receipt_id}` | Read committed cash receipt header and application lines | None |
| POST | `/api/erp/ar/cash-receipts/preview` | Validate and preview cash receipt creation | None |
| POST | `/api/erp/ar/cash-receipts/commit` | Commit cash receipt header/applications and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/ar/cash-receipts/{cash_receipt_id}/preview` | Validate and preview Draft cash receipt update | None |
| POST | `/api/erp/ar/cash-receipts/{cash_receipt_id}/commit` | Commit Draft cash receipt update and replace applications | `X-Confirm-Generation: true` |
| POST | `/api/erp/ar/cash-receipts/{cash_receipt_id}/apply/preview` | Validate and preview Draft application replacement | None |
| POST | `/api/erp/ar/cash-receipts/{cash_receipt_id}/apply/commit` | Commit Draft application replacement and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/ar/cash-receipts/{cash_receipt_id}/{action_key}/preview` | Validate and preview post or void action | None |
| POST | `/api/erp/ar/cash-receipts/{cash_receipt_id}/{action_key}/commit` | Commit post or void action, update invoice balances where safe, and append audit | `X-Confirm-Generation: true` |

Supported action keys are `post` and `void`. Posting requires a posting date and matching Open fiscal period. Draft receipts do not mutate AR invoices. Posted receipts reduce selected invoice `open_amount` and set payment status to `Partially Paid` or `Paid`. Void restores invoice balances from the stored application snapshot when the current invoice open amount still matches the posted receipt result. `applied_amount` sums cash application amounts only; discounts and writeoffs reduce invoice balance but do not consume receipt cash. Automated GL journal creation, bank deposit matching, and bank reconciliation are deferred.

### ERP Cash Management

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/cash/bank-accounts` | List committed operational bank account records | None |
| GET | `/api/erp/cash/bank-accounts/{bank_account_id}` | Read one bank account record by ID or code | None |
| POST | `/api/erp/cash/bank-accounts/preview` | Validate and preview bank account creation | None |
| POST | `/api/erp/cash/bank-accounts/commit` | Commit bank account creation and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/cash/bank-accounts/{bank_account_id}/preview` | Validate and preview bank account update | None |
| POST | `/api/erp/cash/bank-accounts/{bank_account_id}/commit` | Commit bank account update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/cash/bank-accounts/{bank_account_id}/status/preview` | Validate and preview Draft, Active, Inactive, or Closed transition | None |
| POST | `/api/erp/cash/bank-accounts/{bank_account_id}/status/commit` | Commit bank account status transition and append audit | `X-Confirm-Generation: true` |
| GET | `/api/erp/cash/ledger-entries` | List committed operational cash ledger entries | None |
| GET | `/api/erp/cash/ledger-entries/{cash_ledger_entry_id}` | Read one cash ledger entry by ID or number | None |
| POST | `/api/erp/cash/ledger-entries/preview` | Validate and preview cash ledger entry creation | None |
| POST | `/api/erp/cash/ledger-entries/commit` | Commit cash ledger entry creation and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/cash/ledger-entries/{cash_ledger_entry_id}/{action_key}/preview` | Validate and preview `post` or `void` action | None |
| POST | `/api/erp/cash/ledger-entries/{cash_ledger_entry_id}/{action_key}/commit` | Commit `post` or `void`, refresh bank balance, and append audit | `X-Confirm-Generation: true` |
| GET | `/api/erp/reports/cash-position` | Return read-only Cash Position totals and rows from Bank Accounts plus Posted Cash Ledger entries | None |
| GET | `/api/erp/cash/bank-statements` | List committed bank statement headers | None |
| GET | `/api/erp/cash/bank-statements/{bank_statement_id}` | Read one bank statement with lines | None |
| POST | `/api/erp/cash/bank-statements/preview` | Validate and preview bank statement creation with lines | None |
| POST | `/api/erp/cash/bank-statements/commit` | Commit bank statement header/line records and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/cash/bank-statements/{bank_statement_id}/preview` | Validate and preview Draft bank statement update | None |
| POST | `/api/erp/cash/bank-statements/{bank_statement_id}/commit` | Commit Draft bank statement update and replace lines | `X-Confirm-Generation: true` |
| POST | `/api/erp/cash/bank-statements/{bank_statement_id}/{action_key}/preview` | Validate and preview `submit` or `void` action | None |
| POST | `/api/erp/cash/bank-statements/{bank_statement_id}/{action_key}/commit` | Commit statement submit or void action and append audit | `X-Confirm-Generation: true` |
| GET | `/api/erp/cash/bank-reconciliations` | List committed bank reconciliations | None |
| GET | `/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}` | Read reconciliation evidence, statement lines, matches, and matched ledger entries | None |
| POST | `/api/erp/cash/bank-reconciliations/preview` | Validate and preview bank reconciliation creation | None |
| POST | `/api/erp/cash/bank-reconciliations/commit` | Commit bank reconciliation header and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/preview` | Validate and preview Draft/Reopened reconciliation update | None |
| POST | `/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/commit` | Commit reconciliation update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/match/preview` | Suggest exact matches and preview exact/manual match records | None |
| POST | `/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/match/commit` | Commit match evidence and update statement-line match state; cash ledger remains Unreconciled | `X-Confirm-Generation: true` |
| POST | `/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/{action_key}/preview` | Validate and preview `submit`, `approve`, `reject`, `post`, `reopen`, or `void` action | None |
| POST | `/api/erp/cash/bank-reconciliations/{bank_reconciliation_id}/{action_key}/commit` | Commit reconciliation action, update ledger reconciled status on post/reopen, and append audit | `X-Confirm-Generation: true` |
| GET | `/api/erp/reports/bank-reconciliation-status` | Return read-only Bank Reconciliation Status totals and rows | None |

Bank Account status support is limited to Draft, Active, Inactive, and Closed. Active bank accounts require a GL account code that resolves to an Active posting Chart of Accounts record. Closed bank accounts are immutable.

Cash Ledger status support is limited to Draft, Posted, and Voided. Posting validates an Active bank account and an Open Fiscal Period for the supplied posting date/period. Voiding requires a Posted entry and a void reason. Draft and Voided cash ledger entries do not affect Cash Position totals.

Cash Position supported query filters:

```text
as_of_date
bank_account_id
bank_account_code
currency
account_type
status
include_inactive
include_zero_balance
```

Bank Statement status support is limited to Draft, Submitted, and Voided. Draft statements may be edited; Submitted statements are eligible for reconciliation; Voided statements are immutable.

Bank Reconciliation status support is limited to Draft, Matching, Pending Approval, Approved, Posted, Rejected, Reopened, and Voided. Matching commits write match evidence and update statement lines only. Posting requires Approved status, zero reconciliation difference, and matched statement lines; posting marks matched cash ledger entries Reconciled. Reopen releases matched ledger entries back to Unreconciled where safe.

Cash Position and Bank Reconciliation Status are read-only. They do not create missing CSV files, mutate Cash Management data, or append workflow operation audit events. External bank feeds, payment files, check printing, and automated AP/AR-to-cash-ledger posting are deferred.

### ERP Budget Management

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/budget/versions` | List committed budget version records | None |
| GET | `/api/erp/budget/versions/{budget_version_id}` | Read one budget version by ID or code | None |
| POST | `/api/erp/budget/versions/preview` | Validate and preview budget version creation | None |
| POST | `/api/erp/budget/versions/commit` | Commit budget version creation and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/budget/versions/{budget_version_id}/preview` | Validate and preview Draft budget version update | None |
| POST | `/api/erp/budget/versions/{budget_version_id}/commit` | Commit Draft budget version update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/budget/versions/{budget_version_id}/{action_key}/preview` | Validate and preview submit, approve, reject, activate, lock, or archive action | None |
| POST | `/api/erp/budget/versions/{budget_version_id}/{action_key}/commit` | Commit budget version lifecycle action, enforce active-version uniqueness, and append audit | `X-Confirm-Generation: true` plus Budget RBAC permission |
| GET | `/api/erp/budget/lines` | List committed budget line records | None |
| GET | `/api/erp/budget/lines/{budget_line_id}` | Read one budget line by ID | None |
| POST | `/api/erp/budget/lines/preview` | Validate and preview budget line creation | None |
| POST | `/api/erp/budget/lines/commit` | Commit budget line creation, refresh version totals, and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/budget/lines/{budget_line_id}/preview` | Validate and preview Draft budget line update | None |
| POST | `/api/erp/budget/lines/{budget_line_id}/commit` | Commit Draft budget line update, refresh version totals, and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/budget/lines/{budget_line_id}/void/preview` | Validate and preview budget line void action | None |
| POST | `/api/erp/budget/lines/{budget_line_id}/void/commit` | Commit budget line void action, refresh version totals, and append audit | `X-Confirm-Generation: true` plus `budget.void.reverse` role permission |
| GET | `/api/erp/reports/budget-vs-actual` | Return read-only Budget vs Actual rows, totals, and variance indicators from Budget Lines plus Posted GL journals | `X-ERP-Role` must allow `report.read` |

Supported budget version lifecycle states are Draft, Pending Approval, Approved, Active, Locked, Rejected, and Archived. Supported actions are `submit`, `approve`, `reject`, `activate`, `lock`, and `archive`. Only one Active budget version is allowed for a fiscal year, scenario, and currency. Locked and Archived versions are immutable.

Budget line records use `line_status` values of Active or Voided and are editable only while their parent budget version is Draft. Lines validate the parent version, fiscal period/year alignment, Active posting Chart of Accounts references, duplicate account/period/dimension combinations, matching currency, and nonnegative budget amount. Supported line actions are currently limited to `void`.

Budget vs Actual is read-only. It includes budget rows and, when requested, zero-budget actual rows from Posted General Ledger journal lines. Actual signs follow financial statement semantics: Revenue, Liability, and Equity use credit minus debit; other account types use debit minus credit. Variance equals actual minus budget, with Expense variance favorable when negative and other account types favorable when positive. The report does not create missing files, mutate budget or GL data, or append workflow operation audit events.

### ERP Forecast Management

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/forecast/versions` | List committed forecast version records | None |
| GET | `/api/erp/forecast/versions/{forecast_version_id}` | Read one forecast version by ID or code | None |
| POST | `/api/erp/forecast/versions/preview` | Validate and preview forecast version creation | None |
| POST | `/api/erp/forecast/versions/commit` | Commit forecast version creation and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/forecast/versions/{forecast_version_id}/preview` | Validate and preview Draft forecast version update | None |
| POST | `/api/erp/forecast/versions/{forecast_version_id}/commit` | Commit Draft forecast version update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/forecast/versions/{forecast_version_id}/{action_key}/preview` | Validate and preview submit, approve, reject, activate, lock, or archive action | None |
| POST | `/api/erp/forecast/versions/{forecast_version_id}/{action_key}/commit` | Commit forecast version lifecycle action, enforce active-version uniqueness, and append audit | `X-Confirm-Generation: true` plus Forecast RBAC permission |
| GET | `/api/erp/forecast/lines` | List committed forecast line records | None |
| GET | `/api/erp/forecast/lines/{forecast_line_id}` | Read one forecast line by ID | None |
| POST | `/api/erp/forecast/lines/preview` | Validate and preview forecast line creation | None |
| POST | `/api/erp/forecast/lines/commit` | Commit forecast line creation, refresh version totals, and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/forecast/lines/{forecast_line_id}/preview` | Validate and preview Draft forecast line update | None |
| POST | `/api/erp/forecast/lines/{forecast_line_id}/commit` | Commit Draft forecast line update, refresh version totals, and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/forecast/lines/{forecast_line_id}/void/preview` | Validate and preview forecast line void action | None |
| POST | `/api/erp/forecast/lines/{forecast_line_id}/void/commit` | Commit forecast line void action, refresh version totals, and append audit | `X-Confirm-Generation: true` plus `forecast.void.reverse` role permission |
| GET | `/api/erp/forecast/assumptions` | List committed forecast assumption records | None |
| GET | `/api/erp/forecast/assumptions/{forecast_assumption_id}` | Read one forecast assumption by ID | None |
| POST | `/api/erp/forecast/assumptions/preview` | Validate and preview forecast assumption creation | None |
| POST | `/api/erp/forecast/assumptions/commit` | Commit forecast assumption creation, refresh version totals, and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/forecast/assumptions/{forecast_assumption_id}/preview` | Validate and preview Draft forecast assumption update | None |
| POST | `/api/erp/forecast/assumptions/{forecast_assumption_id}/commit` | Commit Draft forecast assumption update, refresh version totals, and append audit | `X-Confirm-Generation: true` |
| GET | `/api/erp/reports/forecast-vs-budget-actual` | Return read-only Forecast vs Budget/Actual rows, totals, and variance indicators from Forecast Lines, Budget Lines, and Posted GL journals | `X-ERP-Role` must allow `report.read` |

Supported forecast version lifecycle states are Draft, Pending Approval, Approved, Active, Locked, Rejected, and Archived. Supported actions are `submit`, `approve`, `reject`, `activate`, `lock`, and `archive`. Only one Active forecast version is allowed for a fiscal year, scenario, forecast cycle, and currency. Locked and Archived versions are immutable.

Forecast line records use `line_status` values of Active or Voided and are editable only while their parent forecast version is Draft. Lines validate the parent version, fiscal period/year alignment, Active posting Chart of Accounts references, duplicate account/period/dimension combinations, matching currency, numeric forecast amount, driver value/rate calculation consistency, and Active assumption references. Supported line actions are currently limited to `void`.

Forecast vs Budget/Actual is read-only. It includes forecast rows and, when requested, zero-forecast budget/actual rows from active or selected budgets and Posted General Ledger journal lines. Actual signs follow financial statement semantics: Revenue, Liability, and Equity use credit minus debit; other account types use debit minus credit. The report does not mutate forecast, budget, or GL data, and does not append workflow operation audit events.

### ERP Accounts Payable Vendor Management

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/ap/vendors` | List committed operational vendor records with transaction eligibility flag | None |
| POST | `/api/erp/ap/vendors/preview` | Validate and preview vendor creation | None |
| POST | `/api/erp/ap/vendors/commit` | Commit vendor creation to `data/erp/vendors.csv` and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/ap/vendors/{vendor_id}/preview` | Validate and preview vendor attribute update | None |
| POST | `/api/erp/ap/vendors/{vendor_id}/commit` | Commit vendor attribute update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/ap/vendors/{vendor_id}/status/preview` | Validate and preview vendor status transition | None |
| POST | `/api/erp/ap/vendors/{vendor_id}/status/commit` | Commit vendor status transition and append audit | `X-Confirm-Generation: true` |

Status support is limited to Draft, Active, On Hold, Blocked, and Inactive. Only Active vendors are eligible for AP invoice and procurement transactions. Inactive-to-Active reactivation is deferred to a future explicit workflow. Banking reference changes are represented in audit request/result summaries.

### ERP Accounts Payable AP Invoices

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/ap/invoices` | List committed operational AP invoice headers with line count and payment eligibility flag | None |
| GET | `/api/erp/ap/invoices/{ap_invoice_id}` | Read one AP invoice header with lines and match details | None |
| POST | `/api/erp/ap/invoices/preview` | Validate and preview AP invoice creation | None |
| POST | `/api/erp/ap/invoices/commit` | Commit AP invoice header, lines, match snapshot, and audit event | `X-Confirm-Generation: true` |
| POST | `/api/erp/ap/invoices/{ap_invoice_id}/preview` | Validate and preview Draft AP invoice update | None |
| POST | `/api/erp/ap/invoices/{ap_invoice_id}/commit` | Commit Draft AP invoice update and replace lines/match snapshot | `X-Confirm-Generation: true` |
| POST | `/api/erp/ap/invoices/{ap_invoice_id}/{action_key}/preview` | Validate and preview submit, match, approve, reject, post, or void action | None |
| POST | `/api/erp/ap/invoices/{ap_invoice_id}/{action_key}/commit` | Commit submit, match, approve, reject, post, or void action and append audit | `X-Confirm-Generation: true` |

Supported action keys:

```text
submit
match
approve
reject
post
void
```

Status support is limited to Draft, Pending Match, Match Exception, Pending Approval, Approved, Posted, Rejected, Voided, Payment Scheduled, and Paid. Payment Scheduled and Paid are controlled by Payment Runs and are not exposed as direct AP invoice user actions. Non-PO invoices require Active posting GL distribution accounts. PO-backed invoices require an invoice-matching eligible PO, matching vendor, referenced PO lines, and quantities within receipt-backed uninvoiced quantities. Match preview and commit produce quantity and price variance details. Posting validates an Open fiscal period and records posting status/audit without creating an automated GL journal entry.

### ERP Accounts Payable Payment Runs

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/ap/payment-runs` | List committed payment run headers with line counts | None |
| GET | `/api/erp/ap/payment-runs/eligible-invoices` | List Posted unpaid AP invoices eligible for payment selection | None |
| GET | `/api/erp/ap/payment-runs/cash-management-obligations` | List Scheduled and Paid AP payment obligations for future Cash Management integration | None |
| GET | `/api/erp/ap/payment-runs/{payment_run_id}` | Read one payment run header with selected invoice lines | None |
| POST | `/api/erp/ap/payment-runs/preview` | Validate and preview payment run creation | None |
| POST | `/api/erp/ap/payment-runs/commit` | Commit payment run header and lines to operational CSVs and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/ap/payment-runs/{payment_run_id}/preview` | Validate and preview Draft payment run update | None |
| POST | `/api/erp/ap/payment-runs/{payment_run_id}/commit` | Commit Draft payment run update and replace selected lines | `X-Confirm-Generation: true` |
| POST | `/api/erp/ap/payment-runs/{payment_run_id}/{action_key}/preview` | Validate and preview submit, approve, reject, schedule, paid, cancel, or void action | None |
| POST | `/api/erp/ap/payment-runs/{payment_run_id}/{action_key}/commit` | Commit payment run action, append audit, and update AP invoice payment statuses for schedule/paid/void where safe | `X-Confirm-Generation: true` |

Supported action keys:

```text
submit
approve
reject
schedule
paid
mark-paid
mark-paid-run
cancel
void
```

Status support is limited to Draft, Pending Approval, Approved, Scheduled, Paid, Rejected, Voided, and Canceled. Payment run creation does not mark invoices paid. Schedule commits update selected AP invoice `payment_status` values to `Payment Scheduled`. Paid commits require a payment reference and update selected AP invoice `payment_status` values to `Paid`. Scheduled void commits revert invoice payment status where no later active run owns the invoice. ERP-05-02 does not create bank ledger records, bank reconciliations, payment files, remittance advice, or automated General Ledger payment journals.

### ERP Procurement Purchase Requisitions

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/procurement/requisitions` | List committed operational purchase requisition headers with line counts and PO eligibility | None |
| GET | `/api/erp/procurement/requisitions/{requisition_id}` | Read one requisition header with lines | None |
| POST | `/api/erp/procurement/requisitions/preview` | Validate and preview purchase requisition creation | None |
| POST | `/api/erp/procurement/requisitions/commit` | Commit requisition header and lines to operational CSVs and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/procurement/requisitions/{requisition_id}/preview` | Validate and preview Draft requisition update | None |
| POST | `/api/erp/procurement/requisitions/{requisition_id}/commit` | Commit Draft requisition update and replace its lines | `X-Confirm-Generation: true` |
| POST | `/api/erp/procurement/requisitions/{requisition_id}/{action_key}/preview` | Validate and preview submit, approve, reject, or cancel action | None |
| POST | `/api/erp/procurement/requisitions/{requisition_id}/{action_key}/commit` | Commit submit, approve, reject, or cancel action and append audit | `X-Confirm-Generation: true` |

Supported action keys:

```text
submit
approve
reject
cancel
```

Status support is limited to Draft, Pending Approval, Approved, Rejected, Converted to PO, and Canceled. Draft requisitions may be edited. Pending Approval requisitions may be approved or rejected. Draft and Rejected requisitions may be canceled. Approved requisitions can be converted by the Purchase Orders workflow, which updates the source requisition status to Converted to PO during the confirmed conversion commit.

### ERP Procurement Purchase Orders

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/procurement/purchase-orders` | List committed operational purchase order headers with line counts and receiving/matching eligibility | None |
| GET | `/api/erp/procurement/purchase-orders/{po_id}` | Read one purchase order header with lines | None |
| POST | `/api/erp/procurement/purchase-orders/preview` | Validate and preview direct purchase order creation | None |
| POST | `/api/erp/procurement/purchase-orders/commit` | Commit purchase order header and lines to operational CSVs and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/procurement/purchase-orders/from-requisition/preview` | Validate and preview Approved requisition conversion to Draft purchase order | None |
| POST | `/api/erp/procurement/purchase-orders/from-requisition/commit` | Commit requisition conversion, create PO header/lines, update source requisition to Converted to PO, and append PO audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/procurement/purchase-orders/{po_id}/preview` | Validate and preview Draft purchase order update | None |
| POST | `/api/erp/procurement/purchase-orders/{po_id}/commit` | Commit Draft purchase order update and replace its lines | `X-Confirm-Generation: true` |
| POST | `/api/erp/procurement/purchase-orders/{po_id}/{action_key}/preview` | Validate and preview submit, approve, reject, issue, or cancel action | None |
| POST | `/api/erp/procurement/purchase-orders/{po_id}/{action_key}/commit` | Commit submit, approve, reject, issue, or cancel action and append audit | `X-Confirm-Generation: true` |

Supported action keys:

```text
submit
approve
reject
issue
cancel
```

Status support is limited to Draft, Pending Approval, Approved, Rejected, Issued, Partially Received, Received, Closed, and Canceled. Draft POs may be edited. Pending Approval POs may be approved or rejected. Approved POs may be issued or canceled. Draft, Rejected, and Approved POs may be canceled. Issued and Partially Received POs are eligible for Receiving, and Issued, Partially Received, and Received POs are eligible for AP Invoice Matching. Partially Received, Received, Closed, and Canceled are immutable through the Purchase Orders edit workflow.

### ERP Procurement Receiving

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/procurement/receipts` | List committed operational receipt headers with line counts and received quantity totals | None |
| GET | `/api/erp/procurement/receipts/{receipt_id}` | Read one receipt header with lines | None |
| GET | `/api/erp/procurement/receipts/po/{po_id}/matching-quantities` | Return posted receipt-backed quantities by PO line for AP invoice matching | None |
| POST | `/api/erp/procurement/receipts/preview` | Validate and preview receipt creation against an Issued or Partially Received PO | None |
| POST | `/api/erp/procurement/receipts/commit` | Commit receipt header/lines, update PO line received quantities/status, and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/procurement/receipts/{receipt_id}/void/preview` | Validate and preview posted receipt reversal | None |
| POST | `/api/erp/procurement/receipts/{receipt_id}/void/commit` | Mark receipt Voided, reverse PO line received quantities/status, and append audit | `X-Confirm-Generation: true` |

Receipt status support is limited to Posted and Voided. New receipt creation is allowed only for Issued or Partially Received POs. Draft, Pending Approval, Approved, Rejected, Canceled, Closed, and Received POs are rejected for new receiving. Receipt quantity cannot exceed remaining ordered quantity. Void commits require a Posted receipt and a void reason.

### ERP Inventory Item Master

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/inventory/items` | List committed operational item records with transaction eligibility, tracked flag, and standard cost helper values | None |
| POST | `/api/erp/inventory/items/preview` | Validate and preview item creation | None |
| POST | `/api/erp/inventory/items/commit` | Commit item creation to `data/erp/items.csv` and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/items/{item_id}/preview` | Validate and preview Draft item update | None |
| POST | `/api/erp/inventory/items/{item_id}/commit` | Commit Draft item update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/items/{item_id}/status/preview` | Validate and preview item status transition | None |
| POST | `/api/erp/inventory/items/{item_id}/status/commit` | Commit item status transition and append audit | `X-Confirm-Generation: true` |

Item type support is limited to Inventory, Non-Inventory, Service, and Consumable. Item statuses are limited to Draft, Active, Blocked, Inactive, and Retired. Tracked items require a valuation method. Active tracked items require both valuation method and standard cost. Standard cost is persisted for future valuation lookup, but ERP-06-01 does not create inventory transactions, on-hand balances, or valuation postings.

### ERP Inventory Warehouses

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/inventory/warehouses` | List committed operational warehouse records with transaction eligibility | None |
| POST | `/api/erp/inventory/warehouses/preview` | Validate and preview warehouse creation | None |
| POST | `/api/erp/inventory/warehouses/commit` | Commit warehouse creation to `data/erp/warehouses.csv` and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/warehouses/{warehouse_id}/preview` | Validate and preview Draft warehouse update | None |
| POST | `/api/erp/inventory/warehouses/{warehouse_id}/commit` | Commit Draft warehouse update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/warehouses/{warehouse_id}/status/preview` | Validate and preview warehouse status transition | None |
| POST | `/api/erp/inventory/warehouses/{warehouse_id}/status/commit` | Commit warehouse status transition and append audit | `X-Confirm-Generation: true` |

Warehouse type support is limited to Main, Regional, Production, Distribution, and Virtual. Warehouse statuses are limited to Draft, Active, Blocked, Inactive, and Retired. Only Active warehouses are transaction eligible for later movement workflows.

### ERP Inventory Transactions

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/inventory/transactions` | List committed inventory transaction headers with line counts | None |
| GET | `/api/erp/inventory/transactions/{inventory_transaction_id}` | Read one inventory transaction header with lines | None |
| GET | `/api/erp/inventory/stock-balances` | Return derived stock balances by item and warehouse | None |
| GET | `/api/erp/inventory/stock-balances/{item_id_or_number}/{warehouse_id_or_code}` | Return one derived item/warehouse stock balance | None |
| POST | `/api/erp/inventory/transactions/preview` | Validate and preview inventory transaction creation | None |
| POST | `/api/erp/inventory/transactions/commit` | Commit Draft inventory transaction header/lines to operational CSVs and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/transactions/{inventory_transaction_id}/preview` | Validate and preview Draft inventory transaction update | None |
| POST | `/api/erp/inventory/transactions/{inventory_transaction_id}/commit` | Commit Draft inventory transaction update and replace lines | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/transactions/{inventory_transaction_id}/post/preview` | Validate and preview posting a Draft inventory transaction | None |
| POST | `/api/erp/inventory/transactions/{inventory_transaction_id}/post/commit` | Mark transaction Posted and append audit; Posted lines are included in derived balances | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/transactions/{inventory_transaction_id}/void/preview` | Validate and preview voiding a Posted inventory transaction | None |
| POST | `/api/erp/inventory/transactions/{inventory_transaction_id}/void/commit` | Mark transaction Voided and append audit; Voided lines are excluded from derived balances | `X-Confirm-Generation: true` |

Transaction type support is limited to Receipt, Issue, Transfer, and Adjustment. Status support is limited to Draft, Posted, and Voided. Draft transactions may be edited and posted. Posted transactions may be voided but not edited or posted again. Voided transactions are immutable. Stock balances are derived from Posted lines only; Draft and Voided transactions do not affect quantity on hand. The service exposes helper methods for current stock balance, stock availability, transaction history, and standard-cost valuation input. ERP-06-02 does not create automated General Ledger inventory journals.

### ERP Inventory Cycle Counts

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/inventory/cycle-counts` | List committed cycle count headers with line and variance counts | None |
| GET | `/api/erp/inventory/cycle-counts/{cycle_count_id}` | Read one cycle count header with lines | None |
| POST | `/api/erp/inventory/cycle-counts/preview` | Validate and preview cycle count creation | None |
| POST | `/api/erp/inventory/cycle-counts/commit` | Commit Draft cycle count header/lines to operational CSVs and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/preview` | Validate and preview Draft cycle count update | None |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/commit` | Commit Draft cycle count update and replace lines | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/start/preview` | Validate and preview moving Draft to Counting and refreshing system quantities | None |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/start/commit` | Commit start transition and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/results/preview` | Validate and preview counted quantity and variance updates | None |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/results/commit` | Commit counted quantity and variance fields while remaining in Counting | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/submit/preview` | Validate and preview submitting Counting to Pending Review | None |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/submit/commit` | Commit submit transition and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/approve/preview` | Validate and preview approving Pending Review count | None |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/approve/commit` | Commit approval and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/reject/preview` | Validate and preview rejecting Pending Review count | None |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/reject/commit` | Commit rejection reason and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/post-adjustments/preview` | Validate and preview approved variance adjustment effects | None |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/post-adjustments/commit` | Post approved variances through Inventory Transaction Adjustment where needed, mark count Posted, and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/cancel/preview` | Validate and preview canceling Draft, Counting, or Rejected count | None |
| POST | `/api/erp/inventory/cycle-counts/{cycle_count_id}/cancel/commit` | Commit cancellation and append audit | `X-Confirm-Generation: true` |

Cycle count type support is limited to Cycle, Full, Spot, and ABC. Status support is limited to Draft, Counting, Pending Review, Approved, Posted, Rejected, and Canceled. System quantities derive from posted stock balances. Variance posting creates a posted Inventory Transaction of type Adjustment when approved counts have non-zero variances. Zero-variance counts can post without creating adjustment transaction records. ERP-06-03 does not implement receiving-to-inventory integration or automated General Ledger inventory journals; ERP-06-04 reads the posted adjustment transactions for Inventory Valuation.

### ERP Fixed Assets Asset Register and Acquisition

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/fa/fixed-assets` | List committed fixed asset register records | None |
| GET | `/api/erp/fa/fixed-assets/{asset_id}` | Read one committed fixed asset register record | None |
| POST | `/api/erp/fa/fixed-assets/preview` | Validate and preview asset acquisition record creation | None |
| POST | `/api/erp/fa/fixed-assets/commit` | Commit Draft asset acquisition to `data/erp/fixed_assets.csv` and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/fa/fixed-assets/{asset_id}/preview` | Validate and preview Draft asset update | None |
| POST | `/api/erp/fa/fixed-assets/{asset_id}/commit` | Commit Draft asset update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/fa/fixed-assets/{asset_id}/capitalize/preview` | Validate and preview capitalization into Active/Capitalized status | None |
| POST | `/api/erp/fa/fixed-assets/{asset_id}/capitalize/commit` | Commit capitalization, preserve book amounts, set capitalized metadata, and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/fa/fixed-assets/{asset_id}/status/preview` | Validate and preview supported asset status change | None |
| POST | `/api/erp/fa/fixed-assets/{asset_id}/status/commit` | Commit supported asset status change and append audit | `X-Confirm-Generation: true` |

Asset type support is limited to Equipment, Vehicle, Furniture, Building, Leasehold Improvement, Software, and Other. Depreciation method support is limited to Straight Line and None. Capitalization validates Draft-only assets, placed-in-service date for depreciable assets, supplied Fixed Assets GL account codes against Active posting Chart of Accounts records, and posting date/period against an Open Fiscal Period.

### ERP Fixed Assets Depreciation Schedules and Posting

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/fa/depreciation-schedules` | List committed depreciation schedule headers | None |
| GET | `/api/erp/fa/depreciation-schedules/{depreciation_schedule_id}` | Read one schedule with lines | None |
| POST | `/api/erp/fa/depreciation-schedules/preview` | Validate and preview Straight Line schedule generation | None |
| POST | `/api/erp/fa/depreciation-schedules/commit` | Commit schedule header and line CSV records and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/preview` | Validate and preview Draft schedule update | None |
| POST | `/api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/commit` | Commit Draft schedule update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/{action_key}/preview` | Validate and preview `submit`, `approve`, `reject`, `post`, or `void` action | None |
| POST | `/api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/{action_key}/commit` | Commit supported schedule action and append audit | `X-Confirm-Generation: true` |

ERP-08-02 supports Straight Line schedule generation for Active, Capitalized, depreciable assets. Posting validates the supplied posting date against an Open Fiscal Period, requires the asset depreciation expense and accumulated depreciation account codes to reference Active posting Chart of Accounts records, updates `fixed_assets.csv` accumulated depreciation and net book value, marks schedule lines Posted, and appends a Fixed Assets Depreciation audit event. GL journal creation and posted depreciation reversal remain documented future work.

### ERP Fixed Assets Transfers

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/fa/fixed-asset-transfers` | List committed fixed asset transfer records | None |
| GET | `/api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}` | Read one committed fixed asset transfer record | None |
| POST | `/api/erp/fa/fixed-asset-transfers/preview` | Validate and preview transfer creation | None |
| POST | `/api/erp/fa/fixed-asset-transfers/commit` | Commit transfer creation to `data/erp/fixed_asset_transfers.csv` and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/preview` | Validate and preview Draft transfer update | None |
| POST | `/api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/commit` | Commit Draft transfer update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/{action_key}/preview` | Validate and preview `submit`, `approve`, `reject`, `post`, or `void` action | None |
| POST | `/api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/{action_key}/commit` | Commit supported transfer action and append audit; `post` updates asset location, department, and custodian | `X-Confirm-Generation: true` |

ERP-08-03 transfer validation requires a unique transfer number, an existing Active and Capitalized asset, a transfer date, reason code, and at least one changed location, department, or custodian. Posted and Voided transfers are immutable. Transfer posting updates the fixed asset register without creating General Ledger journals.

### ERP Fixed Assets Disposals

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/fa/fixed-asset-disposals` | List committed fixed asset disposal records | None |
| GET | `/api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}` | Read one committed fixed asset disposal record | None |
| POST | `/api/erp/fa/fixed-asset-disposals/preview` | Validate and preview disposal creation with book value and gain/loss | None |
| POST | `/api/erp/fa/fixed-asset-disposals/commit` | Commit disposal creation to `data/erp/fixed_asset_disposals.csv` and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/preview` | Validate and preview Draft disposal update | None |
| POST | `/api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/commit` | Commit Draft disposal update and append audit | `X-Confirm-Generation: true` |
| POST | `/api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/{action_key}/preview` | Validate and preview `submit`, `approve`, `reject`, `post`, or `void` action | None |
| POST | `/api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/{action_key}/commit` | Commit supported disposal action and append audit; `post` marks asset Disposed and sets active net book value to zero | `X-Confirm-Generation: true` |

ERP-08-03 disposal validation requires a unique disposal number, an existing Active and Capitalized asset, disposal date, disposal method, non-negative proceeds/costs, computed gain/loss, Open Fiscal Period eligibility for posting, and Active posting Chart of Accounts records for supplied disposal GL account codes. Approved but unposted depreciation schedules block disposal posting. Source-linked GL disposal journal creation and posted disposal reversal remain documented future work.

### ERP Administration Configuration

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/admin/config` | Return all ERP Administration configuration areas and record counts | None |
| GET | `/api/erp/admin/approval-rules` | List committed approval rule records | None |
| GET | `/api/erp/admin/payment-terms` | List committed payment term records | None |
| GET | `/api/erp/admin/tax-codes` | List committed tax code records | None |
| GET | `/api/erp/admin/numbering-sequences` | List committed numbering sequence records | None |
| GET | `/api/erp/admin/reason-codes` | List committed reason code records | None |
| GET | `/api/erp/admin/posting-rules` | List committed posting rule records | None |
| GET | `/api/erp/admin/currencies` | List committed currency records | None |
| GET | `/api/erp/admin/module-settings` | List committed module setting records | None |
| GET | `/api/erp/admin/config-resolvers/currencies` | Return Active currency configurations | None; read-only |
| GET | `/api/erp/admin/config-resolvers/payment-terms` | Return Active payment terms | None; read-only |
| GET | `/api/erp/admin/config-resolvers/payment-terms/due-date` | Return payment terms metadata and a due-date suggestion for a document date | None; read-only |
| GET | `/api/erp/admin/config-resolvers/tax-codes` | Return Active tax codes | None; read-only |
| GET | `/api/erp/admin/config-resolvers/tax-calculation` | Preview configured tax amount calculation without mutating tax or document records | None; read-only |
| GET | `/api/erp/admin/config-resolvers/reason-codes` | Return Active reason codes with optional module/workflow/type filters | None; read-only |
| GET | `/api/erp/admin/config-resolvers/reason-code-source` | Resolve configured/inactive/manual source metadata for a reason code | None; read-only |
| GET | `/api/erp/admin/config-resolvers/numbering-sequences` | Return Active numbering sequences or a selected Active sequence | None; read-only |
| GET | `/api/erp/admin/config-resolvers/next-number` | Preview the next document number without incrementing a sequence | None; read-only |
| GET | `/api/erp/admin/config-resolvers/approval-rule` | Resolve the Active approval threshold rule for module, workflow, amount, and currency | None; read-only |
| GET | `/api/erp/admin/config-resolvers/posting-rule` | Resolve the Active posting rule for module, workflow, source document type, and accounting event | None; read-only |
| GET | `/api/erp/admin/config-resolvers/module-setting` | Resolve an Active module setting by module and setting key | None; read-only |
| GET | `/api/erp/admin/rbac-matrix` | Return local ERP roles, permissions, defaults, and header names | None |
| GET | `/api/erp/admin/audit-log` | Read and filter `metadata/workflow_operations.json` without appending events | `X-ERP-Role` must allow `audit_log.read` |
| POST | `/api/erp/admin/{config_area}/preview` | Validate and preview configuration record creation | None |
| POST | `/api/erp/admin/{config_area}/commit` | Commit configuration record creation and append audit | `X-Confirm-Generation: true` plus `admin.configuration` role permission |
| POST | `/api/erp/admin/{config_area}/{record_id}/preview` | Validate and preview configuration record update | None |
| POST | `/api/erp/admin/{config_area}/{record_id}/commit` | Commit configuration record update and append audit | `X-Confirm-Generation: true` plus `admin.configuration` role permission |
| POST | `/api/erp/admin/{config_area}/{record_id}/status/preview` | Validate and preview Draft, Active, Inactive, or Retired status transition | None |
| POST | `/api/erp/admin/{config_area}/{record_id}/status/commit` | Commit configuration status transition and append audit | `X-Confirm-Generation: true` plus `admin.configuration` role permission |
| GET | `/api/erp/admin/accounting-configuration/diagnostics` | Return live Accounting Configuration diagnostics with module, workflow, source document type, severity, and status filters | None; read-only |
| GET | `/api/erp/admin/accounting-configuration/coverage` | Return module-level posting setup coverage and readiness counts | None; read-only |
| GET | `/api/erp/admin/accounting-configuration/posting-rule-resolver` | Resolve the active posting rule and account mappings for a module/workflow/source/event request | None; read-only |
| POST | `/api/erp/admin/accounting-configuration/diagnostics/preview` | Preview diagnostic evidence generation without persisting evidence | None |
| POST | `/api/erp/admin/accounting-configuration/diagnostics/commit` | Persist diagnostic evidence to `data/erp/accounting_configuration_diagnostics.csv` and append audit | `X-Confirm-Generation: true` plus `accounting.configuration.run` role permission |
| GET | `/api/erp/admin/accounting-configuration/remediation-runs` | List Accounting Configuration remediation runs with status filters | None; read-only |
| GET | `/api/erp/admin/accounting-configuration/remediation-actions` | List remediation actions by run, check code, or action status | None; read-only |
| GET | `/api/erp/admin/accounting-configuration/posting-rule-templates` | Return posting rule templates used by guided remediation | None; read-only |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/preview` | Preview generated remediation plan from current or committed diagnostics | None |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/commit` | Persist remediation run/action records and append audit | `X-Confirm-Generation: true` plus `accounting.remediation.generate` role permission |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/apply/preview` | Validate selected remediation actions and posting-rule effects | None |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/apply/commit` | Create/update safe posting rules, mark actions, update run, and append audit | `X-Confirm-Generation: true` plus `accounting.remediation.apply` role permission |
| POST | `/api/erp/admin/accounting-configuration/remediation-actions/{remediation_action_id}/skip/preview` | Preview marking an action Skipped | None |
| POST | `/api/erp/admin/accounting-configuration/remediation-actions/{remediation_action_id}/skip/commit` | Mark an action Skipped and append audit | `X-Confirm-Generation: true` plus `accounting.remediation.apply` role permission |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/cancel/preview` | Preview canceling a Draft or Ready remediation run | None |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/cancel/commit` | Mark a remediation run Canceled and append audit | `X-Confirm-Generation: true` plus `accounting.remediation.apply` role permission |

Supported `config_area` values are `approval-rules`, `payment-terms`, `tax-codes`, `numbering-sequences`, `reason-codes`, `posting-rules`, `currencies`, and `module-settings`. CSV-backed catalogs persist under `data/erp/*.csv`; module settings persist to `data/erp/module_settings.json`. Every commit appends an audit event with domain `Administration`, workflow `ERP Configuration`, and the configuration-specific record type.

ERP-10 helper surfaces expose active payment terms, active tax codes, active currencies, active reason codes, posting rules by module/workflow, approval rule selection by amount/currency, module settings, and next numbering sequence preview values. ERP-14 extends posting-rule lookup to accept optional `source_document_type` and `accounting_event` filters and validates all configured posting-rule account roles against Active posting Chart of Accounts rows. ERP-15 exposes those helpers through read-only resolver routes and uses them in selected workflows for numbering, Active configuration validation, payment terms due-date metadata, tax code lookup/calculation preview, reason-code source metadata, approval-rule metadata, module-setting evidence, and posting-rule resolver visibility. Resolver GET endpoints do not append audit events. Posting rule mapping changes remain covered by the generic `posting-rules` preview/commit/status endpoints and require `admin.configuration`.

ERP-10-02 RBAC uses `X-ERP-User` and `X-ERP-Role` headers. Missing headers default to `system.local` and `System Admin`. Unauthorized ERP requests return HTTP 403 with `status: forbidden`, `role`, `permission`, and a clear message. Audit Log query filters include `module`, `domain`, `workflow`, `action`, `record_type`, `record_id`, `actor`, `start_date`, `end_date`, `confirm_generation`, `status_before`, `status_after`, and `limit`.

### ERP Analytics Readiness

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/erp/analytics/event-taxonomy` | Return analytics subject areas and workflow event/record taxonomy from `data/erp/analytics_event_taxonomy.json` | `X-ERP-Role` must allow `report.read` |
| GET | `/api/erp/analytics/workflow-events` | Return normalized workflow events from `metadata/workflow_operations.json` with practical filters | `X-ERP-Role` must allow `report.read` |
| GET | `/api/erp/analytics/workflow-summary` | Return event counts by module, domain, workflow, action, actor, role, and day | `X-ERP-Role` must allow `report.read` |
| GET | `/api/erp/analytics/data-quality` | Return read-only checks over committed ERP CSV/JSON records and audit linkage | `X-ERP-Role` must allow `report.read` |
| GET | `/api/erp/analytics/record-lineage` | Return one record's source workflow, source operation, creating event, related events, parent/child hints, and warnings | `X-ERP-Role` must allow `report.read` |
| GET | `/api/erp/analytics/module-coverage` | Return subject-area coverage, readiness score, event count, record count, and data-quality issue counts | `X-ERP-Role` must allow `report.read` |

Analytics filters include `module`, `domain`, `workflow`, `action`, `record_type`, `record_id`, `actor`, `role`, `start_date`, `end_date`, `status_before`, `status_after`, `source_workflow`, and `source_operation_id` where practical. Analytics endpoints do not append audit events and do not mutate operational files.

## ERP-02-01 Frontend Route Inventory

Client-side shell routes added or updated in `app/frontend/src/App.jsx`:

| Route | Page |
| --- | --- |
| `/erp-dashboard` | ERP Dashboard |
| `/finance/general-ledger` | General Ledger |
| `/finance/cash-management` | Cash Management |
| `/finance/subledger-posting` | Subledger Posting Workbench |
| `/finance/accounts-payable` | Accounts Payable |
| `/finance/accounts-receivable` | Accounts Receivable |
| `/finance/fixed-assets` | Fixed Assets |
| `/planning/budget-management` | Budget Management |
| `/procurement` | Procurement |
| `/inventory` | Inventory |
| `/reporting` | Financial Reporting |
| `/administration` | ERP Administration |
| `/administration/audit-log` | Audit Log |
| `/dashboard` | Simulator Dashboard |
| `/simulator/inventory` | Simulator Inventory sample view |
| `/simulator/procurement` | Simulator Procurement sample view |
| `/finance` | Simulator Finance sample view |

The backend SPA fallback serves these client-side routes when the built frontend is available.

The `/finance/general-ledger` route now renders the Chart of Accounts, Fiscal Periods, and Journal Entries workflows instead of a placeholder. The `/finance/subledger-posting` route renders the Subledger Posting Workbench with eligible documents, setup readiness, diagnostic check code references, posting runs, exceptions, GL links, preview, post, and cancel flows. The `/finance/cash-management` route renders Bank Accounts, Cash Ledger, and Cash Position sections. The `/finance/accounts-payable` route now renders Vendor Management, AP Invoices, and Payment Runs instead of a placeholder. The `/finance/accounts-receivable` route now renders Customer Management, AR Invoices, and Cash Receipts instead of a placeholder. The `/procurement` route now renders Purchase Requisitions, Purchase Orders, and Receiving instead of a placeholder. The `/inventory` route now renders Item Master, Warehouses, Inventory Transactions, Stock Balances, and Cycle Counts instead of a placeholder. The `/finance/fixed-assets` route now renders the Fixed Assets Asset Register, Acquisition, Depreciation Schedule, Depreciation Posting, Asset Transfer, and Asset Disposal workflows instead of a placeholder. The `/planning/budget-management` route renders Budget Versions, Budget Lines, and Budget vs Actual surfaces. The `/planning/forecast-management` route renders Forecast Versions, Forecast Lines, Forecast Assumptions, and Forecast vs Budget/Actual surfaces. The `/reporting` route now renders Financial Close Dashboard, Income Statement, Balance Sheet, Cash Flow Statement, Cash Position, Trial Balance, GL Detail, Journal Register, Inventory Valuation, AP Aging, Vendor Balances, AR Aging, Customer Balance, Fixed Asset Register, Depreciation Forecast, and Disposal Register reports. The `/administration` route now renders ERP Administration configuration sections, local role header controls, a read-only role matrix, Analytics Readiness, and Accounting Configuration Diagnostics. The `/administration/audit-log` route now renders a filterable audit operation table over `metadata/workflow_operations.json`.

## Existing Confirmation Behavior

The helper `_require_confirmation` returns HTTP 409 when the body-level confirmation flag is missing.

Current response shape:

```json
{
  "detail": {
    "status": "confirmation_required",
    "action": "seed_generation",
    "message": "Seed generation replaces the active generated CSV source files. Resubmit with confirm=true."
  }
}
```

Roadmap gap for existing simulator endpoints:

- No existing simulator endpoint currently checks `X-Confirm-Generation: true`.
- No existing simulator endpoint currently pairs a preview hash with a commit.
- Confirmation is action-level, not workflow-operation-level.

ERP Chart of Accounts, Fiscal Periods, Journal Entries, Subledger Posting, Cash Management Bank Accounts, Cash Ledger, Bank Statements, Bank Reconciliation, AP Vendor Management, AP Invoices, Payment Runs, AR Customer Management, AR Invoices, Cash Receipts, Procurement Purchase Requisitions, Procurement Purchase Orders, Procurement Receiving, Inventory Item Master, Inventory Warehouses, Inventory Transactions, Cycle Counts, Fixed Assets Asset Register, Fixed Assets Depreciation, Fixed Asset Transfer, Fixed Asset Disposal, Budget Management, Financial Close, ERP Administration configuration, and Accounting Configuration Diagnostics commit endpoints check `X-Confirm-Generation: true` and reject missing headers with HTTP 409 `confirmation_required`. ERP-10-02 and later scoped RBAC checks run before commit/action handlers; unauthorized roles receive HTTP 403 before workflow mutation.

## ERP-01-01 Workflow Utility Surface

Implemented in `app/backend/erp_workflow.py`:

| Utility | Purpose |
| --- | --- |
| `WorkflowContext` | Standard workflow identity fields used by preview, commit, and audit helpers |
| `build_preview_response` | Builds a standard non-mutating preview payload with validation, impact summary, and preview hash |
| `build_commit_response` | Builds a standard commit response with operation metadata and result summary |
| `validation_error` | Creates the standard field/code/message/severity validation error shape |
| `build_validation_result` | Wraps validation errors in a standard result object |
| `enforce_confirm_generation_header` | Rejects commits unless `X-Confirm-Generation: true` is supplied |
| `require_confirm_generation_header` | FastAPI dependency wrapper for future commit endpoints |
| `generate_operation_id` | Generates unique workflow operation IDs |
| `normalize_timestamp` | Normalizes workflow timestamps to UTC `Z` strings |
| `set_audit_authorization_context` / `reset_audit_authorization_context` | Makes RBAC metadata available to audit event creation during guarded requests |
| `create_audit_event` | Creates audit events with the required ERP audit fields plus RBAC metadata when available |
| `append_audit_event` | Appends audit events to `metadata/workflow_operations.json` |
| `commit_workflow_operation` | Shared commit helper that enforces confirmation, creates audit, appends audit, and returns commit response |
| `read_erp_json` / `write_erp_json` | JSON-safe ERP persistence helpers with atomic replace writes |
| `read_erp_csv` / `write_erp_csv` / `append_erp_csv_record` | CSV-safe ERP persistence helpers with atomic replace writes |

## Remaining ERP API Surface

Implemented namespace:

```text
/api/erp/*
```

Future endpoints to add after GL-01, GL-02, GL-03, ERP-03-04 Trial Balance, GL Detail, Journal Register, Income Statement, Balance Sheet, Cash Flow Statement, Subledger Posting, Budget Management, Budget vs Actual, AP Vendor Management, AP Invoices, Payment Runs, AR Customer Management, AR Invoices, Cash Receipts, AR Aging, Customer Balances, Purchase Requisitions, Purchase Orders, Receiving, Item Master, Warehouses, Inventory Transactions, Cycle Counts, Inventory Valuation, Fixed Assets Asset Register, Fixed Assets Depreciation, Fixed Asset Transfers, Fixed Asset Disposals, Fixed Asset reports, Financial Close, ERP Administration configuration, RBAC, and Audit Log browsing:

| Method | Route | Purpose |
| --- | --- | --- |
| POST | `/api/erp/inventory/receiving-integration/preview` | Validate and preview future receiving-to-inventory integration |
| POST | `/api/erp/fa/depreciation-reversals/preview` | Validate and preview future posted depreciation reversal workflow |

Remaining common backend primitives before broader domain expansion:

- Identity-provider actor/auth integration beyond local `X-ERP-User` and `X-ERP-Role` headers.
- Additional workflow consumption of ERP Administration helper surfaces where domain-specific requirements call for it beyond the ERP-15 Phase 1 integrations.

## API and Foundation Test Coverage

Implemented tests in `tests/test_erp_workflow_foundation.py`:

- Preview builds a response and does not mutate data.
- Commit without `X-Confirm-Generation: true` returns HTTP 409.
- Commit with valid header succeeds.
- Commit appends one audit event.
- Validation errors use the standard shape.
- Operation IDs are unique across repeated commits.
- JSON and CSV persistence helpers write safely.

Implemented tests in `tests/test_erp_admin_config.py`:

- Admin configuration list endpoints return empty results without creating files.
- Configuration preview does not mutate CSV, JSON, or audit files.
- Commit requires `X-Confirm-Generation: true`.
- Commit writes the appropriate CSV or JSON file and appends an Administration audit event.
- Duplicate configuration codes are rejected.
- Currency codes normalize to uppercase and invalid currency codes are rejected.
- Negative or nonnumeric thresholds, tax rates, discounts, and numbering values are rejected.
- Posting rules validate supplied accounts against Active posting Chart of Accounts records.
- Active-only helper surfaces exclude Retired records.
- Module settings can be created and updated safely.

Implemented tests in `tests/test_erp_rbac_audit.py`:

- Missing role/user headers default to System Admin local behavior.
- ERP Admin can commit ERP Administration configuration and audit events record role metadata.
- Non-admin roles are denied ERP Administration commits with clear HTTP 403 details.
- Auditor can read reports and Audit Log but cannot commit mutating workflows.
- Controller can reach Financial Close while unauthorized roles are denied final close.
- AP, AR, Procurement, Inventory, and Fixed Asset roles are constrained to their own commit scopes.
- GL journal approval requires Controller or System Admin; Accountant can submit but not approve.
- Audit Log filters are read-only, do not append events, and handle older audit records without RBAC metadata.
- RBAC matrix helper and endpoint expose baseline roles, headers, and defaults.

Implemented tests in `tests/test_erp_chart_of_accounts.py`:

- Account create preview does not mutate data.
- Account create commit requires `X-Confirm-Generation: true`.
- Account create commit writes the CSV record.
- Account create commit appends an audit event.
- Duplicate account code is rejected.
- Invalid parent account code is rejected.
- Status change preview does not mutate data.
- Status change commit updates status and audit event.
- Invalid status transition is rejected.

Implemented tests in `tests/test_erp_fiscal_periods.py`:

- Fiscal period create preview does not mutate data.
- Fiscal period create commit requires `X-Confirm-Generation: true`.
- Fiscal period create commit writes the CSV record.
- Fiscal period create commit appends an audit event.
- Duplicate fiscal year and period number is rejected.
- Overlapping fiscal period date ranges are rejected.
- Invalid date range is rejected.
- Status change preview does not mutate data.
- Status change commit updates status and audit event.
- Invalid status transition is rejected.
- Closed period edit is rejected unless reopened.
- Posting-date helper returns correct eligibility.

Implemented tests in `tests/test_erp_journal_entries.py`:

- Journal create preview does not mutate data.
- Journal create commit requires `X-Confirm-Generation: true`.
- Journal create commit writes header and line CSV records.
- Journal create commit appends an audit event.
- Unbalanced journal is rejected.
- Duplicate journal number is rejected.
- Invalid account code is rejected.
- Blocked account is rejected.
- Non-posting account is rejected.
- Closed fiscal period blocks posting.
- Submit preview does not mutate data.
- Submit, approve, reject, and post commits update status and append audit events.
- Posted journal edit is rejected.
- Invalid status transition is rejected.

Implemented tests in `tests/test_erp_trial_balance.py`:

- Trial Balance endpoint returns 200 with empty data.
- Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded.
- Posted journals are included.
- Debit totals and credit totals calculate correctly.
- Net debit and net credit calculate correctly.
- Report-level total debits and total credits calculate correctly.
- Balanced posted journal data returns `is_balanced=true`.
- Account code filter works.
- Period and date filters work.
- Report GET does not mutate CSV files.
- Report GET does not append workflow audit events.

Implemented tests in `tests/test_erp_inventory_valuation.py`:

- Inventory Valuation endpoint returns 200 with empty data.
- Draft and Voided inventory transactions are excluded.
- Posted inventory transactions are included.
- Receipt, Issue, Transfer, and Adjustment quantities calculate by item and warehouse.
- Cycle Count adjustment transactions are reflected in valuation.
- Inventory value and report total value calculate from Item Master Standard Cost.
- Item number, warehouse code, category, as-of date, and include-zero-quantity filters work.
- Missing Standard Cost is surfaced without crashing.
- Report GET does not mutate CSV files.
- Report GET does not append workflow audit events.

Implemented tests in `tests/test_erp_vendors.py`:

- Vendor create preview does not mutate data.
- Vendor create commit requires `X-Confirm-Generation: true`.
- Vendor create commit writes the CSV record.
- Vendor create commit appends an audit event.
- Duplicate vendor number is rejected.
- Missing vendor name is rejected.
- Invalid contact email is rejected.
- Default currency is normalized or invalid rejected.
- Status change preview does not mutate data.
- Status change commit updates status and audit event.
- Invalid status transition is rejected.
- Vendor eligibility helper returns true only for Active vendors.
- Banking reference changes are represented in audit summaries.

Implemented tests in `tests/test_erp_customers.py`:

- Customer create preview does not mutate data.
- Customer create commit requires `X-Confirm-Generation: true`.
- Customer create commit writes the CSV record.
- Customer create commit appends an audit event with Accounts Receivable Customer Management fields.
- Duplicate customer number is rejected.
- Missing customer name is rejected.
- Invalid contact email is rejected.
- Invalid credit limit is rejected.
- Default currency is normalized or invalid rejected.
- Status change preview does not mutate data.
- Status change commit updates status and audit event.
- Invalid status transition is rejected.
- Customer invoice eligibility helper returns true only for Active customers.
- Credit hold helper identifies Credit Hold customers.
- Customer balance scaffold returns zero open balance until AR documents exist.

Implemented tests in `tests/test_erp_ar_invoices.py`:

- AR invoice create preview does not mutate data.
- AR invoice create commit requires `X-Confirm-Generation: true`.
- AR invoice create commit writes header, line, and distribution CSV records.
- AR invoice create commit appends an audit event.
- Duplicate invoice number is rejected.
- Missing customer ID is rejected.
- Draft, Blocked, Inactive, and Credit Hold customers are rejected for invoice creation.
- Credit Hold customer posting requires override behavior and reason.
- Invalid due date, currency, non-positive quantity, line amount mismatch, and negative amounts are rejected.
- Invalid and non-posting revenue accounts are rejected when supplied.
- Posting requires an Open fiscal period.
- Submit preview does not mutate data.
- Submit, approve, reject, post, and void commits update status and append audit events.
- Posted invoices cannot be edited.
- Invalid status transitions are rejected.
- Open invoice balance, customer open balance, cash receipt eligibility, and AR aging input helpers return expected values.

Implemented tests in `tests/test_erp_cash_receipts.py`:

- Eligible invoice endpoint lists Posted open AR invoices and excludes Draft invoices.
- Cash receipt create preview does not mutate receipt/application files or AR invoices.
- Cash receipt create commit requires `X-Confirm-Generation: true`.
- Cash receipt create commit writes Draft header/application records without updating invoices and appends audit.
- Duplicate receipt numbers, missing customer ID, inactive customers, nonpositive receipt amount, customer mismatch, non-Posted invoices, over-application, and closed-period posting are rejected.
- Post preview does not mutate receipt/application files or AR invoices.
- Post commit updates cash receipt status, invoice open amount, invoice payment status, application snapshot fields, and audit event.
- Full application marks invoices Paid; partial application marks invoices Partially Paid.
- Unapplied cash is allowed and reported through helper surfaces.
- Posted receipts are immutable except void.
- Void commit restores invoice open amount/payment status and appends audit.
- Invalid status transitions are rejected.

Implemented tests in `tests/test_erp_ar_reports.py`:

- AR Aging and Customer Balance endpoints return clean empty reports.
- Draft, Pending Approval, Approved, Rejected, and Voided AR invoices are excluded.
- Posted unpaid invoices are included; Paid zero-open invoices are excluded by default and included when requested.
- Partial and full cash receipt effects are reflected through invoice `open_amount` and `payment_status`.
- Voided cash receipts do not reduce AR report balances.
- Days past due, aging buckets, bucket totals, customer balance aggregation, unapplied cash, net balance, filters, multi-currency grouped totals, CSV immutability, and no-audit behavior are covered.

Implemented tests in `tests/test_erp_purchase_requisitions.py`:

- Requisition create preview does not mutate data.
- Requisition create commit requires `X-Confirm-Generation: true`.
- Requisition create commit writes header and line CSV records.
- Requisition create commit appends an audit event.
- Duplicate requisition number is rejected.
- Missing requester is rejected.
- Invalid needed-by date is rejected.
- Missing business justification is rejected.
- Line quantity less than or equal to zero is rejected.
- Line amount and total amount calculate correctly.
- Invalid preferred vendor is rejected.
- Inactive, On Hold, or Blocked vendor is rejected when supplied.
- Invalid GL account code is rejected when supplied.
- Non-posting account is rejected when supplied.
- Submit preview does not mutate data.
- Submit, approve, reject, and cancel commits update status and append audit events.
- Reject and cancel commits persist reason fields.
- Invalid status transition is rejected.
- PO-conversion eligibility helper returns true only for Approved requisitions.

Implemented tests in `tests/test_erp_purchase_orders.py`:

- Purchase Order create preview does not mutate data.
- Purchase Order create commit requires `X-Confirm-Generation: true`.
- Purchase Order create commit writes header and line CSV records.
- Purchase Order create commit appends an audit event.
- Duplicate PO number is rejected.
- Inactive, On Hold, or Blocked vendor is rejected.
- Invalid expected delivery date is rejected.
- Line quantity less than or equal to zero is rejected.
- Line amount, subtotal, tax, shipping, and total amount calculate correctly.
- Invalid GL account code is rejected when supplied.
- Non-posting account is rejected when supplied.
- Approved requisition can convert to PO.
- Non-Approved requisition cannot convert to PO.
- Conversion preview does not mutate PO or requisition CSV files.
- Conversion commit creates PO records and updates requisition status to Converted to PO.
- Submit, approve, reject, issue, and cancel commits update status and append audit events.
- Invalid status transition is rejected.
- Receiving and invoice matching eligibility helpers expose receiving and AP invoice matching workflow gates.

Implemented tests in `tests/test_erp_ap_invoices.py`:

- AP invoice create preview does not mutate data.
- AP invoice create commit requires `X-Confirm-Generation: true`.
- AP invoice create commit writes header and line CSV records.
- AP invoice create commit appends an audit event.
- Duplicate invoice number is rejected.
- Duplicate vendor invoice number per vendor is rejected.
- Inactive, On Hold, or Blocked vendors are rejected.
- Invalid due date, currency, and non-positive quantity are rejected.
- Invalid and non-posting GL accounts are rejected when supplied.
- Non-PO invoice can submit without matching.
- PO-backed invoices require eligible POs and matching vendors.
- Missing PO IDs are returned as validation errors.
- PO-backed quantities above received quantity are rejected.
- PO-backed matching preview does not mutate invoice, line, match, PO, receipt, or audit data.
- Successful PO/receipt match updates match status to Matched.
- Failed price-variance match previews and commits Match Exception.
- Submit, approve, reject, and post commits update status and audit events.
- Posted invoices cannot be edited.
- Payment eligibility helper returns true only for Posted, unpaid, unheld invoices.

Implemented tests in `tests/test_erp_payment_runs.py`:

- Eligible invoices endpoint returns only Posted unpaid AP invoices with Active vendors.
- Payment run create preview does not mutate payment run, AP invoice, or audit data.
- Payment run create commit requires `X-Confirm-Generation: true`.
- Payment run create commit writes header and line CSV records.
- Payment run create commit appends an audit event.
- Duplicate payment run number and empty invoice selection are rejected.
- Draft, Pending Approval, Rejected, Voided, and already Paid AP invoices are rejected.
- Invoices already included in a Scheduled or Paid run are rejected.
- Inactive, On Hold, or Blocked vendor invoices are rejected.
- Invalid currency, non-positive payment amount, and payment amount above open invoice amount are rejected.
- Discount and net payment amount calculate correctly into total payment amount.
- Submit, approve, and reject commits update status and audit events.
- Schedule commit updates payment run status and AP invoice `payment_status` to `Payment Scheduled`.
- Paid commit requires a payment reference and updates AP invoice `payment_status` to `Paid`.
- Paid payment runs are immutable.
- Invalid status transitions are rejected.
- Future Cash Management helper returns expected Scheduled and Paid obligations.

Implemented tests in `tests/test_erp_inventory.py`:

- Item create preview does not mutate data.
- Item create commit requires `X-Confirm-Generation: true`.
- Item create commit writes the CSV record and appends an audit event.
- Duplicate item number is rejected.
- Missing item name, negative standard cost, invalid GL account, and non-posting GL account are rejected.
- Item status change preview does not mutate data.
- Item status change commit updates status and audit event.
- Invalid item status transition is rejected.
- Item helper surfaces return expected Active eligibility, tracked-item, and standard-cost behavior.
- Warehouse create preview does not mutate data.
- Warehouse create commit requires `X-Confirm-Generation: true`.
- Warehouse create commit writes the CSV record and appends an audit event.
- Duplicate warehouse code, missing warehouse name, and invalid allow-negative-stock values are rejected.
- Warehouse status change preview does not mutate data.
- Warehouse status change commit updates status and audit event.
- Invalid warehouse status transition is rejected.
- Warehouse eligibility helper returns true only for Active warehouses.

Implemented tests in `tests/test_erp_inventory_transactions.py`:

- Inventory transaction create preview does not mutate data.
- Inventory transaction create commit requires `X-Confirm-Generation: true`.
- Inventory transaction create commit writes header and line CSV records and appends an audit event.
- Duplicate transaction number is rejected.
- Invalid, Blocked, Inactive, Retired, and non-inventory-tracked items are rejected.
- Invalid, Blocked, Inactive, and Retired warehouses are rejected.
- Quantity less than or equal to zero is rejected.
- Total cost calculates from quantity and standard/default unit cost.
- Receipt, Issue, Transfer, and Adjustment type-specific warehouse/reason rules are enforced.
- Issue, Transfer, and Decrease Adjustment reject insufficient stock when negative stock is blocked.
- Posted Receipt increases stock balance.
- Posted Issue decreases stock balance.
- Posted Transfer moves stock between warehouses.
- Draft and Voided transactions do not affect stock balance.
- Posted transactions are immutable except for voiding.
- Invalid post/void transitions are rejected.
- Empty stock balance endpoint returns HTTP 200 with an empty list.
- Inventory valuation input helper returns expected standard-cost value.

Implemented tests in `tests/test_erp_cycle_counts.py`:

- Cycle count create preview does not mutate data.
- Cycle count create commit requires `X-Confirm-Generation: true`.
- Cycle count create commit writes header and line CSV records and appends an audit event.
- Duplicate count number is rejected.
- Invalid, Blocked, Inactive, and Retired warehouses are rejected.
- Invalid, Blocked, Inactive, Retired, and non-inventory-tracked items are rejected.
- Duplicate item lines are rejected.
- System quantity is derived from posted stock balances.
- Counted quantity cannot be negative.
- Variance quantity and variance value calculate correctly.
- Variance reason is required for non-zero variance.
- Start and results commits update status, variance fields, and audit events.
- Results preview does not mutate cycle count data.
- Submit rejects incomplete counted quantities.
- Submit, approve, and reject commits update status and audit events.
- Reject commit persists rejection reason.
- Post adjustments commit creates a posted Inventory Adjustment transaction when variance exists.
- Post adjustments commit updates stock balances through posted adjustment behavior.
- Zero-variance posting is handled without adjustment transaction creation.
- Posted cycle counts are immutable.
- Invalid status transitions are rejected.
- Cycle count variance history helper returns expected results.

Implemented tests in `tests/test_erp_receiving.py`:

- Receipt create preview does not mutate receipt or PO data.
- Receipt create commit requires `X-Confirm-Generation: true`.
- Receipt create commit writes receipt header and line CSV records.
- Receipt create commit appends an audit event.
- Duplicate receipt number is rejected.
- Missing receiver is rejected.
- Invalid PO ID is rejected.
- Draft, Pending Approval, Approved, Rejected, Canceled, Closed, and Received POs are rejected for receiving.
- Issued PO is eligible for receiving.
- Quantity received less than or equal to zero is rejected.
- Receiving more than remaining quantity is rejected.
- Partial receipt updates PO status to Partially Received.
- Full receipt updates PO status to Received.
- PO line `quantity_received` is updated correctly.
- Receipt-backed matching helper returns expected received quantities.
- Void preview does not mutate data.
- Void commit reverses PO received quantity, updates status, and appends audit.

Implemented tests in `tests/test_erp_fixed_assets.py`:

- Fixed asset create preview does not mutate asset, account, or audit data.
- Fixed asset create commit requires `X-Confirm-Generation: true`.
- Fixed asset create commit writes the CSV record and appends an audit event.
- Duplicate asset number, missing required fields, bad amounts, salvage above cost, missing useful life, invalid GL accounts, and non-posting GL accounts are rejected.
- Capitalization preview does not mutate the asset register.
- Capitalization commit sets Active/Capitalized state, preserves book amounts, derives depreciation start date, and appends an audit event.
- Capitalization requires placed-in-service date for depreciable assets and an Open fiscal period matching the posting date.
- Active, Retired, and Disposed assets are protected from Draft edit workflow.
- Status change preview does not mutate data.
- Status change commit updates status and audit event.
- Invalid status transitions and future disposal workflow attempts are rejected.
- Depreciation eligibility, Active lookup, book value, and reporting helper surfaces return expected values.

Implemented tests in `tests/test_erp_depreciation.py`:

- Depreciation schedule generation preview does not mutate data.
- Schedule generation commit requires `X-Confirm-Generation: true`.
- Schedule generation commit writes header and line CSV records and appends audit.
- Duplicate schedule numbers, invalid assets, Draft/non-capitalized assets, non-depreciable assets, invalid useful life, invalid salvage, and start dates before placed-in-service are rejected.
- Straight Line monthly depreciation and final rounding adjustment are covered.
- Submit preview is non-mutating; submit, approve, reject, and post commits update statuses and audit events.
- Posting requires an Open Fiscal Period, marks schedule lines Posted, updates fixed asset accumulated depreciation and net book value, and leaves posted schedules immutable.
- Forecast, posted depreciation by asset, net book value, and fixed asset close readiness helpers return expected values.

Implemented tests in `tests/test_erp_fixed_asset_lifecycle.py`:

- Transfer and disposal create previews do not mutate lifecycle or fixed asset data.
- Transfer and disposal create commits require `X-Confirm-Generation: true`.
- Transfer and disposal create commits write CSV records and append audit events.
- Duplicate lifecycle numbers, invalid assets, Draft assets, Retired assets, and Disposed assets are rejected.
- Transfers require at least one changed location, department, or custodian.
- Transfer submit, approve, reject, and post commits update status and audit events.
- Transfer posting updates fixed asset location, department, and custodian.
- Posted transfers are immutable.
- Disposal proceeds and costs must be non-negative, and GL account codes must reference Active posting accounts when supplied.
- Disposal gain/loss calculates from proceeds, costs, and current net book value.
- Disposal posting requires an Open Fiscal Period and blocks Approved unposted depreciation schedules.
- Disposal submit, approve, reject, and post commits update status and audit events.
- Disposal posting marks the asset Disposed, preserves disposal book value details, and sets active net book value to zero.
- Posted disposals are immutable, invalid transitions are rejected, and lifecycle helper surfaces return expected history, disposed register, and close readiness outputs.

Implemented tests in `tests/test_erp_fixed_asset_reports.py`:

- Fixed Asset Register, Depreciation Forecast, and Disposal Register endpoints return HTTP 200 with clean empty report payloads.
- Empty report GET calls do not create Fixed Assets, depreciation, transfer, or disposal CSV files.
- Asset Register includes Active Capitalized assets, excludes Disposed assets by default, includes Disposed assets when requested, reflects posted depreciation, reflects latest transfer dimensions/date, and calculates totals.
- Asset Register filters by asset number, category, department, and location.
- Depreciation Forecast excludes non-depreciable, Disposed, and Retired assets by default.
- Depreciation Forecast calculates remaining depreciable amount, forecast depreciation amounts, projected accumulated depreciation, projected net book value, and filters.
- Report GET calls do not mutate Fixed Assets/depreciation CSV data or append workflow audit events.
- Disposal Register includes Posted and non-posted disposal records, filters status and approval status, calculates gain/loss totals, and supports disposal method, category, location, and date-range filters.

Implemented tests in `tests/test_erp_financial_statements.py`:

- Income Statement and Balance Sheet endpoints return HTTP 200 with clean empty report payloads.
- Income Statement includes Posted revenue and expense journal lines, excludes Draft/Pending Approval/Approved/Rejected/Voided journals by default, and calculates revenue, expense, and net income totals.
- Income Statement fiscal period, date, and YTD behavior is covered.
- Balance Sheet includes Posted asset, liability, and equity journal lines, excludes unposted and Voided journals by default, calculates totals, and surfaces the accounting equation/balanced indicator.
- Cash Flow Statement endpoint returns HTTP 200 with empty data, handles missing cash mapping cleanly, uses Posted journals by default, excludes Draft/Pending Approval/Approved/Rejected/Voided journals, calculates cash debit/credit signs, beginning cash, ending cash, net change, and reconciliation, classifies operating/investing/financing/unclassified activity, handles internal cash transfers without inflating cash flow, supports fiscal/date/cash account/dimension filters, and surfaces closed-period basis metadata.
- Account type, department, and project filters are covered.
- Closed-period report basis metadata is surfaced when a selected period is Closed.
- Report GET calls do not mutate CSV data or append workflow audit events.

Implemented tests in `tests/test_erp_subledger_posting.py`:

- Eligible source document discovery returns clean empty responses and includes Posted AP Invoices, Paid AP Payment Runs, Posted AR Invoices, Posted Cash Receipts, Posted Cash Ledger Entries, Posted Fixed Asset Depreciation Schedules, Posted Inventory Transactions, and Posted Fixed Asset Disposals.
- Already linked source documents are excluded by default.
- Posting run create preview and post preview do not mutate posting, link, journal, or audit files.
- Create and post commits require `X-Confirm-Generation: true`.
- Create commit writes run, line, exception, and audit records.
- Duplicate posting run numbers, missing posting rules, invalid GL accounts, duplicate source posting, and closed posting periods are rejected or surfaced as posting exceptions.
- Post commit creates balanced Posted GL journal entries, writes Subledger GL Links, updates run and line statuses, and appends audit events.
- GL Detail, Trial Balance, and Financial Statements include source-linked Posted journals.
- No GL Impact Inventory Transfers write Skipped Subledger GL Links without journal rows.
- Financial Close readiness surfaces unposted eligible subledger documents and hard Subledger Posting exceptions.
- Auditor can read Subledger Posting status but cannot commit posting runs; Controller can post runs.
- Analytics taxonomy includes General Ledger Subledger Posting.

Still needed for future domain routes:

- Receiving-to-inventory integration.
- Warehouse-specific inventory clearing and advanced costing.
- Posted depreciation reversal and fixed asset lifecycle reversal.
