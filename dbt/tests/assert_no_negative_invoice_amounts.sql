select invoice_id
from {{ ref('silver_invoices') }}
where invoice_amount < 0

