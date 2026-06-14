# ERP Accounting Configuration

Date: 2026-06-14

ERP-14-01 adds Accounting Configuration Integration and Diagnostics for Subledger Posting readiness. ERP-14-02 adds guided remediation and a Posting Rule Setup Wizard so diagnostic findings can become controlled preview/commit posting-rule setup actions. ERP-15-01 adds Enterprise Configuration Resolver visibility over the same Administration configuration catalogs without changing source workflow posting behavior.

## Implemented Scope

- `app/backend/erp_accounting_configuration.py` provides diagnostics, coverage, posting-rule resolver, preview, commit, audit append, and Financial Close readiness helper behavior.
- `data/erp/posting_rules.csv` remains the ERP Administration posting-rule catalog and now supports optional source document, accounting event, additional account-role, priority, effective-date, and retired-date columns.
- `data/erp/accounting_configuration_diagnostics.csv` persists committed diagnostic evidence.
- `data/erp/subledger_posting_exceptions.csv` now carries `diagnostic_check_code` where setup exceptions can be mapped to an accounting diagnostic.
- ERP Administration includes an Accounting Configuration Diagnostics section with coverage, resolver, preview, commit, filters, status badges, remediation, and links to Posting Rules and Subledger Posting.
- Subledger Posting Workbench shows setup readiness and diagnostic check code references.
- Financial Close readiness includes Accounting Configuration hard blockers and warning summaries.
- Analytics readiness includes Administration / Accounting Configuration Diagnostics taxonomy coverage.
- ERP-14-02 adds `data/erp/accounting_remediation_runs.csv`, `data/erp/accounting_remediation_actions.csv`, and `data/erp/posting_rule_templates.json`.
- ERP Administration includes a Remediation Plan section and Posting Rule Templates section with generate, apply, skip, and cancel controls.
- ERP Administration includes an Enterprise Configuration Resolver panel that reads Active currencies, payment terms, tax codes, reason codes, numbering previews, approval rule lookups, posting rule lookups, and module settings without appending audit events.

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
| GET | `/api/erp/admin/accounting-configuration/remediation-runs` | List remediation runs and readiness deltas | No |
| GET | `/api/erp/admin/accounting-configuration/remediation-actions` | List remediation actions by run, check code, or action status | No |
| GET | `/api/erp/admin/accounting-configuration/posting-rule-templates` | Return posting-rule setup templates | No |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/preview` | Preview a generated remediation plan from current or committed diagnostics | No |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/commit` | Persist a remediation run and proposed actions | Yes, requires `X-Confirm-Generation: true` |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/apply/preview` | Validate selected actions and posting-rule updates | No |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/apply/commit` | Apply safe posting-rule creates/updates, update actions, and append audit | Yes, requires `X-Confirm-Generation: true` |
| POST | `/api/erp/admin/accounting-configuration/remediation-actions/{remediation_action_id}/skip/preview` | Preview skipping a proposed action | No |
| POST | `/api/erp/admin/accounting-configuration/remediation-actions/{remediation_action_id}/skip/commit` | Mark an action Skipped and append audit | Yes, requires `X-Confirm-Generation: true` |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/cancel/preview` | Preview canceling a Draft or Ready run | No |
| POST | `/api/erp/admin/accounting-configuration/remediation-runs/{remediation_run_id}/cancel/commit` | Mark a run Canceled and append audit | Yes, requires `X-Confirm-Generation: true` |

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
- Subledger Posting exceptions and eligible-document rows expose remediation template availability where diagnostic check codes are mapped.
- Eligible document previews expose setup readiness summary codes without mutating source documents.
- Financial Close readiness surfaces Accounting Configuration hard blockers as close blockers and optional gaps as warnings.
- Financial Close readiness surfaces open Accounting Configuration remediation actions as warnings; close blockers clear only after diagnostics pass.
- Analytics readiness treats `accounting_configuration_diagnostic` as an Administration workflow record type.
- Analytics readiness treats `accounting_remediation_run` and `accounting_remediation_action` as Administration workflow record types.
- Analytics readiness treats Enterprise Configuration Resolver metadata as Administration / Configuration Resolvers coverage and tracks document numbering and approval-rule metadata semantics.
- RBAC allows System Admin and ERP Admin full remediation access, allows Controller to generate plans, and keeps remediation apply/skip/cancel plus posting-rule mapping commits restricted to ERP Admin/System Admin.

## Audit Behavior

Diagnostic commits append an event to `metadata/workflow_operations.json` with:

```text
module: ERP
domain: Administration
workflow: Accounting Configuration Diagnostics
record_type: accounting_configuration_diagnostic
```

The result summary includes diagnostic run number, pass count, warning count, hard blocker count, modules checked, workflows checked, invalid account count, and missing rule count.

Remediation commits append events with:

```text
module: ERP
domain: Administration
workflow: Accounting Configuration Remediation
record_type: accounting_remediation_run
```

The remediation result summary includes remediation run number, diagnostic run number, proposed/applied/skipped/failed action counts, before/after blocker and warning counts, and before/after readiness status.

## Out of Scope

- Immediate auto-posting inside source workflows.
- External bank, payment, warehouse, or accounting integrations.
- New analytics warehouse or BI integration.
- New source workflow rewrites.
