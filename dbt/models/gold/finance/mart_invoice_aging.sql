select
    customer.customer_sk,
    customer.customer_name,
    customer.customer_segment,
    invoice.aging_bucket,
    count(*) as invoice_count,
    sum(invoice.invoice_amount) as invoice_amount,
    sum(case when invoice.paid_date is null then invoice.invoice_amount else 0 end) as open_invoice_amount,
    max(invoice.days_past_due) as max_days_past_due,
    max(invoice.updated_at) as refreshed_at
from {{ ref('silver_invoices') }} as invoice
left join {{ ref('dim_customer') }} as customer
    on invoice.customer_id = customer.erp_customer_id
group by 1, 2, 3, 4

