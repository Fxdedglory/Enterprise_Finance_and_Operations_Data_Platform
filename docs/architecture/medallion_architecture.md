# Medallion Architecture

```mermaid
flowchart TB
    subgraph Bronze["RAW_DB.BRONZE"]
        B1[bronze_erp_gl_transactions]
        B2[bronze_crm_opportunities]
        B3[bronze_ops_inventory]
        B4[bronze_qms_quality_events]
    end

    subgraph Staging["CORE_DB.STAGING"]
        S1[stg_erp_gl_transactions]
        S2[stg_crm_opportunities]
        S3[stg_ops_inventory]
        S4[stg_qms_quality_events]
    end

    subgraph Silver["CORE_DB.SILVER"]
        C1[silver_customers]
        C2[silver_gl_transactions]
        C3[silver_inventory]
        C4[silver_quality_events]
    end

    subgraph Gold["MART_DB.GOLD"]
        G1[dim_customer]
        G2[fact_gl_transactions]
        G3[fact_inventory]
        G4[mart_executive_kpis]
    end

    Bronze --> Staging --> Silver --> Gold
```

Bronze preserves source shape. Staging standardizes types and column names. Silver applies conformed business rules. Gold exposes dimensional facts, dimensions, and KPI marts.

