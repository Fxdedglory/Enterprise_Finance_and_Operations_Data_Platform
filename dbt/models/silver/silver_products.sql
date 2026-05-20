with products as (
    select product_id, product_name, product_family, updated_at, 1 as source_priority
    from {{ ref('stg_ops_inventory') }}

    union all

    select product_id, product_name, product_family, updated_at, 2 as source_priority
    from {{ ref('stg_ops_production_batches') }}
)

select
    {{ surrogate_key(["product_id"]) }} as product_sk,
    product_id,
    product_name,
    product_family,
    updated_at
from products
where product_id is not null
qualify row_number() over (
    partition by product_id
    order by source_priority asc, updated_at desc
) = 1

