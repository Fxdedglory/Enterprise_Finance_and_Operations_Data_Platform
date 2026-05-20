select
    customer_sk,
    customer_id,
    erp_customer_id,
    crm_customer_id,
    customer_name,
    customer_segment,
    region,
    erp_status,
    lifecycle_stage,
    source_system_coverage,
    updated_at
from {{ ref('silver_customers') }}

