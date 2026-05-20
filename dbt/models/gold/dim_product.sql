select
    product_sk,
    product_id,
    product_name,
    product_family,
    updated_at
from {{ ref('silver_products') }}

