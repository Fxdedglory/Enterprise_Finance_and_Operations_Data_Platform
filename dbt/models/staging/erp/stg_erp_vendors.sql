select
    vendor_id::varchar as vendor_id,
    vendor_name::varchar as vendor_name,
    vendor_category::varchar as vendor_category,
    payment_terms::varchar as payment_terms,
    try_to_boolean(is_critical_supplier) as is_critical_supplier,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('erp', 'vendors') }}
qualify row_number() over (partition by vendor_id order by try_to_timestamp_ntz(updated_at) desc) = 1

