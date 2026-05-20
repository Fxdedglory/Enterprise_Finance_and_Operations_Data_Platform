select
    site_id::varchar as site_id,
    site_name::varchar as site_name,
    state_code::varchar as state_code,
    site_type::varchar as site_type,
    try_to_boolean(is_active) as is_active,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('ops', 'sites') }}
qualify row_number() over (partition by site_id order by try_to_timestamp_ntz(updated_at) desc) = 1

