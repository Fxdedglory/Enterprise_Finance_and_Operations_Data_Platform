# ERP Cash Management

Date: 2026-06-14

ERP-11-01 adds the Cash Management foundation for bank account master data, internal cash ledger entries, and a read-only Cash Position report.

## Scope

Implemented:

- Bank Accounts workflow with create, update, activate, inactivate, and close actions.
- Cash Ledger workflow with create, post, and void actions.
- Cash Position report over bank opening balances plus Posted cash ledger activity.
- CSV persistence under `data/erp/bank_accounts.csv` and `data/erp/cash_ledger_entries.csv`.
- Audit append to `metadata/workflow_operations.json` for every commit.
- `X-Confirm-Generation: true` enforcement on all commit endpoints.
- Chart of Accounts validation for GL cash account mappings and ledger debit/credit account codes.
- Fiscal Period open-period validation for cash ledger posting.
- Helper surfaces for active bank accounts, GL mappings, cash balances, unreconciled activity, cash close readiness, AP payment obligation references, and AR unapplied cash references.
- Cash Management page with bank account table, cash ledger table, Cash Position report, modal preview, validation display, and confirmed commit controls.

Explicitly not implemented:

- Bank reconciliation.
- External bank feeds.
- Payment file generation.
- Check printing.
- Budget vs Actual.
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

Reconciled statuses are persisted for future reconciliation work:

```text
Unreconciled
Reconciled
Reconciliation Pending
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

## UI

The Finance navigation includes Cash Management. The Cash Management page exposes:

- Bank Accounts section.
- Cash Ledger section.
- Cash Position section.
- Modal-first preview and commit controls.
- Validation errors in the standard ERP shape.
- Cross-links from Accounts Payable, Accounts Receivable, Financial Reporting, and the Financial Close Dashboard.
