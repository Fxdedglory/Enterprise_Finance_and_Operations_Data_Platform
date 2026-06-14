# ERP Configuration Integration

Date: 2026-06-14

ERP-15-01 adds Enterprise Configuration Integration Phase 1. It connects the ERP-10 Administration configuration catalogs to selected operational workflows through shared read-only resolver helpers, while preserving existing manual overrides and existing workflow audit behavior.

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
| `GET /api/erp/admin/config-resolvers/tax-codes` | Return Active tax codes | No |
| `GET /api/erp/admin/config-resolvers/reason-codes` | Return Active reason codes with optional module/workflow/type filters | No |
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

Currency validation is used in selected AP, AR, Procurement, Cash, Budget, Forecast, Vendor, and Customer paths. Payment terms validation is used in Vendor, Customer, AP Invoice, AR Invoice, and Purchase Order paths. Reason-code validation is used where existing workflows already carry reason fields for voids, rejections, adjustments, bank reconciliation exceptions, cycle count variances, fixed asset transfers, and fixed asset disposals.

Approval-rule metadata is surfaced in previews for Purchase Requisitions, Purchase Orders, AP Invoices, AP Payment Runs, AR Invoices, Budget Versions, and Forecast Versions. The metadata is informational and does not replace the existing approval lifecycle.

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
