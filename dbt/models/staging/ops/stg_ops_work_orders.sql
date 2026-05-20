select
    work_order_id::varchar as work_order_id,
    site_id::varchar as site_id,
    product_id::varchar as product_id,
    try_to_date(scheduled_start_date) as scheduled_start_date,
    work_order_status::varchar as work_order_status,
    try_to_number(planned_units) as planned_units,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('ops', 'work_orders') }}
qualify row_number() over (partition by work_order_id order by try_to_timestamp_ntz(updated_at) desc) = 1

