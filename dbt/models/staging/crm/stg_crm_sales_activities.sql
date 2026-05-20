select
    activity_id::varchar as activity_id,
    opportunity_id::varchar as opportunity_id,
    activity_type::varchar as activity_type,
    try_to_date(activity_date) as activity_date,
    owner::varchar as owner,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('crm', 'sales_activities') }}
qualify row_number() over (partition by activity_id order by try_to_timestamp_ntz(updated_at) desc) = 1

