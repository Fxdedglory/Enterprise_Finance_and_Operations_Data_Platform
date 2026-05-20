select
    transaction_id::varchar as transaction_id,
    nullif(account_id, '')::varchar as account_id,
    nullif(customer_id, '')::varchar as customer_id,
    nullif(vendor_id, '')::varchar as vendor_id,
    try_to_date(transaction_date) as transaction_date,
    accounting_period::varchar as accounting_period,
    transaction_type::varchar as transaction_type,
    try_to_number(amount, 18, 2) as amount,
    currency_code::varchar as currency_code,
    memo::varchar as memo,
    try_to_timestamp_ntz(updated_at) as updated_at,
    _source_system::varchar as source_system,
    _source_file::varchar as source_file,
    try_to_number(_source_row_number) as source_row_number,
    _batch_id::varchar as batch_id,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('erp', 'gl_transactions') }}
qualify row_number() over (
    partition by transaction_id
    order by try_to_timestamp_ntz(updated_at) desc, try_to_number(_source_row_number) desc
) = 1

