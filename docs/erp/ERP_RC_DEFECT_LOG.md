# ERP RC Defect Log

Date: 2026-06-14

This log tracks defects and release notes found during ERP-16-01 enterprise regression hardening.

## Open P0/P1/P2 Defects

No open P0, P1, or P2 defects are known at documentation time.

| Severity | Count | RC decision |
| --- | ---: | --- |
| P0 | 0 | No known release blocker. |
| P1 | 0 | No known critical release blocker. |
| P2 | 0 | No known major defect requiring RC deferral. |

## Open P3 / Non-Blocking Warnings

| ID | Severity | Area | Summary | Status | RC decision |
| --- | --- | --- | --- | --- | --- |
| RC-P3-001 | P3 | Frontend build | Existing Vite warning that one or more chunks exceed the recommended 500 kB post-minification threshold. | Known | Non-blocking for internal RC. Track future targeted route-level splitting or dependency review. |
| RC-P3-002 | P3 | Backend tests | Existing Starlette TestClient deprecation warning emitted during pytest. | Known | Non-blocking for internal RC. Track future FastAPI/Starlette/httpx compatibility maintenance. |

## Source-Control Notes

| ID | Severity | Area | Summary | Status | RC decision |
| --- | --- | --- | --- | --- | --- |
| RC-NOTE-001 | Note | Local workspace | `erp_data_expansion_result.md` is a pre-existing untracked local file. | Not modified | Do not stage or modify as part of ERP-16-01. |

## Defect Handling Rules

- P0/P1 defects found during RC hardening must be fixed before marking the RC ready.
- P2/P3 defects may remain only if documented with a clear RC decision.
- Tests must not be weakened to hide defects.
- Workflows must not be removed to make validation pass.
