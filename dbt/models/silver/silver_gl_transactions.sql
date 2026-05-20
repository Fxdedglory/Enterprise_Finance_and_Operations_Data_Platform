{{ config(materialized='incremental', unique_key='transaction_id', incremental_strategy='merge', on_schema_change='sync_all_columns') }}

select
    {{ surrogate_key(["transaction_id"]) }} as gl_transaction_sk,
    transaction_id,
    account_id,
    customer_id,
    vendor_id,
    transaction_date,
    accounting_period,
    transaction_type,
    amount,
    currency_code,
    memo,
    source_system,
    batch_id,
    updated_at,
    ingested_at
from {{ ref('stg_erp_gl_transactions') }}
{% if is_incremental() %}
where updated_at >= (select coalesce(max(updated_at), '1900-01-01'::timestamp_ntz) from {{ this }})
{% endif %}

