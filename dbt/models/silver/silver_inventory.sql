{{ config(materialized='incremental', unique_key='inventory_id', incremental_strategy='merge', on_schema_change='sync_all_columns') }}

with adjustments as (
    select
        site_id,
        product_id,
        lot_number,
        sum(adjustment_quantity) as net_adjustment_quantity,
        max(updated_at) as last_adjustment_at
    from {{ ref('stg_sharepoint_inventory_adjustments') }}
    group by 1, 2, 3
)

select
    {{ surrogate_key(["inventory.inventory_id"]) }} as inventory_sk,
    inventory.inventory_id,
    inventory.site_id,
    inventory.product_id,
    inventory.product_name,
    inventory.product_family,
    inventory.lot_number,
    inventory.quantity_on_hand,
    coalesce(adjustments.net_adjustment_quantity, 0) as net_adjustment_quantity,
    inventory.quantity_on_hand + coalesce(adjustments.net_adjustment_quantity, 0) as adjusted_quantity_on_hand,
    inventory.reorder_point,
    inventory.expiration_date,
    inventory.inventory_status,
    case
        when inventory.quantity_on_hand + coalesce(adjustments.net_adjustment_quantity, 0) <= inventory.reorder_point then true
        else false
    end as below_reorder_point_flag,
    case
        when inventory.expiration_date <= dateadd('day', 30, current_date()) then true
        else false
    end as expiring_soon_flag,
    greatest(
        inventory.updated_at,
        coalesce(adjustments.last_adjustment_at, '1900-01-01'::timestamp_ntz)
    ) as updated_at
from {{ ref('stg_ops_inventory') }} as inventory
left join adjustments
    on inventory.site_id = adjustments.site_id
    and inventory.product_id = adjustments.product_id
    and inventory.lot_number = adjustments.lot_number
{% if is_incremental() %}
where inventory.updated_at >= (select coalesce(max(updated_at), '1900-01-01'::timestamp_ntz) from {{ this }})
{% endif %}

