select
    shipment_id::varchar as shipment_id,
    customer_id::varchar as customer_id,
    site_id::varchar as site_id,
    try_to_date(shipment_date) as shipment_date,
    try_to_date(promised_date) as promised_date,
    shipment_status::varchar as shipment_status,
    try_to_number(units_shipped) as units_shipped,
    try_to_boolean(cold_chain_excursion_flag) as cold_chain_excursion_flag,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('ops', 'shipments') }}
qualify row_number() over (partition by shipment_id order by try_to_timestamp_ntz(updated_at) desc) = 1

