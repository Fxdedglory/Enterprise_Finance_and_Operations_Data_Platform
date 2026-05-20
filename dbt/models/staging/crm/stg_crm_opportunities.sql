select
    opportunity_id::varchar as opportunity_id,
    crm_customer_id::varchar as crm_customer_id,
    opportunity_name::varchar as opportunity_name,
    stage_name::varchar as stage_name,
    try_to_number(amount, 18, 2) as amount,
    try_to_timestamp_ntz(created_at) as created_at,
    try_to_date(expected_close_date) as expected_close_date,
    try_to_date(nullif(closed_at, '')) as closed_at,
    owner::varchar as owner,
    try_to_timestamp_ntz(updated_at) as updated_at,
    try_to_timestamp_ntz(_ingested_at) as ingested_at
from {{ source('crm', 'opportunities') }}
qualify row_number() over (partition by opportunity_id order by try_to_timestamp_ntz(updated_at) desc) = 1

