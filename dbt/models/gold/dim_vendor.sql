select
    vendor_sk,
    vendor_id,
    vendor_name,
    vendor_category,
    payment_terms,
    is_critical_supplier,
    updated_at
from {{ ref('silver_vendors') }}

