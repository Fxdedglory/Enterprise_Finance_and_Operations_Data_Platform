with finance as (
    select
        max(accounting_period) as latest_accounting_period,
        sum(revenue_amount) as total_revenue,
        sum(operating_margin_amount) as operating_margin_amount,
        case when sum(revenue_amount) = 0 then null else sum(operating_margin_amount) / sum(revenue_amount) end as operating_margin_pct
    from {{ ref('mart_finance_monthly_close') }}
),

operations as (
    select
        sum(units_shipped) as units_shipped,
        sum(late_shipment_count) as late_shipment_count,
        case when sum(shipment_count) = 0 then null else 1 - (sum(late_shipment_count) / sum(shipment_count)) end as fulfillment_pct,
        avg(average_yield_pct) as average_yield_pct
    from {{ ref('mart_operations_daily_kpis') }}
),

quality as (
    select
        sum(open_event_count) as open_quality_events,
        sum(case when event_source = 'CAPA' then open_event_count else 0 end) as open_capas,
        case
            when sum(quality_event_count) = 0 then null
            else 1 - (sum(sla_breach_count) / sum(quality_event_count))
        end as sla_compliance_pct
    from {{ ref('mart_quality_sla') }}
)

select
    finance.latest_accounting_period,
    finance.total_revenue,
    finance.operating_margin_amount,
    finance.operating_margin_pct,
    operations.units_shipped,
    operations.late_shipment_count,
    operations.fulfillment_pct,
    operations.average_yield_pct,
    quality.open_quality_events,
    quality.open_capas,
    quality.sla_compliance_pct
from finance
cross join operations
cross join quality

