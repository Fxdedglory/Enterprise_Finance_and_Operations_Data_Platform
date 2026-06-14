# ERP Forecast Management

ERP-12-02 adds the Planning & Analytics Forecast Management foundation.

Implemented scope:

- Forecast Versions persisted to `data/erp/forecast_versions.csv`.
- Forecast Lines persisted to `data/erp/forecast_lines.csv`.
- Forecast Assumptions persisted to `data/erp/forecast_assumptions.csv`.
- Modal-first preview and confirmed commit APIs for forecast version, line, and assumption workflows.
- Lifecycle actions for forecast versions: submit, approve, reject, activate, lock, and archive.
- Forecast line validation against Draft forecast versions, fiscal periods, Active posting Chart of Accounts records, matching currency, duplicate account/period/department/project combinations, and driver value/rate calculations.
- Forecast assumptions for governed driver values used by forecast lines.
- Read-only `GET /api/erp/reports/forecast-vs-budget-actual` report over selected or active forecast versions, selected/baseline/active budgets, and Posted General Ledger actuals.
- RBAC permissions for forecast commit, approval, post/lock, reject/archive/void, and report read behavior.
- Analytics readiness coverage for Forecast Versions, Forecast Lines, Forecast Assumptions, and Forecast vs Budget/Actual.

Supported operational scenarios are Base Forecast and Latest Estimate. Optimistic, Pessimistic, and What-If are documented future scenarios for later planning workflows.

Out of scope:

- Workforce planning integration.
- External forecasting engines.
- ML forecasting.
- External BI, warehouse, or analytics export integration.
- New analytics warehouse integration.
