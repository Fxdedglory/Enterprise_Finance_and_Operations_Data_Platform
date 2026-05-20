select
    audit_id::varchar as audit_id,
    site_id::varchar as site_id,
    audit_type::varchar as audit_type,
    audit_status::varchar as audit_status,
    try_to_date(audit_start_date) as audit_start_date,
    try_to_date(nullif(audit_close_date, '')) as audit_close_date,
    try_to_number(findings_count) as findings_count,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('qms', 'audits') }}
qualify row_number() over (partition by audit_id order by try_to_timestamp_ntz(updated_at) desc) = 1

