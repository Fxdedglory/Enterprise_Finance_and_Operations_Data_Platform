select
    stage_name,
    owner,
    count(*) as opportunity_count,
    sum(amount) as pipeline_amount,
    sum(weighted_pipeline_amount) as weighted_pipeline_amount,
    avg(sales_cycle_days) as average_sales_cycle_days,
    sum(case when stage_name = 'Closed Won' then amount else 0 end) as closed_won_amount,
    sum(case when stage_name in ('Closed Won', 'Closed Lost') then amount else 0 end) as closed_amount,
    case
        when sum(case when stage_name in ('Closed Won', 'Closed Lost') then amount else 0 end) = 0 then null
        else sum(case when stage_name = 'Closed Won' then amount else 0 end)
            / sum(case when stage_name in ('Closed Won', 'Closed Lost') then amount else 0 end)
    end as win_rate_amount_pct,
    max(updated_at) as refreshed_at
from {{ ref('fact_sales_pipeline') }}
group by 1, 2

