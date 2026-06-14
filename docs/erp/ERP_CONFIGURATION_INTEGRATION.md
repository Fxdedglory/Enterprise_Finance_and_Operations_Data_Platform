# ERP Configuration Integration

Date: 2026-06-14

ERP-15-01 added Enterprise Configuration Integration Phase 1. ERP-15-02 extends the same resolver into a broader low-risk workflow consumption layer for numbering, payment terms metadata, tax preview support, reason-code standardization, approval-rule metadata, and module setting evidence while preserving existing manual overrides and workflow audit behavior.

## Scope

Implemented:

- `app/backend/erp_config_resolver.py` provides shared resolver helpers for active currencies, payment terms, tax codes, reason codes, numbering sequences, approval rules, posting rules, and module settings.
- Read-only resolver GET endpoints live under `/api/erp/admin/config-resolvers/*`.
- Resolver reads do not mutate CSV/JSON data and do not append `metadata/workflow_operations.json` events.
- Blank document numbers can resolve Active numbering sequences during preview without incrementing them.
- Confirmed commits consume numbering sequences only after the parent record has been successfully created.
- Parent workflow audit `result_summary` metadata records practical numbering-sequence consumption details.
- Selected workflow previews expose `approval_rule_applied` metadata without bypassing existing submit/approve flows.
- Active currency, payment terms, and reason-code validation is used where practical. When no matching Active configuration exists, existing permissive manual behavior is preserved.
- Subledger Posting eligible-document visibility now includes resolver-backed posting-rule lookup metadata.
- ERP Administration includes an Enterprise Configuration Resolver panel in Accounting Configuration Diagnostics.
- Analytics taxonomy includes Administration / Configuration Resolvers with document numbering and approval-rule metadata semantics.
- ERP-15-02 extends resolver helper behavior for empty-config fallbacks, active tax code validation, tax amount previews, payment-terms due-date suggestions, reason-code source metadata, module-setting default/configured source metadata, and approval-rule summary fields.
- Safe numbering consumption now covers additional master-data and workflow documents where practical: Vendors, Customers, Purchase Requisitions, Receipts, Bank Statements, Bank Reconciliations, Fixed Assets, Depreciation Schedules, Fixed Asset Transfers, Fixed Asset Disposals, Accounting Diagnostics Runs, and Remediation Runs.
- AP Invoices, AR Invoices, and Purchase Orders can carry optional `tax_code` values; previews validate Active tax code configuration when present, calculate a tax preview from configured rates where safe, and leave user-supplied `tax_amount` intact.
- Vendor, Customer, Purchase Order, AP Invoice, and AR Invoice previews include payment terms metadata and due-date suggestions where the source document date is available.
- Inventory adjustments, selected cash/bank exception flows, and fixed asset lifecycle previews include reason-code source metadata where reason fields already exist.
- Selected previews and audit summaries include practical configuration evidence such as `numbering_sequence_code`, `generated_document_number`, `currency_validation_source`, `payment_terms_source`, `tax_code_applied`, `reason_code_source`, `approval_rule_applied`, and `module_settings_applied`.

Out of scope:

- External integrations.
- New analytics warehouse integration.
- Full rewrite of existing AP, AR, Procurement, Inventory, Fixed Asset, Cash, Budget, Forecast, or GL workflows.
- Removal of valid manual document numbers, manual payment terms, or manual reason behavior where no Active configuration has been set up.
- New RBAC permissions; resolver endpoints are read-only and use the existing ERP Administration/report-read surfaces already present in the local-header RBAC model.

## Resolver APIs

| Route | Purpose | Mutation |
| --- | --- | --- |
| `GET /api/erp/admin/config-resolvers/currencies` | Return Active currency configurations | No |
| `GET /api/erp/admin/config-resolvers/payment-terms` | Return Active payment terms | No |
| `GET /api/erp/admin/config-resolvers/payment-terms/due-date` | Return payment-term metadata and suggested due date without overriding supplied dates | No |
| `GET /api/erp/admin/config-resolvers/tax-codes` | Return Active tax codes | No |
| `GET /api/erp/admin/config-resolvers/tax-calculation` | Preview configured tax-rate calculation without overriding supplied tax amounts | No |
| `GET /api/erp/admin/config-resolvers/reason-codes` | Return Active reason codes with optional module/workflow/type filters | No |
| `GET /api/erp/admin/config-resolvers/reason-code-source` | Resolve whether a reason code comes from Active configuration, inactive configuration, or manual fallback | No |
| `GET /api/erp/admin/config-resolvers/numbering-sequences` | Return Active numbering sequences or a selected Active sequence | No |
| `GET /api/erp/admin/config-resolvers/next-number` | Preview the next document number without incrementing the sequence | No |
| `GET /api/erp/admin/config-resolvers/approval-rule` | Resolve the Active threshold rule for module, workflow, amount, and currency | No |
| `GET /api/erp/admin/config-resolvers/posting-rule` | Resolve the Active posting rule for module, workflow, source document type, and accounting event | No |
| `GET /api/erp/admin/config-resolvers/module-setting` | Resolve an Active module setting by module and setting key | No |

## Workflow Consumption

Numbering integration is implemented for:

- GL Journal Entries.
- AP Invoices.
- AR Invoices.
- Purchase Orders.
- Cash Ledger Entries.
- Budget Versions.
- Forecast Versions.
- Subledger Posting Runs.
- Vendors.
- Customers.
- Purchase Requisitions.
- Receipts.
- Bank Statements.
- Bank Reconciliations.
- Fixed Assets.
- Depreciation Schedules.
- Fixed Asset Transfers.
- Fixed Asset Disposals.
- Accounting Diagnostics Runs.
- Accounting Remediation Runs.

Currency validation is used in selected AP, AR, Procurement, Cash, Budget, Forecast, Vendor, and Customer paths. Payment terms validation is used in Vendor, Customer, AP Invoice, AR Invoice, and Purchase Order paths. Reason-code validation is used where existing workflows already carry reason fields for voids, rejections, adjustments, bank reconciliation exceptions, cycle count variances, fixed asset transfers, and fixed asset disposals.

Approval-rule metadata is surfaced in previews for Purchase Requisitions, Purchase Orders, AP Invoices, AP Payment Runs, AR Invoices, Budget Versions, Forecast Versions, Fixed Asset Disposals, and Subledger Posting Runs. The metadata is informational and does not replace the existing approval lifecycle.

Module setting metadata is surfaced where low risk for `allow_negative_stock`, `require_credit_hold_override`, `allow_direct_final_close`, `require_payment_reference_for_paid_runs`, `require_bank_statement_approval`, and `require_subledger_posting_before_close`. Missing settings return default source evidence and keep the pre-existing behavior.

Posting-rule resolver visibility is surfaced through the resolver endpoints, Accounting Configuration Diagnostics UI, and Subledger Posting eligible-document metadata. Resolver reads never mutate source documents.

## Audit Behavior

Resolver GET endpoints are non-auditing. Existing mutating workflows continue appending their standard audit events. Where a parent workflow consumes a numbering sequence, the parent audit event includes practical `numbering_sequence_consumed` metadata in its `result_summary`.

Failed commits do not consume numbering sequences because the sequence increment happens only after successful parent record persistence.

## Validation

ERP-15-01 tests cover:

- Empty resolver endpoints returning HTTP 200 without appending audit events.
- Active helper filtering for currencies, payment terms, reason codes, and posting rules.
- Next-number preview without mutating `data/erp/numbering_sequences.csv`.
- Approval-rule and posting-rule endpoint lookup behavior.
- Document create preview and commit behavior for omitted numbers, manual numbers, duplicate numbers, failed commits, and sequence consumption.
- Configured currency and payment-term validation in a representative workflow.

ERP-15-02 tests extend coverage for:

- Empty configuration fallbacks for currency, payment terms, tax codes, reason codes, and module settings.
- Payment-terms due-date suggestions, tax calculation preview, reason-code source lookup, and module-setting configured/default lookup through helpers and read-only endpoints.
- Vendor numbering preview, successful sequence consumption, failed-create non-consumption, manual document numbers, duplicate rejection, and audit `result_summary` configuration metadata.
- Purchase Requisition approval-rule preview metadata and audit summary evidence.
