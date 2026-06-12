# ERP Gap Analysis

Date: 2026-06-12

## Summary

The repository already has a realistic ERP simulator data backbone, but the roadmap asks for an operational ERP application. The largest gaps are not data volume or source-domain coverage. The largest gaps are workflow control, auditability, role-aware administration, and UI interaction patterns.

## Platform Gaps

| Area | Current State | Target State | Gap |
| --- | --- | --- | --- |
| Product shell | Simulator admin console with operational sections | ERP module map with Finance, Procurement, Inventory, Reporting, Administration | Partial |
| Workflow pattern | Read-heavy sample views plus generation/export actions | Modal form -> validate -> preview -> confirm -> commit -> audit | Missing |
| Confirmation | `confirm=true` request body for selected generator/export actions | `X-Confirm-Generation: true` header for commits | Missing |
| Audit | Generation logs and run history under simulator control files | Append-only workflow events in `metadata/workflow_operations.json` | Missing |
| Persistence | Generated source tables under `data/synthetic` | Operational ERP records under `data/erp` plus metadata audit ledger | Missing |
| RBAC | Monitoring placeholders include role fields, but no enforcement | Role-aware page and workflow-action gates | Missing |
| Administration | Simulator config/status endpoints | ERP config for fiscal periods, approval rules, posting rules, terms, numbering | Missing |
| Reports | Dashboard summary, row counts, samples, monitoring exports | Trial balance, AP aging, AR aging, inventory valuation, asset register, financial statements | Partial |
| Testing | Strong simulator/generator/API tests | Workflow preview, commit header, audit, RBAC, draft exclusion, report reconciliation | Missing |

## Domain Gaps

| Domain | Existing Assets | Target Workflows | Gap |
| --- | --- | --- | --- |
| General Ledger | `chart_of_accounts`, `accounting_periods`, `journal_entries`, `journal_entry_lines`, `transactions`, `transaction_lines`, validation for balanced GL transactions | Chart of accounts maintenance, journal entry lifecycle, fiscal period open/close, trial balance | Source data exists, operational workflows missing |
| Accounts Payable | `vendors`, `vendor_bills`, `vendor_bill_lines`, `purchase_orders`, `purchase_order_lines` | Vendor management, AP invoice entry/approval, payment runs | Source data exists, vendor bill terminology differs from AP invoice target, operational workflows missing |
| Accounts Receivable | `customers`, `invoices`, `invoice_lines`, `payments`, `sales_orders`, `sales_order_lines` | Customer management, customer invoices, cash receipts, AR aging | Source data exists, operational workflows missing |
| Procurement | `purchase_orders`, `purchase_order_lines`, vendor data | Requisitions, PO lifecycle, receiving, invoice matching | Requisitions and receiving workflows missing |
| Inventory | SAP HANA `material_master`, `storage_locations`, `inventory_movements`, `goods_receipts`, `goods_issues`, batch/lot data | Item master, warehouses, inventory transactions, transfers, cycle counts | Rich source data exists, operational item/warehouse/transaction workflows missing |
| Fixed Assets | No fixed asset source tables found | Asset acquisition, depreciation schedules, transfer/disposal | Missing |
| Financial Reporting | Dashboard totals and sample tables | GL detail, journal register, AP/AR aging, balances, valuation, asset register, close dashboard | Mostly missing |
| ERP Administration | Environment config and simulator status | Approval rules, tax codes, payment terms, numbering, posting rules, reason codes, role permissions | Missing |

## UX Gaps

Current frontend strengths:

- Enterprise-style dark sidebar and light workspace.
- Clean table, panel, metric, and status components.
- Existing nav and routing logic for a single-page admin app.
- Icons from `lucide-react`.
- Build pipeline is working.

Current frontend gaps against the roadmap:

- No modal-first create/edit workflows.
- No preview screens.
- No in-app confirmation state beyond browser `window.confirm`.
- No ERP Admin screens.
- No audit log view.
- No role selector or role-aware visibility.
- Current navigation is simulator-domain oriented rather than ERP-module oriented.
- Current primary accent is teal; the roadmap calls for navy/white/blue.

## Backend Gaps

Current backend strengths:

- FastAPI app is cohesive and tested.
- Request models exist for generator/export actions.
- Confirmation-required HTTP 409 pattern already exists.
- Storage abstraction can read from CSV or PostgreSQL.
- Validation and dashboard helpers already aggregate domain state.

Current backend gaps:

- No domain workflow routes under an ERP namespace.
- No preview route convention.
- No commit route convention.
- No `X-Confirm-Generation` header dependency.
- No workflow operation ID generator.
- No preview hash generation or verification.
- No role/permission dependency.
- No append-only metadata workflow audit helper.
- No operational `data/erp` CSV/JSON helpers separate from generated source data.

## Data Model Gaps

The generated source model has strong NetSuite/SAP coverage, but it is shaped for source extraction and downstream analytics. The roadmap requires user-maintained operational ERP records.

Major missing files:

```text
data/erp/chart_of_accounts.csv
data/erp/journal_entries.csv
data/erp/journal_entry_lines.csv
data/erp/fiscal_periods.csv
data/erp/vendors.csv
data/erp/ap_invoices.csv
data/erp/ap_invoice_lines.csv
data/erp/payment_runs.csv
data/erp/customers.csv
data/erp/ar_invoices.csv
data/erp/ar_invoice_lines.csv
data/erp/cash_receipts.csv
data/erp/requisitions.csv
data/erp/purchase_orders.csv
data/erp/purchase_order_lines.csv
data/erp/receipts.csv
data/erp/items.csv
data/erp/warehouses.csv
data/erp/inventory_transactions.csv
data/erp/fixed_assets.csv
data/erp/depreciation_schedules.csv
data/erp/approval_rules.json
data/erp/erp_admin_config.json
metadata/workflow_operations.json
```

## Risks

- Mixing generated source records with user-committed ERP workflow records would make audit and rollback semantics unclear.
- Adding domain workflows before audit/confirmation primitives would create repeated, inconsistent commit logic.
- Reusing body-level `confirm=true` instead of the required header would diverge from the roadmap and the HR platform pattern.
- The original ERP-00 preflight failed because `.dockerignore` remained in the repo. ERP-00-R1 removed the tracked Docker artifacts and updated the guardrail check to catch `Dockerfile.*` variants.
- Fixed assets have no current source model, so that module will need net-new data design.

## Recommended Path

1. Add shared ERP workflow primitives.
2. Add `data/erp` and `metadata/workflow_operations.json`.
3. Add tests for preview, commit confirmation header, audit append, and validation failure shape.
4. Rework navigation into the target ERP module map.
5. Implement Chart of Accounts as the first real domain workflow.
