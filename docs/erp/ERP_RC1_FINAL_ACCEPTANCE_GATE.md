# ERP RC1 Final Acceptance Gate

Date: 2026-06-15

Release candidate: ERP RC1

Repository: `E:\Enterprise_Finance_and_Operations_Data_Platform`

Current reviewed commit hash at gate start:

```text
f487ee6 docs(erp): add rc1 closure handoff package
```

After this ERP-16-04 document is committed, the Product Owner should verify the final accepted `HEAD` with `git rev-parse HEAD` before approving any tag.

## RC1 Status

Status: Automated/Fallback QA Passed; Manual Browser DOM QA Pending

RC1 is ready for Product Owner tag decision review, but it is not fully manually accepted from a browser UI perspective. ERP-16-05 adds a manual browser QA results document with Pending/Not Tested route status because no manual browser DOM evidence is available.

## Validation Summary

Most recent completed validation baseline from ERP-16-03:

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 624 tests, 1 known warning |
| `npm --prefix app/frontend run build` | Passed with known Vite chunk-size warning |
| `git diff --check` | Passed |
| `git diff --cached --check` | Passed before commit |
| Ruff | Not applicable because only documentation files changed |

ERP-16-04 validation completed:

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe scripts\preflight_check.py` | Passed |
| `.\.venv\Scripts\python.exe -m pytest` | Passed: 624 tests, 1 known warning |
| `npm --prefix app/frontend run build` | Passed with known Vite chunk-size warning |
| `git diff --check` | Passed before staging |
| `git diff --cached --check` | Must pass after staging before commit |
| Ruff | Not applicable because only documentation files changed |

## Fallback Smoke Summary

ERP-16-02 browser smoke fallback evidence remains current:

| Smoke area | Result |
| --- | --- |
| SPA route fallback | 16 routes passed, 0 failures |
| Built frontend assets | 2 assets passed, 0 failures |
| API GET smoke | 32 endpoints passed, 0 failures |
| RBAC smoke | 3 checks passed, 0 failures |
| P0/P1/P2 defects found during smoke | 0 |

The fallback confirms route fallback, built asset, API, and RBAC stability. It does not replace a real browser DOM interaction pass.

## Manual Browser QA Status

Manual browser QA status: Pending

Manual checklist: `docs/erp/ERP_MANUAL_BROWSER_QA_CHECKLIST.md`

Manual results: `docs/erp/ERP_MANUAL_BROWSER_QA_RESULTS.md`

Pending evidence:

- Sidebar click navigation.
- Table/card rendering in a real browser DOM.
- Empty state rendering.
- Create/edit/action modal opening.
- Preview state rendering.
- Validation error display.
- Browser console review.
- Responsive overflow/layout review.
- Optional screenshots if a screenshot evidence policy is approved.

Do not claim full manual UI acceptance until the manual checklist is executed and signed off.

ERP-16-05 confirms that no manual browser evidence was available to convert the pending status to passed.

## Known Warnings

| ID | Warning | Status | Gate decision |
| --- | --- | --- | --- |
| RC-P3-001 | Vite large chunk-size warning during frontend build | Known P3 | Non-blocking for internal RC1 tag decision. |
| RC-P3-002 | Starlette TestClient deprecation warning during pytest | Known P3 | Non-blocking for internal RC1 tag decision. |

## Open Defects By Severity

| Severity | Count | Gate status |
| --- | ---: | --- |
| P0 | 0 | No release blocker documented. |
| P1 | 0 | No critical release blocker documented. |
| P2 | 0 | No major defect documented. |
| P3 | 2 | Known non-blocking warnings documented. |
| Evidence item | 1 | Manual browser DOM QA pending. |

## Source-Control Hygiene Status

Source-control check at gate start:

```text
git status --short
?? erp_data_expansion_result.md
```

Hygiene assessment:

- Only the pre-existing untracked `erp_data_expansion_result.md` file was present at gate start.
- `erp_data_expansion_result.md` must remain untracked, unstaged, and untouched.
- No git tag is created by ERP-16-04.
- No generated data, frontend build output, local secrets, large binaries, or package artifacts should be staged.
- Final staged diff should include only the final acceptance gate document and RC documentation updates.

## Tag Readiness Recommendation

Recommendation: Ready for Product Owner decision, not automatic tagging.

The Product Owner must explicitly choose whether to tag before a tag is created. Because manual browser DOM QA remains pending, the safest default is to approve the tag only after manual browser QA, unless the Product Owner accepts the pending manual QA evidence item for internal RC1 tagging.

Recommended tag commands only, after explicit Product Owner approval:

```powershell
git rev-parse HEAD
git tag erp-rc1 <current_commit_hash>
git push origin erp-rc1
```

Do not create the tag during ERP-16-04.

## Product Owner Decision Options

| Option | Meaning | Tag action |
| --- | --- | --- |
| Approve RC1 tag after manual browser QA | Manual checklist must be executed and defects resolved or accepted before tagging. | Tag after manual QA sign-off. |
| Approve RC1 tag with manual browser QA pending | Product Owner accepts automated/fallback QA evidence and pending manual DOM evidence item for internal RC1. | Tag the approved current commit after explicit approval. |
| Hold RC1 for remediation | Product Owner requires more QA, fixes, or documentation before RC1 tag. | Do not tag. |

## Gate Recommendation

Gate recommendation: Product Owner review required.

Recommended default: Approve RC1 tag after manual browser QA.

Acceptable internal-only alternative: Approve RC1 tag with manual browser QA pending, if the Product Owner explicitly accepts the documented limitation.
