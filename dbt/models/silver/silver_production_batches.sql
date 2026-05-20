{{ config(materialized='incremental', unique_key='batch_id', incremental_strategy='merge', on_schema_change='sync_all_columns') }}

select
    {{ surrogate_key(["batch_id"]) }} as batch_sk,
    batch_id,
    site_id,
    product_id,
    product_name,
    product_family,
    batch_start_date,
    batch_release_date,
    batch_status,
    units_started,
    units_released,
    case when units_started = 0 then null else units_released / units_started end as yield_pct,
    quality_hold_flag,
    datediff('day', batch_start_date, batch_release_date) as cycle_time_days,
    updated_at
from {{ ref('stg_ops_production_batches') }}
{% if is_incremental() %}
where updated_at >= (select coalesce(max(updated_at), '1900-01-01'::timestamp_ntz) from {{ this }})
{% endif %}

