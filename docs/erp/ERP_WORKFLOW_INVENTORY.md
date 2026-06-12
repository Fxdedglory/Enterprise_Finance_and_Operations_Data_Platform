# ERP Workflow Inventory

Date: 2026-06-12

## Current Workflow Surface

The repository currently supports simulator operations, not transactional ERP workflows. Existing write operations are mostly generation, validation, export, and operational smoke-test controls.

| Workflow | UI Entry | API | Mutates | Confirmation | Current Audit/Log |
| --- | --- | --- | --- | --- | --- |
| Seed generation | Dashboard action button | `POST /api/generation/seed` | Replaces active generated CSV source files and may load database mode | Request body `confirm=true` | Generation run CSV, generator status JSON, JSONL cycle log |
| Incremental generation | Dashboard action button | `POST /api/generation/incremental` | Writes incremental activity batch/source updates | Request body `confirm=true` | Generation run CSV, generator status JSON, JSONL cycle log |
| Validation run | Dashboard action button | `POST /api/generation/validation` | Writes latest validation result | None | Latest validation JSON, JSONL cycle log |
| Export batch | Dashboard/Exports action button | `POST /api/exports/batches` | Writes export files under configured export root | Request body `confirm=true` | Export manifests under export folders |
| Continuous start | Dashboard action button | `POST /api/generation/continuous/start` | Does not start a background process | Guarded response only | None beyond API response |
| Continuous stop | Dashboard action button | `POST /api/generation/continuous/stop` | Requests stop through simulator control file | None | Generator status/control files |
| ADLS smoke upload | API only in current UI inventory | `POST /api/operations/adls-smoke-upload` | Uploads tiny smoke batch when configured | Confirmation phrase | API response only |
| Sample data browsing | Domain pages | `GET /api/samples/{source}/{entity}` | No | None | None |
| Monitoring views | Health page | `GET /api/monitoring/*` | No | None | Monitoring payloads and placeholders |

## Current Workflow Strengths

- Write operations have some confirmation guardrails.
- Generation cycles record run history and status.
- Validation can be run through API and UI.
- Frontend already has a reusable action-button pattern.
- Backend returns a clear `confirmation_required` shape for missing body confirmation.

## ERP-01-01 Foundation Status

ERP-01-01 added shared backend workflow primitives in `app/backend/erp_workflow.py`. This is foundation code only; it does not implement Chart of Accounts or any GL/AP/AR/Procurement/Inventory workflow.

Implemented foundation behavior:

- Standard preview response shape with validation, impact summary, and stable preview hash.
- Standard validation error shape.
- Standard commit response shape.
- `X-Confirm-Generation: true` enforcement for future commit paths.
- Standard audit event creation with required ERP audit fields.
- Append-only audit persistence to `metadata/workflow_operations.json`.
- Operation ID generation.
- UTC timestamp normalization.
- JSON and CSV persistence helpers with same-directory temp files and atomic replace.

## ERP-02-01 Shell Status

ERP-02-01 added the transactional platform shell and navigation without implementing domain workflows.

Implemented shell pages:

- ERP Dashboard
- General Ledger
- Accounts Payable
- Accounts Receivable
- Procurement
- Inventory
- Fixed Assets
- Financial Reporting
- ERP Administration
- Audit Log

Each placeholder page provides a module title, enterprise description, readiness/status cards, and an empty state explaining that modal-first transactional workflows will be added in later sprints. The Audit Log placeholder acknowledges the ERP-01 audit foundation and `metadata/workflow_operations.json`.

## Current Workflow Gaps

- No modal form workflows.
- No ERP domain preview endpoints yet.
- No ERP domain commit endpoints yet.
- No domain record writes under `data/erp` yet.
- No status transition validation for ERP records.
- No role-aware workflow gates.

## Target ERP Workflow Status

| Roadmap Workflow | Current Evidence | Status |
| --- | --- | --- |
| GL-01 Chart of Accounts Management | Generated source table exists as `data/synthetic/netsuite/chart_of_accounts.csv` | Not implemented as operational workflow |
| GL-02 Journal Entry Workflow | Generated source tables exist and validation checks balanced transactions | Not implemented as operational workflow |
| GL-03 Fiscal Period Open/Close | Generated `accounting_periods` and `fiscal_close_status` exist | Not implemented as operational workflow |
| AP-01 Vendor Management | Generated `vendors.csv` exists | Not implemented as operational workflow |
| AP-02 Invoice Entry and Approval | Generated `vendor_bills` source tables exist | Not implemented as operational workflow |
| AP-03 Payment Run | No AP payment run table found | Missing |
| AR-01 Customer Management | Generated `customers.csv` exists | Not implemented as operational workflow |
| AR-02 Customer Invoice | Generated `invoices` and `invoice_lines` exist | Not implemented as operational workflow |
| AR-03 Cash Receipt Application | Generated `payments.csv` exists | Not implemented as operational workflow |
| PR-01 Purchase Requisition | No requisition table found | Missing |
| PO-01 Purchase Order | Generated `purchase_orders` and lines exist | Not implemented as operational workflow |
| REC-01 Receiving | SAP goods receipt tables exist | Not implemented as operational workflow |
| INV-01 Item Master | NetSuite `items` and SAP `material_master` exist | Not implemented as operational workflow |
| INV-02 Inventory Transaction | SAP `inventory_movements` exists | Not implemented as operational workflow |
| INV-03 Cycle Count | No cycle count workflow/table found | Missing |
| FA-01 Asset Acquisition | No fixed asset table found | Missing |
| FA-02 Depreciation Schedule | No depreciation schedule table found | Missing |
| FA-03 Asset Transfer/Disposal | No fixed asset lifecycle records found | Missing |
| Financial Reporting | Dashboard summaries and source samples exist | ERP reports missing |
| ERP Administration | Simulator config exists | ERP admin config missing |
| RBAC/Audit | Empty monitoring schemas expose role fields | Enforcement and audit missing |

## Workflow Foundation Contract

Every new ERP workflow should use this shape:

```text
POST /api/erp/{domain}/{workflow}/preview
  -> validates request
  -> returns preview payload, validation results, impact summary, and preview_hash
  -> writes nothing

POST /api/erp/{domain}/{workflow}/commit
  -> requires X-Confirm-Generation: true
  -> validates request again
  -> verifies or recomputes preview_hash
  -> writes domain record under data/erp
  -> appends metadata/workflow_operations.json event
  -> returns updated record/table state
```

Minimum audit fields:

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

## First Workflow Candidate

Chart of Accounts is the best first ERP workflow because:

- The generated source table already exists.
- Required validation is modest and deterministic.
- It establishes master-data create/edit/block/retire patterns.
- It can prove preview, commit, audit, duplicate-key validation, and table refresh behavior before more complex posting workflows.
