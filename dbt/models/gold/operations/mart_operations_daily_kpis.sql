with metric_rows as (
    select
        batch_release_date as metric_date,
        site_sk,
        units_released,
        units_started,
        0 as units_shipped,
        yield_pct,
        0 as late_shipment_count,
        0 as shipment_count,
        0 as quality_hold_count
    from {{ ref('fact_production_batches') }}

    union all

    select
        shipment_date as metric_date,
        site_sk,
        0 as units_released,
        0 as units_started,
        units_shipped,
        null as yield_pct,
        case when late_shipment_flag then 1 else 0 end as late_shipment_count,
        1 as shipment_count,
        0 as quality_hold_count
    from {{ ref('fact_shipments') }}

    union all

    select
        batch_release_date as metric_date,
        site_sk,
        0 as units_released,
        0 as units_started,
        0 as units_shipped,
        null as yield_pct,
        0 as late_shipment_count,
        0 as shipment_count,
        case when quality_hold_flag then 1 else 0 end as quality_hold_count
    from {{ ref('fact_production_batches') }}
)

select
    metric_date,
    site.site_name,
    site.state_code,
    sum(units_released) as units_released,
    sum(units_started) as units_started,
    sum(units_shipped) as units_shipped,
    avg(yield_pct) as average_yield_pct,
    sum(late_shipment_count) as late_shipment_count,
    sum(shipment_count) as shipment_count,
    case when sum(shipment_count) = 0 then null else 1 - (sum(late_shipment_count) / sum(shipment_count)) end as fulfillment_pct,
    sum(quality_hold_count) as quality_hold_count
from metric_rows
left join {{ ref('dim_site') }} as site
    on metric_rows.site_sk = site.site_sk
group by 1, 2, 3

