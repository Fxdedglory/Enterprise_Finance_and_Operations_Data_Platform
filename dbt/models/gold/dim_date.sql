with date_spine as (
    select dateadd('day', seq4(), to_date('2025-01-01')) as date_day
    from table(generator(rowcount => 1095))
)

select
    to_number(to_char(date_day, 'YYYYMMDD')) as date_sk,
    date_day,
    year(date_day) as calendar_year,
    quarter(date_day) as calendar_quarter,
    month(date_day) as calendar_month,
    monthname(date_day) as calendar_month_name,
    weekiso(date_day) as iso_week,
    dayofweekiso(date_day) as day_of_week,
    dayname(date_day) as day_name,
    date_trunc('month', date_day) as month_start_date,
    date_trunc('quarter', date_day) as quarter_start_date,
    case when dayofweekiso(date_day) in (6, 7) then true else false end as is_weekend
from date_spine

