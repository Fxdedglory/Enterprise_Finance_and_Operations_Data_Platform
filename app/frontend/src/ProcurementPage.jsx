import { Archive, Ban, CheckCircle2, ClipboardCheck, Edit3, Eye, FileOutput, PackageSearch, Play, Plus, RefreshCw, Save, X } from "lucide-react";

const vendorPaymentTerms = ["Due on Receipt", "Net 15", "Net 30", "Net 45", "Net 60"];
const requisitionCategories = ["Supplies", "Services", "Equipment", "Maintenance", "Software", "Other"];
const requisitionCurrencies = ["USD", "CAD", "EUR", "GBP", "JPY"];
const requisitionApprovalThreshold = 5000;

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

function requisitionLineAmount(line) {
  const quantity = Number(line.quantity || 0);
  const unitPrice = Number(line.unit_price || 0);
  if (!Number.isFinite(quantity) || !Number.isFinite(unitPrice)) return "0.00";
  return (quantity * unitPrice).toFixed(2);
}

function requisitionTotals(lines) {
  return lines.reduce((total, line) => total + Number(requisitionLineAmount(line)), 0);
}

function purchaseOrderLineAmount(line) {
  const quantity = Number(line.quantity_ordered || 0);
  const unitPrice = Number(line.unit_price || 0);
  if (!Number.isFinite(quantity) || !Number.isFinite(unitPrice)) return "0.00";
  return (quantity * unitPrice).toFixed(2);
}

function purchaseOrderTotals(form) {
  const subtotal = form.lines.reduce((total, line) => total + Number(purchaseOrderLineAmount(line)), 0);
  const tax = Number(form.tax_amount || 0);
  const shipping = Number(form.shipping_amount || 0);
  return {
    subtotal,
    tax: Number.isFinite(tax) ? tax : 0,
    shipping: Number.isFinite(shipping) ? shipping : 0,
    total: subtotal + (Number.isFinite(tax) ? tax : 0) + (Number.isFinite(shipping) ? shipping : 0),
  };
}

function receiptTotals(form) {
  return form.lines.reduce((total, line) => total + Number(line.quantity_received || 0), 0);
}

function receiptLineRemainingAfter(line) {
  const ordered = Number(line.quantity_ordered || 0);
  const previouslyReceived = Number(line.quantity_previously_received || 0);
  const receivingNow = Number(line.quantity_received || 0);
  return Math.max(ordered - previouslyReceived - receivingNow, 0);
}
export function ProcurementPage({
  accounts,
  orderBusy,
  orderErrors,
  orderForm,
  orderLoading,
  orderModal,
  orderPreview,
  orders,
  receiptBusy,
  receiptErrors,
  receiptForm,
  receiptLoading,
  receiptModal,
  receiptPreview,
  receipts,
  requisitionBusy,
  requisitionErrors,
  requisitionForm,
  requisitionLoading,
  requisitionModal,
  onAddLine,
  onAddOrderLine,
  onCloseModal,
  onCloseOrderModal,
  onCloseReceiptModal,
  onCommit,
  onCommitOrder,
  onCommitReceipt,
  onCreate,
  onCreateOrder,
  onCreateOrderFromRequisition,
  onCreateReceipt,
  onEdit,
  onEditOrder,
  onFormChange,
  onLineChange,
  onOrderFormChange,
  onOrderLineChange,
  onOrderStatusChange,
  onPreview,
  onPreviewOrder,
  onPreviewReceipt,
  onReceiptFormChange,
  onReceiptLineChange,
  onRefresh,
  onRefreshOrders,
  onRefreshReceipts,
  onRemoveOrderLine,
  onRemoveReceiptLine,
  onRemoveLine,
  onStatusChange,
  onVoidReceipt,
  preview,
  requisitions,
  vendors,
}) {
  const sortedRequisitions = [...requisitions].sort((left, right) =>
    String(right.requested_date).localeCompare(String(left.requested_date)) ||
    String(right.requisition_number).localeCompare(String(left.requisition_number)),
  );
  const sortedOrders = [...orders].sort((left, right) =>
    String(right.order_date).localeCompare(String(left.order_date)) ||
    String(right.po_number).localeCompare(String(left.po_number)),
  );
  const sortedReceipts = [...receipts].sort((left, right) =>
    String(right.received_date).localeCompare(String(left.received_date)) ||
    String(right.receipt_number).localeCompare(String(left.receipt_number)),
  );
  const approvedForPo = requisitions.filter((requisition) => requisition.status === "Approved");
  const receivingEligibleOrders = orders.filter((order) => order.receiving_eligible);
  const pendingCount = requisitions.filter((requisition) => requisition.status === "Pending Approval").length;
  const pendingPoCount = orders.filter((order) => order.status === "Pending Approval").length;
  const postedReceiptCount = receipts.filter((receipt) => receipt.status === "Posted").length;
  const totalReceivedQuantity = receipts.reduce(
    (total, receipt) => total + Number(receipt.total_quantity_received || 0),
    0,
  );

  return (
    <>
      <section className="status-strip compact" aria-label="Procurement workflow status">
        <Metric label="Requisitions" value={formatNumber(requisitions.length)} tone="teal" />
        <Metric label="PO eligible" value={formatNumber(approvedForPo.length)} tone="green" />
        <Metric label="Purchase orders" value={formatNumber(orders.length)} tone="teal" />
        <Metric label="Pending approvals" value={formatNumber(pendingCount + pendingPoCount)} tone="amber" />
        <Metric label="Receiving eligible" value={formatNumber(receivingEligibleOrders.length)} tone="green" />
        <Metric label="Posted receipts" value={formatNumber(postedReceiptCount)} tone="teal" />
        <Metric label="Received qty" value={formatNumber(totalReceivedQuantity)} tone="violet" />
      </section>

      <section className="content-grid">
        <Panel title="Purchase Requisitions" meta={requisitionLoading ? "loading" : `${requisitions.length} requisitions`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Capture internal purchase requests with line-level detail, approval threshold visibility, non-mutating previews, and confirmed commits before PO conversion.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={requisitionBusy} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                aria-label="Create Requisition"
                className="control-button compact primary"
                data-workflow-probe="procurement-create-requisition"
                disabled={requisitionBusy}
                onClick={onCreate}
                type="button"
              >
                <Plus size={16} />
                <span>Create Requisition</span>
              </button>
            </div>
          </div>

          {requisitionErrors.length > 0 && !requisitionModal && <ValidationErrors errors={requisitionErrors} />}

          {sortedRequisitions.length ? (
            <PurchaseRequisitionsTable
              busy={requisitionBusy || orderBusy}
              onEdit={onEdit}
              onCreatePoFromRequisition={onCreateOrderFromRequisition}
              onStatusChange={onStatusChange}
              requisitions={sortedRequisitions}
            />
          ) : (
            <div className="empty-state tall">
              No purchase requisitions exist yet. Create a draft request before purchase order conversion, receiving, and invoice matching.
            </div>
          )}
        </Panel>

        <Panel title="Procurement Control" meta="ERP-04 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, submit, approve, reject, and cancel actions validate before writing."],
              ["Approval", formatMoney(requisitionApprovalThreshold), "Static threshold scaffold; ERP Admin rules will make this configurable later."],
              ["PO Conversion", "Active", "Approved requisitions can create Draft purchase orders and then become Converted to PO."],
              ["Receiving", "Active", "Issued and partially received POs can create posted receipt records with audit append."],
            ]}
          />
          <div className="status-detail">
            <strong>PO revisions, payment reversals, and inventory updates remain future workflows.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Purchase Orders" meta={orderLoading ? "loading" : `${orders.length} purchase orders`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Create vendor-backed purchase orders, convert approved requisitions, move through approval, issue to suppliers, and preserve audit-ready CSV records.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={orderBusy} onClick={onRefreshOrders} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact"
                disabled={orderBusy || approvedForPo.length === 0}
                onClick={() => onCreateOrderFromRequisition()}
                type="button"
              >
                <ClipboardCheck size={16} />
                <span>Create From Requisition</span>
              </button>
              <button className="control-button compact primary" disabled={orderBusy} onClick={onCreateOrder} type="button">
                <Plus size={16} />
                <span>Create PO</span>
              </button>
            </div>
          </div>

          {orderErrors.length > 0 && !orderModal && <ValidationErrors errors={orderErrors} />}

          {sortedOrders.length ? (
            <PurchaseOrdersTable
              busy={orderBusy}
              onEdit={onEditOrder}
              onStatusChange={onOrderStatusChange}
              orders={sortedOrders}
            />
          ) : (
            <div className="empty-state tall">
              No purchase orders exist yet. Create a direct PO or convert an approved requisition before receiving and invoice matching are activated.
            </div>
          )}
        </Panel>

        <Panel title="Purchase Order Control" meta="ERP-04 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, conversion, edit, and status actions validate before writing CSV data."],
              ["Commit", "Confirmed", "Commit actions send X-Confirm-Generation: true before persistence and audit append."],
              ["Receiving", "Active", "Issued and partially received POs expose remaining quantities to the Receiving workflow."],
              ["Invoice Match", "Active", "Receipt-backed quantities feed PO-backed AP invoice matching."],
            ]}
          />
          <div className="status-detail">
            <strong>Issued POs are locked from edits until a future revision workflow is implemented.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Receiving" meta={receiptLoading ? "loading" : `${receipts.length} receipts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Post receipts against issued POs, capture accepted or rejected quantity, update PO receipts, and control voids.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={receiptBusy} onClick={onRefreshReceipts} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={receiptBusy || receivingEligibleOrders.length === 0}
                onClick={() => onCreateReceipt()}
                type="button"
              >
                <PackageSearch size={16} />
                <span>Create Receipt</span>
              </button>
            </div>
          </div>

          {receiptErrors.length > 0 && !receiptModal && <ValidationErrors errors={receiptErrors} />}

          {sortedReceipts.length ? (
            <ReceiptsTable
              busy={receiptBusy}
              onVoid={onVoidReceipt}
              receipts={sortedReceipts}
            />
          ) : (
            <div className="empty-state tall">
              No receipts exist yet. Issue a purchase order, then post receiving against the remaining PO line quantities.
            </div>
          )}
        </Panel>

        <Panel title="Receiving Control" meta="ERP-04 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Receipt create and void paths validate without mutating receipt or PO CSV data."],
              ["Commit", "Confirmed", "Posted receipts require X-Confirm-Generation: true and append Procurement Receiving audit events."],
              ["PO Quantities", "Updating", "Receipt commits update PO line quantity_received and recalculate Partially Received or Received status."],
              ["Matching", "Active", "Receipt-backed PO quantities are exposed to AP invoice matching."],
            ]}
          />
          <div className="status-detail">
            <strong>Over-receipt tolerances remain a future ERP Administration configuration.</strong>
          </div>
        </Panel>
      </section>

      {requisitionModal && (
        <PurchaseRequisitionModal
          accounts={accounts}
          busy={requisitionBusy}
          errors={requisitionErrors}
          form={requisitionForm}
          modal={requisitionModal}
          onAddLine={onAddLine}
          onClose={onCloseModal}
          onCommit={onCommit}
          onFormChange={onFormChange}
          onLineChange={onLineChange}
          onPreview={onPreview}
          onRemoveLine={onRemoveLine}
          preview={preview}
          vendors={vendors}
        />
      )}
      {orderModal && (
        <PurchaseOrderModal
          accounts={accounts}
          approvedRequisitions={approvedForPo}
          busy={orderBusy}
          errors={orderErrors}
          form={orderForm}
          modal={orderModal}
          onAddLine={onAddOrderLine}
          onClose={onCloseOrderModal}
          onCommit={onCommitOrder}
          onFormChange={onOrderFormChange}
          onLineChange={onOrderLineChange}
          onPreview={onPreviewOrder}
          onRemoveLine={onRemoveOrderLine}
          preview={orderPreview}
          vendors={vendors}
        />
      )}
      {receiptModal && (
        <ReceiptModal
          busy={receiptBusy}
          eligibleOrders={receivingEligibleOrders}
          errors={receiptErrors}
          form={receiptForm}
          modal={receiptModal}
          onClose={onCloseReceiptModal}
          onCommit={onCommitReceipt}
          onFormChange={onReceiptFormChange}
          onLineChange={onReceiptLineChange}
          onPreview={onPreviewReceipt}
          onRemoveLine={onRemoveReceiptLine}
          preview={receiptPreview}
        />
      )}
    </>
  );
}

function PurchaseRequisitionsTable({ busy, onCreatePoFromRequisition, onEdit, onStatusChange, requisitions }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Requisition</th>
            <th>Requester</th>
            <th>Department</th>
            <th>Needed by</th>
            <th>Lines</th>
            <th>Total</th>
            <th>Approval</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {requisitions.map((requisition) => (
            <tr key={requisition.requisition_id}>
              <td>{requisition.requisition_number}</td>
              <td>{requisition.requester}</td>
              <td>{requisition.department || requisition.cost_center}</td>
              <td>{requisition.needed_by_date}</td>
              <td>{formatNumber(requisition.line_count ?? 0)}</td>
              <td>{formatMoney(requisition.total_amount)}</td>
              <td>{requisition.approval_status}</td>
              <td>
                <StatusBadge status={requisition.status} />
              </td>
              <td>{requisition.updated_at || requisition.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || requisition.status !== "Draft"}
                    onClick={() => onEdit(requisition)}
                    title="Edit draft requisition"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={busy || requisition.status !== "Approved"}
                    onClick={() => onCreatePoFromRequisition(requisition)}
                    title="Create purchase order from approved requisition"
                    type="button"
                  >
                    <ClipboardCheck size={15} />
                  </button>
                  {purchaseRequisitionActionsFor(requisition).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onStatusChange(requisition, action, status)}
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

function purchaseRequisitionActionsFor(requisition) {
  if (requisition.status === "Draft") {
    return [
      { action: "submit", status: "Pending Approval", label: "Submit requisition", icon: Play },
      { action: "cancel", status: "Canceled", label: "Cancel requisition", icon: Archive },
    ];
  }
  if (requisition.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve requisition", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject requisition", icon: Ban },
    ];
  }
  if (requisition.status === "Rejected") {
    return [{ action: "cancel", status: "Canceled", label: "Cancel rejected requisition", icon: Archive }];
  }
  return [];
}

function requisitionActionTitle(action) {
  const titles = {
    submit: "Submit Requisition",
    approve: "Approve Requisition",
    reject: "Reject Requisition",
    cancel: "Cancel Requisition",
  };
  return titles[action] ?? "Requisition Action";
}

function PurchaseOrdersTable({ busy, onEdit, onStatusChange, orders }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>PO</th>
            <th>Vendor</th>
            <th>Buyer</th>
            <th>Department</th>
            <th>Delivery</th>
            <th>Lines</th>
            <th>Received</th>
            <th>Total</th>
            <th>Approval</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((order) => (
            <tr key={order.po_id}>
              <td>{order.po_number}</td>
              <td>{order.vendor_id}</td>
              <td>{order.buyer}</td>
              <td>{order.department || order.cost_center}</td>
              <td>{order.expected_delivery_date}</td>
              <td>{formatNumber(order.line_count ?? 0)}</td>
              <td>
                <div className="stacked-cell">
                  <span>
                    {formatNumber(order.quantity_received_total ?? 0)} / {formatNumber(order.quantity_ordered_total ?? 0)}
                  </span>
                  <small>
                    {order.receiving_eligible
                      ? `${formatNumber(order.quantity_remaining_total ?? 0)} remaining`
                      : order.status === "Received"
                      ? "Fully received"
                      : "Not eligible"}
                  </small>
                </div>
              </td>
              <td>{formatMoney(order.total_amount)}</td>
              <td>{order.approval_status}</td>
              <td>
                <StatusBadge status={order.status} />
              </td>
              <td>{order.updated_at || order.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || order.status !== "Draft"}
                    onClick={() => onEdit(order)}
                    title="Edit draft purchase order"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {purchaseOrderActionsFor(order).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onStatusChange(order, action, status)}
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

function purchaseOrderActionsFor(order) {
  if (order.status === "Draft") {
    return [
      { action: "submit", status: "Pending Approval", label: "Submit purchase order", icon: Play },
      { action: "cancel", status: "Canceled", label: "Cancel purchase order", icon: Archive },
    ];
  }
  if (order.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve purchase order", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject purchase order", icon: Ban },
    ];
  }
  if (order.status === "Approved") {
    return [
      { action: "issue", status: "Issued", label: "Issue purchase order", icon: FileOutput },
      { action: "cancel", status: "Canceled", label: "Cancel approved purchase order", icon: Archive },
    ];
  }
  if (order.status === "Rejected") {
    return [{ action: "cancel", status: "Canceled", label: "Cancel rejected purchase order", icon: Archive }];
  }
  return [];
}

function purchaseOrderActionTitle(action) {
  const titles = {
    submit: "Submit Purchase Order",
    approve: "Approve Purchase Order",
    reject: "Reject Purchase Order",
    issue: "Issue Purchase Order",
    cancel: "Cancel Purchase Order",
  };
  return titles[action] ?? "Purchase Order Action";
}

function ReceiptsTable({ busy, onVoid, receipts }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Receipt</th>
            <th>PO</th>
            <th>Vendor</th>
            <th>Received date</th>
            <th>Receiver</th>
            <th>Lines</th>
            <th>Quantity</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {receipts.map((receipt) => (
            <tr key={receipt.receipt_id}>
              <td>{receipt.receipt_number}</td>
              <td>
                <div className="stacked-cell">
                  <span>{receipt.po_number || receipt.po_id}</span>
                  <small>{receipt.po_id}</small>
                </div>
              </td>
              <td>{receipt.vendor_id || "Not assigned"}</td>
              <td>{receipt.received_date}</td>
              <td>{receipt.receiver}</td>
              <td>{formatNumber(receipt.line_count ?? 0)}</td>
              <td>{formatNumber(receipt.total_quantity_received ?? 0)}</td>
              <td>
                <StatusBadge status={receipt.status} />
              </td>
              <td>{receipt.updated_at || receipt.created_at || receipt.posted_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || receipt.status !== "Posted"}
                    onClick={() => onVoid(receipt)}
                    title="Void posted receipt"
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

function ReceiptModal({
  busy,
  eligibleOrders,
  errors,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewReceipt = preview?.preview?.receipt;
  const previewLines = preview?.preview?.lines ?? [];
  const previewQuantity = previewLines.reduce((total, line) => total + Number(line.quantity_received || 0), 0);
  const selectedOrder = modal.order ?? eligibleOrders.find((order) => order.po_id === form.po_id);
  const selectorOrders = selectedOrder && !eligibleOrders.some((order) => order.po_id === selectedOrder.po_id)
    ? [selectedOrder, ...eligibleOrders]
    : eligibleOrders;

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Receiving</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "void" ? (
          <div className="status-change-summary">
            <span>Requested reversal</span>
            <strong>
              {modal.receipt.receipt_number} from {modal.receipt.status} to Voided
            </strong>
            <p>
              Voiding reverses receipt-backed PO quantities, recalculates PO receiving status, and appends a Procurement Receiving audit event.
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
              <span>Void reason</span>
              <input
                onChange={(event) => onFormChange("void_reason", event.target.value)}
                value={form.void_reason}
              />
            </label>
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Receipt number</span>
                <input
                  onChange={(event) => onFormChange("receipt_number", event.target.value)}
                  value={form.receipt_number}
                />
              </label>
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
                      {order.po_number} - {order.vendor_id}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Received date</span>
                <input
                  onChange={(event) => onFormChange("received_date", event.target.value)}
                  type="date"
                  value={form.received_date}
                />
              </label>
              <label className="form-field">
                <span>Receiver</span>
                <input
                  onChange={(event) => onFormChange("receiver", event.target.value)}
                  value={form.receiver}
                />
              </label>
              <label className="form-field">
                <span>Packing slip</span>
                <input
                  onChange={(event) => onFormChange("packing_slip_number", event.target.value)}
                  value={form.packing_slip_number}
                />
              </label>
              <label className="form-field">
                <span>Carrier</span>
                <input
                  onChange={(event) => onFormChange("carrier", event.target.value)}
                  value={form.carrier}
                />
              </label>
              <label className="form-field">
                <span>Tracking</span>
                <input
                  onChange={(event) => onFormChange("tracking_number", event.target.value)}
                  value={form.tracking_number}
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
                  <span>Receipt Lines</span>
                  <strong>Remaining quantity is calculated from ordered, previously received, and current receipt quantities</strong>
                </div>
              </div>
              <div className="receipt-line-grid header" aria-hidden="true">
                <span>Description</span>
                <span>Ordered</span>
                <span>Prev received</span>
                <span>Receive</span>
                <span>Accepted</span>
                <span>Rejected</span>
                <span>Remaining</span>
                <span>Reject reason</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="receipt-line-grid" key={`${line.po_line_id || "receipt-line"}-${index + 1}`}>
                  <output aria-label={`Receipt line ${index + 1} description`}>{line.item_description || line.po_line_id}</output>
                  <output aria-label={`Receipt line ${index + 1} ordered`}>{formatNumber(line.quantity_ordered)}</output>
                  <output aria-label={`Receipt line ${index + 1} previously received`}>
                    {formatNumber(line.quantity_previously_received)}
                  </output>
                  <input
                    aria-label={`Receipt line ${index + 1} quantity received`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity_received", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity_received}
                  />
                  <input
                    aria-label={`Receipt line ${index + 1} accepted quantity`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity_accepted", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity_accepted}
                  />
                  <input
                    aria-label={`Receipt line ${index + 1} rejected quantity`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity_rejected", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity_rejected}
                  />
                  <output aria-label={`Receipt line ${index + 1} remaining after receipt`}>
                    {formatNumber(receiptLineRemainingAfter(line))}
                  </output>
                  <input
                    aria-label={`Receipt line ${index + 1} rejection reason`}
                    onChange={(event) => onLineChange(index, "rejection_reason", event.target.value)}
                    value={line.rejection_reason}
                  />
                  <input
                    aria-label={`Receipt line ${index + 1} memo`}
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
                <span>Lines</span>
                <strong>{formatNumber(form.lines.length)}</strong>
              </div>
              <div>
                <span>Receiving now</span>
                <strong>{formatNumber(receiptTotals(form))}</strong>
              </div>
              <div>
                <span>PO status</span>
                <strong>{selectedOrder?.status ?? "Select PO"}</strong>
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
              <span>PO status</span>
              <strong>
                {preview.preview.prior_po_status
                  ? `${preview.preview.prior_po_status} to ${preview.preview.new_po_status}`
                  : preview.preview.new_po_status}
              </strong>
            </div>
            <div>
              <span>Quantity</span>
              <strong>{formatNumber(previewQuantity)}</strong>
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

function PurchaseRequisitionModal({
  accounts,
  busy,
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
  vendors,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewRequisition = preview?.preview?.requisition;
  const previewLines = preview?.preview?.lines ?? [];
  const activeVendors = vendors.filter((vendor) => vendor.status === "Active");
  const accountOptions = accounts.filter(
    (account) => account.status === "Active" && account.is_posting_account,
  );
  const totalAmount = requisitionTotals(form.lines);
  const approvalRequired = totalAmount > requisitionApprovalThreshold;
  const needsReason = modal.mode === "status" && ["reject", "cancel"].includes(modal.action);

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Purchase Requisitions</span>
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
              {modal.requisition.requisition_number} from {modal.requisition.status} to {modal.targetStatus}
            </strong>
            <p>
              Requisition actions are previewed before commit. Approved requisitions can be converted from the Purchase Orders section after approval.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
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
                <span>Requisition number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("requisition_number", event.target.value)}
                  value={form.requisition_number}
                />
              </label>
              <label className="form-field">
                <span>Requester</span>
                <input
                  onChange={(event) => onFormChange("requester", event.target.value)}
                  value={form.requester}
                />
              </label>
              <label className="form-field">
                <span>Department</span>
                <input
                  onChange={(event) => onFormChange("department", event.target.value)}
                  value={form.department}
                />
              </label>
              <label className="form-field">
                <span>Cost center</span>
                <input
                  onChange={(event) => onFormChange("cost_center", event.target.value)}
                  value={form.cost_center}
                />
              </label>
              <label className="form-field">
                <span>Requested date</span>
                <input
                  onChange={(event) => onFormChange("requested_date", event.target.value)}
                  type="date"
                  value={form.requested_date}
                />
              </label>
              <label className="form-field">
                <span>Needed by date</span>
                <input
                  onChange={(event) => onFormChange("needed_by_date", event.target.value)}
                  type="date"
                  value={form.needed_by_date}
                />
              </label>
              <label className="form-field">
                <span>Preferred vendor</span>
                <select
                  onChange={(event) => onFormChange("preferred_vendor_id", event.target.value)}
                  value={form.preferred_vendor_id}
                >
                  <option value="">No preferred vendor</option>
                  {activeVendors.map((vendor) => (
                    <option key={vendor.vendor_id} value={vendor.vendor_id}>
                      {vendor.vendor_number} - {vendor.vendor_name}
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
                  {!requisitionCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {requisitionCurrencies.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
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
                <span>Business justification</span>
                <input
                  onChange={(event) => onFormChange("business_justification", event.target.value)}
                  value={form.business_justification}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Lines</span>
                  <strong>Line amount is calculated from quantity and unit price</strong>
                </div>
                <button className="control-button compact" disabled={busy} onClick={onAddLine} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              <div className="requisition-line-grid header" aria-hidden="true">
                <span>Description</span>
                <span>Category</span>
                <span>Qty</span>
                <span>Unit price</span>
                <span>Amount</span>
                <span>GL account</span>
                <span>Department</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="requisition-line-grid" key={`requisition-line-${index + 1}`}>
                  <input
                    aria-label={`Line ${index + 1} description`}
                    onChange={(event) => onLineChange(index, "item_description", event.target.value)}
                    value={line.item_description}
                  />
                  <select
                    aria-label={`Line ${index + 1} category`}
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
                    aria-label={`Line ${index + 1} quantity`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity}
                  />
                  <input
                    aria-label={`Line ${index + 1} unit price`}
                    min="0"
                    onChange={(event) => onLineChange(index, "unit_price", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.unit_price}
                  />
                  <output aria-label={`Line ${index + 1} amount`}>{formatMoney(requisitionLineAmount(line))}</output>
                  <select
                    aria-label={`Line ${index + 1} GL account`}
                    onChange={(event) => onLineChange(index, "gl_account_code", event.target.value)}
                    value={line.gl_account_code}
                  >
                    <option value="">Optional</option>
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
                    aria-label={`Line ${index + 1} memo`}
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

            <div className={approvalRequired ? "journal-totals out-of-balance" : "journal-totals balanced"}>
              <div>
                <span>Total</span>
                <strong>{formatMoney(totalAmount)}</strong>
              </div>
              <div>
                <span>Lines</span>
                <strong>{formatNumber(form.lines.length)}</strong>
              </div>
              <div>
                <span>Approval</span>
                <strong>{approvalRequired ? "Required" : "Standard"}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewRequisition && (
          <div className="preview-summary">
            <div>
              <span>Requisition</span>
              <strong>{previewRequisition.requisition_number}</strong>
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
              <strong>{formatMoney(previewRequisition.total_amount)}</strong>
            </div>
            <div>
              <span>Approval</span>
              <strong>{preview.preview.approval_required ? "Required" : "Standard"}</strong>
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

function PurchaseOrderModal({
  accounts,
  approvedRequisitions,
  busy,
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
  vendors,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewOrder = preview?.preview?.purchase_order;
  const previewLines = preview?.preview?.lines ?? [];
  const activeVendors = vendors.filter((vendor) => vendor.status === "Active");
  const activeVendorIds = new Set(activeVendors.map((vendor) => vendor.vendor_id));
  const accountOptions = accounts.filter(
    (account) => account.status === "Active" && account.is_posting_account,
  );
  const accountCodes = new Set(accountOptions.map((account) => account.account_code));
  const totals = purchaseOrderTotals(form);
  const needsReason = modal.mode === "status" && ["reject", "cancel"].includes(modal.action);
  const linesLocked = modal.mode === "fromRequisition";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Purchase Orders</span>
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
              {modal.order.po_number} from {modal.order.status} to {modal.targetStatus}
            </strong>
            <p>
              Purchase Order actions are previewed before commit. Issued POs become eligible for receiving and AP invoice matching workflows.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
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
                <span>PO number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("po_number", event.target.value)}
                  value={form.po_number}
                />
              </label>
              {modal.mode === "fromRequisition" && (
                <label className="form-field">
                  <span>Source requisition</span>
                  <select
                    disabled
                    onChange={(event) => onFormChange("source_requisition_id", event.target.value)}
                    value={form.source_requisition_id}
                  >
                    {approvedRequisitions.map((requisition) => (
                      <option key={requisition.requisition_id} value={requisition.requisition_id}>
                        {requisition.requisition_number}
                      </option>
                    ))}
                    {!approvedRequisitions.some((item) => item.requisition_id === form.source_requisition_id) && (
                      <option value={form.source_requisition_id}>{form.source_requisition_id}</option>
                    )}
                  </select>
                </label>
              )}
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
                <span>Buyer</span>
                <input
                  onChange={(event) => onFormChange("buyer", event.target.value)}
                  value={form.buyer}
                />
              </label>
              <label className="form-field">
                <span>Department</span>
                <input
                  disabled={modal.mode === "fromRequisition"}
                  onChange={(event) => onFormChange("department", event.target.value)}
                  value={form.department}
                />
              </label>
              <label className="form-field">
                <span>Cost center</span>
                <input
                  disabled={modal.mode === "fromRequisition"}
                  onChange={(event) => onFormChange("cost_center", event.target.value)}
                  value={form.cost_center}
                />
              </label>
              <label className="form-field">
                <span>Order date</span>
                <input
                  onChange={(event) => onFormChange("order_date", event.target.value)}
                  type="date"
                  value={form.order_date}
                />
              </label>
              <label className="form-field">
                <span>Expected delivery</span>
                <input
                  onChange={(event) => onFormChange("expected_delivery_date", event.target.value)}
                  type="date"
                  value={form.expected_delivery_date}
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
                  {!requisitionCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {requisitionCurrencies.map((option) => (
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
                  <span>{linesLocked ? "Source Lines" : "Lines"}</span>
                  <strong>Line amount is calculated from ordered quantity and unit price</strong>
                </div>
                <button className="control-button compact" disabled={busy || linesLocked} onClick={onAddLine} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              <div className="purchase-order-line-grid header" aria-hidden="true">
                <span>Description</span>
                <span>Category</span>
                <span>Qty ordered</span>
                <span>Unit price</span>
                <span>Amount</span>
                <span>GL account</span>
                <span>Department</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="purchase-order-line-grid" key={`purchase-order-line-${index + 1}`}>
                  <input
                    aria-label={`PO line ${index + 1} description`}
                    disabled={linesLocked}
                    onChange={(event) => onLineChange(index, "item_description", event.target.value)}
                    value={line.item_description}
                  />
                  <select
                    aria-label={`PO line ${index + 1} category`}
                    disabled={linesLocked}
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
                    aria-label={`PO line ${index + 1} quantity ordered`}
                    disabled={linesLocked}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity_ordered", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity_ordered}
                  />
                  <input
                    aria-label={`PO line ${index + 1} unit price`}
                    disabled={linesLocked}
                    min="0"
                    onChange={(event) => onLineChange(index, "unit_price", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.unit_price}
                  />
                  <output aria-label={`PO line ${index + 1} amount`}>{formatMoney(purchaseOrderLineAmount(line))}</output>
                  <select
                    aria-label={`PO line ${index + 1} GL account`}
                    disabled={linesLocked}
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
                    aria-label={`PO line ${index + 1} department`}
                    disabled={linesLocked}
                    onChange={(event) => onLineChange(index, "department", event.target.value)}
                    value={line.department}
                  />
                  <input
                    aria-label={`PO line ${index + 1} memo`}
                    disabled={linesLocked}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy || linesLocked || form.lines.length <= 1}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className={totals.total >= totals.subtotal ? "journal-totals balanced" : "journal-totals out-of-balance"}>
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

        {previewOrder && (
          <div className="preview-summary">
            <div>
              <span>Purchase order</span>
              <strong>{previewOrder.po_number}</strong>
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
              <strong>{formatMoney(previewOrder.total_amount)}</strong>
            </div>
            <div>
              <span>Lines</span>
              <strong>{formatNumber(previewLines.length)}</strong>
            </div>
            <div>
              <span>Receiving</span>
              <strong>{preview.preview.receiving_eligible_after_commit ? "Eligible" : "Not yet"}</strong>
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
