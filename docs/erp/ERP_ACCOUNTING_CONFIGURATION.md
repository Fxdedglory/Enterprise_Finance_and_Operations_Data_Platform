# ERP Accounting Configuration

Date: 2026-06-14

ERP-14-01 adds Accounting Configuration Integration and Diagnostics for Subledger Posting readiness. The feature validates setup across GL, AP, AR, Cash Management, Inventory, and Fixed Assets without changing source workflow posting behavior.

## Implemented Scope

- `app/backend/erp_accounting_configuration.py` provides diagnostics, coverage, posting-rule resolver, preview, commit, audit append, and Financial Close readiness helper behavior.
- `data/erp/posting_rules.csv` remains the ERP Administration posting-rule catalog and now supports optional source document, accounting event, additional account-role, priority, effective-date, and retired-date columns.
- `data/erp/accounting_configuration_diagnostics.csv` persists committed diagnostic evidence.
- `data/erp/subledger_posting_exceptions.csv` now carries `diagnostic_check_code` where setup exceptions can be mapped to an accounting diagnostic.
- ERP Administration includes an Accounting Configuration Diagnostics section with coverage, resolver, preview, commit, filters, status badges, remediation, and links to Posting Rules and Subledger Posting.
- Subledger Posting Workbench shows setup readiness and diagnostic check code references.
- Financial Close readiness includes Accounting Configuration hard blockers and warning summaries.
- Analytics readiness includes Administration / Accounting Configuration Diagnostics taxonomy coverage.

## Data Files

`data/erp/accounting_configuration_diagnostics.csv` fields:

```text
accounting_diagnostic_id
diagnostic_run_number
module
domain
workflow
source_document_type
accounting_event
severity
status
check_code
check_name
required_account_role
configured_account_code
configured_account_name
account_valid
issue_summary
recommended_remediation
evidence_reference
created_at
created_by
source_workflow
source_operation_id
```

Diagnostic severities:

```text
Pass
Warning
Hard Blocker
```

Diagnostic statuses:

```text
Ready
Needs Configuration
Invalid Configuration
Not Applicable
```

## API Surface

| Method | Route | Purpose | Mutation |
| --- | --- | --- | --- |
| GET | `/api/erp/admin/accounting-configuration/diagnostics` | Return live setup diagnostics with module, workflow, source document, severity, and status filters | No |
| GET | `/api/erp/admin/accounting-configuration/coverage` | Return module-level readiness coverage from the diagnostic checks | No |
| GET | `/api/erp/admin/accounting-configuration/posting-rule-resolver` | Resolve the active posting rule and account mappings for a module/workflow/source/event request | No |
| POST | `/api/erp/admin/accounting-configuration/diagnostics/preview` | Preview a diagnostic evidence run and hash without persisting evidence | No |
| POST | `/api/erp/admin/accounting-configuration/diagnostics/commit` | Persist diagnostic evidence and append an audit event | Yes, requires `X-Confirm-Generation: true` |

Posting rule mapping updates remain covered by the existing ERP Administration `posting-rules` preview and commit endpoints. Those commits still require `X-Confirm-Generation: true` and the `admin.configuration` permission.

## Diagnostic Coverage

Required hard-blocker checks cover the posting setup needed for:

- AP Invoice liability and AP Payment Run cash/liability offset.
- AR Invoice receivable and Cash Receipt cash/control posting.
- Inventory receipts, issues, and adjustment gain/loss mappings.
- Fixed Asset depreciation expense and accumulated depreciation mappings.
- Bank account GL mappings, item inventory/expense/clearing accounts, and fixed asset account mappings.

Warning checks cover optional or future setup such as AP discount/variance, unapplied cash, cash ledger defaults, cash transfers, disposal gain/loss/proceeds defaults, and GL suspense/current earnings placeholders.

Every configured posting account is validated against Chart of Accounts. Missing, Retired, Blocked, inactive, or non-posting accounts become diagnostic findings.

## Integrations

- Subledger Posting exceptions reference `diagnostic_check_code` and include remediation text where a missing or invalid setup can be mapped to Accounting Configuration.
- Eligible document previews expose setup readiness summary codes without mutating source documents.
- Financial Close readiness surfaces Accounting Configuration hard blockers as close blockers and optional gaps as warnings.
- Analytics readiness treats `accounting_configuration_diagnostic` as an Administration workflow record type.
- RBAC allows System Admin and ERP Admin full access, allows Controller to run diagnostics, and keeps posting-rule mapping commits restricted to `admin.configuration`.

## Audit Behavior

Diagnostic commits append an event to `metadata/workflow_operations.json` with:

```text
module: ERP
domain: Administration
workflow: Accounting Configuration Diagnostics
record_type: accounting_configuration_diagnostic
```

The result summary includes diagnostic run number, pass count, warning count, hard blocker count, modules checked, workflows checked, invalid account count, and missing rule count.

## Out of Scope

- Immediate auto-posting inside source workflows.
- External bank, payment, warehouse, or accounting integrations.
- New analytics warehouse or BI integration.
- New source workflow rewrites.
