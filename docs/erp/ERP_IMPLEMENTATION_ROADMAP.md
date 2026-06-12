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

Not present yet:

- `data/erp/` operational records.
- `metadata/workflow_operations.json`.
- ERP preview endpoints.
- ERP commit endpoints requiring `X-Confirm-Generation: true`.
- Modal-first ERP create/edit screens.
- ERP RBAC enforcement.
- ERP Administration configuration.
- Domain workflows for GL, AP, AR, Procurement, Inventory, Fixed Assets, Reporting, or Close.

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

Goal: establish the platform primitives that every domain workflow will reuse.

Build:

- `data/erp/` root.
- `metadata/workflow_operations.json`.
- Shared preview response shape.
- Stable preview hash generation.
- Commit confirmation dependency requiring `X-Confirm-Generation: true`.
- Atomic CSV/JSON helpers for operational ERP records.
- Append-only workflow audit helper.
- Common validation error shape.
- Current actor/role placeholder that can later connect to real auth.

Tests:

- Preview does not mutate files.
- Commit without `X-Confirm-Generation: true` is rejected.
- Commit with valid header writes one domain record.
- Commit appends one audit operation.
- Audit operation IDs are stable and unique.
- Invalid payloads return structured validation errors.

Definition of done:

- Preflight passes.
- Pytest passes.
- Frontend build passes if touched.
- No GL/AP/AR/Procurement/Inventory feature workflow is implemented in this sprint.

## Sprint ERP-02: ERP Shell and Administration Skeleton

Goal: align the UI and API surface to the target ERP product without implementing deep domain logic.

Build:

- ERP Home route.
- Finance, Procurement, Inventory, Reporting, and Administration navigation groups.
- Audit Log read-only page backed by `metadata/workflow_operations.json`.
- Administration placeholder pages for approval rules, fiscal calendar, numbering sequences, roles, and workflow configuration.
- Role matrix documentation.

Tests:

- ERP shell renders expected navigation.
- Audit log endpoint/page handles empty state.
- Admin placeholders do not mutate data.

## Sprint ERP-03: Chart of Accounts Workflow

Goal: implement the first real domain workflow after the platform foundation is proven.

Why first:

- The repo already has `data/synthetic/netsuite/chart_of_accounts.csv`.
- The validation rules are clear and bounded.
- It proves master-data create/edit/block/retire behavior before journal posting or subledger complexity.

Build:

- `data/erp/chart_of_accounts.csv`.
- Chart of Accounts list page.
- Create/edit/block/retire modal workflows.
- Preview endpoint.
- Commit endpoint requiring `X-Confirm-Generation: true`.
- Audit event for every committed account change.

Validation:

- Account code is unique.
- Parent account exists if supplied.
- Retired accounts cannot receive new postings.
- Posting accounts cannot have child accounts unless explicitly configured.

## Later Domain Sprints

After workflow foundation and Chart of Accounts are stable:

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
