select
    batch.batch_sk,
    batch.batch_id,
    site.site_sk,
    product.product_sk,
    to_number(to_char(batch.batch_start_date, 'YYYYMMDD')) as batch_start_date_sk,
    to_number(to_char(batch.batch_release_date, 'YYYYMMDD')) as batch_release_date_sk,
    batch.batch_start_date,
    batch.batch_release_date,
    batch.batch_status,
    batch.units_started,
    batch.units_released,
    batch.yield_pct,
    batch.quality_hold_flag,
    batch.cycle_time_days,
    batch.updated_at
from {{ ref('silver_production_batches') }} as batch
left join {{ ref('dim_site') }} as site
    on batch.site_id = site.site_id
left join {{ ref('dim_product') }} as product
    on batch.product_id = product.product_id

