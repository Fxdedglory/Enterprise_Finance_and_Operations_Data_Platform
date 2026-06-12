# ERP Implementation Roadmap

Date: 2026-06-12

Repository: `E:\Enterprise_Finance_and_Operations_Data_Platform`

## Roadmap Position

Discovery found that this repository is currently a working ERP source-system simulator. It generates NetSuite-like finance/ERP extracts and SAP HANA-like operations/manufacturing extracts, then exposes them through a FastAPI backend and Vite/React admin console.

The target product is different: a modal-first transactional ERP platform with controlled user workflows, preview before commit, `X-Confirm-Generation: true`, operational CSV/JSON persistence, workflow audit events, role-aware administration, and enterprise-grade validation.

The implementation roadmap should therefore build platform workflow foundations before adding domain features.

## Current Baseline

Already present:

- FastAPI backend and Vite/React admin UI.
- Generated NetSuite-like and SAP HANA-like source tables.
- CSV/JSON local persistence for generated data.
- Optional PostgreSQL source-record store.
- Generator, validation, export, monitoring, and packaging scripts.
- Tests for simulator generation, validation, exports, storage abstraction, API shape, and Azure packaging.
- ERP-01-01 workflow/audit foundation utilities in `app/backend/erp_workflow.py`.
- `data/erp/` root for future operational ERP records.
- `metadata/workflow_operations.json` audit ledger initialized as an empty JSON array.
- ERP-02-01 transactional platform shell and grouped navigation.
- ERP Dashboard plus placeholder pages for Accounts Payable, Accounts Receivable, Procurement, Inventory, Fixed Assets, Financial Reporting, ERP Administration, and Audit Log.
- ERP-03-01 General Ledger Chart of Accounts workflow with modal preview, confirmed commit, CSV persistence, and audit append.

Not present yet:

- Journal entry workflow.
- Fiscal period workflow.
- AP, AR, Procurement, Inventory, Fixed Assets, Reporting, and Close workflows.
- ERP RBAC enforcement.
- ERP Administration configuration.
- Audit log read/filter endpoint.

## Implementation Principles

Every ERP workflow should follow this product contract:

```text
user action
-> modal form
-> validation
-> preview payload
-> user confirmation
-> commit with X-Confirm-Generation: true
-> write operational ERP record
-> append workflow audit event
-> return updated table/dashboard state
```

Generated source-system files under `data/synthetic` should remain separate from committed ERP workflow records under `data/erp`.

## Sprint ERP-01: Workflow and Audit Foundation

Status: implemented as ERP-01-01 foundation utilities. Domain workflows remain intentionally unimplemented.

Implemented:

- `data/erp/` root.
- `metadata/workflow_operations.json`.
- Shared preview response shape.
- Stable preview hash generation.
- Commit confirmation dependency requiring `X-Confirm-Generation: true`.
- Atomic CSV/JSON helpers for operational ERP records.
- Append-only workflow audit helper.
- Common validation error shape.

Tested:

- Preview does not mutate files.
- Commit without `X-Confirm-Generation: true` is rejected.
- Commit with valid header succeeds.
- Commit appends one audit operation.
- Audit operation IDs are unique across repeated commits.
- Invalid payloads return structured validation errors.
- JSON and CSV persistence helpers write safely.

Remaining foundation-adjacent work before broad domain expansion:

- Actor/auth integration.
- Role/RBAC dependencies.
- Status transition validators.
- Audit log read/filter endpoint.

## Sprint ERP-02: ERP Shell and Administration Skeleton

Status: shell implemented as ERP-02-01. Administration remains placeholder-only.

Implemented:

- ERP Home route.
- Finance, Procurement, Inventory, Reporting, and Administration navigation groups.
- ERP Dashboard with high-level module readiness cards.
- Placeholder pages for General Ledger, Accounts Payable, Accounts Receivable, Procurement, Inventory, Fixed Assets, Financial Reporting, ERP Administration, and Audit Log.
- Audit Log placeholder that acknowledges `metadata/workflow_operations.json` and the ERP-01 audit foundation.
- Existing simulator dashboard, sample tables, exports, and health views preserved under a simulator navigation group.

Still pending:

- Modal workflow screens beyond General Ledger Chart of Accounts.
- Domain API routes beyond General Ledger Chart of Accounts.
- Audit log API read/filter endpoint.
- ERP role matrix implementation.

## Sprint ERP-03: Chart of Accounts Workflow

Status: implemented as ERP-03-01. This is the first real domain workflow after the platform foundation.

Implemented:

- `data/erp/chart_of_accounts.csv`.
- `app/backend/erp_chart_of_accounts.py` service.
- `GET /api/erp/gl/chart-of-accounts`.
- Preview and commit endpoints for create, update, and status change.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Audit events appended to `metadata/workflow_operations.json`.
- General Ledger page with Chart of Accounts table, create/edit/status modal, validation errors, preview state, and confirmed commit.

Validation:

- Account code is required and unique.
- Account name, type, and normal balance are required.
- Parent account code must exist if supplied.
- Retired parent accounts are rejected.
- Draft, Active, Blocked, and Retired statuses are supported.
- Invalid status transitions are rejected.
- Retired accounts cannot be reactivated by the current supported transition map.
- Blocked and Retired accounts are not postable.
- Preview paths do not mutate `data/erp/chart_of_accounts.csv`.

Explicitly not implemented in ERP-03:

- Journal entry posting.
- Fiscal period open/close.
- Subledger workflows.
- Reporting workflows.

## Later Domain Sprints

After workflow foundation, shell, and Chart of Accounts are stable:

1. Fiscal periods and journal entry workflow.
2. Trial balance and GL detail reporting.
3. Vendor management.
4. Requisitions, purchase orders, receiving.
5. AP invoice and payment run.
6. Item master, warehouses, inventory transactions, cycle counts.
7. Customer management, AR invoices, cash receipts, AR aging.
8. Fixed assets, depreciation, transfers, disposals.
9. Financial reporting package and close dashboard.
10. ERP Administration, RBAC hardening, and analytics readiness.

## Guardrails

- Do not write domain feature code before workflow/audit foundation.
- Do not write committed ERP workflow records into `data/synthetic`.
- Do not reintroduce Docker, Docker Compose, uv, Kubernetes, AKS, Helm, or container deployment artifacts.
- Do not add downstream Snowflake, dbt, Power BI, SharePoint, or clinical/HR platform implementation code.
- Keep generated data, frontend build output, local secrets, and packaged artifacts out of Git.
