{{ config(materialized='incremental', unique_key='invoice_id', incremental_strategy='merge', on_schema_change='sync_all_columns') }}

select
    {{ surrogate_key(["invoice_id"]) }} as invoice_sk,
    invoice_id,
    customer_id,
    invoice_date,
    due_date,
    invoice_status,
    invoice_amount,
    paid_date,
    datediff('day', due_date, coalesce(paid_date, current_date())) as days_past_due,
    case
        when paid_date is not null then 'Paid'
        when current_date() <= due_date then 'Current'
        when datediff('day', due_date, current_date()) between 1 and 30 then '1-30'
        when datediff('day', due_date, current_date()) between 31 and 60 then '31-60'
        when datediff('day', due_date, current_date()) between 61 and 90 then '61-90'
        else '90+'
    end as aging_bucket,
    updated_at
from {{ ref('stg_erp_invoices') }}
{% if is_incremental() %}
where updated_at >= (select coalesce(max(updated_at), '1900-01-01'::timestamp_ntz) from {{ this }})
{% endif %}

