select
    invoice_id::varchar as invoice_id,
    customer_id::varchar as customer_id,
    try_to_date(invoice_date) as invoice_date,
    try_to_date(due_date) as due_date,
    invoice_status::varchar as invoice_status,
    try_to_number(invoice_amount, 18, 2) as invoice_amount,
    try_to_date(nullif(paid_date, '')) as paid_date,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('erp', 'invoices') }}
qualify row_number() over (partition by invoice_id order by try_to_timestamp_ntz(updated_at) desc) = 1

