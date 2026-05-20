select
    deviation_id::varchar as deviation_id,
    site_id::varchar as site_id,
    deviation_type::varchar as deviation_type,
    deviation_status::varchar as deviation_status,
    severity::varchar as severity,
    try_to_date(detected_date) as detected_date,
    try_to_date(target_close_date) as target_close_date,
    try_to_date(nullif(closed_date, '')) as closed_date,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('qms', 'deviations') }}
qualify row_number() over (partition by deviation_id order by try_to_timestamp_ntz(updated_at) desc) = 1

