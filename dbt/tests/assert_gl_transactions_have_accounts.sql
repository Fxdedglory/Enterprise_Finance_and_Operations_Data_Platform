select gl.transaction_id
from {{ ref('silver_gl_transactions') }} as gl
left join {{ ref('silver_accounts') }} as account
    on gl.account_id = account.account_id
where account.account_id is null

