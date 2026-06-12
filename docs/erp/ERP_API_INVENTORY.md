# ERP API Inventory

Date: 2026-06-12

## API Summary

The backend is a single FastAPI app in `app/backend/main.py`. Existing routes are simulator, generation, export, monitoring, validation, sample, and frontend-serving routes. No dedicated `/api/erp/...` workflow API namespace exists yet.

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

Roadmap gap:

- No endpoint currently checks `X-Confirm-Generation: true`.
- No endpoint currently pairs a preview hash with a commit.
- Confirmation is action-level, not workflow-operation-level.

## Missing ERP API Surface

Recommended namespace:

```text
/api/erp/*
```

Foundation endpoints to add first:

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/erp/audit/operations` | Read workflow operation audit events with filters |
| POST | `/api/erp/admin/config/preview` | Validate and preview ERP config changes |
| POST | `/api/erp/admin/config/commit` | Commit ERP config changes with confirmation header and audit |
| POST | `/api/erp/gl/chart-of-accounts/preview` | Preview chart of accounts change |
| POST | `/api/erp/gl/chart-of-accounts/commit` | Commit chart of accounts change |

Common backend primitives to add before domain expansion:

- `require_confirm_generation_header`
- `build_preview_hash`
- `append_workflow_operation`
- `read_erp_csv` and `write_erp_csv_atomic`
- `read_erp_json` and `write_erp_json_atomic`
- `validate_status_transition`
- `get_current_actor` placeholder
- `require_erp_role` placeholder or real RBAC hook if available

## API Test Gaps

Add tests for:

- Preview writes no files.
- Commit without `X-Confirm-Generation: true` returns HTTP 409 or 428.
- Commit with valid header writes a domain record.
- Commit appends one audit event.
- Duplicate business keys fail.
- Invalid status transitions fail.
- Unauthorized role cannot commit.
- Audit log endpoint is read-only.
