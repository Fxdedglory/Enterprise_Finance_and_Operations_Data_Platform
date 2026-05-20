{{ config(materialized='incremental', unique_key='opportunity_id', incremental_strategy='merge', on_schema_change='sync_all_columns') }}

select
    {{ surrogate_key(["opportunity.opportunity_id"]) }} as opportunity_sk,
    opportunity.opportunity_id,
    opportunity.crm_customer_id,
    customer.customer_name,
    opportunity.opportunity_name,
    opportunity.stage_name,
    pipeline.stage_probability,
    pipeline.stage_sort_order,
    pipeline.is_closed_stage,
    opportunity.amount,
    opportunity.amount * coalesce(pipeline.stage_probability, 0) as weighted_pipeline_amount,
    opportunity.created_at,
    opportunity.expected_close_date,
    opportunity.closed_at,
    datediff('day', opportunity.created_at::date, coalesce(opportunity.closed_at, current_date())) as sales_cycle_days,
    opportunity.owner,
    opportunity.updated_at
from {{ ref('stg_crm_opportunities') }} as opportunity
left join {{ ref('stg_crm_pipeline') }} as pipeline
    on opportunity.stage_name = pipeline.stage_name
left join {{ ref('stg_crm_customers') }} as customer
    on opportunity.crm_customer_id = customer.crm_customer_id
{% if is_incremental() %}
where opportunity.updated_at >= (select coalesce(max(updated_at), '1900-01-01'::timestamp_ntz) from {{ this }})
{% endif %}

