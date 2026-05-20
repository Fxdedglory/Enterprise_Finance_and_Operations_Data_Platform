select
    pipeline.opportunity_sk,
    pipeline.opportunity_id,
    customer.customer_sk,
    pipeline.opportunity_name,
    pipeline.stage_name,
    pipeline.stage_probability,
    pipeline.stage_sort_order,
    pipeline.is_closed_stage,
    pipeline.amount,
    pipeline.weighted_pipeline_amount,
    to_number(to_char(pipeline.created_at::date, 'YYYYMMDD')) as created_date_sk,
    to_number(to_char(pipeline.expected_close_date, 'YYYYMMDD')) as expected_close_date_sk,
    pipeline.created_at,
    pipeline.expected_close_date,
    pipeline.closed_at,
    pipeline.sales_cycle_days,
    pipeline.owner,
    pipeline.updated_at
from {{ ref('silver_sales_pipeline') }} as pipeline
left join {{ ref('dim_customer') }} as customer
    on pipeline.crm_customer_id = customer.crm_customer_id

