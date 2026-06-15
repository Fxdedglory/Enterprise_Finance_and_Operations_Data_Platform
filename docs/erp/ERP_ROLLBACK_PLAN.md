# ERP Rollback Plan

Date: 2026-06-15

Release candidate: ERP RC1

## Scope

This rollback plan covers the local Git repository, file-backed ERP operational data, workflow audit metadata, and documented future release tag rollback. It does not create a tag, deploy Azure resources, or introduce any external integration.

## Git Rollback Strategy

Preferred local investigation flow:

```powershell
git status --short
git log --oneline -10
```

To inspect a prior commit without changing branch history:

```powershell
git switch --detach <known-good-commit>
```

To return to the branch:

```powershell
git switch main
```

To create a rollback branch for fixes:

```powershell
git switch -c rollback/erp-rc1 <known-good-commit>
```

Avoid destructive rollback commands such as `git reset --hard` unless the repository owner explicitly approves them and any local work has been backed up.

## Release Tag Rollback Strategy

ERP-16-03 must not create a tag. After explicit approval, RC1 may be tagged with:

```powershell
git tag erp-rc1 <approved-commit>
git push origin erp-rc1
```

If a later release needs to roll back to RC1:

```powershell
git fetch --tags
git switch -c rollback/to-erp-rc1 erp-rc1
```

If a tag was created against the wrong commit, do not force-update it casually. Document the mistake, get explicit approval, then use the team's approved tag correction process.

## Data File Backup Guidance

Before testing a rollback that could write ERP operational records, back up:

```text
data/erp/
metadata/workflow_operations.json
```

Suggested local backup pattern:

```powershell
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
New-Item -ItemType Directory -Force -Path "backups\\erp-rollback-$stamp" | Out-Null
Copy-Item -Recurse -Force "data\\erp" "backups\\erp-rollback-$stamp\\data-erp"
Copy-Item -Force "metadata\\workflow_operations.json" "backups\\erp-rollback-$stamp\\workflow_operations.json"
```

`backups/**` is ignored by Git.

## Admin Configuration Rollback Guidance

ERP Administration configuration and resolver inputs are file-backed under `data/erp`, including:

- `approval_rules.csv`
- `payment_terms.csv`
- `tax_codes.csv`
- `numbering_sequences.csv`
- `reason_codes.csv`
- `posting_rules.csv`
- `currencies.csv`
- `module_settings.json`
- `posting_rule_templates.json`
- accounting diagnostic/remediation CSV files

To roll back configuration data:

1. Stop the local backend process.
2. Back up current `data/erp` and `metadata/workflow_operations.json`.
3. Restore the approved prior `data/erp` files.
4. Restore the matching `metadata/workflow_operations.json` if audit/data consistency matters for the rollback test.
5. Restart the backend.
6. Run validation commands below.

Do not hand-edit numbering sequences or audit event operation IDs unless the rollback owner explicitly documents the data correction.

## Validation After Rollback

Run:

```powershell
.\.venv\Scripts\python.exe scripts\preflight_check.py
.\.venv\Scripts\python.exe -m pytest
npm --prefix app/frontend run build
git diff --check
```

For runtime smoke:

```powershell
$env:SIMULATOR_SERVE_FRONTEND="true"
$env:SIMULATOR_FRONTEND_DIST="app/frontend/dist"
.\.venv\Scripts\python.exe scripts\start_app_service.py --check
.\.venv\Scripts\python.exe scripts\start_app_service.py
```

Then verify:

- `/api/health`
- `/erp-dashboard`
- `/administration/audit-log`
- `/api/erp/admin/audit-log` with `X-ERP-Role: Auditor`
- `/api/erp/analytics/data-quality` with `X-ERP-Role: Auditor`

## Rollback Exit Criteria

- [ ] Known-good commit or tag is identified.
- [ ] Data and audit files are backed up or intentionally not required.
- [ ] Application starts.
- [ ] Preflight passes.
- [ ] Pytest passes.
- [ ] Frontend build passes.
- [ ] Smoke routes return expected status.
- [ ] Any remaining defects are documented in `docs/erp/ERP_RC_DEFECT_LOG.md`.
