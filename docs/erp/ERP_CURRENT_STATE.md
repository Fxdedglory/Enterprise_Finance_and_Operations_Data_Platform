# ERP Current State

Date: 2026-06-12

Repository: `E:\Enterprise_Finance_and_Operations_Data_Platform`

Discovery task: `ERP-00-01`

## Executive Summary

This repository is a working enterprise ERP source-system simulator. It generates NetSuite-like finance/ERP CSV data and SAP HANA-like manufacturing/operations CSV data, exposes a FastAPI backend, and provides a Vite/React internal admin console for monitoring, sample browsing, generation controls, validation, and exports.

It is not yet a modal-first transactional ERP application. The current implementation has generated source records, read-heavy APIs, confirmation-guarded simulator actions, and monitoring placeholders. It does not yet have per-record ERP workflows with preview -> commit, `X-Confirm-Generation: true`, domain audit events in `metadata/workflow_operations.json`, role-aware administration, or dedicated `data/erp` operational persistence.

Recommended first implementation sprint: build the ERP workflow/audit foundation before implementing any domain workflow. The source data model is already strong enough to seed or inform ERP workflows, but the platform primitives required by the roadmap are missing.

## Repository Notes

- `AGENTS.md` was not found anywhere under the repository.
- The only pre-existing untracked file before this discovery pass was `erp_data_expansion_result.md`; it was not modified.
- `docs/erp/` did not exist before this task.
- No screenshots, Figma exports, PDFs, or image references were found under `docs`, `app`, or `data`.

## Top-Level Structure

```text
.azure/                 Azure deployment support
.github/                CI/workflow files
app/
  backend/              FastAPI app, config, storage abstraction, ADLS smoke helper
  frontend/             Vite/React admin UI
data/
  reference/            Static reference data
  synthetic/            Generated NetSuite, SAP HANA, simulator control, and exports
docs/
  architecture/         Architecture notes and backlog
  azure/                Azure hosting/deployment notes
  contracts/            Simulator contracts
  mappings/             Source-system domain model notes
  runbooks/             Local, export, monitoring, and handoff runbooks
scripts/                Generators, validation, export, persistence, packaging, runners
sql/                    Source DDL and sample queries
tests/                  Pytest suite
```

## Application Architecture

Backend:

- Main entry point: `app/backend/main.py`
- Framework: FastAPI
- Config: `app/backend/config.py`, environment-driven settings
- Storage abstraction: `app/backend/storage.py`
- Default storage: file-backed CSV/JSON under `data/synthetic`
- Optional storage: PostgreSQL through `SIMULATOR_STORAGE_BACKEND=postgresql` and `SIMULATOR_DATABASE_URL`
- Frontend serving: backend can serve `app/frontend/dist` when `SIMULATOR_SERVE_FRONTEND=true`

Frontend:

- Entry point: `app/frontend/src/App.jsx`
- Styling: `app/frontend/src/styles.css`
- Build tool: Vite
- Framework: React
- Icons: `lucide-react`
- Current route sections: Simulator Dashboard, Customers, Vendors, Items, Inventory, Production Orders, Finance, Procurement, Quality, Exports, Simulator Health
- Current write controls use `window.confirm` and JSON payload flags rather than modal preview workflows.

Scripts:

- Seed generation: `scripts/generate_seed_data.py`
- Incremental generation: `scripts/generate_incremental_events.py`
- Shared generation service: `scripts/generation_service.py`
- Validation: `scripts/validate_erp_data.py`
- Source export: `scripts/export_source_batches.py`
- Parquet/data lake export: `scripts/export_to_parquet_lake.py`
- PostgreSQL path: `scripts/database_persistence.py`, `scripts/init_source_database.py`, `scripts/load_seed_data_to_database.py`
- Continuous local runner: `scripts/run_continuous_generation.py`
- Scheduled job runner: `scripts/run_erp_scheduled_job.py`
- Azure packaging: `scripts/package_app_service_zip.py`

## Current Workflow and Audit Pattern

Existing mutating simulator operations:

- `POST /api/generation/seed`
- `POST /api/generation/incremental`
- `POST /api/exports/batches`
- `POST /api/generation/validation`
- `POST /api/generation/continuous/stop`
- `POST /api/operations/adls-smoke-upload`

Current confirmation pattern:

- Seed, incremental, and export endpoints require `confirm=true` in the request body.
- Missing confirmation returns HTTP 409 with `status: confirmation_required`.
- ADLS smoke upload requires a confirmation phrase, not the generic confirm flag.
- The roadmap-required `X-Confirm-Generation: true` header is not implemented.

Current audit/log pattern:

- Generation runs are recorded in `data/synthetic/simulator_control/generation_runs.csv`.
- Generation logs are appended to `data/synthetic/simulator_control/generation_cycles.jsonl`.
- Latest validation is stored in `data/synthetic/simulator_control/latest_validation_result.json`.
- Monitoring endpoints expose empty security and user-access event schemas.
- `metadata/workflow_operations.json` does not exist.
- Domain records do not include `source_workflow` or `source_operation_id`.

## Persistence Pattern

The current design intentionally favors portable local CSV/JSON storage.

Implemented local data roots:

```text
data/synthetic/netsuite/
data/synthetic/sap_hana/
data/synthetic/simulator_control/
data/synthetic/exports/
```

Implemented storage helper behavior:

- CSV writes use temporary files followed by atomic replace.
- JSON writes use temporary files followed by atomic replace.
- `SourceStore` isolates API handlers from CSV versus PostgreSQL storage.
- PostgreSQL uses a generic `simulator_source.source_records` payload ledger.

Missing roadmap persistence roots:

```text
data/erp/
metadata/workflow_operations.json
```

## Existing Tests

Current pytest coverage includes:

- Backend API health, monitoring, generation, confirmation, frontend serving, and sample endpoints.
- Seed generation and historical date semantics.
- Incremental generation, validation, export manifests, and data quality examples.
- CSV and PostgreSQL storage abstraction behavior.
- Continuous runner guardrails.
- ADLS upload planning and smoke endpoint shape.
- Azure packaging guardrails.

Current tests do not yet cover:

- ERP domain preview endpoints.
- `X-Confirm-Generation: true`.
- Modal workflow semantics.
- Workflow operation audit events.
- ERP role/RBAC restrictions.
- Draft versus committed domain records.
- ERP reports that exclude drafts.

## Checks Run

Commands were run on 2026-06-12.

| Check | Result | Notes |
| --- | --- | --- |
| `python scripts\preflight_check.py` | Not available | Global `python` command is not installed or is shadowed by the Microsoft Store launcher. |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Failed | Existing guardrail failure: `no Docker/uv/Kubernetes artifacts remain (.dockerignore)`. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed | 43 tests passed. One Starlette/FastAPI test client deprecation warning. |
| `npm run build` in `app/frontend` | Passed | Vite build succeeded; output remained under `app/frontend/dist`. |

## ERP-00-R1 Remediation

ERP-00-R1 closed the discovery guardrail failure without implementing ERP feature code.

Original issue:

- `.\.venv\Scripts\python.exe scripts\preflight_check.py` failed because `.dockerignore` remained in a project that is explicitly no-Docker.

Inspection findings:

- `.dockerignore` contained Docker/container packaging ignore rules only. No current local, Azure App Service, or non-Docker workflow required it.
- `Dockerfile.erp-job` was also a tracked Docker artifact for a containerized scheduled job path.
- Historical Docker references remain in docs as migration/guardrail context and are not preflight-blocking artifacts.

Changes made:

- Removed `.dockerignore`.
- Removed `Dockerfile.erp-job`.
- Updated `scripts/preflight_check.py` so `Dockerfile.*` and `docker-compose.*` variants are also treated as forbidden Docker artifacts.
- Added `docs/erp/ERP_IMPLEMENTATION_ROADMAP.md`.

Final validation results:

| Check | Result | Notes |
| --- | --- | --- |
| Docker artifact search | Passed | No live Docker artifact files remain. Remaining Docker references are historical or guardrail documentation. |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed | No Docker/uv/Kubernetes artifacts remain; preflight passed. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed | 43 tests passed. One Starlette/FastAPI test client deprecation warning. |
| `npm run build` in `app/frontend` | Passed | Vite production build succeeded. |
| `git diff --check` | Passed | No whitespace errors. Git reported a line-ending normalization warning for `scripts/preflight_check.py`. |

## First Implementation Sprint Recommendation

Start with an ERP Foundation sprint, not a domain feature sprint.

### ERP-01-01: Workflow Preview/Commit/Audit Foundation

Build shared backend primitives for:

- Preview endpoints that do not mutate data.
- Commit endpoints that require `X-Confirm-Generation: true`.
- Stable preview hashing.
- Atomic writes for `data/erp` CSV/JSON records.
- `metadata/workflow_operations.json` append-only operation events.
- Common validation result shape.
- Tests proving preview is non-mutating, commit requires the header, and audit events are written.

### ERP-01-02: ERP Operational Shell

Adapt the existing admin console into the roadmap ERP navigation model:

- ERP Home
- Finance
- Procurement
- Inventory
- Reporting
- Administration

Keep the current simulator sections available only if they remain part of the product surface, or move them under a simulator/admin grouping.

### ERP-01-03: First Domain Workflow

Implement Chart of Accounts management first. It is the lowest-risk domain workflow because the repository already has `data/synthetic/netsuite/chart_of_accounts.csv` and GL validation logic. Write committed operational records to `data/erp/chart_of_accounts.csv`, not back into generated source exports.
