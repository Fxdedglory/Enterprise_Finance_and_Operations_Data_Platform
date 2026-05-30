# ERP Data Lake Export Contract

## Purpose

The ERP simulator can export generated source-system tables to a local bronze data lake layout using compressed Parquet. This is a source-system handoff pattern only. Snowflake stages, dbt models, orchestration, and reporting remain downstream work.

## Layout

```text
datalake/
  bronze/
    source_system=erp/
      source_table=<table_name>/
        extraction_date=YYYY-MM-DD/
          extraction_batch_id=<batch_id>/
            part-00000.parquet
  manifests/
    source_system=erp/
      extraction_date=YYYY-MM-DD/
        <batch_id>.json
  _schemas/
    source_system=erp/
      source_table=<table_name>.json
```

## Inputs

`scripts/export_to_parquet_lake.py` reads generated CSV source tables from:

- `data/synthetic/netsuite`
- `data/synthetic/sap_hana`

It can also read a prior CSV export batch with `--export-root`, `--batch-id`, and `--input-mode batch`.

## Required Metadata Columns

Every Parquet file must include:

- `source_system`
- `source_table`
- `source_record_id`
- `source_created_at`
- `source_updated_at`
- `extraction_batch_id`
- `generated_at`
- `extraction_date`
- `is_deleted`
- `operation_type`

If an ERP sub-source such as NetSuite or SAP HANA is present in the source CSV, the Parquet exporter stores it as `source_subsystem` while keeping the conformed lake-level `source_system=erp`.

## Operation Types

Allowed values:

- `snapshot`
- `insert`
- `update`
- `delete`

The initial exporter writes `snapshot` unless source rows already provide a more specific operation type.

## Manifest

Each export writes a manifest with:

- `source_system`
- `extraction_batch_id`
- `generated_at`
- `lake_root`
- `file_count`
- `row_count`
- file-level row counts
- file-level SHA-256 checksums
- compression codec
- schema paths

## Validation

`scripts/validate_parquet_lake.py` verifies:

- manifests exist
- referenced Parquet files exist
- row counts match the manifest
- required metadata columns exist
- partition path components exist
- schema files exist

## Git Policy

Generated lake output is ignored:

- `datalake/`
- `data/datalake/`
- `data/lake/`
- `*.parquet`

Do not commit generated Parquet files, local manifests, local schemas, or large smoke-test output.
