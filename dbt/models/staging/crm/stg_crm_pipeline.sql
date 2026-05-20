select
    stage_name::varchar as stage_name,
    try_to_number(stage_probability, 8, 4) as stage_probability,
    try_to_number(stage_sort_order) as stage_sort_order,
    try_to_boolean(is_closed_stage) as is_closed_stage,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('crm', 'pipeline') }}
qualify row_number() over (partition by stage_name order by try_to_timestamp_ntz(updated_at) desc) = 1

