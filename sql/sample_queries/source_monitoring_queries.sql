-- Sample source-system monitoring queries for local simulator databases.

-- Row counts by logical source table.
select source_system, source_table, count(*) as row_count
from netsuite_transactions
group by source_system, source_table
union all
select source_system, source_table, count(*) as row_count
from sap_inventory_movements
group by source_system, source_table;

-- Latest extraction watermark by source table.
select source_system, source_table, max(updated_at) as max_updated_at, max(extracted_at) as max_extracted_at
from netsuite_transaction_lines
group by source_system, source_table;

-- Production yield watchlist.
select
    production_order_id,
    plant_id,
    material_id,
    planned_quantity,
    actual_good_quantity,
    scrap_quantity,
    actual_good_quantity / nullif(planned_quantity, 0) as yield_rate
from sap_production_orders
where actual_good_quantity / nullif(planned_quantity, 0) < 0.85;
