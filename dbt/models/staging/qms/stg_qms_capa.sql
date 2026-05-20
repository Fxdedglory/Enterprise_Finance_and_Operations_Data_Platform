select
    capa_id::varchar as capa_id,
    site_id::varchar as site_id,
    quality_event_id::varchar as quality_event_id,
    capa_status::varchar as capa_status,
    severity::varchar as severity,
    try_to_date(opened_date) as opened_date,
    try_to_date(due_date) as due_date,
    try_to_date(nullif(closed_date, '')) as closed_date,
    owner::varchar as owner,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('qms', 'capa') }}
qualify row_number() over (partition by capa_id order by try_to_timestamp_ntz(updated_at) desc) = 1

