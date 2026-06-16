import { lazy } from "react";
import { Activity, AlertTriangle, Archive, Ban, CheckCircle2, Edit3, Eye, Plus, RefreshCw, Save, X } from "lucide-react";

function lazyNamed(loader, exportName) {
  return lazy(() => loader().then((module) => ({ default: module[exportName] })));
}

const AccountingConfigurationDiagnosticsSection = lazyNamed(
  () => import("./AccountingConfigurationDiagnosticsSection.jsx"),
  "AccountingConfigurationDiagnosticsSection",
);

const adminConfigStatuses = ["Draft", "Active", "Inactive", "Retired"];

const erpRoles = [
  "System Admin",
  "ERP Admin",
  "Controller",
  "Accountant",
  "AP Specialist",
  "AR Specialist",
  "Procurement Manager",
  "Inventory Manager",
  "Fixed Asset Manager",
  "Auditor",
];


function todayIso() {
  return new Date().toISOString().slice(0, 10);
}


const adminConfigSelectOptions = {
  currency: ["USD", "CAD", "EUR", "GBP", "JPY"],
  currency_code: ["USD", "CAD", "EUR", "GBP", "JPY"],
  module: ["General Ledger", "Accounts Payable", "Accounts Receivable", "Procurement", "Inventory", "Fixed Assets", "Reporting", "Administration"],
  reason_type: ["Adjustment", "Approval", "Rejection", "Void", "Retirement", "Other"],
  setting_type: ["string", "boolean", "number", "date", "json"],
  tax_type: ["Sales", "Use", "VAT", "GST", "Exempt"],
};


const adminConfigAreas = [
  {
    key: "approval-rules",
    title: "Approval Rules",
    endpoint: "approval-rules",
    idField: "approval_rule_id",
    codeField: "rule_code",
    nameField: "rule_name",
    description: "Threshold-based approval scaffolds by module, workflow, amount, currency, and approver role.",
    fields: [
      ["rule_code", "Rule code"],
      ["rule_name", "Rule name"],
      ["module", "Module"],
      ["workflow", "Workflow"],
      ["threshold_amount", "Threshold amount", "number"],
      ["currency", "Currency"],
      ["approver_role", "Approver role"],
      ["effective_date", "Effective date", "date"],
      ["retired_date", "Retired date", "date"],
    ],
    defaults: { currency: "USD", threshold_amount: "0.00", effective_date: todayIso() },
  },
  {
    key: "payment-terms",
    title: "Payment Terms",
    endpoint: "payment-terms",
    idField: "payment_terms_id",
    codeField: "terms_code",
    nameField: "terms_name",
    description: "Reusable payable and receivable terms for future module integration.",
    fields: [
      ["terms_code", "Terms code"],
      ["terms_name", "Terms name"],
      ["due_days", "Due days", "number"],
      ["discount_days", "Discount days", "number"],
      ["discount_percent", "Discount percent", "number"],
    ],
    defaults: { due_days: "30", discount_days: "0", discount_percent: "0.00" },
  },
  {
    key: "tax-codes",
    title: "Tax Codes",
    endpoint: "tax-codes",
    idField: "tax_code_id",
    codeField: "tax_code",
    nameField: "tax_name",
    description: "Tax code and rate catalog for later AP, AR, Procurement, and reporting controls.",
    fields: [
      ["tax_code", "Tax code"],
      ["tax_name", "Tax name"],
      ["tax_rate", "Tax rate", "number"],
      ["tax_type", "Tax type"],
    ],
    defaults: { tax_rate: "0.00", tax_type: "Sales" },
  },
  {
    key: "numbering-sequences",
    title: "Numbering Sequences",
    endpoint: "numbering-sequences",
    idField: "numbering_sequence_id",
    codeField: "sequence_code",
    nameField: "document_type",
    description: "Document numbering scaffold with prefix, next number, and padding preview.",
    fields: [
      ["sequence_code", "Sequence code"],
      ["module", "Module"],
      ["document_type", "Document type"],
      ["prefix", "Prefix"],
      ["next_number", "Next number", "number"],
      ["padding", "Padding", "number"],
    ],
    defaults: { next_number: "1", padding: "5" },
  },
  {
    key: "reason-codes",
    title: "Reason Codes",
    endpoint: "reason-codes",
    idField: "reason_code_id",
    codeField: "reason_code",
    nameField: "reason_name",
    description: "Action reason catalog by module and workflow for future controlled transitions.",
    fields: [
      ["reason_code", "Reason code"],
      ["reason_name", "Reason name"],
      ["module", "Module"],
      ["workflow", "Workflow"],
      ["reason_type", "Reason type"],
    ],
    defaults: { reason_type: "Adjustment" },
  },
  {
    key: "posting-rules",
    title: "Posting Rules",
    endpoint: "posting-rules",
    idField: "posting_rule_id",
    codeField: "rule_code",
    nameField: "workflow",
    description: "Debit and credit account defaults validated against Active posting GL accounts.",
    fields: [
      ["rule_code", "Rule code"],
      ["module", "Module"],
      ["workflow", "Workflow"],
      ["debit_account_code", "Debit account"],
      ["credit_account_code", "Credit account"],
    ],
    defaults: {},
  },
  {
    key: "currencies",
    title: "Currencies",
    endpoint: "currencies",
    idField: "currency_id",
    codeField: "currency_code",
    nameField: "currency_name",
    description: "Currency catalog with uppercase ISO-style codes and decimal precision.",
    fields: [
      ["currency_code", "Currency code"],
      ["currency_name", "Currency name"],
      ["decimal_places", "Decimal places", "number"],
    ],
    defaults: { currency_code: "USD", decimal_places: "2" },
  },
  {
    key: "module-settings",
    title: "Module Settings",
    endpoint: "module-settings",
    idField: "setting_id",
    codeField: "setting_key",
    nameField: "module",
    description: "Typed module-level key/value settings stored in JSON for later workflow consumption.",
    fields: [
      ["module", "Module"],
      ["setting_key", "Setting key"],
      ["setting_value", "Setting value"],
      ["setting_type", "Setting type"],
    ],
    defaults: { setting_type: "string" },
  },
];


const erpRoleMatrix = [
  ["System Admin", "All ERP permissions across administration, workflows, reports, close, and audit log."],
  ["ERP Admin", "Administration configuration, Cash Management configuration, module/report read, preview, and audit log read."],
  ["Controller", "General Ledger approvals/posting/voids, Cash Management post/void, financial close, reports, and audit log read."],
  ["Accountant", "General Ledger and Cash Management workflow commits, previews, module reads, and reports without admin rights."],
  ["AP Specialist", "Accounts Payable vendor, invoice, payment run, Cash Management read, AP report, and AP action scope."],
  ["AR Specialist", "Accounts Receivable customer, invoice, cash receipt, Cash Management read, AR report, and AR action scope."],
  ["Procurement Manager", "Requisition, purchase order, receiving, procurement preview, and commit scope."],
  ["Inventory Manager", "Inventory items, warehouses, transactions, cycle counts, and inventory posting scope."],
  ["Fixed Asset Manager", "Fixed asset register, depreciation, transfer, disposal, and posting scope."],
  ["Auditor", "Read-only module, report, and audit log access. Mutating commits are disabled."],
];


function defaultAnalyticsEventFilters() {
  return {
    module: "",
    domain: "",
    workflow: "",
    action: "",
    record_type: "",
    record_id: "",
    actor: "",
    role: "",
    start_date: "",
    end_date: "",
    status_before: "",
    status_after: "",
    source_workflow: "",
    source_operation_id: "",
  };
}


function defaultAnalyticsLineageForm() {
  return {
    record_type: "chart_of_account",
    record_id: "",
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


function StatusNotice({ message, title, tone }) {
  const Icon = tone === "red" ? AlertTriangle : Activity;
  return (
    <section className={`status-notice ${tone}`} role={tone === "red" ? "alert" : "status"}>
      <Icon size={18} />
      <div>
        <strong>{title}</strong>
        <span>{message}</span>
      </div>
    </section>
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


function adminConfigArea(areaKey) {
  return adminConfigAreas.find((area) => area.key === areaKey) ?? adminConfigAreas[0];
}


export function AdministrationPage({
  analytics,
  canManage,
  busy,
  errors,
  form,
  loading,
  modal,
  onClose,
  onCommit,
  onCreate,
  onEdit,
  onFormChange,
  onPreview,
  onRefresh,
  onNavigate,
  onStatusChange,
  preview,
  records,
  role,
}) {
  const allRecords = adminConfigAreas.flatMap((area) => records[area.key] ?? []);
  const activeRecords = allRecords.filter((record) => record.status === "Active").length;
  const draftRecords = allRecords.filter((record) => record.status === "Draft").length;
  const retiredRecords = allRecords.filter((record) => record.status === "Retired").length;

  return (
    <>
      <section className="status-strip compact" aria-label="ERP Administration configuration status">
        <Metric label="Config areas" value={formatNumber(adminConfigAreas.length)} tone="teal" />
        <Metric label="Records" value={formatNumber(allRecords.length)} tone="green" />
        <Metric label="Active" value={formatNumber(activeRecords)} tone="green" />
        <Metric label="Draft" value={formatNumber(draftRecords)} tone="amber" />
        <Metric label="Retired" value={formatNumber(retiredRecords)} tone="red" />
      </section>

      <section className="content-grid">
        <Panel title="ERP Administration Configuration" meta={loading ? "loading" : "ERP-10 active"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Administration now owns the shared configuration foundation for approval rules, payment terms, tax codes, numbering sequences, reason codes, posting rules, currencies, and module settings.
            </p>
            <button className="control-button compact" disabled={loading} onClick={onRefresh} type="button">
              <RefreshCw size={16} />
              <span>Refresh</span>
            </button>
          </div>
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Configuration changes return non-mutating previews before commit."],
              ["Commit", canManage ? "Active" : "Restricted", "Commits require X-Confirm-Generation: true, an allowed admin role, and append audit events."],
              ["Persistence", "Active", "CSV catalogs and module_settings.json are stored under data/erp."],
              ["RBAC", "Active", "X-ERP-User and X-ERP-Role headers drive local role checks while missing headers default to System Admin."],
            ]}
          />
          {!canManage && (
            <StatusNotice
              tone="amber"
              title="Administration commits restricted"
              message={`${role} can review configuration and the RBAC matrix, but configuration commits require System Admin or ERP Admin.`}
            />
          )}
          {errors.length > 0 && !modal && <ValidationErrors errors={errors} />}
        </Panel>

        <RolePermissionMatrix activeRole={role} />

        <AnalyticsReadinessSection analytics={analytics} role={role} />

        <AccountingConfigurationDiagnosticsSection
          onOpenFinancialClose={() => onNavigate?.("Financial Reporting")}
          onOpenPostingRules={() => onCreate("posting-rules")}
          onOpenSubledgerPosting={() => onNavigate?.("Subledger Posting")}
        />

        {adminConfigAreas.map((area) => (
          <AdminConfigSection
            area={area}
            busy={busy}
            canManage={canManage}
            key={area.key}
            loading={loading}
            onCreate={onCreate}
            onEdit={onEdit}
            onRefresh={onRefresh}
            onStatusChange={onStatusChange}
            records={records[area.key] ?? []}
          />
        ))}
      </section>

      {modal && (
        <AdminConfigModal
          busy={busy}
          errors={errors}
          form={form}
          modal={modal}
          onClose={onClose}
          onCommit={onCommit}
          onFormChange={onFormChange}
          onPreview={onPreview}
          preview={preview}
          canManage={canManage}
          role={role}
        />
      )}
    </>
  );
}

function AdminConfigSection({ area, busy, canManage, loading, onCreate, onEdit, onRefresh, onStatusChange, records }) {
  return (
    <Panel title={area.title} meta={loading ? "loading" : `${formatNumber(records.length)} records`} wide>
      <div className="module-intro module-intro-actions">
        <p>{area.description}</p>
        <div className="control-grid compact">
          <button
            aria-label={`Create Config - ${area.title}`}
            className="control-button compact primary"
            data-workflow-probe="admin-create-config"
            disabled={busy || !canManage}
            onClick={() => onCreate(area.key)}
            title={canManage ? `Create Config - ${area.title}` : "Configuration commits require System Admin or ERP Admin"}
            type="button"
          >
            <Plus size={16} />
            <span>Create Config</span>
          </button>
          <button className="control-button compact" disabled={loading} onClick={onRefresh} type="button">
            <RefreshCw size={16} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {records.length ? (
        <AdminConfigTable
          area={area}
          busy={busy}
          canManage={canManage}
          onEdit={onEdit}
          onStatusChange={onStatusChange}
          records={records}
        />
      ) : (
        <div className="empty-state tall">
          No {area.title.toLowerCase()} records exist yet. Add the first configuration record here; consuming transactional workflows will be connected in later sprints.
        </div>
      )}
    </Panel>
  );
}

function AdminConfigTable({ area, busy, canManage, onEdit, onStatusChange, records }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Code</th>
            <th>Name</th>
            <th>Scope</th>
            <th>Values</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {records.map((record) => (
            <tr key={record[area.idField]}>
              <td>{record[area.codeField]}</td>
              <td>{record[area.nameField] || "Baseline"}</td>
              <td>{adminConfigScope(record)}</td>
              <td>{adminConfigValueSummary(area, record)}</td>
              <td>
                <StatusBadge status={record.status} />
              </td>
              <td>{record.updated_at || record.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || !canManage}
                    onClick={() => onEdit(area.key, record)}
                    title={`Edit ${area.title}`}
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {adminConfigStatusActions(record.status).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy || !canManage}
                      key={status}
                      onClick={() => onStatusChange(area.key, record, status)}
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

function AdminConfigModal({ busy, canManage, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview, role }) {
  const area = adminConfigArea(modal.areaKey);
  const canCommit = Boolean(preview?.validation?.valid) && canManage;
  const previewRecord = preview?.preview?.record;
  const isStatusMode = modal.mode === "status";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>ERP Administration</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {isStatusMode ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {adminConfigRecordLabel(area, modal.record)} from {modal.record.status} to {modal.targetStatus}
            </strong>
            <p>Status changes are previewed first and persist only after confirmed commit.</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {modal.targetStatus === "Retired" && area.fields.some(([field]) => field === "retired_date") && (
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
            {area.fields.map(([field, label, type]) => (
              <AdminConfigField
                disabled={modal.mode === "edit" && adminConfigLockedOnEdit(area, field)}
                field={field}
                key={field}
                label={label}
                onChange={onFormChange}
                type={type}
                value={form[field] ?? ""}
              />
            ))}
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select onChange={(event) => onFormChange("status", event.target.value)} value={form.status}>
                  {adminConfigStatuses.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />
        {!canManage && (
          <StatusNotice
            tone="amber"
            title="Commit unavailable for selected role"
            message={`${role} can inspect this workflow, but configuration commits require System Admin or ERP Admin.`}
          />
        )}

        {previewRecord && (
          <div className="preview-summary">
            <div>
              <span>Record</span>
              <strong>{adminConfigRecordLabel(area, previewRecord)}</strong>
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
              <span>Persistence</span>
              <strong>{area.key === "module-settings" ? "JSON" : "CSV"}</strong>
            </div>
            <div>
              <span>Audit</span>
              <strong>{preview.impact_summary.audit_event === "will_append_on_commit" ? "Ready" : "Blocked"}</strong>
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

function AdminConfigField({ disabled, field, label, onChange, type, value }) {
  const options = adminConfigFieldOptions(field, value);
  if (options.length) {
    return (
      <label className="form-field">
        <span>{label}</span>
        <select disabled={disabled} onChange={(event) => onChange(field, event.target.value)} value={value}>
          <option value="">Select...</option>
          {options.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>
      </label>
    );
  }
  return (
    <label className="form-field">
      <span>{label}</span>
      <input
        disabled={disabled}
        onChange={(event) => onChange(field, event.target.value)}
        step={type === "number" ? adminConfigNumberStep(field) : undefined}
        type={type ?? "text"}
        value={value}
      />
    </label>
  );
}

function adminConfigFieldOptions(field, value) {
  const options = adminConfigSelectOptions[field] ?? [];
  if (!value || options.includes(value)) return options;
  return [value, ...options];
}

function adminConfigLockedOnEdit(area, field) {
  if (field === area.codeField) return true;
  return area.key === "module-settings" && field === "module";
}

function adminConfigNumberStep(field) {
  return ["due_days", "discount_days", "next_number", "padding", "decimal_places"].includes(field) ? "1" : "0.01";
}

function adminConfigRecordLabel(area, record) {
  const code = record?.[area.codeField] || record?.[area.idField] || "New record";
  const name = record?.[area.nameField] ?? "";
  return name && name !== code ? `${code} - ${name}` : code;
}

function adminConfigScope(record) {
  const scope = [record.module, record.workflow || record.document_type].filter(Boolean).join(" / ");
  return scope || record.tax_type || "Global";
}

function adminConfigValueSummary(area, record) {
  const skipped = new Set([area.codeField, area.nameField, "status", "retired_date"]);
  const values = area.fields
    .filter(([field]) => !skipped.has(field) && record[field])
    .slice(0, 3)
    .map(([field, label]) => `${label}: ${adminConfigDisplayValue(field, record[field])}`);
  return values.length ? values.join(" | ") : "Baseline";
}

function adminConfigDisplayValue(field, value) {
  if (["threshold_amount"].includes(field)) return formatMoney(value);
  if (["tax_rate", "discount_percent"].includes(field)) return `${value}%`;
  return String(value);
}

function adminConfigStatusActions(status) {
  if (status === "Retired") return [];
  if (status === "Draft") {
    return [
      { status: "Active", label: "Activate configuration", icon: CheckCircle2 },
      { status: "Inactive", label: "Deactivate configuration", icon: Ban },
      { status: "Retired", label: "Retire configuration", icon: Archive },
    ];
  }
  if (status === "Active") {
    return [
      { status: "Inactive", label: "Deactivate configuration", icon: Ban },
      { status: "Retired", label: "Retire configuration", icon: Archive },
    ];
  }
  if (status === "Inactive") {
    return [
      { status: "Active", label: "Activate configuration", icon: CheckCircle2 },
      { status: "Retired", label: "Retire configuration", icon: Archive },
    ];
  }
  return [];
}


function RolePermissionMatrix({ activeRole }) {
  return (
    <Panel title="Role Permission Matrix" meta="read-only RBAC baseline" wide>
      <div className="module-intro">
        <p>
          Local ERP requests send X-ERP-User and X-ERP-Role headers from the topbar.
        </p>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Role</th>
              <th>Permission scope</th>
              <th>Mode</th>
            </tr>
          </thead>
          <tbody>
            {erpRoleMatrix.map(([role, scope]) => (
              <tr className={role === activeRole ? "selected-row" : ""} key={role}>
                <td>{role}</td>
                <td>{scope}</td>
                <td>
                  <StatusBadge status={role === "Auditor" ? "Read Only" : role === "System Admin" ? "Full Access" : "Scoped"} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}


function AnalyticsReadinessSection({ analytics, role }) {
  const taxonomy = analytics?.taxonomy ?? { subject_areas: [], entries: [] };
  const summary = analytics?.summary ?? {};
  const events = analytics?.events ?? [];
  const dataQuality = analytics?.dataQuality ?? {};
  const moduleCoverage = analytics?.moduleCoverage?.modules ?? [];
  const lineage = analytics?.lineage;
  const filters = analytics?.filters ?? defaultAnalyticsEventFilters();
  const lineageForm = analytics?.lineageForm ?? defaultAnalyticsLineageForm();
  const issues = dataQuality.issues ?? [];
  const readyModules = moduleCoverage.filter((row) => row.readiness_status === "Ready").length;
  const subjectAreas = taxonomy.subject_areas ?? [];
  const taxonomyEntries = taxonomy.entries ?? [];
  const domainOptions = [
    "",
    "General Ledger",
    "Accounts Payable",
    "Accounts Receivable",
    "Procurement",
    "Inventory",
    "Fixed Assets",
    "Financial Close",
    "Administration",
    "Reporting",
  ];
  const actionOptions = ["", "CREATE", "UPDATE", "STATUS_CHANGE", "POST", "APPROVE", "REJECT", "VOID", "workflow_commit"];
  const recordTypeOptions = [
    "chart_of_account",
    "fiscal_period",
    "journal_entry",
    "journal_entry_line",
    "vendor",
    "ap_invoice",
    "purchase_order",
    "inventory_transaction",
    "customer",
    "ar_invoice",
    "fixed_asset",
    "financial_close_run",
    "module_setting",
  ];

  return (
    <Panel title="Analytics Readiness" meta={analytics?.loading ? "loading" : "read-only foundation"} wide>
      <div className="module-intro module-intro-actions">
        <p>
          ERP analytics reads committed ERP files and workflow metadata for coverage, lineage, and data quality.
        </p>
        <div className="control-grid compact">
          <button className="control-button compact" disabled={analytics?.loading} onClick={analytics?.onRefresh} type="button">
            <RefreshCw size={16} />
            <span>Refresh</span>
          </button>
          <button className="control-button compact" disabled={analytics?.loading} onClick={analytics?.onReset} type="button">
            <X size={16} />
            <span>Reset</span>
          </button>
        </div>
      </div>

      <ReadinessCards
        cards={[
          ["Taxonomy", `${formatNumber(subjectAreas.length)} areas`, "ERP domains are mapped for analytics."],
          ["Events", formatNumber(summary.total_event_count ?? events.length), "Audit events are normalized without append."],
          ["Quality", issues.length ? `${formatNumber(issues.length)} issues` : "Clean", "Committed records are checked for lineage and keys."],
          ["RBAC", role === "Auditor" ? "Auditor" : "Scoped", "Read-only analytics uses report.read access."],
        ]}
      />

      {analytics?.error && <StatusNotice tone="red" title="Analytics Readiness unavailable" message={analytics.error} />}

      <section className="status-strip compact" aria-label="ERP Analytics Readiness metrics">
        <Metric label="Taxonomy entries" value={formatNumber(taxonomyEntries.length)} tone="teal" />
        <Metric label="Events" value={formatNumber(summary.total_event_count ?? events.length)} tone="green" />
        <Metric label="Confirmed" value={formatNumber(summary.confirmed_commit_count)} tone="green" />
        <Metric label="DQ errors" value={formatNumber(dataQuality.failed_check_count)} tone={dataQuality.failed_check_count ? "red" : "green"} />
        <Metric label="Ready modules" value={`${formatNumber(readyModules)} / ${formatNumber(moduleCoverage.length)}`} tone="violet" />
      </section>

      <div className="report-filter-grid audit-filter-grid">
        <label className="form-field">
          <span>Domain</span>
          <select disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("domain", event.target.value)} value={filters.domain}>
            {domainOptions.map((option) => (
              <option key={option || "all"} value={option}>
                {option || "All domains"}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Workflow</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("workflow", event.target.value)} value={filters.workflow} />
        </label>
        <label className="form-field">
          <span>Action</span>
          <select disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("action", event.target.value)} value={filters.action}>
            {actionOptions.map((option) => (
              <option key={option || "all"} value={option}>
                {option || "All actions"}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Record type</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("record_type", event.target.value)} value={filters.record_type} />
        </label>
        <label className="form-field">
          <span>Record id</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("record_id", event.target.value)} value={filters.record_id} />
        </label>
        <label className="form-field">
          <span>Actor</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("actor", event.target.value)} value={filters.actor} />
        </label>
        <label className="form-field">
          <span>Role</span>
          <select disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("role", event.target.value)} value={filters.role}>
            {["", ...erpRoles].map((option) => (
              <option key={option || "all"} value={option}>
                {option || "All roles"}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Source operation</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("source_operation_id", event.target.value)} value={filters.source_operation_id} />
        </label>
      </div>

      <AnalyticsModuleCoverageTable rows={moduleCoverage} />
      <AnalyticsDataQualityTable issues={issues} />
      <AnalyticsEventsTable events={events} />

      <div className="report-filter-grid">
        <label className="form-field">
          <span>Lineage type</span>
          <select disabled={analytics?.loading} onChange={(event) => analytics?.onLineageFormChange("record_type", event.target.value)} value={lineageForm.record_type}>
            {recordTypeOptions.map((option) => (
              <option key={option} value={option}>
                {option.replaceAll("_", " ")}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Lineage id</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onLineageFormChange("record_id", event.target.value)} value={lineageForm.record_id} />
        </label>
        <button className="control-button compact" disabled={analytics?.loading} onClick={analytics?.onLineageLookup} type="button">
          <Eye size={16} />
          <span>Lineage</span>
        </button>
      </div>
      <AnalyticsLineageSummary lineage={lineage} />
    </Panel>
  );
}

function AnalyticsModuleCoverageTable({ rows }) {
  if (!rows.length) {
    return <div className="empty-state tall">No module coverage rows are available.</div>;
  }
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Subject area</th>
            <th>Status</th>
            <th>Score</th>
            <th>Events</th>
            <th>Records</th>
            <th>Missing source</th>
            <th>Issues</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.module}>
              <td>{row.module}</td>
              <td>
                <StatusBadge status={row.readiness_status} />
              </td>
              <td>{formatNumber(row.readiness_score)}</td>
              <td>{formatNumber(row.event_count)}</td>
              <td>{formatNumber(row.records_scanned)}</td>
              <td>{formatNumber(row.records_missing_source_operation_id)}</td>
              <td>
                {formatNumber(row.data_quality_error_count)} errors / {formatNumber(row.data_quality_warning_count)} warnings
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function AnalyticsDataQualityTable({ issues }) {
  if (!issues.length) {
    return <div className="empty-state tall">No analytics data quality issues were found.</div>;
  }
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Severity</th>
            <th>Check</th>
            <th>Record</th>
            <th>Field</th>
            <th>Issue</th>
            <th>Remediation</th>
          </tr>
        </thead>
        <tbody>
          {issues.slice(0, 12).map((issue, index) => (
            <tr key={`${issue.record_type}-${issue.record_id}-${issue.check_code}-${index}`}>
              <td>
                <StatusBadge status={issue.severity} />
              </td>
              <td>{String(issue.check_code || "").replaceAll("_", " ")}</td>
              <td>{[issue.record_type, issue.record_id].filter(Boolean).join(" / ") || issue.file_name}</td>
              <td>{issue.field_name || "Record"}</td>
              <td>{issue.issue_summary}</td>
              <td>{issue.recommended_remediation || "Review source workflow metadata."}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {issues.length > 12 && <div className="empty-state">Showing 12 of {formatNumber(issues.length)} data quality issues.</div>}
    </div>
  );
}

function AnalyticsEventsTable({ events }) {
  if (!events.length) {
    return <div className="empty-state tall">No workflow events match the current analytics filters.</div>;
  }
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Timestamp</th>
            <th>Area</th>
            <th>Workflow</th>
            <th>Action</th>
            <th>Record</th>
            <th>Actor</th>
            <th>Role</th>
            <th>Authorization</th>
          </tr>
        </thead>
        <tbody>
          {events.slice(0, 12).map((event) => (
            <tr key={event.operation_id || `${event.record_type}-${event.record_id}-${event.timestamp}`}>
              <td>{event.timestamp || "Not recorded"}</td>
              <td>{event.analytics_subject_area || event.domain || "Unassigned"}</td>
              <td>{event.workflow || "Not recorded"}</td>
              <td>{event.action || "Not recorded"}</td>
              <td>{[event.record_type, event.record_id].filter(Boolean).join(" / ") || "Not recorded"}</td>
              <td>{event.actor || "Not recorded"}</td>
              <td>{event.role || "not_recorded"}</td>
              <td>
                <StatusBadge status={event.authorization_result || "not_recorded"} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {events.length > 12 && <div className="empty-state">Showing 12 of {formatNumber(events.length)} workflow events.</div>}
    </div>
  );
}

function AnalyticsLineageSummary({ lineage }) {
  if (!lineage) {
    return <div className="empty-state tall">No lineage record is selected.</div>;
  }
  if (lineage.status === "not_found") {
    return (
      <StatusNotice
        tone="amber"
        title="Lineage not found"
        message={(lineage.lineage_warnings ?? []).join(" ") || "No matching committed record was found."}
      />
    );
  }
  const warnings = lineage.lineage_warnings ?? [];
  const creatingEvent = lineage.creating_event ?? {};
  return (
    <div className="preview-summary">
      <div>
        <span>Record</span>
        <strong>{[lineage.record_type, lineage.record_id].filter(Boolean).join(" / ")}</strong>
      </div>
      <div>
        <span>Source workflow</span>
        <strong>{lineage.source_workflow || "Missing"}</strong>
      </div>
      <div>
        <span>Source operation</span>
        <strong>{lineage.source_operation_id || "Missing"}</strong>
      </div>
      <div>
        <span>Creating event</span>
        <strong>{creatingEvent.operation_id || "Not matched"}</strong>
      </div>
      <div>
        <span>Lifecycle</span>
        <strong>{(lineage.lifecycle_statuses ?? []).join(", ") || "Not recorded"}</strong>
      </div>
      <div>
        <span>Related events</span>
        <strong>{formatNumber((lineage.related_events ?? []).length)}</strong>
      </div>
      <div>
        <span>Parents</span>
        <strong>{formatNumber((lineage.parent_records ?? []).length)}</strong>
      </div>
      <div>
        <span>Children</span>
        <strong>{formatNumber((lineage.child_records ?? []).length)}</strong>
      </div>
      {warnings.length > 0 && (
        <div>
          <span>Warnings</span>
          <strong>{warnings.join(" ")}</strong>
        </div>
      )}
    </div>
  );
}
