# ERP Subledger to GL Posting

ERP-13-01 added the General Ledger Subledger Posting Workbench. ERP-13-02 extends it to Inventory Transactions and Fixed Asset Disposals. ERP-14-01 adds Accounting Configuration diagnostics so posting setup gaps can be found before run creation and referenced by posting exceptions. ERP-14-02 adds guided remediation links so mapped exceptions can show whether a posting-rule setup template exists.

Implemented scope:

- Eligible source document discovery for Posted AP Invoices, Paid AP Payment Runs, Posted AR Invoices, Posted Cash Receipts, Posted Cash Ledger Entries, Posted Fixed Asset Depreciation Schedules, Posted Inventory Transactions, and Posted Fixed Asset Disposals.
- Posting run preview and confirmed commit persistence under `data/erp/subledger_posting_runs.csv` and `data/erp/subledger_posting_run_lines.csv`.
- Posting exception persistence under `data/erp/subledger_posting_exceptions.csv`.
- Source-to-journal lineage under `data/erp/subledger_gl_links.csv`.
- One balanced Posted GL journal per ready source document; same-account Inventory Transfers are marked Skipped/No GL Impact and linked without creating artificial journals.
- Duplicate posting prevention through `subledger_gl_links.csv`.
- Financial Close readiness helpers for unlinked eligible source documents and hard posting exceptions.
- Analytics readiness coverage for General Ledger Subledger Posting.
- Setup readiness coverage from Accounting Configuration diagnostics.
- Diagnostic check code references on eligible documents and persisted posting exceptions where setup failures can be mapped.
- Remediation template availability on eligible document and exception rows where a diagnostic check code maps to a posting-rule template.

Supported source document accounting:

- AP Invoice: debit invoice line `gl_account_code`; credit AP liability from the Active posting rule for Accounts Payable / AP Invoice.
- AP Payment Run: debit AP liability and credit cash from the Active posting rule for Accounts Payable / AP Payment Run.
- AR Invoice: debit AR control from the Active posting rule for Accounts Receivable / AR Invoice; credit invoice line `revenue_account_code`.
- Cash Receipt: debit cash and credit AR control from the Active posting rule for Accounts Receivable / Cash Receipt. Unapplied cash is surfaced as a warning in this sprint.
- Cash Ledger Entry: use source `debit_account_code` and `credit_account_code`.
- Fixed Asset Depreciation Schedule: debit depreciation expense and credit accumulated depreciation from the asset, falling back to the Fixed Assets / Depreciation Schedule posting rule.
- Inventory Transaction Receipt: debit item inventory asset and credit the Inventory / Inventory Receipt posting rule or item purchase/clearing account.
- Inventory Transaction Issue: debit Inventory / Inventory Issue posting rule or item COGS account and credit item inventory asset.
- Inventory Transaction Adjustment: Increase debits item inventory asset and credits the adjustment gain/clearing rule; Decrease debits adjustment loss/COGS and credits item inventory asset.
- Inventory Transaction Transfer: currently same-account warehouse transfers have No GL Impact. The workbench writes a Subledger GL Link with Skipped status so the source is not selected again.
- Fixed Asset Disposal: debit accumulated depreciation, debit cash/receivable proceeds, credit asset cost, credit disposal costs where supplied, and debit loss or credit gain using the disposal gain/loss account.

Controls:

- Preview endpoints do not mutate source, posting, link, journal, or audit files.
- Commit endpoints require `X-Confirm-Generation: true`.
- Run creation uses the existing `gl.workflow.commit` permission, posting uses `gl.post`, and cancellation uses `gl.void.reverse`.
- Every create, post, and cancel commit appends a General Ledger / Subledger Posting event to `metadata/workflow_operations.json`.
- `subledger_gl_links.csv` is the duplicate-posting control and is excluded from eligible document discovery by default.
- Source workflows do not auto-post. Inventory and Fixed Asset pages now link users to the Subledger Posting Workbench after source posting.
- Accounting Configuration diagnostics do not mutate source documents; they only read setup and persist diagnostic evidence when explicitly committed.
- Accounting Configuration remediation does not run during Subledger Posting; users must generate and apply remediation plans from ERP Administration.

Explicitly not implemented:

- Immediate auto-posting inside source workflows.
- Warehouse-specific inventory clearing, lot/batch/serial costing, FIFO/Average Cost operational costing, and source workflow auto-posting.
- Disposal reversal, impairment accounting, and posted depreciation reversal.
- Payment file generation, bank feeds, warehouse integration, or external integrations.
