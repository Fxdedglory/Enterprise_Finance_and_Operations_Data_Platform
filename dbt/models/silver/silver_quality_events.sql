{{ config(materialized='incremental', unique_key='quality_event_sk', incremental_strategy='merge', on_schema_change='sync_all_columns') }}

with unified as (
    select
        quality_event_id as quality_event_nk,
        'QUALITY_EVENT' as event_source,
        site_id,
        event_type,
        event_status,
        severity,
        occurred_date as opened_date,
        sla_due_date as due_date,
        closed_date,
        null::varchar as owner,
        updated_at
    from {{ ref('stg_qms_quality_events') }}

    union all

    select
        deviation_id as quality_event_nk,
        'DEVIATION' as event_source,
        site_id,
        deviation_type as event_type,
        deviation_status as event_status,
        severity,
        detected_date as opened_date,
        target_close_date as due_date,
        closed_date,
        null::varchar as owner,
        updated_at
    from {{ ref('stg_qms_deviations') }}

    union all

    select
        capa_id as quality_event_nk,
        'CAPA' as event_source,
        site_id,
        'CAPA' as event_type,
        capa_status as event_status,
        severity,
        opened_date,
        due_date,
        closed_date,
        owner,
        updated_at
    from {{ ref('stg_qms_capa') }}

    union all

    select
        audit_id as quality_event_nk,
        'AUDIT' as event_source,
        site_id,
        audit_type as event_type,
        audit_status as event_status,
        case when findings_count > 0 then 'Medium' else 'Low' end as severity,
        audit_start_date as opened_date,
        dateadd('day', 45, audit_start_date) as due_date,
        audit_close_date as closed_date,
        null::varchar as owner,
        updated_at
    from {{ ref('stg_qms_audits') }}
)

select
    {{ surrogate_key(["event_source", "quality_event_nk"]) }} as quality_event_sk,
    quality_event_nk,
    event_source,
    site_id,
    event_type,
    event_status,
    severity,
    opened_date,
    due_date,
    closed_date,
    case when closed_date is null then true else false end as is_open,
    case
        when closed_date is null and current_date() > due_date then true
        when closed_date > due_date then true
        else false
    end as is_sla_breached,
    datediff('day', opened_date, coalesce(closed_date, current_date())) as event_age_days,
    owner,
    updated_at
from unified
{% if is_incremental() %}
where updated_at >= (select coalesce(max(updated_at), '1900-01-01'::timestamp_ntz) from {{ this }})
{% endif %}

