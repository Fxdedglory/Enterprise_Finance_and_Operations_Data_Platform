select
    quality_event_id::varchar as quality_event_id,
    site_id::varchar as site_id,
    event_type::varchar as event_type,
    event_status::varchar as event_status,
    severity::varchar as severity,
    try_to_date(occurred_date) as occurred_date,
    try_to_date(sla_due_date) as sla_due_date,
    try_to_date(nullif(closed_date, '')) as closed_date,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('qms', 'quality_events') }}
qualify row_number() over (partition by quality_event_id order by try_to_timestamp_ntz(updated_at) desc) = 1

