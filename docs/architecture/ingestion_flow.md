# Ingestion Flow

```mermaid
flowchart LR
    ERP[ERP finance exports] --> DLT[dlt CSV resources]
    CRM[CRM exports] --> DLT
    OPS[Operations extracts] --> DLT
    QMS[QMS workflow exports] --> DLT
    SP[SharePoint uploads] --> DLT
    DLT --> BRONZE[RAW_DB.BRONZE raw append tables]
    DLT --> LOGS[CORE_DB.OBSERVABILITY pipeline_run_history]
    AIRFLOW[Airflow DAGs] --> DLT
    AIRFLOW --> ALERTS[Slack and email alerts]
```

Bronze loads are append-oriented and include `_source_system`, `_source_file`, `_source_row_number`, `_batch_id`, and `_ingested_at` metadata.

