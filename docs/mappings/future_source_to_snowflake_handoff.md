# Future Source to Snowflake Handoff

Status: planning only. This repo does not implement Snowflake loading, dbt, Power BI, or SharePoint Reverse ETL.

## Boundary

This repository owns synthetic ERP source generation and source-shaped exports. The downstream repository will own ingestion and transformation:

```text
E:\Data_Platform_Engineer_Cloud_Platform
```

This repo should provide extracts that are realistic enough for downstream:

```text
RAW source extraction
L1 staging
L2 conformed dimensions and facts
L3 marts
Power BI
SharePoint Reverse ETL
pipeline monitoring
```

## Export Shape

Each export batch should include:

```text
data/synthetic/exports/
  batch_YYYYMMDD_HHMMSS/
    manifest.json
    netsuite/
      <source_table>.csv or parquet
    sap_hana/
      <source_table>.csv or parquet
    monitoring/
      source_freshness.csv
      schema_drift_events.csv
      data_quality_issues.csv
```

The manifest should include:

```text
batch_id
generated_at
source_systems
tables
row_counts
min_updated_at
max_updated_at
schema_versions
generation_seed
is_incremental
late_arriving_record_count
soft_delete_count
schema_drift_event_count
```

## Standard Source Metadata

Every source extract should include:

```text
source_system
source_table
source_primary_key
created_at
updated_at
is_deleted
deleted_at
ingestion_batch_id
extracted_at
schema_version
record_hash
```

Downstream ingestion can use `updated_at` and `ingestion_batch_id` for incremental extraction. `record_hash` supports change detection. `is_deleted` and `deleted_at` support soft-delete handling.

## Future Dimension Mappings

### dim_date

Source fields:

```text
transaction_date
posting_date
movement_date
planned_start_date
actual_start_at
detected_at
```

### dim_account

Source tables:

```text
netsuite.chart_of_accounts
netsuite.transaction_lines
netsuite.journal_entry_lines
```

### dim_subsidiary

Source tables:

```text
netsuite.subsidiaries
netsuite.transactions
```

### dim_site

Source tables:

```text
netsuite.locations
sap_hana.plants
sap_hana.site_operations_status
```

### dim_department

Source tables:

```text
netsuite.departments
netsuite.transaction_lines
sap_hana.cost_centers
```

### dim_cost_center

Source tables:

```text
sap_hana.cost_centers
sap_hana.production_orders
sap_hana.goods_issues
```

### dim_profit_center

Source tables:

```text
sap_hana.profit_centers
sap_hana.production_orders
sap_hana.material_cost_records
```

### dim_product

Source tables:

```text
netsuite.items
sap_hana.material_master
```

### dim_material

Source tables:

```text
sap_hana.material_master
sap_hana.batches_lots
sap_hana.inventory_movements
```

### dim_customer

Source tables:

```text
netsuite.customers
netsuite.sales_orders
netsuite.invoices
```

### dim_vendor

Source tables:

```text
netsuite.vendors
netsuite.purchase_orders
netsuite.vendor_bills
```

### dim_work_center

Source tables:

```text
sap_hana.work_centers
sap_hana.routing_operations
sap_hana.production_order_operations
```

### dim_quality_event_type

Source tables:

```text
sap_hana.nonconformance_events
sap_hana.inspection_lots
sap_hana.quality_results
```

## Future Fact Mappings

### fact_gl_activity

Source tables:

```text
netsuite.transactions
netsuite.transaction_lines
netsuite.journal_entries
netsuite.journal_entry_lines
```

### fact_sales_order

Source tables:

```text
netsuite.sales_orders
netsuite.sales_order_lines
netsuite.customers
netsuite.items
```

### fact_invoice

Source tables:

```text
netsuite.invoices
netsuite.invoice_lines
netsuite.payments
```

### fact_ap_bill

Source tables:

```text
netsuite.vendor_bills
netsuite.vendor_bill_lines
netsuite.vendors
```

### fact_procurement

Source tables:

```text
netsuite.purchase_orders
netsuite.purchase_order_lines
netsuite.vendor_bills
sap_hana.goods_receipts
```

### fact_inventory_movement

Source tables:

```text
sap_hana.inventory_movements
sap_hana.goods_receipts
sap_hana.goods_issues
sap_hana.material_master
sap_hana.batches_lots
```

### fact_production_order

Source tables:

```text
sap_hana.production_orders
sap_hana.production_order_operations
sap_hana.routings
sap_hana.routing_operations
```

### fact_quality_event

Source tables:

```text
sap_hana.inspection_lots
sap_hana.quality_results
sap_hana.nonconformance_events
```

### fact_budget

Source tables:

```text
netsuite.budget_versions
netsuite.budget_actuals
```

### fact_forecast

Source tables:

```text
netsuite.forecast_versions
netsuite.budget_actuals
```

## Future Mart Targets

Expected downstream marts:

```text
finance_edw
gl_activity
budget_vs_actual
revenue_operations
procurement_performance
inventory_risk
production_throughput
quality_cost_impact
site_operations_scorecard
executive_ops_summary
```

## Handoff Runbook Summary

1. Generate a seed or incremental batch in this repo.
2. Validate source relationships and metadata fields.
3. Export source batch with manifest.
4. Copy or point downstream ingestion to the export path.
5. Downstream repo loads raw extracts into the target platform.
6. Downstream repo handles L1/L2/L3 modeling, marts, reporting, and reverse ETL.

## Non-Implementation Reminder

Do not add Snowflake loaders, dbt models, Power BI artifacts, or SharePoint Reverse ETL here. Keep this repo focused on source simulation.
