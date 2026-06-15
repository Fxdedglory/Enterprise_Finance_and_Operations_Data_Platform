# ERP Frontend Security Remediation

Task: `ERP-FRONTEND-SEC-00`
Date: 2026-06-15
Status: implemented and validated

## Scope

`ERP-FRONTEND-SEC-00` remediated the ERP frontend npm audit high findings before `ERP-FE-01`. The task changed only frontend package files and ERP frontend documentation.

Out of scope items remained untouched: deployment, DNS, `erp.teemails.com` activation, site-wide launcher changes, Clinical or HR repositories, backend ERP workflow logic, database schema, unrelated ruff/Python fixes, new UI libraries, `npm audit fix --force`, and ERP-FE-01 UI implementation.

## Initial Source-Control State

Initial command:

```powershell
git status --short
```

Initial result:

```text
?? erp_data_expansion_result.md
```

Package state before changes:

```powershell
git diff -- app/frontend/package.json
git diff -- app/frontend/package-lock.json
```

Both package diffs were empty before remediation.

Protected file handling:

| File | Status | Handling |
| --- | --- | --- |
| `erp_data_expansion_result.md` | Untracked local evidence file | Preserved exactly; not modified, formatted, staged, or committed. |

## Audit Findings Before Remediation

Commands:

```powershell
cd app\frontend
npm audit --audit-level=high
npm audit --json
```

Findings:

| Package | Direct? | Severity | Dependency path | Finding |
| --- | --- | --- | --- | --- |
| `vite` | Yes | High | `vite@6.4.2` | `server.fs.deny` bypass on Windows alternate paths; launch-editor UNC path handling advisory also present in audit JSON. |
| `esbuild` | No | High | `vite -> esbuild@0.25.12` | Missing binary integrity verification advisory for `>=0.17.0 <0.28.1`. |

Audit summary before remediation:

```text
2 high severity vulnerabilities
```

`npm audit --json` reported `fixAvailable: true`. The first non-force fix was safe to try, but it did not fully clear the esbuild path.

## Remediation Performed

Attempted first:

```powershell
cd app\frontend
npm audit fix
```

Result:

- Non-force audit fix changed the lockfile but did not clear all findings.
- npm then reported that fully clearing the finding required `vite@8.0.16` and would otherwise require `npm audit fix --force`.
- `npm audit fix --force` was not run.

Targeted package remediation:

```powershell
cd app\frontend
npm install vite@^8.0.16 @vitejs/plugin-react@^6.0.2
```

Committed package changes:

| Package | Before | After | Reason |
| --- | --- | --- | --- |
| `vite` | `^6.0.7` resolved `6.4.2` | `^8.0.16` resolved `8.0.16` | Clears direct Vite advisories and removes the vulnerable esbuild dependency path. |
| `@vitejs/plugin-react` | `^4.3.4` resolved `4.7.0` | `^6.0.2` resolved `6.0.2` | Aligns React plugin with Vite 8 compatibility. |

No React, React DOM, lucide-react, backend, schema, or UI code changes were made.

Local environment note:

```text
node --version -> v24.11.0
```

Vite 8 build validation passed in this environment. The package-lock update reflects Vite 8's rolldown/lightningcss dependency graph.

## Audit Result After Remediation

Command:

```powershell
cd app\frontend
npm audit --audit-level=high
```

Result:

```text
found 0 vulnerabilities
```

`npm audit --json` reported:

```json
{
  "high": 0,
  "critical": 0,
  "total": 0
}
```

## Validation Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed. |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 625 tests passed in 77.00s; known Starlette TestClient deprecation warning remains. |
| `npm --prefix app/frontend run build` | Passed under Vite 8.0.16; existing large chunk warning remains at 982.80 kB. |
| `cd app\frontend; npm audit --audit-level=high` | Passed: found 0 vulnerabilities. |
| `.\.venv\Scripts\python.exe scripts\start_app_service.py --check` | Passed startup target check: `app.backend.main:app`. |
| Local Vite preview route smoke | Passed for all ERP manifest routes; each returned HTTP 200 and the SPA root. |
| `.\.venv\Scripts\python.exe -m ruff check .` | Failed on the known unrelated Python/import issues in `app/backend/monitor_publisher.py`, `scripts/historical_date_semantics.py`, and `tests/test_erp_site_integration_manifest.py`; not remediated in this task. |
| `git diff --check` | Passed after documentation updates. |
| `git diff --cached --check` | Passed before commit. |

Route smoke coverage:

```text
/ -> 200
/erp-dashboard -> 200
/finance/general-ledger -> 200
/finance/subledger-posting -> 200
/finance/cash-management -> 200
/finance/accounts-payable -> 200
/finance/accounts-receivable -> 200
/procurement -> 200
/inventory -> 200
/finance/fixed-assets -> 200
/reporting -> 200
/planning/budget-management -> 200
/planning/forecast-management -> 200
/administration -> 200
/administration/audit-log -> 200
/dashboard -> 200
/customers -> 200
/vendors -> 200
/items -> 200
/simulator/inventory -> 200
/production-orders -> 200
/finance -> 200
/simulator/procurement -> 200
/quality -> 200
/exports -> 200
/health -> 200
```

## Decision

`ERP-FE-01` is unblocked from the frontend npm audit perspective.

Remaining blockers and risks:

| Item | Status |
| --- | --- |
| Ruff baseline | Still blocked by unrelated existing Python/import issues; not fixed here. |
| Manual browser DOM QA | Still pending; route fallback smoke passed but no browser automation tooling is committed. |
| Vite bundle size | Existing advisory warning remains; consider code splitting in a later route modularization sprint. |
| ERP launch | Still blocked until hosting, DNS, TLS, health checks, persistence/environment approval, and Product/Security/Ops approval. |
| `erp_data_expansion_result.md` | Still protected local untracked evidence; preserve unless explicitly scoped. |

Recommended next step:

```text
ERP-FE-01 - ERP route-level refinement and dense module usability polish
```
