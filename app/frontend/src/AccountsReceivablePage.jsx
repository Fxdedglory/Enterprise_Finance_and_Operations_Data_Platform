import { Activity, AlertTriangle, Archive, Ban, CheckCircle2, CircleDollarSign, ClipboardCheck, ClipboardList, Edit3, Eye, FileOutput, Lock, Play, Plus, RefreshCw, Save, Unlock, X } from "lucide-react";

const customerStatuses = ["Draft", "Active", "Credit Hold", "Blocked", "Inactive"];
const customerTypes = ["Commercial", "Government", "Healthcare", "Education", "Individual", "Other"];
const customerPaymentTerms = ["Due on Receipt", "Net 15", "Net 30", "Net 45", "Net 60"];
const customerCurrencies = ["USD", "CAD", "EUR", "GBP", "JPY"];
const requisitionCategories = ["Supplies", "Services", "Equipment", "Maintenance", "Software", "Other"];
const cashReceiptPaymentMethods = ["ACH", "Check", "Wire", "Card", "Electronic", "Cash", "Manual"];

function arInvoiceLineAmount(line) {
  const quantity = Number(line.quantity || 0);
  const unitPrice = Number(line.unit_price || 0);
  if (!Number.isFinite(quantity) || !Number.isFinite(unitPrice)) return "0.00";
  return (quantity * unitPrice).toFixed(2);
}


function arInvoiceTotals(form, status = "") {
  const subtotal = form.lines.reduce((total, line) => total + Number(arInvoiceLineAmount(line)), 0);
  const tax = Number(form.tax_amount || 0);
  const shipping = Number(form.shipping_amount || 0);
  const discount = Number(form.discount_amount || 0);
  const safeTax = Number.isFinite(tax) ? tax : 0;
  const safeShipping = Number.isFinite(shipping) ? shipping : 0;
  const safeDiscount = Number.isFinite(discount) ? discount : 0;
  const total = subtotal + safeTax + safeShipping - safeDiscount;
  return {
    subtotal,
    tax: safeTax,
    shipping: safeShipping,
    discount: safeDiscount,
    total,
    open: status === "Posted" ? total : 0,
  };
}


function cashReceiptApplicationReduction(line) {
  const applicationAmount = Number(line.application_amount || 0);
  const discountTaken = Number(line.discount_taken || 0);
  const writeoffAmount = Number(line.writeoff_amount || 0);
  const safeApplication = Number.isFinite(applicationAmount) ? applicationAmount : 0;
  const safeDiscount = Number.isFinite(discountTaken) ? discountTaken : 0;
  const safeWriteoff = Number.isFinite(writeoffAmount) ? writeoffAmount : 0;
  return safeApplication + safeDiscount + safeWriteoff;
}


function cashReceiptOpenAfter(line) {
  const openBefore = Number(line.invoice_open_amount_before || 0);
  const safeOpenBefore = Number.isFinite(openBefore) ? openBefore : 0;
  return (safeOpenBefore - cashReceiptApplicationReduction(line)).toFixed(2);
}


function cashReceiptTotals(form) {
  const receiptAmount = Number(form.receipt_amount || 0);
  const appliedAmount = form.applications.reduce(
    (sum, line) => sum + Number(line.application_amount || 0),
    0,
  );
  const invoiceReduction = form.applications.reduce(
    (sum, line) => sum + cashReceiptApplicationReduction(line),
    0,
  );
  const safeReceipt = Number.isFinite(receiptAmount) ? receiptAmount : 0;
  const safeApplied = Number.isFinite(appliedAmount) ? appliedAmount : 0;
  const safeReduction = Number.isFinite(invoiceReduction) ? invoiceReduction : 0;
  return {
    receiptAmount: safeReceipt,
    appliedAmount: safeApplied,
    invoiceReduction: safeReduction,
    unappliedAmount: safeReceipt - safeApplied,
    applicationCount: form.applications.length,
  };
}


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


function StatusBadge({ status }) {
  return <span className={`status-badge ${statusToken(status)}`}>{status}</span>;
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


export function AccountsReceivablePage({
  accounts,
  arInvoiceBusy,
  arInvoiceErrors,
  arInvoiceForm,
  arInvoiceLoading,
  arInvoiceModal,
  arInvoicePreview,
  arInvoices,
  busy,
  cashReceiptBusy,
  cashReceiptErrors,
  cashReceiptForm,
  cashReceiptLoading,
  cashReceiptModal,
  cashReceiptPreview,
  cashReceipts,
  customers,
  eligibleCashReceiptInvoices,
  errors,
  fiscalPeriods,
  form,
  loading,
  modal,
  onAddArInvoiceLine,
  onAddCashReceiptApplication,
  onArInvoiceAction,
  onArInvoiceFormChange,
  onArInvoiceLineChange,
  onCashReceiptAction,
  onCashReceiptApplicationChange,
  onCashReceiptFormChange,
  onCloseArInvoiceModal,
  onCloseCashReceiptModal,
  onCloseModal,
  onCommit,
  onCommitArInvoice,
  onCommitCashReceipt,
  onCreate,
  onCreateArInvoice,
  onCreateCashReceipt,
  onEdit,
  onEditArInvoice,
  onEditCashReceipt,
  onFormChange,
  onPreview,
  onPreviewArInvoice,
  onPreviewCashReceipt,
  onOpenFinancialClose,
  onOpenArReports,
  onOpenCashManagement,
  onRefresh,
  onRefreshArInvoices,
  onRefreshCashReceipts,
  onRemoveArInvoiceLine,
  onRemoveCashReceiptApplication,
  onStatusChange,
  preview,
}) {
  const sortedCustomers = [...customers].sort((left, right) =>
    String(left.customer_number).localeCompare(String(right.customer_number)),
  );
  const sortedInvoices = [...arInvoices].sort((left, right) =>
    String(right.invoice_date).localeCompare(String(left.invoice_date)) ||
    String(right.invoice_number).localeCompare(String(left.invoice_number)),
  );
  const sortedCashReceipts = [...cashReceipts].sort((left, right) =>
    String(right.receipt_date).localeCompare(String(left.receipt_date)) ||
    String(right.receipt_number).localeCompare(String(left.receipt_number)),
  );
  const activeCount = customers.filter((customer) => customer.status === "Active").length;
  const creditHoldCount = customers.filter((customer) => customer.status === "Credit Hold").length;
  const blockedCount = customers.filter((customer) => customer.status === "Blocked").length;
  const invoiceEligibleCount = customers.filter((customer) => customer.invoice_eligible).length;
  const totalCreditLimit = customers.reduce((total, customer) => total + Number(customer.credit_limit || 0), 0);
  const pendingApprovalCount = arInvoices.filter((invoice) => invoice.status === "Pending Approval").length;
  const approvedCount = arInvoices.filter((invoice) => invoice.status === "Approved").length;
  const postedOpenAmount = arInvoices
    .filter((invoice) => invoice.status === "Posted" && invoice.payment_status !== "Paid")
    .reduce((total, invoice) => total + Number(invoice.open_amount || 0), 0);
  const postedCashAmount = cashReceipts
    .filter((receipt) => receipt.status === "Posted")
    .reduce((total, receipt) => total + Number(receipt.receipt_amount || 0), 0);
  const unappliedCashAmount = cashReceipts
    .filter((receipt) => receipt.status === "Posted")
    .reduce((total, receipt) => total + Number(receipt.unapplied_amount || 0), 0);
  const draftCashCount = cashReceipts.filter((receipt) => receipt.status === "Draft").length;

  return (
    <>
      <section className="status-strip compact" aria-label="Accounts Receivable Customer Management status">
        <Metric label="Customers" value={formatNumber(customers.length)} tone="teal" />
        <Metric label="Active" value={formatNumber(activeCount)} tone="green" />
        <Metric label="Invoice eligible" value={formatNumber(invoiceEligibleCount)} tone="green" />
        <Metric label="Credit hold" value={formatNumber(creditHoldCount)} tone="amber" />
        <Metric label="Blocked" value={formatNumber(blockedCount)} tone="red" />
        <Metric label="Credit limit" value={formatMoney(totalCreditLimit)} tone="violet" />
        <Metric label="AR invoices" value={formatNumber(arInvoices.length)} tone="teal" />
        <Metric label="Pending approval" value={formatNumber(pendingApprovalCount)} tone="amber" />
        <Metric label="Approved" value={formatNumber(approvedCount)} tone="green" />
        <Metric label="Open AR" value={formatMoney(postedOpenAmount)} tone="violet" />
        <Metric label="Cash receipts" value={formatNumber(cashReceipts.length)} tone="teal" />
        <Metric label="Posted cash" value={formatMoney(postedCashAmount)} tone="green" />
        <Metric label="Unapplied cash" value={formatMoney(unappliedCashAmount)} tone="amber" />
      </section>

      <section className="content-grid">
        <Panel title="Customer Management" meta={loading ? "loading" : `${customers.length} customers`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Govern customer master data with non-mutating previews, confirmed commits, invoice eligibility controls, credit holds, and Accounts Receivable audit events.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={busy} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                aria-label="Create Customer"
                className="control-button compact primary"
                data-workflow-probe="ar-create-customer"
                disabled={busy}
                onClick={onCreate}
                type="button"
              >
                <Plus size={16} />
                <span>Create Customer</span>
              </button>
            </div>
          </div>

          {errors.length > 0 && !modal && <ValidationErrors errors={errors} />}

          {sortedCustomers.length ? (
            <CustomersTable
              busy={busy}
              customers={sortedCustomers}
              onEdit={onEdit}
              onStatusChange={onStatusChange}
            />
          ) : (
            <div className="empty-state tall">
              No Accounts Receivable customers exist yet. Create a customer before AR invoices, cash receipts, and AR aging are activated.
            </div>
          )}
        </Panel>

        <Panel title="Customer Governance" meta="ERP-07 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Customer create, edit, and status changes validate before writing CSV data."],
              ["Commit", "Confirmed", "Commit actions send X-Confirm-Generation: true before persistence."],
              ["Eligibility", "Active only", "Future AR invoice workflows can transact only with Active customers."],
              ["Credit Hold", "Controlled", "Credit Hold customers are visible and blocked from future invoice posting without override."],
            ]}
          />
          <div className="status-detail">
            <strong>Inactive customer reactivation remains a future explicit workflow.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="AR Invoices" meta={arInvoiceLoading ? "loading" : `${arInvoices.length} invoices`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Create customer invoices, preview accounting, route approval, post receivables, and feed AR reports.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={arInvoiceBusy} onClick={onRefreshArInvoices} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={arInvoiceBusy || invoiceEligibleCount === 0}
                onClick={onCreateArInvoice}
                type="button"
              >
                <CircleDollarSign size={16} />
                <span>Create AR Invoice</span>
              </button>
            </div>
          </div>

          {arInvoiceErrors.length > 0 && !arInvoiceModal && <ValidationErrors errors={arInvoiceErrors} />}

          {sortedInvoices.length ? (
            <ArInvoicesTable
              busy={arInvoiceBusy}
              invoices={sortedInvoices}
              onAction={onArInvoiceAction}
              onEdit={onEditArInvoice}
            />
          ) : (
            <div className="empty-state tall">
              No AR invoices exist yet. Create an invoice for an Active customer, then submit, approve, and post it into open receivables.
            </div>
          )}
        </Panel>

        <Panel title="Invoice Controls" meta="ERP-07 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, submit, approve, reject, post, and void actions validate before writing."],
              ["Credit", "Controlled", "Credit Hold customers block posting unless an override and reason are supplied."],
              ["Posting", "Open period", "Posting requires an Open fiscal period and exposes open amount for cash application."],
              ["Accounting", "Previewed", "Debit AR and credit revenue, tax, shipping, and discount distributions persist for future reporting."],
            ]}
          />
          <div className="status-detail">
            <strong>AR Aging and Customer Balance reports are available in Financial Reporting.</strong>
            <button className="control-button compact" onClick={onOpenArReports} type="button">
              <ClipboardList size={16} />
              <span>Open AR Reports</span>
            </button>
            <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
              <ClipboardCheck size={16} />
              <span>Open Close Dashboard</span>
            </button>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Cash Receipts" meta={cashReceiptLoading ? "loading" : `${cashReceipts.length} receipts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Record customer cash, apply it to Posted invoices, preview balances, post receipts, and void with reversal.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cashReceiptBusy} onClick={onRefreshCashReceipts} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={cashReceiptBusy || activeCount === 0}
                onClick={onCreateCashReceipt}
                type="button"
              >
                <CircleDollarSign size={16} />
                <span>Create Cash Receipt</span>
              </button>
            </div>
          </div>

          {cashReceiptErrors.length > 0 && !cashReceiptModal && <ValidationErrors errors={cashReceiptErrors} />}

          {sortedCashReceipts.length ? (
            <CashReceiptsTable
              busy={cashReceiptBusy}
              cashReceipts={sortedCashReceipts}
              onAction={onCashReceiptAction}
              onEdit={onEditCashReceipt}
            />
          ) : (
            <div className="empty-state tall">
              No cash receipts exist yet. Create a receipt for an Active customer, optionally apply it to eligible Posted invoices, then preview and post it.
            </div>
          )}
        </Panel>

        <Panel title="Receipt Controls" meta="ERP-07 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, apply, post, and void actions validate before writing."],
              ["Application", "Invoice-safe", "Draft receipts do not touch invoices; Posted receipts reduce open AR balances."],
              ["Unapplied", "Supported", "Receipts can retain unapplied cash when cash exceeds applied invoice amounts."],
              ["Reversal", "Controlled", "Void restores invoice balances when no later balance changes make reversal unsafe."],
            ]}
          />
          <div className="status-detail">
            <strong>{formatNumber(draftCashCount)} draft cash receipts are waiting for preview and post.</strong>
            <button className="control-button compact" onClick={onOpenCashManagement} type="button">
              <CircleDollarSign size={16} />
              <span>Open Cash Management</span>
            </button>
          </div>
        </Panel>
      </section>

      {modal && (
        <CustomerModal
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
      {arInvoiceModal && (
        <ArInvoiceModal
          accounts={accounts}
          busy={arInvoiceBusy}
          customers={customers}
          errors={arInvoiceErrors}
          fiscalPeriods={fiscalPeriods}
          form={arInvoiceForm}
          modal={arInvoiceModal}
          onAddLine={onAddArInvoiceLine}
          onClose={onCloseArInvoiceModal}
          onCommit={onCommitArInvoice}
          onFormChange={onArInvoiceFormChange}
          onLineChange={onArInvoiceLineChange}
          onPreview={onPreviewArInvoice}
          onRemoveLine={onRemoveArInvoiceLine}
          preview={arInvoicePreview}
        />
      )}
      {cashReceiptModal && (
        <CashReceiptModal
          busy={cashReceiptBusy}
          customers={customers}
          eligibleInvoices={eligibleCashReceiptInvoices}
          errors={cashReceiptErrors}
          fiscalPeriods={fiscalPeriods}
          form={cashReceiptForm}
          modal={cashReceiptModal}
          onAddApplication={onAddCashReceiptApplication}
          onApplicationChange={onCashReceiptApplicationChange}
          onClose={onCloseCashReceiptModal}
          onCommit={onCommitCashReceipt}
          onFormChange={onCashReceiptFormChange}
          onPreview={onPreviewCashReceipt}
          onRemoveApplication={onRemoveCashReceiptApplication}
          preview={cashReceiptPreview}
        />
      )}
    </>
  );
}


function ArInvoicesTable({ busy, invoices, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Invoice</th>
            <th>Customer</th>
            <th>Dates</th>
            <th>Total</th>
            <th>Open</th>
            <th>Approval</th>
            <th>Payment</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {invoices.map((invoice) => (
            <tr key={invoice.ar_invoice_id}>
              <td>{invoice.invoice_number}</td>
              <td>
                <div className="stacked-cell">
                  <span>{invoice.customer_number || invoice.customer_id}</span>
                  <small>{invoice.customer_id}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{invoice.invoice_date}</span>
                  <small>Due {invoice.due_date}</small>
                </div>
              </td>
              <td>{formatMoney(invoice.total_amount)}</td>
              <td>{formatMoney(invoice.open_amount)}</td>
              <td>{invoice.approval_status}</td>
              <td>{invoice.payment_status}</td>
              <td>
                <StatusBadge status={invoice.status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || invoice.status !== "Draft"}
                    onClick={() => onEdit(invoice)}
                    title="Edit draft AR invoice"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {arInvoiceActionsFor(invoice).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(invoice, action, status)}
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

function arInvoiceActionsFor(invoice) {
  if (invoice.status === "Draft") {
    return [
      { action: "submit", status: "Pending Approval", label: "Submit AR invoice", icon: Play },
      { action: "void", status: "Voided", label: "Void draft AR invoice", icon: Archive },
    ];
  }
  if (invoice.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve AR invoice", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject AR invoice", icon: Ban },
    ];
  }
  if (invoice.status === "Approved") {
    return [{ action: "post", status: "Posted", label: "Post AR invoice", icon: FileOutput }];
  }
  if (invoice.status === "Rejected") {
    return [{ action: "void", status: "Voided", label: "Void rejected AR invoice", icon: Archive }];
  }
  return [];
}

function arInvoiceActionTitle(action) {
  const titles = {
    submit: "Submit AR Invoice",
    approve: "Approve AR Invoice",
    reject: "Reject AR Invoice",
    post: "Post AR Invoice",
    void: "Void AR Invoice",
  };
  return titles[action] ?? "AR Invoice Action";
}


function CashReceiptsTable({ busy, cashReceipts, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Receipt</th>
            <th>Customer</th>
            <th>Dates</th>
            <th>Method</th>
            <th>Receipt</th>
            <th>Applied</th>
            <th>Unapplied</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {cashReceipts.map((receipt) => (
            <tr key={receipt.cash_receipt_id}>
              <td>{receipt.receipt_number}</td>
              <td>
                <div className="stacked-cell">
                  <span>{receipt.customer_number || receipt.customer_id}</span>
                  <small>{receipt.customer_id}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{receipt.receipt_date}</span>
                  <small>{receipt.posting_date ? `Posted ${receipt.posting_date}` : "Not posted"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{receipt.payment_method}</span>
                  <small>{receipt.payment_reference || "No reference"}</small>
                </div>
              </td>
              <td>{formatMoney(receipt.receipt_amount)}</td>
              <td>{formatMoney(receipt.applied_amount)}</td>
              <td>{formatMoney(receipt.unapplied_amount)}</td>
              <td>
                <StatusBadge status={receipt.status} />
              </td>
              <td>{receipt.updated_at || receipt.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || receipt.status !== "Draft"}
                    onClick={() => onEdit(receipt)}
                    title="Edit draft cash receipt"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {cashReceiptActionsFor(receipt).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(receipt, action, status)}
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

function cashReceiptActionsFor(receipt) {
  if (receipt.status === "Draft") {
    return [{ action: "post", status: "Posted", label: "Post cash receipt", icon: FileOutput }];
  }
  if (receipt.status === "Posted") {
    return [{ action: "void", status: "Voided", label: "Void cash receipt", icon: Archive }];
  }
  return [];
}

function cashReceiptActionTitle(action) {
  const titles = {
    post: "Post Cash Receipt",
    void: "Void Cash Receipt",
  };
  return titles[action] ?? "Cash Receipt Action";
}


function CustomersTable({ busy, customers, onEdit, onStatusChange }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Customer</th>
            <th>Name</th>
            <th>Type</th>
            <th>Terms</th>
            <th>Currency</th>
            <th>Credit limit</th>
            <th>Invoice</th>
            <th>Credit hold</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {customers.map((customer) => (
            <tr key={customer.customer_id}>
              <td>{customer.customer_number}</td>
              <td>{customer.customer_name}</td>
              <td>{customer.customer_type}</td>
              <td>{customer.payment_terms}</td>
              <td>{customer.default_currency}</td>
              <td>{formatMoney(customer.credit_limit)}</td>
              <td>{customer.invoice_eligible ? "Eligible" : "Not eligible"}</td>
              <td>{customer.credit_hold ? "On hold" : "Clear"}</td>
              <td>
                <StatusBadge status={customer.status} />
              </td>
              <td>{customer.updated_at || customer.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy}
                    onClick={() => onEdit(customer)}
                    title="Edit customer"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {customerStatusActionsFor(customer).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(customer, status)}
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

function customerStatusActionsFor(customer) {
  if (customer.status === "Draft") {
    return [
      { status: "Active", label: "Activate customer", icon: CheckCircle2 },
      { status: "Inactive", label: "Set customer inactive", icon: Archive },
    ];
  }
  if (customer.status === "Active") {
    return [
      { status: "Credit Hold", label: "Place customer on credit hold", icon: Ban },
      { status: "Blocked", label: "Block customer", icon: Lock },
      { status: "Inactive", label: "Set customer inactive", icon: Archive },
    ];
  }
  if (customer.status === "Credit Hold") {
    return [
      { status: "Active", label: "Release credit hold", icon: Unlock },
      { status: "Blocked", label: "Block customer", icon: Lock },
      { status: "Inactive", label: "Set customer inactive", icon: Archive },
    ];
  }
  if (customer.status === "Blocked") {
    return [
      { status: "Credit Hold", label: "Move customer to credit hold", icon: Ban },
      { status: "Inactive", label: "Set customer inactive", icon: Archive },
    ];
  }
  return [];
}


function CashReceiptModal({
  busy,
  customers,
  eligibleInvoices,
  errors,
  fiscalPeriods,
  form,
  modal,
  onAddApplication,
  onApplicationChange,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  onRemoveApplication,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewReceipt = preview?.preview?.cash_receipt;
  const invoiceUpdates = preview?.preview?.invoice_balance_updates ?? [];
  const accountingImpact = preview?.preview?.accounting_impact;
  const totals = cashReceiptTotals(form);
  const activeCustomers = customers.filter((customer) => customer.status === "Active");
  const activeCustomerIds = new Set(activeCustomers.map((customer) => customer.customer_id));
  const selectedLineIds = new Set(form.applications.map((line) => line.ar_invoice_id));
  const selectableInvoices = eligibleInvoices.filter((invoice) => {
    if (selectedLineIds.has(invoice.ar_invoice_id)) return false;
    if (!form.customer_id) return true;
    return invoice.customer_id === form.customer_id;
  });
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");
  const isAction = modal.mode === "action";
  const needsPosting = isAction && modal.action === "post";
  const needsVoidReason = isAction && modal.action === "void";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Cash Receipts</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {isAction ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.cashReceipt.receipt_number} from {modal.cashReceipt.status} to {modal.targetStatus}
            </strong>
            <p>
              Cash Receipt actions are previewed before commit. Posting reduces eligible AR invoice open balances; void reverses posted applications when balances are unchanged.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {needsPosting && (
              <div className="form-grid">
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
                    {form.period_id && !openPeriods.some((period) => period.period_id === form.period_id) && (
                      <option value={form.period_id}>{form.period_id}</option>
                    )}
                    {openPeriods.map((period) => (
                      <option key={period.period_id} value={period.period_id}>
                        {period.fiscal_year} P{period.period_number} - {period.period_name}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            )}
            {needsVoidReason && (
              <label className="form-field">
                <span>Void reason</span>
                <input
                  onChange={(event) => onFormChange("void_reason", event.target.value)}
                  value={form.void_reason}
                />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Receipt number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("receipt_number", event.target.value)}
                  value={form.receipt_number}
                />
              </label>
              <label className="form-field">
                <span>Customer</span>
                <select
                  onChange={(event) => onFormChange("customer_id", event.target.value)}
                  value={form.customer_id}
                >
                  <option value="">Select customer</option>
                  {form.customer_id && !activeCustomerIds.has(form.customer_id) && (
                    <option value={form.customer_id}>{form.customer_id}</option>
                  )}
                  {activeCustomers.map((customer) => (
                    <option key={customer.customer_id} value={customer.customer_id}>
                      {customer.customer_number} - {customer.customer_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Receipt date</span>
                <input
                  onChange={(event) => onFormChange("receipt_date", event.target.value)}
                  type="date"
                  value={form.receipt_date}
                />
              </label>
              <label className="form-field">
                <span>Payment method</span>
                <select
                  onChange={(event) => onFormChange("payment_method", event.target.value)}
                  value={form.payment_method}
                >
                  {!cashReceiptPaymentMethods.includes(form.payment_method) && <option value={form.payment_method}>{form.payment_method}</option>}
                  {cashReceiptPaymentMethods.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Payment reference</span>
                <input
                  onChange={(event) => onFormChange("payment_reference", event.target.value)}
                  value={form.payment_reference}
                />
              </label>
              <label className="form-field">
                <span>Currency</span>
                <select
                  onChange={(event) => onFormChange("currency", event.target.value)}
                  value={form.currency}
                >
                  {!customerCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {customerCurrencies.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Receipt amount</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("receipt_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.receipt_amount}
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
                <span>Notes</span>
                <input
                  onChange={(event) => onFormChange("notes", event.target.value)}
                  value={form.notes}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Invoice Applications</span>
                  <strong>Apply cash to eligible Posted invoices; discounts and writeoffs reduce invoice balance but not applied cash</strong>
                </div>
                <div className="table-actions">
                  <select
                    aria-label="Eligible AR invoice"
                    disabled={busy || !form.customer_id}
                    onChange={(event) => onFormChange("selected_invoice_id", event.target.value)}
                    value={form.selected_invoice_id}
                  >
                    <option value="">Select eligible invoice</option>
                    {selectableInvoices.map((invoice) => (
                      <option key={invoice.ar_invoice_id} value={invoice.ar_invoice_id}>
                        {invoice.invoice_number} - {invoice.customer_number || invoice.customer_id} - {formatMoney(invoice.open_amount)}
                      </option>
                    ))}
                  </select>
                  <button
                    className="control-button compact"
                    disabled={busy || !form.selected_invoice_id}
                    onClick={onAddApplication}
                    type="button"
                  >
                    <Plus size={16} />
                    <span>Add Invoice</span>
                  </button>
                </div>
              </div>
              <div className="cash-receipt-line-grid header" aria-hidden="true">
                <span>Invoice</span>
                <span>Open before</span>
                <span>Apply</span>
                <span>Discount</span>
                <span>Writeoff</span>
                <span>Open after</span>
                <span>Status</span>
                <span>Memo</span>
                <span />
              </div>
              {form.applications.length ? (
                form.applications.map((line, index) => {
                  const openAfter = cashReceiptOpenAfter(line);
                  const reduction = cashReceiptApplicationReduction(line);
                  const nextStatus = reduction > 0 ? (Number(openAfter) <= 0 ? "Paid" : "Partially Paid") : line.invoice_payment_status_before;
                  return (
                    <div className="cash-receipt-line-grid" key={`cash-receipt-line-${line.ar_invoice_id || index}`}>
                      <output aria-label={`Cash receipt line ${index + 1} invoice`}>
                        {line.invoice_number || line.ar_invoice_id}
                      </output>
                      <output aria-label={`Cash receipt line ${index + 1} open before`}>
                        {formatMoney(line.invoice_open_amount_before)}
                      </output>
                      <input
                        aria-label={`Cash receipt line ${index + 1} application amount`}
                        min="0"
                        onChange={(event) => onApplicationChange(index, "application_amount", event.target.value)}
                        step="0.01"
                        type="number"
                        value={line.application_amount}
                      />
                      <input
                        aria-label={`Cash receipt line ${index + 1} discount taken`}
                        min="0"
                        onChange={(event) => onApplicationChange(index, "discount_taken", event.target.value)}
                        step="0.01"
                        type="number"
                        value={line.discount_taken}
                      />
                      <input
                        aria-label={`Cash receipt line ${index + 1} writeoff amount`}
                        min="0"
                        onChange={(event) => onApplicationChange(index, "writeoff_amount", event.target.value)}
                        step="0.01"
                        type="number"
                        value={line.writeoff_amount}
                      />
                      <output aria-label={`Cash receipt line ${index + 1} open after`}>
                        {formatMoney(openAfter)}
                      </output>
                      <output aria-label={`Cash receipt line ${index + 1} payment status`}>{nextStatus}</output>
                      <input
                        aria-label={`Cash receipt line ${index + 1} memo`}
                        onChange={(event) => onApplicationChange(index, "memo", event.target.value)}
                        value={line.memo}
                      />
                      <button
                        className="icon-button"
                        disabled={busy}
                        onClick={() => onRemoveApplication(index)}
                        title="Remove application"
                        type="button"
                      >
                        <X size={15} />
                      </button>
                    </div>
                  );
                })
              ) : (
                <div className="empty-state">Leave the grid empty to hold the full receipt as unapplied cash.</div>
              )}
            </div>

            <div className={totals.unappliedAmount < 0 ? "journal-totals out-of-balance" : "journal-totals balanced"}>
              <div>
                <span>Receipt</span>
                <strong>{formatMoney(totals.receiptAmount)}</strong>
              </div>
              <div>
                <span>Applied cash</span>
                <strong>{formatMoney(totals.appliedAmount)}</strong>
              </div>
              <div>
                <span>Invoice reduction</span>
                <strong>{formatMoney(totals.invoiceReduction)}</strong>
              </div>
              <div>
                <span>Unapplied</span>
                <strong>{formatMoney(totals.unappliedAmount)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewReceipt && (
          <div className="preview-summary">
            <div>
              <span>Receipt</span>
              <strong>{previewReceipt.receipt_number}</strong>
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
              <span>Receipt amount</span>
              <strong>{formatMoney(previewReceipt.receipt_amount)}</strong>
            </div>
            <div>
              <span>Applied</span>
              <strong>{formatMoney(previewReceipt.applied_amount)}</strong>
            </div>
            <div>
              <span>Unapplied</span>
              <strong>{formatMoney(previewReceipt.unapplied_amount)}</strong>
            </div>
            <div>
              <span>Applications</span>
              <strong>{formatNumber(preview.preview.applications?.length ?? 0)}</strong>
            </div>
          </div>
        )}

        {accountingImpact && (
          <div className="preview-summary">
            <div>
              <span>Cash debit</span>
              <strong>{formatMoney(accountingImpact.cash_debit)}</strong>
            </div>
            <div>
              <span>AR reduction</span>
              <strong>{formatMoney(accountingImpact.accounts_receivable_reduction)}</strong>
            </div>
            <div>
              <span>Unapplied</span>
              <strong>{formatMoney(accountingImpact.unapplied_cash)}</strong>
            </div>
            <div>
              <span>GL journal</span>
              <strong>{accountingImpact.journal_creation === "not_implemented" ? "Future" : "Ready"}</strong>
            </div>
          </div>
        )}

        {invoiceUpdates.length > 0 && (
          <div className="preview-summary">
            <div>
              <span>Invoice updates</span>
              <strong>{formatNumber(invoiceUpdates.length)}</strong>
            </div>
            <div>
              <span>First invoice</span>
              <strong>{invoiceUpdates[0]?.invoice_number ?? "Pending"}</strong>
            </div>
            <div>
              <span>Open before</span>
              <strong>{formatMoney(invoiceUpdates[0]?.open_amount_before)}</strong>
            </div>
            <div>
              <span>Open after</span>
              <strong>{formatMoney(invoiceUpdates[0]?.open_amount_after)}</strong>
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


function ArInvoiceModal({
  accounts,
  busy,
  customers,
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
  const previewInvoice = preview?.preview?.invoice;
  const accountingImpact = preview?.preview?.accounting_impact;
  const totals = arInvoiceTotals(form, previewInvoice?.status);
  const activeCustomers = customers.filter((customer) => customer.status === "Active");
  const activeCustomerIds = new Set(activeCustomers.map((customer) => customer.customer_id));
  const selectedCustomer = customers.find((customer) => customer.customer_id === form.customer_id);
  const accountOptions = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  const accountCodes = new Set(accountOptions.map((account) => account.account_code));
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");
  const isAction = modal.mode === "action";
  const needsReason = isAction && ["reject", "void"].includes(modal.action);
  const needsPosting = isAction && modal.action === "post";
  const creditHoldWarning = selectedCustomer?.status === "Credit Hold" || selectedCustomer?.credit_hold;
  const debitCount = accountingImpact?.debits?.length ?? 0;
  const creditCount = accountingImpact?.credits?.length ?? 0;
  const creditTotal = (accountingImpact?.credits ?? []).reduce((total, item) => total + Number(item.amount || 0), 0);

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>AR Invoices</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {isAction ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.invoice.invoice_number} from {modal.invoice.status} to {modal.targetStatus}
            </strong>
            <p>
              AR invoice actions are previewed before commit. Posted invoices expose open amount for future Cash Receipts and AR Aging.
            </p>
            {creditHoldWarning && (
              <div className="validation-list" role="alert">
                <div>
                  <strong>Credit hold</strong>
                  <span>Selected customer is on Credit Hold. Posting requires an override and reason.</span>
                </div>
              </div>
            )}
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {needsPosting && (
              <div className="form-grid">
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
                    {form.period_id && !openPeriods.some((period) => period.period_id === form.period_id) && (
                      <option value={form.period_id}>{form.period_id}</option>
                    )}
                    {openPeriods.map((period) => (
                      <option key={period.period_id} value={period.period_id}>
                        {period.fiscal_year} P{period.period_number} - {period.period_name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="form-field checkbox-field">
                  <span>Credit hold override</span>
                  <input
                    checked={form.credit_hold_override}
                    onChange={(event) => onFormChange("credit_hold_override", event.target.checked)}
                    type="checkbox"
                  />
                </label>
                <label className="form-field span-2">
                  <span>Override reason</span>
                  <input
                    onChange={(event) => onFormChange("credit_hold_override_reason", event.target.value)}
                    value={form.credit_hold_override_reason}
                  />
                </label>
              </div>
            )}
            {needsReason && (
              <label className="form-field">
                <span>Reason</span>
                <input
                  onChange={(event) => onFormChange("reason", event.target.value)}
                  value={form.reason}
                />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Invoice number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("invoice_number", event.target.value)}
                  value={form.invoice_number}
                />
              </label>
              <label className="form-field">
                <span>Customer</span>
                <select
                  onChange={(event) => onFormChange("customer_id", event.target.value)}
                  value={form.customer_id}
                >
                  <option value="">Select customer</option>
                  {form.customer_id && !activeCustomerIds.has(form.customer_id) && (
                    <option value={form.customer_id}>{form.customer_id}</option>
                  )}
                  {activeCustomers.map((customer) => (
                    <option key={customer.customer_id} value={customer.customer_id}>
                      {customer.customer_number} - {customer.customer_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Invoice date</span>
                <input
                  onChange={(event) => onFormChange("invoice_date", event.target.value)}
                  type="date"
                  value={form.invoice_date}
                />
              </label>
              <label className="form-field">
                <span>Due date</span>
                <input
                  onChange={(event) => onFormChange("due_date", event.target.value)}
                  type="date"
                  value={form.due_date}
                />
              </label>
              <label className="form-field">
                <span>Payment terms</span>
                <select
                  onChange={(event) => onFormChange("payment_terms", event.target.value)}
                  value={form.payment_terms}
                >
                  {!customerPaymentTerms.includes(form.payment_terms) && <option value={form.payment_terms}>{form.payment_terms}</option>}
                  {customerPaymentTerms.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Currency</span>
                <select
                  onChange={(event) => onFormChange("currency", event.target.value)}
                  value={form.currency}
                >
                  {!customerCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {customerCurrencies.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Tax</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("tax_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.tax_amount}
                />
              </label>
              <label className="form-field">
                <span>Shipping</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("shipping_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.shipping_amount}
                />
              </label>
              <label className="form-field">
                <span>Discount</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("discount_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.discount_amount}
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
                <span>Notes</span>
                <input
                  onChange={(event) => onFormChange("notes", event.target.value)}
                  value={form.notes}
                />
              </label>
            </div>

            {creditHoldWarning && (
              <div className="validation-list" role="alert">
                <div>
                  <strong>Credit hold</strong>
                  <span>Credit Hold customers cannot be posted without a documented override.</span>
                </div>
              </div>
            )}

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Invoice Lines</span>
                  <strong>Line amount is calculated from quantity and unit price; revenue account is optional but validated when supplied</strong>
                </div>
                <button className="control-button compact" disabled={busy} onClick={onAddLine} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              <div className="ap-invoice-line-grid header" aria-hidden="true">
                <span>Description</span>
                <span>Category</span>
                <span>Qty</span>
                <span>Unit price</span>
                <span>Amount</span>
                <span>Revenue</span>
                <span>Department</span>
                <span>Project</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="ap-invoice-line-grid" key={`ar-invoice-line-${index + 1}`}>
                  <input
                    aria-label={`AR invoice line ${index + 1} description`}
                    onChange={(event) => onLineChange(index, "item_description", event.target.value)}
                    value={line.item_description}
                  />
                  <select
                    aria-label={`AR invoice line ${index + 1} category`}
                    onChange={(event) => onLineChange(index, "category", event.target.value)}
                    value={line.category}
                  >
                    {!requisitionCategories.includes(line.category) && <option value={line.category}>{line.category}</option>}
                    {requisitionCategories.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`AR invoice line ${index + 1} quantity`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity}
                  />
                  <input
                    aria-label={`AR invoice line ${index + 1} unit price`}
                    min="0"
                    onChange={(event) => onLineChange(index, "unit_price", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.unit_price}
                  />
                  <output aria-label={`AR invoice line ${index + 1} amount`}>{formatMoney(arInvoiceLineAmount(line))}</output>
                  <select
                    aria-label={`AR invoice line ${index + 1} revenue account`}
                    onChange={(event) => onLineChange(index, "revenue_account_code", event.target.value)}
                    value={line.revenue_account_code}
                  >
                    <option value="">Optional</option>
                    {line.revenue_account_code && !accountCodes.has(line.revenue_account_code) && (
                      <option value={line.revenue_account_code}>{line.revenue_account_code}</option>
                    )}
                    {accountOptions.map((account) => (
                      <option key={account.account_id} value={account.account_code}>
                        {account.account_code} - {account.account_name}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`AR invoice line ${index + 1} department`}
                    onChange={(event) => onLineChange(index, "department", event.target.value)}
                    value={line.department}
                  />
                  <input
                    aria-label={`AR invoice line ${index + 1} project`}
                    onChange={(event) => onLineChange(index, "project", event.target.value)}
                    value={line.project}
                  />
                  <input
                    aria-label={`AR invoice line ${index + 1} memo`}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy || form.lines.length <= 1}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className="journal-totals balanced">
              <div>
                <span>Subtotal</span>
                <strong>{formatMoney(totals.subtotal)}</strong>
              </div>
              <div>
                <span>Tax + shipping</span>
                <strong>{formatMoney(totals.tax + totals.shipping)}</strong>
              </div>
              <div>
                <span>Discount</span>
                <strong>{formatMoney(totals.discount)}</strong>
              </div>
              <div>
                <span>Total</span>
                <strong>{formatMoney(totals.total)}</strong>
              </div>
              <div>
                <span>Open after post</span>
                <strong>{formatMoney(totals.total)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewInvoice && (
          <div className="preview-summary">
            <div>
              <span>Invoice</span>
              <strong>{previewInvoice.invoice_number}</strong>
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
              <strong>{formatMoney(previewInvoice.total_amount)}</strong>
            </div>
            <div>
              <span>Open amount</span>
              <strong>{formatMoney(previewInvoice.open_amount)}</strong>
            </div>
            <div>
              <span>Approval</span>
              <strong>{previewInvoice.approval_status}</strong>
            </div>
            <div>
              <span>Payment</span>
              <strong>{previewInvoice.payment_status}</strong>
            </div>
          </div>
        )}

        {accountingImpact && (
          <div className="preview-summary">
            <div>
              <span>Accounting</span>
              <strong>{accountingImpact.journal_creation === "not_implemented" ? "Preview only" : "Ready"}</strong>
            </div>
            <div>
              <span>Debit lines</span>
              <strong>{formatNumber(debitCount)}</strong>
            </div>
            <div>
              <span>Credit lines</span>
              <strong>{formatNumber(creditCount)}</strong>
            </div>
            <div>
              <span>Credits</span>
              <strong>{formatMoney(creditTotal)}</strong>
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


function CustomerModal({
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
  const previewCustomer = preview?.preview?.customer;

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Customer Management</span>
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
              {modal.customer.customer_number} from {modal.customer.status} to {modal.targetStatus}
            </strong>
            <p>
              Status changes are previewed first and only persist after confirmed commit. Active customers are eligible for future AR invoice creation; Credit Hold, Draft, Blocked, and Inactive customers are not.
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
              <span>Customer number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("customer_number", event.target.value)}
                value={form.customer_number}
              />
            </label>
            <label className="form-field">
              <span>Customer name</span>
              <input
                onChange={(event) => onFormChange("customer_name", event.target.value)}
                value={form.customer_name}
              />
            </label>
            <label className="form-field">
              <span>Customer type</span>
              <select
                onChange={(event) => onFormChange("customer_type", event.target.value)}
                value={form.customer_type}
              >
                {!customerTypes.includes(form.customer_type) && <option value={form.customer_type}>{form.customer_type}</option>}
                {customerTypes.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Payment terms</span>
              <select
                onChange={(event) => onFormChange("payment_terms", event.target.value)}
                value={form.payment_terms}
              >
                {!customerPaymentTerms.includes(form.payment_terms) && <option value={form.payment_terms}>{form.payment_terms}</option>}
                {customerPaymentTerms.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Default currency</span>
              <select
                onChange={(event) => onFormChange("default_currency", event.target.value)}
                value={form.default_currency}
              >
                {!customerCurrencies.includes(form.default_currency) && <option value={form.default_currency}>{form.default_currency}</option>}
                {customerCurrencies.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Credit limit</span>
              <input
                onChange={(event) => onFormChange("credit_limit", event.target.value)}
                value={form.credit_limit}
              />
            </label>
            <label className="form-field">
              <span>Tax ID</span>
              <input
                onChange={(event) => onFormChange("tax_id", event.target.value)}
                value={form.tax_id}
              />
            </label>
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select
                  onChange={(event) => onFormChange("status", event.target.value)}
                  value={form.status}
                >
                  {customerStatuses.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field span-2">
              <span>Billing address line 1</span>
              <input
                onChange={(event) => onFormChange("billing_address_line1", event.target.value)}
                value={form.billing_address_line1}
              />
            </label>
            <label className="form-field span-2">
              <span>Billing address line 2</span>
              <input
                onChange={(event) => onFormChange("billing_address_line2", event.target.value)}
                value={form.billing_address_line2}
              />
            </label>
            <label className="form-field">
              <span>Billing city</span>
              <input
                onChange={(event) => onFormChange("billing_city", event.target.value)}
                value={form.billing_city}
              />
            </label>
            <label className="form-field">
              <span>Billing state</span>
              <input
                onChange={(event) => onFormChange("billing_state", event.target.value)}
                value={form.billing_state}
              />
            </label>
            <label className="form-field">
              <span>Billing postal code</span>
              <input
                onChange={(event) => onFormChange("billing_postal_code", event.target.value)}
                value={form.billing_postal_code}
              />
            </label>
            <label className="form-field">
              <span>Billing country</span>
              <input
                onChange={(event) => onFormChange("billing_country", event.target.value)}
                value={form.billing_country}
              />
            </label>
            <label className="form-field span-2">
              <span>Shipping address line 1</span>
              <input
                onChange={(event) => onFormChange("shipping_address_line1", event.target.value)}
                value={form.shipping_address_line1}
              />
            </label>
            <label className="form-field span-2">
              <span>Shipping address line 2</span>
              <input
                onChange={(event) => onFormChange("shipping_address_line2", event.target.value)}
                value={form.shipping_address_line2}
              />
            </label>
            <label className="form-field">
              <span>Shipping city</span>
              <input
                onChange={(event) => onFormChange("shipping_city", event.target.value)}
                value={form.shipping_city}
              />
            </label>
            <label className="form-field">
              <span>Shipping state</span>
              <input
                onChange={(event) => onFormChange("shipping_state", event.target.value)}
                value={form.shipping_state}
              />
            </label>
            <label className="form-field">
              <span>Shipping postal code</span>
              <input
                onChange={(event) => onFormChange("shipping_postal_code", event.target.value)}
                value={form.shipping_postal_code}
              />
            </label>
            <label className="form-field">
              <span>Shipping country</span>
              <input
                onChange={(event) => onFormChange("shipping_country", event.target.value)}
                value={form.shipping_country}
              />
            </label>
            <label className="form-field">
              <span>Contact name</span>
              <input
                onChange={(event) => onFormChange("contact_name", event.target.value)}
                value={form.contact_name}
              />
            </label>
            <label className="form-field">
              <span>Contact email</span>
              <input
                onChange={(event) => onFormChange("contact_email", event.target.value)}
                type="email"
                value={form.contact_email}
              />
            </label>
            <label className="form-field">
              <span>Contact phone</span>
              <input
                onChange={(event) => onFormChange("contact_phone", event.target.value)}
                value={form.contact_phone}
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
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewCustomer && (
          <div className="preview-summary">
            <div>
              <span>Customer</span>
              <strong>
                {previewCustomer.customer_number} - {previewCustomer.customer_name}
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
              <span>Invoice eligibility</span>
              <strong>{preview.preview.invoice_eligible_after_commit ? "Eligible" : "Not eligible"}</strong>
            </div>
            <div>
              <span>Credit hold</span>
              <strong>{preview.preview.credit_hold_after_commit ? "On hold" : "Clear"}</strong>
            </div>
            <div>
              <span>Credit limit</span>
              <strong>{formatMoney(previewCustomer.credit_limit)}</strong>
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
