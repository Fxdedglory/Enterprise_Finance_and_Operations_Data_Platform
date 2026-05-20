select
    adjustment_id::varchar as adjustment_id,
    site_id::varchar as site_id,
    product_id::varchar as product_id,
    lot_number::varchar as lot_number,
    try_to_date(adjustment_date) as adjustment_date,
    try_to_number(adjustment_quantity) as adjustment_quantity,
    adjustment_reason::varchar as adjustment_reason,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('sharepoint', 'inventory_adjustments') }}
qualify row_number() over (partition by adjustment_id order by try_to_timestamp_ntz(updated_at) desc) = 1

