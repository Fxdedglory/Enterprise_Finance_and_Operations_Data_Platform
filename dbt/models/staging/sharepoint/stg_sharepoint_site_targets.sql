select
    site_id::varchar as site_id,
    try_to_date(target_month) as target_month,
    try_to_number(target_yield_pct, 8, 4) as target_yield_pct,
    try_to_number(target_fulfillment_pct, 8, 4) as target_fulfillment_pct,
    try_to_number(target_capa_closure_days) as target_capa_closure_days,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('sharepoint', 'site_targets') }}
qualify row_number() over (
    partition by site_id, target_month
    order by try_to_timestamp_ntz(updated_at) desc
) = 1

