# Conformed Dimension Alignment

## Site Alignment

| Conformed site id | Site code | ERP NetSuite location | ERP SAP plant | HR site | Clinical role |
|---|---|---|---|---|---|
| `SITE-ALACHUA` | `ALACHUA` | `LOC-ALACHUA` | `PLT-001` | `SITE-ALACHUA` | Manufacturing and quality operations |
| `SITE-WLAF` | `WLAF` | `LOC-WLAF` | `PLT-002` | `SITE-WLAF` | Biologics manufacturing and quality |
| `SITE-EP` | `EP` | `LOC-EP` | `PLT-003` | `SITE-EP` | Distribution, QA, shared services |
| `SITE-GLENCOE` | `GLENCOE` | `LOC-GLENCOE` | `PLT-004` | `SITE-GLENCOE` | Processing support |
| `SITE-NEUNK` | `NEUNK` | `LOC-NEUNK` | `PLT-005` | `SITE-NEUNK` | Germany manufacturing |
| `SITE-GLASGOW` | `GLASGOW` | `LOC-GLASGOW` | `PLT-006` | `SITE-GLASGOW` | Clinical/regulatory support |
| `SITE-MARTON` | `MARTON` | `LOC-MARTON` | `PLT-007` | `SITE-MARTON` | Production support |

## Department And Cost Center Alignment

| Business function | ERP department id | HR department suffix | ERP cost center owner | Future EDW dimension |
|---|---|---|---|---|
| Finance | `DEP-FIN` | `FIN` | Corporate finance | `dim_department`, `dim_cost_center` |
| Manufacturing | `DEP-MFG` | `MFG` | SAP site operations cost centers | `dim_department`, `dim_cost_center` |
| Quality | `DEP-QA` | `QA`, `LAB`, `REG` | Quality and lab operations | `dim_department`, `dim_cost_center` |
| Supply Chain | `DEP-SC` | `SUP` | Warehouse/procurement/logistics | `dim_department`, `dim_cost_center` |
| Commercial | `DEP-COM` | not primary HR operating group | Customer and revenue operations | `dim_department` |

## Product/Material Alignment

| Material id | ERP item id | ERP family | Clinical concept |
|---|---|---|---|
| `MAT-ALLO-001` | `ITEM-ALLO-001` | Allograft | Tissue/product suitability for allograft release |
| `MAT-ALLO-002` | `ITEM-ALLO-002` | Allograft | Donor-derived biologic product suitability |
| `MAT-XENO-001` | `ITEM-XENO-001` | Xenograft | Non-donor biomaterial suitability/compliance |
| `MAT-RAW-001` | `ITEM-RAW-001` | Reagents | Lab/manufacturing input material |

## Partner/Customer Alignment

- `netsuite.customers.customer_id` will align to HubSpot companies and downstream customer/account dimensions.
- `netsuite.vendors.vendor_id` will align to Clinical vendor/SLA records when the same supplier is represented in both systems.
- Clinical partner organizations remain partner-scoped and should align by normalized organization name plus a future cross-reference table, not by overwriting Clinical source keys.
