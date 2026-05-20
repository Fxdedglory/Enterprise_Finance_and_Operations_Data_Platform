select
    shipment.shipment_sk,
    shipment.shipment_id,
    customer.customer_sk,
    site.site_sk,
    to_number(to_char(shipment.shipment_date, 'YYYYMMDD')) as shipment_date_sk,
    to_number(to_char(shipment.promised_date, 'YYYYMMDD')) as promised_date_sk,
    shipment.shipment_date,
    shipment.promised_date,
    shipment.shipment_status,
    shipment.units_shipped,
    shipment.cold_chain_excursion_flag,
    shipment.late_shipment_flag,
    shipment.days_late,
    shipment.updated_at
from {{ ref('silver_shipments') }} as shipment
left join {{ ref('dim_customer') }} as customer
    on shipment.customer_id = customer.erp_customer_id
left join {{ ref('dim_site') }} as site
    on shipment.site_id = site.site_id

