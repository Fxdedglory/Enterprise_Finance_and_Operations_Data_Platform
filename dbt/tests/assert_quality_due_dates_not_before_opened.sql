select quality_event_nk
from {{ ref('silver_quality_events') }}
where due_date < opened_date

