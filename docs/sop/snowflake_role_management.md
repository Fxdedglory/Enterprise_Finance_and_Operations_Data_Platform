# Snowflake Role Management

## Role Model

- `DATA_ENGINEER`: owns ingestion and transformation objects.
- `FINANCE_ANALYST`: read-only access to Gold marts used by finance reporting.
- `OPERATIONS_ANALYST`: read-only access to Gold operations and quality reporting.
- `EXECUTIVE_READER`: read-only access to executive KPI surfaces.

## Permission Changes

1. Apply grants through reviewed SQL changes, not ad hoc console edits.
2. Keep Bronze and Silver access restricted to engineering roles.
3. Grant reporting roles only `USAGE` on `MART_DB`, `USAGE` on `MART_DB.GOLD`, and `SELECT` on Gold tables/views.
4. Validate effective access with `show grants to role <role_name>`.

## Warehouse Usage

- Ingestion jobs use `INGEST_WH`.
- dbt transformations use `TRANSFORM_WH`.
- BI and analyst queries use `REPORTING_WH`.

