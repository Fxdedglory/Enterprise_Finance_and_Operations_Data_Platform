# ERP Budget Management

ERP-12-01 adds the Planning & Analytics Budget Management foundation.

Implemented scope:

- Budget Version workflow with create, update draft, submit, approve, reject, activate, lock, and archive preview/commit endpoints.
- Budget Line workflow with create, update draft, and void preview/commit endpoints.
- `GET /api/erp/reports/budget-vs-actual` read-only report over active or selected budget versions and Posted General Ledger actuals.
- CSV persistence under `data/erp/budget_versions.csv` and `data/erp/budget_lines.csv`.
- RBAC gates for `budget.workflow.commit`, `budget.approve`, `budget.post`, and `budget.void.reverse`.
- Analytics readiness coverage for Budget Versions, Budget Lines, and Budget vs Actual.
- Budget Management page with version table, line table, modal previews, status actions, Budget vs Actual filters, totals, and variance rows.

Validation:

- Budget version codes are required and unique.
- Fiscal years must have fiscal periods before budgeting.
- Operational scenarios are Original Budget and Revised Budget; Forecast and What-If remain future planning scenarios.
- Only one Active budget version is allowed per fiscal year, scenario, and currency.
- Budget lines require a Draft version, a fiscal period in the same fiscal year, an Active posting GL account, numeric budget amount, matching currency, and a unique version/account/period/department/project combination.
- Budget vs Actual reads Posted journal entries only and excludes Draft, Pending Approval, Approved, Rejected, and Voided journals.
- Report GET calls do not create CSV files or append workflow operation events.

Explicitly not implemented:

- Forecast Management, implemented separately in ERP-12-02 and documented in `ERP_FORECAST_MANAGEMENT.md`.
- Rolling forecasts.
- Workforce planning integration.
- External BI or analytics warehouse integration.
