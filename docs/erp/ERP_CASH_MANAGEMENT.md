# ERP Cash Management

Date: 2026-06-14

ERP-11-01 added the Cash Management foundation for bank account master data, internal cash ledger entries, and a read-only Cash Position report. ERP-11-02 adds Bank Reconciliation over manually entered or imported-style bank statement lines.

## Scope

Implemented:

- Bank Accounts workflow with create, update, activate, inactivate, and close actions.
- Cash Ledger workflow with create, post, and void actions.
- Cash Position report over bank opening balances plus Posted cash ledger activity.
- Bank Statements workflow with create, update draft, submit, and void actions.
- Bank Reconciliation workflow with create, update draft, exact/manual matching, submit, approve, reject, post, reopen, and void controls.
- Bank Reconciliation Status report comparing book cash, latest submitted statement balances, unmatched statement lines, and unreconciled cash ledger activity.
- CSV persistence under `data/erp/bank_accounts.csv` and `data/erp/cash_ledger_entries.csv`.
- CSV persistence under `data/erp/bank_statements.csv`, `data/erp/bank_statement_lines.csv`, `data/erp/bank_reconciliations.csv`, and `data/erp/bank_reconciliation_matches.csv`.
- Audit append to `metadata/workflow_operations.json` for every commit.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Chart of Accounts validation for GL cash account mappings and ledger debit/credit account codes.
- Fiscal Period open-period validation for cash ledger posting.
- Helper surfaces for active bank accounts, GL mappings, cash balances, unreconciled activity, unreconciled statement lines, reconciled cash ledger entries, reconciliation status, reconciliation evidence, cash close readiness, AP payment obligation references, and AR unapplied cash references.
- Cash Management page with bank account table, cash ledger table, Cash Position report, Bank Statements, Bank Reconciliations, Bank Reconciliation Status, modal preview, validation display, and confirmed commit controls.

Explicitly not implemented:

- External bank feeds.
- Payment file generation.
- Check printing.
- Forecasting and external planning integrations.
- New analytics warehouse integration.
- Automated AP/AR-to-cash-ledger posting.

## Statuses

Bank account statuses:

```text
Draft
Active
Inactive
Closed
```

Cash ledger statuses:

```text
Draft
Posted
Voided
```

Cash ledger reconciled statuses:

```text
Unreconciled
Reconciled
Reconciliation Pending
```

Bank statement statuses:

```text
Draft
Submitted
Voided
```

Bank reconciliation statuses:

```text
Draft
Matching
Pending Approval
Approved
Posted
Rejected
Reopened
Voided
```

## Validation

Bank Accounts:

- Bank account code is required and unique.
- Bank account name, type, and currency are required.
- Currency must be a three-letter uppercase code.
- Bank name is required except for Petty Cash accounts.
- Active bank accounts require a GL account code.
- Supplied GL account codes must reference Active posting Chart of Accounts records.
- Opening balance must be numeric; a nonzero opening balance requires an opening balance date.
- Closed bank accounts are immutable.
- Invalid status transitions are rejected.

Cash Ledger:

- Entry number, bank account, transaction date, transaction type, direction, amount, and currency are required.
- Entry number must be unique.
- Bank account must exist.
- Ledger currency must match the bank account currency.
- Amount must be greater than zero.
- Supplied debit and credit accounts must reference Active posting Chart of Accounts records.
- Posting requires Draft status, an Active bank account, posting date, period ID, and an Open fiscal period matching the posting date.
- Voiding requires Posted status and a void reason.
- Draft and Voided entries do not affect Cash Position.

Bank Statements:

- Statement number is required and unique per bank account.
- Bank account must exist and be Active.
- Statement dates are required and end date cannot precede start date.
- Opening and closing balances must be numeric.
- Statement currency and line currency must match the bank account currency.
- At least one statement line is required.
- Line amount must be greater than zero and direction must be Inflow or Outflow.
- Draft statements may be edited; Submitted statements are locked except controlled void.

Bank Reconciliations:

- Reconciliation number is required and unique.
- Bank account must exist and be Active.
- Bank statement must exist, be Submitted, and belong to the selected bank account.
- Matching commits update statement line match status and write match evidence but do not mark cash ledger entries Reconciled.
- Matched cash ledger entries must be Posted and Unreconciled.
- Posting requires Approved status, zero reconciliation difference, and matched statement lines.
- Posting marks matched cash ledger entries Reconciled.
- Reopen returns matched cash ledger entries to Unreconciled and releases statement lines where safe.

## Reporting

`GET /api/erp/reports/cash-position` is read-only. It does not create CSV files, mutate cash files, or append workflow audit events.

Cash Position includes:

- Opening balance.
- Posted inflows.
- Posted outflows.
- Net activity.
- Cash balance.
- Unreconciled activity count.
- AP payment obligation and AR unapplied cash references for future integration planning.

`GET /api/erp/reports/bank-reconciliation-status` is read-only. It does not mutate statement, reconciliation, match, or cash ledger files and does not append workflow audit events.

Bank Reconciliation Status includes:

- Book balance by active bank account.
- Latest Submitted statement balance.
- Reconciliation difference.
- Unreconciled Posted cash ledger count.
- Unmatched submitted statement line count.
- Last reconciliation date and status.

## UI

The Finance navigation includes Cash Management. The Cash Management page exposes:

- Bank Accounts section.
- Cash Ledger section.
- Cash Position section.
- Bank Statements section.
- Bank Reconciliations section.
- Bank Reconciliation Status section.
- Modal-first preview and commit controls.
- Suggested exact match preview and manual match controls.
- Validation errors in the standard ERP shape.
- Cross-links from Accounts Payable, Accounts Receivable, Financial Reporting, Financial Close Dashboard, and Cash Position to Cash Management reconciliation status.
