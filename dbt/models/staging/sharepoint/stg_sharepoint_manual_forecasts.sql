select
    forecast_id::varchar as forecast_id,
    site_id::varchar as site_id,
    try_to_date(forecast_month) as forecast_month,
    try_to_number(forecast_revenue, 18, 2) as forecast_revenue,
    try_to_number(forecast_units) as forecast_units,
    submitted_by::varchar as submitted_by,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('sharepoint', 'manual_forecasts') }}
qualify row_number() over (partition by forecast_id order by try_to_timestamp_ntz(updated_at) desc) = 1

