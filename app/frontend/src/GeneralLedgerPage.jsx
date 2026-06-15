import { Activity, AlertTriangle, Archive, Ban, CheckCircle2, ClipboardCheck, ClipboardList, Edit3, Eye, Lock, Play, Plus, RefreshCw, Save, Unlock, X } from "lucide-react";

const chartAccountTypes = ["Asset", "Liability", "Equity", "Revenue", "Expense"];
const normalBalances = ["Debit", "Credit"];
const chartAccountStatuses = ["Draft", "Active", "Blocked", "Retired"];
const fiscalPeriodStatuses = ["Future", "Open", "Soft Closed", "Closed"];
const journalEntryStatuses = ["Draft", "Pending Approval", "Approved", "Rejected", "Posted", "Voided"];

function statusToken(value) {
  return String(value || "unknown")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}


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

function normalizeRows(sampleResponses) {
  return sampleResponses.reduce((acc, sample) => {
    acc[sample.label] = sample.rows ?? [];
    return acc;
  }, {});
}

function normalizeFreshness(payload) {
  if (Array.isArray(payload)) return payload;
  return payload?.tables ?? payload?.freshness ?? [];
}


function journalTotals(lines) {
  return lines.reduce(
    (totals, line) => ({
      debit: totals.debit + Number(line.debit || 0),
      credit: totals.credit + Number(line.credit || 0),
    }),
    { debit: 0, credit: 0 },
  );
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
    <div className={wide ? "panel wide" : "panel"}>
      <div className="panel-heading">
        <h2>{title}</h2>
        <span>{meta}</span>
      </div>
      {children}
    </div>
  );
}


function Metric({ label, value, tone }) {
  const Icon = tone === "red" ? AlertTriangle : tone === "green" ? CheckCircle2 : Activity;
  return (
    <div className={`metric ${tone}`}>
      <Icon size={18} />
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}


function ReadinessCards({ cards }) {
  return (
    <div className="readiness-grid">
      {cards.map(([title, status, description]) => (
        <div className="readiness-card" key={title}>
          <span>{title}</span>
          <strong>{status}</strong>
          <p>{description}</p>
        </div>
      ))}
    </div>
  );
}


export function GeneralLedgerPage({
  accounts,
  busy,
  errors,
  fiscalPeriodBusy,
  fiscalPeriodErrors,
  fiscalPeriodForm,
  fiscalPeriodModal,
  fiscalPeriodPreview,
  fiscalPeriods,
  fiscalPeriodsLoading,
  form,
  journalEntries,
  journalEntriesLoading,
  journalEntryBusy,
  journalEntryErrors,
  journalEntryForm,
  journalEntryModal,
  journalEntryPreview,
  loading,
  modal,
  onCloseModal,
  onCloseFiscalPeriodModal,
  onCloseJournalEntryModal,
  onCommit,
  onCommitFiscalPeriod,
  onCommitJournalEntry,
  onCreate,
  onCreateFiscalPeriod,
  onCreateJournalEntry,
  onEdit,
  onEditFiscalPeriod,
  onEditJournalEntry,
  onFiscalPeriodFormChange,
  onFiscalPeriodStatusChange,
  onFormChange,
  onJournalEntryAction,
  onJournalEntryFormChange,
  onJournalEntryLineAdd,
  onJournalEntryLineChange,
  onJournalEntryLineRemove,
  onOpenBudgetManagement,
  onOpenForecastManagement,
  onOpenAdministration,
  onOpenFinancialClose,
  onOpenTrialBalance,
  onPreview,
  onPreviewFiscalPeriod,
  onPreviewJournalEntry,
  onRefresh,
  onRefreshFiscalPeriods,
  onRefreshJournalEntries,
  onStatusChange,
  preview,
}) {
  const sortedAccounts = [...accounts].sort((left, right) =>
    String(left.account_code).localeCompare(String(right.account_code)),
  );
  const sortedFiscalPeriods = [...fiscalPeriods].sort((left, right) => {
    const yearCompare = String(left.fiscal_year).localeCompare(String(right.fiscal_year));
    if (yearCompare) return yearCompare;
    return Number(left.period_number || 0) - Number(right.period_number || 0);
  });
  const sortedJournalEntries = [...journalEntries].sort((left, right) =>
    String(right.journal_date).localeCompare(String(left.journal_date)) ||
    String(right.journal_number).localeCompare(String(left.journal_number)),
  );
  const activeCount = accounts.filter((account) => account.status === "Active").length;
  const openPeriodCount = fiscalPeriods.filter((period) => period.status === "Open").length;
  const pendingJournalCount = journalEntries.filter((journal) => journal.status === "Pending Approval").length;
  const postedJournalCount = journalEntries.filter((journal) => journal.status === "Posted").length;

  return (
    <>
      <section className="status-strip compact" aria-label="General Ledger Chart of Accounts status">
        <Metric label="Accounts" value={formatNumber(accounts.length)} tone="teal" />
        <Metric label="Active" value={formatNumber(activeCount)} tone="green" />
        <Metric label="Periods" value={formatNumber(fiscalPeriods.length)} tone="violet" />
        <Metric label="Open periods" value={formatNumber(openPeriodCount)} tone="green" />
        <Metric label="Journals" value={formatNumber(journalEntries.length)} tone="teal" />
        <Metric label="Posted" value={formatNumber(postedJournalCount)} tone="green" />
      </section>

      <section className="content-grid">
        <Panel title="Chart of Accounts" meta={loading ? "loading" : `${accounts.length} accounts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Govern account master data with non-mutating previews, confirmed commits, CSV persistence, and ERP workflow audit events.
            </p>
            <div className="table-actions">
              <button className="control-button compact" onClick={onOpenBudgetManagement} type="button">
                <ClipboardList size={16} />
                <span>Budgets</span>
              </button>
              <button className="control-button compact" onClick={onOpenForecastManagement} type="button">
                <ClipboardList size={16} />
                <span>Forecasts</span>
              </button>
              <button className="control-button compact" onClick={onOpenAdministration} type="button">
                <ClipboardCheck size={16} />
                <span>Accounting Config</span>
              </button>
              <button className="control-button compact" disabled={busy} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={busy} onClick={onCreate} type="button">
                <Plus size={16} />
                <span>Create Account</span>
              </button>
            </div>
          </div>

          {errors.length > 0 && !modal && <ValidationErrors errors={errors} />}

          {sortedAccounts.length ? (
            <ChartAccountsTable
              accounts={sortedAccounts}
              busy={busy}
              onEdit={onEdit}
              onStatusChange={onStatusChange}
            />
          ) : (
            <div className="empty-state tall">
              No General Ledger accounts exist yet. Create the first Chart of Accounts record to begin building the book of record.
            </div>
          )}
        </Panel>

        <Panel title="Workflow Readiness" meta="ERP-03 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, and status changes preview validation and impact before writing."],
              ["Commit", "Confirmed", "Commit actions send X-Confirm-Generation: true and persist CSV updates."],
              ["Audit", "Appending", "Each account, period, and journal commit appends a General Ledger audit event."],
              ["Cash Flow", "Read Only", "Financial Reporting includes a Cash Flow Statement derived from posted GL cash-account activity."],
            ]}
          />
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Fiscal Periods" meta={fiscalPeriodsLoading ? "loading" : `${fiscalPeriods.length} periods`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Control period posting eligibility with single-open-period validation, explicit reopen, confirmed commits, and audit events.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={fiscalPeriodBusy} onClick={onRefreshFiscalPeriods} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={fiscalPeriodBusy} onClick={onCreateFiscalPeriod} type="button">
                <Plus size={16} />
                <span>Create Fiscal Period</span>
              </button>
            </div>
          </div>

          {fiscalPeriodErrors.length > 0 && !fiscalPeriodModal && <ValidationErrors errors={fiscalPeriodErrors} />}

          {sortedFiscalPeriods.length ? (
            <FiscalPeriodsTable
              busy={fiscalPeriodBusy}
              onEdit={onEditFiscalPeriod}
              onStatusChange={onFiscalPeriodStatusChange}
              periods={sortedFiscalPeriods}
            />
          ) : (
            <div className="empty-state tall">
              No fiscal periods exist yet. Create the first fiscal period before journal posting controls are added.
            </div>
          )}
        </Panel>

        <Panel title="Posting Control" meta="foundation">
          <ReadinessCards
            cards={[
              ["Single Open Period", "Enforced", "Only one period may be Open within a fiscal year."],
              ["Reopen", "Explicit", "Closed periods require an explicit reopen action and audit event."],
              ["Journal Posting", "Active", "Posting uses the fiscal-period open-date helper before commit."],
            ]}
          />
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Journal Entries" meta={journalEntriesLoading ? "loading" : `${journalEntries.length} journals`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Create balanced manual journals, submit for approval, approve or reject, and post only into open fiscal periods.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={journalEntryBusy} onClick={onRefreshJournalEntries} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={journalEntryBusy} onClick={onCreateJournalEntry} type="button">
                <Plus size={16} />
                <span>Create Journal Entry</span>
              </button>
            </div>
          </div>

          {journalEntryErrors.length > 0 && !journalEntryModal && <ValidationErrors errors={journalEntryErrors} />}

          {sortedJournalEntries.length ? (
            <JournalEntriesTable
              busy={journalEntryBusy}
              journals={sortedJournalEntries}
              onAction={onJournalEntryAction}
              onEdit={onEditJournalEntry}
            />
          ) : (
            <div className="empty-state tall">
              No operational journal entries exist yet. Create a balanced draft after active posting accounts and an open fiscal period are available.
            </div>
          )}
        </Panel>

        <Panel title="Journal Control" meta="ERP-03 active">
          <ReadinessCards
            cards={[
              ["Pending Approval", formatNumber(pendingJournalCount), "Submitted journals wait here until approve or reject."],
              ["Posting", "Guarded", "Approved journals require open-period validation at post time."],
              ["Statuses", formatNumber(journalEntryStatuses.length), "Posted reversal is documented for a later workflow and is not implemented."],
            ]}
          />
          <div className="status-detail">
            <strong>Posted journal balances feed Trial Balance, GL Detail, and Journal Register reporting.</strong>
            <button className="control-button compact" onClick={onOpenTrialBalance} type="button">
              <ClipboardList size={16} />
              <span>Open GL Reports</span>
            </button>
            <button className="control-button compact" onClick={onOpenTrialBalance} type="button">
              <ClipboardList size={16} />
              <span>Open Statements</span>
            </button>
            <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
              <ClipboardCheck size={16} />
              <span>Open Close Dashboard</span>
            </button>
          </div>
        </Panel>
      </section>

      {modal && (
        <ChartAccountModal
          busy={busy}
          errors={errors}
          form={form}
          modal={modal}
          onClose={onCloseModal}
          onCommit={onCommit}
          onFormChange={onFormChange}
          onPreview={onPreview}
          preview={preview}
        />
      )}
      {fiscalPeriodModal && (
        <FiscalPeriodModal
          busy={fiscalPeriodBusy}
          errors={fiscalPeriodErrors}
          form={fiscalPeriodForm}
          modal={fiscalPeriodModal}
          onClose={onCloseFiscalPeriodModal}
          onCommit={onCommitFiscalPeriod}
          onFormChange={onFiscalPeriodFormChange}
          onPreview={onPreviewFiscalPeriod}
          preview={fiscalPeriodPreview}
        />
      )}
      {journalEntryModal && (
        <JournalEntryModal
          accounts={accounts}
          busy={journalEntryBusy}
          errors={journalEntryErrors}
          fiscalPeriods={fiscalPeriods}
          form={journalEntryForm}
          modal={journalEntryModal}
          onAddLine={onJournalEntryLineAdd}
          onClose={onCloseJournalEntryModal}
          onCommit={onCommitJournalEntry}
          onFormChange={onJournalEntryFormChange}
          onLineChange={onJournalEntryLineChange}
          onPreview={onPreviewJournalEntry}
          onRemoveLine={onJournalEntryLineRemove}
          preview={journalEntryPreview}
        />
      )}
    </>
  );
}


function ChartAccountsTable({ accounts, busy, onEdit, onStatusChange }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Account</th>
            <th>Name</th>
            <th>Type</th>
            <th>Normal balance</th>
            <th>Parent</th>
            <th>Posting</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {accounts.map((account) => (
            <tr key={account.account_id}>
              <td>{account.account_code}</td>
              <td>{account.account_name}</td>
              <td>{account.account_type}</td>
              <td>{account.normal_balance}</td>
              <td>{account.parent_account_code || "None"}</td>
              <td>{account.is_posting_account ? "Yes" : "No"}</td>
              <td>
                <StatusBadge status={account.status} />
              </td>
              <td>{account.updated_at || account.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || account.status === "Retired"}
                    onClick={() => onEdit(account)}
                    title="Edit account"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {statusActionsFor(account).map(({ icon: Icon, label, status }) => (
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

function statusActionsFor(account) {
  if (account.status === "Retired") return [];
  if (account.status === "Draft") {
    return [
      { status: "Active", label: "Activate account", icon: CheckCircle2 },
      { status: "Blocked", label: "Block account", icon: Ban },
      { status: "Retired", label: "Retire account", icon: Archive },
    ];
  }
  if (account.status === "Active") {
    return [
      { status: "Blocked", label: "Block account", icon: Ban },
      { status: "Retired", label: "Retire account", icon: Archive },
    ];
  }
  if (account.status === "Blocked") {
    return [
      { status: "Active", label: "Activate account", icon: CheckCircle2 },
      { status: "Retired", label: "Retire account", icon: Archive },
    ];
  }
  return [];
}

function StatusBadge({ status }) {
  return <span className={`status-badge ${statusToken(status)}`}>{status}</span>;
}

function FiscalPeriodsTable({ busy, onEdit, onStatusChange, periods }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Fiscal year</th>
            <th>Period</th>
            <th>Name</th>
            <th>Start</th>
            <th>End</th>
            <th>Adjustment</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {periods.map((period) => (
            <tr key={period.period_id}>
              <td>{period.fiscal_year}</td>
              <td>{period.period_number}</td>
              <td>{period.period_name}</td>
              <td>{period.start_date}</td>
              <td>{period.end_date}</td>
              <td>{period.is_adjustment_period ? "Yes" : "No"}</td>
              <td>
                <StatusBadge status={period.status} />
              </td>
              <td>{period.updated_at || period.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || period.status === "Closed"}
                    onClick={() => onEdit(period)}
                    title="Edit fiscal period"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {fiscalPeriodActionsFor(period).map(({ icon: Icon, label, reopen, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={`${status}-${label}`}
                      onClick={() => onStatusChange(period, status, { reopen })}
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

function fiscalPeriodActionsFor(period) {
  if (period.status === "Future") {
    return [{ status: "Open", label: "Open period", icon: CheckCircle2 }];
  }
  if (period.status === "Open") {
    return [{ status: "Soft Closed", label: "Soft close period", icon: Ban }];
  }
  if (period.status === "Soft Closed") {
    return [
      { status: "Open", label: "Reopen soft-closed period", icon: Unlock },
      { status: "Closed", label: "Close period", icon: Lock },
    ];
  }
  if (period.status === "Closed") {
    return [{ status: "Open", label: "Reopen closed period", icon: Unlock, reopen: true }];
  }
  return [];
}

function JournalEntriesTable({ busy, journals, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Journal</th>
            <th>Journal date</th>
            <th>Posting date</th>
            <th>Period</th>
            <th>Description</th>
            <th>Debit</th>
            <th>Credit</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {journals.map((journal) => (
            <tr key={journal.journal_id}>
              <td>{journal.journal_number}</td>
              <td>{journal.journal_date}</td>
              <td>{journal.posting_date}</td>
              <td>{journal.period_id}</td>
              <td>{journal.description}</td>
              <td>{formatMoney(journal.total_debit)}</td>
              <td>{formatMoney(journal.total_credit)}</td>
              <td>
                <StatusBadge status={journal.status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || journal.status !== "Draft"}
                    onClick={() => onEdit(journal)}
                    title="Edit draft journal"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {journalEntryActionsFor(journal).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(journal, action, status)}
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

function journalEntryActionsFor(journal) {
  if (journal.status === "Draft") {
    return [
      { action: "submit", status: "Pending Approval", label: "Submit journal", icon: Play },
      { action: "void", status: "Voided", label: "Void journal", icon: Archive },
    ];
  }
  if (journal.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve journal", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject journal", icon: Ban },
    ];
  }
  if (journal.status === "Approved") {
    return [{ action: "post", status: "Posted", label: "Post journal", icon: Save }];
  }
  if (journal.status === "Rejected") {
    return [
      { action: "return-draft", status: "Draft", label: "Return journal to Draft", icon: Unlock },
      { action: "void", status: "Voided", label: "Void journal", icon: Archive },
    ];
  }
  return [];
}

function journalActionTitle(action) {
  const titles = {
    submit: "Submit Journal",
    approve: "Approve Journal",
    reject: "Reject Journal",
    post: "Post Journal",
    void: "Void Journal",
    "return-draft": "Return Journal to Draft",
  };
  return titles[action] ?? "Journal Action";
}

function ChartAccountModal({
  busy,
  errors,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewAccount = preview?.preview?.account;

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Chart of Accounts</span>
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
              {modal.account.account_code} from {modal.account.status} to {modal.targetStatus}
            </strong>
            <p>
              Status changes are previewed first and only persist after confirmed commit. Blocked and Retired accounts are never postable.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {modal.targetStatus === "Retired" && (
              <label className="form-field">
                <span>Retired date</span>
                <input
                  onChange={(event) => onFormChange("retired_date", event.target.value)}
                  type="date"
                  value={form.retired_date}
                />
              </label>
            )}
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Account code</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("account_code", event.target.value)}
                value={form.account_code}
              />
            </label>
            <label className="form-field">
              <span>Account name</span>
              <input
                onChange={(event) => onFormChange("account_name", event.target.value)}
                value={form.account_name}
              />
            </label>
            <label className="form-field">
              <span>Account type</span>
              <select
                onChange={(event) => onFormChange("account_type", event.target.value)}
                value={form.account_type}
              >
                {chartAccountTypes.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Normal balance</span>
              <select
                onChange={(event) => onFormChange("normal_balance", event.target.value)}
                value={form.normal_balance}
              >
                {normalBalances.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Parent account code</span>
              <input
                onChange={(event) => onFormChange("parent_account_code", event.target.value)}
                placeholder="Optional"
                value={form.parent_account_code}
              />
            </label>
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select
                  onChange={(event) => onFormChange("status", event.target.value)}
                  value={form.status}
                >
                  {chartAccountStatuses.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Effective date</span>
              <input
                onChange={(event) => onFormChange("effective_date", event.target.value)}
                type="date"
                value={form.effective_date}
              />
            </label>
            <label className="form-field">
              <span>Retired date</span>
              <input
                onChange={(event) => onFormChange("retired_date", event.target.value)}
                type="date"
                value={form.retired_date}
              />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            <label className="checkbox-field">
              <input
                checked={Boolean(form.is_posting_account)}
                onChange={(event) => onFormChange("is_posting_account", event.target.checked)}
                type="checkbox"
              />
              <span>Posting account</span>
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewAccount && (
          <div className="preview-summary">
            <div>
              <span>Account</span>
              <strong>
                {previewAccount.account_code} - {previewAccount.account_name}
              </strong>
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
              <span>Posting</span>
              <strong>{preview.preview.postable_after_commit ? "Yes" : "No"}</strong>
            </div>
            <div>
              <span>Impact</span>
              <strong>{preview.impact_summary.audit_event === "will_append_on_commit" ? "Audit event ready" : "No write"}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function FiscalPeriodModal({
  busy,
  errors,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewPeriod = preview?.preview?.period;

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Fiscal Periods</span>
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
              {modal.period.period_name} from {modal.period.status} to {modal.targetStatus}
            </strong>
            <p>
              Fiscal-period status changes are previewed before commit. Closed periods require an explicit reopen action before returning to Open.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Fiscal year</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("fiscal_year", event.target.value)}
                value={form.fiscal_year}
              />
            </label>
            <label className="form-field">
              <span>Period number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("period_number", event.target.value)}
                value={form.period_number}
              />
            </label>
            <label className="form-field">
              <span>Period name</span>
              <input
                onChange={(event) => onFormChange("period_name", event.target.value)}
                value={form.period_name}
              />
            </label>
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select
                  onChange={(event) => onFormChange("status", event.target.value)}
                  value={form.status}
                >
                  {fiscalPeriodStatuses.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Start date</span>
              <input
                onChange={(event) => onFormChange("start_date", event.target.value)}
                type="date"
                value={form.start_date}
              />
            </label>
            <label className="form-field">
              <span>End date</span>
              <input
                onChange={(event) => onFormChange("end_date", event.target.value)}
                type="date"
                value={form.end_date}
              />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            <label className="checkbox-field">
              <input
                checked={Boolean(form.is_adjustment_period)}
                onChange={(event) => onFormChange("is_adjustment_period", event.target.checked)}
                type="checkbox"
              />
              <span>Adjustment period</span>
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewPeriod && (
          <div className="preview-summary">
            <div>
              <span>Period</span>
              <strong>
                FY{previewPeriod.fiscal_year} P{previewPeriod.period_number}
              </strong>
            </div>
            <div>
              <span>Date range</span>
              <strong>
                {previewPeriod.start_date} to {previewPeriod.end_date}
              </strong>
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
              <span>Posting</span>
              <strong>{preview.preview.posting_allowed_after_commit ? "Allowed" : "Blocked"}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function JournalEntryModal({
  accounts,
  busy,
  errors,
  fiscalPeriods,
  form,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewJournal = preview?.preview?.journal;
  const previewLines = preview?.preview?.lines ?? [];
  const totals = journalTotals(form.lines);
  const balanceDifference = totals.debit - totals.credit;
  const isBalanced = Math.abs(balanceDifference) < 0.005 && totals.debit > 0;
  const accountOptions = accounts.filter(
    (account) => account.status === "Active" && account.is_posting_account,
  );
  const periodOptions = fiscalPeriods.filter((period) => period.status === "Open");

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Journal Entries</span>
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
              {modal.journal.journal_number} from {modal.journal.status} to {modal.targetStatus}
            </strong>
            <p>
              Journal actions are previewed before commit. Posting rechecks fiscal-period eligibility before the journal is locked.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            <label className="form-field">
              <span>Reason</span>
              <input
                onChange={(event) => onFormChange("reason", event.target.value)}
                placeholder="Optional"
                value={form.reason}
              />
            </label>
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Journal number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("journal_number", event.target.value)}
                  value={form.journal_number}
                />
              </label>
              <label className="form-field">
                <span>Journal date</span>
                <input
                  onChange={(event) => onFormChange("journal_date", event.target.value)}
                  type="date"
                  value={form.journal_date}
                />
              </label>
              <label className="form-field">
                <span>Posting date</span>
                <input
                  onChange={(event) => onFormChange("posting_date", event.target.value)}
                  type="date"
                  value={form.posting_date}
                />
              </label>
              <label className="form-field">
                <span>Fiscal period</span>
                <select
                  onChange={(event) => onFormChange("period_id", event.target.value)}
                  value={form.period_id}
                >
                  <option value="">Select open period</option>
                  {periodOptions.map((period) => (
                    <option key={period.period_id} value={period.period_id}>
                      FY{period.fiscal_year} P{period.period_number} - {period.period_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Source</span>
                <input
                  onChange={(event) => onFormChange("source", event.target.value)}
                  value={form.source}
                />
              </label>
              <label className="form-field">
                <span>Actor</span>
                <input
                  onChange={(event) => onFormChange("actor", event.target.value)}
                  type="email"
                  value={form.actor}
                />
              </label>
              <label className="form-field span-2">
                <span>Description</span>
                <input
                  onChange={(event) => onFormChange("description", event.target.value)}
                  value={form.description}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Lines</span>
                  <strong>Debit and credit must balance before commit</strong>
                </div>
                <button className="control-button compact" disabled={busy} onClick={onAddLine} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              <div className="journal-line-grid header" aria-hidden="true">
                <span>Account</span>
                <span>Department</span>
                <span>Project</span>
                <span>Debit</span>
                <span>Credit</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="journal-line-grid" key={`journal-line-${index + 1}`}>
                  <select
                    aria-label={`Line ${index + 1} account`}
                    onChange={(event) => onLineChange(index, "account_code", event.target.value)}
                    value={line.account_code}
                  >
                    <option value="">Account</option>
                    {accountOptions.map((account) => (
                      <option key={account.account_id} value={account.account_code}>
                        {account.account_code} - {account.account_name}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`Line ${index + 1} department`}
                    onChange={(event) => onLineChange(index, "department", event.target.value)}
                    value={line.department}
                  />
                  <input
                    aria-label={`Line ${index + 1} project`}
                    onChange={(event) => onLineChange(index, "project", event.target.value)}
                    value={line.project}
                  />
                  <input
                    aria-label={`Line ${index + 1} debit`}
                    min="0"
                    onChange={(event) => onLineChange(index, "debit", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.debit}
                  />
                  <input
                    aria-label={`Line ${index + 1} credit`}
                    min="0"
                    onChange={(event) => onLineChange(index, "credit", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.credit}
                  />
                  <input
                    aria-label={`Line ${index + 1} memo`}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy || form.lines.length <= 2}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className={isBalanced ? "journal-totals balanced" : "journal-totals out-of-balance"}>
              <div>
                <span>Debit total</span>
                <strong>{formatMoney(totals.debit)}</strong>
              </div>
              <div>
                <span>Credit total</span>
                <strong>{formatMoney(totals.credit)}</strong>
              </div>
              <div>
                <span>Balance</span>
                <strong>{isBalanced ? "Balanced" : `${formatMoney(Math.abs(balanceDifference))} out`}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewJournal && (
          <div className="preview-summary">
            <div>
              <span>Journal</span>
              <strong>{previewJournal.journal_number}</strong>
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
              <span>Total</span>
              <strong>{formatMoney(previewJournal.total_debit)}</strong>
            </div>
            <div>
              <span>Lines</span>
              <strong>{formatNumber(previewLines.length)}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}
