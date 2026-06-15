# ERP Deployment Readiness

Date: 2026-06-15

Release candidate: ERP RC1

Status: Local build/run ready; Azure App Service path documented but quota-blocked.

## Local Build And Run Assumptions

- Python dependencies are installed in `.venv` using `pip` and `requirements.txt`.
- Frontend dependencies are installed under `app/frontend/node_modules`.
- Vite build output is generated into `app/frontend/dist`.
- FastAPI serves the built frontend when `SIMULATOR_SERVE_FRONTEND=true`.
- Default local persistence is CSV/JSON.
- ERP operational files live under `data/erp`.
- Workflow audit events live in `metadata/workflow_operations.json`.
- Generated simulator source data lives under `data/synthetic` and remains ignored by Git.

## Environment And Configuration Assumptions

Documented runtime variables include:

| Variable | Local/default assumption |
| --- | --- |
| `SIMULATOR_ENV` | `local` |
| `SIMULATOR_APP_VERSION` | `0.1.0` |
| `SIMULATOR_BUILD_SHA` | `local` or deployment commit |
| `SIMULATOR_DATA_ROOT` | `data/synthetic` |
| `SIMULATOR_EXPORT_ROOT` | `data/synthetic/exports` |
| `SIMULATOR_DEFAULT_SEED` | `42` |
| `SIMULATOR_CONTINUOUS_INTERVAL_SECONDS` | `60` |
| `SIMULATOR_MIN_CONTINUOUS_INTERVAL_SECONDS` | `5` |
| `SIMULATOR_MAX_CONTINUOUS_CYCLES` | `96` |
| `SIMULATOR_ALLOW_INFINITE_CONTINUOUS` | `false` |
| `SIMULATOR_STORAGE_BACKEND` | `csv` locally; `postgresql` only when `SIMULATOR_DATABASE_URL` is configured |
| `SIMULATOR_DATABASE_URL` | Empty for local CSV mode |
| `SIMULATOR_CORS_ORIGINS` | Local Vite origins by default |
| `SIMULATOR_SERVE_FRONTEND` | `true` for App Service style single-host serving |
| `SIMULATOR_FRONTEND_DIST` | `app/frontend/dist` |
| `VITE_API_BASE_URL` | Empty for same-origin built deployment; local dev may use `http://127.0.0.1:8000` |
| `APPINSIGHTS_CONNECTION_STRING` | Optional and not committed |
| `AZURE_STORAGE_CONNECTION_STRING` | Optional and not committed |

Additional ADLS variables are documented in `.env.example` for Parquet lake upload support, but broad Azure Storage export persistence is not part of RC1.

## Validation Commands

Run from repository root:

```powershell
.\.venv\Scripts\python.exe scripts\preflight_check.py
.\.venv\Scripts\python.exe -m pytest
npm --prefix app/frontend run build
git diff --check
git diff --cached --check
```

Ruff is not applicable for documentation-only RC1 closure changes. If Python files are changed later, run:

```powershell
.\.venv\Scripts\python.exe -m ruff check <changed-python-files>
```

## Frontend Build Command

```powershell
npm --prefix app/frontend run build
```

For same-origin App Service style hosting, build with `VITE_API_BASE_URL` empty.

## Backend Run Command

Production-style local smoke:

```powershell
$env:SIMULATOR_SERVE_FRONTEND="true"
$env:SIMULATOR_FRONTEND_DIST="app/frontend/dist"
.\.venv\Scripts\python.exe scripts\start_app_service.py
```

Startup check:

```powershell
.\.venv\Scripts\python.exe scripts\start_app_service.py --check
```

Development alternative:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.backend.main:app --reload
```

## No-Docker / No-Kubernetes Constraint

This repository explicitly does not use:

- Docker
- Docker Compose
- uv
- Kubernetes
- AKS
- Helm
- container deployment configs

Preflight enforces this guardrail.

## Azure / App Service Readiness Notes

Documented Azure path:

- Azure App Service, Python 3.12.
- Built Vite assets served by FastAPI from `app/frontend/dist`.
- Startup command: `python scripts/start_app_service.py`.
- Same-origin deployment should build with `VITE_API_BASE_URL` empty.
- `SIMULATOR_SERVE_FRONTEND=true`.
- `SIMULATOR_FRONTEND_DIST=app/frontend/dist`.
- PostgreSQL is the documented durable source persistence path when `SIMULATOR_STORAGE_BACKEND=postgresql` and `SIMULATOR_DATABASE_URL` are set.
- App settings, database URLs, connection strings, and secrets must live in App Service settings, GitHub secrets, or Key Vault, not in Git.

Current Azure blocker:

- App Service deployment is blocked by subscription App Service Total VMs quota 0.
- No App Service, PostgreSQL server, Storage Account, or Application Insights resource is currently deployed from this repo.
- See `docs/azure/deployment_result.md` and `docs/azure/quota_unblock_plan.md`.

## Deployment Blockers

| Blocker | Severity | Status |
| --- | --- | --- |
| Azure App Service Total VMs quota is 0 in checked subscriptions | Deployment blocker for Azure App Service | Open outside application code |
| Manual browser DOM QA pending | External release evidence blocker | Open; internal fallback QA passed |

No application P0/P1/P2 defect blocker is known for internal RC1 handoff.
