import {
  Archive,
  Ban,
  CheckCircle2,
  ClipboardCheck,
  Edit3,
  Eye,
  Play,
  Plus,
  Save,
  Unlock,
  X,
} from "lucide-react";

const vendorCurrencies = ["USD", "CAD", "EUR", "GBP", "JPY"];
const cashDirections = ["Inflow", "Outflow"];
const bankAccountTypes = ["Checking", "Savings", "Money Market", "Credit Card", "Petty Cash", "Other"];
const bankAccountStatuses = ["Draft", "Active", "Inactive", "Closed"];
const cashTransactionTypes = ["Receipt", "Disbursement", "Transfer", "Adjustment", "Opening Balance"];
const bankReconciliationMatchTypes = ["Exact", "Manual", "Reference Match", "Amount Match", "Date Amount Match"];
const paymentMethods = ["ACH", "Check", "Wire", "Virtual Card", "Manual"];

function formatNumber(value) {
  return Number(value ?? 0).toLocaleString();
}

function formatMoney(value) {
  return Number(value ?? 0).toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function StatusBadge({ status }) {
  const token = String(status || "unknown")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return <span className={`status-badge ${token}`}>{status}</span>;
}

function ValidationErrors({ errors }) {
  if (!errors.length) return null;
  return (
    <div className="validation-list" role="alert">
      {errors.map((error, index) => (
        <div key={`${error.field}-${error.code}-${index}`}>
          <strong>{String(error.field || "workflow").replaceAll("_", " ")}</strong>
          <span>{error.message}</span>
        </div>
      ))}
    </div>
  );
}

export function BankStatementsTable({ busy, statements, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Statement</th>
            <th>Bank</th>
            <th>Period</th>
            <th>Currency</th>
            <th>Opening</th>
            <th>Closing</th>
            <th>Lines</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {statements.map((statement) => (
            <tr key={statement.bank_statement_id}>
              <td>{statement.statement_number}</td>
              <td>{statement.bank_account_code}</td>
              <td>
                {statement.statement_start_date} to {statement.statement_end_date}
              </td>
              <td>{statement.currency}</td>
              <td>{formatMoney(statement.opening_balance)}</td>
              <td>{formatMoney(statement.closing_balance)}</td>
              <td>{formatNumber(statement.line_count)}</td>
              <td>
                <StatusBadge status={statement.status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || statement.status !== "Draft"}
                    onClick={() => onEdit(statement)}
                    title="Edit draft statement"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={busy || statement.status !== "Draft"}
                    onClick={() => onAction(statement, "submit")}
                    title="Submit statement"
                    type="button"
                  >
                    <Play size={15} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={busy || statement.status === "Voided"}
                    onClick={() => onAction(statement, "void")}
                    title="Void statement"
                    type="button"
                  >
                    <Archive size={15} />
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function bankReconciliationActionsFor(reconciliation) {
  if (["Draft", "Matching", "Reopened"].includes(reconciliation.status)) {
    return [{ action: "submit", label: "Submit reconciliation", icon: Play }];
  }
  if (reconciliation.status === "Pending Approval") {
    return [
      { action: "approve", label: "Approve reconciliation", icon: CheckCircle2 },
      { action: "reject", label: "Reject reconciliation", icon: Ban },
    ];
  }
  if (reconciliation.status === "Approved") {
    return [
      { action: "post", label: "Post reconciliation", icon: Save },
      { action: "void", label: "Void reconciliation", icon: Archive },
    ];
  }
  if (reconciliation.status === "Posted") {
    return [{ action: "reopen", label: "Reopen reconciliation", icon: Unlock }];
  }
  if (reconciliation.status === "Rejected") {
    return [{ action: "void", label: "Void reconciliation", icon: Archive }];
  }
  return [];
}

export function BankReconciliationsTable({ busy, reconciliations, onAction, onEdit, onMatch }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Reconciliation</th>
            <th>Bank</th>
            <th>Statement</th>
            <th>Date</th>
            <th>Book</th>
            <th>Statement</th>
            <th>Difference</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {reconciliations.map((reconciliation) => (
            <tr key={reconciliation.bank_reconciliation_id}>
              <td>{reconciliation.reconciliation_number}</td>
              <td>{reconciliation.bank_account_code}</td>
              <td>{reconciliation.statement_number}</td>
              <td>{reconciliation.reconciliation_date}</td>
              <td>{formatMoney(reconciliation.book_balance)}</td>
              <td>{formatMoney(reconciliation.statement_balance)}</td>
              <td>{formatMoney(reconciliation.reconciliation_difference)}</td>
              <td>
                <StatusBadge status={reconciliation.status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || !["Draft", "Reopened"].includes(reconciliation.status)}
                    onClick={() => onEdit(reconciliation)}
                    title="Edit reconciliation"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={busy || !["Draft", "Matching", "Reopened"].includes(reconciliation.status)}
                    onClick={() => onMatch(reconciliation)}
                    title="Match reconciliation lines"
                    type="button"
                  >
                    <ClipboardCheck size={15} />
                  </button>
                  {bankReconciliationActionsFor(reconciliation).map(({ action, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(reconciliation, action)}
                      title={label}
                      type="button"
                    >
                      <Icon size={15} />
                    </button>
                  ))}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function BankReconciliationStatusTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Bank</th>
            <th>Currency</th>
            <th>Book</th>
            <th>Statement</th>
            <th>Difference</th>
            <th>Ledger items</th>
            <th>Statement lines</th>
            <th>Last rec</th>
            <th>Ready</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.bank_account_id}>
              <td>
                <div className="stacked-cell">
                  <span>{row.bank_account_code}</span>
                  <small>{row.bank_account_name}</small>
                </div>
              </td>
              <td>{row.currency}</td>
              <td>{formatMoney(row.book_balance)}</td>
              <td>{formatMoney(row.statement_balance)}</td>
              <td>{formatMoney(row.reconciliation_difference)}</td>
              <td>{formatNumber(row.unreconciled_ledger_count)}</td>
              <td>{formatNumber(row.unmatched_statement_line_count)}</td>
              <td>{row.last_reconciliation_status || "None"}</td>
              <td>
                <StatusBadge status={row.is_reconciled ? "Reconciled" : "Unreconciled"} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function BankAccountModal({ accounts, busy, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview }) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewAccount = preview?.preview?.bank_account;
  const postingAccounts = accounts.filter((account) => account.status === "Active" && account.is_posting_account);

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Cash Management</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.bankAccount.bank_account_code} from {modal.bankAccount.status} to {modal.targetStatus}
            </strong>
            <p>Bank account status changes are previewed before confirmed commit and workflow audit append.</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Bank account code</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("bank_account_code", event.target.value)}
                value={form.bank_account_code}
              />
            </label>
            <label className="form-field">
              <span>Name</span>
              <input onChange={(event) => onFormChange("bank_account_name", event.target.value)} value={form.bank_account_name} />
            </label>
            <label className="form-field">
              <span>Bank name</span>
              <input onChange={(event) => onFormChange("bank_name", event.target.value)} value={form.bank_name} />
            </label>
            <label className="form-field">
              <span>Type</span>
              <select onChange={(event) => onFormChange("account_type", event.target.value)} value={form.account_type}>
                {bankAccountTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Currency</span>
              <select onChange={(event) => onFormChange("currency", event.target.value)} value={form.currency}>
                {vendorCurrencies.map((currency) => (
                  <option key={currency} value={currency}>
                    {currency}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>GL cash account</span>
              <select onChange={(event) => onFormChange("gl_account_code", event.target.value)} value={form.gl_account_code}>
                <option value="">Select account</option>
                {postingAccounts.map((account) => (
                  <option key={account.account_id} value={account.account_code}>
                    {account.account_code} - {account.account_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Status</span>
              <select disabled={modal.mode === "edit"} onChange={(event) => onFormChange("status", event.target.value)} value={form.status}>
                {bankAccountStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Opening balance</span>
              <input min="0" onChange={(event) => onFormChange("opening_balance", event.target.value)} step="0.01" type="number" value={form.opening_balance} />
            </label>
            <label className="form-field">
              <span>Opening date</span>
              <input onChange={(event) => onFormChange("opening_balance_date", event.target.value)} type="date" value={form.opening_balance_date} />
            </label>
            <label className="form-field">
              <span>Masked account</span>
              <input onChange={(event) => onFormChange("masked_account_number", event.target.value)} value={form.masked_account_number} />
            </label>
            <label className="form-field">
              <span>Routing reference</span>
              <input onChange={(event) => onFormChange("routing_reference", event.target.value)} value={form.routing_reference} />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            <label className="form-field span-2">
              <span>Notes</span>
              <input onChange={(event) => onFormChange("notes", event.target.value)} value={form.notes} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewAccount && (
          <div className="preview-summary">
            <div>
              <span>Account</span>
              <strong>{previewAccount.bank_account_code}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Opening</span>
              <strong>{formatMoney(previewAccount.opening_balance)}</strong>
            </div>
            <div>
              <span>GL account</span>
              <strong>{previewAccount.gl_account_code || "Not mapped"}</strong>
            </div>
          </div>
        )}

        <WorkflowActions busy={busy} canCommit={canCommit} onClose={onClose} onCommit={onCommit} onPreview={onPreview} />
      </section>
    </div>
  );
}

export function CashLedgerEntryModal({
  accounts,
  bankAccounts,
  busy,
  errors,
  fiscalPeriods,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewEntry = preview?.preview?.cash_ledger_entry;
  const activeBanks = bankAccounts.filter((account) => account.status === "Active");
  const postingAccounts = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Cash Ledger</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "action" ? (
          <CashLedgerActionFields form={form} modal={modal} onFormChange={onFormChange} openPeriods={openPeriods} />
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Entry number</span>
              <input onChange={(event) => onFormChange("cash_entry_number", event.target.value)} value={form.cash_entry_number} />
            </label>
            <label className="form-field">
              <span>Bank account</span>
              <select onChange={(event) => onFormChange("bank_account_id", event.target.value)} value={form.bank_account_id}>
                <option value="">Select bank account</option>
                {activeBanks.map((account) => (
                  <option key={account.bank_account_id} value={account.bank_account_id}>
                    {account.bank_account_code} - {account.bank_account_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Transaction date</span>
              <input onChange={(event) => onFormChange("transaction_date", event.target.value)} type="date" value={form.transaction_date} />
            </label>
            <label className="form-field">
              <span>Posting date</span>
              <input onChange={(event) => onFormChange("posting_date", event.target.value)} type="date" value={form.posting_date} />
            </label>
            <label className="form-field">
              <span>Period</span>
              <select onChange={(event) => onFormChange("period_id", event.target.value)} value={form.period_id}>
                <option value="">Optional until post</option>
                {openPeriods.map((period) => (
                  <option key={period.period_id} value={period.period_id}>
                    {period.period_name || period.period_id}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Transaction type</span>
              <select onChange={(event) => onFormChange("transaction_type", event.target.value)} value={form.transaction_type}>
                {cashTransactionTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Direction</span>
              <select onChange={(event) => onFormChange("direction", event.target.value)} value={form.direction}>
                {cashDirections.map((direction) => (
                  <option key={direction} value={direction}>
                    {direction}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Currency</span>
              <select onChange={(event) => onFormChange("currency", event.target.value)} value={form.currency}>
                {vendorCurrencies.map((currency) => (
                  <option key={currency} value={currency}>
                    {currency}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Amount</span>
              <input min="0" onChange={(event) => onFormChange("amount", event.target.value)} step="0.01" type="number" value={form.amount} />
            </label>
            <label className="form-field">
              <span>Debit account</span>
              <select onChange={(event) => onFormChange("debit_account_code", event.target.value)} value={form.debit_account_code}>
                <option value="">Optional</option>
                {postingAccounts.map((account) => (
                  <option key={account.account_id} value={account.account_code}>
                    {account.account_code} - {account.account_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Credit account</span>
              <select onChange={(event) => onFormChange("credit_account_code", event.target.value)} value={form.credit_account_code}>
                <option value="">Optional</option>
                {postingAccounts.map((account) => (
                  <option key={account.account_id} value={account.account_code}>
                    {account.account_code} - {account.account_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Payment method</span>
              <select onChange={(event) => onFormChange("payment_method", event.target.value)} value={form.payment_method}>
                <option value="">None</option>
                {paymentMethods.map((method) => (
                  <option key={method} value={method}>
                    {method}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Payment reference</span>
              <input onChange={(event) => onFormChange("payment_reference", event.target.value)} value={form.payment_reference} />
            </label>
            <label className="form-field">
              <span>Source module</span>
              <input onChange={(event) => onFormChange("source_module", event.target.value)} value={form.source_module} />
            </label>
            <label className="form-field">
              <span>Source document type</span>
              <input onChange={(event) => onFormChange("source_document_type", event.target.value)} value={form.source_document_type} />
            </label>
            <label className="form-field">
              <span>Source document ID</span>
              <input onChange={(event) => onFormChange("source_document_id", event.target.value)} value={form.source_document_id} />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            <label className="form-field span-2">
              <span>Memo</span>
              <input onChange={(event) => onFormChange("memo", event.target.value)} value={form.memo} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewEntry && (
          <div className="preview-summary">
            <div>
              <span>Entry</span>
              <strong>{previewEntry.cash_entry_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Amount</span>
              <strong>{formatMoney(previewEntry.amount)}</strong>
            </div>
            <div>
              <span>Cash effect</span>
              <strong>{formatMoney(preview.preview.cash_effect)}</strong>
            </div>
            <div>
              <span>Bank</span>
              <strong>{previewEntry.bank_account_code}</strong>
            </div>
          </div>
        )}

        <WorkflowActions busy={busy} canCommit={canCommit} onClose={onClose} onCommit={onCommit} onPreview={onPreview} />
      </section>
    </div>
  );
}

export function BankStatementModal({
  bankAccounts,
  busy,
  errors,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onLineAdd,
  onLineChange,
  onLineRemove,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewStatement = preview?.preview?.bank_statement;
  const previewLines = preview?.preview?.bank_statement_lines ?? [];
  const activeBanks = bankAccounts.filter((account) => account.status === "Active");

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Bank Statements</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "action" ? (
          <div className="status-change-summary">
            <span>Requested action</span>
            <strong>
              {modal.statement.statement_number} {modal.action}
            </strong>
            <p>Bank statement actions are previewed before confirmed commit and audit append.</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {modal.action === "void" && (
              <label className="form-field">
                <span>Void reason</span>
                <input onChange={(event) => onFormChange("void_reason", event.target.value)} value={form.void_reason} />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Statement number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("statement_number", event.target.value)}
                  value={form.statement_number}
                />
              </label>
              <label className="form-field">
                <span>Bank account</span>
                <select onChange={(event) => onFormChange("bank_account_id", event.target.value)} value={form.bank_account_id}>
                  <option value="">Select bank account</option>
                  {activeBanks.map((account) => (
                    <option key={account.bank_account_id} value={account.bank_account_id}>
                      {account.bank_account_code} - {account.bank_account_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Start date</span>
                <input onChange={(event) => onFormChange("statement_start_date", event.target.value)} type="date" value={form.statement_start_date} />
              </label>
              <label className="form-field">
                <span>End date</span>
                <input onChange={(event) => onFormChange("statement_end_date", event.target.value)} type="date" value={form.statement_end_date} />
              </label>
              <label className="form-field">
                <span>Opening balance</span>
                <input onChange={(event) => onFormChange("opening_balance", event.target.value)} step="0.01" type="number" value={form.opening_balance} />
              </label>
              <label className="form-field">
                <span>Closing balance</span>
                <input onChange={(event) => onFormChange("closing_balance", event.target.value)} step="0.01" type="number" value={form.closing_balance} />
              </label>
              <label className="form-field">
                <span>Currency</span>
                <select onChange={(event) => onFormChange("currency", event.target.value)} value={form.currency}>
                  {vendorCurrencies.map((currency) => (
                    <option key={currency} value={currency}>
                      {currency}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Source type</span>
                <input onChange={(event) => onFormChange("source_type", event.target.value)} value={form.source_type} />
              </label>
              <label className="form-field">
                <span>Actor</span>
                <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input onChange={(event) => onFormChange("notes", event.target.value)} value={form.notes} />
              </label>
            </div>

            <div className="line-editor">
              <div className="line-editor-heading">
                <strong>Statement lines</strong>
                <button className="control-button compact" onClick={onLineAdd} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              {form.lines.map((line, index) => (
                <div className="line-editor-row" key={`${line.line_number}-${index}`}>
                  <label className="form-field">
                    <span>Line</span>
                    <input onChange={(event) => onLineChange(index, "line_number", event.target.value)} value={line.line_number} />
                  </label>
                  <label className="form-field">
                    <span>Date</span>
                    <input onChange={(event) => onLineChange(index, "transaction_date", event.target.value)} type="date" value={line.transaction_date} />
                  </label>
                  <label className="form-field">
                    <span>Direction</span>
                    <select onChange={(event) => onLineChange(index, "direction", event.target.value)} value={line.direction}>
                      {cashDirections.map((direction) => (
                        <option key={direction} value={direction}>
                          {direction}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="form-field">
                    <span>Amount</span>
                    <input min="0" onChange={(event) => onLineChange(index, "amount", event.target.value)} step="0.01" type="number" value={line.amount} />
                  </label>
                  <label className="form-field">
                    <span>Reference</span>
                    <input onChange={(event) => onLineChange(index, "reference_number", event.target.value)} value={line.reference_number} />
                  </label>
                  <label className="form-field">
                    <span>Description</span>
                    <input onChange={(event) => onLineChange(index, "description", event.target.value)} value={line.description} />
                  </label>
                  <button className="icon-button" disabled={form.lines.length <= 1} onClick={() => onLineRemove(index)} title="Remove line" type="button">
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewStatement && (
          <div className="preview-summary">
            <div>
              <span>Statement</span>
              <strong>{previewStatement.statement_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Lines</span>
              <strong>{formatNumber(previewLines.length)}</strong>
            </div>
            <div>
              <span>Debits</span>
              <strong>{formatMoney(previewStatement.total_debits)}</strong>
            </div>
            <div>
              <span>Credits</span>
              <strong>{formatMoney(previewStatement.total_credits)}</strong>
            </div>
            <div>
              <span>Closing</span>
              <strong>{formatMoney(previewStatement.closing_balance)}</strong>
            </div>
          </div>
        )}

        <WorkflowActions busy={busy} canCommit={canCommit} onClose={onClose} onCommit={onCommit} onPreview={onPreview} />
      </section>
    </div>
  );
}

export function BankReconciliationModal({
  bankAccounts,
  bankStatements,
  busy,
  cashLedgerEntries,
  errors,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onMatchAdd,
  onMatchChange,
  onMatchRemove,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewReconciliation = preview?.preview?.bank_reconciliation;
  const suggestedMatches = preview?.preview?.suggested_matches ?? [];
  const proposedMatches = preview?.preview?.proposed_matches ?? [];
  const activeBanks = bankAccounts.filter((account) => account.status === "Active");
  const submittedStatements = bankStatements.filter((statement) => statement.status === "Submitted");
  const postedUnreconciledEntries = cashLedgerEntries.filter(
    (entry) => entry.status === "Posted" && entry.reconciled_status === "Unreconciled",
  );

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Bank Reconciliation</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "action" ? (
          <ReconciliationActionFields form={form} modal={modal} onFormChange={onFormChange} />
        ) : modal.mode === "match" ? (
          <ReconciliationMatchFields
            form={form}
            modal={modal}
            onFormChange={onFormChange}
            onMatchAdd={onMatchAdd}
            onMatchChange={onMatchChange}
            onMatchRemove={onMatchRemove}
            postedUnreconciledEntries={postedUnreconciledEntries}
          />
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Reconciliation number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("reconciliation_number", event.target.value)}
                value={form.reconciliation_number}
              />
            </label>
            <label className="form-field">
              <span>Bank account</span>
              <select disabled={modal.mode === "edit"} onChange={(event) => onFormChange("bank_account_id", event.target.value)} value={form.bank_account_id}>
                <option value="">Select bank account</option>
                {activeBanks.map((account) => (
                  <option key={account.bank_account_id} value={account.bank_account_id}>
                    {account.bank_account_code} - {account.bank_account_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Submitted statement</span>
              <select disabled={modal.mode === "edit"} onChange={(event) => onFormChange("bank_statement_id", event.target.value)} value={form.bank_statement_id}>
                <option value="">Select statement</option>
                {submittedStatements.map((statement) => (
                  <option key={statement.bank_statement_id} value={statement.bank_statement_id}>
                    {statement.statement_number} - {statement.bank_account_code}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Reconciliation date</span>
              <input onChange={(event) => onFormChange("reconciliation_date", event.target.value)} type="date" value={form.reconciliation_date} />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewReconciliation && (
          <div className="preview-summary">
            <div>
              <span>Reconciliation</span>
              <strong>{previewReconciliation.reconciliation_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Book</span>
              <strong>{formatMoney(previewReconciliation.book_balance)}</strong>
            </div>
            <div>
              <span>Statement</span>
              <strong>{formatMoney(previewReconciliation.statement_balance)}</strong>
            </div>
            <div>
              <span>Difference</span>
              <strong>{formatMoney(previewReconciliation.reconciliation_difference)}</strong>
            </div>
            <div>
              <span>Matched</span>
              <strong>{formatNumber(proposedMatches.length || suggestedMatches.length)}</strong>
            </div>
          </div>
        )}

        {modal.mode === "match" && suggestedMatches.length > 0 && (
          <div className="table-wrap compact-table">
            <table>
              <thead>
                <tr>
                  <th>Suggested type</th>
                  <th>Statement amount</th>
                  <th>Ledger amount</th>
                  <th>Difference</th>
                  <th>Confidence</th>
                </tr>
              </thead>
              <tbody>
                {suggestedMatches.map((match) => (
                  <tr key={match.bank_reconciliation_match_id}>
                    <td>{match.match_type}</td>
                    <td>{formatMoney(match.statement_amount)}</td>
                    <td>{formatMoney(match.ledger_amount)}</td>
                    <td>{formatMoney(match.difference_amount)}</td>
                    <td>{match.match_confidence}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <WorkflowActions busy={busy} canCommit={canCommit} onClose={onClose} onCommit={onCommit} onPreview={onPreview} />
      </section>
    </div>
  );
}

function ReconciliationActionFields({ form, modal, onFormChange }) {
  return (
    <div className="status-change-summary">
      <span>Requested action</span>
      <strong>
        {modal.reconciliation.reconciliation_number} {modal.action}
      </strong>
      <p>Reconciliation actions are previewed before confirmed commit and audit append.</p>
      <label className="form-field">
        <span>Actor</span>
        <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
      </label>
      {modal.action === "reject" && (
        <label className="form-field">
          <span>Rejection reason</span>
          <input onChange={(event) => onFormChange("rejection_reason", event.target.value)} value={form.rejection_reason} />
        </label>
      )}
      {modal.action === "reopen" && (
        <label className="form-field">
          <span>Reopen reason</span>
          <input onChange={(event) => onFormChange("reopen_reason", event.target.value)} value={form.reopen_reason} />
        </label>
      )}
      {modal.action === "void" && (
        <label className="form-field">
          <span>Void reason</span>
          <input onChange={(event) => onFormChange("void_reason", event.target.value)} value={form.void_reason} />
        </label>
      )}
    </div>
  );
}

function CashLedgerActionFields({ form, modal, onFormChange, openPeriods }) {
  return (
    <div className="status-change-summary">
      <span>Requested action</span>
      <strong>
        {modal.entry.cash_entry_number} {modal.action === "void" ? "void" : "post"}
      </strong>
      <p>Cash ledger actions are previewed before confirmed commit and audit append.</p>
      <label className="form-field">
        <span>Actor</span>
        <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
      </label>
      {modal.action === "post" ? (
        <div className="form-grid">
          <label className="form-field">
            <span>Posting date</span>
            <input onChange={(event) => onFormChange("posting_date", event.target.value)} type="date" value={form.posting_date} />
          </label>
          <label className="form-field">
            <span>Fiscal period</span>
            <select onChange={(event) => onFormChange("period_id", event.target.value)} value={form.period_id}>
              <option value="">Select period</option>
              {openPeriods.map((period) => (
                <option key={period.period_id} value={period.period_id}>
                  {period.period_name || period.period_id}
                </option>
              ))}
              {form.period_id && !openPeriods.some((period) => period.period_id === form.period_id) && (
                <option value={form.period_id}>{form.period_id}</option>
              )}
            </select>
          </label>
        </div>
      ) : (
        <label className="form-field">
          <span>Void reason</span>
          <input onChange={(event) => onFormChange("void_reason", event.target.value)} value={form.void_reason} />
        </label>
      )}
    </div>
  );
}

function ReconciliationMatchFields({
  form,
  modal,
  onFormChange,
  onMatchAdd,
  onMatchChange,
  onMatchRemove,
  postedUnreconciledEntries,
}) {
  return (
    <>
      <div className="status-change-summary">
        <span>Matching scope</span>
        <strong>{modal.reconciliation.reconciliation_number}</strong>
        <p>Suggested matches use bank account, direction, amount, reference, and date alignment. Ledger entries remain Unreconciled until reconciliation posting.</p>
        <label className="checkbox-field">
          <input checked={form.use_suggestions} onChange={(event) => onFormChange("use_suggestions", event.target.checked)} type="checkbox" />
          <span>Commit suggested exact matches</span>
        </label>
        <label className="form-field">
          <span>Actor</span>
          <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
        </label>
      </div>

      <div className="line-editor">
        <div className="line-editor-heading">
          <strong>Manual matches</strong>
          <button className="control-button compact" onClick={onMatchAdd} type="button">
            <Plus size={16} />
            <span>Add Match</span>
          </button>
        </div>
        {form.matches.length ? (
          form.matches.map((match, index) => (
            <div className="line-editor-row" key={`${match.bank_statement_line_id}-${index}`}>
              <label className="form-field">
                <span>Statement line ID</span>
                <input onChange={(event) => onMatchChange(index, "bank_statement_line_id", event.target.value)} value={match.bank_statement_line_id} />
              </label>
              <label className="form-field">
                <span>Cash ledger entry</span>
                <select onChange={(event) => onMatchChange(index, "cash_ledger_entry_id", event.target.value)} value={match.cash_ledger_entry_id}>
                  <option value="">Select entry</option>
                  {postedUnreconciledEntries.map((entry) => (
                    <option key={entry.cash_ledger_entry_id} value={entry.cash_ledger_entry_id}>
                      {entry.cash_entry_number} - {formatMoney(entry.amount)}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Type</span>
                <select onChange={(event) => onMatchChange(index, "match_type", event.target.value)} value={match.match_type}>
                  {bankReconciliationMatchTypes.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Memo</span>
                <input onChange={(event) => onMatchChange(index, "memo", event.target.value)} value={match.memo} />
              </label>
              <button className="icon-button" onClick={() => onMatchRemove(index)} title="Remove match" type="button">
                <X size={15} />
              </button>
            </div>
          ))
        ) : (
          <div className="empty-state">No manual matches added. Preview can still identify and commit suggested matches.</div>
        )}
      </div>
    </>
  );
}

function WorkflowActions({ busy, canCommit, onClose, onCommit, onPreview }) {
  return (
    <div className="modal-actions">
      <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
        <X size={16} />
        <span>Cancel</span>
      </button>
      <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
        <Eye size={16} />
        <span>Preview</span>
      </button>
      <button className="control-button compact primary" disabled={busy || !canCommit} onClick={onCommit} type="button">
        <Save size={16} />
        <span>Commit</span>
      </button>
    </div>
  );
}
