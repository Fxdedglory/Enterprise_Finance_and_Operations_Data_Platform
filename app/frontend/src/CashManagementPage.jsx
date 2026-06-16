import { lazy } from "react";
import { Archive, CircleDollarSign, ClipboardCheck, ClipboardList, Edit3, Lock, Play, Plus, RefreshCw, ShieldCheck, Unlock, X } from "lucide-react";

const bankAccountTypes = ["Checking", "Savings", "Money Market", "Credit Card", "Petty Cash", "Other"];
const bankAccountStatuses = ["Draft", "Active", "Inactive", "Closed"];
const bankReconciliationStatuses = ["Draft", "Matching", "Pending Approval", "Approved", "Posted", "Rejected", "Reopened", "Voided"];

function lazyNamed(loader, exportName) {
  return lazy(() => loader().then((module) => ({ default: module[exportName] })));
}

const BankAccountModal = lazyNamed(() => import("./BankReconciliationWorkflow.jsx"), "BankAccountModal");
const BankReconciliationModal = lazyNamed(() => import("./BankReconciliationWorkflow.jsx"), "BankReconciliationModal");
const BankReconciliationStatusTable = lazyNamed(
  () => import("./BankReconciliationWorkflow.jsx"),
  "BankReconciliationStatusTable",
);
const BankReconciliationsTable = lazyNamed(() => import("./BankReconciliationWorkflow.jsx"), "BankReconciliationsTable");
const BankStatementModal = lazyNamed(() => import("./BankReconciliationWorkflow.jsx"), "BankStatementModal");
const BankStatementsTable = lazyNamed(() => import("./BankReconciliationWorkflow.jsx"), "BankStatementsTable");
const CashLedgerEntryModal = lazyNamed(() => import("./BankReconciliationWorkflow.jsx"), "CashLedgerEntryModal");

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
  const statusClass = String(status || "unknown")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return <span className={`status-badge ${statusClass}`}>{status}</span>;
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

function Panel({ children, meta, title, wide = false }) {
  return (
    <article className={wide ? "panel wide" : "panel"}>
      <div className="panel-heading">
        <h2>{title}</h2>
        <span>{meta}</span>
      </div>
      {children}
    </article>
  );
}

function Metric({ label, value, tone }) {
  return (
    <div className={`metric-card ${tone || "teal"}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function ReadinessCards({ cards }) {
  return (
    <div className="readiness-grid">
      {cards.map(([label, status, detail]) => (
        <div className="readiness-card" key={label}>
          <span>{label}</span>
          <strong>{status}</strong>
          <p>{detail}</p>
        </div>
      ))}
    </div>
  );
}
export function CashManagementPage({
  accounts,
  bankAccountBusy,
  bankAccountErrors,
  bankAccountForm,
  bankAccountLoading,
  bankAccountModal,
  bankAccountPreview,
  bankAccounts,
  cashLedgerEntries,
  cashLedgerEntryBusy,
  cashLedgerEntryErrors,
  cashLedgerEntryForm,
  cashLedgerEntryLoading,
  cashLedgerEntryModal,
  cashLedgerEntryPreview,
  bankStatements,
  bankStatementBusy,
  bankStatementErrors,
  bankStatementForm,
  bankStatementLoading,
  bankStatementModal,
  bankStatementPreview,
  bankReconciliations,
  bankReconciliationBusy,
  bankReconciliationErrors,
  bankReconciliationForm,
  bankReconciliationLoading,
  bankReconciliationModal,
  bankReconciliationPreview,
  bankReconciliationStatusError,
  bankReconciliationStatusFilters,
  bankReconciliationStatusLoading,
  bankReconciliationStatusReport,
  cashPositionError,
  cashPositionFilters,
  cashPositionLoading,
  cashPositionReport,
  fiscalPeriods,
  vendorCurrencies,
  onBankAccountFormChange,
  onBankAccountStatusChange,
  onBankStatementAction,
  onBankStatementFormChange,
  onBankStatementLineAdd,
  onBankStatementLineChange,
  onBankStatementLineRemove,
  onBankReconciliationAction,
  onBankReconciliationFormChange,
  onBankReconciliationMatch,
  onBankReconciliationMatchAdd,
  onBankReconciliationMatchChange,
  onBankReconciliationMatchRemove,
  onBankReconciliationStatusFilterChange,
  onBankReconciliationStatusRefresh,
  onBankReconciliationStatusReset,
  onCashLedgerEntryAction,
  onCashLedgerEntryFormChange,
  onCashPositionFilterChange,
  onCashPositionRefresh,
  onCashPositionReset,
  onCloseBankAccountModal,
  onCloseBankStatementModal,
  onCloseBankReconciliationModal,
  onCloseCashLedgerEntryModal,
  onCommitBankAccount,
  onCommitBankStatement,
  onCommitBankReconciliation,
  onCommitCashLedgerEntry,
  onCreateBankAccount,
  onCreateBankStatement,
  onCreateBankReconciliation,
  onCreateCashLedgerEntry,
  onEditBankAccount,
  onEditBankStatement,
  onEditBankReconciliation,
  onPreviewBankAccount,
  onPreviewBankStatement,
  onPreviewBankReconciliation,
  onPreviewCashLedgerEntry,
  onRefreshBankAccounts,
  onRefreshBankStatements,
  onRefreshBankReconciliations,
  onRefreshCashLedgerEntries,
  onOpenFinancialReporting,
}) {
  const sortedBankAccounts = [...bankAccounts].sort((left, right) =>
    String(left.bank_account_code).localeCompare(String(right.bank_account_code)),
  );
  const sortedLedgerEntries = [...cashLedgerEntries].sort((left, right) =>
    String(right.transaction_date).localeCompare(String(left.transaction_date)) ||
    String(right.cash_entry_number).localeCompare(String(left.cash_entry_number)),
  );
  const sortedBankStatements = [...bankStatements].sort((left, right) =>
    String(right.statement_end_date).localeCompare(String(left.statement_end_date)) ||
    String(right.statement_number).localeCompare(String(left.statement_number)),
  );
  const sortedBankReconciliations = [...bankReconciliations].sort((left, right) =>
    String(right.reconciliation_date).localeCompare(String(left.reconciliation_date)) ||
    String(right.reconciliation_number).localeCompare(String(left.reconciliation_number)),
  );
  const submittedStatementCount = bankStatements.filter((statement) => statement.status === "Submitted").length;
  const postedReconciliationCount = bankReconciliations.filter((reconciliation) => reconciliation.status === "Posted").length;
  const pendingReconciliationCount = bankReconciliations.filter((reconciliation) =>
    ["Draft", "Matching", "Pending Approval", "Approved", "Reopened"].includes(reconciliation.status),
  ).length;
  const activeBankCount = bankAccounts.filter((account) => account.status === "Active").length;
  const draftLedgerCount = cashLedgerEntries.filter((entry) => entry.status === "Draft").length;
  const postedLedgerCount = cashLedgerEntries.filter((entry) => entry.status === "Posted").length;
  const unreconciledCount = cashLedgerEntries.filter(
    (entry) => entry.status === "Posted" && entry.reconciled_status !== "Reconciled",
  ).length;
  const currentBalance = bankAccounts.reduce((total, account) => total + Number(account.current_balance || 0), 0);

  return (
    <>
      <section className="status-strip compact" aria-label="Cash Management status">
        <Metric label="Bank accounts" value={formatNumber(bankAccounts.length)} tone="teal" />
        <Metric label="Active banks" value={formatNumber(activeBankCount)} tone="green" />
        <Metric label="Cash ledger" value={formatNumber(cashLedgerEntries.length)} tone="teal" />
        <Metric label="Draft entries" value={formatNumber(draftLedgerCount)} tone="amber" />
        <Metric label="Posted entries" value={formatNumber(postedLedgerCount)} tone="green" />
        <Metric label="Unreconciled" value={formatNumber(unreconciledCount)} tone="violet" />
        <Metric label="Statements" value={formatNumber(bankStatements.length)} tone="teal" />
        <Metric label="Submitted" value={formatNumber(submittedStatementCount)} tone="green" />
        <Metric label="Reconciliations" value={formatNumber(bankReconciliations.length)} tone="violet" />
        <Metric label="Posted recs" value={formatNumber(postedReconciliationCount)} tone="green" />
        <Metric label="Book cash" value={formatMoney(currentBalance)} tone="green" />
      </section>

      <section className="content-grid">
        <Panel title="Bank Accounts" meta={bankAccountLoading ? "loading" : `${bankAccounts.length} accounts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Maintain bank and petty cash accounts with GL cash account mappings, status controls, CSV persistence, and audit-backed commits.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={bankAccountBusy} onClick={onRefreshBankAccounts} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={bankAccountBusy} onClick={onCreateBankAccount} type="button">
                <Plus size={16} />
                <span>Create Bank Account</span>
              </button>
            </div>
          </div>

          {bankAccountErrors.length > 0 && !bankAccountModal && <ValidationErrors errors={bankAccountErrors} />}

          {sortedBankAccounts.length ? (
            <BankAccountsTable
              bankAccounts={sortedBankAccounts}
              busy={bankAccountBusy}
              onEdit={onEditBankAccount}
              onStatusChange={onBankAccountStatusChange}
            />
          ) : (
            <div className="empty-state tall">
              No bank accounts exist yet. Create an Active account with a GL cash account mapping before posting cash ledger entries.
            </div>
          )}
        </Panel>

        <Panel title="Cash Controls" meta="ERP-11 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Bank account and cash ledger actions validate before CSV writes."],
              ["Commit", "Confirmed", "Commit actions send X-Confirm-Generation: true before audit append."],
              ["GL Mapping", "Required", "Active bank accounts must reference Active posting Chart of Accounts records."],
              ["Reconciliation", "Active", "Manual statement entry, exact/manual matching, approval, posting, and evidence capture are enabled."],
            ]}
          />
          <div className="status-detail">
            <strong>Cash Position is a Cash Management report; Cash Flow remains GL statement reporting.</strong>
            <button className="control-button compact" onClick={onOpenFinancialReporting} type="button">
              <ClipboardList size={16} />
              <span>Open Financial Reporting</span>
            </button>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Cash Ledger" meta={cashLedgerEntryLoading ? "loading" : `${cashLedgerEntries.length} entries`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Create draft receipts, disbursements, transfers, adjustments, and opening entries, then post or void through controlled modal preview.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cashLedgerEntryBusy} onClick={onRefreshCashLedgerEntries} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={cashLedgerEntryBusy || activeBankCount === 0}
                onClick={onCreateCashLedgerEntry}
                type="button"
              >
                <CircleDollarSign size={16} />
                <span>Create Cash Entry</span>
              </button>
            </div>
          </div>

          {cashLedgerEntryErrors.length > 0 && !cashLedgerEntryModal && <ValidationErrors errors={cashLedgerEntryErrors} />}

          {sortedLedgerEntries.length ? (
            <CashLedgerEntriesTable
              busy={cashLedgerEntryBusy}
              entries={sortedLedgerEntries}
              onAction={onCashLedgerEntryAction}
            />
          ) : (
            <div className="empty-state tall">
              No cash ledger entries exist yet. Create a draft entry after at least one Active bank account is configured.
            </div>
          )}
        </Panel>

        <Panel title="Ledger Controls" meta="cash book">
          <ReadinessCards
            cards={[
              ["Posting", "Open period", "Posting requires an Open fiscal period and an Active bank account."],
              ["Balances", "Derived", "Posted inflows and outflows refresh bank current balances and Cash Position."],
              ["Void", "Supported", "Posted entries can be voided with a reason; draft and voided entries do not affect cash."],
            ]}
          />
          <div className="status-detail">
            <strong>{formatNumber(draftLedgerCount)} draft cash entries are waiting for review.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Cash Position" meta={cashPositionLoading ? "loading" : `${cashPositionReport.account_count ?? 0} accounts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Review opening balance plus Posted cash ledger activity by bank account. Draft and Voided entries are excluded from the book cash total.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cashPositionLoading} onClick={onCashPositionReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={cashPositionLoading} onClick={onCashPositionRefresh} type="button">
                <ClipboardList size={16} />
                <span>Run Position</span>
              </button>
            </div>
          </div>

          <div className="filter-bar">
            <label>
              <span>As of</span>
              <input
                onChange={(event) => onCashPositionFilterChange("as_of_date", event.target.value)}
                type="date"
                value={cashPositionFilters.as_of_date}
              />
            </label>
            <label>
              <span>Bank</span>
              <select
                onChange={(event) => onCashPositionFilterChange("bank_account_code", event.target.value)}
                value={cashPositionFilters.bank_account_code}
              >
                <option value="">All banks</option>
                {bankAccounts.map((account) => (
                  <option key={account.bank_account_id} value={account.bank_account_code}>
                    {account.bank_account_code} - {account.bank_account_name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Currency</span>
              <select
                onChange={(event) => onCashPositionFilterChange("currency", event.target.value)}
                value={cashPositionFilters.currency}
              >
                <option value="">All</option>
                {vendorCurrencies.map((currency) => (
                  <option key={currency} value={currency}>
                    {currency}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Type</span>
              <select
                onChange={(event) => onCashPositionFilterChange("account_type", event.target.value)}
                value={cashPositionFilters.account_type}
              >
                <option value="">All</option>
                {bankAccountTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Status</span>
              <select
                onChange={(event) => onCashPositionFilterChange("status", event.target.value)}
                value={cashPositionFilters.status}
              >
                <option value="">Active default</option>
                {bankAccountStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="checkbox-field">
              <input
                checked={cashPositionFilters.include_inactive}
                onChange={(event) => onCashPositionFilterChange("include_inactive", event.target.checked)}
                type="checkbox"
              />
              <span>Inactive</span>
            </label>
            <label className="checkbox-field">
              <input
                checked={cashPositionFilters.include_zero_balance}
                onChange={(event) => onCashPositionFilterChange("include_zero_balance", event.target.checked)}
                type="checkbox"
              />
              <span>Zero balances</span>
            </label>
          </div>

          {cashPositionError && <ValidationErrors errors={[{ field: "cash_position", code: "load_failed", message: cashPositionError }]} />}

          <div className="status-strip compact" aria-label="Cash Position totals">
            <Metric label="Opening" value={formatMoney(cashPositionReport.total_opening_balance)} tone="teal" />
            <Metric label="Inflows" value={formatMoney(cashPositionReport.total_inflows)} tone="green" />
            <Metric label="Outflows" value={formatMoney(cashPositionReport.total_outflows)} tone="amber" />
            <Metric label="Net activity" value={formatMoney(cashPositionReport.total_net_activity)} tone="violet" />
            <Metric label="Cash balance" value={formatMoney(cashPositionReport.total_cash_balance)} tone="green" />
          </div>

          {cashPositionReport.rows?.length ? (
            <CashPositionTable rows={cashPositionReport.rows} />
          ) : (
            <div className="empty-state tall">
              No cash position rows match the current filters. Active bank accounts with opening balance or Posted ledger activity will appear here.
            </div>
          )}
          <div className="status-detail">
            <strong>Bank Reconciliation Status below compares this book cash to submitted bank statement balances and unmatched activity.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Bank Statements" meta={bankStatementLoading ? "loading" : `${bankStatements.length} statements`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Enter controlled bank statement headers and lines for manual reconciliation. Submitted statements become eligible for reconciliation matching.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={bankStatementBusy} onClick={onRefreshBankStatements} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={bankStatementBusy || activeBankCount === 0}
                onClick={onCreateBankStatement}
                type="button"
              >
                <ClipboardList size={16} />
                <span>Create Statement</span>
              </button>
            </div>
          </div>

          {bankStatementErrors.length > 0 && !bankStatementModal && <ValidationErrors errors={bankStatementErrors} />}

          {sortedBankStatements.length ? (
            <BankStatementsTable
              busy={bankStatementBusy}
              statements={sortedBankStatements}
              onAction={onBankStatementAction}
              onEdit={onEditBankStatement}
            />
          ) : (
            <div className="empty-state tall">
              No bank statements exist yet. Create and submit a statement before starting Bank Reconciliation.
            </div>
          )}
        </Panel>

        <Panel title="Statement Controls" meta="manual intake">
          <ReadinessCards
            cards={[
              ["Draft", "Editable", "Draft statements may be updated before submission."],
              ["Submitted", "Locked", "Submitted statements are eligible for reconciliation and no longer editable."],
              ["External Feeds", "Future", "Imported bank feeds remain outside this sprint."],
            ]}
          />
          <div className="status-detail">
            <strong>{formatNumber(submittedStatementCount)} submitted statements are available for reconciliation.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Bank Reconciliations" meta={bankReconciliationLoading ? "loading" : `${bankReconciliations.length} reconciliations`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Match Submitted bank statement lines to Posted Unreconciled cash ledger entries, then submit, approve, and post reconciliation evidence.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={bankReconciliationBusy} onClick={onRefreshBankReconciliations} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={bankReconciliationBusy || submittedStatementCount === 0}
                onClick={onCreateBankReconciliation}
                type="button"
              >
                <ShieldCheck size={16} />
                <span>Create Reconciliation</span>
              </button>
            </div>
          </div>

          {bankReconciliationErrors.length > 0 && !bankReconciliationModal && <ValidationErrors errors={bankReconciliationErrors} />}

          {sortedBankReconciliations.length ? (
            <BankReconciliationsTable
              busy={bankReconciliationBusy}
              reconciliations={sortedBankReconciliations}
              onAction={onBankReconciliationAction}
              onEdit={onEditBankReconciliation}
              onMatch={onBankReconciliationMatch}
            />
          ) : (
            <div className="empty-state tall">
              No bank reconciliations exist yet. Create one from a Submitted statement to preview exact matches and commit evidence.
            </div>
          )}
        </Panel>

        <Panel title="Reconciliation Controls" meta="cash close">
          <ReadinessCards
            cards={[
              ["Matching", "Controlled", "Match commits update statement lines but leave cash ledger entries Unreconciled until posting."],
              ["Approval", "Required", "Posting requires an Approved reconciliation with zero difference."],
              ["Reopen", "Supported", "Posted reconciliations can be reopened with a reason when safe reversal is needed."],
            ]}
          />
          <div className="status-detail">
            <strong>{formatNumber(pendingReconciliationCount)} reconciliations are still open for close review.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Bank Reconciliation Status" meta={bankReconciliationStatusLoading ? "loading" : `${bankReconciliationStatusReport.account_count ?? 0} accounts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Read-only reconciliation status compares book cash, latest Submitted bank statement balance, unmatched statement lines, and Posted Unreconciled ledger activity.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={bankReconciliationStatusLoading} onClick={onBankReconciliationStatusReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={bankReconciliationStatusLoading} onClick={onBankReconciliationStatusRefresh} type="button">
                <ClipboardCheck size={16} />
                <span>Run Status</span>
              </button>
            </div>
          </div>

          <div className="filter-bar">
            <label>
              <span>As of</span>
              <input
                onChange={(event) => onBankReconciliationStatusFilterChange("as_of_date", event.target.value)}
                type="date"
                value={bankReconciliationStatusFilters.as_of_date}
              />
            </label>
            <label>
              <span>Bank</span>
              <select
                onChange={(event) => onBankReconciliationStatusFilterChange("bank_account_code", event.target.value)}
                value={bankReconciliationStatusFilters.bank_account_code}
              >
                <option value="">All banks</option>
                {bankAccounts.map((account) => (
                  <option key={account.bank_account_id} value={account.bank_account_code}>
                    {account.bank_account_code} - {account.bank_account_name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Status</span>
              <select
                onChange={(event) => onBankReconciliationStatusFilterChange("status", event.target.value)}
                value={bankReconciliationStatusFilters.status}
              >
                <option value="">All</option>
                {bankReconciliationStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="checkbox-field">
              <input
                checked={bankReconciliationStatusFilters.include_zero_activity}
                onChange={(event) => onBankReconciliationStatusFilterChange("include_zero_activity", event.target.checked)}
                type="checkbox"
              />
              <span>Zero activity</span>
            </label>
          </div>

          {bankReconciliationStatusError && <ValidationErrors errors={[{ field: "bank_reconciliation_status", code: "load_failed", message: bankReconciliationStatusError }]} />}

          <div className="status-strip compact" aria-label="Bank Reconciliation Status totals">
            <Metric label="Book balance" value={formatMoney(bankReconciliationStatusReport.total_book_balance)} tone="green" />
            <Metric label="Statement balance" value={formatMoney(bankReconciliationStatusReport.total_statement_balance)} tone="teal" />
            <Metric label="Difference" value={formatMoney(bankReconciliationStatusReport.total_reconciliation_difference)} tone={Number(bankReconciliationStatusReport.total_reconciliation_difference || 0) === 0 ? "green" : "red"} />
            <Metric label="Reconciled" value={formatNumber(bankReconciliationStatusReport.reconciled_account_count)} tone="green" />
            <Metric label="Unreconciled" value={formatNumber(bankReconciliationStatusReport.unreconciled_account_count)} tone="amber" />
          </div>

          {bankReconciliationStatusReport.rows?.length ? (
            <BankReconciliationStatusTable rows={bankReconciliationStatusReport.rows} />
          ) : (
            <div className="empty-state tall">
              No reconciliation status rows match the current filters. Active bank accounts with statement or cash activity will appear here.
            </div>
          )}
        </Panel>
      </section>

      {bankAccountModal && (
        <BankAccountModal
          accounts={accounts}
          busy={bankAccountBusy}
          errors={bankAccountErrors}
          form={bankAccountForm}
          modal={bankAccountModal}
          onClose={onCloseBankAccountModal}
          onCommit={onCommitBankAccount}
          onFormChange={onBankAccountFormChange}
          onPreview={onPreviewBankAccount}
          preview={bankAccountPreview}
        />
      )}
      {cashLedgerEntryModal && (
        <CashLedgerEntryModal
          accounts={accounts}
          bankAccounts={bankAccounts}
          busy={cashLedgerEntryBusy}
          errors={cashLedgerEntryErrors}
          fiscalPeriods={fiscalPeriods}
          form={cashLedgerEntryForm}
          modal={cashLedgerEntryModal}
          onClose={onCloseCashLedgerEntryModal}
          onCommit={onCommitCashLedgerEntry}
          onFormChange={onCashLedgerEntryFormChange}
          onPreview={onPreviewCashLedgerEntry}
          preview={cashLedgerEntryPreview}
        />
      )}
      {bankStatementModal && (
        <BankStatementModal
          bankAccounts={bankAccounts}
          busy={bankStatementBusy}
          errors={bankStatementErrors}
          form={bankStatementForm}
          modal={bankStatementModal}
          onClose={onCloseBankStatementModal}
          onCommit={onCommitBankStatement}
          onFormChange={onBankStatementFormChange}
          onLineAdd={onBankStatementLineAdd}
          onLineChange={onBankStatementLineChange}
          onLineRemove={onBankStatementLineRemove}
          onPreview={onPreviewBankStatement}
          preview={bankStatementPreview}
        />
      )}
      {bankReconciliationModal && (
        <BankReconciliationModal
          bankAccounts={bankAccounts}
          bankStatements={bankStatements}
          busy={bankReconciliationBusy}
          cashLedgerEntries={cashLedgerEntries}
          errors={bankReconciliationErrors}
          form={bankReconciliationForm}
          modal={bankReconciliationModal}
          onClose={onCloseBankReconciliationModal}
          onCommit={onCommitBankReconciliation}
          onFormChange={onBankReconciliationFormChange}
          onMatchAdd={onBankReconciliationMatchAdd}
          onMatchChange={onBankReconciliationMatchChange}
          onMatchRemove={onBankReconciliationMatchRemove}
          onPreview={onPreviewBankReconciliation}
          preview={bankReconciliationPreview}
        />
      )}
    </>
  );
}

function BankAccountsTable({ bankAccounts, busy, onEdit, onStatusChange }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Code</th>
            <th>Name</th>
            <th>Bank</th>
            <th>Type</th>
            <th>Currency</th>
            <th>GL account</th>
            <th>Balance</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {bankAccounts.map((account) => (
            <tr key={account.bank_account_id}>
              <td>{account.bank_account_code}</td>
              <td>{account.bank_account_name}</td>
              <td>{account.bank_name || "Petty cash"}</td>
              <td>{account.account_type}</td>
              <td>{account.currency}</td>
              <td>{account.gl_account_code || "Not mapped"}</td>
              <td>{formatMoney(account.current_balance)}</td>
              <td>
                <StatusBadge status={account.status} />
              </td>
              <td>{account.updated_at || account.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || account.status === "Closed"}
                    onClick={() => onEdit(account)}
                    title="Edit bank account"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {bankAccountActionsFor(account).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(account, status)}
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

function bankAccountActionsFor(account) {
  if (account.status === "Draft") {
    return [
      { status: "Active", label: "Activate bank account", icon: Play },
      { status: "Inactive", label: "Inactivate bank account", icon: Lock },
      { status: "Closed", label: "Close bank account", icon: Archive },
    ];
  }
  if (account.status === "Active") {
    return [
      { status: "Inactive", label: "Inactivate bank account", icon: Lock },
      { status: "Closed", label: "Close bank account", icon: Archive },
    ];
  }
  if (account.status === "Inactive") {
    return [
      { status: "Active", label: "Reactivate bank account", icon: Unlock },
      { status: "Closed", label: "Close bank account", icon: Archive },
    ];
  }
  return [];
}

function CashLedgerEntriesTable({ busy, entries, onAction }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Entry</th>
            <th>Bank</th>
            <th>Date</th>
            <th>Type</th>
            <th>Direction</th>
            <th>Amount</th>
            <th>Period</th>
            <th>Reconciled</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => (
            <tr key={entry.cash_ledger_entry_id}>
              <td>{entry.cash_entry_number}</td>
              <td>
                <div className="stacked-cell">
                  <span>{entry.bank_account_code}</span>
                  <small>{entry.bank_account_name || entry.bank_account_id}</small>
                </div>
              </td>
              <td>{entry.posting_date || entry.transaction_date}</td>
              <td>{entry.transaction_type}</td>
              <td>{entry.direction}</td>
              <td>{formatMoney(entry.amount)}</td>
              <td>{entry.period_id || "Not posted"}</td>
              <td>{entry.reconciled_status}</td>
              <td>
                <StatusBadge status={entry.status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || entry.status !== "Draft"}
                    onClick={() => onAction(entry, "post")}
                    title="Post cash ledger entry"
                    type="button"
                  >
                    <Play size={15} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={busy || entry.status !== "Posted"}
                    onClick={() => onAction(entry, "void")}
                    title="Void posted cash ledger entry"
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

function CashPositionTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Bank</th>
            <th>Type</th>
            <th>Currency</th>
            <th>Opening</th>
            <th>Inflows</th>
            <th>Outflows</th>
            <th>Net</th>
            <th>Cash balance</th>
            <th>Unreconciled</th>
            <th>Status</th>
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
              <td>{row.account_type}</td>
              <td>{row.currency}</td>
              <td>{formatMoney(row.opening_balance)}</td>
              <td>{formatMoney(row.inflow_amount)}</td>
              <td>{formatMoney(row.outflow_amount)}</td>
              <td>{formatMoney(row.net_activity)}</td>
              <td>{formatMoney(row.cash_balance)}</td>
              <td>{formatNumber(row.unreconciled_activity_count)}</td>
              <td>
                <StatusBadge status={row.status} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
