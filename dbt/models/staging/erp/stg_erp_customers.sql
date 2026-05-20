select
    customer_id::varchar as customer_id,
    customer_name::varchar as customer_name,
    customer_segment::varchar as customer_segment,
    region::varchar as region,
    status::varchar as status,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('erp', 'customers') }}
qualify row_number() over (partition by customer_id order by try_to_timestamp_ntz(updated_at) desc) = 1

