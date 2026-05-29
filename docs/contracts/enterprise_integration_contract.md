# Enterprise Integration Contract

This ERP simulator is a source-system simulator for NetSuite-like finance and SAP HANA-like manufacturing data. It must remain ingestible by future Fivetran/dlt-style jobs and by a downstream EDW without implementing Snowflake, dbt, or BI models in this repo.

## Conformed Dimensions

| Dimension | ERP source tables | Required alignment |
|---|---|---|
| Site/location | `netsuite.locations`, `sap_hana.plants` | `site_id` must use the shared portfolio site ids: `SITE-ALACHUA`, `SITE-WLAF`, `SITE-EP`, `SITE-GLENCOE`, `SITE-NEUNK`, `SITE-GLASGOW`, `SITE-MARTON`. |
| Department | `netsuite.departments`, `sap_hana.cost_centers.department_id` | NetSuite `department_id` is the ERP department key; SAP cost centers retain department ownership for manufacturing operations. |
| Cost center | `sap_hana.cost_centers` | `cost_center_id` and `cost_center_code` must be stable and site-linked. |
| Profit center | `sap_hana.profit_centers` | `profit_center_id` and `profit_center_code` must be stable and product-family-linked. |
| Vendor | `netsuite.vendors` | `vendor_id` must be stable for later alignment to Clinical vendors and partner quality events. |
| Customer/account/company | `netsuite.customers` | `customer_id` must be stable for later HubSpot company/account alignment. |
| Product/material/tissue family | `netsuite.items`, `sap_hana.material_master` | `material_id` connects ERP product records to Clinical tissue/product suitability concepts. |
| Fiscal period | `netsuite.accounting_periods`, `netsuite.fiscal_close_status` | Fiscal periods use `YYYY-MM` period names and fiscal year `YYYY`. |
| Source system | All generated tables | `source_system`, `source_table`, and `source_primary_key` identify the extract origin and natural source key. |
| Batch/run/extraction metadata | All generated tables and export manifests | `ingestion_batch_id`, `extracted_at`, export `extraction_batch_id`, manifest `generated_at`, and `record_hash` support incremental ingestion. |

## Common Column Expectations

Use these columns where applicable:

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
site_id
location_id
department_id
cost_center_id
cost_center_code
profit_center_id
profit_center_code
vendor_id
customer_id
material_id
fiscal_year
period_name
currency
country
```

`source_primary_key` is the ERP equivalent of the cross-system `source_record_id` concept.

## Cross-System Rules

- ERP `SITE-EP` is the conformed Eden Prairie site id and must align to HR `SITE-EP`.
- ERP `LOC-EP` is the NetSuite location code for Eden Prairie.
- SAP `plant_id` remains a source-specific operational key, but every plant carries the conformed `site_id`.
- NetSuite item `material_id` values must exist in SAP `material_master` when populated.
- NetSuite sales, invoice, purchase, and vendor bill line material/batch/plant references must remain valid for cross-system manufacturing and finance analysis.
- ERP customer/account keys are the future anchor for HubSpot company matching.
- ERP vendor keys are the future anchor for Clinical vendor/SLA and partner quality alignment where a real-world entity overlaps.

## Validation

`scripts/validate_erp_data.py` checks required files, metadata fields, core foreign keys, financial reconciliation, manufacturing plausibility, and conformed site alignment between `netsuite.locations` and `sap_hana.plants`.
