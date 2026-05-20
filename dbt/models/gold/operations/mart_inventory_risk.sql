select
    site.site_name,
    product.product_name,
    product.product_family,
    count(*) as lot_count,
    sum(inventory.adjusted_quantity_on_hand) as adjusted_quantity_on_hand,
    sum(case when inventory.below_reorder_point_flag then 1 else 0 end) as lots_below_reorder_point,
    sum(case when inventory.expiring_soon_flag then 1 else 0 end) as lots_expiring_soon,
    min(inventory.expiration_date) as next_expiration_date,
    max(inventory.updated_at) as refreshed_at
from {{ ref('fact_inventory') }} as inventory
left join {{ ref('dim_site') }} as site
    on inventory.site_sk = site.site_sk
left join {{ ref('dim_product') }} as product
    on inventory.product_sk = product.product_sk
group by 1, 2, 3

