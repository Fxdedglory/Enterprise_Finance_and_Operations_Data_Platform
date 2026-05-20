select
    crm_customer_id::varchar as crm_customer_id,
    customer_name::varchar as customer_name,
    customer_segment::varchar as customer_segment,
    region::varchar as region,
    lifecycle_stage::varchar as lifecycle_stage,
    try_to_timestamp_ntz(created_at) as created_at,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('crm', 'customers') }}
qualify row_number() over (partition by crm_customer_id order by try_to_timestamp_ntz(updated_at) desc) = 1

