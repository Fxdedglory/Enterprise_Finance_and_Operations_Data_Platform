{{ config(materialized='incremental', unique_key='shipment_id', incremental_strategy='merge', on_schema_change='sync_all_columns') }}

select
    {{ surrogate_key(["shipment_id"]) }} as shipment_sk,
    shipment_id,
    customer_id,
    site_id,
    shipment_date,
    promised_date,
    shipment_status,
    units_shipped,
    cold_chain_excursion_flag,
    case when shipment_date > promised_date then true else false end as late_shipment_flag,
    datediff('day', promised_date, shipment_date) as days_late,
    updated_at
from {{ ref('stg_ops_shipments') }}
{% if is_incremental() %}
where updated_at >= (select coalesce(max(updated_at), '1900-01-01'::timestamp_ntz) from {{ this }})
{% endif %}

