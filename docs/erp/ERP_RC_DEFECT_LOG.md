# ERP RC Defect Log

Date: 2026-06-15

This log tracks defects and release notes found during ERP-16 enterprise regression hardening and browser smoke QA.

## Open P0/P1/P2 Defects

No open P0, P1, or P2 defects are known after ERP-16-05 manual browser QA results documentation.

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
| RC-NOTE-001 | Note | Local workspace | `erp_data_expansion_result.md` is a pre-existing untracked local file. | Not modified | Do not stage or modify as part of ERP RC closure work. |
| RC-NOTE-002 | Note | Browser smoke documentation | Budget and Forecast smoke plan routes were corrected from `/reporting/...` to the actual navigation routes under `/planning/...`. | Closed | Documentation correction only; no product route defect found. |
| RC-NOTE-003 | Note | RC1 handoff | Manual browser DOM QA remains pending after automated/fallback QA. | Open evidence item | Internal RC1 handoff can proceed with this limitation documented; external sign-off needs manual browser QA execution. |
| RC-NOTE-004 | Note | Release tagging | ERP-16-03 documents recommended `erp-rc1` tag commands but does not create a tag. | Planned only | Create the tag only after explicit release approval. |
| RC-NOTE-005 | Note | Final acceptance gate | ERP-16-04 documents Product Owner tag decision options and preserves Manual Browser DOM QA Pending status. | Open decision item | Do not create `erp-rc1` until the Product Owner explicitly approves one of the tag options. |
| RC-NOTE-006 | Note | Manual browser QA results | ERP-16-05 records manual browser QA as Pending because no route-level manual DOM evidence is available. | Open evidence item | Do not claim full manual UI acceptance until manual browser QA is executed and signed off. |

## ERP-16-02 Smoke Outcome

| Area | Outcome |
| --- | --- |
| SPA route fallback smoke | Pass: 16 routes, 0 failures |
| Built asset smoke | Pass: 2 assets, 0 failures |
| API smoke | Pass: 32 endpoints, 0 failures |
| RBAC smoke | Pass: 3 checks, 0 failures |
| P0/P1 remediation required | None |
| P2/P3 defects newly found | None |
| Existing P3 warnings | Vite chunk-size warning and Starlette TestClient deprecation warning remain documented. |
| Manual browser DOM checks | Still required because no browser automation tooling exists in the repository. |

## ERP-16-03 RC1 Closure Outcome

| Area | Outcome |
| --- | --- |
| Closure report | Added |
| Release notes | Added |
| Handoff checklist | Added |
| Deployment readiness | Added |
| Rollback plan | Added |
| Manual browser QA checklist | Added |
| New P0/P1/P2 defects | None known |
| New dependencies | None |
| New business workflow code | None |

## ERP-16-05 Manual Browser QA Results Outcome

| Area | Outcome |
| --- | --- |
| Manual browser QA results document | Added |
| Manual browser QA status | Pending |
| Route-level manual results | Not Tested because evidence is not available |
| New P0/P1/P2 defects | None known from available evidence |
| New P2/P3 defects | None newly found |
| Existing P3 warnings | Vite chunk-size warning and Starlette TestClient deprecation warning remain documented |
| Tag created | No |
| New dependencies | None |
| New business workflow code | None |

## ERP-16-04 Final Acceptance Gate Outcome

| Area | Outcome |
| --- | --- |
| Final acceptance gate document | Added |
| Manual browser QA status | Pending |
| Product Owner tag options | Documented |
| Tag created | No |
| New P0/P1/P2 defects | None known |
| New dependencies | None |
| New business workflow code | None |

## Defect Handling Rules

- P0/P1 defects found during RC hardening must be fixed before marking the RC ready.
- P2/P3 defects may remain only if documented with a clear RC decision.
- Tests must not be weakened to hide defects.
- Workflows must not be removed to make validation pass.
