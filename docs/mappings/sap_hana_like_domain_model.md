# SAP HANA-Like Domain Model

Status: planned source model. No production implementation exists yet.

## Purpose

Model SAP HANA / SAP S/4HANA-like manufacturing, inventory, quality, and site operations data for a regenerative medicine CDMO. The model should support realistic production order flow, material movement, quality inspection, batch traceability, and inventory valuation.

## Core Design Principles

```text
plant and storage location hierarchy
material master data
batch and lot traceability
production orders and operations
goods receipts and goods issues
inspection lots and quality results
cost centers and profit centers
material ledger-like cost records
created_at and updated_at watermarks
source-system extraction metadata
```

## Master Data Entities

### plants

Maps to manufacturing and distribution sites.

Key fields:

```text
plant_id
plant_code
plant_name
site_id
city
state_region
country
timezone
plant_status
```

Required plant/site coverage:

```text
Alachua, Florida
West Lafayette, Indiana
Eden Prairie, Minnesota
Glencoe, Minnesota
Neunkirchen, Germany
Glasgow, United Kingdom
Marton, New Zealand
```

### storage_locations

Key fields:

```text
storage_location_id
plant_id
storage_location_code
storage_location_name
storage_type
temperature_controlled
status
```

### material_master

Key fields:

```text
material_id
material_number
material_description
material_type
product_family
biomaterial_category
base_uom
batch_managed
shelf_life_days
cold_chain_required
standard_cost
status
```

Material types:

```text
RAW
WIP
FINISHED_GOOD
PACKAGING
QC_SAMPLE
MRO
```

### units_of_measure

Key fields:

```text
uom_id
uom_code
uom_description
base_conversion_factor
```

### batches_lots

Key fields:

```text
batch_id
batch_number
material_id
plant_id
manufacture_date
expiration_date
batch_status
donor_screening_status
sterilization_status
release_status
created_at
updated_at
```

### work_centers

Key fields:

```text
work_center_id
plant_id
work_center_code
work_center_name
work_center_type
capacity_hours_per_day
status
```

### routings and routing_operations

Routing header:

```text
routing_id
material_id
plant_id
routing_version
status
effective_start_date
effective_end_date
```

Operation detail:

```text
routing_operation_id
routing_id
operation_sequence
operation_code
operation_description
work_center_id
standard_labor_minutes
standard_machine_minutes
expected_yield_percent
```

### cost_centers and profit_centers

Cost center fields:

```text
cost_center_id
cost_center_code
cost_center_name
plant_id
department_id
status
```

Profit center fields:

```text
profit_center_id
profit_center_code
profit_center_name
product_family
region
status
```

## Manufacturing Entities

### production_orders

Key fields:

```text
production_order_id
production_order_number
material_id
batch_id
plant_id
routing_id
order_status
planned_start_date
planned_finish_date
actual_start_at
actual_finish_at
planned_quantity
actual_good_quantity
scrap_quantity
rework_quantity
base_uom
cost_center_id
profit_center_id
created_at
updated_at
```

### production_order_operations

Key fields:

```text
production_order_operation_id
production_order_id
routing_operation_id
operation_sequence
work_center_id
operation_status
planned_start_at
planned_finish_at
actual_start_at
actual_finish_at
actual_labor_minutes
actual_machine_minutes
yield_quantity
scrap_quantity
rework_quantity
```

## Inventory Movement Entities

### goods_receipts

Key fields:

```text
goods_receipt_id
movement_document_number
movement_date
plant_id
storage_location_id
material_id
batch_id
quantity
uom_code
receipt_source
purchase_order_id
production_order_id
created_at
updated_at
```

### goods_issues

Key fields:

```text
goods_issue_id
movement_document_number
movement_date
plant_id
storage_location_id
material_id
batch_id
quantity
uom_code
issue_reason
production_order_id
cost_center_id
created_at
updated_at
```

### inventory_movements

Universal movement table for source extraction.

Key fields:

```text
inventory_movement_id
movement_document_number
movement_line_number
movement_type
movement_date
plant_id
storage_location_id
material_id
batch_id
quantity
uom_code
debit_credit_indicator
valuation_amount
currency
reference_document_type
reference_document_id
created_at
updated_at
```

Movement types:

```text
101 goods receipt for purchase order
102 goods receipt reversal
261 goods issue to production order
262 goods issue reversal
311 storage location transfer
321 quality to unrestricted release
343 unrestricted to blocked
551 scrap
601 goods issue for delivery
```

## Quality Entities

### inspection_lots

Key fields:

```text
inspection_lot_id
inspection_lot_number
material_id
batch_id
plant_id
inspection_type
lot_created_at
sample_quantity
inspection_status
usage_decision
usage_decision_at
```

### quality_results

Key fields:

```text
quality_result_id
inspection_lot_id
characteristic_code
characteristic_name
result_value
result_uom
lower_spec_limit
upper_spec_limit
result_status
recorded_at
```

### nonconformance_events

Key fields:

```text
nonconformance_event_id
event_number
plant_id
material_id
batch_id
production_order_id
inspection_lot_id
event_type
severity
event_status
detected_at
disposition
capa_required
estimated_quality_cost
```

## Material Ledger-Like Cost Records

### material_cost_records

Key fields:

```text
material_cost_record_id
material_id
plant_id
fiscal_period
standard_cost
actual_cost
currency
price_variance_amount
usage_variance_amount
scrap_cost_amount
rework_cost_amount
created_at
updated_at
```

## Site Operations Status

### site_operations_status

Key fields:

```text
site_operations_status_id
plant_id
status_date
production_capacity_percent
open_production_orders
overdue_orders
inventory_hold_count
open_quality_events
staffing_constraint_flag
equipment_constraint_flag
status_summary
```

## Relationships

```text
plants 1-to-many storage_locations
plants 1-to-many work_centers
plants 1-to-many production_orders
material_master 1-to-many batches_lots
material_master 1-to-many production_orders
routings 1-to-many routing_operations
production_orders 1-to-many production_order_operations
production_orders 1-to-many inventory_movements
batches_lots 1-to-many inventory_movements
inspection_lots 1-to-many quality_results
inspection_lots 1-to-many nonconformance_events
cost_centers 1-to-many production_orders
profit_centers 1-to-many production_orders
```

## Synthetic Realism Requirements

The generator should simulate:

```text
site-specific production constraints
regulated quality outcomes
inspection holds
batch release decisions
yield variance
scrap and rework
inventory aging
blocked stock
cold-chain storage and shipping signals
vendor material risk
material shortages
backorders
late goods receipts
production order rescheduling
```

## Future Downstream Alignment

Primary downstream facts:

```text
fact_inventory_movement
fact_production_order
fact_quality_event
fact_procurement
```

Primary downstream dimensions:

```text
dim_site
dim_material
dim_product
dim_work_center
dim_cost_center
dim_profit_center
dim_quality_event_type
dim_date
```
