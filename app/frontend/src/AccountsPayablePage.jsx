import { Activity, AlertTriangle, Archive, Ban, CheckCircle2, CircleDollarSign, ClipboardCheck, ClipboardList, Edit3, Eye, FileOutput, Lock, Play, Plus, RefreshCw, Save, Unlock, X } from "lucide-react";

const vendorStatuses = ["Draft", "Active", "On Hold", "Blocked", "Inactive"];
const vendorTypes = ["Supplier", "Service Provider", "Contractor", "Tax Authority", "Other"];
const vendorPaymentTerms = ["Due on Receipt", "Net 15", "Net 30", "Net 45", "Net 60"];
const vendorCurrencies = ["USD", "CAD", "EUR", "GBP", "JPY"];
const requisitionCategories = ["Supplies", "Services", "Equipment", "Maintenance", "Software", "Other"];
const apInvoiceTypes = ["Non-PO", "PO-Backed"];
const paymentMethods = ["ACH", "Check", "Wire", "Virtual Card", "Manual"];

function apInvoiceLineAmount(line) {
  const quantity = Number(line.quantity_invoiced || 0);
  const unitPrice = Number(line.unit_price || 0);
  if (!Number.isFinite(quantity) || !Number.isFinite(unitPrice)) return "0.00";
  return (quantity * unitPrice).toFixed(2);
}


function apInvoiceTotals(form) {
  const subtotal = form.lines.reduce((total, line) => total + Number(apInvoiceLineAmount(line)), 0);
  const tax = Number(form.tax_amount || 0);
  const shipping = Number(form.shipping_amount || 0);
  return {
    subtotal,
    tax: Number.isFinite(tax) ? tax : 0,
    shipping: Number.isFinite(shipping) ? shipping : 0,
    total: subtotal + (Number.isFinite(tax) ? tax : 0) + (Number.isFinite(shipping) ? shipping : 0),
  };
}


function paymentRunLineNet(line) {
  const paymentAmount = Number(line.payment_amount || 0);
  const discountAmount = Number(line.discount_amount || 0);
  if (!Number.isFinite(paymentAmount) || !Number.isFinite(discountAmount)) return "0.00";
  return (paymentAmount - discountAmount).toFixed(2);
}


function paymentRunTotals(form) {
  const total = form.lines.reduce((sum, line) => sum + Number(paymentRunLineNet(line)), 0);
  return {
    invoiceCount: form.lines.length,
    totalPaymentAmount: Number.isFinite(total) ? total : 0,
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


export function AccountsPayablePage({
  accounts,
  apInvoiceBusy,
  apInvoiceErrors,
  apInvoiceForm,
  apInvoiceLoading,
  apInvoiceModal,
  apInvoicePreview,
  apInvoices,
  busy,
  eligiblePaymentInvoices,
  errors,
  fiscalPeriods,
  form,
  loading,
  modal,
  onAddApInvoiceLine,
  onAddPaymentRunLine,
  onApInvoiceAction,
  onApInvoiceFormChange,
  onApInvoiceLineChange,
  onCloseModal,
  onCloseApInvoiceModal,
  onClosePaymentRunModal,
  onCommit,
  onCommitApInvoice,
  onCommitPaymentRun,
  onCreate,
  onCreateApInvoice,
  onCreatePaymentRun,
  onEdit,
  onEditApInvoice,
  onEditPaymentRun,
  onFormChange,
  onOpenFinancialClose,
  onOpenApReports,
  onOpenCashManagement,
  onPaymentRunAction,
  onPaymentRunFormChange,
  onPaymentRunLineChange,
  onPreview,
  onPreviewApInvoice,
  onPreviewPaymentRun,
  onRefresh,
  onRefreshApInvoices,
  onRefreshPaymentRuns,
  onRemoveApInvoiceLine,
  onRemovePaymentRunLine,
  onStatusChange,
  orders,
  paymentRunBusy,
  paymentRunErrors,
  paymentRunForm,
  paymentRunLoading,
  paymentRunModal,
  paymentRunPreview,
  paymentRuns,
  preview,
  receipts,
  vendors,
}) {
  const sortedVendors = [...vendors].sort((left, right) =>
    String(left.vendor_number).localeCompare(String(right.vendor_number)),
  );
  const sortedInvoices = [...apInvoices].sort((left, right) =>
    String(right.invoice_date).localeCompare(String(left.invoice_date)) ||
    String(right.invoice_number).localeCompare(String(left.invoice_number)),
  );
  const sortedPaymentRuns = [...paymentRuns].sort((left, right) =>
    String(right.payment_date).localeCompare(String(left.payment_date)) ||
    String(right.payment_run_number).localeCompare(String(left.payment_run_number)),
  );
  const activeCount = vendors.filter((vendor) => vendor.status === "Active").length;
  const onHoldCount = vendors.filter((vendor) => vendor.status === "On Hold").length;
  const blockedCount = vendors.filter((vendor) => vendor.status === "Blocked").length;
  const pendingApprovalCount = apInvoices.filter((invoice) => invoice.status === "Pending Approval").length;
  const matchExceptionCount = apInvoices.filter((invoice) => invoice.match_status === "Match Exception").length;
  const scheduledRunCount = paymentRuns.filter((run) => run.status === "Scheduled").length;
  const eligiblePaymentAmount = eligiblePaymentInvoices.reduce(
    (total, invoice) => total + Number(invoice.open_amount || invoice.total_amount || 0),
    0,
  );
  const postedOpenAmount = apInvoices
    .filter((invoice) => invoice.status === "Posted" && invoice.payment_status !== "Paid")
    .reduce((total, invoice) => total + Number(invoice.total_amount || 0), 0);
  const matchingEligibleOrders = orders.filter((order) => order.invoice_matching_eligible);

  return (
    <>
      <section className="status-strip compact" aria-label="Accounts Payable Vendor Management status">
        <Metric label="Vendors" value={formatNumber(vendors.length)} tone="teal" />
        <Metric label="Active" value={formatNumber(activeCount)} tone="green" />
        <Metric label="On hold" value={formatNumber(onHoldCount)} tone="amber" />
        <Metric label="Blocked" value={formatNumber(blockedCount)} tone="red" />
        <Metric label="AP invoices" value={formatNumber(apInvoices.length)} tone="teal" />
        <Metric label="Pending approval" value={formatNumber(pendingApprovalCount)} tone="amber" />
        <Metric label="Match exceptions" value={formatNumber(matchExceptionCount)} tone="red" />
        <Metric label="Open liability" value={formatMoney(postedOpenAmount)} tone="violet" />
        <Metric label="Payment runs" value={formatNumber(paymentRuns.length)} tone="teal" />
        <Metric label="Pay eligible" value={formatMoney(eligiblePaymentAmount)} tone="green" />
        <Metric label="Scheduled runs" value={formatNumber(scheduledRunCount)} tone="amber" />
      </section>

      <section className="content-grid">
        <Panel title="Vendor Management" meta={loading ? "loading" : `${vendors.length} vendors`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Govern supplier master data with non-mutating previews, confirmed commits, Active-only transaction eligibility, and Accounts Payable audit events.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={busy} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={busy} onClick={onCreate} type="button">
                <Plus size={16} />
                <span>Create Vendor</span>
              </button>
            </div>
          </div>

          {errors.length > 0 && !modal && <ValidationErrors errors={errors} />}

          {sortedVendors.length ? (
            <VendorsTable
              busy={busy}
              onEdit={onEdit}
              onStatusChange={onStatusChange}
              vendors={sortedVendors}
            />
          ) : (
            <div className="empty-state tall">
              No Accounts Payable vendors exist yet. Create the first vendor before AP invoice and procurement workflows are activated.
            </div>
          )}
        </Panel>

        <Panel title="Vendor Governance" meta="ERP-04 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Vendor create, edit, and status changes validate before writing CSV data."],
              ["Commit", "Confirmed", "Commit actions send X-Confirm-Generation: true before persistence."],
              ["Eligibility", "Active only", "AP invoice and PO workflows can transact only with Active vendors."],
              ["Audit", "Appending", "Each vendor commit appends an Accounts Payable workflow operation event."],
            ]}
          />
          <div className="status-detail">
            <strong>Inactive vendor reactivation remains a future explicit workflow.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="AP Invoices" meta={apInvoiceLoading ? "loading" : `${apInvoices.length} invoices`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Enter supplier invoices, preview PO/receipt matching, route approvals, post liabilities, and feed Payment Runs.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={apInvoiceBusy} onClick={onRefreshApInvoices} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={apInvoiceBusy || activeCount === 0}
                onClick={onCreateApInvoice}
                type="button"
              >
                <CircleDollarSign size={16} />
                <span>Create AP Invoice</span>
              </button>
            </div>
          </div>

          {apInvoiceErrors.length > 0 && !apInvoiceModal && <ValidationErrors errors={apInvoiceErrors} />}

          {sortedInvoices.length ? (
            <ApInvoicesTable
              busy={apInvoiceBusy}
              invoices={sortedInvoices}
              onAction={onApInvoiceAction}
              onEdit={onEditApInvoice}
            />
          ) : (
            <div className="empty-state tall">
              No AP invoices exist yet. Create a Non-PO invoice or match a supplier invoice to a received purchase order.
            </div>
          )}
        </Panel>

        <Panel title="Invoice Controls" meta="ERP-05 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, match, submit, approve, reject, post, and void actions validate before writing."],
              ["Matching", "Receipt backed", "PO-backed invoices compare vendor, PO line, received quantity, uninvoiced quantity, and price."],
              ["Posting", "Controlled", "Posting requires an open fiscal period and keeps GL journal automation as a near-term follow-up."],
              ["Payment", "Active", "Posted, unheld, unpaid invoices can be selected by Payment Runs."],
            ]}
          />
          <div className="status-detail">
            <strong>AP Aging and Vendor Balance reports are available in Financial Reporting.</strong>
            <button className="control-button compact" onClick={onOpenApReports} type="button">
              <ClipboardList size={16} />
              <span>Open AP Reports</span>
            </button>
            <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
              <ClipboardCheck size={16} />
              <span>Open Close Dashboard</span>
            </button>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Payment Runs" meta={paymentRunLoading ? "loading" : `${paymentRuns.length} runs`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Batch posted AP invoices, preview cash impact, route approval, schedule payments, and mark paid.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={paymentRunBusy} onClick={onRefreshPaymentRuns} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={paymentRunBusy || eligiblePaymentInvoices.length === 0}
                onClick={onCreatePaymentRun}
                type="button"
              >
                <CircleDollarSign size={16} />
                <span>Create Payment Run</span>
              </button>
            </div>
          </div>

          {paymentRunErrors.length > 0 && !paymentRunModal && <ValidationErrors errors={paymentRunErrors} />}

          {sortedPaymentRuns.length ? (
            <PaymentRunsTable
              busy={paymentRunBusy}
              onAction={onPaymentRunAction}
              onEdit={onEditPaymentRun}
              paymentRuns={sortedPaymentRuns}
            />
          ) : (
            <div className="empty-state tall">
              No payment runs exist yet. Post AP invoices, then create a controlled payment batch from eligible unpaid obligations.
            </div>
          )}
        </Panel>

        <Panel title="Payment Controls" meta="ERP-05 active">
          <ReadinessCards
            cards={[
              ["Eligibility", "Active", "Only Posted, unpaid, unheld invoices with Active vendors can be selected."],
              ["Approval", "Controlled", "Draft payment runs submit to approval before scheduling."],
              ["Scheduling", "Status update", "Scheduled runs set invoice payment status to Payment Scheduled."],
              ["Paid", "Reference required", "Paid commits require a payment reference and set invoices to Paid."],
            ]}
          />
          <div className="status-detail">
            <strong>Payment reversal remains a future integration; Cash Management now hosts bank accounts and cash position.</strong>
            <button className="control-button compact" onClick={onOpenCashManagement} type="button">
              <CircleDollarSign size={16} />
              <span>Open Cash Management</span>
            </button>
          </div>
        </Panel>
      </section>

      {modal && (
        <VendorModal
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
      {apInvoiceModal && (
        <ApInvoiceModal
          accounts={accounts}
          busy={apInvoiceBusy}
          errors={apInvoiceErrors}
          fiscalPeriods={fiscalPeriods}
          form={apInvoiceForm}
          matchingEligibleOrders={matchingEligibleOrders}
          modal={apInvoiceModal}
          onAddLine={onAddApInvoiceLine}
          onClose={onCloseApInvoiceModal}
          onCommit={onCommitApInvoice}
          onFormChange={onApInvoiceFormChange}
          onLineChange={onApInvoiceLineChange}
          onPreview={onPreviewApInvoice}
          onRemoveLine={onRemoveApInvoiceLine}
          preview={apInvoicePreview}
          receipts={receipts}
          vendors={vendors}
        />
      )}
      {paymentRunModal && (
        <PaymentRunModal
          busy={paymentRunBusy}
          eligibleInvoices={eligiblePaymentInvoices}
          errors={paymentRunErrors}
          form={paymentRunForm}
          modal={paymentRunModal}
          onAddLine={onAddPaymentRunLine}
          onClose={onClosePaymentRunModal}
          onCommit={onCommitPaymentRun}
          onFormChange={onPaymentRunFormChange}
          onLineChange={onPaymentRunLineChange}
          onPreview={onPreviewPaymentRun}
          onRemoveLine={onRemovePaymentRunLine}
          preview={paymentRunPreview}
        />
      )}
    </>
  );
}


function PaymentRunsTable({ busy, onAction, onEdit, paymentRuns }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Run</th>
            <th>Date</th>
            <th>Method</th>
            <th>Invoices</th>
            <th>Amount</th>
            <th>Reference</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {paymentRuns.map((run) => (
            <tr key={run.payment_run_id}>
              <td>
                <div className="stacked-cell">
                  <span>{run.payment_run_number}</span>
                  <small>{run.payment_run_id}</small>
                </div>
              </td>
              <td>{run.payment_date}</td>
              <td>{run.payment_method}</td>
              <td>{formatNumber(run.total_invoice_count)}</td>
              <td>{formatMoney(run.total_payment_amount)}</td>
              <td>{run.payment_reference || "Not set"}</td>
              <td>
                <StatusBadge status={run.status} />
              </td>
              <td>{run.updated_at || run.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || run.status !== "Draft"}
                    onClick={() => onEdit(run)}
                    title="Edit draft payment run"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {paymentRunActionsFor(run).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(run, action, status)}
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

function paymentRunActionsFor(run) {
  if (run.status === "Draft") {
    return [
      { action: "submit", status: "Pending Approval", label: "Submit payment run", icon: Play },
      { action: "cancel", status: "Canceled", label: "Cancel draft payment run", icon: Archive },
    ];
  }
  if (run.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve payment run", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject payment run", icon: Ban },
    ];
  }
  if (run.status === "Approved") {
    return [
      { action: "schedule", status: "Scheduled", label: "Schedule payment run", icon: ClipboardCheck },
      { action: "cancel", status: "Canceled", label: "Cancel approved payment run", icon: Archive },
    ];
  }
  if (run.status === "Scheduled") {
    return [
      { action: "paid", status: "Paid", label: "Mark payment run paid", icon: CircleDollarSign },
      { action: "void", status: "Voided", label: "Void scheduled payment run", icon: Archive },
    ];
  }
  if (run.status === "Rejected") {
    return [{ action: "cancel", status: "Canceled", label: "Cancel rejected payment run", icon: Archive }];
  }
  return [];
}

function paymentRunActionTitle(action) {
  const titles = {
    submit: "Submit Payment Run",
    approve: "Approve Payment Run",
    reject: "Reject Payment Run",
    schedule: "Schedule Payment Run",
    paid: "Mark Payment Run Paid",
    cancel: "Cancel Payment Run",
    void: "Void Payment Run",
  };
  return titles[action] ?? "Payment Run Action";
}


function ApInvoicesTable({ busy, invoices, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Invoice</th>
            <th>Vendor</th>
            <th>Type</th>
            <th>Dates</th>
            <th>Total</th>
            <th>Match</th>
            <th>Approval</th>
            <th>Payment</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {invoices.map((invoice) => (
            <tr key={invoice.ap_invoice_id}>
              <td>
                <div className="stacked-cell">
                  <span>{invoice.invoice_number}</span>
                  <small>{invoice.vendor_invoice_number}</small>
                </div>
              </td>
              <td>{invoice.vendor_id}</td>
              <td>{invoice.invoice_type}</td>
              <td>
                <div className="stacked-cell">
                  <span>{invoice.invoice_date}</span>
                  <small>Due {invoice.due_date}</small>
                </div>
              </td>
              <td>{formatMoney(invoice.total_amount)}</td>
              <td>
                <StatusBadge status={invoice.match_status} />
              </td>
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
                    title="Edit draft AP invoice"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {apInvoiceActionsFor(invoice).map(({ action, icon: Icon, label, status }) => (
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

function apInvoiceActionsFor(invoice) {
  if (invoice.status === "Draft") {
    return [
      { action: "submit", status: invoice.invoice_type === "PO-Backed" ? "Pending Match" : "Pending Approval", label: "Submit AP invoice", icon: Play },
      { action: "void", status: "Voided", label: "Void draft AP invoice", icon: Archive },
    ];
  }
  if (invoice.status === "Pending Match" || invoice.status === "Match Exception") {
    return [
      { action: "match", status: "Pending Approval", label: "Match AP invoice", icon: ClipboardCheck },
      { action: "reject", status: "Rejected", label: "Reject AP invoice", icon: Ban },
    ];
  }
  if (invoice.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve AP invoice", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject AP invoice", icon: Ban },
    ];
  }
  if (invoice.status === "Approved") {
    return [{ action: "post", status: "Posted", label: "Post AP invoice", icon: FileOutput }];
  }
  if (invoice.status === "Rejected") {
    return [{ action: "void", status: "Voided", label: "Void rejected AP invoice", icon: Archive }];
  }
  return [];
}

function apInvoiceActionTitle(action) {
  const titles = {
    submit: "Submit AP Invoice",
    match: "Match AP Invoice",
    approve: "Approve AP Invoice",
    reject: "Reject AP Invoice",
    post: "Post AP Invoice",
    void: "Void AP Invoice",
  };
  return titles[action] ?? "AP Invoice Action";
}


function VendorsTable({ busy, onEdit, onStatusChange, vendors }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Vendor</th>
            <th>Name</th>
            <th>Type</th>
            <th>Terms</th>
            <th>Currency</th>
            <th>Contact</th>
            <th>Eligible</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {vendors.map((vendor) => (
            <tr key={vendor.vendor_id}>
              <td>{vendor.vendor_number}</td>
              <td>{vendor.vendor_name}</td>
              <td>{vendor.vendor_type}</td>
              <td>{vendor.payment_terms}</td>
              <td>{vendor.default_currency}</td>
              <td>{vendor.contact_name || vendor.contact_email || "Not set"}</td>
              <td>{vendor.transaction_eligible ? "Eligible" : "Not eligible"}</td>
              <td>
                <StatusBadge status={vendor.status} />
              </td>
              <td>{vendor.updated_at || vendor.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy}
                    onClick={() => onEdit(vendor)}
                    title="Edit vendor"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {vendorStatusActionsFor(vendor).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(vendor, status)}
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

function vendorStatusActionsFor(vendor) {
  if (vendor.status === "Draft") {
    return [
      { status: "Active", label: "Activate vendor", icon: CheckCircle2 },
      { status: "Inactive", label: "Set vendor inactive", icon: Archive },
    ];
  }
  if (vendor.status === "Active") {
    return [
      { status: "On Hold", label: "Place vendor on hold", icon: Ban },
      { status: "Blocked", label: "Block vendor", icon: Lock },
      { status: "Inactive", label: "Set vendor inactive", icon: Archive },
    ];
  }
  if (vendor.status === "On Hold") {
    return [
      { status: "Active", label: "Release vendor hold", icon: Unlock },
      { status: "Blocked", label: "Block vendor", icon: Lock },
      { status: "Inactive", label: "Set vendor inactive", icon: Archive },
    ];
  }
  if (vendor.status === "Blocked") {
    return [
      { status: "On Hold", label: "Move vendor to on hold", icon: Ban },
      { status: "Inactive", label: "Set vendor inactive", icon: Archive },
    ];
  }
  return [];
}


function PaymentRunModal({
  busy,
  eligibleInvoices,
  errors,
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
  const previewRun = preview?.preview?.payment_run;
  const previewLines = preview?.preview?.lines ?? [];
  const paymentStatusUpdates = preview?.preview?.payment_status_updates ?? [];
  const cashImpact = preview?.preview?.cash_impact;
  const totals = paymentRunTotals(form);
  const selectedLineIds = new Set(form.lines.map((line) => line.ap_invoice_id));
  const selectableInvoices = eligibleInvoices.filter((invoice) => !selectedLineIds.has(invoice.ap_invoice_id));
  const isAction = modal.mode === "action";
  const needsReason = isAction && ["reject", "cancel", "void"].includes(modal.action);
  const needsReference = isAction && modal.action === "paid";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Payment Runs</span>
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
              {modal.paymentRun.payment_run_number} from {modal.paymentRun.status} to {modal.targetStatus}
            </strong>
            <p>
              Payment Run actions are previewed before commit. Scheduling and paid commits update AP invoice payment status without posting bank ledger entries.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {needsReference && (
              <label className="form-field">
                <span>Payment reference</span>
                <input
                  onChange={(event) => onFormChange("payment_reference", event.target.value)}
                  value={form.payment_reference}
                />
              </label>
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
                <span>Run number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("payment_run_number", event.target.value)}
                  value={form.payment_run_number}
                />
              </label>
              <label className="form-field">
                <span>Payment date</span>
                <input
                  onChange={(event) => onFormChange("payment_date", event.target.value)}
                  type="date"
                  value={form.payment_date}
                />
              </label>
              <label className="form-field">
                <span>Payment method</span>
                <select
                  onChange={(event) => onFormChange("payment_method", event.target.value)}
                  value={form.payment_method}
                >
                  {!paymentMethods.includes(form.payment_method) && <option value={form.payment_method}>{form.payment_method}</option>}
                  {paymentMethods.map((option) => (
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
                  {!vendorCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {vendorCurrencies.map((option) => (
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
                  <span>Eligible Invoices</span>
                  <strong>Select Posted, unpaid AP invoices and preview payment amounts before commit</strong>
                </div>
                <div className="table-actions">
                  <select
                    aria-label="Eligible AP invoice"
                    disabled={busy}
                    onChange={(event) => onFormChange("selected_invoice_id", event.target.value)}
                    value={form.selected_invoice_id}
                  >
                    <option value="">Select eligible invoice</option>
                    {selectableInvoices.map((invoice) => (
                      <option key={invoice.ap_invoice_id} value={invoice.ap_invoice_id}>
                        {invoice.invoice_number} - {invoice.vendor_id} - {formatMoney(invoice.open_amount ?? invoice.total_amount)}
                      </option>
                    ))}
                  </select>
                  <button
                    className="control-button compact"
                    disabled={busy || !form.selected_invoice_id}
                    onClick={onAddLine}
                    type="button"
                  >
                    <Plus size={16} />
                    <span>Add Invoice</span>
                  </button>
                </div>
              </div>
              <div className="payment-run-line-grid header" aria-hidden="true">
                <span>Invoice</span>
                <span>Vendor</span>
                <span>Due</span>
                <span>Invoice total</span>
                <span>Payment</span>
                <span>Discount</span>
                <span>Net</span>
                <span>Status</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="payment-run-line-grid" key={`payment-run-line-${line.ap_invoice_id || index}`}>
                  <output aria-label={`Payment run line ${index + 1} invoice`}>
                    {line.invoice_number || line.ap_invoice_id}
                  </output>
                  <output aria-label={`Payment run line ${index + 1} vendor`}>{line.vendor_id}</output>
                  <output aria-label={`Payment run line ${index + 1} due date`}>{line.due_date}</output>
                  <output aria-label={`Payment run line ${index + 1} invoice total`}>
                    {formatMoney(line.invoice_total_amount)}
                  </output>
                  <input
                    aria-label={`Payment run line ${index + 1} payment amount`}
                    min="0"
                    onChange={(event) => onLineChange(index, "payment_amount", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.payment_amount}
                  />
                  <input
                    aria-label={`Payment run line ${index + 1} discount amount`}
                    min="0"
                    onChange={(event) => onLineChange(index, "discount_amount", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.discount_amount}
                  />
                  <output aria-label={`Payment run line ${index + 1} net payment`}>
                    {formatMoney(paymentRunLineNet(line))}
                  </output>
                  <output aria-label={`Payment run line ${index + 1} payment status`}>
                    {line.payment_status_after || line.payment_status_before}
                  </output>
                  <input
                    aria-label={`Payment run line ${index + 1} memo`}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy}
                    onClick={() => onRemoveLine(index)}
                    title="Remove invoice"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className="journal-totals balanced">
              <div>
                <span>Invoices</span>
                <strong>{formatNumber(totals.invoiceCount)}</strong>
              </div>
              <div>
                <span>Total payment</span>
                <strong>{formatMoney(totals.totalPaymentAmount)}</strong>
              </div>
              <div>
                <span>Eligible remaining</span>
                <strong>{formatNumber(selectableInvoices.length)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewRun && (
          <div className="preview-summary">
            <div>
              <span>Payment run</span>
              <strong>{previewRun.payment_run_number}</strong>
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
              <span>Invoices</span>
              <strong>{formatNumber(previewRun.total_invoice_count)}</strong>
            </div>
            <div>
              <span>Total</span>
              <strong>{formatMoney(previewRun.total_payment_amount)}</strong>
            </div>
            <div>
              <span>Status updates</span>
              <strong>{formatNumber(paymentStatusUpdates.length)}</strong>
            </div>
            <div>
              <span>Reference</span>
              <strong>{previewRun.payment_reference || "Not set"}</strong>
            </div>
          </div>
        )}

        {cashImpact && (
          <div className="preview-summary">
            <div>
              <span>Cash impact</span>
              <strong>{formatMoney(cashImpact.cash_disbursement)}</strong>
            </div>
            <div>
              <span>Method</span>
              <strong>{cashImpact.payment_method || form.payment_method}</strong>
            </div>
            <div>
              <span>Bank ledger</span>
              <strong>{cashImpact.bank_ledger_posting === "not_implemented" ? "Future" : "Ready"}</strong>
            </div>
          </div>
        )}

        {paymentStatusUpdates.length > 0 && (
          <div className="preview-summary">
            <div>
              <span>Invoice updates</span>
              <strong>{formatNumber(paymentStatusUpdates.length)}</strong>
            </div>
            <div>
              <span>Next status</span>
              <strong>{paymentStatusUpdates[0]?.payment_status_after ?? "No change"}</strong>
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


function ApInvoiceModal({
  accounts,
  busy,
  errors,
  fiscalPeriods,
  form,
  matchingEligibleOrders,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
  receipts,
  vendors,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewInvoice = preview?.preview?.invoice;
  const previewLines = preview?.preview?.lines ?? [];
  const previewMatches = preview?.preview?.matches ?? [];
  const accountingImpact = preview?.preview?.accounting_impact;
  const totals = apInvoiceTotals(form);
  const activeVendors = vendors.filter((vendor) => vendor.status === "Active");
  const activeVendorIds = new Set(activeVendors.map((vendor) => vendor.vendor_id));
  const accountOptions = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  const accountCodes = new Set(accountOptions.map((account) => account.account_code));
  const selectedOrder = modal.order ?? matchingEligibleOrders.find((order) => order.po_id === form.po_id);
  const selectorOrders = selectedOrder && !matchingEligibleOrders.some((order) => order.po_id === selectedOrder.po_id)
    ? [selectedOrder, ...matchingEligibleOrders]
    : matchingEligibleOrders;
  const receiptOptions = receipts.filter((receipt) => receipt.po_id === form.po_id && receipt.status === "Posted");
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");
  const isAction = modal.mode === "action";
  const isPoBacked = form.invoice_type === "PO-Backed";
  const needsReason = isAction && ["reject", "void"].includes(modal.action);
  const needsPosting = isAction && modal.action === "post";
  const showMatchSummary = isAction && modal.action === "match";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>AP Invoices</span>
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
              AP invoice actions are previewed before commit. Matching exceptions block approval and Posted unpaid invoices can feed Payment Runs.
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
                <span>Vendor invoice</span>
                <input
                  onChange={(event) => onFormChange("vendor_invoice_number", event.target.value)}
                  value={form.vendor_invoice_number}
                />
              </label>
              <label className="form-field">
                <span>Vendor</span>
                <select
                  onChange={(event) => onFormChange("vendor_id", event.target.value)}
                  value={form.vendor_id}
                >
                  <option value="">Select vendor</option>
                  {form.vendor_id && !activeVendorIds.has(form.vendor_id) && (
                    <option value={form.vendor_id}>{form.vendor_id}</option>
                  )}
                  {activeVendors.map((vendor) => (
                    <option key={vendor.vendor_id} value={vendor.vendor_id}>
                      {vendor.vendor_number} - {vendor.vendor_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Invoice type</span>
                <select
                  onChange={(event) => onFormChange("invoice_type", event.target.value)}
                  value={form.invoice_type}
                >
                  {apInvoiceTypes.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              {isPoBacked && (
                <>
                  <label className="form-field">
                    <span>Purchase order</span>
                    <select
                      disabled={busy}
                      onChange={(event) => onFormChange("po_id", event.target.value)}
                      value={form.po_id}
                    >
                      <option value="">Select PO</option>
                      {selectorOrders.map((order) => (
                        <option key={order.po_id} value={order.po_id}>
                          {order.po_number} - {order.vendor_id} - received {formatNumber(order.quantity_received_total ?? 0)}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="form-field">
                    <span>Receipt</span>
                    <select
                      onChange={(event) => onFormChange("receipt_id", event.target.value)}
                      value={form.receipt_id}
                    >
                      <option value="">Any posted receipt</option>
                      {receiptOptions.map((receipt) => (
                        <option key={receipt.receipt_id} value={receipt.receipt_id}>
                          {receipt.receipt_number} - qty {formatNumber(receipt.total_quantity_received ?? 0)}
                        </option>
                      ))}
                    </select>
                  </label>
                </>
              )}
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
                  {!vendorPaymentTerms.includes(form.payment_terms) && <option value={form.payment_terms}>{form.payment_terms}</option>}
                  {vendorPaymentTerms.map((option) => (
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
                  {!vendorCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {vendorCurrencies.map((option) => (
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
                <span>Actor</span>
                <input
                  onChange={(event) => onFormChange("actor", event.target.value)}
                  type="email"
                  value={form.actor}
                />
              </label>
              <label className="form-field span-2">
                <span>Hold reason</span>
                <input
                  onChange={(event) => onFormChange("hold_reason", event.target.value)}
                  value={form.hold_reason}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Invoice Lines</span>
                  <strong>{isPoBacked ? "PO-backed lines compare invoice quantity and price to received PO quantities" : "Non-PO lines require active posting GL accounts"}</strong>
                </div>
                <button className="control-button compact" disabled={busy || isPoBacked} onClick={onAddLine} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              <div className="ap-invoice-line-grid header" aria-hidden="true">
                <span>Description</span>
                <span>Category</span>
                <span>PO line</span>
                <span>Received</span>
                <span>Qty</span>
                <span>Unit price</span>
                <span>Amount</span>
                <span>GL account</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="ap-invoice-line-grid" key={`ap-invoice-line-${index + 1}`}>
                  <input
                    aria-label={`AP invoice line ${index + 1} description`}
                    onChange={(event) => onLineChange(index, "item_description", event.target.value)}
                    value={line.item_description}
                  />
                  <select
                    aria-label={`AP invoice line ${index + 1} category`}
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
                  <select
                    aria-label={`AP invoice line ${index + 1} PO line`}
                    disabled={!isPoBacked}
                    onChange={(event) => onLineChange(index, "po_line_id", event.target.value)}
                    value={line.po_line_id}
                  >
                    <option value="">None</option>
                    {selectedOrder?.lines?.map((poLine) => (
                      <option key={poLine.po_line_id} value={poLine.po_line_id}>
                        {poLine.line_number} - {poLine.item_description}
                      </option>
                    ))}
                  </select>
                  <output aria-label={`AP invoice line ${index + 1} received quantity`}>
                    {formatNumber(line.quantity_received || selectedOrder?.lines?.find((item) => item.po_line_id === line.po_line_id)?.quantity_received || 0)}
                  </output>
                  <input
                    aria-label={`AP invoice line ${index + 1} quantity`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity_invoiced", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity_invoiced}
                  />
                  <input
                    aria-label={`AP invoice line ${index + 1} unit price`}
                    min="0"
                    onChange={(event) => onLineChange(index, "unit_price", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.unit_price}
                  />
                  <output aria-label={`AP invoice line ${index + 1} amount`}>{formatMoney(apInvoiceLineAmount(line))}</output>
                  <select
                    aria-label={`AP invoice line ${index + 1} GL account`}
                    onChange={(event) => onLineChange(index, "gl_account_code", event.target.value)}
                    value={line.gl_account_code}
                  >
                    <option value="">Optional</option>
                    {line.gl_account_code && !accountCodes.has(line.gl_account_code) && (
                      <option value={line.gl_account_code}>{line.gl_account_code}</option>
                    )}
                    {accountOptions.map((account) => (
                      <option key={account.account_id} value={account.account_code}>
                        {account.account_code} - {account.account_name}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`AP invoice line ${index + 1} memo`}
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
                <span>Total</span>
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
              <span>Match</span>
              <strong>{previewInvoice.match_status}</strong>
            </div>
            <div>
              <span>Total</span>
              <strong>{formatMoney(previewInvoice.total_amount)}</strong>
            </div>
            <div>
              <span>Payment</span>
              <strong>{previewInvoice.payment_status}</strong>
            </div>
            <div>
              <span>Lines</span>
              <strong>{formatNumber(previewLines.length)}</strong>
            </div>
          </div>
        )}

        {showMatchSummary && previewMatches.length > 0 && (
          <div className="preview-summary">
            <div>
              <span>Matched lines</span>
              <strong>{formatNumber(previewMatches.filter((match) => match.match_status === "Matched").length)}</strong>
            </div>
            <div>
              <span>Exceptions</span>
              <strong>{formatNumber(previewMatches.filter((match) => match.match_status === "Match Exception").length)}</strong>
            </div>
            <div>
              <span>Quantity variance</span>
              <strong>{formatNumber(previewMatches.reduce((total, match) => total + Number(match.quantity_variance || 0), 0))}</strong>
            </div>
            <div>
              <span>Price variance</span>
              <strong>{formatMoney(previewMatches.reduce((total, match) => total + Number(match.price_variance || 0), 0))}</strong>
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
              <span>Debit rows</span>
              <strong>{formatNumber(accountingImpact.debits?.length ?? 0)}</strong>
            </div>
            <div>
              <span>AP credit</span>
              <strong>{formatMoney(accountingImpact.credit?.credit ?? 0)}</strong>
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


function VendorModal({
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
  const previewVendor = preview?.preview?.vendor;
  const bankingSummary = preview?.request_summary?.banking_reference_changed
    ? "Change flagged"
    : preview?.request_summary?.banking_reference_supplied
    ? "Supplied"
    : "No change";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Vendor Management</span>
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
              {modal.vendor.vendor_number} from {modal.vendor.status} to {modal.targetStatus}
            </strong>
            <p>
              Status changes are previewed first and only persist after confirmed commit. Only Active vendors are eligible for AP invoice, payment run, and procurement transactions.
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
              <span>Vendor number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("vendor_number", event.target.value)}
                value={form.vendor_number}
              />
            </label>
            <label className="form-field">
              <span>Vendor name</span>
              <input
                onChange={(event) => onFormChange("vendor_name", event.target.value)}
                value={form.vendor_name}
              />
            </label>
            <label className="form-field">
              <span>Vendor type</span>
              <select
                onChange={(event) => onFormChange("vendor_type", event.target.value)}
                value={form.vendor_type}
              >
                {!vendorTypes.includes(form.vendor_type) && <option value={form.vendor_type}>{form.vendor_type}</option>}
                {vendorTypes.map((option) => (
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
                {!vendorPaymentTerms.includes(form.payment_terms) && <option value={form.payment_terms}>{form.payment_terms}</option>}
                {vendorPaymentTerms.map((option) => (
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
                {!vendorCurrencies.includes(form.default_currency) && <option value={form.default_currency}>{form.default_currency}</option>}
                {vendorCurrencies.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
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
                  {vendorStatuses.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Country</span>
              <input
                onChange={(event) => onFormChange("country", event.target.value)}
                value={form.country}
              />
            </label>
            <label className="form-field span-2">
              <span>Address line 1</span>
              <input
                onChange={(event) => onFormChange("address_line1", event.target.value)}
                value={form.address_line1}
              />
            </label>
            <label className="form-field span-2">
              <span>Address line 2</span>
              <input
                onChange={(event) => onFormChange("address_line2", event.target.value)}
                value={form.address_line2}
              />
            </label>
            <label className="form-field">
              <span>City</span>
              <input
                onChange={(event) => onFormChange("city", event.target.value)}
                value={form.city}
              />
            </label>
            <label className="form-field">
              <span>State</span>
              <input
                onChange={(event) => onFormChange("state", event.target.value)}
                value={form.state}
              />
            </label>
            <label className="form-field">
              <span>Postal code</span>
              <input
                onChange={(event) => onFormChange("postal_code", event.target.value)}
                value={form.postal_code}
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
              <span>Banking reference</span>
              <input
                onChange={(event) => onFormChange("banking_reference", event.target.value)}
                value={form.banking_reference}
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

        {previewVendor && (
          <div className="preview-summary">
            <div>
              <span>Vendor</span>
              <strong>
                {previewVendor.vendor_number} - {previewVendor.vendor_name}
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
              <span>Eligibility</span>
              <strong>{preview.preview.transaction_eligible_after_commit ? "Eligible" : "Not eligible"}</strong>
            </div>
            <div>
              <span>Banking</span>
              <strong>{bankingSummary}</strong>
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
