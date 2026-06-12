# ERP API Inventory

Date: 2026-06-12

## API Summary

The backend is a single FastAPI app in `app/backend/main.py`. Existing routes are simulator, generation, export, monitoring, validation, sample, and frontend-serving routes. No dedicated `/api/erp/...` workflow API namespace exists yet.

ERP-01-01 added shared ERP workflow utilities in `app/backend/erp_workflow.py`. These utilities are ready for future `/api/erp/...` routes but do not create GL/AP/AR/Procurement/Inventory workflows by themselves.

ERP-02-01 added frontend-only ERP shell routes. It did not add backend API routes.

## Request Models

Current request models:

| Model | Fields | Used By |
| --- | --- | --- |
| `SeedRequest` | `seed`, `scale`, `confirm` | `POST /api/generation/seed` |
| `IncrementalRequest` | `business_date`, `seed`, `confirm` | `POST /api/generation/incremental` |
| `ExportRequest` | `batch_id`, `confirm` | `POST /api/exports/batches` |
| `AdlsSmokeUploadRequest` | `confirm` | `POST /api/operations/adls-smoke-upload` |

## Existing Routes

### Health and Simulator Status

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Basic service health and metadata |
| GET | `/api/monitoring/health` | Monitoring health payload |
| GET | `/api/simulator/status` | Simulator row counts, storage, generation, export, validation, and frontend status |
| GET | `/api/simulator/config` | Sanitized runtime configuration |
| GET | `/api/simulator/health` | Aggregate simulator health |

### Dashboard

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/dashboard/summary` | Cached domain summary, row counts, generation, validation, export, and top table metrics |

### Generation

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/generation/runs` | Recent generation run history | None |
| GET | `/api/generation/status` | Current generation status | None |
| GET | `/api/generation/logs` | Recent JSONL generation logs | None |
| POST | `/api/generation/seed` | Run seed generation and replace generated source files | Request body `confirm=true` |
| POST | `/api/generation/incremental` | Run incremental generation | Request body `confirm=true` |
| POST | `/api/generation/validation` | Run source data validation | None |
| POST | `/api/generation/continuous/start` | Return guarded command for local continuous runner | None |
| POST | `/api/generation/continuous/stop` | Request stop for local continuous runner | None |

### Source Data Reads

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/row-counts` | Row counts by source namespace and table |
| GET | `/api/netsuite/{entity}` | NetSuite-like table rows |
| GET | `/api/sap/{entity}` | SAP HANA-like table rows |
| GET | `/api/samples/{source}/{entity}` | Sample table rows with metadata for UI pages |

### Exports

| Method | Route | Purpose | Confirmation |
| --- | --- | --- | --- |
| GET | `/api/exports/batches` | Export manifests | None |
| GET | `/api/exports/files` | Export file inventory | None |
| POST | `/api/exports/batches` | Create export batch | Request body `confirm=true` |

### Monitoring and Validation

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/monitoring/source-freshness` | Source freshness and latest generation/export/validation timestamps |
| GET | `/api/monitoring/validation` | Latest validation summary |
| GET | `/api/monitoring/export-manifest` | Latest export manifest summary |
| GET | `/api/monitoring/run-history` | Recent generation, validation, and export run history |
| GET | `/api/monitoring/security-events` | Empty security event schema placeholder |
| GET | `/api/monitoring/user-access` | Empty user access schema placeholder |
| GET | `/api/monitoring/schema-drift-events` | Schema drift rows from latest export monitoring data |
| GET | `/api/monitoring/data-quality-issues` | Data quality issue rows from latest export monitoring data |
| GET | `/api/validation/results` | Current validation payload |

### Operations and Frontend Serving

| Method | Route | Purpose |
| --- | --- | --- |
| POST | `/api/operations/adls-smoke-upload` | Run/upload tiny ADLS smoke batch after phrase confirmation |
| GET | `/assets/{asset_path:path}` | Serve built frontend assets |
| GET | `/` | Serve frontend root when built frontend exists |
| GET | `/{full_path:path}` | Serve frontend SPA fallback |

## ERP-02-01 Frontend Route Inventory

Client-side shell routes added or updated in `app/frontend/src/App.jsx`:

| Route | Page |
| --- | --- |
| `/erp-dashboard` | ERP Dashboard |
| `/finance/general-ledger` | General Ledger |
| `/finance/accounts-payable` | Accounts Payable |
| `/finance/accounts-receivable` | Accounts Receivable |
| `/finance/fixed-assets` | Fixed Assets |
| `/procurement` | Procurement |
| `/inventory` | Inventory |
| `/reporting` | Financial Reporting |
| `/administration` | ERP Administration |
| `/administration/audit-log` | Audit Log |
| `/dashboard` | Simulator Dashboard |
| `/simulator/inventory` | Simulator Inventory sample view |
| `/simulator/procurement` | Simulator Procurement sample view |
| `/finance` | Simulator Finance sample view |

The backend SPA fallback serves these client-side routes when the built frontend is available.

## Existing Confirmation Behavior

The helper `_require_confirmation` returns HTTP 409 when the body-level confirmation flag is missing.

Current response shape:

```json
{
  "detail": {
    "status": "confirmation_required",
    "action": "seed_generation",
    "message": "Seed generation replaces the active generated CSV source files. Resubmit with confirm=true."
  }
}
```

Roadmap gap for existing simulator endpoints:

- No existing simulator endpoint currently checks `X-Confirm-Generation: true`.
- No existing simulator endpoint currently pairs a preview hash with a commit.
- Confirmation is action-level, not workflow-operation-level.

## ERP-01-01 Workflow Utility Surface

Implemented in `app/backend/erp_workflow.py`:

| Utility | Purpose |
| --- | --- |
| `WorkflowContext` | Standard workflow identity fields used by preview, commit, and audit helpers |
| `build_preview_response` | Builds a standard non-mutating preview payload with validation, impact summary, and preview hash |
| `build_commit_response` | Builds a standard commit response with operation metadata and result summary |
| `validation_error` | Creates the standard field/code/message/severity validation error shape |
| `build_validation_result` | Wraps validation errors in a standard result object |
| `enforce_confirm_generation_header` | Rejects commits unless `X-Confirm-Generation: true` is supplied |
| `require_confirm_generation_header` | FastAPI dependency wrapper for future commit endpoints |
| `generate_operation_id` | Generates unique workflow operation IDs |
| `normalize_timestamp` | Normalizes workflow timestamps to UTC `Z` strings |
| `create_audit_event` | Creates audit events with the required ERP audit fields |
| `append_audit_event` | Appends audit events to `metadata/workflow_operations.json` |
| `commit_workflow_operation` | Shared commit helper that enforces confirmation, creates audit, appends audit, and returns commit response |
| `read_erp_json` / `write_erp_json` | JSON-safe ERP persistence helpers with atomic replace writes |
| `read_erp_csv` / `write_erp_csv` / `append_erp_csv_record` | CSV-safe ERP persistence helpers with atomic replace writes |

## Missing ERP API Surface

Recommended namespace:

```text
/api/erp/*
```

Future endpoints to add after the foundation:

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/erp/audit/operations` | Read workflow operation audit events with filters |
| POST | `/api/erp/admin/config/preview` | Validate and preview ERP config changes |
| POST | `/api/erp/admin/config/commit` | Commit ERP config changes with confirmation header and audit |
| POST | `/api/erp/gl/chart-of-accounts/preview` | Preview chart of accounts change |
| POST | `/api/erp/gl/chart-of-accounts/commit` | Commit chart of accounts change |

Remaining common backend primitives before broader domain expansion:

- Status transition validators.
- Current actor/auth integration.
- Role/RBAC dependencies.
- Audit log read/filter endpoint.

## API and Foundation Test Coverage

Implemented tests in `tests/test_erp_workflow_foundation.py`:

- Preview builds a response and does not mutate data.
- Commit without `X-Confirm-Generation: true` returns HTTP 409.
- Commit with valid header succeeds.
- Commit appends one audit event.
- Validation errors use the standard shape.
- Operation IDs are unique across repeated commits.
- JSON and CSV persistence helpers write safely.

Still needed when domain routes are added:

- Duplicate business keys fail.
- Invalid status transitions fail.
- Unauthorized role cannot commit.
- Audit log endpoint is read-only.
