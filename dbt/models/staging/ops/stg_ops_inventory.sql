select
    inventory_id::varchar as inventory_id,
    site_id::varchar as site_id,
    product_id::varchar as product_id,
    product_name::varchar as product_name,
    product_family::varchar as product_family,
    lot_number::varchar as lot_number,
    try_to_number(quantity_on_hand) as quantity_on_hand,
    try_to_number(reorder_point) as reorder_point,
    try_to_date(expiration_date) as expiration_date,
    inventory_status::varchar as inventory_status,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('ops', 'inventory') }}
qualify row_number() over (partition by inventory_id order by try_to_timestamp_ntz(updated_at) desc) = 1

