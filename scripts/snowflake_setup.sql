-- Enterprise Finance & Operations Data Platform bootstrap.
-- Run as SYSADMIN/SECURITYADMIN equivalent before dlt/dbt execution.

use role sysadmin;

create warehouse if not exists INGEST_WH
  warehouse_size = XSMALL
  auto_suspend = 60
  auto_resume = true
  initially_suspended = true;

create warehouse if not exists TRANSFORM_WH
  warehouse_size = SMALL
  auto_suspend = 120
  auto_resume = true
  initially_suspended = true;

create warehouse if not exists REPORTING_WH
  warehouse_size = XSMALL
  auto_suspend = 60
  auto_resume = true
  initially_suspended = true;

create database if not exists RAW_DB;
create database if not exists CORE_DB;
create database if not exists MART_DB;

create schema if not exists RAW_DB.BRONZE;
create schema if not exists CORE_DB.STAGING;
create schema if not exists CORE_DB.SILVER;
create schema if not exists CORE_DB.OBSERVABILITY;
create schema if not exists MART_DB.GOLD;

create table if not exists CORE_DB.OBSERVABILITY.pipeline_run_history (
    pipeline_run_id varchar not null,
    pipeline_name varchar not null,
    source_system varchar,
    run_status varchar not null,
    started_at timestamp_ntz not null,
    completed_at timestamp_ntz,
    rows_loaded number,
    target_database varchar,
    target_schema varchar,
    error_message varchar,
    metadata variant
);

create table if not exists CORE_DB.OBSERVABILITY.pipeline_alerts (
    alert_id varchar not null,
    pipeline_run_id varchar,
    pipeline_name varchar,
    alert_severity varchar not null,
    alert_type varchar not null,
    alert_message varchar not null,
    created_at timestamp_ntz not null,
    acknowledged_at timestamp_ntz
);

create table if not exists CORE_DB.OBSERVABILITY.data_quality_results (
    result_id varchar not null,
    invocation_id varchar,
    model_name varchar not null,
    test_name varchar not null,
    test_status varchar not null,
    failure_count number,
    executed_at timestamp_ntz not null,
    metadata variant
);

use role securityadmin;

create role if not exists DATA_ENGINEER;
create role if not exists FINANCE_ANALYST;
create role if not exists OPERATIONS_ANALYST;
create role if not exists EXECUTIVE_READER;

grant role DATA_ENGINEER to role SYSADMIN;
grant role FINANCE_ANALYST to role SYSADMIN;
grant role OPERATIONS_ANALYST to role SYSADMIN;
grant role EXECUTIVE_READER to role SYSADMIN;

use role sysadmin;

grant usage on warehouse INGEST_WH to role DATA_ENGINEER;
grant usage on warehouse TRANSFORM_WH to role DATA_ENGINEER;
grant usage on warehouse REPORTING_WH to role FINANCE_ANALYST;
grant usage on warehouse REPORTING_WH to role OPERATIONS_ANALYST;
grant usage on warehouse REPORTING_WH to role EXECUTIVE_READER;

grant usage on database RAW_DB to role DATA_ENGINEER;
grant usage on schema RAW_DB.BRONZE to role DATA_ENGINEER;
grant all privileges on schema RAW_DB.BRONZE to role DATA_ENGINEER;
grant all privileges on future tables in schema RAW_DB.BRONZE to role DATA_ENGINEER;

grant usage on database CORE_DB to role DATA_ENGINEER;
grant usage on schema CORE_DB.STAGING to role DATA_ENGINEER;
grant usage on schema CORE_DB.SILVER to role DATA_ENGINEER;
grant usage on schema CORE_DB.OBSERVABILITY to role DATA_ENGINEER;
grant all privileges on all schemas in database CORE_DB to role DATA_ENGINEER;
grant all privileges on future tables in schema CORE_DB.SILVER to role DATA_ENGINEER;

grant usage on database MART_DB to role DATA_ENGINEER;
grant usage on schema MART_DB.GOLD to role DATA_ENGINEER;
grant all privileges on schema MART_DB.GOLD to role DATA_ENGINEER;

grant usage on database MART_DB to role FINANCE_ANALYST;
grant usage on schema MART_DB.GOLD to role FINANCE_ANALYST;
grant select on future tables in schema MART_DB.GOLD to role FINANCE_ANALYST;

grant usage on database MART_DB to role OPERATIONS_ANALYST;
grant usage on schema MART_DB.GOLD to role OPERATIONS_ANALYST;
grant select on future tables in schema MART_DB.GOLD to role OPERATIONS_ANALYST;

grant usage on database MART_DB to role EXECUTIVE_READER;
grant usage on schema MART_DB.GOLD to role EXECUTIVE_READER;
grant select on future tables in schema MART_DB.GOLD to role EXECUTIVE_READER;

