select
    vendor.vendor_sk,
    vendor.vendor_name,
    vendor.vendor_category,
    vendor.is_critical_supplier,
    date_trunc('month', gl.transaction_date) as spend_month,
    sum(abs(gl.transaction_amount)) as spend_amount,
    count(distinct gl.transaction_id) as transaction_count,
    max(gl.updated_at) as refreshed_at
from {{ ref('fact_gl_transactions') }} as gl
inner join {{ ref('dim_vendor') }} as vendor
    on gl.vendor_sk = vendor.vendor_sk
group by 1, 2, 3, 4, 5

