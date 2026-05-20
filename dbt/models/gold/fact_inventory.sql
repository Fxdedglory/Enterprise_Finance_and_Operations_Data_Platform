select
    inventory.inventory_sk,
    inventory.inventory_id,
    site.site_sk,
    product.product_sk,
    inventory.lot_number,
    inventory.quantity_on_hand,
    inventory.net_adjustment_quantity,
    inventory.adjusted_quantity_on_hand,
    inventory.reorder_point,
    to_number(to_char(inventory.expiration_date, 'YYYYMMDD')) as expiration_date_sk,
    inventory.expiration_date,
    inventory.inventory_status,
    inventory.below_reorder_point_flag,
    inventory.expiring_soon_flag,
    inventory.updated_at
from {{ ref('silver_inventory') }} as inventory
left join {{ ref('dim_site') }} as site
    on inventory.site_id = site.site_id
left join {{ ref('dim_product') }} as product
    on inventory.product_id = product.product_id

