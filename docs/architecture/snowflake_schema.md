# Snowflake Schema Diagram

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_GL_TRANSACTIONS : bills
    DIM_CUSTOMER ||--o{ FACT_SALES_PIPELINE : develops
    DIM_CUSTOMER ||--o{ FACT_SHIPMENTS : receives
    DIM_VENDOR ||--o{ FACT_GL_TRANSACTIONS : paid_by
    DIM_ACCOUNT ||--o{ FACT_GL_TRANSACTIONS : classifies
    DIM_SITE ||--o{ FACT_INVENTORY : stores
    DIM_SITE ||--o{ FACT_SHIPMENTS : ships
    DIM_SITE ||--o{ FACT_PRODUCTION_BATCHES : manufactures
    DIM_SITE ||--o{ FACT_QUALITY_EVENTS : owns
    DIM_PRODUCT ||--o{ FACT_INVENTORY : tracked_as
    DIM_PRODUCT ||--o{ FACT_PRODUCTION_BATCHES : produced_as
```

Gold models are deployed to `MART_DB.GOLD`. Core transformation objects live in `CORE_DB.STAGING` and `CORE_DB.SILVER`. Raw ingestion lands in `RAW_DB.BRONZE`.

