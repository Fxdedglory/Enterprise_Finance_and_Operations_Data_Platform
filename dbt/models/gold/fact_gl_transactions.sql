select
    gl.gl_transaction_sk,
    gl.transaction_id,
    account.account_sk,
    customer.customer_sk,
    vendor.vendor_sk,
    to_number(to_char(gl.transaction_date, 'YYYYMMDD')) as transaction_date_sk,
    gl.transaction_date,
    gl.accounting_period,
    gl.transaction_type,
    gl.amount as transaction_amount,
    gl.currency_code,
    gl.memo,
    gl.source_system,
    gl.batch_id,
    gl.updated_at
from {{ ref('silver_gl_transactions') }} as gl
left join {{ ref('dim_account') }} as account
    on gl.account_id = account.account_id
left join {{ ref('dim_customer') }} as customer
    on gl.customer_id = customer.erp_customer_id
left join {{ ref('dim_vendor') }} as vendor
    on gl.vendor_id = vendor.vendor_id

