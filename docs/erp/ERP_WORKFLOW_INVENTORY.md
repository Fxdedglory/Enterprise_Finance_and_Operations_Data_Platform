# ERP Workflow Inventory

Date: 2026-06-13

## Current Workflow Surface

The repository supports simulator operations, General Ledger transactional workflows, General Ledger reporting, Financial Close, Financial Statement reporting, Accounts Payable Vendor Management, Accounts Payable Invoices, Accounts Payable Payment Runs, Accounts Payable Aging and Vendor Balance reporting, Accounts Receivable Customer Management, Accounts Receivable Invoices, Accounts Receivable Cash Receipts, Accounts Receivable Aging and Customer Balance reporting, Procurement Purchase Requisitions, Procurement Purchase Orders, Procurement Receiving, Inventory Item Master, Inventory Warehouses, Inventory Transactions, Inventory Cycle Counts, Inventory Valuation reporting, Fixed Assets Asset Register and Acquisition, Fixed Assets Depreciation Schedules and Posting, Fixed Assets Transfer and Disposal workflows, Fixed Assets reporting, ERP Administration configuration, Enterprise Configuration Resolver reads, Accounting Configuration Diagnostics, RBAC enforcement, Audit Log browsing, and Analytics Readiness views. Chart of Accounts, Fiscal Periods, Journal Entries, Financial Close readiness/Soft Close/Final Close, ERP Administration configuration, Accounting Configuration diagnostic evidence, AP Vendor Management, AP Invoices, Payment Runs, Customer Management, AR Invoices, Cash Receipts, Purchase Requisitions, Purchase Orders, Receiving, Item Master, Warehouses, Inventory Transactions, Cycle Counts, Fixed Assets, Depreciation Schedules, Asset Transfers, and Asset Disposals use modal preview, confirmed commit, CSV/JSON persistence, and workflow audit append. Trial Balance, GL Detail, Journal Register, Income Statement, Balance Sheet, Cash Flow Statement, Inventory Valuation, AP Aging, Vendor Balances, AR Aging, Customer Balances, Fixed Asset Register, Depreciation Forecast, Disposal Register, Audit Log, Enterprise Configuration Resolver endpoints, Accounting Configuration diagnostics/coverage/resolver reads, and Analytics Readiness are read-only views.

| Workflow | UI Entry | API | Mutates | Confirmation | Current Audit/Log |
| --- | --- | --- | --- | --- | --- |
| Seed generation | Dashboard action button | `POST /api/generation/seed` | Replaces active generated CSV source files and may load database mode | Request body `confirm=true` | Generation run CSV, generator status JSON, JSONL cycle log |
| Incremental generation | Dashboard action button | `POST /api/generation/incremental` | Writes incremental activity batch/source updates | Request body `confirm=true` | Generation run CSV, generator status JSON, JSONL cycle log |
| Validation run | Dashboard action button | `POST /api/generation/validation` | Writes latest validation result | None | Latest validation JSON, JSONL cycle log |
| Export batch | Dashboard/Exports action button | `POST /api/exports/batches` | Writes export files under configured export root | Request body `confirm=true` | Export manifests under export folders |
| Continuous start | Dashboard action button | `POST /api/generation/continuous/start` | Does not start a background process | Guarded response only | None beyond API response |
| Continuous stop | Dashboard action button | `POST /api/generation/continuous/stop` | Requests stop through simulator control file | None | Generator status/control files |
| ADLS smoke upload | API only in current UI inventory | `POST /api/operations/adls-smoke-upload` | Uploads tiny smoke batch when configured | Confirmation phrase | API response only |
| Chart of Accounts list | General Ledger page | `GET /api/erp/gl/chart-of-accounts` | No | None | Reads `data/erp/chart_of_accounts.csv` |
| Chart of Accounts preview | General Ledger modal | `POST /api/erp/gl/chart-of-accounts/preview`, `POST /api/erp/gl/chart-of-accounts/{account_id}/preview`, `POST /api/erp/gl/chart-of-accounts/{account_id}/status/preview` | No | None | Standard preview response and preview hash |
| Chart of Accounts commit | General Ledger modal | `POST /api/erp/gl/chart-of-accounts/commit`, `POST /api/erp/gl/chart-of-accounts/{account_id}/commit`, `POST /api/erp/gl/chart-of-accounts/{account_id}/status/commit` | Writes/updates account CSV record | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Fiscal Periods list | General Ledger page | `GET /api/erp/gl/fiscal-periods` | No | None | Reads `data/erp/fiscal_periods.csv` |
| Fiscal Periods preview | General Ledger modal | `POST /api/erp/gl/fiscal-periods/preview`, `POST /api/erp/gl/fiscal-periods/{period_id}/preview`, `POST /api/erp/gl/fiscal-periods/{period_id}/status/preview` | No | None | Standard preview response and preview hash |
| Fiscal Periods commit | General Ledger modal | `POST /api/erp/gl/fiscal-periods/commit`, `POST /api/erp/gl/fiscal-periods/{period_id}/commit`, `POST /api/erp/gl/fiscal-periods/{period_id}/status/commit` | Writes/updates fiscal period CSV record | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Journal Entries list/detail | General Ledger page | `GET /api/erp/gl/journal-entries`, `GET /api/erp/gl/journal-entries/{journal_id}` | No | None | Reads `data/erp/journal_entries.csv` and `data/erp/journal_entry_lines.csv` |
| Journal Entries preview | General Ledger modal | `POST /api/erp/gl/journal-entries/preview`, `POST /api/erp/gl/journal-entries/{journal_id}/preview`, `POST /api/erp/gl/journal-entries/{journal_id}/{action_key}/preview` | No | None | Standard preview response and preview hash |
| Journal Entries commit | General Ledger modal | `POST /api/erp/gl/journal-entries/commit`, `POST /api/erp/gl/journal-entries/{journal_id}/commit`, `POST /api/erp/gl/journal-entries/{journal_id}/{action_key}/commit` | Writes/updates journal header and line CSV records | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Subledger Posting eligible documents | Subledger Posting Workbench | `GET /api/erp/gl/subledger-posting/eligible-documents` | No | None | Reads final AP, AR, Cash, Inventory, and Fixed Asset source documents and excludes linked documents by default |
| Subledger Posting preview | Subledger Posting Workbench modal | `POST /api/erp/gl/subledger-posting/runs/preview`, `POST /api/erp/gl/subledger-posting/runs/{run_id}/post/preview`, `POST /api/erp/gl/subledger-posting/runs/{run_id}/cancel/preview` | No | None | Standard preview response, accounting preview, posting exceptions, and preview hash |
| Subledger Posting commit | Subledger Posting Workbench modal | `POST /api/erp/gl/subledger-posting/runs/commit`, `POST /api/erp/gl/subledger-posting/runs/{run_id}/post/commit`, `POST /api/erp/gl/subledger-posting/runs/{run_id}/cancel/commit` | Writes posting run, line, exception, GL link, and Posted journal records | `X-Confirm-Generation: true` | Appends Subledger Posting audit event |
| Trial Balance report | Financial Reporting page | `GET /api/erp/reports/trial-balance` | No | None | Reads posted journal headers/lines, accounts, and fiscal periods without audit append |
| GL Detail report | Financial Reporting page | `GET /api/erp/reports/gl-detail` | No | None | Reads journal headers/lines, accounts, and fiscal periods without audit append; Posted-only by default |
| Journal Register report | Financial Reporting page | `GET /api/erp/reports/journal-register` | No | None | Reads journal headers and lines across all statuses without audit append |
| Income Statement report | Financial Reporting page | `GET /api/erp/reports/income-statement` | No | None | Reads posted revenue and expense journal activity without audit append; Posted-only by default |
| Balance Sheet report | Financial Reporting page | `GET /api/erp/reports/balance-sheet` | No | None | Reads cumulative posted asset, liability, equity, and net-income activity without audit append; Posted-only by default |
| Cash Flow Statement report | Financial Reporting page | `GET /api/erp/reports/cash-flow-statement` | No | None | Reads posted cash-account journal activity and statement mappings without audit append; Posted-only by default |
| Inventory Valuation report | Financial Reporting page | `GET /api/erp/reports/inventory-valuation` | No | None | Reads posted inventory transactions, item standard costs, warehouses, and cycle-count adjustment linkage without audit append |
| AP Aging report | Financial Reporting page | `GET /api/erp/reports/ap-aging` | No | None | Reads Posted AP invoices, vendor master data, payment status, and payment run effects without audit append |
| Vendor Balance report | Financial Reporting page | `GET /api/erp/reports/vendor-balances` | No | None | Reads Posted AP invoices, scheduled payments, paid payment runs, and vendor eligibility without audit append |
| AR Aging report | Financial Reporting page | `GET /api/erp/reports/ar-aging` | No | None | Reads Posted AR invoices, customer master data, and Posted cash receipt history without audit append |
| Customer Balance report | Financial Reporting page | `GET /api/erp/reports/customer-balances` | No | None | Reads Posted AR invoices, customer master data, and optional unapplied Posted cash receipts without audit append |
| Fixed Asset Register report | Financial Reporting page | `GET /api/erp/reports/fixed-asset-register` | No | None | Reads committed fixed assets, posted depreciation effects, latest posted transfer dates, and disposal context without audit append |
| Depreciation Forecast report | Financial Reporting page | `GET /api/erp/reports/depreciation-forecast` | No | None | Reads committed fixed assets and posted depreciation to forecast remaining depreciation without creating schedules or audit events |
| Disposal Register report | Financial Reporting page | `GET /api/erp/reports/fixed-asset-disposals` | No | None | Reads fixed asset disposal workflow records and asset dimensions without audit append |
| Financial Close dashboard | Financial Reporting page | `GET /api/erp/financial-close/dashboard`, `GET /api/erp/financial-close/runs`, `GET /api/erp/financial-close/runs/{close_run_id}` | No | None | Reads financial close runs/check results, fiscal periods, and close evidence |
| Financial Close preview | Financial Reporting page | `POST /api/erp/financial-close/readiness/preview`, `POST /api/erp/financial-close/soft-close/preview`, `POST /api/erp/financial-close/final-close/preview` | No | None | Standard preview response, readiness check results, close impact summary, and preview hash |
| Financial Close commit | Financial Reporting page | `POST /api/erp/financial-close/readiness/commit`, `POST /api/erp/financial-close/soft-close/commit`, `POST /api/erp/financial-close/final-close/commit` | Writes close run/check CSV records; Soft/Final Close also update Fiscal Period status through the Fiscal Period workflow | `X-Confirm-Generation: true` | Appends Financial Close audit event to `metadata/workflow_operations.json` |
| ERP Administration config list | ERP Administration page | `GET /api/erp/admin/config`, `GET /api/erp/admin/{config_area}` | No | None | Reads configuration CSV/JSON files under `data/erp` |
| Enterprise Configuration Resolver reads | ERP Administration Accounting Configuration section | `GET /api/erp/admin/config-resolvers/*` | No | None | Reads Active ERP Administration configuration and previews sequence values without audit append |
| ERP Administration config preview | ERP Administration modal | `POST /api/erp/admin/{config_area}/preview`, `POST /api/erp/admin/{config_area}/{record_id}/preview`, `POST /api/erp/admin/{config_area}/{record_id}/status/preview` | No | None | Standard preview response and preview hash |
| ERP Administration config commit | ERP Administration modal | `POST /api/erp/admin/{config_area}/commit`, `POST /api/erp/admin/{config_area}/{record_id}/commit`, `POST /api/erp/admin/{config_area}/{record_id}/status/commit` | Writes or updates the selected configuration CSV/JSON record | `X-Confirm-Generation: true` | Appends Administration / ERP Configuration audit event to `metadata/workflow_operations.json` |
| Accounting Configuration diagnostics list | ERP Administration Accounting Configuration section | `GET /api/erp/admin/accounting-configuration/diagnostics`, `GET /api/erp/admin/accounting-configuration/coverage`, `GET /api/erp/admin/accounting-configuration/posting-rule-resolver` | No | None | Reads posting rules, Chart of Accounts, bank accounts, item accounts, fixed asset accounts, and committed diagnostic evidence |
| Accounting Configuration diagnostics preview | ERP Administration Accounting Configuration section | `POST /api/erp/admin/accounting-configuration/diagnostics/preview` | No | None | Standard preview response with diagnostic summary and preview hash |
| Accounting Configuration diagnostics commit | ERP Administration Accounting Configuration section | `POST /api/erp/admin/accounting-configuration/diagnostics/commit` | Appends diagnostic evidence to `data/erp/accounting_configuration_diagnostics.csv` | `X-Confirm-Generation: true` | Appends Administration / Accounting Configuration Diagnostics audit event to `metadata/workflow_operations.json` |
| Accounting Configuration remediation list | ERP Administration Accounting Configuration section | `GET /api/erp/admin/accounting-configuration/remediation-runs`, `GET /api/erp/admin/accounting-configuration/remediation-actions`, `GET /api/erp/admin/accounting-configuration/posting-rule-templates` | No | None | Reads remediation evidence and posting-rule templates |
| Accounting Configuration remediation generate | ERP Administration Accounting Configuration section | `POST /api/erp/admin/accounting-configuration/remediation-runs/preview`, `POST /api/erp/admin/accounting-configuration/remediation-runs/commit` | Commit writes remediation run/action CSV records | `X-Confirm-Generation: true` for commit | Appends Administration / Accounting Configuration Remediation audit event |
| Accounting Configuration remediation apply/skip/cancel | ERP Administration Accounting Configuration section | `POST /api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/apply/*`, `POST /api/erp/admin/accounting-configuration/remediation-actions/{remediation_action_id}/skip/*`, `POST /api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/cancel/*` | Apply commit writes safe posting-rule changes plus remediation status; skip/cancel update remediation status only | `X-Confirm-Generation: true` for commits | Appends Administration / Accounting Configuration Remediation audit event |
| ERP RBAC matrix | ERP Administration page | `GET /api/erp/admin/rbac-matrix` | No | None | Reads baseline roles and permissions from `app/backend/erp_rbac.py` and `data/erp/rbac_matrix.json` |
| ERP Audit Log browse | Audit Log page | `GET /api/erp/admin/audit-log` | No | `X-ERP-Role` must allow `audit_log.read` | Reads `metadata/workflow_operations.json` without appending events |
| ERP Analytics taxonomy | ERP Administration Analytics Readiness section | `GET /api/erp/analytics/event-taxonomy` | No | `X-ERP-Role` must allow `report.read` | Reads `data/erp/analytics_event_taxonomy.json` |
| ERP Analytics workflow events and summary | ERP Administration Analytics Readiness section | `GET /api/erp/analytics/workflow-events`, `GET /api/erp/analytics/workflow-summary` | No | `X-ERP-Role` must allow `report.read` | Reads and normalizes `metadata/workflow_operations.json` without appending events |
| ERP Analytics data quality | ERP Administration Analytics Readiness section | `GET /api/erp/analytics/data-quality` | No | `X-ERP-Role` must allow `report.read` | Reads committed `data/erp` records and audit linkage without mutating files |
| ERP Analytics record lineage | ERP Administration Analytics Readiness section | `GET /api/erp/analytics/record-lineage` | No | `X-ERP-Role` must allow `report.read` | Reads one committed ERP record, related audit events, and parent/child hints |
| ERP Analytics module coverage | ERP Administration Analytics Readiness section | `GET /api/erp/analytics/module-coverage` | No | `X-ERP-Role` must allow `report.read` | Reads taxonomy, committed records, data-quality results, and workflow event counts |
| Vendor Management list | Accounts Payable page | `GET /api/erp/ap/vendors` | No | None | Reads `data/erp/vendors.csv` |
| Vendor Management preview | Accounts Payable modal | `POST /api/erp/ap/vendors/preview`, `POST /api/erp/ap/vendors/{vendor_id}/preview`, `POST /api/erp/ap/vendors/{vendor_id}/status/preview` | No | None | Standard preview response and preview hash |
| Vendor Management commit | Accounts Payable modal | `POST /api/erp/ap/vendors/commit`, `POST /api/erp/ap/vendors/{vendor_id}/commit`, `POST /api/erp/ap/vendors/{vendor_id}/status/commit` | Writes/updates vendor CSV record | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| AP Invoices list/detail | Accounts Payable page | `GET /api/erp/ap/invoices`, `GET /api/erp/ap/invoices/{ap_invoice_id}` | No | None | Reads `data/erp/ap_invoices.csv`, `data/erp/ap_invoice_lines.csv`, and `data/erp/ap_invoice_matches.csv` |
| AP Invoices preview | Accounts Payable modal | `POST /api/erp/ap/invoices/preview`, `POST /api/erp/ap/invoices/{ap_invoice_id}/preview`, `POST /api/erp/ap/invoices/{ap_invoice_id}/{action_key}/preview` | No | None | Standard preview response, matching preview, accounting impact preview, and preview hash |
| AP Invoices commit | Accounts Payable modal | `POST /api/erp/ap/invoices/commit`, `POST /api/erp/ap/invoices/{ap_invoice_id}/commit`, `POST /api/erp/ap/invoices/{ap_invoice_id}/{action_key}/commit` | Writes/updates AP invoice header, line, and match CSV records | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Payment Runs list/detail | Accounts Payable page | `GET /api/erp/ap/payment-runs`, `GET /api/erp/ap/payment-runs/{payment_run_id}` | No | None | Reads `data/erp/payment_runs.csv` and `data/erp/payment_run_lines.csv` |
| Payment Runs eligible invoices | Accounts Payable modal/API helper | `GET /api/erp/ap/payment-runs/eligible-invoices` | No | None | Reads Posted unpaid AP invoices and Active vendor eligibility |
| Payment Runs Cash Management helper | API/helper surface | `GET /api/erp/ap/payment-runs/cash-management-obligations` | No | None | Reads Scheduled and Paid payment run lines for future Cash Management integration |
| Payment Runs preview | Accounts Payable modal | `POST /api/erp/ap/payment-runs/preview`, `POST /api/erp/ap/payment-runs/{payment_run_id}/preview`, `POST /api/erp/ap/payment-runs/{payment_run_id}/{action_key}/preview` | No | None | Standard preview response, cash impact summary, invoice status update summary, and preview hash |
| Payment Runs commit | Accounts Payable modal | `POST /api/erp/ap/payment-runs/commit`, `POST /api/erp/ap/payment-runs/{payment_run_id}/commit`, `POST /api/erp/ap/payment-runs/{payment_run_id}/{action_key}/commit` | Writes/updates payment run header/line CSV records and updates AP invoice payment statuses for schedule/paid/void where safe | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Purchase Requisitions list/detail | Procurement page | `GET /api/erp/procurement/requisitions`, `GET /api/erp/procurement/requisitions/{requisition_id}` | No | None | Reads `data/erp/requisitions.csv` and `data/erp/requisition_lines.csv` |
| Purchase Requisitions preview | Procurement modal | `POST /api/erp/procurement/requisitions/preview`, `POST /api/erp/procurement/requisitions/{requisition_id}/preview`, `POST /api/erp/procurement/requisitions/{requisition_id}/{action_key}/preview` | No | None | Standard preview response and preview hash |
| Purchase Requisitions commit | Procurement modal | `POST /api/erp/procurement/requisitions/commit`, `POST /api/erp/procurement/requisitions/{requisition_id}/commit`, `POST /api/erp/procurement/requisitions/{requisition_id}/{action_key}/commit` | Writes/updates requisition header and line CSV records | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Purchase Orders list/detail | Procurement page | `GET /api/erp/procurement/purchase-orders`, `GET /api/erp/procurement/purchase-orders/{po_id}` | No | None | Reads `data/erp/purchase_orders.csv` and `data/erp/purchase_order_lines.csv` |
| Purchase Orders preview | Procurement modal | `POST /api/erp/procurement/purchase-orders/preview`, `POST /api/erp/procurement/purchase-orders/from-requisition/preview`, `POST /api/erp/procurement/purchase-orders/{po_id}/preview`, `POST /api/erp/procurement/purchase-orders/{po_id}/{action_key}/preview` | No | None | Standard preview response and preview hash |
| Purchase Orders commit | Procurement modal | `POST /api/erp/procurement/purchase-orders/commit`, `POST /api/erp/procurement/purchase-orders/from-requisition/commit`, `POST /api/erp/procurement/purchase-orders/{po_id}/commit`, `POST /api/erp/procurement/purchase-orders/{po_id}/{action_key}/commit` | Writes/updates PO header and line CSV records; conversion also marks source requisition Converted to PO | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Receiving list/detail | Procurement page | `GET /api/erp/procurement/receipts`, `GET /api/erp/procurement/receipts/{receipt_id}` | No | None | Reads `data/erp/receipts.csv` and `data/erp/receipt_lines.csv` |
| Receiving matching helper | API/helper surface | `GET /api/erp/procurement/receipts/po/{po_id}/matching-quantities` | No | None | Reads posted receipt lines and PO lines for AP invoice matching |
| Receiving preview | Procurement modal | `POST /api/erp/procurement/receipts/preview`, `POST /api/erp/procurement/receipts/{receipt_id}/void/preview` | No | None | Standard preview response and preview hash |
| Receiving commit | Procurement modal | `POST /api/erp/procurement/receipts/commit`, `POST /api/erp/procurement/receipts/{receipt_id}/void/commit` | Writes/updates receipt header/line CSV records and updates PO line received quantities/status | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Item Master list | Inventory page | `GET /api/erp/inventory/items` | No | None | Reads `data/erp/items.csv` |
| Item Master preview | Inventory modal | `POST /api/erp/inventory/items/preview`, `POST /api/erp/inventory/items/{item_id}/preview`, `POST /api/erp/inventory/items/{item_id}/status/preview` | No | None | Standard preview response and preview hash |
| Item Master commit | Inventory modal | `POST /api/erp/inventory/items/commit`, `POST /api/erp/inventory/items/{item_id}/commit`, `POST /api/erp/inventory/items/{item_id}/status/commit` | Writes/updates item CSV record | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Warehouses list | Inventory page | `GET /api/erp/inventory/warehouses` | No | None | Reads `data/erp/warehouses.csv` |
| Warehouses preview | Inventory modal | `POST /api/erp/inventory/warehouses/preview`, `POST /api/erp/inventory/warehouses/{warehouse_id}/preview`, `POST /api/erp/inventory/warehouses/{warehouse_id}/status/preview` | No | None | Standard preview response and preview hash |
| Warehouses commit | Inventory modal | `POST /api/erp/inventory/warehouses/commit`, `POST /api/erp/inventory/warehouses/{warehouse_id}/commit`, `POST /api/erp/inventory/warehouses/{warehouse_id}/status/commit` | Writes/updates warehouse CSV record | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Customer Management list | Accounts Receivable page | `GET /api/erp/ar/customers` | No | None | Reads `data/erp/customers.csv` |
| Customer Management preview | Accounts Receivable modal | `POST /api/erp/ar/customers/preview`, `POST /api/erp/ar/customers/{customer_id}/preview`, `POST /api/erp/ar/customers/{customer_id}/status/preview` | No | None | Standard preview response, invoice eligibility, credit hold state, balance scaffold, and preview hash |
| Customer Management commit | Accounts Receivable modal | `POST /api/erp/ar/customers/commit`, `POST /api/erp/ar/customers/{customer_id}/commit`, `POST /api/erp/ar/customers/{customer_id}/status/commit` | Writes/updates customer CSV record | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| AR Invoices list/detail | Accounts Receivable page | `GET /api/erp/ar/invoices`, `GET /api/erp/ar/invoices/{ar_invoice_id}` | No | None | Reads `data/erp/ar_invoices.csv`, `data/erp/ar_invoice_lines.csv`, and `data/erp/ar_invoice_distributions.csv` |
| AR Invoices preview | Accounts Receivable modal | `POST /api/erp/ar/invoices/preview`, `POST /api/erp/ar/invoices/{ar_invoice_id}/preview`, `POST /api/erp/ar/invoices/{ar_invoice_id}/{action_key}/preview` | No | None | Standard preview response, accounting impact preview, open-balance preview, credit-hold controls, and preview hash |
| AR Invoices commit | Accounts Receivable modal | `POST /api/erp/ar/invoices/commit`, `POST /api/erp/ar/invoices/{ar_invoice_id}/commit`, `POST /api/erp/ar/invoices/{ar_invoice_id}/{action_key}/commit` | Writes/updates AR invoice header, line, and distribution CSV records | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Cash Receipts list/detail | Accounts Receivable page | `GET /api/erp/ar/cash-receipts`, `GET /api/erp/ar/cash-receipts/{cash_receipt_id}` | No | None | Reads `data/erp/cash_receipts.csv` and `data/erp/cash_receipt_applications.csv` |
| Cash Receipts eligible invoices | Accounts Receivable modal/API helper | `GET /api/erp/ar/cash-receipts/eligible-invoices` | No | None | Reads Posted open AR invoices for optional customer filter |
| Cash Receipts preview | Accounts Receivable modal | `POST /api/erp/ar/cash-receipts/preview`, `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/preview`, `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/apply/preview`, `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/{action_key}/preview` | No | None | Standard preview response, application summary, accounting impact preview, invoice balance update preview, and preview hash |
| Cash Receipts commit | Accounts Receivable modal | `POST /api/erp/ar/cash-receipts/commit`, `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/commit`, `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/apply/commit`, `POST /api/erp/ar/cash-receipts/{cash_receipt_id}/{action_key}/commit` | Writes/updates receipt header/application CSV records and updates AR invoice open balances for post/void where safe | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Inventory Transactions list/detail | Inventory page | `GET /api/erp/inventory/transactions`, `GET /api/erp/inventory/transactions/{inventory_transaction_id}` | No | None | Reads `data/erp/inventory_transactions.csv` and `data/erp/inventory_transaction_lines.csv` |
| Stock Balances | Inventory page/API helper | `GET /api/erp/inventory/stock-balances`, `GET /api/erp/inventory/stock-balances/{item_id_or_number}/{warehouse_id_or_code}` | No | None | Derives quantity/value from Posted inventory transaction lines |
| Inventory Transactions preview | Inventory modal | `POST /api/erp/inventory/transactions/preview`, `POST /api/erp/inventory/transactions/{inventory_transaction_id}/preview`, `POST /api/erp/inventory/transactions/{inventory_transaction_id}/post/preview`, `POST /api/erp/inventory/transactions/{inventory_transaction_id}/void/preview` | No | None | Standard preview response, stock effect, accounting placeholder, and preview hash |
| Inventory Transactions commit | Inventory modal | `POST /api/erp/inventory/transactions/commit`, `POST /api/erp/inventory/transactions/{inventory_transaction_id}/commit`, `POST /api/erp/inventory/transactions/{inventory_transaction_id}/post/commit`, `POST /api/erp/inventory/transactions/{inventory_transaction_id}/void/commit` | Writes/updates transaction header and line CSV records; Posted/Voided status controls derived balances | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Cycle Counts list/detail | Inventory page | `GET /api/erp/inventory/cycle-counts`, `GET /api/erp/inventory/cycle-counts/{cycle_count_id}` | No | None | Reads `data/erp/cycle_counts.csv` and `data/erp/cycle_count_lines.csv` |
| Cycle Counts preview | Inventory modal | `POST /api/erp/inventory/cycle-counts/preview`, `POST /api/erp/inventory/cycle-counts/{cycle_count_id}/preview`, `POST /api/erp/inventory/cycle-counts/{cycle_count_id}/{action_key}/preview` | No | None | Standard preview response, count variance summary, adjustment effect preview, and preview hash |
| Cycle Counts commit | Inventory modal | `POST /api/erp/inventory/cycle-counts/commit`, `POST /api/erp/inventory/cycle-counts/{cycle_count_id}/commit`, `POST /api/erp/inventory/cycle-counts/{cycle_count_id}/{action_key}/commit` | Writes/updates count header and line CSV records; approved variance posting creates posted adjustment transactions where needed | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Fixed Assets list/detail | Fixed Assets page | `GET /api/erp/fa/fixed-assets`, `GET /api/erp/fa/fixed-assets/{asset_id}` | No | None | Reads `data/erp/fixed_assets.csv` |
| Fixed Assets preview | Fixed Assets modal | `POST /api/erp/fa/fixed-assets/preview`, `POST /api/erp/fa/fixed-assets/{asset_id}/preview`, `POST /api/erp/fa/fixed-assets/{asset_id}/capitalize/preview`, `POST /api/erp/fa/fixed-assets/{asset_id}/status/preview` | No | None | Standard preview response, accounting impact preview, depreciation readiness, book value scaffold, and preview hash |
| Fixed Assets commit | Fixed Assets modal | `POST /api/erp/fa/fixed-assets/commit`, `POST /api/erp/fa/fixed-assets/{asset_id}/commit`, `POST /api/erp/fa/fixed-assets/{asset_id}/capitalize/commit`, `POST /api/erp/fa/fixed-assets/{asset_id}/status/commit` | Writes/updates fixed asset CSV records | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Depreciation Schedules list/detail | Fixed Assets page | `GET /api/erp/fa/depreciation-schedules`, `GET /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}` | No | None | Reads `data/erp/depreciation_schedules.csv` and `data/erp/depreciation_schedule_lines.csv` |
| Depreciation Schedules preview | Fixed Assets modal | `POST /api/erp/fa/depreciation-schedules/preview`, `POST /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/preview`, `POST /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/{action_key}/preview` | No | None | Standard preview response, generated line preview, accounting impact preview, book value impact, and preview hash |
| Depreciation Schedules commit | Fixed Assets modal | `POST /api/erp/fa/depreciation-schedules/commit`, `POST /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/commit`, `POST /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}/{action_key}/commit` | Writes/updates schedule header/line CSV records; posting updates fixed asset accumulated depreciation and net book value | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Fixed Asset Transfers list/detail | Fixed Assets page | `GET /api/erp/fa/fixed-asset-transfers`, `GET /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}` | No | None | Reads `data/erp/fixed_asset_transfers.csv` |
| Fixed Asset Transfers preview | Fixed Assets modal | `POST /api/erp/fa/fixed-asset-transfers/preview`, `POST /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/preview`, `POST /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/{action_key}/preview` | No | None | Standard preview response, transfer before/after effect, and preview hash |
| Fixed Asset Transfers commit | Fixed Assets modal | `POST /api/erp/fa/fixed-asset-transfers/commit`, `POST /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/commit`, `POST /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}/{action_key}/commit` | Writes/updates transfer CSV records; posting updates fixed asset location, department, and custodian | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Fixed Asset Disposals list/detail | Fixed Assets page | `GET /api/erp/fa/fixed-asset-disposals`, `GET /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}` | No | None | Reads `data/erp/fixed_asset_disposals.csv` |
| Fixed Asset Disposals preview | Fixed Assets modal | `POST /api/erp/fa/fixed-asset-disposals/preview`, `POST /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/preview`, `POST /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/{action_key}/preview` | No | None | Standard preview response, book value, gain/loss, disposal accounting impact, and preview hash |
| Fixed Asset Disposals commit | Fixed Assets modal | `POST /api/erp/fa/fixed-asset-disposals/commit`, `POST /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/commit`, `POST /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}/{action_key}/commit` | Writes/updates disposal CSV records; posting marks asset Disposed and sets active net book value to zero | `X-Confirm-Generation: true` | Appends `metadata/workflow_operations.json` |
| Sample data browsing | Domain pages | `GET /api/samples/{source}/{entity}` | No | None | None |
| Monitoring views | Health page | `GET /api/monitoring/*` | No | None | Monitoring payloads and placeholders |

## Current Workflow Strengths

- Write operations have some confirmation guardrails.
- Generation cycles record run history and status.
- Validation can be run through API and UI.
- Frontend already has a reusable action-button pattern.
- Backend returns a clear `confirmation_required` shape for missing body confirmation.

## ERP-01-01 Foundation Status

ERP-01-01 added shared backend workflow primitives in `app/backend/erp_workflow.py`. That foundation remained domain-neutral; ERP-03 now uses it for Chart of Accounts, Fiscal Periods, and Journal Entries, ERP-04 uses it for AP Vendor Management, Procurement Purchase Requisitions, Purchase Orders, and Procurement Receiving, ERP-05 uses it for AP Invoices and Payment Runs, ERP-06 uses it for Inventory Item Master, Warehouses, Inventory Transactions, and Cycle Counts, ERP-07 uses it for Customer Management, AR Invoices, and Cash Receipts, ERP-08 uses it for Fixed Assets Asset Register, Acquisition, Depreciation Schedules, Depreciation Posting, Asset Transfers, and Asset Disposals, ERP-09-03 uses it for Financial Close readiness, Soft Close, and Final Close, ERP-10 uses it for ERP Administration configuration, ERP-11 uses it for Cash Management and Bank Reconciliation, and ERP-14 uses it for Accounting Configuration diagnostic evidence commits. ERP-15 adds read-only Enterprise Configuration Resolver helpers and selected workflow consumption for numbering, Active configuration validation, payment terms due-date metadata, tax-code preview metadata, reason-code source metadata, approval-rule preview metadata, module setting evidence, and posting-rule visibility. Trial Balance, GL Detail, Journal Register, Income Statement, Balance Sheet, Cash Flow Statement, Cash Position, Bank Reconciliation Status, Inventory Valuation, AP Aging, Vendor Balances, AR Aging, Customer Balances, Fixed Asset Register, Depreciation Forecast, Disposal Register, Enterprise Configuration Resolver endpoints, and live Accounting Configuration diagnostics/coverage/resolver reads are read-only and intentionally do not append audit events. Inventory receiving integration, FIFO/Average Cost operational costing, posted depreciation reversal, and vendor payment file workflows remain unimplemented.

Implemented foundation behavior:

- Standard preview response shape with validation, impact summary, and stable preview hash.
- Standard validation error shape.
- Standard commit response shape.
- `X-Confirm-Generation: true` enforcement for future commit paths.
- Standard audit event creation with required ERP audit fields.
- Append-only audit persistence to `metadata/workflow_operations.json`.
- Operation ID generation.
- UTC timestamp normalization.
- JSON and CSV persistence helpers with same-directory temp files and atomic replace.

## ERP-02-01 Shell Status

ERP-02-01 added the transactional platform shell and navigation without implementing domain workflows.

Implemented shell pages:

- ERP Dashboard
- General Ledger
- Accounts Payable
- Accounts Receivable
- Procurement
- Inventory
- Fixed Assets
- Financial Reporting
- ERP Administration
- Audit Log

Except for General Ledger, Accounts Payable, Accounts Receivable, Procurement, Inventory, Fixed Assets, Financial Reporting, ERP Administration, and Audit Log, placeholder pages provide a module title, enterprise description, readiness/status cards, and an empty state explaining that modal-first transactional workflows will be added in later sprints. Accounts Payable now hosts Vendor Management, AP Invoices, and Payment Runs. Accounts Receivable now hosts Customer Management, AR Invoices, and Cash Receipts. Procurement now hosts Purchase Requisitions, Purchase Orders, and Receiving. Inventory now hosts Item Master, Warehouses, Inventory Transactions, Stock Balances, and Cycle Counts. Fixed Assets now hosts Asset Register, Acquisition, Depreciation Schedules, Depreciation Posting, Asset Transfers, and Asset Disposals. Financial Reporting now hosts Financial Close Dashboard plus Income Statement, Balance Sheet, Cash Flow Statement, Trial Balance, GL Detail, Journal Register, Inventory Valuation, AP Aging, Vendor Balance, AR Aging, Customer Balance, Fixed Asset Register, Depreciation Forecast, and Disposal Register reports. ERP Administration hosts configuration workflows plus a read-only role matrix. Audit Log reads and filters `metadata/workflow_operations.json`.

## ERP-03-01 Chart of Accounts Status

ERP-03-01 added the first transactional ERP domain workflow.

Implemented behavior:

- General Ledger page renders a Chart of Accounts table and empty state.
- Create account modal supports form input, validation display, preview, and commit.
- Edit account modal supports non-status account attribute changes.
- Status actions support Draft, Active, Blocked, and Retired transition previews and commits.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Chart of Accounts audit event to `metadata/workflow_operations.json`.
- Operational records persist to `data/erp/chart_of_accounts.csv`.

Explicitly still pending:

- Trial balance and GL reporting.
- Audit Log read/filter API.

## ERP-03-02 Fiscal Periods Status

ERP-03-02 added the second transactional General Ledger foundation workflow.

Implemented behavior:

- General Ledger page renders a Fiscal Periods table and empty state alongside Chart of Accounts.
- Create fiscal period modal supports form input, validation display, preview, and commit.
- Edit fiscal period modal supports period name, date range, and adjustment-period updates.
- Status actions support Future, Open, Soft Closed, Closed, and explicit Closed-to-Open reopen.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Fiscal Periods audit event to `metadata/workflow_operations.json`.
- Operational records persist to `data/erp/fiscal_periods.csv`.
- `FiscalPeriodsService.is_posting_date_open` and `get_open_posting_period` are available and are used by the Journal Entries posting workflow.

Business rule documented by implementation:

- Only one fiscal period may be Open within a fiscal year.

Explicitly still pending:

- Trial balance and GL reporting.
- Audit Log read/filter API.

## ERP-03-03 Journal Entries Status

ERP-03-03 added the first transactional General Ledger posting workflow.

Implemented behavior:

- General Ledger page renders a Journal Entries table and empty state alongside Chart of Accounts and Fiscal Periods.
- Create journal modal supports header fields, line-entry grid, live debit/credit totals, validation display, preview, and commit.
- Edit journal modal supports Draft-only header and line changes.
- Status actions support submit, approve, reject, post, void, and return-to-draft from Rejected.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Journal Entries audit event to `metadata/workflow_operations.json`.
- Operational journal headers persist to `data/erp/journal_entries.csv`.
- Operational journal lines persist to `data/erp/journal_entry_lines.csv`.
- Posting uses `FiscalPeriodsService.get_open_posting_period` to recheck open-period eligibility.
- Journal lines validate against Chart of Accounts Active posting accounts.

Explicitly still pending:

- GL Detail and Journal Register reporting, implemented later in ERP-09-02.
- Posted journal reversal workflow.
- Audit Log read/filter API.

## ERP-03-04 Trial Balance Status

ERP-03-04 added the first read-only General Ledger report.

Implemented behavior:

- Financial Reporting page renders a Trial Balance report section instead of a placeholder.
- Report filters support fiscal year, fiscal period, posting date range, account code, account type, and optional zero-activity rows.
- Report table shows account code, account name, account type, normal balance, debit total, credit total, net debit, net credit, activity count, first posting date, and last posting date.
- Report totals show total debits, total credits, total net debits, total net credits, and balanced/out-of-balance state.
- Trial Balance aggregates only Journal Entries with `status = Posted`.
- Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded.
- GET report calls do not mutate operational CSV files.
- GET report calls do not append workflow operation audit events.
- General Ledger page links to the Trial Balance report from the Journal Control panel.

Explicitly still pending:

- CSV export for Trial Balance.
- GL Detail and Journal Register reporting, implemented later in ERP-09-02.
- Broader financial reporting package and close dashboard.
- Audit Log read/filter API.

## ERP-04-01 Vendor Management Status

ERP-04-01 added the first Accounts Payable transactional master-data workflow.

Implemented behavior:

- Accounts Payable page renders a Vendor Management table and empty state instead of a placeholder.
- Create vendor modal supports form input, validation display, preview, and commit.
- Edit vendor modal supports non-status vendor attribute changes.
- Status actions support Draft, Active, On Hold, Blocked, and Inactive transition previews and commits.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Vendor Management audit event to `metadata/workflow_operations.json`.
- Operational records persist to `data/erp/vendors.csv`.
- `VendorManagementService.is_vendor_transaction_eligible` returns true only for Active vendors.
- Banking reference changes are represented in audit request/result summaries.
- Procurement placeholder copy acknowledges AP vendor eligibility as a future PO/requisition dependency.

Explicitly still pending:

- Payment runs, implemented later in ERP-05-02, and vendor payments.
- Inactive vendor reactivation workflow.
- Audit Log read/filter API.

## ERP-04-02 Purchase Requisitions Status

ERP-04-02 added the first Procurement transactional workflow.

Implemented behavior:

- Procurement page renders a Purchase Requisitions table and empty state instead of a placeholder.
- Create requisition modal supports header fields, line-entry grid, live total, validation display, preview, and commit.
- Edit requisition modal supports Draft-only header and line updates.
- Status actions support submit, approve, reject, and cancel.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Purchase Requisitions audit event to `metadata/workflow_operations.json`.
- Operational requisition headers persist to `data/erp/requisitions.csv`.
- Operational requisition lines persist to `data/erp/requisition_lines.csv`.
- Preferred vendor validation uses AP Vendor Management Active-only eligibility.
- Optional GL account validation uses Chart of Accounts Active posting account rules.
- Static approval threshold scaffold surfaces whether approval is required; ERP Admin configurability is future scope.
- `PurchaseRequisitionsService.is_requisition_po_conversion_eligible` returns true only for Approved requisitions.

Explicitly still pending:

- Payment runs, implemented later in ERP-05-02, and vendor payments.
- Rejected requisition resubmission workflow.
- Audit Log read/filter API.

## ERP-04-03 Purchase Orders Status

ERP-04-03 added the first Procurement purchasing document workflow.

Implemented behavior:

- Procurement page renders a Purchase Orders table alongside Purchase Requisitions.
- Create PO modal supports header fields, line-entry grid, live subtotal/tax/shipping/total, validation display, preview, and commit.
- Approved requisitions can be converted into Draft purchase orders from the Procurement page.
- Conversion commit creates PO header and line records and updates the source requisition status to Converted to PO.
- Edit PO modal supports Draft-only header and line updates.
- Status actions support submit, approve, reject, issue, and cancel.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Purchase Orders audit event to `metadata/workflow_operations.json`.
- Operational PO headers persist to `data/erp/purchase_orders.csv`.
- Operational PO lines persist to `data/erp/purchase_order_lines.csv`.
- Vendor validation uses AP Vendor Management Active-only eligibility.
- Optional GL account validation uses Chart of Accounts Active posting account rules.
- Workflow helpers expose receiving eligibility for Issued and Partially Received POs and invoice matching eligibility for Issued, Partially Received, and Received POs.

Validation and transition behavior:

- PO number is required and unique.
- Vendor, buyer, order date, expected delivery date, payment terms, and currency are required.
- Department or cost center is required.
- Expected delivery date cannot be before order date.
- At least one line is required.
- Quantity ordered must be greater than zero.
- Quantity received initializes to zero and is updated by the Receiving workflow.
- Unit price, tax, and shipping must be greater than or equal to zero.
- Line amount equals quantity ordered multiplied by unit price; blank line amount is computed.
- Subtotal equals the sum of line amounts.
- Total equals subtotal plus tax and shipping.
- Source requisition, when supplied, must be Approved and PO-conversion eligible.
- Only Draft POs may be edited.
- Supported transitions are Draft to Pending Approval, Pending Approval to Approved or Rejected, Approved to Issued, Draft to Canceled, Rejected to Canceled, and Approved to Canceled.
- Issued and Partially Received POs are eligible for Receiving commits that update received quantities and recalculate status.
- Manual close and PO revision workflows remain future scope.
- Partially Received, Received, Closed, and Canceled POs are immutable.
- Preview paths do not mutate PO or requisition CSV data.

Explicitly still pending:

- Payment runs, implemented later in ERP-05-02, and vendor payments.
- PO revision and manual close workflows.
- Inventory, AR, Fixed Assets Asset Register, Depreciation, Transfer/Disposal, reporting package, Financial Close Dashboard, and Financial Statements were implemented later; advanced close analytics remain future work.
- Audit Log read/filter API.

## ERP-04-04 Receiving Status

ERP-04-04 added the Procurement receiving workflow.

Implemented behavior:

- Procurement page renders a Receiving section alongside Purchase Requisitions and Purchase Orders.
- Receipts table shows receipt number, PO, vendor, received date, receiver, line count, received quantity, status, and void action.
- Create Receipt modal supports receipt header fields, PO selector limited to receiving-eligible POs, PO-line receiving grid, remaining quantity display, validation display, preview, and commit.
- Purchase Orders table shows received quantity versus ordered quantity and remaining quantity/status.
- Void Receipt modal supports Posted receipt reversal with required void reason, preview, and commit.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every create or void commit appends a Receiving audit event to `metadata/workflow_operations.json`.
- Operational receipt headers persist to `data/erp/receipts.csv`.
- Operational receipt lines persist to `data/erp/receipt_lines.csv`.
- Create receipt commits update `data/erp/purchase_order_lines.csv` `quantity_received`.
- Receipt commits recalculate PO status to Issued, Partially Received, or Received without auto-closing the PO.
- Void commits reverse received quantities and recalculate PO status.
- `ReceivingService.get_receipt_backed_po_quantities` and `GET /api/erp/procurement/receipts/po/{po_id}/matching-quantities` expose received quantities for AP invoice matching.

Validation and transition behavior:

- Receipt number is required and unique.
- PO is required and must exist.
- Only Issued and Partially Received POs are eligible for new receipt creation.
- Draft, Pending Approval, Approved, Rejected, Canceled, Closed, and Received POs are rejected for new receiving.
- Received date and receiver are required.
- At least one receipt line is required.
- Each receipt line must reference a PO line on the selected PO.
- Quantity received must be greater than zero and cannot exceed remaining ordered quantity.
- Accepted plus rejected quantity must equal received quantity.
- Over-receipt tolerance is deferred to future ERP Administration configuration.
- Only Posted receipts may be voided, and voiding requires a void reason.
- Preview paths do not mutate receipt CSV files or purchase order CSV files.

Explicitly still pending:

- Payment runs, implemented later in ERP-05-02, and vendor payments.
- Full Inventory item master and inventory transactions.
- PO revision and manual close workflows.
- Audit Log read/filter API.

## ERP-05-01 AP Invoices and Matching Status

ERP-05-01 added the Accounts Payable invoice workflow and PO/receipt matching.

Implemented behavior:

- Accounts Payable page renders an AP Invoices section alongside Vendor Management.
- Create invoice modal supports Non-PO and PO-backed invoice headers, vendor selection, line entry, live subtotal/tax/shipping/total display, validation display, preview, and commit.
- Draft invoice edit supports header and line updates.
- PO-backed invoice lines validate against invoice-matching eligible purchase orders and receipt-backed received quantities.
- Match action previews quantity and price variance details, persists match rows, and moves successful matches to Pending Approval.
- Price variance match failures move invoices to Match Exception.
- Submit, approve, reject, post, and void actions use modal preview and confirmed commit.
- Posting validates the selected posting date against the Open fiscal period helper and records posting status/audit without creating a GL journal entry.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends an AP Invoices audit event to `metadata/workflow_operations.json`.
- Operational invoice headers persist to `data/erp/ap_invoices.csv`.
- Operational invoice lines persist to `data/erp/ap_invoice_lines.csv`.
- Operational match details persist to `data/erp/ap_invoice_matches.csv`.
- `APInvoicesService.is_invoice_payment_eligible` returns true only for Posted invoices that are unpaid and not on hold.

Validation and transition behavior:

- Invoice number is required and unique.
- Vendor invoice number is required and unique per vendor.
- Vendors must be Active through AP Vendor Management eligibility.
- Currency is normalized to uppercase and must be a three-letter code.
- Due date cannot be before invoice date.
- Each invoice requires at least one line, positive quantity, non-negative unit price, and computed line amount.
- Non-PO lines require an Active posting GL account.
- PO-backed invoices require an eligible PO, matching vendor, referenced PO lines, and quantities within received and uninvoiced receipt-backed quantities.
- Draft invoices may be edited.
- Non-PO Draft invoices submit to Pending Approval.
- PO-backed Draft invoices submit to Pending Match.
- Pending Match invoices can match to Pending Approval or Match Exception.
- Pending Approval invoices can be approved or rejected.
- Approved invoices can be posted.
- Draft and Rejected invoices can be voided.
- Posted, Voided, Payment Scheduled, and Paid invoices are immutable in this workflow.
- Payment Scheduled and Paid are reserved for ERP-05-02 Payment Runs and are not exposed as direct AP invoice user actions.
- Preview paths do not mutate invoice, line, match, PO, receipt, or audit files.

Explicitly still pending:

- Payment runs, implemented later in ERP-05-02, and vendor payments.
- Credit memos, reversals, and posted AP invoice corrections.
- Automated GL journal entry creation for AP invoice posting.
- AP Aging and Vendor Balance reports, implemented later in ERP-09-01; vendor statements remain future work.
- ERP Admin match tolerance configuration.
- Audit Log read/filter API.

## ERP-05-02 Payment Runs Status

ERP-05-02 added the Accounts Payable payment run workflow and AP invoice payment status control.

Implemented behavior:

- Accounts Payable page renders a Payment Runs section alongside Vendor Management and AP Invoices.
- Create Payment Run modal supports payment run header fields, eligible Posted unpaid invoice selection, vendor/invoice/due-date visibility, line payment amount and discount entry, live invoice count and net payment total, validation display, preview, and commit.
- Draft payment runs can be edited through the same preview and confirmed commit pattern.
- Submit, approve, reject, schedule, mark paid, cancel, and void actions use modal preview and confirmed commit.
- Scheduling a payment run updates selected AP invoice `payment_status` values to `Payment Scheduled`.
- Marking a payment run paid requires a payment reference and updates selected AP invoice `payment_status` values to `Paid`.
- Voiding a Scheduled run reverts selected invoice payment statuses where no later active run owns the invoice.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Payment Runs audit event to `metadata/workflow_operations.json`.
- Operational payment run headers persist to `data/erp/payment_runs.csv`.
- Operational payment run lines persist to `data/erp/payment_run_lines.csv`.
- `PaymentRunsService.list_cash_management_obligations` and `GET /api/erp/ap/payment-runs/cash-management-obligations` expose Scheduled and Paid AP obligations for future Cash Management integration without bank ledger posting.

Validation and transition behavior:

- Payment run number is required and unique.
- Payment date, payment method, currency, actor, and at least one line are required.
- Currency is normalized to uppercase and must be a three-letter code.
- Selected invoices must be Posted, unpaid, unheld, vendor Active, and not already in another active Scheduled or Paid run.
- Payment amounts must be greater than zero and cannot exceed open invoice amount.
- Net amount equals payment amount minus discount amount; total payment amount equals the sum of line net amounts.
- Draft runs can submit to Pending Approval or be canceled.
- Pending Approval runs can be approved or rejected.
- Approved runs can be scheduled or canceled.
- Scheduled runs can be marked Paid or voided with safe invoice payment-status reversal.
- Paid, Voided, and Canceled runs are immutable.
- Rejected-to-Draft resubmission, paid payment reversals, bank posting, and payment file generation are future workflows.
- Preview paths do not mutate payment run, payment run line, AP invoice, or audit files.

## ERP-06-01 Inventory Item Master and Warehouses Status

ERP-06-01 added the first Inventory master-data workflows.

Implemented behavior:

- Inventory page renders Item Master and Warehouses sections instead of a placeholder.
- Item Master table shows item number, name, type, category, UOM, track-inventory flag, valuation method, standard cost, status, and create/edit/status actions.
- Item modal supports create, Draft edit, status action, validation display, preview, and commit.
- Warehouse table shows warehouse code, name, type, site, country, negative-stock flag, status, and create/edit/status actions.
- Warehouse modal supports create, Draft edit, status action, validation display, preview, and commit.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every item commit appends an Item Master audit event to `metadata/workflow_operations.json`.
- Every warehouse commit appends a Warehouses audit event to `metadata/workflow_operations.json`.
- Operational item records persist to `data/erp/items.csv`.
- Operational warehouse records persist to `data/erp/warehouses.csv`.
- Item helper surfaces expose Active-only transaction eligibility, tracked-item checks, and standard cost lookup for future inventory transactions and valuation.
- Warehouse helper surface exposes Active-only transaction eligibility for future inventory transactions.

Validation and transition behavior:

- Item number is required and unique.
- Item name, item type, category, and UOM are required.
- Item type supports Inventory, Non-Inventory, Service, and Consumable.
- Tracked items require Standard Cost, Average Cost, or FIFO valuation method.
- Active tracked items require standard cost and valuation method.
- Standard cost must be non-negative when supplied.
- Optional item GL account codes must reference Active posting Chart of Accounts records.
- Draft items can become Active or Inactive.
- Active items can become Blocked, Inactive, or Retired.
- Blocked items can return to Active or become Inactive.
- Inactive items can become Retired.
- Retired items are terminal in the current workflow.
- Warehouse code is required and unique.
- Warehouse name, warehouse type, site code, and country are required.
- Warehouse type supports Main, Regional, Production, Distribution, and Virtual.
- Draft warehouses can become Active or Inactive.
- Active warehouses can become Blocked, Inactive, or Retired.
- Blocked warehouses can return to Active or become Inactive.
- Inactive warehouses can become Retired.
- Retired warehouses are terminal in the current workflow.
- Preview paths do not mutate item, warehouse, or audit files.

Explicitly still pending:

- Inventory reservations and lot/batch/serial tracking.
- Receiving integration that creates inventory movements.
- Inventory valuation reporting, implemented later in ERP-06-04, and automated General Ledger inventory postings.
- Lot, batch, and serial tracking workflows.
- Audit Log read/filter API.

## ERP-06-02 Inventory Transactions Status

ERP-06-02 added the Inventory transaction ledger and derived stock balances.

Implemented behavior:

- Inventory page renders Inventory Transactions and Stock Balances sections alongside Item Master and Warehouses.
- Transaction table shows transaction number, type, date, line count, quantity, cost, status, and edit/post/void actions.
- Transaction modal supports create, Draft edit, post, void, header fields, line grid, validation display, preview, and confirmed commit.
- Lines support item selection, source warehouse, destination warehouse, movement direction, quantity, unit cost, computed total cost, and memo.
- Stock availability warnings appear for issue, transfer, and negative adjustment lines when current stock is insufficient and the warehouse blocks negative stock.
- Stock Balances table shows item, warehouse, quantity on hand, inventory value, and last transaction date.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends an Inventory Transactions audit event to `metadata/workflow_operations.json`.
- Operational transaction headers persist to `data/erp/inventory_transactions.csv`.
- Operational transaction lines persist to `data/erp/inventory_transaction_lines.csv`.
- Posted transactions derive stock balances.
- Draft and Voided transactions do not affect stock balances.
- Reusable helpers expose current stock balance, stock availability, transaction history, and standard-cost valuation input for future workflows.

Validation and transition behavior:

- Transaction number is required and unique.
- Transaction type supports Receipt, Issue, Transfer, and Adjustment.
- Status supports Draft, Posted, and Voided.
- Transaction date and at least one line are required.
- Lines require existing Active inventory-tracked items.
- Lines require Active warehouse references where the transaction type requires source or destination.
- Quantity must be greater than zero.
- Unit cost must be greater than or equal to zero and defaults from Item Master standard cost when blank.
- Total cost equals quantity multiplied by unit cost.
- Receipt requires destination warehouse.
- Issue requires source warehouse.
- Transfer requires source and destination warehouses, and they cannot be the same.
- Adjustment requires reason code and an Increase or Decrease movement direction.
- Issue, Transfer, and Decrease Adjustment reject insufficient stock unless the source warehouse allows negative stock.
- Draft transactions can be edited or posted.
- Posted transactions can be voided but are otherwise immutable.
- Voided transactions are immutable.
- Preview paths do not mutate transaction, line, stock balance, or audit data.

Explicitly still pending:

- Receiving does not automatically create inventory transactions.
- Inventory valuation reporting, implemented later in ERP-06-04, and automated General Ledger inventory journals.
- Reservations, allocations, and lot/batch/serial tracking.
- Audit Log read/filter API.

## ERP-06-03 Inventory Cycle Counts Status

ERP-06-03 added Inventory Cycle Counts with variance approval and controlled adjustment posting.

Implemented behavior:

- Inventory page renders a Cycle Counts section alongside Inventory Transactions, Stock Balances, Item Master, and Warehouses.
- Cycle Count table shows count number, warehouse, date, line count, variance quantity/value, adjustment linkage, status, and valid actions.
- Create and Draft edit modals support count header fields, warehouse selection, item lines, counted quantities, variance reasons, validation display, preview, and confirmed commit.
- Counting counts can accept result entry through a modal line grid.
- Action modals support start, submit, approve, reject, post adjustments, and cancel.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Cycle Counts audit event to `metadata/workflow_operations.json`.
- Operational count headers persist to `data/erp/cycle_counts.csv`.
- Operational count lines persist to `data/erp/cycle_count_lines.csv`.
- System quantities derive from posted stock balances at create/start time.
- Approved variance posting creates a posted Inventory Transaction of type Adjustment when variances exist.
- Zero-variance approved counts can post without adjustment transaction creation.
- Helper surfaces expose cycle count variance history, open cycle count summary, and posted adjustment linkage summary.

Validation and transition behavior:

- Count number is required and unique.
- Count type supports Cycle, Full, Spot, and ABC.
- Status supports Draft, Counting, Pending Review, Approved, Posted, Rejected, and Canceled.
- Warehouse is required, must exist, and must be Active.
- Lines require existing Active inventory-tracked items.
- Duplicate item lines for the same warehouse are rejected.
- Counted quantity can be blank in Draft or Counting, but is required before submit.
- Counted quantity cannot be negative.
- Variance quantity equals counted quantity minus system quantity.
- Variance value equals variance quantity multiplied by unit cost.
- Variance reason code is required for non-zero variance.
- Draft counts can start or cancel.
- Counting counts can submit or cancel.
- Pending Review counts can approve or reject.
- Approved counts can post adjustments.
- Rejected counts can cancel; recount back to Counting is future work.
- Posted and Canceled counts are immutable.
- Preview paths do not mutate cycle count, inventory transaction, stock balance, or audit data.

## ERP-06-04 Inventory Valuation Status

ERP-06-04 added a read-only Inventory Valuation report.

Implemented behavior:

- Financial Reporting page renders Inventory Valuation alongside Trial Balance.
- Inventory page Stock Balances panel links to the Inventory Valuation report.
- `GET /api/erp/reports/inventory-valuation` returns a read-only report with filters and totals.
- Report rows are derived from Posted inventory transaction lines only.
- Draft and Voided inventory transactions are excluded.
- Receipt, Issue, Transfer, and Adjustment transaction effects follow the Inventory Transaction stock-balance rules.
- Cycle Count effects are included through posted Inventory Transaction Adjustment records created by the Cycle Counts workflow.
- Item Master Standard Cost is the valuation basis for this report.
- Missing or invalid Standard Cost is surfaced with `has_missing_cost`, `missing_cost_count`, and a valuation note.
- Report GET calls do not append `metadata/workflow_operations.json` events.

Supported filters:

- `as_of_date`
- `item_id`
- `item_number`
- `warehouse_id`
- `warehouse_code`
- `category`
- `item_type`
- `valuation_method`
- `include_zero_quantity`

Explicitly not implemented:

- FIFO or Average Cost operational costing.
- Automatic Procurement Receiving inventory movement integration.
- General Ledger inventory posting or valuation journal entries.
- CSV export for Inventory Valuation.

## ERP-07-01 Accounts Receivable Customer Management Status

ERP-07-01 added the first Accounts Receivable operational workflow.

Implemented behavior:

- Accounts Receivable page renders a Customer Management section instead of a placeholder.
- Customer table shows customer number, name, type, payment terms, currency, credit limit, invoice eligibility, credit hold state, status, updated timestamp, and valid actions.
- Create and edit modals support customer identity, payment terms, currency, credit limit, billing address, shipping address, contact fields, validation display, preview, and confirmed commit.
- Status action modals support Active, Credit Hold, Blocked, and Inactive transitions where valid.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Customer Management audit event to `metadata/workflow_operations.json`.
- Operational customer records persist to `data/erp/customers.csv`.
- Active customers are invoice eligible for AR invoice workflows.
- Credit Hold helper identifies customers blocked from future invoice posting without override.
- Customer balance helper remains a zero-balance scaffold while AR Invoice and Cash Receipt helpers expose posted open balances and unapplied cash after ERP-07-03.

Validation and transition behavior:

- Customer number is required and unique.
- Customer name, customer type, payment terms, default currency, and billing country are required.
- Default currency is normalized to uppercase three-letter currency format.
- Credit limit must be valid and greater than or equal to zero.
- Contact email must be valid when supplied.
- Status supports Draft, Active, Credit Hold, Blocked, and Inactive.
- Draft can move to Active or Inactive.
- Active can move to Credit Hold, Blocked, or Inactive.
- Credit Hold can move to Active, Blocked, or Inactive.
- Blocked can move to Credit Hold or Inactive.
- Inactive-to-Active requires a future explicit reactivation workflow and is rejected.
- Preview paths do not mutate customer or audit data.

Explicitly not implemented:

- AR invoices, approval, posting, voiding, and customer balance updates, implemented later in ERP-07-02.
- Cash receipts or cash application, implemented later in ERP-07-03.
- AR aging, implemented later in ERP-07-04; statements, collections, and credit override workflow remain future work.
- GL posting for AR subledger activity.

## ERP-07-02 Accounts Receivable AR Invoices Status

ERP-07-02 added the first Accounts Receivable document workflow.

Implemented behavior:

- Accounts Receivable page renders an AR Invoices section alongside Customer Management.
- AR invoice table shows invoice number, customer, invoice/due dates, total, open amount, approval status, payment status, workflow status, and valid actions.
- Create and Draft edit modals support customer selection, invoice header fields, line-entry grid, live subtotal/tax/shipping/discount/total/open display, validation display, preview, and confirmed commit.
- Action modals support submit, approve, reject, post, and void transitions where valid.
- Credit Hold customer warning and posting override reason controls are exposed in the modal.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends an AR Invoices audit event to `metadata/workflow_operations.json`.
- Operational invoice headers persist to `data/erp/ar_invoices.csv`.
- Operational invoice lines persist to `data/erp/ar_invoice_lines.csv`.
- Operational invoice accounting distributions persist to `data/erp/ar_invoice_distributions.csv`.
- Posting validates Open fiscal periods through the Fiscal Periods helper.
- Line revenue account codes are optional, but supplied codes validate against Active posting Chart of Accounts records.
- Reusable helper surfaces expose open invoice balance, customer open balance, cash receipt application eligibility, and AR aging input records for Cash Receipts and ERP-07-04 AR Aging.

Validation and transition behavior:

- Invoice number is required and unique.
- Customer is required, must exist, and must be Active for invoice creation.
- Credit Hold customers cannot be posted unless a credit-hold override and reason are supplied.
- Draft, Blocked, and Inactive customers are rejected.
- Invoice date and due date are required; due date cannot be before invoice date.
- Currency is normalized to uppercase three-letter format.
- At least one invoice line is required.
- Quantity must be greater than zero.
- Unit price, tax, shipping, and discount must be greater than or equal to zero.
- Line amount equals quantity multiplied by unit price.
- Subtotal equals line totals; total equals subtotal plus tax and shipping minus discount.
- Draft invoices can be edited, submitted, or voided.
- Pending Approval invoices can be approved or rejected.
- Approved invoices can be posted.
- Rejected invoices can be voided; rejected-to-Draft resubmission is a future workflow.
- Posted and Voided invoices are immutable.
- Posted invoices with open unpaid balances feed Cash Receipts and ERP-07-04 AR Aging helpers.
- Preview paths do not mutate AR invoice header, line, distribution, or audit data.

Explicitly not implemented:

- Cash receipt entry or application, implemented later in ERP-07-03.
- AR aging report UI/API beyond helper inputs, implemented later in ERP-07-04.
- Customer statements, collections, credit memo/reversal workflow, and automated GL journal creation for AR invoice posting.

## ERP-07-03 Accounts Receivable Cash Receipts Status

ERP-07-03 added the first Accounts Receivable cash application workflow.

Implemented behavior:

- Accounts Receivable page renders a Cash Receipts section alongside Customer Management and AR Invoices.
- Cash receipt table shows receipt number, customer, receipt/posting dates, payment method/reference, receipt amount, applied amount, unapplied amount, workflow status, updated timestamp, and valid actions.
- Create and Draft edit modals support customer selection, receipt header fields, payment method/reference, eligible Posted AR invoice selection, application grid, live applied/unapplied totals, validation display, preview, and confirmed commit.
- Action modals support post and void transitions where valid.
- Draft receipts persist without mutating AR invoice balances.
- Posting commits validate an Open fiscal period, update selected AR invoice `open_amount`, and set payment status to `Partially Paid` or `Paid`.
- Void commits restore invoice open amount and payment status when the current invoice balance matches the posted application state.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Cash Receipts audit event to `metadata/workflow_operations.json`.
- Operational receipt headers persist to `data/erp/cash_receipts.csv`.
- Operational receipt applications persist to `data/erp/cash_receipt_applications.csv`.
- Reusable helper surfaces expose posted receipt history, unapplied cash, customer balance reporting, and adjusted AR aging inputs.

Validation and transition behavior:

- Receipt number is required and unique.
- Customer is required, must exist, and must be Active.
- Receipt date is required.
- Posting requires posting date and period ID; the date must resolve to the selected Open fiscal period.
- ACH, Check, Wire, Card, and Electronic methods require a payment reference.
- Currency is normalized to uppercase three-letter format.
- Receipt amount must be greater than zero.
- Application lines are optional for fully unapplied cash.
- Application lines must reference Posted AR invoices for the same customer and currency.
- Application amount must be greater than zero and cannot exceed invoice open amount.
- Discount and writeoff amounts must be greater than or equal to zero.
- Invoice open amount after application equals open amount before minus application, discount, and writeoff.
- Applied amount is the sum of cash application amounts only; discounts and writeoffs reduce invoice balance but do not consume receipt cash.
- Unapplied amount equals receipt amount minus applied cash and cannot be negative.
- Draft receipts can be edited, applied, or posted.
- Posted receipts are immutable except void.
- Voided receipts are immutable.
- Preview paths do not mutate cash receipt, application, AR invoice, or audit data.

Explicitly not implemented:

- AR aging report UI/API beyond adjusted helper inputs, implemented later in ERP-07-04.
- Customer statements, collections, credit memo/reversal workflow, and automated GL journal creation for cash receipt posting.
- Bank reconciliation, bank deposit matching, and Cash Management ledger posting.

## ERP-07-04 Accounts Receivable Reporting Status

ERP-07-04 added read-only AR Aging and Customer Balance reports.

Implemented:

- `app/backend/erp_ar_reports.py` service.
- `GET /api/erp/reports/ar-aging`.
- `GET /api/erp/reports/customer-balances`.
- Financial Reporting page sections for AR Aging and Customer Balances alongside Trial Balance and Inventory Valuation.
- Accounts Receivable page link to Financial Reporting AR reports.
- Posted AR invoices only; Draft, Pending Approval, Approved, Rejected, and Voided invoices are excluded.
- Paid zero-open invoices are excluded by default and included only when `include_zero_balance=true`.
- Current open amounts and payment statuses reflect Cash Receipt application effects through committed AR invoice balances.
- Voided cash receipts do not reduce AR balances; unapplied Posted cash is shown separately when requested.
- Aging buckets: Current, 1-30, 31-60, 61-90, and Over 90.
- Customer Balance net balance equals open AR less unapplied cash when unapplied cash is included.
- Multi-currency totals are grouped by currency and not silently mixed.
- GET report calls do not mutate CSV data and do not append workflow operation audit events.

Explicitly not implemented:

- Collections workflows.
- Customer statement generation.
- Cash Management bank reconciliation, implemented later in ERP-11-02.
- Posted depreciation reversal and fixed asset lifecycle reversal; Financial Close Dashboard was implemented later in ERP-09-03.
- CSV export; this remains a near-term reporting follow-up.

## ERP-08-01 Fixed Assets Asset Register and Acquisition Status

ERP-08-01 added the first Fixed Assets operational workflow.

Implemented behavior:

- Fixed Assets page renders an Asset Register with empty state, status badges, capitalization status badges, create/edit/capitalize/status actions, accounting impact preview, depreciation readiness indicators, validation display, and confirmed commit controls.
- `data/erp/fixed_assets.csv` stores committed Fixed Assets records.
- `app/backend/erp_fixed_assets.py` provides the Fixed Assets service.
- List/detail routes expose `GET /api/erp/fa/fixed-assets` and `GET /api/erp/fa/fixed-assets/{asset_id}`.
- Preview and commit routes support create, Draft update, capitalization/activation, and controlled status changes.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Fixed Assets audit event to `metadata/workflow_operations.json`.
- Supplied GL account codes validate through Chart of Accounts and must reference Active posting accounts.
- Capitalization validates required placed-in-service data for depreciable assets and requires an Open fiscal period when posting date and period are supplied.
- Book value fields initialize acquisition cost, salvage value, depreciable basis, accumulated depreciation, and net book value for future depreciation schedules.
- Helper surfaces expose depreciable asset eligibility, Active asset lookup, asset book value, and asset register reporting inputs.

ERP-08-01 validation:

- Asset number is required and unique.
- Asset name, asset category, asset type, acquisition date, depreciation method, acquisition cost, salvage value, and useful life rules are validated.
- Acquisition cost and salvage value must be greater than or equal to zero; salvage value cannot exceed acquisition cost.
- Depreciable basis equals acquisition cost minus salvage value.
- Useful life months are required and positive when depreciation method is not `None`.
- Supported asset types are Equipment, Vehicle, Furniture, Building, Leasehold Improvement, Software, and Other.
- Supported depreciation methods are Straight Line and None.
- Supported capitalization statuses are Draft, Capitalized, and Not Capitalized.
- Supported asset statuses are Draft, Active, Impaired, Retired, and Disposed.
- Draft assets may be edited; Active assets require controlled follow-up workflows for edits; Retired and Disposed assets are immutable.
- Draft assets activate only through the capitalization workflow; Disposed is controlled by the ERP-08-03 disposal workflow.
- Preview paths do not mutate `data/erp/fixed_assets.csv` or workflow audit files.

Explicitly not implemented in ERP-08-01:

- Depreciation schedule generation and posting, implemented later in ERP-08-02.
- Depreciation journal posting.
- Automated GL journal entry creation for acquisition or capitalization.
- Asset transfer workflow, implemented later in ERP-08-03.
- Asset disposal workflow, implemented later in ERP-08-03.
- Impairment accounting.
- Fixed asset close checks.

## ERP-08-02 Fixed Assets Depreciation Schedules and Posting Status

ERP-08-02 added Fixed Assets Depreciation Schedules and Depreciation Posting.

Implemented behavior:

- Fixed Assets page renders a Depreciation Schedules section alongside the Asset Register.
- Asset Register table now shows accumulated depreciation, net book value, depreciation readiness, and latest schedule status.
- `data/erp/depreciation_schedules.csv` stores depreciation schedule headers.
- `data/erp/depreciation_schedule_lines.csv` stores generated monthly line records.
- `app/backend/erp_depreciation.py` provides the depreciation workflow service.
- List/detail routes expose `GET /api/erp/fa/depreciation-schedules` and `GET /api/erp/fa/depreciation-schedules/{depreciation_schedule_id}`.
- Preview and commit routes support Straight Line schedule generation, Draft update, submit, approve, reject, post, and void for Draft/Rejected schedules.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends a Fixed Assets Depreciation audit event to `metadata/workflow_operations.json`.
- Posting validates Open Fiscal Period eligibility and Active posting depreciation GL account codes.
- Posting updates fixed asset accumulated depreciation and net book value and marks schedule lines Posted.
- Helper surfaces expose depreciation forecast, posted depreciation by asset, fixed asset net book value, and fixed asset close readiness.

ERP-08-02 validation:

- Schedule number is required and unique.
- Asset ID or asset number is required, and the asset must exist.
- Asset must be Active, Capitalized, and depreciable.
- Depreciation method must be Straight Line for schedule generation.
- Useful life, acquisition cost, salvage value, depreciable basis, and depreciation start date are validated.
- Depreciation start date cannot be before placed-in-service date.
- Generated lines do not exceed useful life months, and final line adjusts rounding to remaining depreciable basis.
- Draft schedules may be edited or submitted; Pending Approval schedules may be approved or rejected; Approved schedules may be posted; Draft and Rejected schedules may be voided.
- Posted and Voided schedules are immutable.
- Preview paths do not mutate schedule, line, fixed asset, or audit files.

Explicitly not implemented in ERP-08-02:

- Automated General Ledger journal entry creation for depreciation posting.
- Posted depreciation reversal.
- Asset transfer workflow, implemented later in ERP-08-03.
- Asset disposal workflow, implemented later in ERP-08-03.
- Impairment accounting.
- Financial Close Dashboard, implemented later in ERP-09-03.

## ERP-08-03 Fixed Assets Transfer and Disposal Status

ERP-08-03 added controlled asset movement and disposal lifecycle workflows.

Implemented behavior:

- Fixed Assets page renders Asset Transfers and Asset Disposals sections alongside Asset Register and Depreciation Schedules.
- `data/erp/fixed_asset_transfers.csv` stores transfer workflow records.
- `data/erp/fixed_asset_disposals.csv` stores disposal workflow records.
- `app/backend/erp_fixed_asset_lifecycle.py` provides transfer and disposal services.
- List/detail routes expose `GET /api/erp/fa/fixed-asset-transfers`, `GET /api/erp/fa/fixed-asset-transfers/{fixed_asset_transfer_id}`, `GET /api/erp/fa/fixed-asset-disposals`, and `GET /api/erp/fa/fixed-asset-disposals/{fixed_asset_disposal_id}`.
- Preview and commit routes support create, Draft update, submit, approve, reject, post, and void actions for transfers and disposals.
- Commit endpoints require `X-Confirm-Generation: true`.
- Transfer posting updates fixed asset location, department, and custodian.
- Disposal posting calculates gain/loss from current book value, marks the asset Disposed, sets active net book value to zero, and preserves disposal book-value details.
- Disposal posting validates Open Fiscal Period eligibility and validates supplied disposal GL account codes through Chart of Accounts.
- Every commit appends a Fixed Assets transfer or disposal audit event to `metadata/workflow_operations.json`.
- Helper surfaces expose transfer history, disposal history, disposed asset register, lifecycle history, and close readiness inputs for pending approved lifecycle records.

ERP-08-03 validation:

- Transfer and disposal numbers are required and unique.
- Asset ID or asset number is required, and the asset must exist.
- Assets must be Active and Capitalized.
- Retired and Disposed assets cannot be transferred or disposed again.
- Transfers require a transfer date, reason code, and at least one changed location, department, or custodian.
- Disposals require disposal date and disposal method; proceeds and costs must be numeric and non-negative.
- Disposal gain/loss equals proceeds minus costs minus net book value before disposal.
- Disposal posting requires an Open fiscal period and blocks Approved but unposted depreciation schedules for the asset.
- Draft records may be edited; Pending Approval records may be approved or rejected; Approved records may be posted; Draft and Rejected records may be voided.
- Posted and Voided lifecycle records are immutable.
- Preview paths do not mutate transfer, disposal, fixed asset, or audit files.

Explicitly not implemented in ERP-08-03:

- Source-linked GL journal creation for disposal accounting.
- Posted transfer reversal.
- Posted disposal reversal.
- Impairment accounting.
- Financial Close Dashboard, implemented later in ERP-09-03.

## ERP-08-04 Fixed Assets Reporting Status

ERP-08-04 added read-only Fixed Assets reporting over committed Fixed Assets data.

Implemented behavior:

- Financial Reporting page renders Fixed Asset Register, Depreciation Forecast, and Disposal Register sections alongside Trial Balance, Inventory Valuation, AR Aging, and Customer Balances.
- `app/backend/erp_fixed_asset_reports.py` provides the read-only report service.
- Report routes expose `GET /api/erp/reports/fixed-asset-register`, `GET /api/erp/reports/depreciation-forecast`, and `GET /api/erp/reports/fixed-asset-disposals`.
- Fixed Asset Register reads committed assets, posted depreciation effects, latest posted transfer dates, and posted disposal context.
- Depreciation Forecast reads committed Active/Capitalized depreciable assets and posted depreciation to project remaining depreciation without creating schedules.
- Disposal Register reads fixed asset disposal workflow records and separates Posted counts from Draft, Pending Approval, Approved, Rejected, and Voided records.
- Fixed Assets page includes a lightweight link to the Fixed Assets report sections.

ERP-08-04 validation:

- Empty report endpoints return HTTP 200 with clean empty payloads and do not create CSV files.
- Fixed Asset Register includes Active Capitalized assets by default, excludes Disposed/Retired assets unless requested, reflects posted depreciation, reflects latest transfer dimensions, supports filters, and calculates totals.
- Depreciation Forecast excludes non-depreciable, Disposed, and Retired assets by default; calculates remaining depreciable amount and forecast depreciation; supports filters; and does not mutate source CSV data.
- Disposal Register includes posted and non-posted disposal workflow records, supports status/approval/date/category/location/method filters, and calculates gain/loss totals.
- Report GET calls do not append workflow audit events.

Explicitly not implemented in ERP-08-04:

- CSV export for Fixed Asset reports.
- Impairment accounting.
- Financial Close Dashboard, implemented later in ERP-09-03.
- Source-linked GL journal creation for disposal accounting.
- Posted depreciation, transfer, or disposal reversal.
- Enterprise RBAC hardening, implemented later in ERP-10-02.

## ERP-09-01 Accounts Payable Reporting Status

ERP-09-01 added read-only Accounts Payable reporting over committed AP invoice and payment-run data.

Implemented behavior:

- Financial Reporting page renders AP Aging and Vendor Balances sections alongside Trial Balance, Inventory Valuation, AR Aging, Customer Balances, and Fixed Asset reports.
- Accounts Payable page includes a lightweight link to the AP report sections.
- `app/backend/erp_ap_reports.py` provides the read-only AP report service.
- Report routes expose `GET /api/erp/reports/ap-aging` and `GET /api/erp/reports/vendor-balances`.
- AP Aging reads Posted AP invoices only, excludes Draft/Pending Match/Match Exception/Pending Approval/Approved/Rejected/Voided invoices, ages open payable balances, and shows scheduled and paid payment effects separately.
- Vendor Balances aggregate open AP by vendor and currency with scheduled payment visibility, vendor status, payment terms, hold/blocked state, and payment eligibility.
- Payment Scheduled invoices remain open until a Paid payment run reduces the balance; Voided or Canceled payment runs do not reduce open AP.
- Totals are grouped by currency through `totals_by_currency`; top-level money totals are populated only for single-currency result sets.

ERP-09-01 validation:

- Empty AP Aging and Vendor Balance endpoints return HTTP 200 with clean empty payloads and do not create CSV files.
- Non-Posted AP invoice statuses are excluded; Posted unpaid invoices are included.
- Paid zero-open invoices are excluded by default and included when `include_zero_balance=true`.
- Scheduled, Paid, Voided, and Canceled payment run effects are covered in `tests/test_erp_ap_reports.py`.
- Aging buckets, vendor balances, vendor/status/currency/as-of/payment-status filters, multi-currency totals, helper surfaces, report immutability, and no-audit behavior are covered in `tests/test_erp_ap_reports.py`.

Explicitly not implemented in ERP-09-01:

- CSV export for AP reports.
- Cash Management, payment file generation, bank reconciliation, and automated payment journals.
- Financial Close Dashboard, implemented later in ERP-09-03.
- Enterprise RBAC hardening, implemented later in ERP-10-02.

## ERP-09-02 General Ledger Reporting Status

ERP-09-02 added read-only General Ledger detail and register reporting over committed GL journal data.

Implemented behavior:

- Financial Reporting page renders GL Detail and Journal Register sections alongside Trial Balance, Inventory Valuation, AP Aging, Vendor Balances, AR Aging, Customer Balances, and Fixed Asset reports.
- General Ledger page Journal Control panel links users to the broader GL report set.
- `app/backend/erp_gl_reports.py` provides the read-only GL reporting service.
- Report routes expose `GET /api/erp/reports/gl-detail` and `GET /api/erp/reports/journal-register`.
- GL Detail reads journal headers, journal lines, Chart of Accounts, and Fiscal Periods. Posted journals are the default ledger basis.
- Journal Register reads journal headers and line counts across Draft, Pending Approval, Approved, Rejected, Posted, and Voided statuses by default.
- GL Detail filters include fiscal year, fiscal period, posting date range, account code, account type, department, project, source, journal status, journal number, creator, approver, poster, and optional `include_unposted=true`.
- Journal Register filters include fiscal year, fiscal period, journal date range, source, journal status, journal number, creator, approver, and poster.

ERP-09-02 calculation and audit rules:

- GL Detail excludes Draft, Pending Approval, Approved, Rejected, and Voided journals by default.
- `include_unposted=true` includes unposted rows, exposes each row's `journal_status`, and sets `report_basis` to `posted_and_unposted_journals`.
- GL Detail date filters use `posting_date`.
- Journal Register date filters use `journal_date` as the document basis and include all statuses by default.
- Posted GL Detail totals reconcile to Trial Balance source data.
- Voided journals do not contribute to posted ledger totals.
- Report GET calls are read-only, do not create missing CSV files, do not mutate CSV data, and do not append workflow operation audit events.
- CSV export remains a near-term reporting follow-up.

ERP-09-02 validation:

- Empty GL Detail and Journal Register endpoints return HTTP 200 with clean empty report payloads.
- GL Detail posted-only default, include-unposted basis, posting-date filters, dimension filters, Trial Balance reconciliation, and read-only/no-audit behavior are covered in `tests/test_erp_gl_reports.py`.
- Journal Register all-status default, status counts, actor/status/journal-number filters, totals, and read-only/no-audit behavior are covered in `tests/test_erp_gl_reports.py`.

Explicitly not implemented in ERP-09-02:

- CSV export for GL reports.
- Posted journal reversal workflow.
- Financial Close Dashboard, implemented later in ERP-09-03.
- Cash Management, payment file generation, bank reconciliation, and automated payment journals.
- Enterprise RBAC hardening, implemented later in ERP-10-02.

## ERP-09-03 Financial Close Status

ERP-09-03 added the first Financial Close dashboard and Period Close workflow.

Implemented behavior:

- Financial Reporting page renders a Financial Close Dashboard above the existing report panels.
- `data/erp/financial_close_runs.csv` stores committed readiness, Soft Close, and Final Close run records.
- `data/erp/financial_close_check_results.csv` stores committed module-by-module close check evidence.
- `app/backend/erp_financial_close.py` provides close readiness, Soft Close, Final Close, close evidence, subledger summary, and closed-period posting guard helper surfaces.
- Dashboard/list/detail routes expose `GET /api/erp/financial-close/dashboard`, `GET /api/erp/financial-close/runs`, and `GET /api/erp/financial-close/runs/{close_run_id}`.
- Preview and commit routes support readiness checks, Soft Close, and Final Close.
- Commit endpoints require `X-Confirm-Generation: true`.
- Readiness commits write close run/check records without changing Fiscal Period status.
- Soft Close commits require no hard blockers and transition an Open Fiscal Period to Soft Closed through the existing Fiscal Period workflow.
- Final Close commits require no hard blockers and transition a Soft Closed Fiscal Period to Closed through the existing Fiscal Period workflow.
- Every close commit appends a Financial Close audit event to `metadata/workflow_operations.json`.
- General Ledger, Accounts Payable, Accounts Receivable, Inventory, and Fixed Assets pages include lightweight links to the close dashboard.

ERP-09-03 validation:

- Preview paths do not mutate close run/check, fiscal period, or audit files.
- Missing confirmation header is rejected for commit endpoints.
- Readiness commits write close run and check result CSV records and append audit events.
- General Ledger, AP, AR, Inventory, and Fixed Assets blockers/warnings are covered in `tests/test_erp_financial_close.py`.
- Soft Close preview is non-mutating; commit updates period status to Soft Closed and appends audit.
- Final Close preview is non-mutating; commit updates period status to Closed and appends audit.
- Final Close is blocked when hard blockers exist.
- Closed fiscal periods reject future journal posting through the existing journal posting-period guard.
- Invalid close status transitions are rejected.
- Close evidence helper returns committed check summaries.

Explicitly not implemented in ERP-09-03:

- Reopen close workflow; this remains a future controlled lifecycle action.
- Financial Statements, implemented later in ERP-09-04.
- Budget vs actual.
- Cash Management, implemented later in ERP-11-01, and Bank Reconciliation, implemented later in ERP-11-02.
- Enterprise RBAC hardening, implemented later in ERP-10-02.

## ERP-09-04 Financial Statement Reporting Status

ERP-09-04 added read-only Income Statement and Balance Sheet reporting over committed General Ledger activity.

Implemented behavior:

- Financial Reporting page renders Income Statement and Balance Sheet sections alongside the close dashboard and existing report panels.
- `app/backend/erp_financial_statements.py` provides the read-only financial statement reporting service.
- Report routes expose `GET /api/erp/reports/income-statement` and `GET /api/erp/reports/balance-sheet`.
- Income Statement reads Chart of Accounts, Fiscal Periods, Posted Journal Entries, and Journal Entry Lines for revenue and expense activity.
- Balance Sheet reads cumulative asset, liability, equity, and income activity through the selected period/as-of cutoff.
- Financial close period status and latest close run status are surfaced in report basis metadata when a period is selected.
- General Ledger page includes a lightweight Financial Statements link through Financial Reporting.
- Report GET calls do not create CSV files, mutate source CSV data, or append workflow audit events.

ERP-09-04 validation:

- Empty Income Statement and Balance Sheet endpoints return clean HTTP 200 reports.
- Income Statement includes Posted revenue/expense lines and excludes Draft, Pending Approval, Approved, Rejected, and Voided journals by default.
- Revenue, expense, net income, fiscal period/date/YTD filters, account type filters, and department/project filters are covered in `tests/test_erp_financial_statements.py`.
- Balance Sheet includes Posted asset, liability, and equity lines, excludes unposted/voided journals by default, calculates liabilities plus equity plus current-period net income, and returns balanced state.
- Closed-period report basis and read-only/no-audit behavior are covered in `tests/test_erp_financial_statements.py`.

Explicitly not implemented in ERP-09-04:

- Cash Flow Statement, implemented later in ERP-09-05.
- Budget vs actual.
- Cash Management, implemented later in ERP-11-01, and Bank Reconciliation, implemented later in ERP-11-02.
- Enterprise RBAC hardening, implemented later in ERP-10-02.

## ERP-09-05 Cash Flow Statement Reporting Status

ERP-09-05 added read-only Cash Flow Statement reporting over committed General Ledger cash-account activity.

Implemented behavior:

- Financial Reporting page renders a Cash Flow Statement section alongside Income Statement, Balance Sheet, close dashboard, and existing report panels.
- `GET /api/erp/reports/cash-flow-statement`.
- `data/erp/financial_statement_mappings.json` provides a configurable statement mapping scaffold for cash accounts and operating/investing/financing classification.
- Report reads Chart of Accounts, Fiscal Periods, Posted Journal Entries, Journal Entry Lines, and Financial Close metadata.
- Beginning cash, ending cash, period cash activity, operating/investing/financing/unclassified cash flow, net change in cash, calculated ending cash, and reconciliation difference are surfaced.
- Internal cash-to-cash transfers are surfaced with zero report net cash flow so they do not inflate operating, investing, or financing totals.
- General Ledger and Financial Close/Report Controls cards include lightweight Cash Flow Statement references.
- Report GET calls do not create CSV files, mutate source CSV data, or append workflow audit events.

ERP-09-05 validation:

- Empty endpoint, missing cash mapping, Posted-only default, excluded Draft/Pending Approval/Approved/Rejected/Voided journals, cash debit/credit signs, beginning/ending cash, net change, reconciliation, operating/investing/financing/unclassified classification, internal transfers, filters, closed-period basis, and read-only/no-audit behavior are covered in `tests/test_erp_financial_statements.py`.

Explicitly not implemented in ERP-09-05:

- Cash Management and bank account master data, implemented later in ERP-11-01; Bank Reconciliation implemented later in ERP-11-02; payment files remain future work.
- Budget vs actual reporting, implemented later in ERP-12-01.
- Enterprise RBAC hardening, implemented later in ERP-10-02.

## ERP-10-01 Administration Configuration Status

ERP-10-01 added the shared ERP Administration configuration foundation.

Implemented behavior:

- ERP Administration page renders sections for Approval Rules, Payment Terms, Tax Codes, Numbering Sequences, Reason Codes, Posting Rules, Currencies, and Module Settings.
- Each section has a table, empty state, create action, edit action, status actions, validation display, preview summary, and confirmed commit controls.
- `app/backend/erp_admin_config.py` provides the shared Administration configuration service.
- List routes expose `GET /api/erp/admin/config` plus one GET endpoint for each configuration area.
- Preview and commit routes support create, update, and status changes through generic `config_area` paths.
- Commit endpoints require `X-Confirm-Generation: true`.
- Every commit appends an audit event with module `ERP`, domain `Administration`, workflow `ERP Configuration`, and a configuration-specific record type.
- CSV-backed catalogs persist under `data/erp`; module settings persist to `data/erp/module_settings.json`.
- Helper surfaces expose active payment terms, tax codes, currencies, reason codes, posting rules, approval rules by amount, module settings, and numbering sequence previews for future workflow integration.

ERP-10-01 validation:

- Preview paths do not create or mutate configuration files.
- Duplicate configuration codes are rejected.
- Draft, Active, Inactive, and Retired statuses are supported with explicit transition validation.
- Currency codes normalize to uppercase and must be three letters.
- Numeric threshold, tax, discount, due-day, numbering, and decimal-place fields must be nonnegative numeric values.
- Posting rules validate supplied debit and credit account codes against Active posting Chart of Accounts rows.
- Module settings enforce uniqueness by module and setting key.
- Active-only helper surfaces exclude Retired configuration records.

Explicitly not implemented in ERP-10-01:

- RBAC or role-aware action enforcement, implemented later in ERP-10-02.
- Audit log read/filter API, implemented later in ERP-10-02.
- Retrofitting existing AP, AR, Procurement, Inventory, Fixed Assets, or Financial Reporting workflows to consume the new configuration helpers.
- Cash Management, implemented later in ERP-11-01; Bank Reconciliation, implemented later in ERP-11-02; Budget workflows.

## ERP-10-02 RBAC and Audit Log Status

ERP-10-02 added enterprise role gates and audit-log browsing.

Implemented behavior:

- `app/backend/erp_rbac.py` maps ERP request paths to scoped permissions.
- `data/erp/rbac_matrix.json` records the baseline role/permission model.
- Missing `X-ERP-User` and `X-ERP-Role` headers default to `system.local` and `System Admin`.
- ERP commit/action routes for Administration, GL, AP, AR, Procurement, Inventory, Fixed Assets, and Financial Close are checked before workflow handlers run.
- `app/backend/erp_audit_log.py` reads `metadata/workflow_operations.json` without appending events.
- `GET /api/erp/admin/audit-log` supports filters for module, domain, workflow, action, record type/id, actor, date range, confirmation, and status before/after.
- Future guarded commit audit events include role, permission checked, and authorization result when available.
- ERP Administration shows a read-only role matrix and local role context controls.
- Audit Log page displays filter controls, operation table, confirmation indicator, authorization summary, empty state, and error state.

ERP-10-02 validation:

- Preview/read paths remain non-mutating.
- Unauthorized roles receive HTTP 403 with a clear permission message.
- Auditor remains read-only for reports and audit log.
- Domain roles are constrained to their own commit scopes.
- Audit Log filters do not mutate or append to `metadata/workflow_operations.json`.

## ERP-10-03 Analytics Readiness Status

ERP-10-03 added read-only analytics readiness and data-quality views.

Implemented behavior:

- `app/backend/erp_analytics.py` reads committed ERP files and `metadata/workflow_operations.json` without mutating either source.
- `data/erp/analytics_event_taxonomy.json` defines GL, AP, Procurement, Inventory, AR, Fixed Assets, Financial Close, Administration, and Reporting subject areas.
- Analytics APIs return event taxonomy, normalized workflow events, workflow summary counts, data-quality checks, record lineage, and module coverage scores.
- Older workflow events without role or authorization fields are normalized with `not_recorded` values.
- ERP Administration includes an Analytics Readiness section with summary cards, filters, module coverage, data-quality issues, workflow events, and lineage lookup.

ERP-10-03 validation:

- Analytics endpoints do not append audit events.
- Analytics endpoints do not mutate operational CSV/JSON files.
- Auditor can read analytics endpoints; unknown roles are denied by RBAC.
- Header-only ERP files are clean, while committed records with missing keys, duplicate keys, orphan line rows, missing source metadata, or missing audit references are flagged.

## ERP-11-01 Cash Management Status

ERP-11-01 added the Cash Management foundation.

Implemented behavior:

- Cash Management page renders Bank Accounts, Cash Ledger, and Cash Position sections.
- Bank Accounts workflow supports create, update, and status change with modal preview, confirmed commit, CSV persistence, and audit append.
- Cash Ledger workflow supports create, post, and void with modal preview, confirmed commit, CSV persistence, bank balance refresh, and audit append.
- Cash Position report reads Bank Accounts and Posted Cash Ledger entries without mutating files or appending audit events.
- AP Payment Runs expose Scheduled/Paid obligations as a helper reference; AR Cash Receipts expose unapplied cash as a helper reference.
- Financial Reporting includes Cash Position next to the GL Cash Flow Statement.
- AP, AR, Financial Reporting, and Financial Close Dashboard include lightweight links to Cash Management.
- RBAC gates Cash Management commit, post, and void/reverse actions.
- Analytics readiness includes `bank_account` and `cash_ledger_entry` taxonomy coverage.

ERP-11-01 validation:

- Bank account and cash ledger previews do not mutate CSV data.
- Commit endpoints reject missing `X-Confirm-Generation: true`.
- Bank account commits write `data/erp/bank_accounts.csv` and append audit events.
- Cash ledger commits write `data/erp/cash_ledger_entries.csv` and append audit events.
- Duplicate bank account codes and cash entry numbers are rejected.
- Invalid currency, invalid GL account mappings, closed bank posting, invalid period posting, and repeated posting are rejected.
- Cash Position includes Posted inflows/outflows and excludes Draft and Voided entries.
- Auditor can read Cash Management data while unauthorized mutating commits are denied.

Explicitly not implemented in ERP-11-01:

- Bank reconciliation.
- External bank feeds.
- Payment files or check printing.
- Automated AP/AR-to-cash-ledger posting.
- Budget vs Actual, implemented later in ERP-12-01.
- Forecast vs Budget/Actual, implemented in ERP-12-02.
- New analytics warehouse integration.

## ERP-11-02 Bank Reconciliation Status

ERP-11-02 added the Cash Management Bank Reconciliation workflow.

Implemented behavior:

- Cash Management page renders Bank Statements, Bank Reconciliations, and Bank Reconciliation Status sections alongside Bank Accounts, Cash Ledger, and Cash Position.
- Bank Statements workflow supports create, update draft, submit, and void with modal preview, confirmed commit, CSV persistence, and audit append.
- Bank Reconciliation workflow supports create, update draft, exact/manual match, submit, approve, reject, post, reopen, and void controls.
- Match commits write `data/erp/bank_reconciliation_matches.csv` and update statement-line matched status while leaving cash ledger entries Unreconciled until reconciliation posting.
- Post commits require zero reconciliation difference and mark matched Posted cash ledger entries Reconciled.
- Bank Reconciliation Status reads active bank accounts, submitted statements, posted ledger entries, and reconciliation evidence without mutation or audit append.
- Financial Reporting Cash Position and Financial Close Dashboard link users back to Cash Management reconciliation status/evidence.
- RBAC gates Cash Management reconciliation commits, approval, posting, and reversal actions.
- Analytics readiness includes bank statement and bank reconciliation record coverage.

ERP-11-02 validation:

- Bank statement and bank reconciliation previews do not mutate CSV data.
- Commit endpoints reject missing `X-Confirm-Generation: true`.
- Statement commits write header and line records and append audit events.
- Reconciliation commits write header and match records and append audit events.
- Duplicate statement numbers per bank account, invalid bank accounts, inactive banks, invalid statement dates, invalid line amounts, invalid statements, account mismatches, duplicate matches, and non-Posted/non-Unreconciled ledger matches are rejected.
- Submit, approve, reject, post, reopen, and void transitions update status and audit evidence.
- Bank Reconciliation Status is read-only and non-auditing.
- Auditor can read reconciliation data but cannot commit reconciliation actions; Controller can approve/post.

Explicitly not implemented in ERP-11-02:

- External bank feeds.
- Payment file generation.
- Check printing.
- Automated AP/AR-to-cash-ledger posting.
- Budget vs Actual, implemented later in ERP-12-01.
- New analytics warehouse integration.

## ERP-12-01 Budget Management

ERP-12-01 added the Planning & Analytics Budget Management foundation.

Implemented behavior:

- Budget Management page renders Budget Versions, Budget Lines, and Budget vs Actual sections with modal preview and confirmed commit controls.
- Budget Versions support create, update Draft, submit, approve, reject, activate, lock, and archive workflows.
- Budget Lines support create, update Draft, and void workflows.
- Budget lines validate against Draft budget versions, fiscal periods in the same fiscal year, Active posting Chart of Accounts records, matching currency, numeric amounts, and duplicate version/account/period/department/project combinations.
- Budget vs Actual reads active or selected budget versions and Posted General Ledger journal entries only.
- Budget vs Actual GET calls are read-only, non-mutating, and non-auditing.
- RBAC gates Budget Management commits, approvals, activation/locking, and reject/archive/void actions.
- Analytics readiness includes Budget Versions, Budget Lines, and Budget vs Actual taxonomy coverage.

Explicitly not implemented in ERP-12-01:

- Rolling forecasts.
- Workforce planning integration.
- External BI integration.
- New analytics warehouse integration.

## ERP-12-02 Forecast Management

ERP-12-02 added the Planning & Analytics Forecast Management foundation.

Implemented behavior:

- Forecast Management page renders Forecast Versions, Forecast Lines, Forecast Assumptions, and Forecast vs Budget/Actual sections with modal preview and confirmed commit controls.
- Forecast Versions support create, update Draft, submit, approve, reject, activate, lock, and archive workflows.
- Forecast Lines support create, update Draft, and void workflows with optional driver and assumption fields.
- Forecast Assumptions support create and update workflows for governed planning drivers.
- Forecast lines validate against Draft forecast versions, fiscal periods in the same fiscal year, Active posting Chart of Accounts records, matching currency, numeric amounts, driver value/rate calculations, Active assumptions, and duplicate version/account/period/department/project combinations.
- Forecast vs Budget/Actual reads active or selected forecast versions, selected/baseline/active budget versions, and Posted General Ledger journal entries only.
- Forecast vs Budget/Actual GET calls are read-only, non-mutating, and non-auditing.
- RBAC gates Forecast Management commits, approvals, activation/locking, and reject/archive/void actions.
- Analytics readiness includes Forecast Versions, Forecast Lines, Forecast Assumptions, and Forecast vs Budget/Actual taxonomy coverage.

Explicitly not implemented in ERP-12-02:

- Workforce planning integration.
- External forecasting engines.
- ML forecasting.
- External BI or warehouse integration.
- New analytics warehouse integration.

## ERP-13-01 Subledger Posting Workbench

ERP-13-01 added the General Ledger Subledger Posting Workbench.

Implemented behavior:

- Eligible discovery includes Posted AP Invoices, Paid AP Payment Runs, Posted AR Invoices, Posted Cash Receipts, Posted Cash Ledger Entries, and Posted Fixed Asset Depreciation Schedules when they do not already have a Subledger GL Link.
- Posting run create preview and commit persist run headers, run lines, and posting exceptions without mutating source subledger documents.
- Post preview and commit create one balanced Posted General Ledger journal per ready source document.
- Posting commits write `data/erp/subledger_gl_links.csv` records to prevent duplicate posting.
- Missing posting rules, missing GL accounts, inactive/non-posting accounts, unbalanced previews, and invalid distributions surface as exceptions.
- Hard Error exceptions block posting commits.
- Financial Close readiness includes Subledger Posting warnings for unlinked eligible documents and hard blockers for persisted hard exceptions.
- Subledger Posting Workbench renders eligible documents, runs, exceptions, links, create/post/cancel modals, accounting preview, and validation display.
- Analytics readiness includes General Ledger Subledger Posting records and lineage.

Explicitly not implemented in ERP-13-01:

- Immediate auto-posting from source workflows.
- Inventory Transaction posting.
- Fixed Asset Disposal posting.
- Payment files, bank feeds, warehouse integration, or external accounting integrations.

## ERP-13-02 Subledger Posting Source Extensions

ERP-13-02 extends the existing General Ledger Subledger Posting Workbench rather than adding a parallel posting engine.

Implemented behavior:

- Eligible discovery now includes Posted Inventory Transactions for Receipt, Issue, Adjustment, and Transfer, plus Posted Fixed Asset Disposals.
- Inventory Receipt, Issue, and Adjustment previews create balanced journal previews from item inventory, purchase/clearing, COGS, and adjustment posting accounts.
- Inventory Transfer sources with the same item inventory asset account are documented as No GL Impact and commit as Skipped Subledger GL Links without journal rows.
- Fixed Asset Disposal previews debit accumulated depreciation and cash/receivable proceeds, credit asset cost and disposal costs, and post deterministic gain/loss to the configured gain/loss account.
- Duplicate source prevention rejects already linked Inventory Transaction and Fixed Asset Disposal sources.
- Financial Close readiness summarizes unlinked source documents by source document type, including Inventory Transaction and Fixed Asset Disposal.
- Analytics lineage can read new `subledger_gl_link` records for the extended source types.
- Inventory, Fixed Assets, and Financial Close Dashboard pages include lightweight links to the Subledger Posting Workbench.

Explicitly not implemented in ERP-13-02:

- Auto-posting inside Inventory Transaction or Fixed Asset Disposal source workflows.
- Warehouse-specific clearing, lot/batch/serial costing, FIFO/Average Cost operational costing, and receiving-to-inventory integration.
- Disposal reversal, impairment accounting, posted depreciation reversal, payment files, bank feeds, or external accounting integrations.

## ERP-14-01 Accounting Configuration Diagnostics

ERP-14-01 adds setup diagnostics and posting-rule resolution for Subledger Posting readiness.

Implemented behavior:

- ERP Administration renders an Accounting Configuration Diagnostics section with diagnostic summary cards, coverage table, posting-rule resolver, filters, remediation text, evidence references, preview, confirmed commit, and links to Posting Rules and Subledger Posting.
- `app/backend/erp_accounting_configuration.py` checks required and optional posting setup across General Ledger, Accounts Payable, Accounts Receivable, Cash Management, Inventory, and Fixed Assets.
- `data/erp/accounting_configuration_diagnostics.csv` persists committed diagnostic evidence; preview reads remain non-mutating.
- `data/erp/posting_rules.csv` supports optional source-document, accounting-event, account-role, priority, effective-date, and retired-date metadata while remaining compatible with existing ERP Administration posting-rule flows.
- Subledger Posting eligible documents and posting exceptions include diagnostic check code references where setup failures can be mapped to Accounting Configuration.
- Financial Close readiness surfaces Accounting Configuration Hard Blocker findings as blockers and optional setup gaps as warnings.
- Analytics readiness includes Administration / Accounting Configuration Diagnostics taxonomy coverage.
- RBAC adds `accounting.configuration.run` for diagnostic evidence commits; posting-rule mapping commits remain protected by `admin.configuration`.

Validation:

- Diagnostic GET endpoints return clean minimal-setup payloads.
- Diagnostic preview does not mutate CSV/JSON files.
- Diagnostic commit requires `X-Confirm-Generation: true`, persists evidence, and appends an audit event.
- Missing AP liability and AR control rules, invalid bank mappings, missing item accounts, invalid inventory adjustment mappings, fixed asset/disposal gaps, retired/non-posting accounts, resolver success/miss, Subledger Posting diagnostic code references, Financial Close blockers, Analytics taxonomy, and RBAC behavior are covered by tests.

Explicitly not implemented in ERP-14-01:

- Auto-posting inside source workflows.
- External integrations or new analytics warehouse integration.
- Broad rewrites of AP, AR, Cash, Inventory, Fixed Asset, or reporting workflows.

## ERP-14-02 Accounting Configuration Guided Remediation

ERP-14-02 adds a guided remediation workflow on top of Accounting Configuration Diagnostics.

Implemented behavior:

- Posting rule templates are available from `data/erp/posting_rule_templates.json` and cover AP, AR, Cash, Inventory, and Fixed Asset setup gaps.
- Remediation plan preview reads current or committed diagnostics and proposes create/update posting-rule actions where a template is available.
- Remediation plan commit writes `data/erp/accounting_remediation_runs.csv` and `data/erp/accounting_remediation_actions.csv` and appends audit.
- Apply preview validates proposed accounts against Active posting Chart of Accounts rows without mutating posting rules.
- Apply commit creates or updates `data/erp/posting_rules.csv` safely, marks actions Applied, recomputes before/after readiness, and appends audit.
- Skip and cancel workflows support controlled status transitions for actions and Draft/Ready runs.
- Subledger Posting exposes remediation template availability for mapped diagnostic check codes.
- Financial Close readiness surfaces unresolved Accounting Configuration remediation actions as warnings and still relies on diagnostics to clear blockers.
- Analytics readiness includes Accounting Configuration Remediation run/action records under Administration.
- RBAC allows Controller to generate plans and restricts apply/skip/cancel to ERP Admin/System Admin.

Explicitly not implemented in ERP-14-02:

- Source workflow auto-posting or auto-remediation during Subledger Posting.
- External integrations, database persistence, or analytics warehouse integration.
- Direct mutation of item, bank, fixed asset, or source documents from remediation actions.

## ERP-15-01 Enterprise Configuration Integration

ERP-15-01 adds a shared resolver layer over ERP Administration configuration and a first set of low-risk workflow integrations.

Implemented behavior:

- Resolver endpoints under `/api/erp/admin/config-resolvers/*` return Active configuration records or lookup results without appending audit events.
- Next-number preview reads `data/erp/numbering_sequences.csv` without incrementing `next_number`.
- Confirmed commits consume numbering sequences for GL Journal Entries, AP Invoices, AR Invoices, Purchase Orders, Cash Ledger Entries, Budget Versions, Forecast Versions, and Subledger Posting Runs only after successful parent record persistence.
- Existing manual document numbers remain valid and duplicate-number validation still rejects conflicts.
- Active currency, payment terms, and reason-code validation is applied where practical while preserving existing permissive behavior when no matching Active configuration exists.
- Approval-rule metadata is surfaced in selected preview payloads without bypassing existing approval workflows.
- Subledger Posting eligible documents include resolver-backed posting-rule visibility.
- ERP Administration displays an Enterprise Configuration Resolver panel in the Accounting Configuration Diagnostics surface.

Validation:

- Resolver endpoints return clean empty responses and do not append audit events.
- Active-only helpers exclude Inactive and Retired configuration rows.
- Numbering preview is non-mutating, commit consumes after success, failed commits do not consume, and manual numbers still work.
- Configured currency and payment terms validation is covered by workflow tests.

Explicitly not implemented in ERP-15-01:

- External integrations or analytics warehouse integration.
- Full replacement of manual workflow fields with configuration-only selectors.
- New approval workflow routing or auto-posting behavior.

## ERP-15-02 Enterprise Configuration Integration Phase 2

ERP-15-02 extends the resolver into additional workflow previews and audit summaries while keeping the integration low-risk and read-only for resolver routes.

Implemented behavior:

- Payment terms, tax code, reason-code, approval-rule, and module-setting resolver helpers now return source metadata that distinguishes Active configuration, inactive/retired configuration, manual fallback, and default fallback.
- New read-only resolver lookups cover payment-terms due-date suggestions, tax calculation preview, and reason-code source evidence.
- Safe numbering sequence support is expanded to Vendors, Customers, Purchase Requisitions, Receipts, Bank Statements, Bank Reconciliations, Fixed Assets, Depreciation Schedules, Fixed Asset Transfers, Fixed Asset Disposals, Accounting Diagnostics Runs, and Remediation Runs.
- AP Invoice, AR Invoice, and Purchase Order previews expose optional tax-code metadata and configured-rate tax previews without replacing user-supplied tax amounts.
- Vendor, Customer, Purchase Order, AP Invoice, and AR Invoice previews expose payment-term source metadata and due-date suggestions where source dates are available.
- Selected Inventory, Cash/Bank, and Fixed Asset lifecycle previews expose reason-code source evidence where reason fields already exist.
- Purchase Requisitions, Purchase Orders, AP Invoices, Payment Runs, AR Invoices, Budget Versions, Forecast Versions, Fixed Asset Disposals, and Subledger Posting Runs expose approval-rule metadata where practical.
- Selected previews expose module-setting metadata for negative stock, credit hold override, direct final close, paid-run payment reference, bank statement approval, and subledger-before-close behavior.
- Mutating workflow audit summaries include configuration evidence where practical while resolver GET endpoints remain non-auditing.

Validation:

- Resolver tests cover empty configuration fallbacks, active/inactive validation behavior, payment terms due-date suggestions, tax calculation preview, reason-code source lookup, module-setting default/configured lookup, vendor numbering mutation timing, manual/duplicate numbers, and purchase requisition approval-rule audit evidence.

Explicitly not implemented in ERP-15-02:

- External integrations, database persistence, analytics warehouse export, automatic approval routing, automatic posting changes, or broad replacement of existing workflow forms.

## Current Workflow Gaps

- Modal form workflows beyond General Ledger, Subledger Posting, Cash Management, Budget Management, Forecast Management, Financial Close, ERP Administration configuration, Accounting Configuration Diagnostics, AP Vendor Management, AP Invoices, Payment Runs, Customer Management, AR Invoices, Cash Receipts, Procurement Purchase Requisitions, Purchase Orders, Receiving, Item Master, Warehouses, Inventory Transactions, Cycle Counts, Fixed Assets Asset Register and Acquisition, Fixed Assets Depreciation, Fixed Asset Transfers, and Fixed Asset Disposals.
- ERP domain preview and commit endpoints beyond GL, Subledger Posting, Cash Management, Budget Management, Forecast Management, Financial Close, ERP Administration configuration, Accounting Configuration Diagnostics, AP Vendor Management, AP Invoices, Payment Runs, Customer Management, AR Invoices, Cash Receipts, Purchase Requisitions, Purchase Orders, Receiving, Item Master, Warehouses, Inventory Transactions, Cycle Counts, Fixed Assets Asset Register and Acquisition, Fixed Assets Depreciation, Fixed Asset Transfers, and Fixed Asset Disposals.
- Domain record writes under `data/erp` beyond `chart_of_accounts.csv`, `fiscal_periods.csv`, `journal_entries.csv`, `journal_entry_lines.csv`, `subledger_posting_runs.csv`, `subledger_posting_run_lines.csv`, `subledger_gl_links.csv`, `subledger_posting_exceptions.csv`, `accounting_configuration_diagnostics.csv`, `financial_close_runs.csv`, `financial_close_check_results.csv`, `budget_versions.csv`, `budget_lines.csv`, `forecast_versions.csv`, `forecast_lines.csv`, `forecast_assumptions.csv`, `bank_accounts.csv`, `cash_ledger_entries.csv`, `bank_statements.csv`, `bank_statement_lines.csv`, `bank_reconciliations.csv`, `bank_reconciliation_matches.csv`, `vendors.csv`, `customers.csv`, `ar_invoices.csv`, `ar_invoice_lines.csv`, `ar_invoice_distributions.csv`, `cash_receipts.csv`, `cash_receipt_applications.csv`, `ap_invoices.csv`, `ap_invoice_lines.csv`, `ap_invoice_matches.csv`, `payment_runs.csv`, `payment_run_lines.csv`, `requisitions.csv`, `requisition_lines.csv`, `purchase_orders.csv`, `purchase_order_lines.csv`, `receipts.csv`, `receipt_lines.csv`, `items.csv`, `warehouses.csv`, `inventory_transactions.csv`, `inventory_transaction_lines.csv`, `cycle_counts.csv`, `cycle_count_lines.csv`, `fixed_assets.csv`, `depreciation_schedules.csv`, `depreciation_schedule_lines.csv`, `fixed_asset_transfers.csv`, `fixed_asset_disposals.csv`, `approval_rules.csv`, `payment_terms.csv`, `tax_codes.csv`, `numbering_sequences.csv`, `reason_codes.csv`, `posting_rules.csv`, `currencies.csv`, and `module_settings.json`.
- Broader reporting APIs beyond Trial Balance, GL Detail, Journal Register, Income Statement, Balance Sheet, Cash Flow Statement, Cash Position, Bank Reconciliation Status, Budget vs Actual, Forecast vs Budget/Actual, Financial Close Dashboard, Inventory Valuation, AP Aging, Vendor Balances, AR Aging, Customer Balances, Fixed Asset Register, Depreciation Forecast, and Disposal Register.
- No full identity-provider integration; ERP-10-02 uses local request headers for role context.
- Analytics exports, operational dashboards, and cross-module governance reporting beyond the ERP-10-03 readiness foundation.

## Target ERP Workflow Status

| Roadmap Workflow | Current Evidence | Status |
| --- | --- | --- |
| GL-01 Chart of Accounts Management | `data/erp/chart_of_accounts.csv`, GL modal UI, preview/commit endpoints, audit append | Implemented |
| GL-02 Journal Entry Workflow | `data/erp/journal_entries.csv`, `data/erp/journal_entry_lines.csv`, GL modal UI, preview/commit endpoints, approval/posting transitions, audit append | Implemented |
| GL-03 Fiscal Period Open/Close | `data/erp/fiscal_periods.csv`, GL modal UI, preview/commit endpoints, audit append, posting eligibility helper | Implemented |
| GL-04 GL Detail and Journal Register | `GET /api/erp/reports/gl-detail`, `GET /api/erp/reports/journal-register`, Financial Reporting GL report UI, General Ledger page report link | Implemented as read-only reports |
| GL-05 Financial Statements | `GET /api/erp/reports/income-statement`, `GET /api/erp/reports/balance-sheet`, `GET /api/erp/reports/cash-flow-statement`, Financial Reporting statement UI, General Ledger page statement link | Implemented as read-only reports |
| GL-06 Subledger Posting | `data/erp/subledger_posting_runs.csv`, `subledger_posting_run_lines.csv`, `subledger_gl_links.csv`, `subledger_posting_exceptions.csv`, Subledger Posting Workbench UI, preview/commit/post/cancel endpoints, AP/AR/Cash/Inventory/Fixed Asset source-linked Posted GL journals, No GL Impact inventory transfer links, Financial Close readiness helpers, audit append | Implemented |
| AP-01 Vendor Management | `data/erp/vendors.csv`, AP modal UI, preview/commit endpoints, Active-only eligibility helper, audit append | Implemented |
| AP-02 Invoice Entry and Approval | `data/erp/ap_invoices.csv`, `data/erp/ap_invoice_lines.csv`, `data/erp/ap_invoice_matches.csv`, AP modal UI, preview/commit endpoints, PO/receipt matching, approval/post/void transitions, payment eligibility helper, audit append | Implemented |
| AP-03 Payment Run | `data/erp/payment_runs.csv`, `data/erp/payment_run_lines.csv`, AP modal UI, preview/commit endpoints, eligible invoice selector, schedule/paid invoice payment status updates, Cash Management obligation helper, audit append | Implemented |
| AP-04 AP Aging and Vendor Balances | `GET /api/erp/reports/ap-aging`, `GET /api/erp/reports/vendor-balances`, Financial Reporting AP report UI, Accounts Payable page report link | Implemented as read-only reports |
| AR-01 Customer Management | `data/erp/customers.csv`, AR modal UI, preview/commit endpoints, invoice eligibility helper, credit hold helper, audit append | Implemented |
| AR-02 Customer Invoice | `data/erp/ar_invoices.csv`, `data/erp/ar_invoice_lines.csv`, `data/erp/ar_invoice_distributions.csv`, AR modal UI, preview/commit endpoints, approval/post/void transitions, open-balance helpers, audit append | Implemented |
| AR-03 Cash Receipt Application | `data/erp/cash_receipts.csv`, `data/erp/cash_receipt_applications.csv`, AR modal UI, preview/commit endpoints, eligible invoice selector, posted invoice balance updates, void reversal, audit append | Implemented |
| CM-01 Bank Accounts | `data/erp/bank_accounts.csv`, Cash Management modal UI, preview/commit/status endpoints, GL mapping validation, audit append | Implemented |
| CM-02 Cash Ledger | `data/erp/cash_ledger_entries.csv`, Cash Management modal UI, preview/commit/post/void endpoints, open-period posting validation, bank balance refresh, audit append | Implemented |
| CM-03 Cash Position | `GET /api/erp/reports/cash-position`, Cash Management and Financial Reporting report UI | Implemented as read-only report |
| CM-04 Bank Statements | `data/erp/bank_statements.csv`, `data/erp/bank_statement_lines.csv`, Cash Management modal UI, preview/commit/update/submit/void endpoints, audit append | Implemented |
| CM-05 Bank Reconciliation | `data/erp/bank_reconciliations.csv`, `data/erp/bank_reconciliation_matches.csv`, Cash Management matching UI, preview/commit/update/match/submit/approve/reject/post/reopen/void endpoints, ledger reconciled-status update on post/reopen, audit append | Implemented |
| CM-06 Bank Reconciliation Status | `GET /api/erp/reports/bank-reconciliation-status`, Cash Management report UI, Financial Reporting link | Implemented as read-only report |
| BUD-01 Budget Versions | `data/erp/budget_versions.csv`, Budget Management modal UI, preview/commit/update/submit/approve/reject/activate/lock/archive endpoints, audit append | Implemented |
| BUD-02 Budget Lines | `data/erp/budget_lines.csv`, Budget Management modal UI, preview/commit/update/void endpoints, Chart of Accounts and Fiscal Period validation, audit append | Implemented |
| BUD-03 Budget vs Actual | `GET /api/erp/reports/budget-vs-actual`, Budget Management report UI, Financial Reporting link | Implemented as read-only report |
| FCST-01 Forecast Versions | `data/erp/forecast_versions.csv`, Forecast Management modal UI, preview/commit/update/submit/approve/reject/activate/lock/archive endpoints, audit append | Implemented |
| FCST-02 Forecast Lines | `data/erp/forecast_lines.csv`, Forecast Management modal UI, preview/commit/update/void endpoints, Chart of Accounts, Fiscal Period, driver, and assumption validation, audit append | Implemented |
| FCST-03 Forecast Assumptions | `data/erp/forecast_assumptions.csv`, Forecast Management modal UI, preview/commit/update endpoints, audit append | Implemented |
| FCST-04 Forecast vs Budget/Actual | `GET /api/erp/reports/forecast-vs-budget-actual`, Forecast Management report UI, Budget/GL/Financial Reporting links | Implemented as read-only report |
| PR-01 Purchase Requisition | `data/erp/requisitions.csv`, `data/erp/requisition_lines.csv`, Procurement modal UI, preview/commit endpoints, approval scaffold, PO eligibility helper, audit append | Implemented |
| PO-01 Purchase Order | `data/erp/purchase_orders.csv`, `data/erp/purchase_order_lines.csv`, Procurement modal UI, preview/commit endpoints, requisition conversion, issue transition, receiving/matching helpers, audit append | Implemented |
| REC-01 Receiving | `data/erp/receipts.csv`, `data/erp/receipt_lines.csv`, Procurement Receiving UI, preview/commit/void endpoints, PO quantity updates, audit append | Implemented |
| INV-01 Item Master | `data/erp/items.csv`, Inventory modal UI, preview/commit endpoints, Active-only eligibility helper, standard cost helper, audit append | Implemented |
| INV-02 Warehouses | `data/erp/warehouses.csv`, Inventory modal UI, preview/commit endpoints, Active-only eligibility helper, audit append | Implemented |
| INV-03 Inventory Transaction | `data/erp/inventory_transactions.csv`, `data/erp/inventory_transaction_lines.csv`, Inventory modal UI, preview/commit/post/void endpoints, derived Stock Balances, valuation input helper, audit append | Implemented |
| INV-04 Cycle Count | `data/erp/cycle_counts.csv`, `data/erp/cycle_count_lines.csv`, Inventory modal UI, preview/commit lifecycle endpoints, variance approval, posted adjustment transaction linkage, audit append | Implemented |
| FA-01 Asset Acquisition | `data/erp/fixed_assets.csv`, Fixed Assets modal UI, preview/commit endpoints, capitalization/status actions, audit append | Implemented |
| FA-02 Depreciation Schedule | `data/erp/depreciation_schedules.csv`, `data/erp/depreciation_schedule_lines.csv`, Fixed Assets depreciation modal UI, preview/commit/action endpoints, fixed asset book-value update, audit append | Implemented |
| FA-03 Asset Transfer/Disposal | `data/erp/fixed_asset_transfers.csv`, `data/erp/fixed_asset_disposals.csv`, Fixed Assets lifecycle modal UI, preview/commit/action endpoints, asset transfer/disposal posting updates, audit append | Implemented |
| FA-04 Fixed Asset Reports | `GET /api/erp/reports/fixed-asset-register`, `GET /api/erp/reports/depreciation-forecast`, `GET /api/erp/reports/fixed-asset-disposals`, Financial Reporting Fixed Assets report UI | Implemented as read-only reports |
| CLOSE-01 Period Close Dashboard | `data/erp/financial_close_runs.csv`, `data/erp/financial_close_check_results.csv`, Financial Reporting close dashboard, preview/commit endpoints, readiness checks, Soft Close, Final Close, audit append | Implemented |
| INV-05 Inventory Valuation | `GET /api/erp/reports/inventory-valuation`, Financial Reporting Inventory Valuation UI, Inventory page link | Implemented as read-only report |
| AR-04 AR Aging and Customer Balances | `GET /api/erp/reports/ar-aging`, `GET /api/erp/reports/customer-balances`, Financial Reporting AR report UI, Accounts Receivable page report link | Implemented as read-only reports |
| Financial Reporting | `GET /api/erp/reports/trial-balance`, `GET /api/erp/reports/gl-detail`, `GET /api/erp/reports/journal-register`, `GET /api/erp/reports/income-statement`, `GET /api/erp/reports/balance-sheet`, `GET /api/erp/reports/cash-flow-statement`, `GET /api/erp/reports/cash-position`, `GET /api/erp/reports/bank-reconciliation-status`, `GET /api/erp/reports/budget-vs-actual`, `GET /api/erp/reports/forecast-vs-budget-actual`, `GET /api/erp/reports/inventory-valuation`, AP report endpoints, AR report endpoints, Fixed Asset report endpoints, Financial Reporting report UI | Trial Balance, GL Detail, Journal Register, Income Statement, Balance Sheet, Cash Flow Statement, Cash Position, Bank Reconciliation Status, Budget vs Actual, Forecast vs Budget/Actual, Inventory Valuation, AP Aging, Vendor Balances, AR Aging, Customer Balances, and Fixed Asset reports implemented |
| ERP Administration | `data/erp/approval_rules.csv`, `payment_terms.csv`, `tax_codes.csv`, `numbering_sequences.csv`, `reason_codes.csv`, `posting_rules.csv`, `currencies.csv`, `module_settings.json`, Administration modal UI, preview/commit/status endpoints, helper surfaces, audit append | Implemented |
| Enterprise Configuration Resolver | `app/backend/erp_config_resolver.py`, `/api/erp/admin/config-resolvers/*`, ERP Administration resolver panel, selected workflow numbering, validation, tax/payment/reason, approval, and module-setting metadata | Implemented Phase 2 |
| Accounting Configuration Diagnostics | `data/erp/accounting_configuration_diagnostics.csv`, extended `posting_rules.csv`, Accounting Configuration Diagnostics UI, diagnostics/coverage/resolver APIs, diagnostic preview/commit endpoints, Subledger Posting diagnostic check codes, Financial Close readiness helper, audit append | Implemented |
| RBAC/Audit | `app/backend/erp_rbac.py`, `data/erp/rbac_matrix.json`, `GET /api/erp/admin/audit-log`, Audit Log UI, ERP Administration role matrix, authorization metadata on future audit events | Implemented local-header RBAC and read-only audit browsing |
| Analytics Readiness | `app/backend/erp_analytics.py`, `data/erp/analytics_event_taxonomy.json`, `GET /api/erp/analytics/*`, ERP Administration Analytics Readiness UI | Implemented read-only readiness foundation; downstream dashboards/exports remain future work |

## Workflow Foundation Contract

Every new ERP workflow should use this shape:

```text
POST /api/erp/{domain}/{workflow}/preview
  -> validates request
  -> returns preview payload, validation results, impact summary, and preview_hash
  -> writes nothing

POST /api/erp/{domain}/{workflow}/commit
  -> requires X-Confirm-Generation: true
  -> validates request again
  -> verifies or recomputes preview_hash
  -> writes domain record under data/erp
  -> appends metadata/workflow_operations.json event
  -> returns updated record/table state
```

Minimum audit fields:

```text
operation_id
module
domain
workflow
action
record_type
record_id
status_before
status_after
actor
timestamp
confirm_generation
preview_hash
request_summary
result_summary
```

## First Workflow Completed

Chart of Accounts was implemented first because:

- The generated source table already exists.
- Required validation is modest and deterministic.
- It establishes master-data create/edit/block/retire patterns.
- It can prove preview, commit, audit, duplicate-key validation, and table refresh behavior before more complex posting workflows.
