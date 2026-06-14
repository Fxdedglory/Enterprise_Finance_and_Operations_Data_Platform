# ERP Subledger to GL Posting

ERP-13-01 adds the General Ledger Subledger Posting Workbench.

Implemented scope:

- Eligible source document discovery for Posted AP Invoices, Paid AP Payment Runs, Posted AR Invoices, Posted Cash Receipts, Posted Cash Ledger Entries, and Posted Fixed Asset Depreciation Schedules.
- Posting run preview and confirmed commit persistence under `data/erp/subledger_posting_runs.csv` and `data/erp/subledger_posting_run_lines.csv`.
- Posting exception persistence under `data/erp/subledger_posting_exceptions.csv`.
- Source-to-journal lineage under `data/erp/subledger_gl_links.csv`.
- One balanced Posted GL journal per ready source document.
- Duplicate posting prevention through `subledger_gl_links.csv`.
- Financial Close readiness helpers for unlinked eligible source documents and hard posting exceptions.
- Analytics readiness coverage for General Ledger Subledger Posting.

Supported source document accounting:

- AP Invoice: debit invoice line `gl_account_code`; credit AP liability from the Active posting rule for Accounts Payable / AP Invoice.
- AP Payment Run: debit AP liability and credit cash from the Active posting rule for Accounts Payable / AP Payment Run.
- AR Invoice: debit AR control from the Active posting rule for Accounts Receivable / AR Invoice; credit invoice line `revenue_account_code`.
- Cash Receipt: debit cash and credit AR control from the Active posting rule for Accounts Receivable / Cash Receipt. Unapplied cash is surfaced as a warning in this sprint.
- Cash Ledger Entry: use source `debit_account_code` and `credit_account_code`.
- Fixed Asset Depreciation Schedule: debit depreciation expense and credit accumulated depreciation from the asset, falling back to the Fixed Assets / Depreciation Schedule posting rule.

Controls:

- Preview endpoints do not mutate source, posting, link, journal, or audit files.
- Commit endpoints require `X-Confirm-Generation: true`.
- Run creation uses the existing `gl.workflow.commit` permission, posting uses `gl.post`, and cancellation uses `gl.void.reverse`.
- Every create, post, and cancel commit appends a General Ledger / Subledger Posting event to `metadata/workflow_operations.json`.
- `subledger_gl_links.csv` is the duplicate-posting control and is excluded from eligible document discovery by default.

Explicitly not implemented:

- Immediate auto-posting inside source workflows.
- Inventory transaction posting.
- Fixed Asset disposal posting.
- Payment file generation, bank feeds, warehouse integration, or external integrations.
