# Source System Key Strategy

## Rules

- Never rewrite source natural keys during generation.
- Preserve source-specific keys and add conformed keys beside them.
- Future EDW surrogate keys belong downstream, not in this source simulator.
- Use source metadata for idempotent incremental loads.

## ERP Key Columns

| Concept | Source key | EDW natural key strategy |
|---|---|---|
| Source record | `source_system`, `source_table`, `source_primary_key` | Composite natural key for raw/staging uniqueness |
| NetSuite customer | `customer_id` | Natural key inside `NETSUITE_ERP` |
| NetSuite vendor | `vendor_id` | Natural key inside `NETSUITE_ERP` |
| NetSuite item | `item_id`, `material_id` | `item_id` is NetSuite key; `material_id` bridges to SAP |
| NetSuite location | `location_id`, `site_id` | `location_id` is source key; `site_id` is conformed portfolio key |
| SAP plant | `plant_id`, `site_id` | `plant_id` is source key; `site_id` is conformed portfolio key |
| SAP material | `material_id` | Cross-ERP material key shared with NetSuite item records |
| SAP batch | `batch_id` | Manufacturing lot key for lineage |
| Fiscal period | `accounting_period_id`, `period_name` | Preserve both source period id and `YYYY-MM` label |

## Metadata Semantics

| Column | Meaning |
|---|---|
| `source_system` | Source namespace such as `NETSUITE_ERP` or `SAP_HANA_OPERATIONS` |
| `source_table` | Source table/entity name |
| `source_primary_key` | Source natural key for the row |
| `ingestion_batch_id` | Simulated source extract/load batch |
| `extracted_at` | Simulated extraction timestamp |
| `record_hash` | Hash of business columns for change detection |
| `is_deleted`, `deleted_at` | Soft-delete simulation |
