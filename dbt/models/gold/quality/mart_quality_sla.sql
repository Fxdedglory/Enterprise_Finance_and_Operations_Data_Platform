select
    site.site_name,
    quality.event_source,
    quality.severity,
    count(*) as quality_event_count,
    sum(case when quality.is_open then 1 else 0 end) as open_event_count,
    sum(case when quality.is_sla_breached then 1 else 0 end) as sla_breach_count,
    case when count(*) = 0 then null else 1 - (sum(case when quality.is_sla_breached then 1 else 0 end) / count(*)) end as sla_compliance_pct,
    avg(quality.event_age_days) as average_event_age_days,
    max(quality.updated_at) as refreshed_at
from {{ ref('fact_quality_events') }} as quality
left join {{ ref('dim_site') }} as site
    on quality.site_sk = site.site_sk
group by 1, 2, 3

