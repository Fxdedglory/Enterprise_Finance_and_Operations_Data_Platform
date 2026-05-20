select
    batch_id::varchar as batch_id,
    site_id::varchar as site_id,
    product_id::varchar as product_id,
    product_name::varchar as product_name,
    product_family::varchar as product_family,
    try_to_date(batch_start_date) as batch_start_date,
    try_to_date(batch_release_date) as batch_release_date,
    batch_status::varchar as batch_status,
    try_to_number(units_started) as units_started,
    try_to_number(units_released) as units_released,
    try_to_boolean(quality_hold_flag) as quality_hold_flag,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('ops', 'production_batches') }}
qualify row_number() over (partition by batch_id order by try_to_timestamp_ntz(updated_at) desc) = 1

