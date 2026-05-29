# Future EDW Handoff

This repo stops at source-system simulation. Downstream ingestion, Snowflake, dbt, marts, and BI should be implemented later outside this repo.

## Future Raw/Staging Pattern

Suggested raw uniqueness:

```text
source_system + source_table + source_primary_key
```

Suggested incremental watermark:

```text
updated_at, extracted_at, ingestion_batch_id
```

Suggested change detection:

```text
record_hash, is_deleted, deleted_at
```

## Future Conformed Dimensions

| Dimension | Source inputs |
|---|---|
| `dim_site` | ERP `netsuite.locations`, ERP `sap_hana.plants`, HR `adp_sites`, Clinical organization/site mapping |
| `dim_department` | ERP `netsuite.departments`, HR `adp_departments`, Adaptive departments |
| `dim_cost_center` | ERP `sap_hana.cost_centers`, HR `adp_departments.cost_center` |
| `dim_profit_center` | ERP `sap_hana.profit_centers` |
| `dim_customer_account` | ERP `netsuite.customers`, HubSpot companies |
| `dim_vendor_partner` | ERP `netsuite.vendors`, Clinical vendors, Clinical partner organizations |
| `dim_product_material` | ERP `netsuite.items`, ERP `sap_hana.material_master`, Clinical tissue/product concepts |
| `dim_fiscal_period` | ERP accounting periods, HR Adaptive planning periods |

## Azure Seed Plan After This Contract Pass

Do not run these until explicitly approved:

```powershell
az webapp ssh --resource-group rg-teemails-portfolio-dev-wcus --name app-teemails-erp-dev
python scripts/generate_seed_data.py --output-root /home/site/wwwroot/data/synthetic --seed 42 --scale 1
python scripts/validate_erp_data.py --output-root /home/site/wwwroot/data/synthetic
python scripts/export_source_batches.py --output-root /home/site/wwwroot/data/synthetic --export-root /home/site/wwwroot/data/synthetic/exports --batch-id azure_seed_erp_20260529
```

After seeding, validate:

```text
https://teemails.com/ERP
https://teemails.com/ERP/api/health
```
