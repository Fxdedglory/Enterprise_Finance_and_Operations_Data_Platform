select
    purchase_order_id::varchar as purchase_order_id,
    vendor_id::varchar as vendor_id,
    site_id::varchar as site_id,
    try_to_date(order_date) as order_date,
    try_to_date(expected_receipt_date) as expected_receipt_date,
    po_status::varchar as po_status,
    try_to_number(po_amount, 18, 2) as po_amount,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('erp', 'purchase_orders') }}
qualify row_number() over (partition by purchase_order_id order by try_to_timestamp_ntz(updated_at) desc) = 1

