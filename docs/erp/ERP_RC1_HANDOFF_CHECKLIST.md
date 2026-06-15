# ERP RC1 Handoff Checklist

Date: 2026-06-15

Release candidate: ERP RC1

## Source-Control Status Expectations

Before handoff:

- [ ] Working tree contains only intentional RC1 handoff changes.
- [ ] `erp_data_expansion_result.md` remains untracked, unmodified, and unstaged.
- [ ] No generated data, frontend build output, local secrets, packaged artifacts, or large binary artifacts are staged.
- [ ] No Docker, Docker Compose, uv, Kubernetes, AKS, Helm, or container deployment artifacts are introduced.
- [ ] No git tag is created until explicit release approval.
- [ ] Final handoff commit message is `docs(erp): add rc1 closure handoff package`.

Recommended future tag commands after approval:

```powershell
git tag erp-rc1 <approved-commit>
git push origin erp-rc1
```

## Validation Commands

Run from repository root:

```powershell
.\.venv\Scripts\python.exe scripts\preflight_check.py
.\.venv\Scripts\python.exe -m pytest
npm --prefix app/frontend run build
git diff --check
git diff --cached --check
```

Ruff is required only if Python files are changed:

```powershell
.\.venv\Scripts\python.exe -m ruff check <changed-python-files>
```

## Local Run Commands

Install dependencies after creating the local virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm --prefix app/frontend ci
```

Build frontend assets:

```powershell
npm --prefix app/frontend run build
```

Run backend/API with built SPA serving:

```powershell
$env:SIMULATOR_SERVE_FRONTEND="true"
$env:SIMULATOR_FRONTEND_DIST="app/frontend/dist"
.\.venv\Scripts\python.exe scripts\start_app_service.py
```

Development alternative:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.backend.main:app --reload
npm --prefix app/frontend run dev
```

## Smoke-Test Routes

- [ ] `/erp-dashboard`
- [ ] `/finance/general-ledger`
- [ ] `/finance/accounts-payable`
- [ ] `/finance/accounts-receivable`
- [ ] `/procurement`
- [ ] `/inventory`
- [ ] `/finance/fixed-assets`
- [ ] `/finance/cash-management`
- [ ] `/planning/budget-management`
- [ ] `/planning/forecast-management`
- [ ] `/reporting`
- [ ] `/administration`
- [ ] `/administration/audit-log`
- [ ] `/finance/subledger-posting`
- [ ] `/dashboard`
- [ ] `/health`

## API Smoke Endpoints

- [ ] `/api/health`
- [ ] `/api/erp/reports/trial-balance`
- [ ] `/api/erp/reports/gl-detail`
- [ ] `/api/erp/reports/journal-register`
- [ ] `/api/erp/reports/income-statement`
- [ ] `/api/erp/reports/balance-sheet`
- [ ] `/api/erp/reports/cash-flow-statement`
- [ ] `/api/erp/reports/ap-aging`
- [ ] `/api/erp/reports/vendor-balances`
- [ ] `/api/erp/reports/ar-aging`
- [ ] `/api/erp/reports/customer-balances`
- [ ] `/api/erp/reports/inventory-valuation`
- [ ] `/api/erp/reports/fixed-asset-register`
- [ ] `/api/erp/reports/depreciation-forecast`
- [ ] `/api/erp/reports/fixed-asset-disposals`
- [ ] `/api/erp/reports/cash-position`
- [ ] `/api/erp/reports/bank-reconciliation-status`
- [ ] `/api/erp/reports/budget-vs-actual`
- [ ] `/api/erp/reports/forecast-vs-budget-actual`
- [ ] `/api/erp/financial-close/dashboard`
- [ ] `/api/erp/admin/config`
- [ ] `/api/erp/admin/audit-log`
- [ ] `/api/erp/analytics/data-quality`
- [ ] `/api/erp/analytics/module-coverage`
- [ ] `/api/erp/admin/accounting-configuration/diagnostics`
- [ ] `/api/erp/admin/accounting-configuration/remediation-runs`
- [ ] `/api/erp/admin/config-resolvers/currencies`
- [ ] `/api/erp/admin/config-resolvers/payment-terms/due-date?payment_terms=NET30&document_date=2026-01-15`
- [ ] `/api/erp/admin/config-resolvers/tax-calculation?tax_code=STD&taxable_amount=100.00`
- [ ] `/api/erp/admin/config-resolvers/reason-code-source?module=Inventory&workflow=Inventory%20Transactions&reason_code=ADJ`
- [ ] `/api/erp/gl/subledger-posting/eligible-documents`
- [ ] `/api/erp/gl/subledger-posting/runs`

## Manual Browser QA Reference

Manual browser DOM acceptance is not complete until `docs/erp/ERP_MANUAL_BROWSER_QA_CHECKLIST.md` is executed and signed off.

Required manual QA evidence:

- [ ] Route opens in a real browser.
- [ ] Sidebar/navigation click works.
- [ ] Tables/cards/empty states render cleanly.
- [ ] Create/edit/action modals open where applicable.
- [ ] Preview state renders where applicable.
- [ ] Validation errors display cleanly where applicable.
- [ ] No raw JSON is visible to normal users.
- [ ] No obvious overflow or layout break is visible.
- [ ] Browser console has no release-blocking runtime errors.

## Release Approval Checklist

- [ ] RC1 closure report reviewed.
- [ ] RC1 release notes reviewed.
- [ ] Regression matrix reviewed.
- [ ] RC defect log confirms no open P0/P1/P2 defects.
- [ ] Deployment readiness reviewed.
- [ ] Rollback plan reviewed.
- [ ] Manual browser QA pending status accepted for internal handoff, or manual QA completed and linked.
- [ ] Handoff commit identified.
- [ ] Tag creation explicitly approved before running tag commands.

## Local Workspace Note

`erp_data_expansion_result.md` is a pre-existing untracked local file. It is intentionally untouched and should not be staged as part of RC1 closure.
