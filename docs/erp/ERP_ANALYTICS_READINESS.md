# ERP Analytics Readiness

Date: 2026-06-14

ERP-10-03 adds a read-only analytics readiness foundation over committed ERP records and workflow audit metadata.

## Scope

The analytics readiness foundation reads:

```text
data/erp/*
metadata/workflow_operations.json
data/erp/analytics_event_taxonomy.json
```

It does not create domain workflow records, append audit events, or mutate CSV/JSON files. The service is intended to make ERP audit and operational records ready for future dashboards, extracts, lineage views, and governance reporting.

## Subject Areas

`data/erp/analytics_event_taxonomy.json` defines the ERP analytics subject areas:

```text
GL
AP
Procurement
Inventory
AR
Cash Management
Fixed Assets
Financial Close
Administration
Reporting
Planning & Analytics
```

Each taxonomy entry maps a module/domain/workflow/action/record type to lifecycle status semantics, source workflow expectations, source operation expectations, and an analytics subject area.

ERP-11-01 adds Cash Management coverage for `bank_account` and `cash_ledger_entry` records, including lifecycle status checks and source workflow/source operation metadata expectations. ERP-11-02 adds `bank_statement`, `bank_statement_line`, `bank_reconciliation`, and `bank_reconciliation_match` coverage for reconciliation lineage, evidence, and data-quality checks. ERP-12-01 adds Planning & Analytics coverage for `budget_version`, `budget_line`, and read-only Budget vs Actual report semantics. ERP-12-02 adds Planning & Analytics coverage for `forecast_version`, `forecast_line`, `forecast_assumption`, and read-only Forecast vs Budget/Actual report semantics. ERP-13 adds General Ledger coverage for `subledger_posting_run`, `subledger_posting_run_line`, `subledger_gl_link`, and `subledger_posting_exception` records so lineage can connect AP, AR, Cash, Inventory, and Fixed Asset source documents to posting runs, source-linked Posted GL journals, GL links, and audit operations. ERP-14 updates taxonomy version `ERP-14-02` and adds Administration coverage for `accounting_configuration_diagnostic`, `accounting_remediation_run`, and `accounting_remediation_action` records. ERP-15 updates taxonomy version `ERP-15-02` and adds Administration / Configuration Resolvers coverage for read-only resolver outputs, document numbering consumption metadata, payment terms metadata, tax code metadata, reason-code source metadata, approval-rule preview metadata, and module-setting evidence. Rolling forecasts, workforce planning integration, external forecasting engines, ML forecasting, and external BI/warehouse integration remain out of scope.

## APIs

All routes are read-only GET endpoints and require the existing `report.read` permission through ERP RBAC:

| Route | Purpose |
| --- | --- |
| `/api/erp/analytics/event-taxonomy` | Return configured analytics subject areas and event/record taxonomy |
| `/api/erp/analytics/workflow-events` | Return normalized workflow operation events with practical filters |
| `/api/erp/analytics/workflow-summary` | Return counts by module, domain, workflow, action, actor, role, and day |
| `/api/erp/analytics/data-quality` | Check committed ERP records for keys, lifecycle status, source metadata, parent/line integrity, and audit linkage |
| `/api/erp/analytics/record-lineage` | Look up one record and return source workflow, source operation, creating event, related events, parent/child hints, and warnings |
| `/api/erp/analytics/module-coverage` | Return subject-area coverage, readiness score, event count, record count, and data-quality issue counts |

Supported filters where practical:

```text
module
domain
workflow
action
record_type
record_id
actor
role
start_date
end_date
status_before
status_after
source_workflow
source_operation_id
```

## Normalized Event Shape

Workflow events are normalized for analytics with these fields:

```text
operation_id
module
domain
workflow
action
record_type
record_id
status_before
status_after
actor
role
timestamp
confirm_generation
permission_checked
authorization_result
source_category
analytics_subject_area
request_summary
result_summary
```

Older events that predate RBAC metadata are returned with `not_recorded` values instead of failing reads.

## Data Quality

The readiness service checks committed ERP records for:

- Required record IDs and business keys.
- Duplicate business keys.
- Lifecycle statuses outside supported values.
- Missing source workflow or source operation metadata.
- Source operation IDs that do not match `metadata/workflow_operations.json`.
- Line/detail rows without a matching parent header.
- Non-numeric and negative amount/quantity fields where not expected.
- Draft/posted status conflicts and closed-period posting timing where enough data exists.

Header-only CSV files are treated as clean. Missing files are treated as not-started, not failed.

## UI

The ERP Administration page now includes an Analytics Readiness section with:

- Taxonomy, event, data-quality, RBAC, and readiness summary cards.
- Filters for events and coverage.
- Module coverage readiness table.
- Data quality issue table with user-readable remediation text.
- Workflow event table with normalized event metadata.
- Record lineage lookup, including ERP-13 Subledger Posting records and their source operation hints.
- Accounting Configuration Diagnostic records under Administration module coverage when evidence has been committed.
- Accounting Configuration Remediation run/action records under Administration module coverage when plans are committed.
- Administration / Configuration Resolvers coverage, including resolver-read semantics and numbering, payment terms, tax code, reason-code, approval, and module-setting metadata expectations.

The UI does not expose raw JSON to normal users.

## Validation

ERP-10-03 tests cover:

- Taxonomy endpoint access.
- Older event normalization and filters.
- Workflow summary totals.
- Header-only data-quality pass behavior.
- Missing keys, duplicate keys, orphan line rows, and missing source metadata.
- Source operation IDs missing from the audit ledger.
- Record lineage for matched and incomplete metadata.
- Module coverage scores.
- Read-only behavior with no CSV mutation and no audit append.
- Auditor read access and RBAC denial for an unknown role.
- ERP-13 Subledger Posting taxonomy coverage for General Ledger and lineage-ready source document, posting run, GL link, Posted journal, and audit operation records.
- ERP-14 Accounting Configuration Diagnostics and Remediation taxonomy coverage and module-readiness inclusion.
- ERP-15 Administration / Configuration Resolvers taxonomy coverage and document-numbering, payment terms, tax code, reason-code, approval, and module-setting metadata semantics.
