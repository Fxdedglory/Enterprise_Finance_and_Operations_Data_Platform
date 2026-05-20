select
    gl.accounting_period,
    sum(case when account.account_type = 'Revenue' then gl.transaction_amount else 0 end) as revenue_amount,
    sum(case when account.account_type = 'Expense' then abs(gl.transaction_amount) else 0 end) as expense_amount,
    sum(case when account.account_type = 'Revenue' then gl.transaction_amount else 0 end)
        - sum(case when account.account_type = 'Expense' then abs(gl.transaction_amount) else 0 end) as operating_margin_amount,
    case
        when sum(case when account.account_type = 'Revenue' then gl.transaction_amount else 0 end) = 0 then null
        else (
            sum(case when account.account_type = 'Revenue' then gl.transaction_amount else 0 end)
            - sum(case when account.account_type = 'Expense' then abs(gl.transaction_amount) else 0 end)
        ) / sum(case when account.account_type = 'Revenue' then gl.transaction_amount else 0 end)
    end as operating_margin_pct,
    count(*) as journal_line_count,
    max(gl.updated_at) as refreshed_at
from {{ ref('fact_gl_transactions') }} as gl
left join {{ ref('dim_account') }} as account
    on gl.account_sk = account.account_sk
group by 1

