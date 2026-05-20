select
    account_id::varchar as account_id,
    account_name::varchar as account_name,
    account_type::varchar as account_type,
    try_to_boolean(is_active) as is_active,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('erp', 'chart_of_accounts') }}
qualify row_number() over (partition by account_id order by try_to_timestamp_ntz(updated_at) desc) = 1

