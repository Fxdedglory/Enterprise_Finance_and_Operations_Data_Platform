select
    account_sk,
    account_id,
    account_name,
    account_type,
    is_active,
    financial_statement_sign,
    updated_at
from {{ ref('silver_accounts') }}

