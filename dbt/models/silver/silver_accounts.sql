select
    {{ surrogate_key(["account_id"]) }} as account_sk,
    account_id,
    account_name,
    account_type,
    is_active,
    case
        when account_type = 'Revenue' then 1
        when account_type = 'Expense' then -1
        else 0
    end as financial_statement_sign,
    updated_at
from {{ ref('stg_erp_chart_of_accounts') }}

