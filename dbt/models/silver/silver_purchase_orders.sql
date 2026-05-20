{{ config(materialized='incremental', unique_key='purchase_order_id', incremental_strategy='merge', on_schema_change='sync_all_columns') }}

select
    {{ surrogate_key(["purchase_order_id"]) }} as purchase_order_sk,
    purchase_order_id,
    vendor_id,
    site_id,
    order_date,
    expected_receipt_date,
    po_status,
    po_amount,
    datediff('day', order_date, expected_receipt_date) as expected_receipt_lead_time_days,
    updated_at
from {{ ref('stg_erp_purchase_orders') }}
{% if is_incremental() %}
where updated_at >= (select coalesce(max(updated_at), '1900-01-01'::timestamp_ntz) from {{ this }})
{% endif %}

