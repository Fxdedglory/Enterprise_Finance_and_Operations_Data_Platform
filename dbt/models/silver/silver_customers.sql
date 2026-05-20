with erp as (
    select * from {{ ref('stg_erp_customers') }}
),

crm as (
    select * from {{ ref('stg_crm_customers') }}
)

select
    {{ surrogate_key(["coalesce(erp.customer_id, crm.crm_customer_id)", "coalesce(erp.customer_name, crm.customer_name)"]) }} as customer_sk,
    erp.customer_id as erp_customer_id,
    crm.crm_customer_id,
    coalesce(erp.customer_id, crm.crm_customer_id) as customer_id,
    coalesce(erp.customer_name, crm.customer_name) as customer_name,
    coalesce(erp.customer_segment, crm.customer_segment) as customer_segment,
    coalesce(erp.region, crm.region) as region,
    erp.status as erp_status,
    crm.lifecycle_stage,
    case
        when erp.customer_id is not null and crm.crm_customer_id is not null then 'ERP+CRM'
        when erp.customer_id is not null then 'ERP'
        else 'CRM'
    end as source_system_coverage,
    greatest(
        coalesce(erp.updated_at, '1900-01-01'::timestamp_ntz),
        coalesce(crm.updated_at, '1900-01-01'::timestamp_ntz)
    ) as updated_at
from erp
full outer join crm
    on upper(trim(erp.customer_name)) = upper(trim(crm.customer_name))

