import { Archive, Ban, CheckCircle2, ClipboardCheck, ClipboardList, Edit3, Eye, FileOutput, Lock, Play, Plus, RefreshCw, Save, X } from "lucide-react";

const adjustmentDirections = ["Increase", "Decrease"];
const cycleCountTypes = ["Cycle", "Full", "Spot", "ABC"];
const inventoryTransactionTypes = ["Receipt", "Issue", "Transfer", "Adjustment"];
const itemStatuses = ["Draft", "Active", "Blocked", "Inactive", "Retired"];
const itemTypes = ["Inventory", "Non-Inventory", "Service", "Consumable"];
const itemValuationMethods = ["Standard Cost", "Average Cost", "FIFO"];
const warehouseStatuses = ["Draft", "Active", "Blocked", "Inactive", "Retired"];
const warehouseTypes = ["Main", "Distribution", "Production", "Quarantine", "Service", "Virtual"];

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

function AccountCodeField({ accounts, label, onChange, value }) {
  return (
    <label className="form-field">
      <span>{label}</span>
      <select onChange={(event) => onChange(event.target.value)} value={value}>
        <option value="">None</option>
        {accounts.map((account) => (
          <option key={account.account_id} value={account.account_code}>
            {account.account_code} - {account.account_name}
          </option>
        ))}
      </select>
    </label>
  );
}
export function InventoryPage({
  accounts,
  cycleCountBusy,
  cycleCountErrors,
  cycleCountForm,
  cycleCountLoading,
  cycleCountModal,
  cycleCountPreview,
  cycleCounts,
  itemBusy,
  itemErrors,
  itemForm,
  itemLoading,
  itemModal,
  itemPreview,
  items,
  onAddCycleCountLine,
  onAddInventoryTransactionLine,
  onCloseCycleCountModal,
  onCloseInventoryTransactionModal,
  onCloseItemModal,
  onCloseWarehouseModal,
  onCommitCycleCount,
  onCommitInventoryTransaction,
  onCommitItem,
  onCommitWarehouse,
  onCreateCycleCount,
  onCreateInventoryTransaction,
  onCreateItem,
  onCreateWarehouse,
  onCycleCountAction,
  onCycleCountFormChange,
  onCycleCountLineChange,
  onEditCycleCount,
  onEditInventoryTransaction,
  onEditItem,
  onEditWarehouse,
  onEnterCycleCountResults,
  onInventoryTransactionAction,
  onInventoryTransactionFormChange,
  onInventoryTransactionLineChange,
  onItemFormChange,
  onItemStatusChange,
  onOpenFinancialClose,
  onOpenInventoryValuation,
  onOpenSubledgerPosting,
  onPreviewCycleCount,
  onPreviewInventoryTransaction,
  onPreviewItem,
  onPreviewWarehouse,
  onRefreshCycleCounts,
  onRefreshInventoryTransactions,
  onRefreshItems,
  onRefreshStockBalances,
  onRefreshWarehouses,
  onRemoveCycleCountLine,
  onRemoveInventoryTransactionLine,
  onWarehouseFormChange,
  onWarehouseStatusChange,
  stockBalances,
  stockBalancesLoading,
  transactionBusy,
  transactionErrors,
  transactionForm,
  transactionLoading,
  transactionModal,
  transactionPreview,
  transactions,
  warehouseBusy,
  warehouseErrors,
  warehouseForm,
  warehouseLoading,
  warehouseModal,
  warehousePreview,
  warehouses,
}) {
  const sortedItems = [...items].sort((left, right) =>
    String(left.item_number).localeCompare(String(right.item_number)),
  );
  const sortedWarehouses = [...warehouses].sort((left, right) =>
    String(left.warehouse_code).localeCompare(String(right.warehouse_code)),
  );
  const sortedTransactions = [...transactions].sort((left, right) =>
    String(right.transaction_date).localeCompare(String(left.transaction_date)) ||
    String(right.transaction_number).localeCompare(String(left.transaction_number)),
  );
  const sortedCycleCounts = [...cycleCounts].sort((left, right) =>
    String(right.count_date).localeCompare(String(left.count_date)) ||
    String(right.count_number).localeCompare(String(left.count_number)),
  );
  const sortedBalances = [...stockBalances].sort((left, right) =>
    String(left.item_number).localeCompare(String(right.item_number)) ||
    String(left.warehouse_code).localeCompare(String(right.warehouse_code)),
  );
  const activeItems = items.filter((item) => item.status === "Active").length;
  const trackedItems = items.filter((item) => item.track_inventory).length;
  const activeWarehouses = warehouses.filter((warehouse) => warehouse.status === "Active").length;
  const negativeStockWarehouses = warehouses.filter((warehouse) => warehouse.allow_negative_stock).length;
  const postedTransactions = transactions.filter((transaction) => transaction.status === "Posted").length;
  const openCycleCounts = cycleCounts.filter((count) =>
    ["Draft", "Counting", "Pending Review", "Approved", "Rejected"].includes(count.status),
  ).length;
  const quantityOnHand = stockBalances.reduce((sum, balance) => sum + Number(balance.quantity_on_hand || 0), 0);

  return (
    <>
      <section className="status-strip compact" aria-label="Inventory item and warehouse status">
        <Metric label="Items" value={formatNumber(items.length)} tone="teal" />
        <Metric label="Active items" value={formatNumber(activeItems)} tone="green" />
        <Metric label="Tracked" value={formatNumber(trackedItems)} tone="violet" />
        <Metric label="Warehouses" value={formatNumber(warehouses.length)} tone="teal" />
        <Metric label="Active warehouses" value={formatNumber(activeWarehouses)} tone="green" />
        <Metric label="Posted txns" value={formatNumber(postedTransactions)} tone="green" />
        <Metric label="Open counts" value={formatNumber(openCycleCounts)} tone="violet" />
        <Metric label="Qty on hand" value={formatNumber(quantityOnHand)} tone="amber" />
      </section>

      <section className="content-grid">
        <Panel title="Inventory Transactions" meta={transactionLoading ? "loading" : `${transactions.length} transactions`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Create manual receipts, issues, transfers, and adjustments with previewed stock impact before posting to derived balances.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={transactionBusy} onClick={onRefreshInventoryTransactions} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={transactionBusy} onClick={onCreateInventoryTransaction} type="button">
                <Plus size={16} />
                <span>Create Transaction</span>
              </button>
            </div>
          </div>

          {transactionErrors.length > 0 && !transactionModal && <ValidationErrors errors={transactionErrors} />}

          {sortedTransactions.length ? (
            <InventoryTransactionsTable
              busy={transactionBusy}
              onAction={onInventoryTransactionAction}
              onEdit={onEditInventoryTransaction}
              transactions={sortedTransactions}
            />
          ) : (
            <div className="empty-state tall">
              No inventory transactions exist yet. Create a Draft transaction, preview it, then post it to affect stock balances.
            </div>
          )}
        </Panel>

        <Panel title="Cycle Counts" meta={cycleCountLoading ? "loading" : `${cycleCounts.length} counts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Compare counted quantities with posted stock balances, route variances for approval, and post controlled adjustment transactions.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cycleCountBusy} onClick={onRefreshCycleCounts} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={cycleCountBusy} onClick={onCreateCycleCount} type="button">
                <Plus size={16} />
                <span>Create Cycle Count</span>
              </button>
            </div>
          </div>

          {cycleCountErrors.length > 0 && !cycleCountModal && <ValidationErrors errors={cycleCountErrors} />}

          {sortedCycleCounts.length ? (
            <CycleCountsTable
              busy={cycleCountBusy}
              cycleCounts={sortedCycleCounts}
              onAction={onCycleCountAction}
              onEdit={onEditCycleCount}
              onResults={onEnterCycleCountResults}
            />
          ) : (
            <div className="empty-state tall">
              No cycle counts exist yet. Create a Draft count, start counting, submit results, then approve and post variances.
            </div>
          )}
        </Panel>

        <Panel title="Stock Balances" meta={stockBalancesLoading ? "loading" : `${stockBalances.length} balances`}>
          <div className="module-intro module-intro-actions">
            <p>Posted transactions derive quantity on hand and inventory value by item and warehouse.</p>
            <div className="table-actions">
              <button className="control-button compact" onClick={onOpenInventoryValuation} type="button">
                <FileOutput size={16} />
                <span>Valuation Report</span>
              </button>
              <button className="control-button compact" onClick={onOpenSubledgerPosting} type="button">
                <ClipboardList size={16} />
                <span>Posting Workbench</span>
              </button>
              <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
                <ClipboardCheck size={16} />
                <span>Close Dashboard</span>
              </button>
              <button className="control-button compact" disabled={stockBalancesLoading} onClick={onRefreshStockBalances} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
            </div>
          </div>
          {sortedBalances.length ? (
            <StockBalancesTable balances={sortedBalances} />
          ) : (
            <div className="empty-state tall">
              No posted stock balances exist. Draft and Voided transactions do not affect quantity on hand.
            </div>
          )}
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Item Master" meta={itemLoading ? "loading" : `${items.length} items`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Maintain item identity, stocking behavior, standard cost, valuation method, and GL account references before inventory transactions are introduced.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={itemBusy} onClick={onRefreshItems} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={itemBusy} onClick={onCreateItem} type="button">
                <Plus size={16} />
                <span>Create Item</span>
              </button>
            </div>
          </div>

          {itemErrors.length > 0 && !itemModal && <ValidationErrors errors={itemErrors} />}

          {sortedItems.length ? (
            <InventoryItemsTable
              busy={itemBusy}
              items={sortedItems}
              onEdit={onEditItem}
              onStatusChange={onItemStatusChange}
            />
          ) : (
            <div className="empty-state tall">
              No inventory items exist yet. Create item master records before stock movements, valuation, transfers, and cycle counts are activated.
            </div>
          )}
        </Panel>

        <Panel title="Item Controls" meta="ERP-06 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Item create, edit, and status changes validate before writing CSV data."],
              ["Tracking", "Controlled", "Inventory and Consumable items default to tracked inventory."],
              ["Cost", "Standard", "Standard cost feeds the current Inventory Valuation report."],
              ["Eligibility", "Active only", "Blocked, Inactive, and Retired items are excluded from future transactions."],
            ]}
          />
          <div className="status-detail">
            <strong>Posted inventory transactions feed valuation and Subledger Posting GL links.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Warehouses" meta={warehouseLoading ? "loading" : `${warehouses.length} warehouses`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Maintain warehouse sites, transaction eligibility, manager ownership, address metadata, and negative-stock policy for inventory movements.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={warehouseBusy} onClick={onRefreshWarehouses} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={warehouseBusy} onClick={onCreateWarehouse} type="button">
                <Plus size={16} />
                <span>Create Warehouse</span>
              </button>
            </div>
          </div>

          {warehouseErrors.length > 0 && !warehouseModal && <ValidationErrors errors={warehouseErrors} />}

          {sortedWarehouses.length ? (
            <WarehousesTable
              busy={warehouseBusy}
              onEdit={onEditWarehouse}
              onStatusChange={onWarehouseStatusChange}
              warehouses={sortedWarehouses}
            />
          ) : (
            <div className="empty-state tall">
              No warehouses exist yet. Create a warehouse before stock receipt, issue, transfer, and adjustment workflows are activated.
            </div>
          )}
        </Panel>

        <Panel title="Warehouse Controls" meta="ERP-06 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Warehouse create, edit, and status changes validate before writing CSV data."],
              ["Eligibility", "Active only", "Blocked, Inactive, and Retired warehouses are excluded from future inventory transactions."],
              ["Policy", "Captured", "Negative-stock permission is stored for future transaction validation."],
              ["Audit", "Appending", "Each warehouse commit appends an Inventory workflow operation event."],
            ]}
          />
          <div className="status-detail">
            <strong>Receiving still does not create inventory movements automatically in ERP-06-02.</strong>
          </div>
        </Panel>
      </section>

      {transactionModal && (
        <InventoryTransactionModal
          busy={transactionBusy}
          errors={transactionErrors}
          form={transactionForm}
          items={items}
          modal={transactionModal}
          onAddLine={onAddInventoryTransactionLine}
          onClose={onCloseInventoryTransactionModal}
          onCommit={onCommitInventoryTransaction}
          onFormChange={onInventoryTransactionFormChange}
          onLineChange={onInventoryTransactionLineChange}
          onPreview={onPreviewInventoryTransaction}
          onRemoveLine={onRemoveInventoryTransactionLine}
          preview={transactionPreview}
          stockBalances={stockBalances}
          warehouses={warehouses}
        />
      )}
      {cycleCountModal && (
        <CycleCountModal
          busy={cycleCountBusy}
          errors={cycleCountErrors}
          form={cycleCountForm}
          items={items}
          modal={cycleCountModal}
          onAddLine={onAddCycleCountLine}
          onClose={onCloseCycleCountModal}
          onCommit={onCommitCycleCount}
          onFormChange={onCycleCountFormChange}
          onLineChange={onCycleCountLineChange}
          onPreview={onPreviewCycleCount}
          onRemoveLine={onRemoveCycleCountLine}
          preview={cycleCountPreview}
          stockBalances={stockBalances}
          warehouses={warehouses}
        />
      )}
      {itemModal && (
        <InventoryItemModal
          accounts={accounts}
          busy={itemBusy}
          errors={itemErrors}
          form={itemForm}
          modal={itemModal}
          onClose={onCloseItemModal}
          onCommit={onCommitItem}
          onFormChange={onItemFormChange}
          onPreview={onPreviewItem}
          preview={itemPreview}
        />
      )}
      {warehouseModal && (
        <WarehouseModal
          busy={warehouseBusy}
          errors={warehouseErrors}
          form={warehouseForm}
          modal={warehouseModal}
          onClose={onCloseWarehouseModal}
          onCommit={onCommitWarehouse}
          onFormChange={onWarehouseFormChange}
          onPreview={onPreviewWarehouse}
          preview={warehousePreview}
        />
      )}
    </>
  );
}

function InventoryTransactionsTable({ busy, onAction, onEdit, transactions }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Transaction</th>
            <th>Type</th>
            <th>Date</th>
            <th>Lines</th>
            <th>Quantity</th>
            <th>Total cost</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {transactions.map((transaction) => (
            <tr key={transaction.inventory_transaction_id}>
              <td>
                <div className="stacked-cell">
                  <span>{transaction.transaction_number}</span>
                  <small>{transaction.source_document_type || "Manual"}</small>
                </div>
              </td>
              <td>{transaction.transaction_type}</td>
              <td>{transaction.transaction_date}</td>
              <td>{formatNumber(transaction.line_count)}</td>
              <td>{formatNumber(transaction.total_quantity)}</td>
              <td>{formatMoney(transaction.total_cost)}</td>
              <td>
                <StatusBadge status={transaction.status} />
              </td>
              <td>{transaction.updated_at || transaction.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || transaction.status !== "Draft"}
                    onClick={() => onEdit(transaction)}
                    title="Edit draft transaction"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {inventoryTransactionActionsFor(transaction).map(({ action, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(transaction, action)}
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

function StockBalancesTable({ balances }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Item</th>
            <th>Warehouse</th>
            <th>Quantity on hand</th>
            <th>Inventory value</th>
            <th>Last transaction</th>
          </tr>
        </thead>
        <tbody>
          {balances.map((balance) => (
            <tr key={`${balance.item_id}-${balance.warehouse_id}`}>
              <td>
                <div className="stacked-cell">
                  <span>{balance.item_number}</span>
                  <small>{balance.item_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{balance.warehouse_code}</span>
                  <small>{balance.warehouse_name}</small>
                </div>
              </td>
              <td>{formatNumber(balance.quantity_on_hand)}</td>
              <td>{formatMoney(balance.inventory_value)}</td>
              <td>{balance.last_transaction_date || "No posted movement"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CycleCountsTable({ busy, cycleCounts, onAction, onEdit, onResults }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Count</th>
            <th>Warehouse</th>
            <th>Date</th>
            <th>Lines</th>
            <th>Variance</th>
            <th>Adjustment</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {cycleCounts.map((count) => (
            <tr key={count.cycle_count_id}>
              <td>
                <div className="stacked-cell">
                  <span>{count.count_number}</span>
                  <small>{count.count_type}</small>
                </div>
              </td>
              <td>{count.warehouse_code || count.warehouse_id}</td>
              <td>{count.count_date}</td>
              <td>{formatNumber(count.total_line_count || count.line_count)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{formatNumber(count.total_variance_quantity)}</span>
                  <small>{formatMoney(count.total_variance_value)}</small>
                </div>
              </td>
              <td>{count.adjustment_transaction_id || "None"}</td>
              <td>
                <StatusBadge status={count.status} />
              </td>
              <td>{count.updated_at || count.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || count.status !== "Draft"}
                    onClick={() => onEdit(count)}
                    title="Edit draft cycle count"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={busy || count.status !== "Counting"}
                    onClick={() => onResults(count)}
                    title="Enter count results"
                    type="button"
                  >
                    <ClipboardList size={15} />
                  </button>
                  {cycleCountActionsFor(count).map(({ action, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(count, action)}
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

function cycleCountActionsFor(count) {
  if (count.status === "Draft") {
    return [
      { action: "start", label: "Start cycle count", icon: Play },
      { action: "cancel", label: "Cancel cycle count", icon: Ban },
    ];
  }
  if (count.status === "Counting") {
    return [
      { action: "submit", label: "Submit cycle count", icon: ClipboardCheck },
      { action: "cancel", label: "Cancel cycle count", icon: Ban },
    ];
  }
  if (count.status === "Pending Review") {
    return [
      { action: "approve", label: "Approve cycle count", icon: CheckCircle2 },
      { action: "reject", label: "Reject cycle count", icon: Ban },
    ];
  }
  if (count.status === "Approved") {
    return [{ action: "post-adjustments", label: "Post count adjustments", icon: Save }];
  }
  if (count.status === "Rejected") {
    return [{ action: "cancel", label: "Cancel rejected cycle count", icon: Ban }];
  }
  return [];
}

function CycleCountModal({
  busy,
  errors,
  form,
  items,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
  stockBalances,
  warehouses,
}) {
  const canCommit = preview?.validation?.valid;
  const previewCount = preview?.preview?.cycle_count;
  const totals = cycleCountTotals(form);
  const activeTrackedItems = items.filter((item) => item.status === "Active" && item.track_inventory);
  const activeWarehouses = warehouses.filter((warehouse) => warehouse.status === "Active");
  const selectedWarehouse = warehouses.find((warehouse) => warehouse.warehouse_id === form.warehouse_id);
  const isAction = modal.mode === "action";
  const isResults = modal.mode === "results";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Inventory / Cycle Counts</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={16} />
          </button>
        </div>

        {isAction ? (
          <div className="status-change-summary">
            <span>Requested action</span>
            <strong>
              {modal.cycleCount.count_number} / {cycleCountActionLabel(modal.action)}
            </strong>
            <p>{cycleCountActionDescription(modal.action)}</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {(modal.action === "reject" || modal.action === "cancel") && (
              <label className="form-field">
                <span>{modal.action === "reject" ? "Rejection reason" : "Cancel reason"}</span>
                <input onChange={(event) => onFormChange("reason", event.target.value)} value={form.reason} />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Count number</span>
                <input
                  disabled={modal.mode === "edit" || isResults}
                  onChange={(event) => onFormChange("count_number", event.target.value)}
                  value={form.count_number}
                />
              </label>
              <label className="form-field">
                <span>Count type</span>
                <select
                  disabled={isResults}
                  onChange={(event) => onFormChange("count_type", event.target.value)}
                  value={form.count_type}
                >
                  {cycleCountTypes.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Warehouse</span>
                <select
                  disabled={isResults}
                  onChange={(event) => onFormChange("warehouse_id", event.target.value)}
                  value={form.warehouse_id}
                >
                  <option value="">Select warehouse</option>
                  {form.warehouse_id && !activeWarehouses.some((warehouse) => warehouse.warehouse_id === form.warehouse_id) && (
                    <option value={form.warehouse_id}>{form.warehouse_code || form.warehouse_id}</option>
                  )}
                  {activeWarehouses.map((warehouse) => (
                    <option key={warehouse.warehouse_id} value={warehouse.warehouse_id}>
                      {warehouse.warehouse_code} - {warehouse.warehouse_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Count date</span>
                <input
                  disabled={isResults}
                  onChange={(event) => onFormChange("count_date", event.target.value)}
                  type="date"
                  value={form.count_date}
                />
              </label>
              <label className="form-field">
                <span>Quantity threshold</span>
                <input
                  disabled={isResults}
                  onChange={(event) => onFormChange("variance_threshold_quantity", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.variance_threshold_quantity}
                />
              </label>
              <label className="form-field">
                <span>Value threshold</span>
                <input
                  disabled={isResults}
                  onChange={(event) => onFormChange("variance_threshold_value", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.variance_threshold_value}
                />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input disabled={isResults} onChange={(event) => onFormChange("notes", event.target.value)} value={form.notes} />
              </label>
              <label className="form-field span-2">
                <span>Actor</span>
                <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
              </label>
            </div>

            <CycleCountLinesEditor
              activeTrackedItems={activeTrackedItems}
              form={form}
              mode={modal.mode}
              onAddLine={onAddLine}
              onLineChange={onLineChange}
              onRemoveLine={onRemoveLine}
              selectedWarehouse={selectedWarehouse}
              stockBalances={stockBalances}
            />

            <div className="preview-summary">
              <div>
                <span>Lines</span>
                <strong>{formatNumber(form.lines.length)}</strong>
              </div>
              <div>
                <span>System qty</span>
                <strong>{formatNumber(totals.systemQuantity)}</strong>
              </div>
              <div>
                <span>Counted qty</span>
                <strong>{formatNumber(totals.countedQuantity)}</strong>
              </div>
              <div>
                <span>Variance value</span>
                <strong>{formatMoney(totals.varianceValue)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewCount && (
          <div className="preview-summary">
            <div>
              <span>Count</span>
              <strong>{previewCount.count_number}</strong>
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
              <span>Variance qty</span>
              <strong>{formatNumber(previewCount.total_variance_quantity)}</strong>
            </div>
            <div>
              <span>Variance value</span>
              <strong>{formatMoney(previewCount.total_variance_value)}</strong>
            </div>
          </div>
        )}

        {preview?.preview?.adjustment_effect?.length > 0 && (
          <div className="status-detail">
            <strong>Previewed adjustment effect:</strong>
            <span>
              {preview.preview.adjustment_effect
                .map((effect) => `${effect.item_number} ${effect.quantity_delta} at ${effect.warehouse_code}`)
                .join("; ")}
            </span>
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
          <button className="control-button compact primary" disabled={busy || !canCommit} onClick={onCommit} type="button">
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function CycleCountLinesEditor({
  activeTrackedItems,
  form,
  mode,
  onAddLine,
  onLineChange,
  onRemoveLine,
  selectedWarehouse,
}) {
  const isResults = mode === "results";
  return (
    <div className="line-editor">
      <div className="line-editor-heading">
        <strong>Count Lines</strong>
        {!isResults && (
          <button className="control-button compact" onClick={onAddLine} type="button">
            <Plus size={16} />
            <span>Add Line</span>
          </button>
        )}
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Item</th>
              <th>System qty</th>
              <th>Counted qty</th>
              <th>Variance qty</th>
              <th>Variance value</th>
              <th>Reason</th>
              <th>Memo</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {form.lines.map((line, index) => {
              const variance = cycleCountLineVariance(line);
              const varianceValue = cycleCountLineVarianceValue(line);
              return (
                <tr key={`${index}-${line.cycle_count_line_id || line.item_id || "new"}`}>
                  <td>
                    <select
                      disabled={isResults}
                      onChange={(event) => onLineChange(index, "item_id", event.target.value)}
                      value={line.item_id}
                    >
                      <option value="">Select item</option>
                      {line.item_id && !activeTrackedItems.some((item) => item.item_id === line.item_id) && (
                        <option value={line.item_id}>{line.item_number || line.item_id}</option>
                      )}
                      {activeTrackedItems.map((item) => (
                        <option key={item.item_id} value={item.item_id}>
                          {item.item_number} - {item.item_name}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <div className="stacked-cell">
                      <span>{formatNumber(line.system_quantity)}</span>
                      <small>{selectedWarehouse?.warehouse_code || line.warehouse_code || "warehouse"}</small>
                    </div>
                  </td>
                  <td>
                    <input
                      min="0"
                      onChange={(event) => onLineChange(index, "counted_quantity", event.target.value)}
                      step="0.01"
                      type="number"
                      value={line.counted_quantity}
                    />
                  </td>
                  <td>{variance === "" ? "Pending" : formatNumber(variance)}</td>
                  <td>{varianceValue === "" ? "Pending" : formatMoney(varianceValue)}</td>
                  <td>
                    <input
                      onChange={(event) => onLineChange(index, "variance_reason_code", event.target.value)}
                      value={line.variance_reason_code}
                    />
                  </td>
                  <td>
                    <input onChange={(event) => onLineChange(index, "memo", event.target.value)} value={line.memo} />
                  </td>
                  <td>
                    <button
                      className="icon-button"
                      disabled={isResults || form.lines.length <= 1}
                      onClick={() => onRemoveLine(index)}
                      title="Remove line"
                      type="button"
                    >
                      <X size={15} />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function cycleCountActionLabel(action) {
  const labels = {
    start: "Start",
    submit: "Submit",
    approve: "Approve",
    reject: "Reject",
    "post-adjustments": "Post Adjustments",
    cancel: "Cancel",
  };
  return labels[action] ?? "Action";
}

function cycleCountActionDescription(action) {
  const descriptions = {
    start: "Starting refreshes system quantities from posted stock balances and opens result entry.",
    submit: "Submitting moves the count to review after all counted quantities and variance reasons are present.",
    approve: "Approving releases the count for controlled adjustment posting.",
    reject: "Rejecting records the review reason and prevents posting until a future recount workflow is added.",
    "post-adjustments": "Posting creates a posted inventory adjustment transaction when variances exist.",
    cancel: "Canceling closes the count without posting inventory adjustments.",
  };
  return descriptions[action] ?? "Preview the workflow action before committing it.";
}

function inventoryTransactionActionsFor(transaction) {
  if (transaction.status === "Draft") {
    return [{ action: "post", label: "Post transaction", icon: Play }];
  }
  if (transaction.status === "Posted") {
    return [{ action: "void", label: "Void transaction", icon: Ban }];
  }
  return [];
}

function InventoryTransactionModal({
  busy,
  errors,
  form,
  items,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
  stockBalances,
  warehouses,
}) {
  const canCommit = preview?.validation?.valid;
  const previewTransaction = preview?.preview?.transaction;
  const totals = inventoryTransactionTotals(form);
  const activeTrackedItems = items.filter((item) => item.status === "Active" && item.track_inventory);
  const activeWarehouses = warehouses.filter((warehouse) => warehouse.status === "Active");

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Inventory / Transactions</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={16} />
          </button>
        </div>

        {modal.mode === "action" ? (
          <div className="status-change-summary">
            <span>Requested action</span>
            <strong>
              {modal.transaction.transaction_number} / {modal.action === "post" ? "Post" : "Void"}
            </strong>
            <p>
              Posting includes the transaction in stock balances. Voiding removes its balance effect while retaining audit history.
            </p>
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
                <span>Transaction number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("transaction_number", event.target.value)}
                  value={form.transaction_number}
                />
              </label>
              <label className="form-field">
                <span>Type</span>
                <select onChange={(event) => onFormChange("transaction_type", event.target.value)} value={form.transaction_type}>
                  {inventoryTransactionTypes.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Transaction date</span>
                <input
                  onChange={(event) => onFormChange("transaction_date", event.target.value)}
                  type="date"
                  value={form.transaction_date}
                />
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
                <span>Reason code</span>
                <input onChange={(event) => onFormChange("reason_code", event.target.value)} value={form.reason_code} />
              </label>
              <label className="form-field span-2">
                <span>Memo</span>
                <input onChange={(event) => onFormChange("memo", event.target.value)} value={form.memo} />
              </label>
              <label className="form-field span-2">
                <span>Actor</span>
                <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
              </label>
            </div>

            <InventoryTransactionLinesEditor
              activeTrackedItems={activeTrackedItems}
              activeWarehouses={activeWarehouses}
              form={form}
              onAddLine={onAddLine}
              onLineChange={onLineChange}
              onRemoveLine={onRemoveLine}
            />

            <div className="preview-summary">
              <div>
                <span>Line count</span>
                <strong>{formatNumber(form.lines.length)}</strong>
              </div>
              <div>
                <span>Total quantity</span>
                <strong>{formatNumber(totals.quantity)}</strong>
              </div>
              <div>
                <span>Total cost</span>
                <strong>{formatMoney(totals.cost)}</strong>
              </div>
              <div>
                <span>Balance timing</span>
                <strong>After post</strong>
              </div>
            </div>

            <InventoryStockWarnings form={form} stockBalances={stockBalances} warehouses={warehouses} />
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewTransaction && (
          <div className="preview-summary">
            <div>
              <span>Transaction</span>
              <strong>{previewTransaction.transaction_number}</strong>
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
              <span>Type</span>
              <strong>{previewTransaction.transaction_type}</strong>
            </div>
            <div>
              <span>Quantity</span>
              <strong>{formatNumber(previewTransaction.total_quantity)}</strong>
            </div>
            <div>
              <span>Total cost</span>
              <strong>{formatMoney(previewTransaction.total_cost)}</strong>
            </div>
          </div>
        )}

        {preview?.preview?.stock_balance_effect?.length > 0 && (
          <div className="status-detail">
            <strong>Previewed stock effect:</strong>
            <span>
              {preview.preview.stock_balance_effect
                .map((effect) => `${effect.item_number} ${effect.quantity_delta} at ${effect.warehouse_code}`)
                .join("; ")}
            </span>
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

function InventoryTransactionLinesEditor({
  activeTrackedItems,
  activeWarehouses,
  form,
  onAddLine,
  onLineChange,
  onRemoveLine,
}) {
  return (
    <div className="line-editor">
      <div className="line-editor-heading">
        <strong>Transaction Lines</strong>
        <button className="control-button compact" onClick={onAddLine} type="button">
          <Plus size={16} />
          <span>Add Line</span>
        </button>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Item</th>
              <th>Source</th>
              <th>Destination</th>
              <th>Direction</th>
              <th>Qty</th>
              <th>Unit cost</th>
              <th>Total</th>
              <th>Memo</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {form.lines.map((line, index) => (
              <tr key={`${index}-${line.item_id || "new"}`}>
                <td>
                  <select onChange={(event) => onLineChange(index, "item_id", event.target.value)} value={line.item_id}>
                    <option value="">Select item</option>
                    {activeTrackedItems.map((item) => (
                      <option key={item.item_id} value={item.item_id}>
                        {item.item_number} - {item.item_name}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <select onChange={(event) => onLineChange(index, "source_warehouse_id", event.target.value)} value={line.source_warehouse_id}>
                    <option value="">None</option>
                    {activeWarehouses.map((warehouse) => (
                      <option key={warehouse.warehouse_id} value={warehouse.warehouse_id}>
                        {warehouse.warehouse_code}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <select
                    onChange={(event) => onLineChange(index, "destination_warehouse_id", event.target.value)}
                    value={line.destination_warehouse_id}
                  >
                    <option value="">None</option>
                    {activeWarehouses.map((warehouse) => (
                      <option key={warehouse.warehouse_id} value={warehouse.warehouse_id}>
                        {warehouse.warehouse_code}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <select
                    disabled={form.transaction_type !== "Adjustment"}
                    onChange={(event) => onLineChange(index, "movement_direction", event.target.value)}
                    value={form.transaction_type === "Adjustment" ? line.movement_direction : ""}
                  >
                    <option value="">Auto</option>
                    {adjustmentDirections.map((direction) => (
                      <option key={direction} value={direction}>
                        {direction}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <input
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity}
                  />
                </td>
                <td>
                  <input
                    min="0"
                    onChange={(event) => onLineChange(index, "unit_cost", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.unit_cost}
                  />
                </td>
                <td>{formatMoney(inventoryTransactionLineTotal(line))}</td>
                <td>
                  <input onChange={(event) => onLineChange(index, "memo", event.target.value)} value={line.memo} />
                </td>
                <td>
                  <button
                    className="icon-button"
                    disabled={form.lines.length <= 1}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function InventoryStockWarnings({ form, stockBalances, warehouses }) {
  const warnings = form.lines.flatMap((line, index) => {
    const warehouseId =
      form.transaction_type === "Issue" ||
      form.transaction_type === "Transfer" ||
      (form.transaction_type === "Adjustment" && line.movement_direction === "Decrease")
        ? line.source_warehouse_id
        : "";
    if (!warehouseId || !line.item_id) return [];
    const warehouse = warehouses.find((candidate) => candidate.warehouse_id === warehouseId);
    if (warehouse?.allow_negative_stock) return [];
    const balance = stockBalances.find(
      (candidate) => candidate.item_id === line.item_id && candidate.warehouse_id === warehouseId,
    );
    const quantityOnHand = Number(balance?.quantity_on_hand || 0);
    const requested = Number(line.quantity || 0);
    if (requested <= quantityOnHand) return [];
    return [
      {
        index,
        quantityOnHand,
        requested,
        warehouseCode: warehouse?.warehouse_code ?? "warehouse",
      },
    ];
  });
  if (!warnings.length) return null;
  return (
    <div className="status-detail">
      <strong>Stock availability warning</strong>
      {warnings.map((warning) => (
        <span key={`${warning.index}-${warning.warehouseCode}`}>
          Line {warning.index + 1} requests {formatNumber(warning.requested)} from {warning.warehouseCode}; current
          quantity on hand is {formatNumber(warning.quantityOnHand)}.
        </span>
      ))}
    </div>
  );
}

function InventoryItemsTable({ busy, items, onEdit, onStatusChange }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Item</th>
            <th>Type</th>
            <th>Category</th>
            <th>UOM</th>
            <th>Tracked</th>
            <th>Standard cost</th>
            <th>Valuation</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.item_id}>
              <td>
                <div className="stacked-cell">
                  <span>{item.item_number}</span>
                  <small>{item.item_name}</small>
                </div>
              </td>
              <td>{item.item_type}</td>
              <td>{item.category}</td>
              <td>{item.uom}</td>
              <td>{item.track_inventory ? "Yes" : "No"}</td>
              <td>{formatMoney(item.standard_cost)}</td>
              <td>{item.valuation_method || "None"}</td>
              <td>
                <StatusBadge status={item.status} />
              </td>
              <td>{item.updated_at || item.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || item.status === "Retired"}
                    onClick={() => onEdit(item)}
                    title="Edit item"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {inventoryItemActionsFor(item).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(item, status)}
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

function WarehousesTable({ busy, onEdit, onStatusChange, warehouses }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Warehouse</th>
            <th>Type</th>
            <th>Site</th>
            <th>Manager</th>
            <th>Location</th>
            <th>Negative stock</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {warehouses.map((warehouse) => (
            <tr key={warehouse.warehouse_id}>
              <td>
                <div className="stacked-cell">
                  <span>{warehouse.warehouse_code}</span>
                  <small>{warehouse.warehouse_name}</small>
                </div>
              </td>
              <td>{warehouse.warehouse_type}</td>
              <td>{warehouse.site_code}</td>
              <td>{warehouse.manager || "Unassigned"}</td>
              <td>{[warehouse.city, warehouse.state, warehouse.country].filter(Boolean).join(", ") || "Not set"}</td>
              <td>{warehouse.allow_negative_stock ? "Allowed" : "Blocked"}</td>
              <td>
                <StatusBadge status={warehouse.status} />
              </td>
              <td>{warehouse.updated_at || warehouse.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || warehouse.status === "Retired"}
                    onClick={() => onEdit(warehouse)}
                    title="Edit warehouse"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {warehouseActionsFor(warehouse).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(warehouse, status)}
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

function inventoryItemActionsFor(item) {
  if (item.status === "Draft") {
    return [
      { status: "Active", label: "Activate item", icon: CheckCircle2 },
      { status: "Inactive", label: "Make item inactive", icon: Archive },
    ];
  }
  if (item.status === "Active") {
    return [
      { status: "Blocked", label: "Block item", icon: Ban },
      { status: "Inactive", label: "Make item inactive", icon: Archive },
      { status: "Retired", label: "Retire item", icon: Lock },
    ];
  }
  if (item.status === "Blocked") {
    return [
      { status: "Active", label: "Activate item", icon: CheckCircle2 },
      { status: "Inactive", label: "Make item inactive", icon: Archive },
    ];
  }
  if (item.status === "Inactive") {
    return [{ status: "Retired", label: "Retire item", icon: Lock }];
  }
  return [];
}

function warehouseActionsFor(warehouse) {
  if (warehouse.status === "Draft") {
    return [
      { status: "Active", label: "Activate warehouse", icon: CheckCircle2 },
      { status: "Inactive", label: "Make warehouse inactive", icon: Archive },
    ];
  }
  if (warehouse.status === "Active") {
    return [
      { status: "Blocked", label: "Block warehouse", icon: Ban },
      { status: "Inactive", label: "Make warehouse inactive", icon: Archive },
      { status: "Retired", label: "Retire warehouse", icon: Lock },
    ];
  }
  if (warehouse.status === "Blocked") {
    return [
      { status: "Active", label: "Activate warehouse", icon: CheckCircle2 },
      { status: "Inactive", label: "Make warehouse inactive", icon: Archive },
    ];
  }
  if (warehouse.status === "Inactive") {
    return [{ status: "Retired", label: "Retire warehouse", icon: Lock }];
  }
  return [];
}

function InventoryItemModal({ accounts, busy, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview }) {
  const canCommit = preview?.validation?.valid;
  const previewItem = preview?.preview?.item;
  const postingAccounts = accounts.filter((account) => account.status === "Active" && account.is_posting_account);

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Inventory / Item Master</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={16} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested status change</span>
            <strong>
              {modal.item.item_number} from {modal.item.status} to {modal.targetStatus}
            </strong>
            <p>
              Status changes update future transaction eligibility and append an Inventory Item Master audit event.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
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
              <span>Item number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("item_number", event.target.value)}
                value={form.item_number}
              />
            </label>
            <label className="form-field">
              <span>Item name</span>
              <input onChange={(event) => onFormChange("item_name", event.target.value)} value={form.item_name} />
            </label>
            <label className="form-field">
              <span>Item type</span>
              <select onChange={(event) => onFormChange("item_type", event.target.value)} value={form.item_type}>
                {itemTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Category</span>
              <input onChange={(event) => onFormChange("category", event.target.value)} value={form.category} />
            </label>
            <label className="form-field">
              <span>UOM</span>
              <input onChange={(event) => onFormChange("uom", event.target.value)} value={form.uom} />
            </label>
            <label className="form-field checkbox-field">
              <input
                checked={Boolean(form.track_inventory)}
                onChange={(event) => onFormChange("track_inventory", event.target.checked)}
                type="checkbox"
              />
              <span>Track inventory</span>
            </label>
            <label className="form-field">
              <span>Standard cost</span>
              <input
                min="0"
                onChange={(event) => onFormChange("standard_cost", event.target.value)}
                step="0.01"
                type="number"
                value={form.standard_cost}
              />
            </label>
            <label className="form-field">
              <span>Valuation method</span>
              <select onChange={(event) => onFormChange("valuation_method", event.target.value)} value={form.valuation_method}>
                {itemValuationMethods.map((method) => (
                  <option key={method} value={method}>
                    {method}
                  </option>
                ))}
              </select>
            </label>
            <AccountCodeField
              accounts={postingAccounts}
              label="Purchase account"
              onChange={(value) => onFormChange("default_purchase_account_code", value)}
              value={form.default_purchase_account_code}
            />
            <AccountCodeField
              accounts={postingAccounts}
              label="Inventory asset account"
              onChange={(value) => onFormChange("inventory_asset_account_code", value)}
              value={form.inventory_asset_account_code}
            />
            <AccountCodeField
              accounts={postingAccounts}
              label="COGS account"
              onChange={(value) => onFormChange("cogs_account_code", value)}
              value={form.cogs_account_code}
            />
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select onChange={(event) => onFormChange("status", event.target.value)} value={form.status}>
                  {itemStatuses.map((status) => (
                    <option key={status} value={status}>
                      {status}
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
            <label className="form-field span-2">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewItem && (
          <div className="preview-summary">
            <div>
              <span>Item</span>
              <strong>{previewItem.item_number}</strong>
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
              <span>Tracked</span>
              <strong>{preview.preview.inventory_tracked_after_commit ? "Yes" : "No"}</strong>
            </div>
            <div>
              <span>Standard cost</span>
              <strong>{formatMoney(preview.preview.standard_cost_after_commit)}</strong>
            </div>
            <div>
              <span>Eligible</span>
              <strong>{preview.preview.transaction_eligible_after_commit ? "Yes" : "No"}</strong>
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

function WarehouseModal({ busy, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview }) {
  const canCommit = preview?.validation?.valid;
  const previewWarehouse = preview?.preview?.warehouse;

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Inventory / Warehouses</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={16} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested status change</span>
            <strong>
              {modal.warehouse.warehouse_code} from {modal.warehouse.status} to {modal.targetStatus}
            </strong>
            <p>
              Status changes update future warehouse transaction eligibility and append an Inventory Warehouses audit event.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Warehouse code</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("warehouse_code", event.target.value)}
                value={form.warehouse_code}
              />
            </label>
            <label className="form-field">
              <span>Warehouse name</span>
              <input onChange={(event) => onFormChange("warehouse_name", event.target.value)} value={form.warehouse_name} />
            </label>
            <label className="form-field">
              <span>Warehouse type</span>
              <select onChange={(event) => onFormChange("warehouse_type", event.target.value)} value={form.warehouse_type}>
                {warehouseTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Site code</span>
              <input onChange={(event) => onFormChange("site_code", event.target.value)} value={form.site_code} />
            </label>
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select onChange={(event) => onFormChange("status", event.target.value)} value={form.status}>
                  {warehouseStatuses.map((status) => (
                    <option key={status} value={status}>
                      {status}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Manager</span>
              <input onChange={(event) => onFormChange("manager", event.target.value)} value={form.manager} />
            </label>
            <label className="form-field">
              <span>Address line 1</span>
              <input onChange={(event) => onFormChange("address_line1", event.target.value)} value={form.address_line1} />
            </label>
            <label className="form-field">
              <span>Address line 2</span>
              <input onChange={(event) => onFormChange("address_line2", event.target.value)} value={form.address_line2} />
            </label>
            <label className="form-field">
              <span>City</span>
              <input onChange={(event) => onFormChange("city", event.target.value)} value={form.city} />
            </label>
            <label className="form-field">
              <span>State</span>
              <input onChange={(event) => onFormChange("state", event.target.value)} value={form.state} />
            </label>
            <label className="form-field">
              <span>Postal code</span>
              <input onChange={(event) => onFormChange("postal_code", event.target.value)} value={form.postal_code} />
            </label>
            <label className="form-field">
              <span>Country</span>
              <input onChange={(event) => onFormChange("country", event.target.value)} value={form.country} />
            </label>
            <label className="form-field checkbox-field span-2">
              <input
                checked={Boolean(form.allow_negative_stock)}
                onChange={(event) => onFormChange("allow_negative_stock", event.target.checked)}
                type="checkbox"
              />
              <span>Allow negative stock</span>
            </label>
            <label className="form-field span-2">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewWarehouse && (
          <div className="preview-summary">
            <div>
              <span>Warehouse</span>
              <strong>{previewWarehouse.warehouse_code}</strong>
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
              <span>Type</span>
              <strong>{previewWarehouse.warehouse_type}</strong>
            </div>
            <div>
              <span>Negative stock</span>
              <strong>{previewWarehouse.allow_negative_stock ? "Allowed" : "Blocked"}</strong>
            </div>
            <div>
              <span>Eligible</span>
              <strong>{preview.preview.transaction_eligible_after_commit ? "Yes" : "No"}</strong>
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
