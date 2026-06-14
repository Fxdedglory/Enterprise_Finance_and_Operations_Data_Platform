# ERP RBAC Matrix

Date: 2026-06-14

ERP-10-02 adds shared role-based access control for mutating ERP commit/action routes while preserving local development behavior.

## Local Context Headers

ERP API requests may provide:

```text
X-ERP-User
X-ERP-Role
```

When either header is missing, the backend defaults to `system.local` and `System Admin`. This keeps existing local scripts and tests working while allowing role-specific checks in the UI and new tests.

## Baseline Roles

| Role | Baseline access |
| --- | --- |
| System Admin | Full access to all ERP permissions |
| ERP Admin | ERP Administration configuration commits, Accounting Configuration diagnostic runs, Accounting Configuration remediation generate/apply/skip/cancel, Cash Management configuration/reconciliation commits, Budget Management and Forecast Management commits/actions, module/report reads, previews, and audit-log read |
| Controller | General Ledger workflow commits, Subledger Posting run creation/posting/canceling, Accounting Configuration diagnostic runs and remediation plan generation, Cash Management create/approve/post/void/reopen actions, Budget Management and Forecast Management create/approve/activate/lock/archive actions, financial close, reports, and audit-log read |
| Accountant | General Ledger, Subledger Posting draft run creation, Cash Management, Budget Management, and Forecast Management draft workflow commits, Accounting Configuration read/resolve access through read-only routes, previews, module reads, and reports; no Subledger Posting post, admin configuration, diagnostic evidence commit, or planning approvals |
| AP Specialist | Accounts Payable vendor, invoice, payment run, AP actions, Cash Management read, module reads, and reports |
| AR Specialist | Accounts Receivable customer, invoice, cash receipt, AR actions, Cash Management read, module reads, and reports |
| Procurement Manager | Requisition, purchase order, receiving, approval/action, module read, and report scope |
| Inventory Manager | Inventory item, warehouse, transaction, cycle count, approval/post/void, module read, and report scope |
| Fixed Asset Manager | Fixed asset register, depreciation, transfer, disposal, approval/post/void, module read, and report scope |
| Auditor | Read-only module/report/audit-log access; mutating commits are denied |

The persisted baseline matrix is `data/erp/rbac_matrix.json`; the executable policy lives in `app/backend/erp_rbac.py`.

## Enforced Routes

ERP-10-02 enforces RBAC at the FastAPI edge before commit/action handlers run.

Minimum enforced surfaces:

- ERP Administration configuration commit/status commit endpoints require `admin.configuration`.
- ERP-15 Enterprise Configuration Resolver GET endpoints are read-only and do not introduce new mutating permissions; existing role read access is used for resolver visibility.
- Accounting Configuration diagnostics evidence commits require `accounting.configuration.run`; posting-rule mapping create/update/status commits remain ERP Administration configuration commits and require `admin.configuration`.
- Accounting Configuration remediation plan generation commits require `accounting.remediation.generate`; apply, skip, and cancel commits require `accounting.remediation.apply`.
- GL journal submit/update/create commits require `gl.workflow.commit`; approve requires `gl.approve`; post requires `gl.post`; void/reject requires `gl.void.reverse`.
- Subledger Posting run create commits require `gl.workflow.commit`; posting a run requires `gl.post`; canceling a non-posted run requires `gl.void.reverse`; read endpoints remain available to roles with existing module/report read access.
- AP invoice, vendor, and payment run commits/actions require AP-scoped commit/approve/post/void permissions.
- AR invoice, customer, and cash receipt commits/actions require AR-scoped commit/approve/post/void permissions.
- Cash Management bank account, cash ledger draft, bank statement, reconciliation create/update/submit/match commits require `cash.workflow.commit`; reconciliation approval requires `cash.approve`; cash ledger and reconciliation posting require `cash.post`; cash ledger voiding plus reconciliation reject/reopen/void require `cash.void.reverse`.
- Budget version and budget line create/update/submit commits require `budget.workflow.commit`; budget approval/rejection requires `budget.approve`; budget activation/locking requires `budget.post`; budget version archive and budget line void require `budget.void.reverse`.
- Forecast version, forecast line, and forecast assumption create/update/submit commits require `forecast.workflow.commit`; forecast approval/rejection requires `forecast.approve`; forecast activation/locking requires `forecast.post`; forecast version archive and forecast line void require `forecast.void.reverse`.
- Procurement requisition, PO, conversion, and receiving commits/actions require Procurement-scoped commit/approve/void permissions.
- Inventory item, warehouse, transaction, and cycle count commits/actions require Inventory-scoped commit/approve/post/void permissions.
- Fixed Asset asset, depreciation, transfer, and disposal commits/actions require Fixed Asset-scoped commit/approve/post/void permissions.
- Financial close readiness, Soft Close, and Final Close commits require `financial_close.commit`.
- Audit Log read requires `audit_log.read`.

Preview endpoints remain non-mutating and are not blocked by the middleware in ERP-10-02. The frontend disables ERP Administration commit controls for restricted roles, but backend RBAC is the source of enforcement.

## Denial Shape

Unauthorized ERP requests return HTTP 403:

```json
{
  "detail": {
    "status": "forbidden",
    "authorization_result": "denied",
    "role": "Auditor",
    "user": "auditor@example.com",
    "permission": "admin.configuration",
    "path": "/api/erp/admin/payment-terms/commit",
    "message": "ERP role Auditor is not authorized for admin.configuration."
  }
}
```

## Audit Metadata

Future audit events created through guarded commit routes include:

```text
role
permission_checked
authorization_result
```

Older audit records remain valid and are normalized by the Audit Log reader as `not_recorded`.
