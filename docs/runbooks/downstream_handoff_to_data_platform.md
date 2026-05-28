# Downstream Handoff to Data Platform

Status: current handoff contract. This repo does not implement downstream ingestion.

## Destination

Future downstream work belongs in:

```text
E:\Data_Platform_Engineer_Cloud_Platform
```

This repo should produce source-shaped synthetic ERP exports and metadata. The downstream repo should own ingestion, warehouse transformations, marts, reporting, and reverse ETL.

## Handoff Responsibilities

This repo provides:

```text
NetSuite-like source extracts
SAP HANA-like source extracts
export manifests
source freshness metadata
schema drift event records
data quality issue records
generation run logs
```

Downstream repo owns:

```text
Fivetran or dlt ingestion
Snowflake RAW/L1/L2/L3
dbt models
Power BI
SharePoint Reverse ETL
pipeline orchestration
production monitoring
```

## Export Batch Contract

Each batch should be self-describing:

```text
batch_id
generated_at
source_system
tables
row_counts
watermarks
schema_versions
file_paths
data_quality_summary
schema_drift_summary
```

Batch files should live under:

```text
data/synthetic/exports/
```

## Handoff Steps

1. Generate or refresh simulator data.
2. Run simulator validation.
3. Export a source batch.
4. Confirm manifest row counts match exported files.
5. Confirm source freshness records exist.
6. Confirm schema drift and data quality issue files exist, even if empty.
7. Pass the batch path to the downstream repo.
8. Let the downstream repo ingest and transform.

## Watermark Expectations

Downstream extraction should be able to use:

```text
updated_at
extracted_at
ingestion_batch_id
record_hash
is_deleted
deleted_at
```

Late-arriving records should have business dates earlier than the current batch but `updated_at` or `extracted_at` inside the current batch window.

## Schema Drift Expectations

Schema drift simulation should include controlled examples:

```text
new nullable column
renamed source field
changed numeric precision
new enum value
temporarily missing optional field
```

Every drift event should include:

```text
schema_drift_event_id
source_system
source_table
field_name
drift_type
detected_at
effective_batch_id
severity
description
```

## Data Quality Issue Expectations

Quality issue records should include:

```text
data_quality_issue_id
source_system
source_table
source_primary_key
issue_type
severity
detected_at
status
description
```

Example issues:

```text
missing foreign key
unexpected status value
negative inventory balance
invoice due date before invoice date
production order yield below threshold
inspection lot missing usage decision
```

## Done Criteria for Each Handoff Batch

```text
[ ] Export manifest exists
[ ] Row counts are populated
[ ] Watermarks are populated
[ ] Source freshness rows are present
[ ] Schema version is recorded for each table
[ ] Data quality summary is present
[ ] Generated file size is reasonable
[ ] No credentials or local secrets are included
```
