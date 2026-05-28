# NetSuite-Like Domain Model

Status: planned source model. No production implementation exists yet.

## Purpose

Model finance and ERP source data using modern SuiteAnalytics / NetSuite2.com-style extraction assumptions. The data should support downstream finance EDW use cases while remaining source-shaped in this repo.

## Core Design Principles

```text
multi-subsidiary accounting
segmented GL by account, department, class, and location
transaction header and line detail
budget vs actual hooks
month-end close status
created_at and updated_at watermarks
source-system extraction metadata
```

## Reference Entities

### subsidiaries

Represents legal entities and reporting subsidiaries.

Key fields:

```text
subsidiary_id
parent_subsidiary_id
subsidiary_name
country
base_currency
is_elimination
status
created_at
updated_at
```

### accounting_periods

Represents fiscal periods and close state.

Key fields:

```text
accounting_period_id
fiscal_year
period_name
period_start_date
period_end_date
is_adjustment_period
period_status
ap_locked
ar_locked
gl_locked
closed_at
```

### chart_of_accounts

Represents segmented financial accounts.

Key fields:

```text
account_id
account_number
account_name
account_type
normal_balance
parent_account_id
is_posting
is_active
```

### departments

Key fields:

```text
department_id
department_name
department_group
status
```

### classes

Use classes for product family, business line, or service category reporting.

Key fields:

```text
class_id
class_name
product_family
status
```

### locations

Map source locations to sites and warehouses.

Key fields:

```text
location_id
site_id
location_name
city
state_region
country
location_type
status
```

### customers

Key fields:

```text
customer_id
customer_name
customer_type
market_segment
country
credit_limit
payment_terms
status
```

### vendors

Key fields:

```text
vendor_id
vendor_name
vendor_category
risk_tier
country
payment_terms
qualified_supplier_status
status
```

### items

Key fields:

```text
item_id
item_number
item_name
item_type
product_family
biomaterial_category
base_uom
lot_controlled
serial_controlled
cold_chain_required
standard_cost
status
```

## Transaction Entities

### transactions

Header table for NetSuite-style transactions.

Key fields:

```text
transaction_id
transaction_number
transaction_type
transaction_status
subsidiary_id
accounting_period_id
transaction_date
posting_date
currency
exchange_rate
entity_id
memo
created_at
updated_at
```

Transaction types:

```text
Journal
Sales Order
Invoice
Customer Payment
Purchase Order
Vendor Bill
Vendor Payment
Inventory Adjustment
```

### transaction_lines

Line-level detail for financial and operational transactions.

Key fields:

```text
transaction_line_id
transaction_id
line_number
item_id
account_id
department_id
class_id
location_id
quantity
unit_price
debit_amount
credit_amount
net_amount
tax_amount
memo
created_at
updated_at
```

## Finance-Specific Entities

### journal_entries

Can be represented as filtered transaction headers, but a separate export can make downstream extraction more realistic.

Key fields:

```text
journal_entry_id
transaction_id
journal_source
approval_status
reversal_journal_entry_id
created_by_role
```

### journal_entry_lines

Key fields:

```text
journal_entry_line_id
journal_entry_id
account_id
department_id
class_id
location_id
debit_amount
credit_amount
line_memo
```

### invoices and invoice_lines

Invoice source exports should tie to sales orders and customer payments.

Key fields:

```text
invoice_id
sales_order_id
customer_id
invoice_number
invoice_date
due_date
invoice_status
currency
subtotal_amount
tax_amount
total_amount
amount_remaining
```

Line fields:

```text
invoice_line_id
invoice_id
item_id
quantity
unit_price
extended_amount
department_id
class_id
location_id
```

### payments

Key fields:

```text
payment_id
customer_id
invoice_id
payment_date
payment_method
payment_status
payment_amount
currency
```

### purchase_orders and purchase_order_lines

Key fields:

```text
purchase_order_id
vendor_id
po_number
po_date
expected_receipt_date
po_status
buyer
currency
total_amount
```

Line fields:

```text
purchase_order_line_id
purchase_order_id
item_id
quantity_ordered
quantity_received
unit_cost
extended_cost
location_id
department_id
class_id
```

### vendor_bills and vendor_bill_lines

Key fields:

```text
vendor_bill_id
purchase_order_id
vendor_id
bill_number
bill_date
due_date
bill_status
subtotal_amount
tax_amount
total_amount
amount_remaining
```

## Planning and Close Entities

### budget_versions

Key fields:

```text
budget_version_id
version_name
scenario
fiscal_year
status
approved_at
```

### forecast_versions

Key fields:

```text
forecast_version_id
version_name
forecast_cycle
fiscal_year
status
submitted_at
```

### budget_actuals

Key fields:

```text
budget_actual_id
accounting_period_id
account_id
subsidiary_id
department_id
class_id
location_id
budget_version_id
forecast_version_id
actual_amount
budget_amount
forecast_amount
```

### fiscal_close_status

Key fields:

```text
close_status_id
accounting_period_id
subsidiary_id
ap_close_status
ar_close_status
inventory_close_status
gl_close_status
controller_review_status
close_owner
closed_at
```

## Relationships

```text
subsidiaries 1-to-many transactions
accounting_periods 1-to-many transactions
transactions 1-to-many transaction_lines
customers 1-to-many sales_orders
sales_orders 1-to-many invoices
invoices 1-to-many payments
vendors 1-to-many purchase_orders
purchase_orders 1-to-many vendor_bills
items 1-to-many transaction_lines
departments/classes/locations 1-to-many transaction_lines
```

## Synthetic Realism Requirements

The generator should simulate:

```text
multi-currency transactions
intercompany journals
month-end accruals
late vendor bill updates
invoice partial payments
sales order cancellations
backorders
budget and forecast revisions
close locks by module
vendor material risk
cold-chain product indicators
line-level GL segmentation
```

## Future Downstream Alignment

Primary downstream facts:

```text
fact_gl_activity
fact_sales_order
fact_invoice
fact_ap_bill
fact_procurement
fact_budget
fact_forecast
```

Primary downstream dimensions:

```text
dim_account
dim_subsidiary
dim_site
dim_department
dim_customer
dim_vendor
dim_product
dim_date
```
