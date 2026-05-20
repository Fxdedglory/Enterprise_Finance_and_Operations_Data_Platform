# Power BI Relationship Diagram

```mermaid
flowchart TB
    Date[dim_date] --> GL[fact_gl_transactions]
    Date --> Sales[fact_sales_pipeline]
    Date --> Inventory[fact_inventory]
    Date --> Shipments[fact_shipments]
    Date --> Batches[fact_production_batches]
    Date --> Quality[fact_quality_events]
    Customer[dim_customer] --> GL
    Customer --> Sales
    Customer --> Shipments
    Vendor[dim_vendor] --> GL
    Account[dim_account] --> GL
    Site[dim_site] --> Inventory
    Site --> Shipments
    Site --> Batches
    Site --> Quality
    Product[dim_product] --> Inventory
    Product --> Batches
```

Keep relationships single-direction from dimensions to facts. Use explicit DAX measures from `dashboards/powerbi/measures.dax` for KPI cards and trend visuals.

