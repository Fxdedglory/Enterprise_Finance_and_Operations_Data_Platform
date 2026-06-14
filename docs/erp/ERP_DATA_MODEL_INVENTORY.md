# ERP Data Model Inventory

Date: 2026-06-13

## Current Persistence Roots

```text
data/synthetic/netsuite/
data/synthetic/sap_hana/
data/synthetic/simulator_control/
data/synthetic/exports/
```

Current source data is generated and extraction-shaped. It includes source-system metadata fields such as source system, source table, source primary key, created/updated timestamps, deletion markers, batch IDs, schema version, and record hash.

`data/erp/` exists as the root for committed ERP workflow records.

`metadata/workflow_operations.json` exists as the append-only workflow operation audit ledger.

## Standard Generated Metadata Fields

Defined in `scripts/simulator_common.py`:

```text
source_system
source_table
source_primary_key
source_record_id
created_at
updated_at
source_created_at
source_updated_at
is_deleted
deleted_at
ingestion_batch_id
extraction_batch_id
generated_at
extracted_at
schema_version
record_hash
```

The roadmap also requires operational ERP metadata fields on committed domain records:

```text
created_at
created_by
updated_at
updated_by
status
source_workflow
source_operation_id
```

Those fields are present on the ERP-03 General Ledger operational files, the ERP-04 AP Vendor Management and Procurement files, the ERP-05 AP Invoice and Payment Run operational files, the ERP-06 Inventory Item Master, Warehouse, Transaction, and Cycle Count operational files, the ERP-07 Customer Management, AR Invoice, and Cash Receipt operational files, the ERP-08 Fixed Assets operational files, the ERP-09-03 Financial Close operational files, the ERP-10 Administration configuration files, the ERP-11 Cash Management and Bank Reconciliation operational files, the ERP-12 Budget Management and Forecast Management operational files, the ERP-13 Subledger Posting operational files, and the ERP-14 Accounting Configuration diagnostic evidence file, and should be reused by later operational ERP CSVs. ERP-09 read-only reports, including ERP-09-04 and ERP-09-05 Financial Statements, do not add new operational CSV files. ERP-09-05 adds `data/erp/financial_statement_mappings.json` as a configurable reporting scaffold, not an operational transaction file. ERP-10-02 adds `data/erp/rbac_matrix.json` as a role/permission scaffold, not a transactional workflow file. ERP-10-03 adds `data/erp/analytics_event_taxonomy.json` as a read-only analytics metadata scaffold, not a transactional workflow file. ERP-15 resolver endpoints do not add new operational files; they read existing Administration configuration files, return lookup metadata, and selected commits update `data/erp/numbering_sequences.csv` after parent record persistence succeeds.

## NetSuite-Like Source Tables

Current row counts from `data/synthetic/netsuite`:

| Table | Rows |
| --- | ---: |
| accounting_periods | 5 |
| budget_actuals | 8 |
| budget_versions | 1 |
| chart_of_accounts | 12 |
| classes | 4 |
| customers | 5 |
| departments | 5 |
| fiscal_close_status | 10 |
| forecast_versions | 1 |
| invoice_lines | 233 |
| invoices | 113 |
| items | 5 |
| journal_entries | 160 |
| journal_entry_lines | 320 |
| locations | 7 |
| payments | 113 |
| purchase_order_lines | 280 |
| purchase_orders | 280 |
| sales_order_lines | 731 |
| sales_orders | 360 |
| subsidiaries | 7 |
| transaction_lines | 939 |
| transactions | 773 |
| vendor_bill_lines | 140 |
| vendor_bills | 140 |
| vendors | 5 |

## SAP HANA-Like Source Tables

Current row counts from `data/synthetic/sap_hana`:

| Table | Rows |
| --- | ---: |
| batches_lots | 494 |
| cost_centers | 7 |
| goods_issues | 560 |
| goods_receipts | 560 |
| inspection_lots | 560 |
| inventory_movements | 1120 |
| material_cost_records | 6 |
| material_master | 6 |
| nonconformance_events | 139 |
| plants | 7 |
| production_order_operations | 2800 |
| production_orders | 560 |
| profit_centers | 4 |
| quality_results | 560 |
| routing_operations | 70 |
| routings | 14 |
| site_operations_status | 7 |
| storage_locations | 28 |
| units_of_measure | 4 |
| work_centers | 35 |

## Simulator Control Files

Current files under `data/synthetic/simulator_control`:

| File | Purpose |
| --- | --- |
| `generation_cycles.jsonl` | Append log for generator/validation cycles |
| `generation_runs.csv` | Latest generation run history |
| `generator_status.json` | Current generator state |
| `historical_profile.json` | Seed/historical generation profile |
| `latest_validation_result.json` | Latest validation result |
| `seed_manifest.json` | Seed source-system manifest |
| `sites.csv` | Conformed site reference data |

## Validation Model

`scripts/validate_erp_data.py` expects:

- 26 NetSuite-like source tables.
- 20 SAP HANA-like source tables.
- Required generated metadata fields.
- Key relationships across transactions, invoices, vendor bills, purchase orders, materials, batches, plants, production orders, quality records, and inventory movements.
- GL transaction balance checks.
- Invoice and vendor bill line subtotal checks.
- Site conformance across NetSuite locations and SAP plants.

This validation is source-data validation. It does not validate user workflow status transitions, approval rules, RBAC, audit events, or draft/posted operational records. ERP-10-02 RBAC and Audit Log behavior is covered by dedicated backend tests instead.

## ERP-01-01 Operational Foundation Files

| File | Status | Purpose |
| --- | --- | --- |
| `data/erp/.gitkeep` | Present | Keeps the operational ERP data root available in Git |
| `metadata/workflow_operations.json` | Present | Append-only ERP workflow audit events |
| `data/erp/analytics_event_taxonomy.json` | Present | Read-only analytics subject-area and workflow event taxonomy |

`app/backend/erp_workflow.py` provides JSON and CSV helpers for operational records.

## ERP-10-03 Analytics Readiness Metadata

`data/erp/analytics_event_taxonomy.json` defines analytics subject areas, event/record semantics, lifecycle status expectations, and source metadata expectations for committed ERP records.

Subject areas:

```text
GL
AP
Procurement
Inventory
AR
Cash Management
Fixed Assets
Financial Close
Administration
Reporting
Planning & Analytics
```

`app/backend/erp_analytics.py` reads the taxonomy, committed `data/erp` CSV/JSON records, and `metadata/workflow_operations.json` to produce read-only:

- Normalized workflow events.
- Workflow event summary counts.
- Data-quality issues and pass counts.
- Record lineage for one record type/id.
- Module coverage readiness scores.

Data-quality checks cover required business keys, duplicate business keys, lifecycle statuses, source workflow/source operation metadata, source operation IDs missing from the audit ledger, orphan detail rows, nonnumeric or negative amount/quantity fields, and posted/draft timing conflicts where enough data exists. Header-only files are treated as clean, and missing operational files are treated as not-started.

## ERP-03-01 Chart of Accounts Operational File

`data/erp/chart_of_accounts.csv` is the first committed ERP domain record file. It is maintained by `app/backend/erp_chart_of_accounts.py` and written only by confirmed commit endpoints.

Fields:

```text
account_id
account_code
account_name
account_type
normal_balance
parent_account_code
is_posting_account
status
effective_date
retired_date
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported account statuses:

```text
Draft
Active
Blocked
Retired
```

Blocked and Retired accounts are persisted as non-posting accounts. `source_operation_id` links each committed account version to the corresponding event in `metadata/workflow_operations.json`.

## ERP-03-02 Fiscal Periods Operational File

`data/erp/fiscal_periods.csv` is the operational fiscal calendar and posting-eligibility control file. It is maintained by `app/backend/erp_fiscal_periods.py` and written only by confirmed commit endpoints.

Fields:

```text
period_id
fiscal_year
period_number
period_name
start_date
end_date
status
is_adjustment_period
closed_at
closed_by
reopened_at
reopened_by
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported fiscal period statuses:

```text
Future
Open
Soft Closed
Closed
```

The current business rule allows only one Open period within a fiscal year. Closed periods cannot be edited until an explicit reopen workflow returns them to Open. `source_operation_id` links each committed fiscal-period version to the corresponding event in `metadata/workflow_operations.json`.

## ERP-03-03 Journal Entries Operational Files

`data/erp/journal_entries.csv` is the operational General Ledger journal header file. It is maintained by `app/backend/erp_journal_entries.py` and written only by confirmed commit endpoints.

Header fields:

```text
journal_id
journal_number
journal_date
posting_date
period_id
source
description
status
total_debit
total_credit
created_at
created_by
updated_at
updated_by
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
posted_at
posted_by
voided_at
voided_by
source_workflow
source_operation_id
```

`data/erp/journal_entry_lines.csv` is the operational General Ledger journal line file.

Line fields:

```text
journal_line_id
journal_id
line_number
account_code
department
project
debit
credit
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported journal statuses:

```text
Draft
Pending Approval
Approved
Rejected
Posted
Voided
```

Journal entries validate against `data/erp/chart_of_accounts.csv` for existing Active posting accounts and against `data/erp/fiscal_periods.csv` through the fiscal-period open posting helper. Posted and Voided journals are immutable. Posted journal reversals are documented for a later workflow and are not implemented in ERP-03-03.

## ERP-13-01 Subledger Posting Operational Files

`data/erp/subledger_posting_runs.csv` stores committed posting run headers. It is maintained by `app/backend/erp_subledger_posting.py` and written only by confirmed create, post, and cancel commit endpoints.

Posting run fields:

```text
subledger_posting_run_id
posting_run_number
fiscal_year
period_id
period_number
posting_date
status
source_document_count
ready_document_count
exception_document_count
journal_count
total_debit
total_credit
is_balanced
posted_at
posted_by
voided_at
voided_by
void_reason
notes
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/subledger_posting_run_lines.csv` stores source-document membership, accounting preview totals, exception summaries, and journal references for each run.

Posting run line fields:

```text
subledger_posting_run_line_id
subledger_posting_run_id
line_number
source_module
source_domain
source_workflow
source_document_type
source_document_id
source_document_number
source_document_date
source_document_status
posting_date
period_id
debit_total
credit_total
is_balanced
posting_status
exception_count
exception_summary
journal_id
journal_number
created_at
created_by
updated_at
updated_by
source_operation_id
```

`data/erp/subledger_gl_links.csv` stores the duplicate-posting control between one source document and one Posted General Ledger journal.

Subledger GL link fields:

```text
subledger_gl_link_id
source_module
source_domain
source_workflow
source_document_type
source_document_id
source_document_number
subledger_posting_run_id
journal_id
journal_number
posting_date
period_id
posted_at
posted_by
source_operation_id
```

`data/erp/subledger_posting_exceptions.csv` stores persisted warnings and hard errors surfaced during run creation.

Posting exception fields:

```text
subledger_posting_exception_id
subledger_posting_run_id
source_document_type
source_document_id
source_document_number
exception_code
diagnostic_check_code
severity
exception_summary
recommended_remediation
created_at
created_by
source_workflow
source_operation_id
```

Supported posting run statuses are Draft, Ready, Exception, Posted, Voided, and Canceled. Supported posting line statuses are Ready, Exception, Posted, and Skipped.

ERP-13 source documents are AP Invoice, AP Payment Run, AR Invoice, Cash Receipt, Cash Ledger Entry, Fixed Asset Depreciation Schedule, Inventory Transaction, and Fixed Asset Disposal. Eligible discovery excludes documents already present in `subledger_gl_links.csv` by default. Create previews and post previews do not mutate posting files, source files, or journal files. Post commits create one balanced Posted journal per ready source document in `data/erp/journal_entries.csv` and `data/erp/journal_entry_lines.csv`, then write the matching Subledger GL Link. Same-account Inventory Transfer sources commit as Skipped/No GL Impact links without journal rows.

Financial reports remain derived from Posted GL journals, so Trial Balance, GL Detail, Income Statement, Balance Sheet, Cash Flow Statement, Budget vs Actual, and Forecast vs Budget/Actual include Subledger Posting journals through the existing journal data model.

## ERP-03-04 Trial Balance Report Model

Trial Balance is a read-only derived report. It does not add a new persisted ERP table.

Inputs:

```text
data/erp/chart_of_accounts.csv
data/erp/fiscal_periods.csv
data/erp/journal_entries.csv
data/erp/journal_entry_lines.csv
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

Output report fields:

```text
total_debits
total_credits
total_net_debits
total_net_credits
is_balanced
generated_at
filters_applied
```

Calculation contract:

- Only Journal Entries with `status = Posted` are included.
- Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded.
- Debit and credit totals use raw journal line debit and credit values.
- Net debit/net credit are derived from debit total minus credit total.
- Zero-activity accounts are excluded by default unless `include_zero_activity=true`.
- Report reads do not mutate the operational CSV files.
- Report reads do not append to `metadata/workflow_operations.json`.

## ERP-09-02 GL Detail and Journal Register Report Models

GL Detail and Journal Register are read-only derived reports. They do not add new persisted ERP tables.

Inputs:

```text
data/erp/chart_of_accounts.csv
data/erp/fiscal_periods.csv
data/erp/journal_entries.csv
data/erp/journal_entry_lines.csv
```

GL Detail row fields:

```text
journal_id
journal_number
journal_status
journal_date
posting_date
period_id
fiscal_year
period_number
account_code
account_name
account_type
normal_balance
line_number
department
project
debit
credit
net_debit
net_credit
memo
source
description
created_by
approved_by
posted_by
posted_at
```

GL Detail report fields:

```text
total_debits
total_credits
total_net_debits
total_net_credits
row_count
journal_count
account_count
is_balanced
generated_at
filters_applied
report_basis
```

Journal Register row fields:

```text
journal_id
journal_number
journal_date
posting_date
period_id
fiscal_year
period_number
source
description
status
total_debit
total_credit
line_count
created_at
created_by
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
posted_at
posted_by
voided_at
voided_by
```

Journal Register report fields:

```text
journal_count
line_count
total_debits
total_credits
posted_journal_count
draft_journal_count
pending_approval_journal_count
approved_journal_count
rejected_journal_count
voided_journal_count
generated_at
filters_applied
```

Calculation contract:

- GL Detail includes only `Posted` journals by default.
- `include_unposted=true` includes Draft, Pending Approval, Approved, Rejected, and Voided rows, marks them with `journal_status`, and sets `report_basis` to `posted_and_unposted_journals`.
- GL Detail uses `posting_date` for date filters and Journal Register uses `journal_date` as the document date basis.
- Journal Register includes all supported journal statuses by default and exposes optional status, source, journal number, fiscal, date, creator, approver, and poster filters.
- Posted GL Detail totals reconcile to the Trial Balance source data because both reports read the same posted journal lines.
- Voided journals are excluded from posted ledger totals.
- Report reads do not create missing CSV files, mutate operational CSV files, or append to `metadata/workflow_operations.json`.

## ERP-09-04 Financial Statements Report Models

Income Statement and Balance Sheet are read-only derived reports. They do not add a new operational CSV file.

Inputs:

```text
data/erp/chart_of_accounts.csv
data/erp/fiscal_periods.csv
data/erp/journal_entries.csv
data/erp/journal_entry_lines.csv
data/erp/financial_close_runs.csv
```

Income Statement row fields:

```text
account_code
account_name
account_type
statement_section
period_debit
period_credit
period_amount
ytd_debit
ytd_credit
ytd_amount
activity_count
first_posting_date
last_posting_date
```

Income Statement report fields:

```text
total_revenue
total_expense
gross_profit
gross_profit_available
operating_income
operating_income_available
net_income
row_count
generated_at
fiscal_year
period_id
period_status
close_status
close_run_number
filters_applied
report_basis
report_basis_note
account_type_mapping
```

Balance Sheet row fields:

```text
account_code
account_name
account_type
statement_section
debit_balance
credit_balance
balance_amount
normal_balance
activity_count
first_posting_date
last_posting_date
```

Balance Sheet report fields:

```text
total_assets
total_liabilities
total_equity
current_period_net_income
liabilities_and_equity
accounting_equation_difference
is_balanced
row_count
generated_at
as_of_date
fiscal_year
period_id
period_status
close_status
close_run_number
filters_applied
report_basis
report_basis_note
account_type_mapping
```

Calculation contract:

- Reports default to Journal Entries with `status = Posted`.
- Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded by default.
- `include_unposted=true` includes non-voided unposted journals and marks `report_basis` as `posted_and_unposted_journals`.
- Revenue normally presents credit activity as positive; Expense normally presents debit activity as positive.
- Asset balances normally present debit balances as positive; Liability and Equity balances normally present credit balances as positive.
- Balance Sheet includes current-period net income as an equity reconciliation component because retained earnings close is not implemented.
- Financial close period status and latest close run status are metadata only and do not gate report execution.
- Report reads do not mutate CSV or JSON files and do not append workflow audit events.

## ERP-09-05 Cash Flow Statement Report Model

Cash Flow Statement is a read-only derived report. It does not add a new operational CSV file.

Inputs:

```text
data/erp/chart_of_accounts.csv
data/erp/fiscal_periods.csv
data/erp/journal_entries.csv
data/erp/journal_entry_lines.csv
data/erp/financial_close_runs.csv
data/erp/financial_statement_mappings.json
```

`data/erp/financial_statement_mappings.json` purpose:

- Identifies cash accounts through `cash_account_codes` and `cash_account_patterns`.
- Configures `operating_account_types`.
- Supports `investing_account_codes` and `investing_account_patterns`.
- Supports `financing_account_codes` and `financing_account_patterns`.
- Supports `non_cash_adjustment_account_codes` and `non_cash_adjustment_account_patterns`.
- Provides optional working-capital code/pattern defaults for statement classification.

The mapping file is a lightweight financial statement classification scaffold. It is not Cash Management, bank account master data, bank ledger posting, or bank reconciliation. Detailed GAAP cash flow classification requires explicit account mapping beyond the safe defaults.

Cash Flow row fields:

```text
section
activity_type
account_code
account_name
account_type
cash_account_code
cash_account_name
journal_id
journal_number
posting_date
period_id
description
cash_inflow
cash_outflow
net_cash_flow
classification_basis
classification_note
```

Cash Flow report fields:

```text
beginning_cash_balance
operating_cash_flow
investing_cash_flow
financing_cash_flow
unclassified_cash_flow
net_change_in_cash
ending_cash_balance
calculated_ending_cash_balance
cash_reconciliation_difference
is_reconciled
row_count
cash_account_count
generated_at
fiscal_year
period_id
start_date
end_date
period_status
close_status
close_run_number
filters_applied
report_basis
report_basis_note
mapping_basis
mapping_status
mapping_message
cash_account_codes
```

Calculation contract:

- Report defaults to Journal Entries with `status = Posted`.
- Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded by default; Voided journals never contribute.
- Beginning cash is posted cash-account activity before report start date.
- Ending cash is posted cash-account activity through the report end/as-of date.
- Cash account debit activity increases cash and credit activity decreases cash.
- Counterpart accounts in the same journal classify cash movement into Operating Activities, Investing Activities, Financing Activities, or Unclassified Cash Activity.
- Revenue and Expense counterpart activity defaults to Operating Activities.
- Asset counterpart activity defaults to Investing Activities unless identified as cash or working-capital-related.
- Liability and Equity counterpart activity defaults to Financing Activities unless mapped otherwise.
- Internal cash-to-cash transfers are surfaced with zero report net cash flow so they do not inflate operating, investing, or financing totals.
- Missing or incomplete cash mapping returns a clean `mapping_status` and `mapping_message` instead of an error.
- Report reads do not mutate CSV or JSON files and do not append workflow audit events.

## ERP-04-01 Vendors Operational File

`data/erp/vendors.csv` is the operational Accounts Payable vendor master file. It is maintained by `app/backend/erp_vendors.py` and written only by confirmed commit endpoints.

Fields:

```text
vendor_id
vendor_number
vendor_name
vendor_type
tax_id
payment_terms
default_currency
status
address_line1
address_line2
city
state
postal_code
country
contact_name
contact_email
contact_phone
banking_reference
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported vendor statuses:

```text
Draft
Active
On Hold
Blocked
Inactive
```

Only Active vendors are transaction eligible for AP invoice, purchase order, and future payment workflows. Draft, On Hold, Blocked, and Inactive vendors are not eligible. Inactive-to-Active reactivation is deferred to a future explicit workflow. `source_operation_id` links each committed vendor version to the corresponding event in `metadata/workflow_operations.json`.

## ERP-04-02 Purchase Requisitions Operational Files

`data/erp/requisitions.csv` is the operational Procurement purchase requisition header file. It is maintained by `app/backend/erp_purchase_requisitions.py` and written only by confirmed commit endpoints.

Header fields:

```text
requisition_id
requisition_number
requester
department
cost_center
requested_date
needed_by_date
preferred_vendor_id
business_justification
status
approval_status
total_amount
currency
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
canceled_at
canceled_by
cancel_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/requisition_lines.csv` is the operational Procurement purchase requisition line file.

Line fields:

```text
requisition_line_id
requisition_id
line_number
item_description
category
quantity
unit_price
line_amount
gl_account_code
department
project
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported requisition statuses:

```text
Draft
Pending Approval
Approved
Rejected
Converted to PO
Canceled
```

Draft requisitions may be edited. Pending Approval requisitions may be approved or rejected. Draft and Rejected requisitions may be canceled. Approved requisitions can be converted by the Purchase Orders workflow. Conversion commits update the source requisition to Converted to PO. Converted to PO and Canceled requisitions are immutable. Preferred vendors validate against `data/erp/vendors.csv` through the Active-only vendor eligibility helper. Optional GL account codes validate against `data/erp/chart_of_accounts.csv` for Active posting accounts.

## ERP-04-03 Purchase Orders Operational Files

`data/erp/purchase_orders.csv` is the operational Procurement purchase order header file. It is maintained by `app/backend/erp_purchase_orders.py` and written only by confirmed commit endpoints.

Header fields:

```text
po_id
po_number
source_requisition_id
vendor_id
buyer
department
cost_center
order_date
expected_delivery_date
payment_terms
currency
status
approval_status
subtotal_amount
tax_amount
shipping_amount
total_amount
notes
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
issued_at
issued_by
canceled_at
canceled_by
cancel_reason
closed_at
closed_by
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/purchase_order_lines.csv` is the operational Procurement purchase order line file.

Line fields:

```text
po_line_id
po_id
source_requisition_line_id
line_number
item_description
category
quantity_ordered
quantity_received
unit_price
line_amount
gl_account_code
department
project
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported purchase order statuses:

```text
Draft
Pending Approval
Approved
Rejected
Issued
Partially Received
Received
Closed
Canceled
```

Draft POs may be edited. Pending Approval POs may be approved or rejected. Approved POs may be issued or canceled. Draft and Rejected POs may be canceled. Issued and Partially Received POs are eligible for Receiving, and Issued, Partially Received, and Received POs are eligible for AP Invoice Matching. Partially Received, Received, Closed, and Canceled POs are immutable through the PO edit workflow. Conversion from an Approved requisition creates a Draft PO and stores source requisition/line IDs where available. PO vendors validate against `data/erp/vendors.csv` through the Active-only vendor eligibility helper. Optional GL account codes validate against `data/erp/chart_of_accounts.csv` for Active posting accounts. `quantity_received` initializes to zero and is updated by the Receiving workflow.

## ERP-04-04 Receiving Operational Files

`data/erp/receipts.csv` is the operational Procurement receipt header file. It is maintained by `app/backend/erp_receiving.py` and written only by confirmed create or void commit endpoints.

Header fields:

```text
receipt_id
receipt_number
po_id
po_number
vendor_id
received_date
receiver
status
packing_slip_number
carrier
tracking_number
notes
posted_at
posted_by
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/receipt_lines.csv` is the operational Procurement receipt line file.

Line fields:

```text
receipt_line_id
receipt_id
po_line_id
po_id
line_number
item_description
quantity_ordered
quantity_previously_received
quantity_received
quantity_accepted
quantity_rejected
rejection_reason
remaining_quantity
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported receipt statuses:

```text
Posted
Voided
```

Receipt creation is allowed only for Issued or Partially Received purchase orders. Create commits append header/line records, update `data/erp/purchase_order_lines.csv` received quantities, and recalculate PO status to Issued, Partially Received, or Received. Void commits mark the receipt Voided, require a void reason, reverse the receipt-backed PO received quantities, and recalculate PO status. Receipt-backed quantities are exposed by `ReceivingService.get_receipt_backed_po_quantities` for AP invoice matching.

## ERP-05-01 AP Invoices Operational Files

`data/erp/ap_invoices.csv` is the operational Accounts Payable invoice header file. It is maintained by `app/backend/erp_ap_invoices.py` and written only by confirmed commit endpoints.

Header fields:

```text
ap_invoice_id
invoice_number
vendor_id
vendor_invoice_number
invoice_type
po_id
receipt_id
invoice_date
due_date
posting_date
period_id
payment_terms
currency
subtotal_amount
tax_amount
shipping_amount
total_amount
status
match_status
approval_status
payment_status
hold_reason
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
posted_at
posted_by
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/ap_invoice_lines.csv` is the operational AP invoice distribution and PO-matching line file.

Line fields:

```text
ap_invoice_line_id
ap_invoice_id
po_line_id
receipt_line_id
line_number
item_description
category
quantity_invoiced
unit_price
line_amount
gl_account_code
department
project
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/ap_invoice_matches.csv` stores PO/receipt match snapshots generated by PO-backed invoice creation/update and finalized by the match action.

Match fields:

```text
match_id
ap_invoice_id
po_id
receipt_id
po_line_id
receipt_line_id
quantity_ordered
quantity_received
quantity_previously_invoiced
quantity_invoiced
unit_price_po
unit_price_invoice
amount_matched
quantity_variance
price_variance
match_status
created_at
created_by
source_workflow
source_operation_id
```

Supported invoice statuses:

```text
Draft
Pending Match
Match Exception
Pending Approval
Approved
Posted
Rejected
Voided
Payment Scheduled
Paid
```

Supported match statuses:

```text
Not Required
Pending Match
Matched
Match Exception
```

Supported payment statuses:

```text
Not Scheduled
Payment Scheduled
Paid
```

Payment Scheduled and Paid are controlled by ERP-05-02 Payment Runs and are not exposed as direct AP invoice user actions.

Non-PO invoice lines require an Active posting GL account from `data/erp/chart_of_accounts.csv`. PO-backed invoice lines validate against invoice-matching eligible purchase orders, PO vendor, PO lines, and receipt-backed quantities from the Receiving workflow. Posting records status, posting date, period, and audit metadata, but does not create automated General Ledger journal entries yet. `source_operation_id` links each committed invoice, line, and match snapshot to the corresponding event in `metadata/workflow_operations.json`.

## ERP-05-02 Payment Runs Operational Files

`data/erp/payment_runs.csv` is the operational Accounts Payable payment run header file. It is maintained by `app/backend/erp_payment_runs.py` and written only by confirmed commit endpoints.

Header fields:

```text
payment_run_id
payment_run_number
payment_date
payment_method
currency
status
total_invoice_count
total_payment_amount
payment_reference
notes
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
scheduled_at
scheduled_by
paid_at
paid_by
voided_at
voided_by
void_reason
canceled_at
canceled_by
cancel_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/payment_run_lines.csv` is the operational payment run invoice selection and amount file.

Line fields:

```text
payment_run_line_id
payment_run_id
line_number
ap_invoice_id
invoice_number
vendor_id
vendor_invoice_number
due_date
invoice_total_amount
payment_amount
discount_amount
net_payment_amount
payment_status_before
payment_status_after
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported payment run statuses:

```text
Draft
Pending Approval
Approved
Scheduled
Paid
Rejected
Voided
Canceled
```

Payment Runs select eligible AP invoices through the ERP-05-01 AP invoice payment eligibility helper and Active vendor validation. Creation and Draft updates write payment run records without marking AP invoices paid. Schedule commits update included AP invoice `payment_status` values to `Payment Scheduled`. Paid commits require a payment reference and update included AP invoice `payment_status` values to `Paid`. Scheduled void commits revert invoice payment statuses where no later active Scheduled or Paid payment run owns the invoice.

The future Cash Management integration can read Scheduled and Paid obligations through `PaymentRunsService.list_cash_management_obligations` and `GET /api/erp/ap/payment-runs/cash-management-obligations`; `PaymentRunsService.scheduled_ap_obligations` exposes Scheduled-only obligations for AP reporting and future cash planning. ERP-05-02 does not create bank ledger records, bank account master data, bank reconciliation records, payment files, remittance advice, or automated General Ledger payment journals. `source_operation_id` links each committed payment run header and line to the corresponding event in `metadata/workflow_operations.json`.

## ERP-09-01 AP Reporting Data Model

ERP-09-01 adds read-only reports and does not add a new operational CSV file. AP Aging and Vendor Balance reports derive from:

- `data/erp/vendors.csv`.
- `data/erp/ap_invoices.csv`.
- `data/erp/ap_invoice_lines.csv` for future detail drill-through compatibility.
- `data/erp/ap_invoice_matches.csv` for future PO/receipt match drill-through compatibility.
- `data/erp/payment_runs.csv`.
- `data/erp/payment_run_lines.csv`.

AP Aging includes Posted AP invoices only. Draft, Pending Match, Match Exception, Pending Approval, Approved, Rejected, and Voided invoices are excluded. Open invoices with calculated `open_amount > 0` are included by default. Paid zero-open invoices are included only when `include_zero_balance=true`. Payment Scheduled invoices remain open and expose `scheduled_amount`; Paid payment runs reduce open AP balance; Voided and Canceled payment runs do not reduce open AP balance.

AP Aging row fields include vendor id, vendor number, vendor name, vendor status, AP invoice id, invoice number, vendor invoice number, invoice date, due date, payment terms, currency, total amount, paid amount, scheduled amount, open amount, payment status, days past due, aging bucket, last payment run date, last payment reference, and hold/blocked vendor indicator.

Vendor Balance row fields include vendor id, vendor number, vendor name, vendor status, default currency, payment terms, currency, open invoice count, invoice count, total invoice amount, total open amount, current amount, past due amount, scheduled payment amount, paid amount, net payable balance, oldest due date, max days past due, blocked/on-hold indicator, and payment eligibility.

Report totals are grouped by currency through `totals_by_currency`. Top-level totals are populated only for single-currency result sets; multi-currency result sets keep top-level money totals at zero and expose grouped totals to avoid silent currency mixing. Vendor Balance `net_payable_balance` equals `total_open_amount`. GET report calls are read-only, do not create missing CSV files, do not mutate source CSV data, and do not append workflow operation audit events. CSV export remains a near-term reporting follow-up.

## ERP-07-01 Customers Operational File

`data/erp/customers.csv` is the operational Accounts Receivable customer master file. It is maintained by `app/backend/erp_customers.py` and written only by confirmed commit endpoints.

Fields:

```text
customer_id
customer_number
customer_name
customer_type
tax_id
payment_terms
default_currency
credit_limit
status
billing_address_line1
billing_address_line2
billing_city
billing_state
billing_postal_code
billing_country
shipping_address_line1
shipping_address_line2
shipping_city
shipping_state
shipping_postal_code
shipping_country
contact_name
contact_email
contact_phone
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported customer statuses:

```text
Draft
Active
Credit Hold
Blocked
Inactive
```

Only Active customers are eligible for AR invoice creation and cash receipt entry. Credit Hold, Draft, Blocked, and Inactive customers are not invoice eligible. `CustomerManagementService.is_customer_invoice_eligible` exposes the AR invoice gate. `CustomerManagementService.is_customer_on_credit_hold` exposes credit-control state for invoice posting and future collections workflows. `CustomerManagementService.customer_balance_summary` remains a zero-balance scaffold; posted AR invoice balances and unapplied cash are exposed by AR Invoice and Cash Receipt helpers.

Customer Management validates required customer number, customer name, customer type, payment terms, default currency, and billing country. Default currency is normalized to uppercase three-letter format. Credit limit must be valid and greater than or equal to zero. Contact email must be valid when supplied. Inactive-to-Active reactivation is documented as a future explicit workflow and is rejected in ERP-07-01.

## ERP-07-02 AR Invoice Operational Files

`data/erp/ar_invoices.csv` is the operational Accounts Receivable invoice header file. `data/erp/ar_invoice_lines.csv` stores customer invoice detail lines. `data/erp/ar_invoice_distributions.csv` stores accounting distribution scaffolding for debit receivables and credit revenue/tax/shipping plus discount offsets. These files are maintained by `app/backend/erp_ar_invoices.py` and written only by confirmed commit endpoints.

Header fields:

```text
ar_invoice_id
invoice_number
customer_id
customer_number
invoice_date
due_date
posting_date
period_id
payment_terms
currency
subtotal_amount
tax_amount
shipping_amount
discount_amount
total_amount
open_amount
status
approval_status
payment_status
credit_hold_override
credit_hold_override_reason
notes
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
posted_at
posted_by
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Line fields:

```text
ar_invoice_line_id
ar_invoice_id
line_number
item_description
category
quantity
unit_price
line_amount
revenue_account_code
department
project
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Distribution fields:

```text
ar_invoice_distribution_id
ar_invoice_id
distribution_type
line_number
account_code
debit_amount
credit_amount
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported AR invoice statuses:

```text
Draft
Pending Approval
Approved
Posted
Rejected
Voided
```

Supported payment statuses:

```text
Unpaid
Partially Paid
Paid
```

ERP-07-02 sets newly posted invoices to `Unpaid` with `open_amount = total_amount`. ERP-07-03 Cash Receipts update posted invoice `open_amount` and move payment status to `Partially Paid` or `Paid`. Draft, Pending Approval, Approved, Rejected, and Voided invoices do not contribute to open AR helper balances.

`ARInvoicesService.get_open_invoice_balance` returns a posted unpaid/partially-paid invoice balance snapshot. `ARInvoicesService.customer_open_balance` aggregates posted open invoices by customer. `ARInvoicesService.is_cash_receipt_application_eligible` returns true only for posted invoices with open amount greater than zero. `ARInvoicesService.ar_aging_inputs` returns due date, invoice date, customer, invoice number, total amount, open amount, and payment status for Cash Receipts and ERP-07-04 AR Aging reporting.

AR Invoices validate required invoice number, customer, invoice date, due date, payment terms, currency, and invoice lines. Customers must exist and be Active for invoice creation. Credit Hold customers block posting unless a credit-hold override and reason are supplied. Revenue account codes are optional, but supplied codes must reference Active posting Chart of Accounts records. Posting requires posting date and a matching Open fiscal period. Posted and Voided invoices are immutable. Automated GL journal creation is documented as a near-term follow-up; persisted distribution rows retain accounting impact scaffolding.

## ERP-07-03 Cash Receipt Operational Files

`data/erp/cash_receipts.csv` is the operational Accounts Receivable cash receipt header file. `data/erp/cash_receipt_applications.csv` stores invoice application lines and the invoice balance snapshot used for post and void actions. These files are maintained by `app/backend/erp_cash_receipts.py` and written only by confirmed commit endpoints.

Header fields:

```text
cash_receipt_id
receipt_number
customer_id
customer_number
receipt_date
posting_date
period_id
payment_method
payment_reference
currency
receipt_amount
applied_amount
unapplied_amount
status
notes
posted_at
posted_by
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Application fields:

```text
cash_receipt_application_id
cash_receipt_id
line_number
ar_invoice_id
invoice_number
customer_id
invoice_total_amount
invoice_open_amount_before
application_amount
discount_taken
writeoff_amount
invoice_open_amount_after
invoice_payment_status_before
invoice_payment_status_after
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported cash receipt statuses:

```text
Draft
Posted
Voided
```

Draft receipts persist receipt/application rows without mutating AR invoices. Posted receipts reduce selected posted invoice `open_amount`; invoices remain `status = Posted` and payment status becomes `Partially Paid` when open balance remains or `Paid` when open balance reaches zero. Voided receipts restore invoice open amount and payment status from the stored application snapshot when no later balance change makes reversal unsafe.

`applied_amount` is the sum of cash `application_amount` values only. `discount_taken` and `writeoff_amount` reduce invoice open balance but do not consume receipt cash. `unapplied_amount` equals `receipt_amount - applied_amount` and cannot be negative. Empty application lines are allowed for fully unapplied receipts.

Cash Receipts validate unique required receipt number, Active customer, required receipt date, required payment method, payment reference for ACH/Check/Wire/Card/Electronic methods, uppercase three-letter currency, positive receipt amount, same-customer Posted AR invoices, positive application amounts within open invoice balance, nonnegative discounts/writeoffs, Open fiscal period on posting, Draft-only edits, Posted-only voids, and immutable Voided receipts.

Helper surfaces include posted cash receipt history, unapplied cash, customer balance reporting with unapplied cash offset, adjusted AR aging inputs based on invoice open balances, and eligible AR invoice lookup for application selection. Automated GL journal creation and bank deposit matching remain future work; Bank Reconciliation is implemented in Cash Management over posted cash ledger entries.

## ERP-07-04 AR Reporting Data Model

ERP-07-04 adds read-only reports and does not add a new operational CSV file. AR Aging and Customer Balance reports derive from:

- `data/erp/customers.csv`.
- `data/erp/ar_invoices.csv`.
- `data/erp/ar_invoice_lines.csv` for future detail drill-through compatibility.
- `data/erp/cash_receipts.csv`.
- `data/erp/cash_receipt_applications.csv`.

AR Aging includes Posted AR invoices only. Draft, Pending Approval, Approved, Rejected, and Voided invoices are excluded. Open invoices with `open_amount > 0` are included by default. Paid zero-open invoices are included only when `include_zero_balance=true`. Cash Receipt application effects are reflected through the current committed invoice `open_amount` and `payment_status`. Voided cash receipts do not contribute to last-receipt dates or unapplied cash totals.

AR Aging row fields include customer id, customer number, customer name, customer status, invoice id, invoice number, invoice date, due date, payment terms, currency, total amount, open amount, payment status, days past due, aging bucket, last receipt date, credit hold, and invoice eligibility.

Customer Balance row fields include customer id, customer number, customer name, customer status, default currency, currency, credit limit, open invoice count, total invoice amount, total open amount, current amount, past due amount, unapplied cash amount, net balance, oldest due date, max days past due, credit hold, and invoice eligibility.

Report totals are grouped by currency through `totals_by_currency`. Top-level totals are populated only for single-currency result sets; multi-currency result sets keep top-level money totals at zero and expose grouped totals to avoid silent currency mixing. Customer Balance `net_balance` equals `total_open_amount - unapplied_cash_amount` when unapplied cash is included. GET report calls are read-only and do not append workflow operation audit events.

## ERP-06-01 Inventory Operational Files

`data/erp/items.csv` is the operational Inventory item master file. It is maintained by `app/backend/erp_inventory.py` and written only by confirmed commit endpoints.

Item fields:

```text
item_id
item_number
item_name
item_type
category
uom
track_inventory
standard_cost
valuation_method
default_purchase_account_code
inventory_asset_account_code
cogs_account_code
status
effective_date
retired_date
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported item types:

```text
Inventory
Non-Inventory
Service
Consumable
```

Supported item valuation methods:

```text
Standard Cost
Average Cost
FIFO
```

Supported item statuses:

```text
Draft
Active
Blocked
Inactive
Retired
```

Tracked items require a valuation method. Active tracked items require both valuation method and standard cost. Optional item GL account codes validate against `data/erp/chart_of_accounts.csv` for Active posting accounts. Only Active items are transaction eligible for Inventory Transactions. Blocked, Inactive, and Retired items are not transaction eligible. `InventoryItemsService.is_inventory_tracked_item` and `InventoryItemsService.standard_cost_for_item` expose item controls used by ERP-06-02 Inventory Transactions and ERP-06-04 Inventory Valuation reporting.

`data/erp/warehouses.csv` is the operational Inventory warehouse master file. It is maintained by `app/backend/erp_inventory.py` and written only by confirmed commit endpoints.

Warehouse fields:

```text
warehouse_id
warehouse_code
warehouse_name
warehouse_type
site_code
status
manager
address_line1
address_line2
city
state
postal_code
country
allow_negative_stock
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported warehouse types:

```text
Main
Regional
Production
Distribution
Virtual
```

Supported warehouse statuses:

```text
Draft
Active
Blocked
Inactive
Retired
```

Only Active warehouses are transaction eligible for Inventory Transactions. Blocked, Inactive, and Retired warehouses are not transaction eligible. `WarehousesService.is_warehouse_transaction_eligible` exposes that gate for ERP-06-02 Inventory Transactions.

## ERP-06-02 Inventory Transaction Operational Files

`data/erp/inventory_transactions.csv` is the operational Inventory transaction header file. It is maintained by `app/backend/erp_inventory_transactions.py` and written only by confirmed commit endpoints.

Header fields:

```text
inventory_transaction_id
transaction_number
transaction_type
transaction_date
source_document_type
source_document_id
status
reason_code
memo
total_quantity
total_cost
posted_at
posted_by
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/inventory_transaction_lines.csv` is the operational Inventory transaction line file.

Line fields:

```text
inventory_transaction_line_id
inventory_transaction_id
line_number
item_id
item_number
source_warehouse_id
source_warehouse_code
destination_warehouse_id
destination_warehouse_code
quantity
unit_cost
total_cost
movement_direction
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported transaction types:

```text
Receipt
Issue
Transfer
Adjustment
```

Supported transaction statuses:

```text
Draft
Posted
Voided
```

Stock balances are derived, not stored in a separate balance table. `InventoryTransactionsService.current_stock_balances` reads Posted transaction headers and lines only. Draft and Voided transactions do not affect balances. Receipts increase destination warehouse quantity. Issues decrease source warehouse quantity. Transfers decrease source and increase destination warehouse quantity. Adjustment lines use `movement_direction` to increase or decrease the referenced warehouse.

Inventory value in stock balances is derived from transaction line unit cost and total cost. `InventoryTransactionsService.inventory_valuation_input_summary` provides a standard-cost-only summary that feeds ERP-06-04 Inventory Valuation reporting by combining current stock quantities with Item Master standard cost. ERP-06-02 does not create automated General Ledger journal entries for inventory movement accounting.

## ERP-06-03 Inventory Cycle Count Operational Files

`data/erp/cycle_counts.csv` is the operational Inventory cycle count header file. It is maintained by `app/backend/erp_cycle_counts.py` and written only by confirmed commit endpoints.

Header fields:

```text
cycle_count_id
count_number
count_type
warehouse_id
warehouse_code
count_date
status
variance_threshold_quantity
variance_threshold_value
total_line_count
total_system_quantity
total_counted_quantity
total_variance_quantity
total_variance_value
adjustment_transaction_id
notes
started_at
started_by
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
posted_at
posted_by
canceled_at
canceled_by
cancel_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/cycle_count_lines.csv` is the operational Inventory cycle count line file.

Line fields:

```text
cycle_count_line_id
cycle_count_id
line_number
item_id
item_number
item_name
warehouse_id
warehouse_code
system_quantity
counted_quantity
variance_quantity
unit_cost
variance_value
variance_reason_code
memo
adjustment_transaction_line_id
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported count types:

```text
Cycle
Full
Spot
ABC
```

Supported cycle count statuses:

```text
Draft
Counting
Pending Review
Approved
Posted
Rejected
Canceled
```

Cycle Counts read Active inventory-tracked items from `data/erp/items.csv`, Active warehouses from `data/erp/warehouses.csv`, and posted stock balances derived from `data/erp/inventory_transactions.csv` and `data/erp/inventory_transaction_lines.csv`. System quantity is captured from the posted stock balance helper at create/start time. Variance quantity is counted quantity minus system quantity. Variance value is variance quantity multiplied by Item Master standard cost.

Approved counts can post variances by creating a posted Inventory Transaction of type Adjustment. Positive variances create Increase adjustment lines. Negative variances create Decrease adjustment lines. The count header stores `adjustment_transaction_id`, and count lines store `adjustment_transaction_line_id` where an adjustment line was created. Zero-variance counts can move to Posted without adjustment transaction linkage.

`CycleCountsService.cycle_count_variance_history`, `open_cycle_count_summary`, and `posted_adjustment_linkage_summary` expose reporting-ready read helpers. ERP-06-04 uses posted adjustment transactions, not direct count-line mutation, to reflect Cycle Count effects in Inventory Valuation.

## ERP-06-04 Inventory Valuation Report Model

Inventory Valuation is a read-only derived report. It does not add a new persisted ERP table.

Inputs:

```text
data/erp/items.csv
data/erp/warehouses.csv
data/erp/inventory_transactions.csv
data/erp/inventory_transaction_lines.csv
data/erp/cycle_counts.csv
data/erp/cycle_count_lines.csv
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

Output report fields:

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

Calculation contract:

- Only Inventory Transactions with `status = Posted` are included.
- Draft and Voided inventory transactions are excluded.
- Receipt lines increase destination warehouse quantity.
- Issue lines decrease source warehouse quantity.
- Transfer lines decrease source and increase destination warehouse quantity.
- Adjustment lines use `movement_direction` to increase or decrease warehouse quantity.
- Cycle Count effects are included through posted Inventory Transaction Adjustment records created by the Cycle Counts workflow.
- Item Master Standard Cost is the report valuation basis.
- Average Cost and FIFO remain item metadata values and future operational costing methods; they are not used as costing engines in ERP-06-04.
- Non-inventory-tracked items are excluded.
- Zero-quantity rows are excluded by default unless `include_zero_quantity=true`.
- Missing or invalid Standard Cost does not crash the report; affected rows are valued at `0.00` and surfaced through row/report warning fields.
- Report reads do not mutate operational CSV files.
- Report reads do not append to `metadata/workflow_operations.json`.

## ERP-08-01 Fixed Assets Operational File

`data/erp/fixed_assets.csv` is the operational Asset Register and Acquisition file.

Fields:

```text
asset_id
asset_number
asset_name
asset_category
asset_type
description
acquisition_date
placed_in_service_date
posting_date
period_id
acquisition_cost
salvage_value
depreciable_basis
useful_life_months
depreciation_method
depreciation_start_date
accumulated_depreciation
net_book_value
capitalization_status
status
location
department
custodian
vendor_id
ap_invoice_id
po_id
serial_number
manufacturer
model
asset_account_code
accumulated_depreciation_account_code
depreciation_expense_account_code
gain_loss_account_code
notes
capitalized_at
capitalized_by
retired_at
retired_by
disposed_at
disposed_by
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported asset types:

```text
Equipment
Vehicle
Furniture
Building
Leasehold Improvement
Software
Other
```

Supported depreciation methods:

```text
Straight Line
None
```

Supported capitalization statuses:

```text
Draft
Capitalized
Not Capitalized
```

Supported asset statuses:

```text
Draft
Active
Impaired
Retired
Disposed
```

Validation and derivation contract:

- `asset_number` is required and unique.
- `asset_name`, `asset_category`, `asset_type`, `acquisition_date`, and `depreciation_method` are required.
- Acquisition cost and salvage value must be greater than or equal to zero.
- Salvage value cannot exceed acquisition cost.
- Depreciable basis equals acquisition cost minus salvage value.
- Useful life months are required and greater than zero when depreciation method is not `None`.
- Accumulated depreciation initializes to zero.
- Net book value initializes to acquisition cost.
- Supplied GL account codes must reference Active posting Chart of Accounts rows.
- Capitalization requires placed-in-service data for depreciable assets and validates an Open Fiscal Period when posting date and period are supplied.
- Draft assets may be edited; Active assets are not edited through the draft edit workflow; Retired and Disposed assets are immutable.
- Preview reads do not mutate the file.

Helper contract for future workflows:

- Depreciable asset eligibility returns true only for Active, Capitalized, depreciable assets.
- Active fixed asset lookup returns Active asset records by asset ID or number.
- Book value helper returns acquisition cost, salvage value, depreciable basis, accumulated depreciation, and net book value.
- Asset register reporting inputs return stable register fields without generating depreciation schedules.

ERP-08-01 intentionally does not create depreciation journals, acquisition GL journals, asset transfers, asset disposal records, impairment accounting, or fixed asset close records. ERP-08-02 adds depreciation schedules and posting records separately. ERP-08-03 adds transfer and disposal lifecycle records separately.

## ERP-08-02 Fixed Assets Depreciation Operational Files

`data/erp/depreciation_schedules.csv` stores depreciation schedule headers.

Header fields:

```text
depreciation_schedule_id
schedule_number
asset_id
asset_number
asset_name
depreciation_method
depreciation_start_date
depreciation_end_date
useful_life_months
acquisition_cost
salvage_value
depreciable_basis
prior_accumulated_depreciation
scheduled_depreciation_amount
posted_depreciation_amount
remaining_depreciation_amount
net_book_value_before
net_book_value_after
status
approval_status
posting_date
period_id
journal_id
notes
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
posted_at
posted_by
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/depreciation_schedule_lines.csv` stores generated monthly line records.

Line fields:

```text
depreciation_schedule_line_id
depreciation_schedule_id
asset_id
asset_number
line_number
fiscal_year
period_id
period_number
period_name
depreciation_date
depreciation_amount
accumulated_depreciation_after
net_book_value_after
status
posted_at
posted_by
journal_id
journal_line_reference
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported schedule statuses:

```text
Draft
Pending Approval
Approved
Posted
Rejected
Voided
```

Calculation and posting contract:

- Schedule generation is limited to Straight Line assets in ERP-08-02.
- Assets with depreciation method `None` are excluded from schedule generation.
- Assets must be Active, Capitalized, depreciable, and have remaining depreciable basis.
- Monthly depreciation is calculated from depreciable basis divided by useful life months.
- Prior accumulated depreciation reduces remaining scheduled depreciation.
- Final generated line adjusts rounding so the schedule total equals remaining depreciable basis.
- Posting requires an Open Fiscal Period and valid depreciation expense plus accumulated depreciation posting accounts.
- Posting updates `data/erp/fixed_assets.csv` accumulated depreciation and net book value.
- Schedule and line reads do not mutate CSV files.
- GL depreciation journal creation and posted depreciation reversal remain future controlled workflows.

## ERP-08-03 Fixed Assets Transfer and Disposal Operational Files

`data/erp/fixed_asset_transfers.csv` stores asset movement records.

Transfer fields:

```text
fixed_asset_transfer_id
transfer_number
asset_id
asset_number
asset_name
transfer_date
status
approval_status
from_location
to_location
from_department
to_department
from_custodian
to_custodian
reason_code
notes
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
posted_at
posted_by
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/fixed_asset_disposals.csv` stores asset disposal records.

Disposal fields:

```text
fixed_asset_disposal_id
disposal_number
asset_id
asset_number
asset_name
disposal_date
posting_date
period_id
disposal_method
status
approval_status
acquisition_cost
accumulated_depreciation
net_book_value_before_disposal
disposal_proceeds
disposal_costs
gain_loss_amount
asset_account_code
accumulated_depreciation_account_code
gain_loss_account_code
cash_or_receivable_account_code
journal_id
buyer_or_recipient
reference_number
notes
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
posted_at
posted_by
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported lifecycle statuses:

```text
Draft
Pending Approval
Approved
Posted
Rejected
Voided
```

Supported disposal methods:

```text
Sale
Scrap
Donation
Retirement
Trade-In
Loss/Theft
Other
```

Lifecycle contract:

- Transfers and disposals require existing Active, Capitalized fixed assets.
- Transfer posting updates `data/erp/fixed_assets.csv` location, department, and custodian.
- Disposal posting updates `data/erp/fixed_assets.csv` status to Disposed, sets `disposed_at` and `disposed_by`, and sets active net book value to `0.00`.
- Disposal records preserve acquisition cost, accumulated depreciation, and net book value before disposal.
- Disposal gain/loss equals proceeds minus disposal costs minus pre-disposal net book value.
- Disposal posting validates Open Fiscal Period eligibility and blocks Approved unposted depreciation schedules for the asset.
- Supplied disposal GL account codes must reference Active posting Chart of Accounts rows.
- Draft lifecycle records may be edited; Posted and Voided lifecycle records are immutable.
- Transfer, disposal, fixed asset, and audit reads do not mutate CSV or JSON files.
- GL disposal journal creation, transfer reversal, disposal reversal, and impairment accounting remain future controlled workflows. Financial Close Dashboard evidence was implemented later in ERP-09-03.

## ERP-08-04 Fixed Assets Reporting Data Model

ERP-08-04 adds read-only reports and does not add a new operational CSV file. Fixed Asset Register, Depreciation Forecast, and Disposal Register reports derive from:

- `data/erp/fixed_assets.csv`
- `data/erp/depreciation_schedules.csv`
- `data/erp/depreciation_schedule_lines.csv`
- `data/erp/fixed_asset_transfers.csv`
- `data/erp/fixed_asset_disposals.csv`

Fixed Asset Register row fields:

```text
asset_id
asset_number
asset_name
asset_category
asset_type
capitalization_status
status
acquisition_date
placed_in_service_date
acquisition_cost
salvage_value
depreciable_basis
accumulated_depreciation
net_book_value
depreciation_method
useful_life_months
depreciation_start_date
location
department
custodian
vendor_id
ap_invoice_id
po_id
last_transfer_date
disposal_date
disposal_method
gain_loss_amount
lifecycle_note
```

Depreciation Forecast row fields:

```text
asset_id
asset_number
asset_name
asset_category
asset_type
depreciation_method
depreciation_start_date
useful_life_months
acquisition_cost
salvage_value
depreciable_basis
accumulated_depreciation
net_book_value
remaining_depreciable_amount
remaining_life_months
forecast_period_id
forecast_period_name
forecast_date
forecast_depreciation_amount
projected_accumulated_depreciation
projected_net_book_value
forecast_note
```

Disposal Register row fields:

```text
fixed_asset_disposal_id
disposal_number
asset_id
asset_number
asset_name
asset_category
asset_type
disposal_date
posting_date
period_id
disposal_method
status
approval_status
acquisition_cost
accumulated_depreciation
net_book_value_before_disposal
disposal_proceeds
disposal_costs
gain_loss_amount
journal_id
buyer_or_recipient
reference_number
posted_at
posted_by
```

Report-level totals are returned in API payloads and are not persisted. Report GET calls are read-only, do not create missing CSV files, do not mutate source CSV data, and do not append workflow operation audit events. CSV export remains a near-term reporting follow-up.

## ERP-09-03 Financial Close Operational Files

`data/erp/financial_close_runs.csv` stores committed readiness, Soft Close, and Final Close run records. It is maintained by `app/backend/erp_financial_close.py` and written only by confirmed commit endpoints.

Financial close run fields:

```text
close_run_id
close_run_number
fiscal_year
period_id
period_number
period_name
close_type
status
readiness_status
hard_blocker_count
warning_count
passed_check_count
failed_check_count
generated_at
generated_by
soft_closed_at
soft_closed_by
final_closed_at
final_closed_by
reopened_at
reopened_by
notes
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/financial_close_check_results.csv` stores committed module-by-module close evidence.

Financial close check result fields:

```text
close_check_result_id
close_run_id
check_code
module
domain
check_name
severity
status
record_count
amount
currency
details_summary
evidence_reference
created_at
created_by
source_workflow
source_operation_id
```

Supported close types:

```text
Readiness Check
Soft Close
Final Close
```

Supported close run statuses:

```text
Ready
Blocked
Soft Closed
Closed
```

Supported check severities:

```text
Pass
Warning
Hard Blocker
```

Financial Close reads the existing operational files for Fiscal Periods, Journal Entries, AP Invoices, Payment Runs, AR Invoices, Cash Receipts, Inventory Transactions, Cycle Counts, Depreciation Schedules, Fixed Asset Transfers, Fixed Asset Disposals, and Fixed Assets. Soft Close and Final Close also update `data/erp/fiscal_periods.csv` through the existing Fiscal Period workflow. Preview calls do not write close, period, source, or audit files.

## ERP-10-01 Administration Configuration Files

ERP Administration configuration files are maintained by `app/backend/erp_admin_config.py` and written only by confirmed commit endpoints. List and preview calls do not create or mutate these files.

Supported configuration statuses:

```text
Draft
Active
Inactive
Retired
```

`data/erp/approval_rules.csv` fields:

```text
approval_rule_id
rule_code
rule_name
module
workflow
threshold_amount
currency
approver_role
status
effective_date
retired_date
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/payment_terms.csv` fields:

```text
payment_terms_id
terms_code
terms_name
due_days
discount_days
discount_percent
status
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/tax_codes.csv`, `numbering_sequences.csv`, `reason_codes.csv`, `posting_rules.csv`, and `currencies.csv` store compact ERP-wide configuration catalogs. Each file includes a generated id, a unique code, configuration-specific fields, `status`, and the standard created/updated/source workflow metadata.

ERP-14 extends `data/erp/posting_rules.csv` with optional accounting setup columns while keeping older compact records compatible.

Posting rule fields:

```text
posting_rule_id
rule_code
rule_name
module
workflow
source_document_type
accounting_event
debit_account_code
credit_account_code
offset_account_code
clearing_account_code
control_account_code
gain_account_code
loss_account_code
cash_account_code
priority
status
effective_date
retired_date
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/module_settings.json` stores a JSON array of typed module settings with these fields:

```text
setting_id
module
setting_key
setting_value
setting_type
status
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Validation contract:

- Configuration codes are required and unique within each catalog.
- Module settings are unique by `module` plus `setting_key`.
- Currency values normalize to uppercase and must be three alphabetic characters.
- Threshold, tax, discount, due-day, numbering, padding, and decimal-place values must be nonnegative numeric values.
- Posting rules validate supplied account-role columns against Active posting Chart of Accounts records.
- Helper surfaces return Active records only and exclude Retired configuration records.

ERP-10-01 intentionally did not retrofit existing domain workflows to consume these helpers. RBAC enforcement was added later in ERP-10-02.

## ERP-15-01 Configuration Resolver Data Behavior

`app/backend/erp_config_resolver.py` reads the ERP Administration configuration files created in ERP-10 and exposes Active-only resolver helpers. The resolver does not create new data files and GET endpoints do not append workflow audit events.

Resolver inputs:

```text
data/erp/approval_rules.csv
data/erp/payment_terms.csv
data/erp/tax_codes.csv
data/erp/numbering_sequences.csv
data/erp/reason_codes.csv
data/erp/posting_rules.csv
data/erp/currencies.csv
data/erp/module_settings.json
```

Selected workflow commits may update `data/erp/numbering_sequences.csv` by incrementing `next_number` only after the parent document has been persisted successfully. Preview calls compute the same candidate number without mutation. Parent workflow audit events record practical numbering consumption details in `result_summary`; resolver GET calls remain non-auditing.

Active currency, payment terms, reason-code, approval-rule, posting-rule, and module-setting lookups are derived from existing configuration rows. Inactive and Retired records are excluded from Active resolver results.

## ERP-15-02 Configuration Resolver Data Behavior

ERP-15-02 keeps the resolver data model on the existing ERP Administration configuration files. It does not introduce a database, warehouse, or new operational resolver table.

Additional resolver-derived metadata now appears in selected workflow preview payloads and audit `result_summary` objects where practical:

```text
numbering_sequence_code
generated_document_number
currency_validation_source
payment_terms_source
tax_code_applied
reason_code_source
approval_rule_applied
module_settings_applied
```

The metadata is derived from:

- `data/erp/numbering_sequences.csv` for proposed and consumed document numbers.
- `data/erp/payment_terms.csv` for terms source, due days, and due-date suggestions.
- `data/erp/tax_codes.csv` for tax-code source and configured-rate tax previews.
- `data/erp/reason_codes.csv` for configured, inactive, or manual reason-code source evidence.
- `data/erp/approval_rules.csv` for rule code, threshold amount, and approver role metadata.
- `data/erp/module_settings.json` for configured/default module setting source evidence.

Preview reads do not mutate the source files. Commit paths that consume a numbering sequence increment `next_number` only after the parent document record has been persisted successfully. Failed commits and manual document numbers leave `numbering_sequences.csv` unchanged.

## ERP-10-02 RBAC and Audit Log Files

`data/erp/rbac_matrix.json` stores the baseline local role/permission model used by the ERP RBAC helper. It is a configuration scaffold and is not appended by workflow commits.

Top-level fields:

```text
status
default_user
default_role
headers
permissions
roles
```

Default local context:

```text
X-ERP-User -> system.local
X-ERP-Role -> System Admin
```

`metadata/workflow_operations.json` remains the append-only workflow audit ledger. ERP-10-02 does not change the required historical event fields, but future guarded commit events may include:

```text
role
permission_checked
authorization_result
```

The Audit Log reader treats older events without those fields as legacy records and reports the missing RBAC metadata as `not_recorded`.

## Target Operational ERP Files

Some roadmap domain files are not present yet.

| Target File | Status | Existing Source Analogue |
| --- | --- | --- |
| `data/erp/chart_of_accounts.csv` | Present | `data/synthetic/netsuite/chart_of_accounts.csv` |
| `data/erp/journal_entries.csv` | Present | `data/synthetic/netsuite/journal_entries.csv` |
| `data/erp/journal_entry_lines.csv` | Present | `data/synthetic/netsuite/journal_entry_lines.csv` |
| `data/erp/fiscal_periods.csv` | Present | `data/synthetic/netsuite/accounting_periods.csv` |
| `data/erp/financial_close_runs.csv` | Present | `data/synthetic/netsuite/fiscal_close_status.csv` |
| `data/erp/financial_close_check_results.csv` | Present | `data/synthetic/netsuite/fiscal_close_status.csv` |
| `data/erp/budget_versions.csv` | Present | `data/synthetic/netsuite/budget_versions.csv` |
| `data/erp/budget_lines.csv` | Present | `data/synthetic/netsuite/budget_actuals.csv` |
| `data/erp/vendors.csv` | Present | `data/synthetic/netsuite/vendors.csv` |
| `data/erp/ap_invoices.csv` | Present | `data/synthetic/netsuite/vendor_bills.csv` |
| `data/erp/ap_invoice_lines.csv` | Present | `data/synthetic/netsuite/vendor_bill_lines.csv` |
| `data/erp/ap_invoice_matches.csv` | Present | None found |
| `data/erp/payment_runs.csv` | Present | None found |
| `data/erp/payment_run_lines.csv` | Present | None found |
| `data/erp/customers.csv` | Present | `data/synthetic/netsuite/customers.csv` |
| `data/erp/ar_invoices.csv` | Present | `data/synthetic/netsuite/invoices.csv` |
| `data/erp/ar_invoice_lines.csv` | Present | `data/synthetic/netsuite/invoice_lines.csv` |
| `data/erp/ar_invoice_distributions.csv` | Present | None found |
| `data/erp/cash_receipts.csv` | Present | `data/synthetic/netsuite/payments.csv` |
| `data/erp/cash_receipt_applications.csv` | Present | None found |
| `data/erp/bank_accounts.csv` | Present | Bank references in simulator payment/vendor data |
| `data/erp/cash_ledger_entries.csv` | Present | `data/synthetic/netsuite/payments.csv`, transaction lines |
| `data/erp/bank_statements.csv` | Present | Bank statement references in payment/source banking data |
| `data/erp/bank_statement_lines.csv` | Present | Payment/reference/date/amount fields in source payment extracts |
| `data/erp/bank_reconciliations.csv` | Present | Period close/cash reconciliation concepts |
| `data/erp/bank_reconciliation_matches.csv` | Present | Payment reference and amount/date matching concepts |
| `data/erp/requisitions.csv` | Present | None found |
| `data/erp/requisition_lines.csv` | Present | None found |
| `data/erp/purchase_orders.csv` | Present | `data/synthetic/netsuite/purchase_orders.csv` |
| `data/erp/purchase_order_lines.csv` | Present | `data/synthetic/netsuite/purchase_order_lines.csv` |
| `data/erp/receipts.csv` | Present | `data/synthetic/sap_hana/goods_receipts.csv` |
| `data/erp/receipt_lines.csv` | Present | `data/synthetic/sap_hana/goods_receipts.csv` |
| `data/erp/items.csv` | Present | `data/synthetic/netsuite/items.csv`, `data/synthetic/sap_hana/material_master.csv` |
| `data/erp/warehouses.csv` | Present | `data/synthetic/sap_hana/storage_locations.csv` |
| `data/erp/inventory_transactions.csv` | Present | `data/synthetic/sap_hana/inventory_movements.csv` |
| `data/erp/inventory_transaction_lines.csv` | Present | `data/synthetic/sap_hana/inventory_movements.csv` |
| `data/erp/cycle_counts.csv` | Present | `data/synthetic/sap_hana/inventory_movements.csv` |
| `data/erp/cycle_count_lines.csv` | Present | `data/synthetic/sap_hana/inventory_movements.csv` |
| `data/erp/fixed_assets.csv` | Present | None found |
| `data/erp/depreciation_schedules.csv` | Present | None found |
| `data/erp/depreciation_schedule_lines.csv` | Present | None found |
| `data/erp/fixed_asset_transfers.csv` | Present | None found |
| `data/erp/fixed_asset_disposals.csv` | Present | None found |
| `data/erp/accounting_configuration_diagnostics.csv` | Present | None found |
| `data/erp/accounting_remediation_runs.csv` | Present | None found |
| `data/erp/accounting_remediation_actions.csv` | Present | None found |
| `data/erp/posting_rule_templates.json` | Present | None found |
| `data/erp/approval_rules.csv` | Present | None found |
| `data/erp/payment_terms.csv` | Present | Vendor/customer/payment terms fields in simulator records |
| `data/erp/tax_codes.csv` | Present | Tax amount fields in invoice/order records |
| `data/erp/numbering_sequences.csv` | Present | None found |
| `data/erp/reason_codes.csv` | Present | Reason/status fields across workflow records |
| `data/erp/posting_rules.csv` | Present | Chart of Accounts and journal line account references |
| `data/erp/currencies.csv` | Present | Currency fields across invoice/order records |
| `data/erp/module_settings.json` | Present | Simulator environment config only |
| `data/erp/rbac_matrix.json` | Present | Monitoring user-access schemas and roadmap role model |
| `metadata/workflow_operations.json` | Present | ERP workflow operation audit ledger |

## ERP-11-01 Cash Management Operational Files

`data/erp/bank_accounts.csv` stores committed bank account master records.

Fields:

```text
bank_account_id
bank_account_code
bank_account_name
bank_name
account_type
currency
gl_account_code
status
opening_balance
opening_balance_date
current_balance
last_activity_date
masked_account_number
routing_reference
notes
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported bank account statuses:

```text
Draft
Active
Inactive
Closed
```

`data/erp/cash_ledger_entries.csv` stores committed cash book entries. Posting and voiding update the entry status and refresh the related bank account current balance.

Fields:

```text
cash_ledger_entry_id
cash_entry_number
bank_account_id
bank_account_code
transaction_date
posting_date
period_id
transaction_type
direction
source_module
source_document_type
source_document_id
payment_method
payment_reference
currency
amount
debit_account_code
credit_account_code
status
reconciled_status
memo
posted_at
posted_by
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported cash ledger statuses:

```text
Draft
Posted
Voided
```

The Cash Position report is derived and does not create a separate operational CSV. It reads opening balances plus Posted cash ledger activity.

## ERP-11-02 Bank Reconciliation Operational Files

`data/erp/bank_statements.csv` stores committed bank statement headers.

Fields:

```text
bank_statement_id
statement_number
bank_account_id
bank_account_code
statement_start_date
statement_end_date
opening_balance
closing_balance
currency
status
line_count
total_debits
total_credits
source_type
notes
submitted_at
submitted_by
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/bank_statement_lines.csv` stores committed bank statement detail lines.

Fields:

```text
bank_statement_line_id
bank_statement_id
line_number
transaction_date
description
reference_number
direction
amount
currency
running_balance
matched_status
matched_cash_ledger_entry_id
match_id
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/bank_reconciliations.csv` stores reconciliation headers, balances, approval/posting lifecycle fields, and derived difference fields.

Fields:

```text
bank_reconciliation_id
reconciliation_number
bank_account_id
bank_account_code
bank_statement_id
statement_number
reconciliation_date
status
approval_status
book_balance
statement_balance
matched_book_amount
matched_statement_amount
unreconciled_book_amount
unreconciled_statement_amount
reconciliation_difference
is_reconciled
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
posted_at
posted_by
reopened_at
reopened_by
reopen_reason
voided_at
voided_by
void_reason
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

`data/erp/bank_reconciliation_matches.csv` stores match evidence between bank statement lines and cash ledger entries.

Fields:

```text
bank_reconciliation_match_id
bank_reconciliation_id
bank_statement_line_id
cash_ledger_entry_id
match_type
match_status
statement_amount
ledger_amount
difference_amount
match_confidence
matched_at
matched_by
memo
created_at
created_by
source_workflow
source_operation_id
```

Supported statement statuses are Draft, Submitted, and Voided. Supported reconciliation statuses are Draft, Matching, Pending Approval, Approved, Posted, Rejected, Reopened, and Voided. Posting a reconciliation updates matched `cash_ledger_entries.csv` rows to `reconciled_status=Reconciled`; reopening releases them back to Unreconciled where safe.

The Bank Reconciliation Status report is derived and does not create a separate operational CSV.

## ERP-12-01 Budget Management Operational Files

`data/erp/budget_versions.csv` stores committed budget version headers and lifecycle metadata.

Fields:

```text
budget_version_id
budget_version_code
budget_version_name
fiscal_year
scenario
status
approval_status
currency
description
total_budget_amount
line_count
submitted_at
submitted_by
approved_at
approved_by
rejected_at
rejected_by
rejection_reason
activated_at
activated_by
locked_at
locked_by
archived_at
archived_by
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported budget version statuses:

```text
Draft
Pending Approval
Approved
Active
Locked
Rejected
Archived
```

`data/erp/budget_lines.csv` stores account, period, dimension, amount, and lifecycle detail rows for budget versions.

Fields:

```text
budget_line_id
budget_version_id
budget_version_code
fiscal_year
period_id
period_number
account_code
account_name
account_type
department
project
budget_amount
currency
line_status
memo
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported budget line statuses:

```text
Active
Voided
```

Budget version and line writes are performed only by confirmed commit endpoints. Version creation and line creation/update/voiding append workflow audit events to `metadata/workflow_operations.json`; preview and list calls are non-mutating. Only one Active budget version is allowed for the same fiscal year, scenario, and currency. Locked and Archived versions are immutable.

Budget line validation requires an existing budget version, fiscal period alignment with the version fiscal year, an Active posting Chart of Accounts record, a nonnegative budget amount, matching currency, and a unique combination of budget version, account, period, department, and project among non-Voided lines.

The Budget vs Actual report is derived and does not create a separate operational CSV. Inputs:

```text
data/erp/budget_versions.csv
data/erp/budget_lines.csv
data/erp/chart_of_accounts.csv
data/erp/fiscal_periods.csv
data/erp/journal_entries.csv
data/erp/journal_entry_lines.csv
```

Output row fields:

```text
budget_version_id
budget_version_code
budget_version_name
scenario
fiscal_year
period_id
period_number
account_code
account_name
account_type
department
project
currency
budget_amount
actual_amount
variance_amount
variance_percent
variance_status
activity_count
```

Calculation contract:

- Only Journal Entries with `status = Posted` are included in actuals.
- Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded.
- Revenue, Liability, and Equity actuals use credit minus debit; Asset, Expense, and other account types use debit minus credit.
- Variance equals actual minus budget.
- Expense variance is favorable when actual is below budget; other account types are favorable when actual is above budget.
- Budget rows are included by default; zero-budget actual rows are opt-in.
- Report reads do not create missing CSV files, mutate budget or GL data, or append workflow audit events.

## ERP-12-02 Forecast Management Operational Files

`data/erp/forecast_versions.csv` stores committed forecast version headers, scenario/cycle metadata, optional baseline budget references, lifecycle status, totals, and audit source fields.

`data/erp/forecast_lines.csv` stores forecast account, period, dimension, amount, currency, driver, assumption, status, memo, and audit source fields.

`data/erp/forecast_assumptions.csv` stores governed forecast driver assumptions by forecast version.

Supported forecast version statuses:

```text
Draft
Pending Approval
Approved
Active
Locked
Rejected
Archived
```

Supported forecast line statuses are Active and Voided. Supported forecast assumption statuses are Active and Inactive.

Forecast version, line, and assumption writes are performed only by confirmed commit endpoints. Preview and report calls are non-mutating. Only one Active forecast version is allowed for the same fiscal year, scenario, forecast cycle, and currency. Locked and Archived versions are immutable.

Forecast line validation requires an existing Draft forecast version, fiscal period alignment with the forecast fiscal year, an Active posting Chart of Accounts record, a numeric forecast amount, matching currency, optional Active assumption reference, and a unique combination of forecast version, account, period, department, and project among non-Voided lines. When driver value and driver rate are supplied, the forecast amount must match the driver calculation.

The Forecast vs Budget/Actual report is derived and does not create a separate operational CSV. Inputs:

```text
data/erp/forecast_versions.csv
data/erp/forecast_lines.csv
data/erp/forecast_assumptions.csv
data/erp/budget_versions.csv
data/erp/budget_lines.csv
data/erp/chart_of_accounts.csv
data/erp/fiscal_periods.csv
data/erp/journal_entries.csv
data/erp/journal_entry_lines.csv
```

Output row fields include forecast version, budget version, fiscal period, account, department, project, budget amount, forecast amount, actual amount, Forecast vs Budget amount/percent, Actual vs Forecast amount/percent, Actual vs Budget amount/percent, variance status, currency, actual activity count, and last actual posting date.

Calculation contract:

- Only Journal Entries with `status = Posted` are included in actuals.
- Draft, Pending Approval, Approved, Rejected, and Voided journals are excluded.
- Selected budget versions take precedence, then forecast baseline budget references, then active budget fallback.
- Selected forecast versions take precedence, then active forecast fallback.
- Revenue, Liability, and Equity actuals use credit minus debit; Asset, Expense, and other account types use debit minus credit.
- Variance percentages handle zero denominators safely.
- Report reads do not mutate forecast, budget, or GL data, and do not append workflow audit events.

## ERP-14-01 Accounting Configuration Diagnostics Files

`data/erp/accounting_configuration_diagnostics.csv` stores committed setup diagnostic evidence. It is written only by the confirmed Accounting Configuration diagnostics commit endpoint. Live diagnostics, coverage, resolver, and preview calls do not persist rows.

Fields:

```text
accounting_diagnostic_id
diagnostic_run_number
module
domain
workflow
source_document_type
accounting_event
severity
status
check_code
check_name
required_account_role
configured_account_code
configured_account_name
account_valid
issue_summary
recommended_remediation
evidence_reference
created_at
created_by
source_workflow
source_operation_id
```

Supported diagnostic severities:

```text
Pass
Warning
Hard Blocker
```

Supported diagnostic statuses:

```text
Ready
Needs Configuration
Invalid Configuration
Not Applicable
```

Diagnostic inputs:

```text
data/erp/posting_rules.csv
data/erp/chart_of_accounts.csv
data/erp/bank_accounts.csv
data/erp/items.csv
data/erp/fixed_assets.csv
data/erp/fixed_asset_disposals.csv
```

Committed diagnostic rows include `source_workflow = Accounting Configuration Diagnostics` and the audit `source_operation_id` created for the commit. The analytics taxonomy reads this file as record type `accounting_configuration_diagnostic` under Administration / Accounting Configuration Diagnostics.

## ERP-14-02 Accounting Configuration Remediation Files

`data/erp/accounting_remediation_runs.csv` stores remediation plan headers.

Fields:

```text
remediation_run_id
remediation_run_number
diagnostic_run_number
status
source_diagnostic_count
proposed_action_count
applied_action_count
skipped_action_count
validation_error_count
hard_blocker_count_before
hard_blocker_count_after
warning_count_before
warning_count_after
readiness_status_before
readiness_status_after
notes
applied_at
applied_by
created_at
created_by
updated_at
updated_by
source_workflow
source_operation_id
```

Supported remediation run statuses:

```text
Draft
Ready
Applied
Partially Applied
Failed
Canceled
```

`data/erp/accounting_remediation_actions.csv` stores proposed setup actions by diagnostic finding.

Fields:

```text
remediation_action_id
remediation_run_id
diagnostic_id
check_code
module
workflow
source_document_type
accounting_event
action_type
target_config_type
target_record_id
target_rule_code
account_role
proposed_account_code
proposed_account_name
current_account_code
validation_status
action_status
issue_summary
recommended_remediation
applied_at
applied_by
created_at
created_by
source_workflow
source_operation_id
```

Supported remediation action statuses:

```text
Proposed
Ready
Applied
Skipped
Failed
```

`data/erp/posting_rule_templates.json` stores guided setup templates. Each template describes module, workflow, source document type, accounting event, required and optional posting-rule account roles, recommended rule code, remediation guidance, and mapped diagnostic check codes.

Remediation preview calls are non-mutating. Generate commits write run/action records only. Apply commits create or update `data/erp/posting_rules.csv` records where account selections validate against Active posting Chart of Accounts rows. Applied, Failed, and Canceled runs are immutable.

## Data Model Recommendation

Keep generated source extracts and committed ERP records separate:

```text
data/synthetic/*     generated source-system extracts
data/erp/*           user/workflow committed ERP records
metadata/*           platform audit and workflow operation logs
```

This avoids contaminating source-simulator behavior with product workflow state, and it allows tests to prove that previews are non-mutating and commits are auditable.
