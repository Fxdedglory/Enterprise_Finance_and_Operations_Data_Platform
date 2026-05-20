# Power BI Semantic Model

Import Snowflake Gold objects from `MART_DB.GOLD`. Use import mode for portfolio/local demos and DirectQuery only when Snowflake warehouse sizing and concurrency are governed.

## Core Tables

- Dimensions: `dim_date`, `dim_customer`, `dim_vendor`, `dim_account`, `dim_site`, `dim_product`
- Facts: `fact_gl_transactions`, `fact_sales_pipeline`, `fact_inventory`, `fact_shipments`, `fact_production_batches`, `fact_quality_events`
- Marts: `mart_executive_kpis`, `mart_finance_monthly_close`, `mart_invoice_aging`, `mart_vendor_spend`, `mart_operations_daily_kpis`, `mart_inventory_risk`, `mart_sales_pipeline_summary`, `mart_quality_sla`

## Relationships

- `dim_date[date_sk]` to fact date keys using single-direction filters.
- `dim_customer[customer_sk]` to `fact_gl_transactions`, `fact_sales_pipeline`, and `fact_shipments`.
- `dim_vendor[vendor_sk]` to `fact_gl_transactions`.
- `dim_account[account_sk]` to `fact_gl_transactions`.
- `dim_site[site_sk]` to inventory, shipments, production, and quality facts.
- `dim_product[product_sk]` to inventory and production facts.

## Report Pages

- Executive: revenue, operating margin, fulfillment, yield, open CAPAs, SLA compliance.
- Finance: GL trend, spend by vendor, invoice aging, monthly close activity.
- Operations: throughput, yield, fulfillment, inventory risk, late shipments.
- Quality: CAPA aging, deviations, SLA breaches, audit closure time.

## RLS Concepts

- Finance users: unrestricted finance marts plus executive readout.
- Operations users: operations and quality marts filtered by site if needed.
- Executive readers: Gold marts only, read-only, no Bronze/Core exposure.

