import { AlertTriangle, Archive, Ban, CheckCircle2, CircleDollarSign, ClipboardCheck, ClipboardList, Edit3, Eye, Play, Plus, RefreshCw, Save, Unlock, X } from "lucide-react";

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
export function FixedAssetsPage({
  accounts,
  assets,
  busy,
  disposalBusy,
  disposalErrors,
  disposalForm,
  disposalLoading,
  disposalModal,
  disposalPreview,
  disposals,
  depreciationBusy,
  depreciationErrors,
  depreciationForm,
  depreciationLoading,
  depreciationModal,
  depreciationPreview,
  depreciationSchedules,
  errors,
  fiscalPeriods,
  form,
  loading,
  modal,
  onCapitalize,
  onCloseDisposalModal,
  onCloseModal,
  onCloseDepreciationModal,
  onCloseTransferModal,
  onCommit,
  onCommitDisposal,
  onCommitDepreciation,
  onCommitTransfer,
  onCreate,
  onCreateDisposal,
  onCreateTransfer,
  onDisposalAction,
  onDisposalFormChange,
  onDepreciationAction,
  onDepreciationFormChange,
  onEditDisposal,
  onEditDepreciation,
  onEdit,
  onEditTransfer,
  onFormChange,
  onGenerateDepreciation,
  onOpenFinancialClose,
  onOpenFixedAssetReports,
  onOpenSubledgerPosting,
  onPreview,
  onPreviewDisposal,
  onPreviewDepreciation,
  onPreviewTransfer,
  onRefresh,
  onRefreshDisposals,
  onRefreshDepreciation,
  onRefreshTransfers,
  onStatusChange,
  onTransferAction,
  onTransferFormChange,
  transferBusy,
  transferErrors,
  transferForm,
  transferLoading,
  transferModal,
  transferPreview,
  transfers,
  preview,
}) {
  const sortedAssets = [...assets].sort(
    (left, right) =>
      String(right.acquisition_date).localeCompare(String(left.acquisition_date)) ||
      String(left.asset_number).localeCompare(String(right.asset_number)),
  );
  const draftCount = assets.filter((asset) => asset.status === "Draft").length;
  const activeCount = assets.filter((asset) => asset.status === "Active").length;
  const capitalizedCount = assets.filter((asset) => asset.capitalization_status === "Capitalized").length;
  const acquisitionCost = assets.reduce((total, asset) => total + Number(asset.acquisition_cost || 0), 0);
  const netBookValue = assets.reduce((total, asset) => total + Number(asset.net_book_value || 0), 0);
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open").length;
  const postedSchedules = depreciationSchedules.filter((schedule) => schedule.status === "Posted").length;
  const approvedSchedules = depreciationSchedules.filter((schedule) => schedule.status === "Approved").length;
  const postedTransfers = transfers.filter((transfer) => transfer.status === "Posted").length;
  const postedDisposals = disposals.filter((disposal) => disposal.status === "Posted").length;
  const eligibleDepreciationAssets = assets.filter(
    (asset) =>
      asset.status === "Active" &&
      asset.capitalization_status === "Capitalized" &&
      asset.depreciation_method !== "None" &&
      Number(asset.depreciable_basis || 0) > Number(asset.accumulated_depreciation || 0),
  );
  const activeCapitalizedAssets = assets.filter(
    (asset) => asset.status === "Active" && asset.capitalization_status === "Capitalized",
  );
  const sortedTransfers = [...transfers].sort(
    (left, right) =>
      String(right.transfer_date).localeCompare(String(left.transfer_date)) ||
      String(left.transfer_number).localeCompare(String(right.transfer_number)),
  );
  const sortedDisposals = [...disposals].sort(
    (left, right) =>
      String(right.disposal_date).localeCompare(String(left.disposal_date)) ||
      String(left.disposal_number).localeCompare(String(right.disposal_number)),
  );
  const latestScheduleByAsset = new Map();
  for (const schedule of depreciationSchedules) {
    const current = latestScheduleByAsset.get(schedule.asset_id);
    if (!current || String(schedule.updated_at || schedule.depreciation_start_date).localeCompare(String(current.updated_at || current.depreciation_start_date)) >= 0) {
      latestScheduleByAsset.set(schedule.asset_id, schedule);
    }
  }

  return (
    <>
      <section className="status-strip compact" aria-label="Fixed Assets register status">
        <Metric label="Assets" value={formatNumber(assets.length)} tone="teal" />
        <Metric label="Draft" value={formatNumber(draftCount)} tone="amber" />
        <Metric label="Active" value={formatNumber(activeCount)} tone="green" />
        <Metric label="Capitalized" value={formatNumber(capitalizedCount)} tone="green" />
        <Metric label="Acquisition cost" value={formatMoney(acquisitionCost)} tone="violet" />
        <Metric label="Net book" value={formatMoney(netBookValue)} tone="teal" />
        <Metric label="Dep schedules" value={formatNumber(depreciationSchedules.length)} tone="violet" />
        <Metric label="Posted" value={formatNumber(postedSchedules)} tone="green" />
        <Metric label="Transfers" value={formatNumber(transfers.length)} tone="teal" />
        <Metric label="Disposals" value={formatNumber(disposals.length)} tone="amber" />
        <Metric label="Open periods" value={formatNumber(openPeriods)} tone="green" />
      </section>

      <section className="content-grid">
        <Panel title="Asset Register" meta={loading ? "loading" : `${assets.length} assets`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Capture fixed asset acquisitions as Draft register records, preview accounting impact, and commit only after validation passes.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={busy} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={busy} onClick={onCreate} type="button">
                <Plus size={16} />
                <span>Create Asset</span>
              </button>
            </div>
          </div>

          {errors.length > 0 && !modal && <ValidationErrors errors={errors} />}

          {sortedAssets.length ? (
            <FixedAssetsTable
              assets={sortedAssets}
              busy={busy}
              latestScheduleByAsset={latestScheduleByAsset}
              onCapitalize={onCapitalize}
              onCreateDisposal={onCreateDisposal}
              onCreateTransfer={onCreateTransfer}
              onEdit={onEdit}
              onGenerateDepreciation={onGenerateDepreciation}
              onStatusChange={onStatusChange}
            />
          ) : (
            <div className="empty-state tall">
              No fixed assets exist yet. Create a Draft acquisition record, preview its book values, then capitalize it after an open fiscal period is available.
            </div>
          )}
        </Panel>

        <Panel title="Acquisition Controls" meta="ERP-08 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, capitalization, and status actions validate before CSV writes."],
              ["Confirmation", "Required", "Commit endpoints require X-Confirm-Generation: true before audit append."],
              ["Book Values", "Captured", "Cost, salvage, depreciable basis, accumulated depreciation, and net book value are stored."],
              ["Audit", "Appending", "Asset and depreciation commits append Fixed Assets workflow operation events."],
            ]}
          />
          <div className="status-detail">
            <strong>Asset acquisition stores register and accounting readiness data; depreciation posting now updates accumulated depreciation and net book value.</strong>
          </div>
          <button className="control-button compact primary" onClick={onOpenFixedAssetReports} type="button">
            <ClipboardList size={16} />
            <span>Open Fixed Asset Reports</span>
          </button>
          <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
            <ClipboardCheck size={16} />
            <span>Open Close Dashboard</span>
          </button>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel
          title="Depreciation Schedules"
          meta={depreciationLoading ? "loading" : `${depreciationSchedules.length} schedules`}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Generate straight-line schedules for Active capitalized assets, route them through approval, then post depreciation into fixed asset book values.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={depreciationBusy} onClick={onRefreshDepreciation} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={depreciationBusy || eligibleDepreciationAssets.length === 0}
                onClick={() => onGenerateDepreciation()}
                type="button"
              >
                <Plus size={16} />
                <span>Generate Schedule</span>
              </button>
            </div>
          </div>

          {depreciationErrors.length > 0 && !depreciationModal && <ValidationErrors errors={depreciationErrors} />}

          {depreciationSchedules.length ? (
            <DepreciationSchedulesTable
              busy={depreciationBusy}
              onAction={onDepreciationAction}
              onEdit={onEditDepreciation}
              schedules={depreciationSchedules}
            />
          ) : (
            <div className="empty-state tall">
              No depreciation schedules exist yet. Generate a Straight Line schedule for an Active capitalized asset, preview the lines, then submit it for approval.
            </div>
          )}
        </Panel>

        <Panel title="Depreciation Controls" meta="ERP-08-02 active">
          <ReadinessCards
            cards={[
              ["Eligible assets", formatNumber(eligibleDepreciationAssets.length), "Active, Capitalized, depreciable assets can generate schedules."],
              ["Approved", formatNumber(approvedSchedules), "Approved schedules are ready for posting into fixed asset book values."],
              ["Posting", openPeriods ? "Open period" : "Period needed", "Posting validates fiscal period eligibility before CSV writes."],
              ["GL Journals", "Future", "Depreciation posting records accounting impact but does not create GL journals yet."],
            ]}
          />
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Asset Transfers" meta={transferLoading ? "loading" : `${transfers.length} transfers`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Move Active capitalized assets between locations, departments, or custodians through submit, approve, and post controls.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={transferBusy} onClick={onRefreshTransfers} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={transferBusy || activeCapitalizedAssets.length === 0}
                onClick={() => onCreateTransfer()}
                type="button"
              >
                <Plus size={16} />
                <span>Create Transfer</span>
              </button>
            </div>
          </div>

          {transferErrors.length > 0 && !transferModal && <ValidationErrors errors={transferErrors} />}

          {sortedTransfers.length ? (
            <FixedAssetTransfersTable
              busy={transferBusy}
              onAction={onTransferAction}
              onEdit={onEditTransfer}
              transfers={sortedTransfers}
            />
          ) : (
            <div className="empty-state tall">
              No asset transfers exist yet. Create a transfer for an Active capitalized asset, preview the before/after values, then submit it for approval.
            </div>
          )}
        </Panel>

        <Panel title="Transfer Controls" meta="ERP-08-03 active">
          <ReadinessCards
            cards={[
              ["Eligible assets", formatNumber(activeCapitalizedAssets.length), "Active, Capitalized assets can enter transfer or disposal workflows."],
              ["Posted transfers", formatNumber(postedTransfers), "Posting updates the asset register location, department, and custodian."],
              ["Immutable", "Posted", "Posted and Voided transfer records cannot be edited through the draft workflow."],
              ["Audit", "Appending", "Each transfer commit appends a Fixed Assets workflow operation event."],
            ]}
          />
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Asset Disposals" meta={disposalLoading ? "loading" : `${disposals.length} disposals`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Dispose Active capitalized assets, preview current book value and gain/loss, then post the asset to Disposed status.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={disposalBusy} onClick={onRefreshDisposals} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={disposalBusy || activeCapitalizedAssets.length === 0}
                onClick={() => onCreateDisposal()}
                type="button"
              >
                <Plus size={16} />
                <span>Create Disposal</span>
              </button>
              <button className="control-button compact" onClick={onOpenSubledgerPosting} type="button">
                <ClipboardList size={16} />
                <span>Posting Workbench</span>
              </button>
            </div>
          </div>

          {disposalErrors.length > 0 && !disposalModal && <ValidationErrors errors={disposalErrors} />}

          {sortedDisposals.length ? (
            <FixedAssetDisposalsTable
              busy={disposalBusy}
              disposals={sortedDisposals}
              onAction={onDisposalAction}
              onEdit={onEditDisposal}
            />
          ) : (
            <div className="empty-state tall">
              No asset disposals exist yet. Create a disposal to preview proceeds, costs, net book value, and gain/loss before approval.
            </div>
          )}
        </Panel>

        <Panel title="Disposal Controls" meta="ERP-08-03 active">
          <ReadinessCards
            cards={[
              ["Posted disposals", formatNumber(postedDisposals), "Posting marks the fixed asset Disposed and sets active net book value to zero."],
              ["Book value", "Preserved", "The disposal record keeps acquisition cost, accumulated depreciation, and pre-disposal NBV."],
              ["Period", openPeriods ? "Available" : "Needed", "Disposal posting validates Open fiscal period eligibility."],
              ["GL Journals", "Future", "Disposal previews accounting impact; source-linked journal creation remains a follow-up."],
            ]}
          />
        </Panel>
      </section>

      {modal && (
        <FixedAssetModal
          accounts={accounts}
          busy={busy}
          errors={errors}
          fiscalPeriods={fiscalPeriods}
          form={form}
          modal={modal}
          onClose={onCloseModal}
          onCommit={onCommit}
          onFormChange={onFormChange}
          onPreview={onPreview}
          preview={preview}
        />
      )}

      {depreciationModal && (
        <DepreciationScheduleModal
          assets={eligibleDepreciationAssets}
          busy={depreciationBusy}
          errors={depreciationErrors}
          fiscalPeriods={fiscalPeriods}
          form={depreciationForm}
          modal={depreciationModal}
          onClose={onCloseDepreciationModal}
          onCommit={onCommitDepreciation}
          onFormChange={onDepreciationFormChange}
          onPreview={onPreviewDepreciation}
          preview={depreciationPreview}
        />
      )}

      {transferModal && (
        <FixedAssetTransferModal
          assets={activeCapitalizedAssets}
          busy={transferBusy}
          errors={transferErrors}
          form={transferForm}
          modal={transferModal}
          onClose={onCloseTransferModal}
          onCommit={onCommitTransfer}
          onFormChange={onTransferFormChange}
          onPreview={onPreviewTransfer}
          preview={transferPreview}
        />
      )}

      {disposalModal && (
        <FixedAssetDisposalModal
          accounts={accounts}
          assets={activeCapitalizedAssets}
          busy={disposalBusy}
          errors={disposalErrors}
          fiscalPeriods={fiscalPeriods}
          form={disposalForm}
          modal={disposalModal}
          onClose={onCloseDisposalModal}
          onCommit={onCommitDisposal}
          onFormChange={onDisposalFormChange}
          onPreview={onPreviewDisposal}
          preview={disposalPreview}
        />
      )}
    </>
  );
}

function FixedAssetsTable({
  assets,
  busy,
  latestScheduleByAsset,
  onCapitalize,
  onCreateDisposal,
  onCreateTransfer,
  onEdit,
  onGenerateDepreciation,
  onStatusChange,
}) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Asset</th>
            <th>Type</th>
            <th>Dates</th>
            <th>Book value</th>
            <th>Depreciation</th>
            <th>Capitalization</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {assets.map((asset) => {
            const latestSchedule = latestScheduleByAsset.get(asset.asset_id);
            const depreciationReady =
              asset.status === "Active" &&
              asset.capitalization_status === "Capitalized" &&
              asset.depreciation_method !== "None" &&
              Number(asset.depreciable_basis || 0) > Number(asset.accumulated_depreciation || 0);
            const lifecycleReady = asset.status === "Active" && asset.capitalization_status === "Capitalized";
            return (
              <tr key={asset.asset_id}>
                <td>
                  <div className="stacked-cell">
                    <span>{asset.asset_number}</span>
                    <small>{asset.asset_name}</small>
                  </div>
                </td>
                <td>
                  <div className="stacked-cell">
                    <span>{asset.asset_type}</span>
                    <small>{asset.asset_category}</small>
                  </div>
                </td>
                <td>
                  <div className="stacked-cell">
                    <span>{asset.acquisition_date}</span>
                    <small>{asset.placed_in_service_date ? `Service ${asset.placed_in_service_date}` : "Not in service"}</small>
                  </div>
                </td>
                <td>
                  <div className="stacked-cell">
                    <span>{formatMoney(asset.net_book_value)}</span>
                    <small>Accum {formatMoney(asset.accumulated_depreciation)}</small>
                  </div>
                </td>
                <td>
                  <div className="stacked-cell">
                    <span>{depreciationReady ? "Ready" : asset.depreciation_method === "None" ? "Not depreciable" : "Not ready"}</span>
                    <small>{latestSchedule ? `${latestSchedule.schedule_number} ${latestSchedule.status}` : "No schedule"}</small>
                  </div>
                </td>
                <td>
                  <StatusBadge status={asset.capitalization_status} />
                </td>
                <td>
                  <StatusBadge status={asset.status} />
                </td>
                <td>
                  <div className="row-actions">
                    <button
                      className="icon-button"
                      disabled={busy || asset.status !== "Draft"}
                      onClick={() => onEdit(asset)}
                      title="Edit draft fixed asset"
                      type="button"
                    >
                      <Edit3 size={15} />
                    </button>
                    <button
                      className="icon-button"
                      disabled={busy || asset.status !== "Draft" || asset.capitalization_status === "Capitalized"}
                      onClick={() => onCapitalize(asset)}
                      title="Capitalize fixed asset"
                      type="button"
                    >
                      <Play size={15} />
                    </button>
                    <button
                      className="icon-button"
                      disabled={busy || !depreciationReady}
                      onClick={() => onGenerateDepreciation(asset)}
                      title="Generate depreciation schedule"
                      type="button"
                    >
                      <CircleDollarSign size={15} />
                    </button>
                    <button
                      className="icon-button"
                      disabled={busy || !lifecycleReady}
                      onClick={() => onCreateTransfer(asset)}
                      title="Create asset transfer"
                      type="button"
                    >
                      <ClipboardCheck size={15} />
                    </button>
                    <button
                      className="icon-button"
                      disabled={busy || !lifecycleReady}
                      onClick={() => onCreateDisposal(asset)}
                      title="Create asset disposal"
                      type="button"
                    >
                      <Archive size={15} />
                    </button>
                    {fixedAssetActionsFor(asset).map(({ icon: Icon, label, status }) => (
                      <button
                        className="icon-button"
                        disabled={busy}
                        key={status}
                        onClick={() => onStatusChange(asset, status)}
                        title={label}
                        type="button"
                      >
                        <Icon size={15} />
                      </button>
                    ))}
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function FixedAssetTransfersTable({ busy, onAction, onEdit, transfers }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Transfer</th>
            <th>Asset</th>
            <th>Movement</th>
            <th>Custodian</th>
            <th>Status</th>
            <th>Approval</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {transfers.map((transfer) => (
            <tr key={transfer.fixed_asset_transfer_id}>
              <td>
                <div className="stacked-cell">
                  <span>{transfer.transfer_number}</span>
                  <small>{transfer.transfer_date}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{transfer.asset_number}</span>
                  <small>{transfer.asset_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{transfer.from_location || "None"} to {transfer.to_location || "None"}</span>
                  <small>{transfer.from_department || "None"} to {transfer.to_department || "None"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{transfer.to_custodian || "Unassigned"}</span>
                  <small>From {transfer.from_custodian || "unassigned"}</small>
                </div>
              </td>
              <td>
                <StatusBadge status={transfer.status} />
              </td>
              <td>
                <StatusBadge status={transfer.approval_status} />
              </td>
              <td>{transfer.updated_at || transfer.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || transfer.status !== "Draft"}
                    onClick={() => onEdit(transfer)}
                    title="Edit draft transfer"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {fixedAssetLifecycleActionsFor(transfer).map(({ actionKey, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={actionKey}
                      onClick={() => onAction(transfer, actionKey)}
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

function FixedAssetDisposalsTable({ busy, disposals, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Disposal</th>
            <th>Asset</th>
            <th>Book value</th>
            <th>Proceeds</th>
            <th>Gain/loss</th>
            <th>Status</th>
            <th>Approval</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {disposals.map((disposal) => (
            <tr key={disposal.fixed_asset_disposal_id}>
              <td>
                <div className="stacked-cell">
                  <span>{disposal.disposal_number}</span>
                  <small>{disposal.disposal_date} / {disposal.disposal_method}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{disposal.asset_number}</span>
                  <small>{disposal.asset_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(disposal.net_book_value_before_disposal)}</span>
                  <small>Accum {formatMoney(disposal.accumulated_depreciation)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(disposal.disposal_proceeds)}</span>
                  <small>Costs {formatMoney(disposal.disposal_costs)}</small>
                </div>
              </td>
              <td>{formatMoney(disposal.gain_loss_amount)}</td>
              <td>
                <StatusBadge status={disposal.status} />
              </td>
              <td>
                <StatusBadge status={disposal.approval_status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || disposal.status !== "Draft"}
                    onClick={() => onEdit(disposal)}
                    title="Edit draft disposal"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {fixedAssetLifecycleActionsFor(disposal).map(({ actionKey, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={actionKey}
                      onClick={() => onAction(disposal, actionKey)}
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

function fixedAssetLifecycleActionsFor(record) {
  if (record.status === "Draft") {
    return [
      { actionKey: "submit", label: "Submit for approval", icon: Play },
      { actionKey: "void", label: "Void draft", icon: Ban },
    ];
  }
  if (record.status === "Pending Approval") {
    return [
      { actionKey: "approve", label: "Approve", icon: CheckCircle2 },
      { actionKey: "reject", label: "Reject", icon: X },
    ];
  }
  if (record.status === "Approved") {
    return [{ actionKey: "post", label: "Post", icon: Save }];
  }
  if (record.status === "Rejected") {
    return [{ actionKey: "void", label: "Void rejected record", icon: Ban }];
  }
  return [];
}

function DepreciationSchedulesTable({ busy, onAction, onEdit, schedules }) {
  const sortedSchedules = [...schedules].sort(
    (left, right) =>
      String(right.depreciation_start_date).localeCompare(String(left.depreciation_start_date)) ||
      String(left.schedule_number).localeCompare(String(right.schedule_number)),
  );
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Schedule</th>
            <th>Asset</th>
            <th>Method</th>
            <th>Amounts</th>
            <th>Book value</th>
            <th>Status</th>
            <th>Approval</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {sortedSchedules.map((schedule) => (
            <tr key={schedule.depreciation_schedule_id}>
              <td>
                <div className="stacked-cell">
                  <span>{schedule.schedule_number}</span>
                  <small>{schedule.depreciation_start_date} to {schedule.depreciation_end_date || "pending"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{schedule.asset_number}</span>
                  <small>{schedule.asset_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{schedule.depreciation_method}</span>
                  <small>{schedule.line_count || 0} lines</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(schedule.scheduled_depreciation_amount)}</span>
                  <small>Posted {formatMoney(schedule.posted_depreciation_amount)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(schedule.net_book_value_after)}</span>
                  <small>Before {formatMoney(schedule.net_book_value_before)}</small>
                </div>
              </td>
              <td>
                <StatusBadge status={schedule.status} />
              </td>
              <td>
                <StatusBadge status={schedule.approval_status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || schedule.status !== "Draft"}
                    onClick={() => onEdit(schedule)}
                    title="Edit draft depreciation schedule"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {depreciationScheduleActionsFor(schedule).map(({ actionKey, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={actionKey}
                      onClick={() => onAction(schedule, actionKey)}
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

function depreciationScheduleActionsFor(schedule) {
  if (schedule.status === "Draft") {
    return [
      { actionKey: "submit", label: "Submit depreciation schedule", icon: Play },
      { actionKey: "void", label: "Void depreciation schedule", icon: Ban },
    ];
  }
  if (schedule.status === "Pending Approval") {
    return [
      { actionKey: "approve", label: "Approve depreciation schedule", icon: CheckCircle2 },
      { actionKey: "reject", label: "Reject depreciation schedule", icon: X },
    ];
  }
  if (schedule.status === "Approved") {
    return [{ actionKey: "post", label: "Post depreciation schedule", icon: Save }];
  }
  if (schedule.status === "Rejected") {
    return [{ actionKey: "void", label: "Void rejected depreciation schedule", icon: Ban }];
  }
  return [];
}

function fixedAssetActionsFor(asset) {
  if (asset.status === "Draft") {
    return [{ status: "Retired", label: "Retire draft asset", icon: Ban }];
  }
  if (asset.status === "Active") {
    return [
      { status: "Impaired", label: "Mark impaired", icon: AlertTriangle },
      { status: "Retired", label: "Retire asset", icon: Ban },
    ];
  }
  if (asset.status === "Impaired") {
    return [
      { status: "Active", label: "Reactivate impaired asset", icon: Unlock },
      { status: "Retired", label: "Retire asset", icon: Ban },
    ];
  }
  return [];
}

function FixedAssetTransferModal({ assets, busy, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview }) {
  const canCommit = preview?.validation?.valid;
  const previewTransfer = preview?.preview?.transfer;
  const isAction = modal.mode === "action";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Fixed Assets / Transfers</span>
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
              {modal.transfer.transfer_number} / {fixedAssetLifecycleActionLabel(modal.actionKey)}
            </strong>
            <p>{fixedAssetLifecycleActionDescription(modal.actionKey, "transfer")}</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {(modal.actionKey === "reject" || modal.actionKey === "void") && (
              <label className="form-field">
                <span>{modal.actionKey === "reject" ? "Rejection reason" : "Void reason"}</span>
                <input onChange={(event) => onFormChange("reason", event.target.value)} value={form.reason} />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Transfer number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("transfer_number", event.target.value)}
                  value={form.transfer_number}
                />
              </label>
              <label className="form-field">
                <span>Asset</span>
                <select onChange={(event) => onFormChange("asset_id", event.target.value)} value={form.asset_id}>
                  <option value="">Select asset</option>
                  {form.asset_id && !assets.some((asset) => asset.asset_id === form.asset_id) && (
                    <option value={form.asset_id}>{form.asset_number || form.asset_id}</option>
                  )}
                  {assets.map((asset) => (
                    <option key={asset.asset_id} value={asset.asset_id}>
                      {asset.asset_number} - {asset.asset_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Transfer date</span>
                <input onChange={(event) => onFormChange("transfer_date", event.target.value)} type="date" value={form.transfer_date} />
              </label>
              <label className="form-field">
                <span>Reason code</span>
                <input onChange={(event) => onFormChange("reason_code", event.target.value)} value={form.reason_code} />
              </label>
              <label className="form-field">
                <span>Current location</span>
                <input disabled value={form.from_location} />
              </label>
              <label className="form-field">
                <span>New location</span>
                <input onChange={(event) => onFormChange("to_location", event.target.value)} value={form.to_location} />
              </label>
              <label className="form-field">
                <span>Current department</span>
                <input disabled value={form.from_department} />
              </label>
              <label className="form-field">
                <span>New department</span>
                <input onChange={(event) => onFormChange("to_department", event.target.value)} value={form.to_department} />
              </label>
              <label className="form-field">
                <span>Current custodian</span>
                <input disabled value={form.from_custodian} />
              </label>
              <label className="form-field">
                <span>New custodian</span>
                <input onChange={(event) => onFormChange("to_custodian", event.target.value)} value={form.to_custodian} />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input onChange={(event) => onFormChange("notes", event.target.value)} value={form.notes} />
              </label>
              <label className="form-field span-2">
                <span>Actor</span>
                <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
              </label>
            </div>

            <div className="preview-summary">
              <div>
                <span>Asset</span>
                <strong>{form.asset_number || "Select"}</strong>
              </div>
              <div>
                <span>Location</span>
                <strong>{form.from_location || "None"} to {form.to_location || "None"}</strong>
              </div>
              <div>
                <span>Department</span>
                <strong>{form.from_department || "None"} to {form.to_department || "None"}</strong>
              </div>
              <div>
                <span>Custodian</span>
                <strong>{form.to_custodian || "Unassigned"}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewTransfer && (
          <div className="preview-summary">
            <div>
              <span>Transfer</span>
              <strong>{previewTransfer.transfer_number}</strong>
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
              <span>Location</span>
              <strong>{previewTransfer.from_location || "None"} to {previewTransfer.to_location || "None"}</strong>
            </div>
            <div>
              <span>Department</span>
              <strong>{previewTransfer.from_department || "None"} to {previewTransfer.to_department || "None"}</strong>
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
          <button className="control-button compact primary" disabled={busy || !canCommit} onClick={onCommit} type="button">
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function FixedAssetDisposalModal({
  accounts,
  assets,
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
  const canCommit = preview?.validation?.valid;
  const previewDisposal = preview?.preview?.disposal;
  const accountingImpact = preview?.preview?.accounting_impact ?? {};
  const isAction = modal.mode === "action";
  const postingAccounts = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Fixed Assets / Disposals</span>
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
              {modal.disposal.disposal_number} / {fixedAssetLifecycleActionLabel(modal.actionKey)}
            </strong>
            <p>{fixedAssetLifecycleActionDescription(modal.actionKey, "disposal")}</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {modal.actionKey === "post" && (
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
                        {period.period_name} ({period.period_id})
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            )}
            {(modal.actionKey === "reject" || modal.actionKey === "void") && (
              <label className="form-field">
                <span>{modal.actionKey === "reject" ? "Rejection reason" : "Void reason"}</span>
                <input onChange={(event) => onFormChange("reason", event.target.value)} value={form.reason} />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Disposal number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("disposal_number", event.target.value)}
                  value={form.disposal_number}
                />
              </label>
              <label className="form-field">
                <span>Asset</span>
                <select onChange={(event) => onFormChange("asset_id", event.target.value)} value={form.asset_id}>
                  <option value="">Select asset</option>
                  {form.asset_id && !assets.some((asset) => asset.asset_id === form.asset_id) && (
                    <option value={form.asset_id}>{form.asset_number || form.asset_id}</option>
                  )}
                  {assets.map((asset) => (
                    <option key={asset.asset_id} value={asset.asset_id}>
                      {asset.asset_number} - {asset.asset_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Disposal date</span>
                <input onChange={(event) => onFormChange("disposal_date", event.target.value)} type="date" value={form.disposal_date} />
              </label>
              <label className="form-field">
                <span>Method</span>
                <select onChange={(event) => onFormChange("disposal_method", event.target.value)} value={form.disposal_method}>
                  {fixedAssetDisposalMethods.map((method) => (
                    <option key={method} value={method}>
                      {method}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Posting date</span>
                <input onChange={(event) => onFormChange("posting_date", event.target.value)} type="date" value={form.posting_date} />
              </label>
              <label className="form-field">
                <span>Fiscal period</span>
                <select onChange={(event) => onFormChange("period_id", event.target.value)} value={form.period_id}>
                  <option value="">Select period</option>
                  {form.period_id && !openPeriods.some((period) => period.period_id === form.period_id) && (
                    <option value={form.period_id}>{form.period_id}</option>
                  )}
                  {openPeriods.map((period) => (
                    <option key={period.period_id} value={period.period_id}>
                      {period.period_name} ({period.period_id})
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Proceeds</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("disposal_proceeds", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.disposal_proceeds}
                />
              </label>
              <label className="form-field">
                <span>Disposal costs</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("disposal_costs", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.disposal_costs}
                />
              </label>
              <AccountCodeField
                accounts={postingAccounts}
                label="Asset account"
                onChange={(value) => onFormChange("asset_account_code", value)}
                value={form.asset_account_code}
              />
              <AccountCodeField
                accounts={postingAccounts}
                label="Accumulated depreciation account"
                onChange={(value) => onFormChange("accumulated_depreciation_account_code", value)}
                value={form.accumulated_depreciation_account_code}
              />
              <AccountCodeField
                accounts={postingAccounts}
                label="Gain/loss account"
                onChange={(value) => onFormChange("gain_loss_account_code", value)}
                value={form.gain_loss_account_code}
              />
              <AccountCodeField
                accounts={postingAccounts}
                label="Cash or receivable account"
                onChange={(value) => onFormChange("cash_or_receivable_account_code", value)}
                value={form.cash_or_receivable_account_code}
              />
              <label className="form-field">
                <span>Buyer or recipient</span>
                <input onChange={(event) => onFormChange("buyer_or_recipient", event.target.value)} value={form.buyer_or_recipient} />
              </label>
              <label className="form-field">
                <span>Reference number</span>
                <input onChange={(event) => onFormChange("reference_number", event.target.value)} value={form.reference_number} />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input onChange={(event) => onFormChange("notes", event.target.value)} value={form.notes} />
              </label>
              <label className="form-field span-2">
                <span>Actor</span>
                <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
              </label>
            </div>

            <div className="preview-summary">
              <div>
                <span>Asset</span>
                <strong>{form.asset_number || "Select"}</strong>
              </div>
              <div>
                <span>Net book</span>
                <strong>{formatMoney(form.net_book_value_before_disposal)}</strong>
              </div>
              <div>
                <span>Proceeds</span>
                <strong>{formatMoney(form.disposal_proceeds)}</strong>
              </div>
              <div>
                <span>Costs</span>
                <strong>{formatMoney(form.disposal_costs)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewDisposal && (
          <div className="preview-summary">
            <div>
              <span>Disposal</span>
              <strong>{previewDisposal.disposal_number}</strong>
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
              <span>Net book</span>
              <strong>{formatMoney(previewDisposal.net_book_value_before_disposal)}</strong>
            </div>
            <div>
              <span>Gain/loss</span>
              <strong>{formatMoney(previewDisposal.gain_loss_amount)}</strong>
            </div>
          </div>
        )}

        {previewDisposal && (
          <div className="status-detail">
            <strong>Accounting impact</strong>
            <span>
              Proceeds {formatMoney(accountingImpact.proceeds_debit)}, accumulated depreciation {formatMoney(accountingImpact.accumulated_depreciation_debit)}, fixed asset cost {formatMoney(accountingImpact.acquisition_cost_credit)}, gain/loss {formatMoney(accountingImpact.gain_loss_amount)}.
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

function fixedAssetLifecycleActionLabel(action) {
  const labels = {
    submit: "Submit",
    approve: "Approve",
    reject: "Reject",
    post: "Post",
    void: "Void",
  };
  return labels[action] ?? "Action";
}

function fixedAssetLifecycleActionDescription(action, workflow) {
  const noun = workflow === "disposal" ? "disposal" : "transfer";
  const descriptions = {
    submit: `Submitting routes the ${noun} for approval without changing the asset register.`,
    approve: `Approving releases the ${noun} for posting.`,
    reject: `Rejecting records a review reason and leaves the asset register unchanged.`,
    post:
      workflow === "disposal"
        ? "Posting marks the asset Disposed and sets active net book value to zero."
        : "Posting updates location, department, and custodian on the asset register.",
    void: `Voiding closes the ${noun} without deleting its audit history.`,
  };
  return descriptions[action] ?? "Preview the workflow action before committing it.";
}

function DepreciationScheduleModal({
  assets,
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
  const previewSchedule = preview?.preview?.schedule;
  const previewLines = preview?.preview?.lines ?? [];
  const depreciationSummary = preview?.preview?.depreciation_summary ?? {};
  const accountingImpact = preview?.preview?.accounting_impact ?? {};
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");
  const isAction = modal?.mode === "action";
  const isPost = modal?.actionKey === "post";
  const needsReason = modal?.actionKey === "reject" || modal?.actionKey === "void";

  return (
    <div className="modal-backdrop" role="presentation">
      <section aria-modal="true" className="workflow-modal" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Fixed Assets / Depreciation</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close modal" type="button">
            <X size={16} />
          </button>
        </div>

        {isAction ? (
          <div className="form-grid">
            <label className="form-field">
              <span>Schedule</span>
              <input disabled value={`${modal.schedule.schedule_number} - ${modal.schedule.status}`} />
            </label>
            <label className="form-field">
              <span>Asset</span>
              <input disabled value={`${modal.schedule.asset_number} - ${modal.schedule.asset_name}`} />
            </label>
            <label className="form-field">
              <span>Action</span>
              <input disabled value={modal.actionKey} />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {isPost && (
              <>
                <label className="form-field">
                  <span>Posting date</span>
                  <input onChange={(event) => onFormChange("posting_date", event.target.value)} type="date" value={form.posting_date} />
                </label>
                <label className="form-field">
                  <span>Fiscal period</span>
                  <select onChange={(event) => onFormChange("period_id", event.target.value)} value={form.period_id}>
                    <option value="">Select open period</option>
                    {openPeriods.map((period) => (
                      <option key={period.period_id} value={period.period_id}>
                        {period.period_name} ({period.start_date} to {period.end_date})
                      </option>
                    ))}
                  </select>
                </label>
              </>
            )}
            {needsReason && (
              <label className="form-field span-2">
                <span>Reason</span>
                <textarea onChange={(event) => onFormChange("reason", event.target.value)} rows={2} value={form.reason} />
              </label>
            )}
            <div className="status-detail span-2">
              <strong>
                Posting updates the fixed asset accumulated depreciation and net book value. Posted reversal and GL journal creation remain future workflows.
              </strong>
            </div>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Schedule number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("schedule_number", event.target.value)}
                value={form.schedule_number}
              />
            </label>
            <label className="form-field">
              <span>Asset</span>
              <select disabled={modal.mode === "edit"} onChange={(event) => onFormChange("asset_id", event.target.value)} value={form.asset_id}>
                <option value="">Select depreciable asset</option>
                {assets.map((asset) => (
                  <option key={asset.asset_id} value={asset.asset_id}>
                    {asset.asset_number} - {asset.asset_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Depreciation start</span>
              <input
                onChange={(event) => onFormChange("depreciation_start_date", event.target.value)}
                type="date"
                value={form.depreciation_start_date}
              />
            </label>
            <label className="form-field">
              <span>Status</span>
              <select disabled value={modal.schedule?.status ?? "Draft"}>
                {depreciationScheduleStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field span-2">
              <span>Notes</span>
              <textarea onChange={(event) => onFormChange("notes", event.target.value)} rows={2} value={form.notes} />
            </label>
            <label className="form-field span-2">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewSchedule && (
          <>
            <div className="preview-summary">
              <div>
                <span>Schedule</span>
                <strong>{previewSchedule.schedule_number}</strong>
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
                <strong>{formatNumber(depreciationSummary.line_count || previewLines.length)}</strong>
              </div>
              <div>
                <span>Scheduled</span>
                <strong>{formatMoney(depreciationSummary.scheduled_depreciation_amount)}</strong>
              </div>
              <div>
                <span>Posted</span>
                <strong>{formatMoney(depreciationSummary.posted_depreciation_amount)}</strong>
              </div>
            </div>
            <div className="preview-summary">
              <div>
                <span>Prior accumulated</span>
                <strong>{formatMoney(depreciationSummary.prior_accumulated_depreciation)}</strong>
              </div>
              <div>
                <span>Book before</span>
                <strong>{formatMoney(depreciationSummary.net_book_value_before)}</strong>
              </div>
              <div>
                <span>Book after</span>
                <strong>{formatMoney(depreciationSummary.net_book_value_after)}</strong>
              </div>
              <div>
                <span>Debit expense</span>
                <strong>{formatMoney(accountingImpact.debit_depreciation_expense)}</strong>
              </div>
              <div>
                <span>Credit accum dep</span>
                <strong>{formatMoney(accountingImpact.credit_accumulated_depreciation)}</strong>
              </div>
            </div>
            {previewLines.length > 0 && (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Line</th>
                      <th>Date</th>
                      <th>Period</th>
                      <th>Depreciation</th>
                      <th>Accum after</th>
                      <th>Book after</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {previewLines.slice(0, 12).map((line) => (
                      <tr key={line.depreciation_schedule_line_id}>
                        <td>{line.line_number}</td>
                        <td>{line.depreciation_date}</td>
                        <td>{line.period_name || line.period_id}</td>
                        <td>{formatMoney(line.depreciation_amount)}</td>
                        <td>{formatMoney(line.accumulated_depreciation_after)}</td>
                        <td>{formatMoney(line.net_book_value_after)}</td>
                        <td>
                          <StatusBadge status={line.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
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

function FixedAssetModal({
  accounts,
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
  const previewAsset = preview?.preview?.asset;
  const accountingImpact = preview?.preview?.accounting_impact ?? {};
  const depreciationReadiness = preview?.preview?.depreciation_readiness ?? {};
  const amounts = fixedAssetBookAmounts(form);
  const postingAccounts = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");
  const isStatusAction = modal?.mode === "status";
  const isCapitalization = modal?.mode === "capitalize";

  return (
    <div className="modal-backdrop" role="presentation">
      <section aria-modal="true" className="workflow-modal" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Fixed Assets / Asset Register</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close modal" type="button">
            <X size={16} />
          </button>
        </div>

        {isStatusAction ? (
          <div className="status-change-summary">
            <span>Requested status change</span>
            <strong>
              {modal.asset.asset_number} from {modal.asset.status} to {modal.targetStatus}
            </strong>
            <p>Status changes append a Fixed Assets workflow audit event and do not create accounting entries.</p>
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
        ) : isCapitalization ? (
          <div className="form-grid">
            <label className="form-field">
              <span>Asset</span>
              <input disabled value={`${modal.asset.asset_number} - ${modal.asset.asset_name}`} />
            </label>
            <label className="form-field">
              <span>Placed in service</span>
              <input
                onChange={(event) => onFormChange("placed_in_service_date", event.target.value)}
                type="date"
                value={form.placed_in_service_date}
              />
            </label>
            <label className="form-field">
              <span>Posting date</span>
              <input onChange={(event) => onFormChange("posting_date", event.target.value)} type="date" value={form.posting_date} />
            </label>
            <label className="form-field">
              <span>Fiscal period</span>
              <select onChange={(event) => onFormChange("period_id", event.target.value)} value={form.period_id}>
                <option value="">Select open period</option>
                {openPeriods.map((period) => (
                  <option key={period.period_id} value={period.period_id}>
                    {period.period_name} ({period.start_date} to {period.end_date})
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            <div className="status-detail">
              <strong>Capitalization sets the asset to Active and Capitalized; journal creation and depreciation schedules remain future workflows.</strong>
            </div>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Asset number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("asset_number", event.target.value)}
                value={form.asset_number}
              />
            </label>
            <label className="form-field">
              <span>Asset name</span>
              <input onChange={(event) => onFormChange("asset_name", event.target.value)} value={form.asset_name} />
            </label>
            <label className="form-field">
              <span>Category</span>
              <input onChange={(event) => onFormChange("asset_category", event.target.value)} value={form.asset_category} />
            </label>
            <label className="form-field">
              <span>Asset type</span>
              <select onChange={(event) => onFormChange("asset_type", event.target.value)} value={form.asset_type}>
                {fixedAssetTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Acquisition date</span>
              <input
                onChange={(event) => onFormChange("acquisition_date", event.target.value)}
                type="date"
                value={form.acquisition_date}
              />
            </label>
            <label className="form-field">
              <span>Acquisition cost</span>
              <input
                onChange={(event) => onFormChange("acquisition_cost", event.target.value)}
                step="0.01"
                type="number"
                value={form.acquisition_cost}
              />
            </label>
            <label className="form-field">
              <span>Salvage value</span>
              <input
                onChange={(event) => onFormChange("salvage_value", event.target.value)}
                step="0.01"
                type="number"
                value={form.salvage_value}
              />
            </label>
            <label className="form-field">
              <span>Depreciable basis</span>
              <input disabled value={formatMoney(amounts.depreciableBasis)} />
            </label>
            <label className="form-field">
              <span>Depreciation method</span>
              <select onChange={(event) => onFormChange("depreciation_method", event.target.value)} value={form.depreciation_method}>
                {fixedAssetDepreciationMethods.map((method) => (
                  <option key={method} value={method}>
                    {method}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Useful life months</span>
              <input
                disabled={form.depreciation_method === "None"}
                onChange={(event) => onFormChange("useful_life_months", event.target.value)}
                type="number"
                value={form.useful_life_months}
              />
            </label>
            <label className="form-field">
              <span>Placed in service</span>
              <input
                onChange={(event) => onFormChange("placed_in_service_date", event.target.value)}
                type="date"
                value={form.placed_in_service_date}
              />
            </label>
            <label className="form-field">
              <span>Depreciation start</span>
              <input
                disabled={form.depreciation_method === "None"}
                onChange={(event) => onFormChange("depreciation_start_date", event.target.value)}
                type="date"
                value={form.depreciation_start_date}
              />
            </label>
            <label className="form-field">
              <span>Capitalization</span>
              <select disabled value={form.capitalization_status}>
                {fixedAssetCapitalizationStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Status</span>
              <select disabled value={form.status}>
                {fixedAssetStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Location</span>
              <input onChange={(event) => onFormChange("location", event.target.value)} value={form.location} />
            </label>
            <label className="form-field">
              <span>Department</span>
              <input onChange={(event) => onFormChange("department", event.target.value)} value={form.department} />
            </label>
            <label className="form-field">
              <span>Custodian</span>
              <input onChange={(event) => onFormChange("custodian", event.target.value)} value={form.custodian} />
            </label>
            <label className="form-field">
              <span>Vendor ID</span>
              <input onChange={(event) => onFormChange("vendor_id", event.target.value)} value={form.vendor_id} />
            </label>
            <label className="form-field">
              <span>AP invoice ID</span>
              <input onChange={(event) => onFormChange("ap_invoice_id", event.target.value)} value={form.ap_invoice_id} />
            </label>
            <label className="form-field">
              <span>PO ID</span>
              <input onChange={(event) => onFormChange("po_id", event.target.value)} value={form.po_id} />
            </label>
            <label className="form-field">
              <span>Serial number</span>
              <input onChange={(event) => onFormChange("serial_number", event.target.value)} value={form.serial_number} />
            </label>
            <label className="form-field">
              <span>Manufacturer</span>
              <input onChange={(event) => onFormChange("manufacturer", event.target.value)} value={form.manufacturer} />
            </label>
            <label className="form-field">
              <span>Model</span>
              <input onChange={(event) => onFormChange("model", event.target.value)} value={form.model} />
            </label>
            <AccountCodeField
              accounts={postingAccounts}
              label="Asset account"
              onChange={(value) => onFormChange("asset_account_code", value)}
              value={form.asset_account_code}
            />
            <AccountCodeField
              accounts={postingAccounts}
              label="Accumulated depreciation account"
              onChange={(value) => onFormChange("accumulated_depreciation_account_code", value)}
              value={form.accumulated_depreciation_account_code}
            />
            <AccountCodeField
              accounts={postingAccounts}
              label="Depreciation expense account"
              onChange={(value) => onFormChange("depreciation_expense_account_code", value)}
              value={form.depreciation_expense_account_code}
            />
            <AccountCodeField
              accounts={postingAccounts}
              label="Gain loss account"
              onChange={(value) => onFormChange("gain_loss_account_code", value)}
              value={form.gain_loss_account_code}
            />
            <label className="form-field span-2">
              <span>Description</span>
              <textarea onChange={(event) => onFormChange("description", event.target.value)} rows={2} value={form.description} />
            </label>
            <label className="form-field span-2">
              <span>Notes</span>
              <textarea onChange={(event) => onFormChange("notes", event.target.value)} rows={2} value={form.notes} />
            </label>
            <label className="form-field span-2">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewAsset && (
          <>
            <div className="preview-summary">
              <div>
                <span>Asset</span>
                <strong>
                  {previewAsset.asset_number} - {previewAsset.asset_name}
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
                <span>Capitalization</span>
                <strong>{preview.preview.capitalization_status_after}</strong>
              </div>
              <div>
                <span>Depreciable basis</span>
                <strong>{formatMoney(previewAsset.depreciable_basis)}</strong>
              </div>
              <div>
                <span>Net book value</span>
                <strong>{formatMoney(previewAsset.net_book_value)}</strong>
              </div>
            </div>
            <div className="preview-summary">
              <div>
                <span>Posting period</span>
                <strong>{accountingImpact.period_id || "Not selected"}</strong>
              </div>
              <div>
                <span>Capitalized cost</span>
                <strong>{formatMoney(accountingImpact.capitalized_cost)}</strong>
              </div>
              <div>
                <span>Asset account</span>
                <strong>{accountingImpact.asset_account_code || "Not supplied"}</strong>
              </div>
              <div>
                <span>Depreciation ready</span>
                <strong>{depreciationReadiness.eligible_after_capitalization ? "Eligible" : "Not ready"}</strong>
              </div>
              <div>
                <span>Schedule</span>
                <strong>Future workflow</strong>
              </div>
            </div>
          </>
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
