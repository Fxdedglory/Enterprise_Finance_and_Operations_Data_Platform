# Data Quality Framework

The project uses layered quality controls:

- Source freshness checks on every Bronze source.
- Staging uniqueness and accepted-value tests.
- Silver relationship and business-rule tests.
- Gold fact/dimension relationship tests.
- Operational logging in `pipeline_run_history`, `pipeline_alerts`, and `data_quality_results`.

Example validations include duplicate invoices, orphaned account IDs, invalid statuses, negative invoice amounts, and quality due dates before opened dates.

