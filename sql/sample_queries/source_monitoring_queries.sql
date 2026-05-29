-- Sample source-system monitoring queries for the optional PostgreSQL source database.

-- Row counts by logical source table.
select source_namespace, source_table, count(*) as row_count
from simulator_source.source_records
group by source_namespace, source_table
order by source_namespace, source_table;

-- Latest extraction watermark by source table.
select
    source_namespace,
    source_table,
    max(updated_at) as max_updated_at,
    max(extracted_at) as max_extracted_at
from simulator_source.source_records
group by source_namespace, source_table
order by max_updated_at desc;

-- Production yield watchlist.
select
    payload->>'production_order_id' as production_order_id,
    payload->>'plant_id' as plant_id,
    payload->>'material_id' as material_id,
    (payload->>'planned_quantity')::numeric as planned_quantity,
    (payload->>'actual_good_quantity')::numeric as actual_good_quantity,
    (payload->>'scrap_quantity')::numeric as scrap_quantity,
    (payload->>'actual_good_quantity')::numeric
        / nullif((payload->>'planned_quantity')::numeric, 0) as yield_rate
from simulator_source.source_records
where source_namespace = 'sap_hana'
  and source_table = 'production_orders'
  and (payload->>'actual_good_quantity')::numeric
        / nullif((payload->>'planned_quantity')::numeric, 0) < 0.85;
