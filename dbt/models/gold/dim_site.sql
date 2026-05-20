select
    site_sk,
    site_id,
    site_name,
    state_code,
    site_type,
    is_active,
    updated_at
from {{ ref('silver_sites') }}

