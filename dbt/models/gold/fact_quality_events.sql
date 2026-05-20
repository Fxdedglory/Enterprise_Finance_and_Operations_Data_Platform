select
    quality.quality_event_sk,
    quality.quality_event_nk,
    site.site_sk,
    quality.event_source,
    quality.event_type,
    quality.event_status,
    quality.severity,
    to_number(to_char(quality.opened_date, 'YYYYMMDD')) as opened_date_sk,
    to_number(to_char(quality.due_date, 'YYYYMMDD')) as due_date_sk,
    to_number(to_char(quality.closed_date, 'YYYYMMDD')) as closed_date_sk,
    quality.opened_date,
    quality.due_date,
    quality.closed_date,
    quality.is_open,
    quality.is_sla_breached,
    quality.event_age_days,
    quality.owner,
    quality.updated_at
from {{ ref('silver_quality_events') }} as quality
left join {{ ref('dim_site') }} as site
    on quality.site_id = site.site_id

