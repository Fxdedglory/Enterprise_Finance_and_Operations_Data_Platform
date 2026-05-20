select
    {{ surrogate_key(["vendor_id"]) }} as vendor_sk,
    vendor_id,
    vendor_name,
    vendor_category,
    payment_terms,
    is_critical_supplier,
    updated_at
from {{ ref('stg_erp_vendors') }}

