# ERP Audit Log

Date: 2026-06-14

ERP-10-02 adds a read-only Audit Log service and UI over `metadata/workflow_operations.json`.

## Source

The audit log reads the append-only workflow operation ledger:

```text
metadata/workflow_operations.json
```

The Audit Log service does not append events, create workflow events, or mutate the ledger during reads. It gracefully handles older audit records that do not contain RBAC metadata.

## API

```text
GET /api/erp/admin/audit-log
```

Supported filters:

```text
module
domain
workflow
action
record_type
record_id
actor
start_date
end_date
confirm_generation
status_before
status_after
limit
```

The route requires `audit_log.read`. System Admin, ERP Admin, Controller, and Auditor can read the log by default.

## Event Fields

Standard workflow events include:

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
timestamp
confirm_generation
preview_hash
request_summary
result_summary
```

ERP-10-02 adds authorization metadata to future guarded commits where available:

```text
role
permission_checked
authorization_result
```

Older records without those fields are displayed as legacy events rather than failing the API or UI.

## UI

The `/administration/audit-log` route now renders:

- Summary cards for event count, confirmed event count, and current role.
- Filters for module, domain, workflow, action, actor, record type, record ID, date range, confirmation, and status before/after.
- A table with operation ID, module/domain/workflow/action, actor, timestamp, record type/id, status before/after, confirmation indicator, and authorization summary.
- Empty state and error state.

The UI does not show raw JSON to normal users.
