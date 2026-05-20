select
    {{ surrogate_key(["site_id"]) }} as site_sk,
    site_id,
    site_name,
    state_code,
    site_type,
    is_active,
    updated_at
from {{ ref('stg_ops_sites') }}

