import { CircleDollarSign, ClipboardCheck, ClipboardList, Eye, Lock, Play, RefreshCw, Save, ShieldCheck } from "lucide-react";

const emptyFinancialCloseDashboard = {
  status: "ok",
  periods: [],
  runs: [],
  latest_run: null,
  latest_results: [],
  summary: {
    run_count: 0,
    ready_count: 0,
    blocked_count: 0,
    soft_closed_count: 0,
    closed_count: 0,
    latest_hard_blockers: 0,
    latest_warnings: 0,
    latest_passes: 0,
  },
  generated_at: "",
};

const arAgingBuckets = ["Current", "1-30", "31-60", "61-90", "Over 90"];
const apPaymentStatuses = ["Not Scheduled", "Payment Scheduled", "Paid"];
const bankAccountStatuses = ["Draft", "Active", "Inactive", "Closed"];
const cashFlowSections = ["Operating Activities", "Investing Activities", "Financing Activities", "Unclassified Cash Activity"];
const chartAccountTypes = ["Asset", "Liability", "Equity", "Revenue", "Expense"];
const customerCurrencies = ["USD", "CAD", "EUR", "GBP", "JPY"];
const customerStatuses = ["Draft", "Active", "Credit Hold", "Blocked", "Inactive"];
const fixedAssetDepreciationMethods = ["Straight Line", "None"];
const fixedAssetDisposalMethods = ["Sale", "Scrap", "Donation", "Retirement", "Trade-In", "Loss/Theft", "Other"];
const fixedAssetLifecycleStatuses = ["Draft", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"];
const fixedAssetStatuses = ["Draft", "Active", "Impaired", "Retired", "Disposed"];
const fixedAssetTypes = ["Equipment", "Vehicle", "Furniture", "Building", "Leasehold Improvement", "Software", "Other"];
const itemTypes = ["Inventory", "Non-Inventory", "Service", "Consumable"];
const itemValuationMethods = ["Standard Cost", "Average Cost", "FIFO"];
const journalEntryStatuses = ["Draft", "Pending Approval", "Approved", "Rejected", "Posted", "Voided"];
const vendorCurrencies = ["USD", "CAD", "EUR", "GBP", "JPY"];
const vendorStatuses = ["Draft", "Active", "On Hold", "Blocked", "Inactive"];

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
export function FinancialReportingPage({
  apAgingError,
  apAgingFilters,
  apAgingLoading,
  apAgingReport,
  arAgingError,
  arAgingFilters,
  arAgingLoading,
  arAgingReport,
  customerBalanceError,
  customerBalanceFilters,
  customerBalanceLoading,
  customerBalanceReport,
  fixedAssetDisposalError,
  fixedAssetDisposalFilters,
  fixedAssetDisposalLoading,
  fixedAssetDisposalReport,
  fixedAssetForecastError,
  fixedAssetForecastFilters,
  fixedAssetForecastLoading,
  fixedAssetForecastReport,
  fixedAssetRegisterError,
  fixedAssetRegisterFilters,
  fixedAssetRegisterLoading,
  fixedAssetRegisterReport,
  financialCloseBusy,
  financialCloseDashboard,
  financialCloseError,
  financialCloseErrors,
  financialCloseForm,
  financialCloseLoading,
  financialClosePreview,
  glDetailError,
  glDetailFilters,
  glDetailLoading,
  glDetailReport,
  incomeStatementError,
  incomeStatementFilters,
  incomeStatementLoading,
  incomeStatementReport,
  inventoryValuationError,
  inventoryValuationFilters,
  inventoryValuationLoading,
  inventoryValuationReport,
  journalRegisterError,
  journalRegisterFilters,
  journalRegisterLoading,
  journalRegisterReport,
  balanceSheetError,
  balanceSheetFilters,
  balanceSheetLoading,
  balanceSheetReport,
  cashFlowStatementError,
  cashFlowStatementFilters,
  cashFlowStatementLoading,
  cashFlowStatementReport,
  cashPositionError,
  cashPositionFilters,
  cashPositionLoading,
  cashPositionReport,
  onApAgingFilterChange,
  onApAgingReset,
  onApAgingRun,
  onArAgingFilterChange,
  onArAgingReset,
  onArAgingRun,
  onCustomerBalanceFilterChange,
  onCustomerBalanceReset,
  onCustomerBalanceRun,
  onFixedAssetDisposalFilterChange,
  onFixedAssetDisposalReset,
  onFixedAssetDisposalRun,
  onFixedAssetForecastFilterChange,
  onFixedAssetForecastReset,
  onFixedAssetForecastRun,
  onFixedAssetRegisterFilterChange,
  onFixedAssetRegisterReset,
  onFixedAssetRegisterRun,
  onFinancialCloseCommit,
  onFinancialCloseFormChange,
  onFinancialClosePreview,
  onFinancialCloseRefresh,
  onGlDetailFilterChange,
  onGlDetailReset,
  onGlDetailRun,
  onIncomeStatementFilterChange,
  onIncomeStatementReset,
  onIncomeStatementRun,
  onInventoryValuationFilterChange,
  onInventoryValuationReset,
  onInventoryValuationRun,
  onJournalRegisterFilterChange,
  onJournalRegisterReset,
  onJournalRegisterRun,
  onBalanceSheetFilterChange,
  onBalanceSheetReset,
  onBalanceSheetRun,
  onCashFlowStatementFilterChange,
  onCashFlowStatementReset,
  onCashFlowStatementRun,
  onCashPositionFilterChange,
  onCashPositionReset,
  onCashPositionRun,
  onOpenBudgetManagement,
  onOpenForecastManagement,
  onOpenCashManagement,
  onOpenSubledgerPosting,
  onOpenAdministration,
  onTrialBalanceFilterChange,
  onTrialBalanceReset,
  onTrialBalanceRun,
  onVendorBalanceFilterChange,
  onVendorBalanceReset,
  onVendorBalanceRun,
  trialBalanceError,
  trialBalanceFilters,
  trialBalanceLoading,
  trialBalanceReport,
  vendorBalanceError,
  vendorBalanceFilters,
  vendorBalanceLoading,
  vendorBalanceReport,
}) {
  const trialRows = trialBalanceReport?.rows ?? [];
  const glDetailRows = glDetailReport?.rows ?? [];
  const journalRegisterRows = journalRegisterReport?.rows ?? [];
  const incomeStatementRows = incomeStatementReport?.rows ?? [];
  const balanceSheetRows = balanceSheetReport?.rows ?? [];
  const cashFlowRows = cashFlowStatementReport?.rows ?? [];
  const cashPositionRows = cashPositionReport?.rows ?? [];
  const valuationRows = inventoryValuationReport?.rows ?? [];
  const apAgingRows = apAgingReport?.rows ?? [];
  const arAgingRows = arAgingReport?.rows ?? [];
  const customerBalanceRows = customerBalanceReport?.rows ?? [];
  const vendorBalanceRows = vendorBalanceReport?.rows ?? [];
  const fixedAssetRegisterRows = fixedAssetRegisterReport?.rows ?? [];
  const fixedAssetForecastRows = fixedAssetForecastReport?.rows ?? [];
  const fixedAssetDisposalRows = fixedAssetDisposalReport?.rows ?? [];
  const closeSummary = financialCloseDashboard?.summary ?? emptyFinancialCloseDashboard.summary;
  const closeLatestRun = financialCloseDashboard?.latest_run;
  const closeLatestResults = financialClosePreview?.preview?.check_results ?? financialCloseDashboard?.latest_results ?? [];
  const closePreviewRun = financialClosePreview?.preview?.run ?? closeLatestRun;
  const closeHardBlockers = Number(closePreviewRun?.hard_blocker_count ?? closeSummary.latest_hard_blockers ?? 0);
  const closeWarnings = Number(closePreviewRun?.warning_count ?? closeSummary.latest_warnings ?? 0);
  const closePasses = Number(closePreviewRun?.passed_check_count ?? closeSummary.latest_passes ?? 0);
  const closeReadiness = closePreviewRun?.readiness_status ?? "Not Run";
  const balanceTone = trialBalanceReport?.is_balanced ? "green" : "red";
  const glDetailTone = glDetailReport?.is_balanced ? "green" : "red";
  const balanceSheetTone = balanceSheetReport?.is_balanced ? "green" : "red";
  const cashFlowTone = cashFlowStatementReport?.is_reconciled ? "green" : "red";
  const missingCostCount = Number(inventoryValuationReport?.missing_cost_count || 0);
  const apAgingMultiCurrency = (apAgingReport?.totals_by_currency?.length ?? 0) > 1;
  const arAgingMultiCurrency = (arAgingReport?.totals_by_currency?.length ?? 0) > 1;
  const customerBalanceMultiCurrency = (customerBalanceReport?.totals_by_currency?.length ?? 0) > 1;
  const vendorBalanceMultiCurrency = (vendorBalanceReport?.totals_by_currency?.length ?? 0) > 1;

  return (
    <>
      <section className="status-strip compact" aria-label="Financial report status">
        <Metric label="Trial rows" value={formatNumber(trialBalanceReport?.row_count ?? trialRows.length)} tone="teal" />
        <Metric label="Balance" value={trialBalanceReport?.is_balanced ? "Balanced" : "Out"} tone={balanceTone} />
        <Metric label="GL detail" value={formatNumber(glDetailReport?.row_count ?? glDetailRows.length)} tone="teal" />
        <Metric label="GL basis" value={glDetailReport?.is_balanced ? "Balanced" : "Out"} tone={glDetailTone} />
        <Metric label="Register" value={formatNumber(journalRegisterReport?.journal_count ?? journalRegisterRows.length)} tone="teal" />
        <Metric label="Posted journals" value={formatNumber(journalRegisterReport?.posted_journal_count)} tone="green" />
        <Metric label="Net income" value={formatMoney(incomeStatementReport?.net_income)} tone="green" />
        <Metric label="Assets" value={formatMoney(balanceSheetReport?.total_assets)} tone="teal" />
        <Metric label="BS status" value={balanceSheetReport?.is_balanced ? "Balanced" : "Out"} tone={balanceSheetTone} />
        <Metric label="Cash flow" value={formatMoney(cashFlowStatementReport?.net_change_in_cash)} tone="green" />
        <Metric label="Cash recon" value={cashFlowStatementReport?.is_reconciled ? "Reconciled" : "Out"} tone={cashFlowTone} />
        <Metric label="Cash position" value={formatMoney(cashPositionReport?.total_cash_balance)} tone="green" />
        <Metric label="Bank accounts" value={formatNumber(cashPositionReport?.account_count)} tone="teal" />
        <Metric label="Value rows" value={formatNumber(inventoryValuationReport?.row_count ?? valuationRows.length)} tone="teal" />
        <Metric label="Inventory value" value={formatMoney(inventoryValuationReport?.total_inventory_value)} tone="green" />
        <Metric label="AP aging rows" value={formatNumber(apAgingReport?.row_count ?? apAgingRows.length)} tone="teal" />
        <Metric label="Open AP" value={apAgingMultiCurrency ? "Grouped" : formatMoney(apAgingReport?.total_open_amount)} tone="violet" />
        <Metric label="Vendors" value={formatNumber(vendorBalanceReport?.vendor_count)} tone="teal" />
        <Metric
          label="Net AP"
          value={vendorBalanceMultiCurrency ? "Grouped" : formatMoney(vendorBalanceReport?.total_net_payable_balance)}
          tone="green"
        />
        <Metric label="AR aging rows" value={formatNumber(arAgingReport?.row_count ?? arAgingRows.length)} tone="teal" />
        <Metric label="Open AR" value={arAgingMultiCurrency ? "Grouped" : formatMoney(arAgingReport?.total_open_amount)} tone="violet" />
        <Metric label="Customers" value={formatNumber(customerBalanceReport?.customer_count)} tone="teal" />
        <Metric
          label="Net AR"
          value={customerBalanceMultiCurrency ? "Grouped" : formatMoney(customerBalanceReport?.total_net_balance)}
          tone="green"
        />
        <Metric label="FA assets" value={formatNumber(fixedAssetRegisterReport?.asset_count)} tone="teal" />
        <Metric label="FA NBV" value={formatMoney(fixedAssetRegisterReport?.total_net_book_value)} tone="green" />
        <Metric label="FA forecast" value={formatMoney(fixedAssetForecastReport?.total_forecast_depreciation_amount)} tone="violet" />
        <Metric label="Disposals" value={formatNumber(fixedAssetDisposalReport?.disposal_count)} tone="amber" />
        <Metric label="Missing costs" value={formatNumber(missingCostCount)} tone={missingCostCount ? "amber" : "green"} />
        <Metric label="Close readiness" value={closeReadiness} tone={closeHardBlockers ? "red" : closeWarnings ? "amber" : "green"} />
        <Metric label="Close runs" value={formatNumber(closeSummary.run_count)} tone="teal" />
      </section>

      <section className="content-grid">
        <Panel
          title="Financial Close Dashboard"
          meta={financialCloseLoading ? "loading" : financialCloseDashboard?.generated_at || "not run"}
          wide
        >
          <FinancialCloseDashboardPanel
            busy={financialCloseBusy}
            dashboard={financialCloseDashboard}
            error={financialCloseError}
            errors={financialCloseErrors}
            form={financialCloseForm}
            hardBlockers={closeHardBlockers}
            latestResults={closeLatestResults}
            loading={financialCloseLoading}
            onCommit={onFinancialCloseCommit}
            onFormChange={onFinancialCloseFormChange}
            onOpenBudgetManagement={onOpenBudgetManagement}
            onOpenForecastManagement={onOpenForecastManagement}
            onOpenCashManagement={onOpenCashManagement}
            onOpenSubledgerPosting={onOpenSubledgerPosting}
            onOpenAdministration={onOpenAdministration}
            onPreview={onFinancialClosePreview}
            onRefresh={onFinancialCloseRefresh}
            passes={closePasses}
            preview={financialClosePreview}
            run={closePreviewRun}
            warnings={closeWarnings}
          />
        </Panel>

        <Panel title="Close Controls" meta="ERP-09 active">
          <ReadinessCards
            cards={[
              ["GL", "Checked", "Period, Trial Balance, approved unposted journals, pending journals, and void exclusion are evaluated."],
              ["AP/AR", "Checked", "Invoice matching, approvals, posting status, payment runs, draft cash, and open receivables are surfaced."],
              ["Inventory/FA", "Checked", "Valuation, disposal, depreciation, and Subledger Posting links are reviewed."],
              ["Audit", "Appending", "Readiness, Soft Close, and Final Close commits append Financial Close operation events."],
              ["Statements", "Available", "Income Statement, Balance Sheet, and Cash Flow reports below use posted GL activity and close-period basis notes."],
            ]}
          />
        </Panel>

        <Panel title="Income Statement" meta={incomeStatementLoading ? "loading" : incomeStatementReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Summarizes posted revenue and expense activity for the selected period or date range, with fiscal year-to-date amounts.
            </p>
            <div className="table-actions">
              <button className="control-button compact" onClick={onOpenBudgetManagement} type="button">
                <ClipboardCheck size={16} />
                <span>Budget vs Actual</span>
              </button>
              <button className="control-button compact" onClick={onOpenForecastManagement} type="button">
                <ClipboardList size={16} />
                <span>Forecasts</span>
              </button>
              <button className="control-button compact" disabled={incomeStatementLoading} onClick={onIncomeStatementReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={incomeStatementLoading} onClick={onIncomeStatementRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <FinancialStatementFilters
            filters={incomeStatementFilters}
            loading={incomeStatementLoading}
            onFilterChange={onIncomeStatementFilterChange}
            showAsOfDate={false}
          />

          {incomeStatementError && (
            <ValidationErrors
              errors={[{ field: "income_statement", code: "load_failed", message: incomeStatementError }]}
            />
          )}

          <StatementBasisNote report={incomeStatementReport} />
          <IncomeStatementTotals report={incomeStatementReport} />

          {incomeStatementRows.length ? (
            <IncomeStatementTable rows={incomeStatementRows} />
          ) : (
            <div className="empty-state tall">
              No posted revenue or expense activity matches the current filters. Posted General Ledger journal lines will appear here when available.
            </div>
          )}
        </Panel>

        <Panel title="Balance Sheet" meta={balanceSheetLoading ? "loading" : balanceSheetReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Presents cumulative asset, liability, and equity balances through the selected as-of date or fiscal period cutoff.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={balanceSheetLoading} onClick={onBalanceSheetReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={balanceSheetLoading} onClick={onBalanceSheetRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <FinancialStatementFilters
            filters={balanceSheetFilters}
            loading={balanceSheetLoading}
            onFilterChange={onBalanceSheetFilterChange}
            showAsOfDate
          />

          {balanceSheetError && (
            <ValidationErrors errors={[{ field: "balance_sheet", code: "load_failed", message: balanceSheetError }]} />
          )}

          <StatementBasisNote report={balanceSheetReport} />
          <BalanceSheetTotals report={balanceSheetReport} />

          {balanceSheetRows.length ? (
            <BalanceSheetTable rows={balanceSheetRows} />
          ) : (
            <div className="empty-state tall">
              No posted balance sheet activity matches the current filters. Asset, liability, and equity journal lines will appear here after posting.
            </div>
          )}
        </Panel>

        <Panel title="Cash Flow Statement" meta={cashFlowStatementLoading ? "loading" : cashFlowStatementReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Reconciles beginning cash, period cash activity, and ending cash using posted General Ledger cash-account lines and configurable statement mappings.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cashFlowStatementLoading} onClick={onCashFlowStatementReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={cashFlowStatementLoading} onClick={onCashFlowStatementRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <CashFlowStatementFilters
            filters={cashFlowStatementFilters}
            loading={cashFlowStatementLoading}
            onFilterChange={onCashFlowStatementFilterChange}
          />

          {cashFlowStatementError && (
            <ValidationErrors errors={[{ field: "cash_flow_statement", code: "load_failed", message: cashFlowStatementError }]} />
          )}

          <StatementBasisNote report={cashFlowStatementReport} />
          <CashFlowMappingNote report={cashFlowStatementReport} />
          <CashFlowStatementTotals report={cashFlowStatementReport} />

          {cashFlowRows.length ? (
            <CashFlowStatementTable rows={cashFlowRows} />
          ) : (
            <div className="empty-state tall">
              No posted cash-account activity matches the current filters. Configure cash accounts or post General Ledger activity to populate this statement.
            </div>
          )}
        </Panel>

        <Panel title="Cash Position" meta={cashPositionLoading ? "loading" : cashPositionReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Reads Cash Management bank accounts and Posted cash ledger entries to show book cash by bank account. Bank Reconciliation Status is maintained in Cash Management.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cashPositionLoading} onClick={onCashPositionReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact" disabled={cashPositionLoading} onClick={onOpenCashManagement} type="button">
                <CircleDollarSign size={16} />
                <span>Open Cash Management</span>
              </button>
              <button className="control-button compact primary" disabled={cashPositionLoading} onClick={onCashPositionRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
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
              <span>Bank code</span>
              <input
                onChange={(event) => onCashPositionFilterChange("bank_account_code", event.target.value)}
                value={cashPositionFilters.bank_account_code}
              />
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

          {cashPositionError && (
            <ValidationErrors errors={[{ field: "cash_position", code: "load_failed", message: cashPositionError }]} />
          )}

          <div className="status-strip compact" aria-label="Financial Reporting Cash Position totals">
            <Metric label="Opening" value={formatMoney(cashPositionReport?.total_opening_balance)} tone="teal" />
            <Metric label="Inflows" value={formatMoney(cashPositionReport?.total_inflows)} tone="green" />
            <Metric label="Outflows" value={formatMoney(cashPositionReport?.total_outflows)} tone="amber" />
            <Metric label="Cash balance" value={formatMoney(cashPositionReport?.total_cash_balance)} tone="green" />
          </div>

          {cashPositionRows.length ? (
            <CashPositionTable rows={cashPositionRows} />
          ) : (
            <div className="empty-state tall">
              No Cash Management bank-account activity matches the current filters. Create bank accounts or post cash ledger entries to populate this report.
            </div>
          )}
          <div className="status-detail">
            <strong>Use Cash Management to compare this book cash to submitted bank statement balances and posted reconciliation evidence.</strong>
            <button className="control-button compact" onClick={onOpenCashManagement} type="button">
              <ShieldCheck size={16} />
              <span>Open Reconciliation</span>
            </button>
          </div>
        </Panel>

        <Panel title="Trial Balance" meta={trialBalanceLoading ? "loading" : trialBalanceReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Aggregates posted General Ledger journal lines by account. Draft, approval, rejected, and voided journals are excluded.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={trialBalanceLoading} onClick={onTrialBalanceReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={trialBalanceLoading} onClick={onTrialBalanceRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <TrialBalanceFilters
            filters={trialBalanceFilters}
            loading={trialBalanceLoading}
            onFilterChange={onTrialBalanceFilterChange}
          />

          {trialBalanceError && (
            <ValidationErrors
              errors={[{ field: "trial_balance", code: "load_failed", message: trialBalanceError }]}
            />
          )}

          <TrialBalanceTotals report={trialBalanceReport} />

          {trialRows.length ? (
            <TrialBalanceTable rows={trialRows} />
          ) : (
            <div className="empty-state tall">
              No posted journal activity matches the current filters. Posted journal entries will appear here after the General Ledger workflow posts them.
            </div>
          )}
        </Panel>

        <Panel title="GL Detail" meta={glDetailLoading ? "loading" : glDetailReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Lists General Ledger journal lines by posting date. Posted journals are the default basis; unposted rows can be included for operational review.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={glDetailLoading} onClick={onGlDetailReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={glDetailLoading} onClick={onGlDetailRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <GlDetailFilters
            filters={glDetailFilters}
            loading={glDetailLoading}
            onFilterChange={onGlDetailFilterChange}
          />

          {glDetailError && (
            <ValidationErrors errors={[{ field: "gl_detail", code: "load_failed", message: glDetailError }]} />
          )}

          {glDetailReport?.report_basis === "posted_and_unposted_journals" && (
            <div className="warning-note">
              This run includes unposted journals. Use the Journal Status column to separate operational rows from posted ledger activity.
            </div>
          )}

          <GlDetailTotals report={glDetailReport} />

          {glDetailRows.length ? (
            <GlDetailTable rows={glDetailRows} />
          ) : (
            <div className="empty-state tall">
              No General Ledger detail rows match the current filters. Posted journal lines appear here by default after journals are posted.
            </div>
          )}
        </Panel>

        <Panel
          title="Journal Register"
          meta={journalRegisterLoading ? "loading" : journalRegisterReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Lists journal documents across Draft, approval, Posted, Rejected, and Voided states with totals and lifecycle actors.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={journalRegisterLoading}
                onClick={onJournalRegisterReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={journalRegisterLoading}
                onClick={onJournalRegisterRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <JournalRegisterFilters
            filters={journalRegisterFilters}
            loading={journalRegisterLoading}
            onFilterChange={onJournalRegisterFilterChange}
          />

          {journalRegisterError && (
            <ValidationErrors
              errors={[{ field: "journal_register", code: "load_failed", message: journalRegisterError }]}
            />
          )}

          <JournalRegisterTotals report={journalRegisterReport} />

          {journalRegisterRows.length ? (
            <JournalRegisterTable rows={journalRegisterRows} />
          ) : (
            <div className="empty-state tall">
              No journal documents match the current filters. Draft through Voided journals appear here as the journal workflow creates them.
            </div>
          )}
        </Panel>

        <Panel title="Inventory Valuation" meta={inventoryValuationLoading ? "loading" : inventoryValuationReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Values tracked inventory by item and warehouse from Posted inventory transactions, using Item Master Standard Cost.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={inventoryValuationLoading} onClick={onInventoryValuationReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={inventoryValuationLoading} onClick={onInventoryValuationRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <InventoryValuationFilters
            filters={inventoryValuationFilters}
            loading={inventoryValuationLoading}
            onFilterChange={onInventoryValuationFilterChange}
          />

          {inventoryValuationError && (
            <ValidationErrors
              errors={[{ field: "inventory_valuation", code: "load_failed", message: inventoryValuationError }]}
            />
          )}

          {missingCostCount > 0 && (
            <div className="warning-note">
              {formatNumber(missingCostCount)} valuation {missingCostCount === 1 ? "row is" : "rows are"} missing Standard Cost and are valued at 0.00.
            </div>
          )}

          <InventoryValuationTotals report={inventoryValuationReport} />

          {valuationRows.length ? (
            <InventoryValuationTable rows={valuationRows} />
          ) : (
            <div className="empty-state tall">
              No posted tracked inventory quantity matches the current filters. Posted inventory transactions and cycle-count adjustments will appear here.
            </div>
          )}
        </Panel>

        <Panel title="AP Aging" meta={apAgingLoading ? "loading" : apAgingReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Ages Posted AP invoices by due date and open payable balance. Draft, match, approval, rejected, and voided invoices are excluded.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={apAgingLoading} onClick={onApAgingReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={apAgingLoading} onClick={onApAgingRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <ApAgingFilters
            filters={apAgingFilters}
            loading={apAgingLoading}
            onFilterChange={onApAgingFilterChange}
          />

          {apAgingError && <ValidationErrors errors={[{ field: "ap_aging", code: "load_failed", message: apAgingError }]} />}

          <ApAgingTotals report={apAgingReport} />

          {apAgingRows.length ? (
            <ApAgingTable rows={apAgingRows} />
          ) : (
            <div className="empty-state tall">
              No open Posted AP invoices match the current filters. Posted supplier invoices and payment run updates will appear here.
            </div>
          )}
        </Panel>

        <Panel
          title="Vendor Balances"
          meta={vendorBalanceLoading ? "loading" : vendorBalanceReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Aggregates vendor open payables, current and past-due exposure, scheduled payments, and vendor eligibility by currency.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={vendorBalanceLoading}
                onClick={onVendorBalanceReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={vendorBalanceLoading}
                onClick={onVendorBalanceRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <VendorBalanceFilters
            filters={vendorBalanceFilters}
            loading={vendorBalanceLoading}
            onFilterChange={onVendorBalanceFilterChange}
          />

          {vendorBalanceError && (
            <ValidationErrors
              errors={[{ field: "vendor_balances", code: "load_failed", message: vendorBalanceError }]}
            />
          )}

          <VendorBalanceTotals report={vendorBalanceReport} />

          {vendorBalanceRows.length ? (
            <VendorBalanceTable rows={vendorBalanceRows} />
          ) : (
            <div className="empty-state tall">
              No vendor payable balances match the current filters. Vendor balances appear after AP invoices are posted.
            </div>
          )}
        </Panel>

        <Panel title="AR Aging" meta={arAgingLoading ? "loading" : arAgingReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Ages Posted AR invoices by due date and current open amount. Draft, approval, rejected, and voided invoices are excluded.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={arAgingLoading} onClick={onArAgingReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={arAgingLoading} onClick={onArAgingRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <ArAgingFilters
            filters={arAgingFilters}
            loading={arAgingLoading}
            onFilterChange={onArAgingFilterChange}
          />

          {arAgingError && (
            <ValidationErrors errors={[{ field: "ar_aging", code: "load_failed", message: arAgingError }]} />
          )}

          <ArAgingTotals report={arAgingReport} />

          {arAgingRows.length ? (
            <ArAgingTable rows={arAgingRows} />
          ) : (
            <div className="empty-state tall">
              No open Posted AR invoices match the current filters. Posted invoices with open balances will appear here after AR invoice and cash receipt workflows update balances.
            </div>
          )}
        </Panel>

        <Panel
          title="Customer Balances"
          meta={customerBalanceLoading ? "loading" : customerBalanceReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Aggregates customer open receivables, current and past-due exposure, credit hold status, and unapplied cash visibility.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={customerBalanceLoading}
                onClick={onCustomerBalanceReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={customerBalanceLoading}
                onClick={onCustomerBalanceRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <CustomerBalanceFilters
            filters={customerBalanceFilters}
            loading={customerBalanceLoading}
            onFilterChange={onCustomerBalanceFilterChange}
          />

          {customerBalanceError && (
            <ValidationErrors
              errors={[{ field: "customer_balances", code: "load_failed", message: customerBalanceError }]}
            />
          )}

          <CustomerBalanceTotals report={customerBalanceReport} />

          {customerBalanceRows.length ? (
            <CustomerBalanceTable rows={customerBalanceRows} />
          ) : (
            <div className="empty-state tall">
              No customer balances match the current filters. Posted AR invoices and unapplied Posted cash receipts will appear here when available.
            </div>
          )}
        </Panel>

        <Panel
          title="Fixed Asset Register"
          meta={fixedAssetRegisterLoading ? "loading" : fixedAssetRegisterReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Lists committed fixed asset register records with current book values, latest transfer date, and disposal context.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={fixedAssetRegisterLoading}
                onClick={onFixedAssetRegisterReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={fixedAssetRegisterLoading}
                onClick={onFixedAssetRegisterRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <FixedAssetRegisterFilters
            filters={fixedAssetRegisterFilters}
            loading={fixedAssetRegisterLoading}
            onFilterChange={onFixedAssetRegisterFilterChange}
          />

          {fixedAssetRegisterError && (
            <ValidationErrors
              errors={[{ field: "fixed_asset_register", code: "load_failed", message: fixedAssetRegisterError }]}
            />
          )}

          <FixedAssetRegisterTotals report={fixedAssetRegisterReport} />

          {fixedAssetRegisterRows.length ? (
            <FixedAssetRegisterReportTable rows={fixedAssetRegisterRows} />
          ) : (
            <div className="empty-state tall">
              No fixed assets match the current filters. Capitalized assets appear by default; disposed and retired assets can be included with filters.
            </div>
          )}
        </Panel>

        <Panel
          title="Depreciation Forecast"
          meta={fixedAssetForecastLoading ? "loading" : fixedAssetForecastReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Forecasts remaining straight-line depreciation from committed fixed asset book values without creating schedules.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={fixedAssetForecastLoading}
                onClick={onFixedAssetForecastReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={fixedAssetForecastLoading}
                onClick={onFixedAssetForecastRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <FixedAssetForecastFilters
            filters={fixedAssetForecastFilters}
            loading={fixedAssetForecastLoading}
            onFilterChange={onFixedAssetForecastFilterChange}
          />

          {fixedAssetForecastError && (
            <ValidationErrors
              errors={[{ field: "depreciation_forecast", code: "load_failed", message: fixedAssetForecastError }]}
            />
          )}

          <FixedAssetForecastTotals report={fixedAssetForecastReport} />

          {fixedAssetForecastRows.length ? (
            <FixedAssetForecastReportTable rows={fixedAssetForecastRows} />
          ) : (
            <div className="empty-state tall">
              No remaining depreciation forecast lines match the current filters. Disposed, retired, and non-depreciable assets are excluded by default.
            </div>
          )}
        </Panel>

        <Panel
          title="Disposal Register"
          meta={fixedAssetDisposalLoading ? "loading" : fixedAssetDisposalReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Reviews fixed asset disposal workflow records with proceeds, costs, pre-disposal book value, and gain or loss.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={fixedAssetDisposalLoading}
                onClick={onFixedAssetDisposalReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={fixedAssetDisposalLoading}
                onClick={onFixedAssetDisposalRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <FixedAssetDisposalFilters
            filters={fixedAssetDisposalFilters}
            loading={fixedAssetDisposalLoading}
            onFilterChange={onFixedAssetDisposalFilterChange}
          />

          {fixedAssetDisposalError && (
            <ValidationErrors
              errors={[{ field: "fixed_asset_disposals", code: "load_failed", message: fixedAssetDisposalError }]}
            />
          )}

          <FixedAssetDisposalTotals report={fixedAssetDisposalReport} />

          {fixedAssetDisposalRows.length ? (
            <FixedAssetDisposalReportTable rows={fixedAssetDisposalRows} />
          ) : (
            <div className="empty-state tall">
              No fixed asset disposal records match the current filters. Draft through Posted disposal workflow records appear here once created.
            </div>
          )}
        </Panel>

        <Panel title="Report Controls" meta="read only">
          <ReadinessCards
            cards={[
              ["Posted Only", "Enforced", "Trial Balance, Inventory Valuation, and AR reports exclude draft and voided source activity."],
              ["GL Detail", "Read Only", "Posted journals are the default ledger basis; unposted rows are opt-in and visibly marked."],
              ["Journal Register", "All Statuses", "Journal document reporting includes Draft through Voided with lifecycle actor filters."],
              ["Statements", "Read Only", "Income Statement, Balance Sheet, and Cash Flow reports use posted GL activity and close-period basis notes."],
              ["Audit", "No Append", "Report GET requests do not write workflow operation events."],
              ["Fixed Assets", "Read Only", "Asset Register, Depreciation Forecast, and Disposal Register reports read committed FA records."],
              ["Currency", "Grouped", "AR Aging and Customer Balance totals are grouped by currency when more than one currency is present."],
              ["CSV Export", "Follow-up", "Report CSV export remains documented as a near-term enhancement."],
            ]}
          />
        </Panel>
      </section>
    </>
  );
}

function FinancialCloseDashboardPanel({
  busy,
  dashboard,
  error,
  errors,
  form,
  hardBlockers,
  latestResults,
  loading,
  onCommit,
  onFormChange,
  onOpenBudgetManagement,
  onOpenForecastManagement,
  onOpenCashManagement,
  onOpenSubledgerPosting,
  onOpenAdministration,
  onPreview,
  onRefresh,
  passes,
  preview,
  run,
  warnings,
}) {
  const periods = dashboard?.periods ?? [];
  const fiscalYears = [...new Set(periods.map((period) => period.fiscal_year).filter(Boolean))].sort();
  const periodOptions = periods.filter((period) => !form.fiscal_year || period.fiscal_year === form.fiscal_year);
  const latestRun = dashboard?.latest_run;
  const currentAction = preview?.action ?? "";
  const canCommit = (action) => Boolean(preview?.validation?.valid && currentAction === action && !busy);
  const previewRun = preview?.preview?.run;

  return (
    <>
      <div className="module-intro module-intro-actions">
        <p>
          Coordinate close readiness across GL, Cash, AP, AR, Inventory, Fixed Assets, and Subledger Posting before controlled close.
        </p>
        <div className="table-actions">
          <button className="control-button compact" onClick={onOpenBudgetManagement} type="button">
            <ClipboardCheck size={16} />
            <span>Open Budget</span>
          </button>
          <button className="control-button compact" onClick={onOpenForecastManagement} type="button">
            <ClipboardList size={16} />
            <span>Open Forecast</span>
          </button>
          <button className="control-button compact" onClick={onOpenCashManagement} type="button">
            <CircleDollarSign size={16} />
            <span>Open Cash</span>
          </button>
          <button className="control-button compact" onClick={onOpenSubledgerPosting} type="button">
            <ClipboardList size={16} />
            <span>Posting Workbench</span>
          </button>
          <button className="control-button compact" onClick={onOpenAdministration} type="button">
            <ClipboardCheck size={16} />
            <span>Accounting Config</span>
          </button>
          <button className="control-button compact" disabled={loading} onClick={onRefresh} type="button">
            <RefreshCw size={16} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      <div className="report-filter-grid financial-close-filters">
        <label className="form-field">
          <span>Close run</span>
          <input
            disabled={busy}
            onChange={(event) => onFormChange("close_run_number", event.target.value)}
            placeholder="FC-2026-01"
            value={form.close_run_number}
          />
        </label>
        <label className="form-field">
          <span>Fiscal year</span>
          {fiscalYears.length ? (
            <select
              disabled={busy}
              onChange={(event) => onFormChange("fiscal_year", event.target.value)}
              value={form.fiscal_year}
            >
              <option value="">Select year</option>
              {fiscalYears.map((year) => (
                <option key={year} value={year}>
                  {year}
                </option>
              ))}
            </select>
          ) : (
            <input
              disabled={busy}
              onChange={(event) => onFormChange("fiscal_year", event.target.value)}
              placeholder="2026"
              value={form.fiscal_year}
            />
          )}
        </label>
        <label className="form-field">
          <span>Fiscal period</span>
          <select
            disabled={busy || !periods.length}
            onChange={(event) => onFormChange("period_id", event.target.value)}
            value={form.period_id}
          >
            <option value="">Select period</option>
            {periodOptions.map((period) => (
              <option key={period.period_id} value={period.period_id}>
                {period.period_name || period.period_id} - {period.status}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Actor</span>
          <input
            disabled={busy}
            onChange={(event) => onFormChange("actor", event.target.value)}
            placeholder="controller@example.com"
            value={form.actor}
          />
        </label>
        <label className="form-field span-2">
          <span>Notes</span>
          <input
            disabled={busy}
            onChange={(event) => onFormChange("notes", event.target.value)}
            placeholder="Month-end close review"
            value={form.notes}
          />
        </label>
        <label className="form-field span-2">
          <span>Reason</span>
          <input
            disabled={busy}
            onChange={(event) => onFormChange("reason", event.target.value)}
            placeholder="Required for future reopen controls"
            value={form.reason}
          />
        </label>
      </div>

      {(error || errors.length > 0) && (
        <ValidationErrors
          errors={errors.length ? errors : [{ field: "financial_close", code: "load_failed", message: error }]}
        />
      )}

      <div className="financial-close-actions">
        <button className="control-button compact" disabled={busy || loading} onClick={() => onPreview("readiness")} type="button">
          <Eye size={16} />
          <span>Preview Readiness</span>
        </button>
        <button
          className="control-button compact primary"
          disabled={!canCommit("RUN_CLOSE_READINESS")}
          onClick={() => onCommit("readiness")}
          type="button"
        >
          <Save size={16} />
          <span>Commit Readiness</span>
        </button>
        <button className="control-button compact" disabled={busy || loading} onClick={() => onPreview("soft-close")} type="button">
          <Eye size={16} />
          <span>Preview Soft Close</span>
        </button>
        <button
          className="control-button compact primary"
          disabled={!canCommit("SOFT_CLOSE_PERIOD")}
          onClick={() => onCommit("soft-close")}
          type="button"
        >
          <Lock size={16} />
          <span>Commit Soft Close</span>
        </button>
        <button className="control-button compact" disabled={busy || loading} onClick={() => onPreview("final-close")} type="button">
          <Eye size={16} />
          <span>Preview Final Close</span>
        </button>
        <button
          className="control-button compact primary"
          disabled={!canCommit("FINAL_CLOSE_PERIOD")}
          onClick={() => onCommit("final-close")}
          type="button"
        >
          <Lock size={16} />
          <span>Commit Final Close</span>
        </button>
      </div>

      <div className="preview-summary financial-close-summary">
        <div>
          <span>Readiness</span>
          <strong>{run?.readiness_status ?? "Not Run"}</strong>
        </div>
        <div>
          <span>Hard blockers</span>
          <strong>{formatNumber(hardBlockers)}</strong>
        </div>
        <div>
          <span>Warnings</span>
          <strong>{formatNumber(warnings)}</strong>
        </div>
        <div>
          <span>Passes</span>
          <strong>{formatNumber(passes)}</strong>
        </div>
        <div>
          <span>Run status</span>
          <strong>{run?.status ?? latestRun?.status ?? "No run"}</strong>
        </div>
        <div>
          <span>Period</span>
          <strong>{run?.period_name || form.period_id || "Not selected"}</strong>
        </div>
        <div>
          <span>Latest committed</span>
          <strong>{latestRun?.close_run_number ?? "None"}</strong>
        </div>
        <div>
          <span>Preview</span>
          <strong>{previewRun ? financialCloseActionLabel(currentAction) : "Not active"}</strong>
        </div>
      </div>

      <FinancialCloseChecklist rows={latestResults} />
      <FinancialCloseEvidenceTable rows={latestResults} />
    </>
  );
}

function financialCloseActionLabel(action) {
  const labels = {
    RUN_CLOSE_READINESS: "Readiness Check",
    SOFT_CLOSE_PERIOD: "Soft Close",
    FINAL_CLOSE_PERIOD: "Final Close",
  };
  return labels[action] ?? "No preview";
}

function FinancialCloseChecklist({ rows }) {
  const modules = ["General Ledger", "Accounts Payable", "Accounts Receivable", "Inventory", "Fixed Assets"];
  const summaries = modules.map((module) => {
    const moduleRows = rows.filter((row) => row.module === module);
    return {
      module,
      hard: moduleRows.filter((row) => row.severity === "Hard Blocker").length,
      warnings: moduleRows.filter((row) => row.severity === "Warning").length,
      passes: moduleRows.filter((row) => row.severity === "Pass").length,
      count: moduleRows.length,
    };
  });
  return (
    <div className="financial-close-checklist">
      {summaries.map((summary) => (
        <div key={summary.module}>
          <span>{summary.module}</span>
          <strong>{summary.count ? `${summary.passes}/${summary.count} passed` : "No checks yet"}</strong>
          <small>
            {formatNumber(summary.hard)} hard blockers / {formatNumber(summary.warnings)} warnings
          </small>
        </div>
      ))}
    </div>
  );
}

function FinancialCloseEvidenceTable({ rows }) {
  if (!rows.length) {
    return (
      <div className="empty-state tall">
        Run a close readiness preview to see module-by-module evidence before committing close results.
      </div>
    );
  }
  return (
    <div className="table-wrap financial-close-evidence">
      <table>
        <thead>
          <tr>
            <th>Check</th>
            <th>Module</th>
            <th>Severity</th>
            <th>Records</th>
            <th>Amount</th>
            <th>Evidence</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.close_check_result_id || row.check_code}>
              <td>
                <div className="stacked-cell">
                  <span>{row.check_name}</span>
                  <small>{row.details_summary}</small>
                </div>
              </td>
              <td>{row.module}</td>
              <td>
                <CloseSeverityBadge severity={row.severity} />
              </td>
              <td>{formatNumber(row.record_count)}</td>
              <td>{formatMoney(row.amount)}</td>
              <td>{row.evidence_reference}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CloseSeverityBadge({ severity }) {
  const className = String(severity || "Pass").toLowerCase().replace(/\s+/g, "-");
  return <span className={`severity-badge ${className}`}>{severity || "Pass"}</span>;
}

function TrialBalanceFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Fiscal year</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("fiscal_year", event.target.value)}
          placeholder="2026"
          value={filters.fiscal_year}
        />
      </label>
      <label className="form-field">
        <span>Period ID</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("period_id", event.target.value)}
          placeholder="FP-2026-1"
          value={filters.period_id}
        />
      </label>
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Account code</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("account_code", event.target.value)}
          placeholder="1000"
          value={filters.account_code}
        />
      </label>
      <label className="form-field">
        <span>Account type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("account_type", event.target.value)}
          value={filters.account_type}
        >
          <option value="">All account types</option>
          {chartAccountTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_activity)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_activity", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero activity</span>
      </label>
    </div>
  );
}

function GlDetailFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Fiscal year</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("fiscal_year", event.target.value)}
          placeholder="2026"
          value={filters.fiscal_year}
        />
      </label>
      <label className="form-field">
        <span>Period ID</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("period_id", event.target.value)}
          placeholder="FP-2026-1"
          value={filters.period_id}
        />
      </label>
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Account code</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("account_code", event.target.value)}
          placeholder="1000"
          value={filters.account_code}
        />
      </label>
      <label className="form-field">
        <span>Account type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("account_type", event.target.value)}
          value={filters.account_type}
        >
          <option value="">All account types</option>
          {chartAccountTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Department</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("department", event.target.value)}
          placeholder="Ops"
          value={filters.department}
        />
      </label>
      <label className="form-field">
        <span>Project</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("project", event.target.value)}
          placeholder="ERP"
          value={filters.project}
        />
      </label>
      <label className="form-field">
        <span>Source</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("source", event.target.value)}
          placeholder="Manual"
          value={filters.source}
        />
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_unposted)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_unposted", event.target.checked)}
          type="checkbox"
        />
        <span>Include unposted</span>
      </label>
    </div>
  );
}

function JournalRegisterFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Fiscal year</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("fiscal_year", event.target.value)}
          placeholder="2026"
          value={filters.fiscal_year}
        />
      </label>
      <label className="form-field">
        <span>Period ID</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("period_id", event.target.value)}
          placeholder="FP-2026-1"
          value={filters.period_id}
        />
      </label>
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Source</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("source", event.target.value)}
          placeholder="Manual"
          value={filters.source}
        />
      </label>
      <label className="form-field">
        <span>Status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("journal_status", event.target.value)}
          value={filters.journal_status}
        >
          <option value="">All statuses</option>
          {journalEntryStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Journal number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("journal_number", event.target.value)}
          placeholder="JE-100"
          value={filters.journal_number}
        />
      </label>
      <label className="form-field">
        <span>Created by</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("created_by", event.target.value)}
          placeholder="creator@example.com"
          value={filters.created_by}
        />
      </label>
      <label className="form-field">
        <span>Approved by</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("approved_by", event.target.value)}
          placeholder="approver@example.com"
          value={filters.approved_by}
        />
      </label>
      <label className="form-field">
        <span>Posted by</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("posted_by", event.target.value)}
          placeholder="poster@example.com"
          value={filters.posted_by}
        />
      </label>
    </div>
  );
}

function FinancialStatementFilters({ filters, loading, onFilterChange, showAsOfDate }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Fiscal year</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("fiscal_year", event.target.value)}
          placeholder="2026"
          value={filters.fiscal_year}
        />
      </label>
      <label className="form-field">
        <span>Period ID</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("period_id", event.target.value)}
          placeholder="FP-2026-1"
          value={filters.period_id}
        />
      </label>
      {showAsOfDate && (
        <label className="form-field">
          <span>As of date</span>
          <input
            disabled={loading}
            onChange={(event) => onFilterChange("as_of_date", event.target.value)}
            type="date"
            value={filters.as_of_date}
          />
        </label>
      )}
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Account code</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("account_code", event.target.value)}
          placeholder="4000"
          value={filters.account_code}
        />
      </label>
      <label className="form-field">
        <span>Account type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("account_type", event.target.value)}
          value={filters.account_type}
        >
          <option value="">All account types</option>
          {chartAccountTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Department</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("department", event.target.value)}
          placeholder="Ops"
          value={filters.department}
        />
      </label>
      <label className="form-field">
        <span>Project</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("project", event.target.value)}
          placeholder="ERP"
          value={filters.project}
        />
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_activity)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_activity", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero activity</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_unposted)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_unposted", event.target.checked)}
          type="checkbox"
        />
        <span>Include unposted</span>
      </label>
    </div>
  );
}

function CashFlowStatementFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Fiscal year</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("fiscal_year", event.target.value)}
          placeholder="2026"
          value={filters.fiscal_year}
        />
      </label>
      <label className="form-field">
        <span>Period ID</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("period_id", event.target.value)}
          placeholder="FP-2026-1"
          value={filters.period_id}
        />
      </label>
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Cash account</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("cash_account_code", event.target.value)}
          placeholder="1000"
          value={filters.cash_account_code}
        />
      </label>
      <label className="form-field">
        <span>Section</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("section", event.target.value)}
          value={filters.section}
        >
          <option value="">All sections</option>
          {cashFlowSections.map((section) => (
            <option key={section} value={section}>
              {section}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Department</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("department", event.target.value)}
          placeholder="Ops"
          value={filters.department}
        />
      </label>
      <label className="form-field">
        <span>Project</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("project", event.target.value)}
          placeholder="ERP"
          value={filters.project}
        />
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_activity)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_activity", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero activity</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_unposted)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_unposted", event.target.checked)}
          type="checkbox"
        />
        <span>Include unposted</span>
      </label>
    </div>
  );
}

function InventoryValuationFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Item number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("item_number", event.target.value)}
          placeholder="ITEM-100"
          value={filters.item_number}
        />
      </label>
      <label className="form-field">
        <span>Warehouse code</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("warehouse_code", event.target.value)}
          placeholder="MAIN"
          value={filters.warehouse_code}
        />
      </label>
      <label className="form-field">
        <span>Category</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("category", event.target.value)}
          placeholder="Finished Goods"
          value={filters.category}
        />
      </label>
      <label className="form-field">
        <span>Item type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("item_type", event.target.value)}
          value={filters.item_type}
        >
          <option value="">All item types</option>
          {itemTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Valuation method</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("valuation_method", event.target.value)}
          value={filters.valuation_method}
        >
          <option value="">All methods</option>
          {itemValuationMethods.map((method) => (
            <option key={method} value={method}>
              {method}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_quantity)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_quantity", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero quantity</span>
      </label>
    </div>
  );
}

function ApAgingFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Vendor number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("vendor_number", event.target.value)}
          placeholder="V-100"
          value={filters.vendor_number}
        />
      </label>
      <label className="form-field">
        <span>Vendor status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("vendor_status", event.target.value)}
          value={filters.vendor_status}
        >
          <option value="">All statuses</option>
          {vendorStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Currency</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("currency", event.target.value)}
          value={filters.currency}
        >
          <option value="">All currencies</option>
          {vendorCurrencies.map((currency) => (
            <option key={currency} value={currency}>
              {currency}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Aging bucket</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("aging_bucket", event.target.value)}
          value={filters.aging_bucket}
        >
          <option value="">All buckets</option>
          {arAgingBuckets.map((bucket) => (
            <option key={bucket} value={bucket}>
              {bucket}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Payment status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("payment_status", event.target.value)}
          value={filters.payment_status}
        >
          <option value="">All payments</option>
          {apPaymentStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_balance)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_balance", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero balance</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_scheduled_payments)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_scheduled_payments", event.target.checked)}
          type="checkbox"
        />
        <span>Show scheduled</span>
      </label>
    </div>
  );
}

function VendorBalanceFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Vendor number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("vendor_number", event.target.value)}
          placeholder="V-100"
          value={filters.vendor_number}
        />
      </label>
      <label className="form-field">
        <span>Vendor status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("vendor_status", event.target.value)}
          value={filters.vendor_status}
        >
          <option value="">All statuses</option>
          {vendorStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Currency</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("currency", event.target.value)}
          value={filters.currency}
        >
          <option value="">All currencies</option>
          {vendorCurrencies.map((currency) => (
            <option key={currency} value={currency}>
              {currency}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_balance)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_balance", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero balance</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_scheduled_payments)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_scheduled_payments", event.target.checked)}
          type="checkbox"
        />
        <span>Show scheduled</span>
      </label>
    </div>
  );
}

function ArAgingFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Customer number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("customer_number", event.target.value)}
          placeholder="C-100"
          value={filters.customer_number}
        />
      </label>
      <label className="form-field">
        <span>Customer status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("customer_status", event.target.value)}
          value={filters.customer_status}
        >
          <option value="">All statuses</option>
          {customerStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Currency</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("currency", event.target.value)}
          value={filters.currency}
        >
          <option value="">All currencies</option>
          {customerCurrencies.map((currency) => (
            <option key={currency} value={currency}>
              {currency}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Aging bucket</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("aging_bucket", event.target.value)}
          value={filters.aging_bucket}
        >
          <option value="">All buckets</option>
          {arAgingBuckets.map((bucket) => (
            <option key={bucket} value={bucket}>
              {bucket}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_balance)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_balance", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero balance</span>
      </label>
    </div>
  );
}

function CustomerBalanceFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Customer number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("customer_number", event.target.value)}
          placeholder="C-100"
          value={filters.customer_number}
        />
      </label>
      <label className="form-field">
        <span>Customer status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("customer_status", event.target.value)}
          value={filters.customer_status}
        >
          <option value="">All statuses</option>
          {customerStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Currency</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("currency", event.target.value)}
          value={filters.currency}
        >
          <option value="">All currencies</option>
          {customerCurrencies.map((currency) => (
            <option key={currency} value={currency}>
              {currency}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_balance)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_balance", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero balance</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_unapplied_cash)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_unapplied_cash", event.target.checked)}
          type="checkbox"
        />
        <span>Include unapplied cash</span>
      </label>
    </div>
  );
}

function FixedAssetRegisterFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Asset number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_number", event.target.value)}
          placeholder="FA-100"
          value={filters.asset_number}
        />
      </label>
      <label className="form-field">
        <span>Category</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_category", event.target.value)}
          placeholder="Manufacturing Equipment"
          value={filters.asset_category}
        />
      </label>
      <label className="form-field">
        <span>Asset type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("asset_type", event.target.value)}
          value={filters.asset_type}
        >
          <option value="">All types</option>
          {fixedAssetTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("status", event.target.value)}
          value={filters.status}
        >
          <option value="">Default statuses</option>
          {fixedAssetStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Department</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("department", event.target.value)}
          placeholder="Operations"
          value={filters.department}
        />
      </label>
      <label className="form-field">
        <span>Location</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("location", event.target.value)}
          placeholder="DAL"
          value={filters.location}
        />
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_disposed)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_disposed", event.target.checked)}
          type="checkbox"
        />
        <span>Include disposed</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_retired)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_retired", event.target.checked)}
          type="checkbox"
        />
        <span>Include retired</span>
      </label>
    </div>
  );
}

function FixedAssetForecastFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Asset number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_number", event.target.value)}
          placeholder="FA-100"
          value={filters.asset_number}
        />
      </label>
      <label className="form-field">
        <span>Category</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_category", event.target.value)}
          placeholder="Manufacturing Equipment"
          value={filters.asset_category}
        />
      </label>
      <label className="form-field">
        <span>Asset type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("asset_type", event.target.value)}
          value={filters.asset_type}
        >
          <option value="">All types</option>
          {fixedAssetTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Method</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("depreciation_method", event.target.value)}
          value={filters.depreciation_method}
        >
          <option value="">All methods</option>
          {fixedAssetDepreciationMethods.map((method) => (
            <option key={method} value={method}>
              {method}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Department</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("department", event.target.value)}
          placeholder="Operations"
          value={filters.department}
        />
      </label>
      <label className="form-field">
        <span>Location</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("location", event.target.value)}
          placeholder="DAL"
          value={filters.location}
        />
      </label>
    </div>
  );
}

function FixedAssetDisposalFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Asset number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_number", event.target.value)}
          placeholder="FA-100"
          value={filters.asset_number}
        />
      </label>
      <label className="form-field">
        <span>Category</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_category", event.target.value)}
          placeholder="Manufacturing Equipment"
          value={filters.asset_category}
        />
      </label>
      <label className="form-field">
        <span>Method</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("disposal_method", event.target.value)}
          value={filters.disposal_method}
        >
          <option value="">All methods</option>
          {fixedAssetDisposalMethods.map((method) => (
            <option key={method} value={method}>
              {method}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("status", event.target.value)}
          value={filters.status}
        >
          <option value="">All statuses</option>
          {fixedAssetLifecycleStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Approval</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("approval_status", event.target.value)}
          value={filters.approval_status}
        >
          <option value="">All approvals</option>
          {fixedAssetLifecycleStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}

function TrialBalanceTotals({ report }) {
  const statusClass = report?.is_balanced ? "balanced" : "out-of-balance";
  return (
    <div className={`trial-balance-totals ${statusClass}`}>
      <div>
        <span>Total debits</span>
        <strong>{formatMoney(report?.total_debits)}</strong>
      </div>
      <div>
        <span>Total credits</span>
        <strong>{formatMoney(report?.total_credits)}</strong>
      </div>
      <div>
        <span>Net debits</span>
        <strong>{formatMoney(report?.total_net_debits)}</strong>
      </div>
      <div>
        <span>Net credits</span>
        <strong>{formatMoney(report?.total_net_credits)}</strong>
      </div>
      <div>
        <span>Status</span>
        <strong>{report?.is_balanced ? "Balanced" : "Out of balance"}</strong>
      </div>
    </div>
  );
}

function GlDetailTotals({ report }) {
  const statusClass = report?.is_balanced ? "balanced" : "out-of-balance";
  const basisLabel = report?.report_basis === "posted_and_unposted_journals" ? "Posted + unposted" : "Posted";
  return (
    <div className={`trial-balance-totals ${statusClass}`}>
      <div>
        <span>Total debits</span>
        <strong>{formatMoney(report?.total_debits)}</strong>
      </div>
      <div>
        <span>Total credits</span>
        <strong>{formatMoney(report?.total_credits)}</strong>
      </div>
      <div>
        <span>Net debits</span>
        <strong>{formatMoney(report?.total_net_debits)}</strong>
      </div>
      <div>
        <span>Net credits</span>
        <strong>{formatMoney(report?.total_net_credits)}</strong>
      </div>
      <div>
        <span>Rows</span>
        <strong>{formatNumber(report?.row_count)}</strong>
      </div>
      <div>
        <span>Journals</span>
        <strong>{formatNumber(report?.journal_count)}</strong>
      </div>
      <div>
        <span>Accounts</span>
        <strong>{formatNumber(report?.account_count)}</strong>
      </div>
      <div>
        <span>Basis</span>
        <strong>{basisLabel}</strong>
      </div>
      <div>
        <span>Status</span>
        <strong>{report?.is_balanced ? "Balanced" : "Out of balance"}</strong>
      </div>
    </div>
  );
}

function JournalRegisterTotals({ report }) {
  return (
    <div className="trial-balance-totals ar-report-totals balanced">
      <div>
        <span>Journals</span>
        <strong>{formatNumber(report?.journal_count)}</strong>
      </div>
      <div>
        <span>Lines</span>
        <strong>{formatNumber(report?.line_count)}</strong>
      </div>
      <div>
        <span>Total debits</span>
        <strong>{formatMoney(report?.total_debits)}</strong>
      </div>
      <div>
        <span>Total credits</span>
        <strong>{formatMoney(report?.total_credits)}</strong>
      </div>
      <div>
        <span>Posted</span>
        <strong>{formatNumber(report?.posted_journal_count)}</strong>
      </div>
      <div>
        <span>Draft</span>
        <strong>{formatNumber(report?.draft_journal_count)}</strong>
      </div>
      <div>
        <span>Pending</span>
        <strong>{formatNumber(report?.pending_approval_journal_count)}</strong>
      </div>
      <div>
        <span>Approved</span>
        <strong>{formatNumber(report?.approved_journal_count)}</strong>
      </div>
      <div>
        <span>Rejected</span>
        <strong>{formatNumber(report?.rejected_journal_count)}</strong>
      </div>
      <div>
        <span>Voided</span>
        <strong>{formatNumber(report?.voided_journal_count)}</strong>
      </div>
    </div>
  );
}

function StatementBasisNote({ report }) {
  if (!report?.report_basis_note) return null;
  return (
    <div className={report.report_basis === "posted_and_unposted_journals" ? "warning-note" : "status-detail"}>
      <strong>{report.period_status || "Reporting basis"}</strong>
      <span>{report.report_basis_note}</span>
      {report.close_run_number && <small>Close run {report.close_run_number}</small>}
    </div>
  );
}

function IncomeStatementTotals({ report }) {
  return (
    <div className="trial-balance-totals ar-report-totals balanced">
      <div>
        <span>Revenue</span>
        <strong>{formatMoney(report?.total_revenue)}</strong>
      </div>
      <div>
        <span>Expense</span>
        <strong>{formatMoney(report?.total_expense)}</strong>
      </div>
      <div>
        <span>Gross profit</span>
        <strong>{report?.gross_profit_available ? formatMoney(report?.gross_profit) : "N/A"}</strong>
      </div>
      <div>
        <span>Operating income</span>
        <strong>{report?.operating_income_available ? formatMoney(report?.operating_income) : "N/A"}</strong>
      </div>
      <div>
        <span>Net income</span>
        <strong>{formatMoney(report?.net_income)}</strong>
      </div>
      <div>
        <span>Rows</span>
        <strong>{formatNumber(report?.row_count)}</strong>
      </div>
      <div>
        <span>Basis</span>
        <strong>{report?.report_basis === "posted_and_unposted_journals" ? "Posted + unposted" : "Posted"}</strong>
      </div>
    </div>
  );
}

function BalanceSheetTotals({ report }) {
  const statusClass = report?.is_balanced ? "balanced" : "out-of-balance";
  return (
    <div className={`trial-balance-totals ar-report-totals ${statusClass}`}>
      <div>
        <span>Assets</span>
        <strong>{formatMoney(report?.total_assets)}</strong>
      </div>
      <div>
        <span>Liabilities</span>
        <strong>{formatMoney(report?.total_liabilities)}</strong>
      </div>
      <div>
        <span>Equity</span>
        <strong>{formatMoney(report?.total_equity)}</strong>
      </div>
      <div>
        <span>Net income</span>
        <strong>{formatMoney(report?.current_period_net_income)}</strong>
      </div>
      <div>
        <span>L + E</span>
        <strong>{formatMoney(report?.liabilities_and_equity)}</strong>
      </div>
      <div>
        <span>Difference</span>
        <strong>{formatMoney(report?.accounting_equation_difference)}</strong>
      </div>
      <div>
        <span>Status</span>
        <strong>{report?.is_balanced ? "Balanced" : "Out of balance"}</strong>
      </div>
    </div>
  );
}

function CashFlowMappingNote({ report }) {
  if (!report?.mapping_message) return null;
  return (
    <div className={report.mapping_status === "ok" ? "status-detail" : "warning-note"}>
      <strong>{report.mapping_status === "ok" ? "Mapping basis" : "Mapping needed"}</strong>
      <span>{report.mapping_message}</span>
      {report.mapping_basis && <small>{report.mapping_basis}</small>}
    </div>
  );
}

function CashFlowStatementTotals({ report }) {
  const statusClass = report?.is_reconciled ? "balanced" : "out-of-balance";
  return (
    <div className={`trial-balance-totals ar-report-totals ${statusClass}`}>
      <div>
        <span>Beginning cash</span>
        <strong>{formatMoney(report?.beginning_cash_balance)}</strong>
      </div>
      <div>
        <span>Operating</span>
        <strong>{formatMoney(report?.operating_cash_flow)}</strong>
      </div>
      <div>
        <span>Investing</span>
        <strong>{formatMoney(report?.investing_cash_flow)}</strong>
      </div>
      <div>
        <span>Financing</span>
        <strong>{formatMoney(report?.financing_cash_flow)}</strong>
      </div>
      <div>
        <span>Unclassified</span>
        <strong>{formatMoney(report?.unclassified_cash_flow)}</strong>
      </div>
      <div>
        <span>Net change</span>
        <strong>{formatMoney(report?.net_change_in_cash)}</strong>
      </div>
      <div>
        <span>Ending cash</span>
        <strong>{formatMoney(report?.ending_cash_balance)}</strong>
      </div>
      <div>
        <span>Difference</span>
        <strong>{formatMoney(report?.cash_reconciliation_difference)}</strong>
      </div>
      <div>
        <span>Status</span>
        <strong>{report?.is_reconciled ? "Reconciled" : "Out of balance"}</strong>
      </div>
    </div>
  );
}

function InventoryValuationTotals({ report }) {
  const hasMissingCosts = Number(report?.missing_cost_count || 0) > 0;
  return (
    <div className={`trial-balance-totals inventory-valuation-totals ${hasMissingCosts ? "out-of-balance" : "balanced"}`}>
      <div>
        <span>Total quantity</span>
        <strong>{formatNumber(report?.total_quantity_on_hand)}</strong>
      </div>
      <div>
        <span>Total value</span>
        <strong>{formatMoney(report?.total_inventory_value)}</strong>
      </div>
      <div>
        <span>Rows</span>
        <strong>{formatNumber(report?.row_count)}</strong>
      </div>
      <div>
        <span>Items</span>
        <strong>{formatNumber(report?.item_count)}</strong>
      </div>
      <div>
        <span>Warehouses</span>
        <strong>{formatNumber(report?.warehouse_count)}</strong>
      </div>
      <div>
        <span>Missing costs</span>
        <strong>{formatNumber(report?.missing_cost_count)}</strong>
      </div>
    </div>
  );
}

function ApAgingTotals({ report }) {
  const totalsByCurrency = report?.totals_by_currency ?? [];
  return (
    <>
      <div className="trial-balance-totals ar-report-totals balanced">
        <div>
          <span>Current</span>
          <strong>{formatMoney(report?.current_amount)}</strong>
        </div>
        <div>
          <span>1-30</span>
          <strong>{formatMoney(report?.bucket_1_30_amount)}</strong>
        </div>
        <div>
          <span>31-60</span>
          <strong>{formatMoney(report?.bucket_31_60_amount)}</strong>
        </div>
        <div>
          <span>61-90</span>
          <strong>{formatMoney(report?.bucket_61_90_amount)}</strong>
        </div>
        <div>
          <span>Over 90</span>
          <strong>{formatMoney(report?.bucket_over_90_amount)}</strong>
        </div>
        <div>
          <span>Scheduled</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_scheduled_amount)}</strong>
        </div>
        <div>
          <span>Total open</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_open_amount)}</strong>
        </div>
      </div>
      {totalsByCurrency.length > 1 && <CurrencyTotals totals={totalsByCurrency} valueField="total_open_amount" />}
    </>
  );
}

function VendorBalanceTotals({ report }) {
  const totalsByCurrency = report?.totals_by_currency ?? [];
  return (
    <>
      <div className="trial-balance-totals ar-report-totals balanced">
        <div>
          <span>Vendors</span>
          <strong>{formatNumber(report?.vendor_count)}</strong>
        </div>
        <div>
          <span>Open invoices</span>
          <strong>{formatNumber(report?.open_invoice_count)}</strong>
        </div>
        <div>
          <span>Open AP</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_open_amount)}</strong>
        </div>
        <div>
          <span>Current</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_current_amount)}</strong>
        </div>
        <div>
          <span>Past due</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_past_due_amount)}</strong>
        </div>
        <div>
          <span>Scheduled</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_scheduled_payment_amount)}</strong>
        </div>
        <div>
          <span>Net payable</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_net_payable_balance)}</strong>
        </div>
      </div>
      {totalsByCurrency.length > 1 && <CurrencyTotals totals={totalsByCurrency} valueField="total_net_payable_balance" />}
    </>
  );
}

function ArAgingTotals({ report }) {
  const totalsByCurrency = report?.totals_by_currency ?? [];
  return (
    <>
      <div className="trial-balance-totals ar-report-totals balanced">
        <div>
          <span>Current</span>
          <strong>{formatMoney(report?.current_amount)}</strong>
        </div>
        <div>
          <span>1-30</span>
          <strong>{formatMoney(report?.bucket_1_30_amount)}</strong>
        </div>
        <div>
          <span>31-60</span>
          <strong>{formatMoney(report?.bucket_31_60_amount)}</strong>
        </div>
        <div>
          <span>61-90</span>
          <strong>{formatMoney(report?.bucket_61_90_amount)}</strong>
        </div>
        <div>
          <span>Over 90</span>
          <strong>{formatMoney(report?.bucket_over_90_amount)}</strong>
        </div>
        <div>
          <span>Total open</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_open_amount)}</strong>
        </div>
      </div>
      {totalsByCurrency.length > 1 && <CurrencyTotals totals={totalsByCurrency} valueField="total_open_amount" />}
    </>
  );
}

function CustomerBalanceTotals({ report }) {
  const totalsByCurrency = report?.totals_by_currency ?? [];
  return (
    <>
      <div className="trial-balance-totals ar-report-totals balanced">
        <div>
          <span>Customers</span>
          <strong>{formatNumber(report?.customer_count)}</strong>
        </div>
        <div>
          <span>Open invoices</span>
          <strong>{formatNumber(report?.open_invoice_count)}</strong>
        </div>
        <div>
          <span>Open AR</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_open_amount)}</strong>
        </div>
        <div>
          <span>Current</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_current_amount)}</strong>
        </div>
        <div>
          <span>Past due</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_past_due_amount)}</strong>
        </div>
        <div>
          <span>Net balance</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_net_balance)}</strong>
        </div>
      </div>
      {totalsByCurrency.length > 1 && <CurrencyTotals totals={totalsByCurrency} valueField="total_net_balance" />}
    </>
  );
}

function CurrencyTotals({ totals, valueField }) {
  return (
    <div className="currency-total-list">
      {totals.map((total) => (
        <div key={total.currency}>
          <span>{total.currency}</span>
          <strong>{formatMoney(total[valueField])}</strong>
        </div>
      ))}
    </div>
  );
}

function FixedAssetRegisterTotals({ report }) {
  return (
    <div className="trial-balance-totals ar-report-totals balanced">
      <div>
        <span>Assets</span>
        <strong>{formatNumber(report?.asset_count)}</strong>
      </div>
      <div>
        <span>Active</span>
        <strong>{formatNumber(report?.active_asset_count)}</strong>
      </div>
      <div>
        <span>Disposed</span>
        <strong>{formatNumber(report?.disposed_asset_count)}</strong>
      </div>
      <div>
        <span>Cost</span>
        <strong>{formatMoney(report?.total_acquisition_cost)}</strong>
      </div>
      <div>
        <span>Accum dep</span>
        <strong>{formatMoney(report?.total_accumulated_depreciation)}</strong>
      </div>
      <div>
        <span>Net book</span>
        <strong>{formatMoney(report?.total_net_book_value)}</strong>
      </div>
    </div>
  );
}

function FixedAssetForecastTotals({ report }) {
  return (
    <div className="trial-balance-totals ar-report-totals balanced">
      <div>
        <span>Lines</span>
        <strong>{formatNumber(report?.forecast_line_count)}</strong>
      </div>
      <div>
        <span>Assets</span>
        <strong>{formatNumber(report?.asset_count)}</strong>
      </div>
      <div>
        <span>Remaining</span>
        <strong>{formatMoney(report?.total_remaining_depreciable_amount)}</strong>
      </div>
      <div>
        <span>Forecast dep</span>
        <strong>{formatMoney(report?.total_forecast_depreciation_amount)}</strong>
      </div>
    </div>
  );
}

function FixedAssetDisposalTotals({ report }) {
  return (
    <div className="trial-balance-totals ar-report-totals balanced">
      <div>
        <span>Disposals</span>
        <strong>{formatNumber(report?.disposal_count)}</strong>
      </div>
      <div>
        <span>Posted</span>
        <strong>{formatNumber(report?.posted_disposal_count)}</strong>
      </div>
      <div>
        <span>NBV before</span>
        <strong>{formatMoney(report?.total_net_book_value_before_disposal)}</strong>
      </div>
      <div>
        <span>Proceeds</span>
        <strong>{formatMoney(report?.total_disposal_proceeds)}</strong>
      </div>
      <div>
        <span>Costs</span>
        <strong>{formatMoney(report?.total_disposal_costs)}</strong>
      </div>
      <div>
        <span>Gain/Loss</span>
        <strong>{formatMoney(report?.total_gain_loss_amount)}</strong>
      </div>
    </div>
  );
}

function FixedAssetRegisterReportTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Asset</th>
            <th>Type</th>
            <th>Status</th>
            <th>Dates</th>
            <th>Book value</th>
            <th>Location</th>
            <th>Source</th>
            <th>Lifecycle</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.asset_id}>
              <td>
                <div className="stacked-cell">
                  <span>{row.asset_number}</span>
                  <small>{row.asset_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.asset_type || "Unknown"}</span>
                  <small>{row.asset_category || "Uncategorized"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <StatusBadge status={row.status || "Unknown"} />
                  <small>{row.capitalization_status || "No capitalization"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.acquisition_date || "No acquisition date"}</span>
                  <small>{row.placed_in_service_date ? `Service ${row.placed_in_service_date}` : "Not in service"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.net_book_value)}</span>
                  <small>Cost {formatMoney(row.acquisition_cost)} / Accum {formatMoney(row.accumulated_depreciation)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.location || "Unassigned"}</span>
                  <small>{row.department || "No department"} / {row.custodian || "No custodian"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.vendor_id || "No vendor"}</span>
                  <small>{row.po_id || row.ap_invoice_id || "No source document"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.last_transfer_date ? `Transfer ${row.last_transfer_date}` : "No transfer"}</span>
                  <small>{row.disposal_date ? `${row.disposal_method} ${row.disposal_date}` : row.lifecycle_note}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function FixedAssetForecastReportTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Asset</th>
            <th>Method</th>
            <th>Book value</th>
            <th>Remaining</th>
            <th>Period</th>
            <th>Forecast</th>
            <th>Projected</th>
            <th>Note</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.asset_id}-${row.forecast_period_id}-${row.forecast_date}`}>
              <td>
                <div className="stacked-cell">
                  <span>{row.asset_number}</span>
                  <small>{row.asset_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.depreciation_method}</span>
                  <small>{row.useful_life_months} months</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.net_book_value)}</span>
                  <small>Basis {formatMoney(row.depreciable_basis)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.remaining_depreciable_amount)}</span>
                  <small>{formatNumber(row.remaining_life_months)} months</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.forecast_period_id}</span>
                  <small>{row.forecast_period_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.forecast_date}</span>
                  <small>{formatMoney(row.forecast_depreciation_amount)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.projected_net_book_value)}</span>
                  <small>Accum {formatMoney(row.projected_accumulated_depreciation)}</small>
                </div>
              </td>
              <td>{row.forecast_note}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function FixedAssetDisposalReportTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Disposal</th>
            <th>Asset</th>
            <th>Dates</th>
            <th>Method</th>
            <th>Status</th>
            <th>Book value</th>
            <th>Proceeds</th>
            <th>Gain/Loss</th>
            <th>Reference</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.fixed_asset_disposal_id}>
              <td>
                <div className="stacked-cell">
                  <span>{row.disposal_number}</span>
                  <small>{row.fixed_asset_disposal_id}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.asset_number}</span>
                  <small>{row.asset_name || row.asset_category}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.disposal_date || "No disposal date"}</span>
                  <small>{row.posting_date ? `Post ${row.posting_date}` : "Not posted"}</small>
                </div>
              </td>
              <td>{row.disposal_method || "Unknown"}</td>
              <td>
                <div className="stacked-cell">
                  <StatusBadge status={row.status || "Unknown"} />
                  <small>{row.approval_status || "No approval"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.net_book_value_before_disposal)}</span>
                  <small>Cost {formatMoney(row.acquisition_cost)} / Accum {formatMoney(row.accumulated_depreciation)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.disposal_proceeds)}</span>
                  <small>Costs {formatMoney(row.disposal_costs)}</small>
                </div>
              </td>
              <td>{formatMoney(row.gain_loss_amount)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.buyer_or_recipient || "No recipient"}</span>
                  <small>{row.reference_number || row.journal_id || "No reference"}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function IncomeStatementTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Account</th>
            <th>Section</th>
            <th>Period debits</th>
            <th>Period credits</th>
            <th>Period amount</th>
            <th>YTD debits</th>
            <th>YTD credits</th>
            <th>YTD amount</th>
            <th>Activity</th>
            <th>Posting dates</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.account_code}>
              <td>
                <div className="stacked-cell">
                  <span>{row.account_code}</span>
                  <small>{row.account_name || "Unmapped account"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.statement_section}</span>
                  <small>{row.account_type || "Unknown"}</small>
                </div>
              </td>
              <td>{formatMoney(row.period_debit)}</td>
              <td>{formatMoney(row.period_credit)}</td>
              <td>{formatMoney(row.period_amount)}</td>
              <td>{formatMoney(row.ytd_debit)}</td>
              <td>{formatMoney(row.ytd_credit)}</td>
              <td>{formatMoney(row.ytd_amount)}</td>
              <td>{formatNumber(row.activity_count)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.first_posting_date || "None"}</span>
                  <small>{row.last_posting_date || "None"}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function BalanceSheetTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Account</th>
            <th>Section</th>
            <th>Debit balance</th>
            <th>Credit balance</th>
            <th>Balance amount</th>
            <th>Normal balance</th>
            <th>Activity</th>
            <th>Posting dates</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.account_code}>
              <td>
                <div className="stacked-cell">
                  <span>{row.account_code}</span>
                  <small>{row.account_name || "Unmapped account"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.statement_section}</span>
                  <small>{row.account_type || "Unknown"}</small>
                </div>
              </td>
              <td>{formatMoney(row.debit_balance)}</td>
              <td>{formatMoney(row.credit_balance)}</td>
              <td>{formatMoney(row.balance_amount)}</td>
              <td>{row.normal_balance || "Unknown"}</td>
              <td>{formatNumber(row.activity_count)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.first_posting_date || "None"}</span>
                  <small>{row.last_posting_date || "None"}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CashFlowStatementTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Section</th>
            <th>Activity</th>
            <th>Counterpart</th>
            <th>Cash account</th>
            <th>Journal</th>
            <th>Posting</th>
            <th>Cash inflow</th>
            <th>Cash outflow</th>
            <th>Net cash flow</th>
            <th>Classification</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={`${row.journal_id}-${row.cash_account_code}-${index}`}>
              <td>
                <div className="stacked-cell">
                  <span>{row.section}</span>
                  <small>{row.activity_type || "Cash activity"}</small>
                </div>
              </td>
              <td>{row.description || "No description"}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.account_code || "Unmapped"}</span>
                  <small>{row.account_name || row.account_type || "Unknown"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.cash_account_code}</span>
                  <small>{row.cash_account_name || "Cash account"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.journal_number}</span>
                  <small>{row.journal_id}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.posting_date || "No date"}</span>
                  <small>{row.period_id || "No period"}</small>
                </div>
              </td>
              <td>{formatMoney(row.cash_inflow)}</td>
              <td>{formatMoney(row.cash_outflow)}</td>
              <td>{formatMoney(row.net_cash_flow)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.classification_basis || "default"}</span>
                  <small>{row.classification_note || "Mapped by account defaults"}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function TrialBalanceTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Account</th>
            <th>Name</th>
            <th>Type</th>
            <th>Normal balance</th>
            <th>Debit total</th>
            <th>Credit total</th>
            <th>Net debit</th>
            <th>Net credit</th>
            <th>Activity</th>
            <th>First post</th>
            <th>Last post</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.account_code}>
              <td>{row.account_code}</td>
              <td>{row.account_name || "Unmapped account"}</td>
              <td>{row.account_type || "Unknown"}</td>
              <td>{row.normal_balance || "Unknown"}</td>
              <td>{formatMoney(row.debit_total)}</td>
              <td>{formatMoney(row.credit_total)}</td>
              <td>{formatMoney(row.net_debit)}</td>
              <td>{formatMoney(row.net_credit)}</td>
              <td>{formatNumber(row.activity_count)}</td>
              <td>{row.first_posting_date || "None"}</td>
              <td>{row.last_posting_date || "None"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function GlDetailTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Journal</th>
            <th>Posting</th>
            <th>Period</th>
            <th>Account</th>
            <th>Dimensions</th>
            <th>Debit</th>
            <th>Credit</th>
            <th>Net</th>
            <th>Source</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.journal_id}-${row.line_number}-${row.account_code}`}>
              <td>
                <div className="stacked-cell">
                  <span>{row.journal_number}</span>
                  <small>{row.description || "No description"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.posting_date || "No posting date"}</span>
                  <small>Journal {row.journal_date || "undated"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.period_id || "No period"}</span>
                  <small>
                    FY {row.fiscal_year || "unknown"} P{row.period_number || "?"}
                  </small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.account_code}</span>
                  <small>{row.account_name || row.account_type || "Unmapped account"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.department || "No department"}</span>
                  <small>{row.project || "No project"}</small>
                </div>
              </td>
              <td>{formatMoney(row.debit)}</td>
              <td>{formatMoney(row.credit)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.net_debit)}</span>
                  <small>{formatMoney(row.net_credit)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.source || "Manual"}</span>
                  <small>{row.memo || "No memo"}</small>
                </div>
              </td>
              <td>
                <StatusBadge status={row.journal_status || "Unknown"} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function JournalRegisterTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Journal</th>
            <th>Dates</th>
            <th>Period</th>
            <th>Source</th>
            <th>Status</th>
            <th>Totals</th>
            <th>Lines</th>
            <th>Created</th>
            <th>Approval</th>
            <th>Posting</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.journal_id}>
              <td>
                <div className="stacked-cell">
                  <span>{row.journal_number}</span>
                  <small>{row.description || "No description"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.journal_date || "No journal date"}</span>
                  <small>{row.posting_date ? `Post ${row.posting_date}` : "No posting date"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.period_id || "No period"}</span>
                  <small>
                    FY {row.fiscal_year || "unknown"} P{row.period_number || "?"}
                  </small>
                </div>
              </td>
              <td>{row.source || "Manual"}</td>
              <td>
                <StatusBadge status={row.status || "Unknown"} />
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.total_debit)}</span>
                  <small>{formatMoney(row.total_credit)}</small>
                </div>
              </td>
              <td>{formatNumber(row.line_count)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.created_by || "Unknown"}</span>
                  <small>{row.created_at || "No timestamp"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.approved_by || row.rejected_by || row.submitted_by || "Pending"}</span>
                  <small>{row.approved_at || row.rejected_at || row.submitted_at || "No approval event"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.posted_by || row.voided_by || "Not posted"}</span>
                  <small>{row.posted_at || row.voided_at || "No posting event"}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function InventoryValuationTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Item</th>
            <th>Name</th>
            <th>Type</th>
            <th>Category</th>
            <th>Warehouse</th>
            <th>Qty on hand</th>
            <th>Unit cost</th>
            <th>Inventory value</th>
            <th>Last transaction</th>
            <th>Cost status</th>
            <th>Note</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.item_id}-${row.warehouse_id}`}>
              <td>{row.item_number}</td>
              <td>{row.item_name}</td>
              <td>{row.item_type || "Unknown"}</td>
              <td>{row.category || "Uncategorized"}</td>
              <td>{row.warehouse_code}</td>
              <td>{formatNumber(row.quantity_on_hand)}</td>
              <td>{formatMoney(row.unit_cost)}</td>
              <td>{formatMoney(row.inventory_value)}</td>
              <td>{row.last_transaction_number || "None"}</td>
              <td>
                <span className={`status-badge ${row.has_missing_cost ? "blocked" : "posted"}`}>
                  {row.has_missing_cost ? "Missing" : "Costed"}
                </span>
              </td>
              <td>{row.valuation_note || "Standard Cost valuation."}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ApAgingTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Vendor</th>
            <th>Invoice</th>
            <th>Invoice date</th>
            <th>Due date</th>
            <th>Terms</th>
            <th>Currency</th>
            <th>Total</th>
            <th>Paid</th>
            <th>Scheduled</th>
            <th>Open</th>
            <th>Payment</th>
            <th>Days</th>
            <th>Bucket</th>
            <th>Last run</th>
            <th>Vendor hold</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.ap_invoice_id}>
              <td>
                <span>{row.vendor_number}</span>
                <small>{row.vendor_name || row.vendor_status}</small>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.invoice_number}</span>
                  <small>{row.vendor_invoice_number || "No supplier number"}</small>
                </div>
              </td>
              <td>{row.invoice_date || "None"}</td>
              <td>{row.due_date || "None"}</td>
              <td>{row.payment_terms || "None"}</td>
              <td>{row.currency}</td>
              <td>{formatMoney(row.total_amount)}</td>
              <td>{formatMoney(row.paid_amount)}</td>
              <td>{formatMoney(row.scheduled_amount)}</td>
              <td>{formatMoney(row.open_amount)}</td>
              <td>
                <StatusBadge status={row.payment_status || "Unknown"} />
              </td>
              <td>{formatNumber(row.days_past_due)}</td>
              <td>{row.aging_bucket}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.last_payment_run_date || "None"}</span>
                  <small>{row.last_payment_reference || "No reference"}</small>
                </div>
              </td>
              <td>
                <span className={`status-badge ${row.on_hold_or_blocked_vendor ? "blocked" : "active"}`}>
                  {row.on_hold_or_blocked_vendor ? "Hold" : "Clear"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function VendorBalanceTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Vendor</th>
            <th>Status</th>
            <th>Currency</th>
            <th>Terms</th>
            <th>Open invoices</th>
            <th>Total invoices</th>
            <th>Open AP</th>
            <th>Current</th>
            <th>Past due</th>
            <th>Scheduled</th>
            <th>Paid</th>
            <th>Net payable</th>
            <th>Oldest due</th>
            <th>Max days</th>
            <th>Eligibility</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.vendor_id}-${row.currency}`}>
              <td>
                <span>{row.vendor_number}</span>
                <small>{row.vendor_name}</small>
              </td>
              <td>
                <StatusBadge status={row.vendor_status || "Unknown"} />
              </td>
              <td>{row.currency || row.default_currency}</td>
              <td>{row.payment_terms || "None"}</td>
              <td>{formatNumber(row.open_invoice_count)}</td>
              <td>{formatMoney(row.total_invoice_amount)}</td>
              <td>{formatMoney(row.total_open_amount)}</td>
              <td>{formatMoney(row.current_amount)}</td>
              <td>{formatMoney(row.past_due_amount)}</td>
              <td>{formatMoney(row.scheduled_payment_amount)}</td>
              <td>{formatMoney(row.paid_amount)}</td>
              <td>{formatMoney(row.net_payable_balance)}</td>
              <td>{row.oldest_due_date || "None"}</td>
              <td>{formatNumber(row.max_days_past_due)}</td>
              <td>
                <span className={`status-badge ${row.blocked_or_on_hold ? "blocked" : row.payment_eligible ? "active" : "inactive"}`}>
                  {row.blocked_or_on_hold ? "Hold" : row.payment_eligible ? "Eligible" : "Blocked"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ArAgingTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Customer</th>
            <th>Invoice</th>
            <th>Invoice date</th>
            <th>Due date</th>
            <th>Terms</th>
            <th>Currency</th>
            <th>Total</th>
            <th>Open</th>
            <th>Payment</th>
            <th>Days</th>
            <th>Bucket</th>
            <th>Last receipt</th>
            <th>Credit</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.invoice_id}>
              <td>
                <span>{row.customer_number}</span>
                <small>{row.customer_name || row.customer_status}</small>
              </td>
              <td>{row.invoice_number}</td>
              <td>{row.invoice_date || "None"}</td>
              <td>{row.due_date || "None"}</td>
              <td>{row.payment_terms || "None"}</td>
              <td>{row.currency}</td>
              <td>{formatMoney(row.total_amount)}</td>
              <td>{formatMoney(row.open_amount)}</td>
              <td>
                <StatusBadge status={row.payment_status || "Unknown"} />
              </td>
              <td>{formatNumber(row.days_past_due)}</td>
              <td>{row.aging_bucket}</td>
              <td>{row.last_receipt_date || "None"}</td>
              <td>
                <span className={`status-badge ${row.credit_hold ? "credit" : row.invoice_eligible ? "active" : "blocked"}`}>
                  {row.credit_hold ? "Hold" : row.invoice_eligible ? "Eligible" : "Blocked"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CustomerBalanceTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Customer</th>
            <th>Status</th>
            <th>Currency</th>
            <th>Credit limit</th>
            <th>Open invoices</th>
            <th>Total invoices</th>
            <th>Open AR</th>
            <th>Current</th>
            <th>Past due</th>
            <th>Unapplied cash</th>
            <th>Net balance</th>
            <th>Oldest due</th>
            <th>Max days</th>
            <th>Credit</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.customer_id}-${row.currency}`}>
              <td>
                <span>{row.customer_number}</span>
                <small>{row.customer_name}</small>
              </td>
              <td>
                <StatusBadge status={row.customer_status || "Unknown"} />
              </td>
              <td>{row.currency || row.default_currency}</td>
              <td>{formatMoney(row.credit_limit)}</td>
              <td>{formatNumber(row.open_invoice_count)}</td>
              <td>{formatMoney(row.total_invoice_amount)}</td>
              <td>{formatMoney(row.total_open_amount)}</td>
              <td>{formatMoney(row.current_amount)}</td>
              <td>{formatMoney(row.past_due_amount)}</td>
              <td>{formatMoney(row.unapplied_cash_amount)}</td>
              <td>{formatMoney(row.net_balance)}</td>
              <td>{row.oldest_due_date || "None"}</td>
              <td>{formatNumber(row.max_days_past_due)}</td>
              <td>
                <span className={`status-badge ${row.credit_hold ? "credit" : row.invoice_eligible ? "active" : "blocked"}`}>
                  {row.credit_hold ? "Hold" : row.invoice_eligible ? "Eligible" : "Blocked"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
