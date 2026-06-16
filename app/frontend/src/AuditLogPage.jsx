import { Activity, AlertTriangle, CheckCircle2, RefreshCw, X } from "lucide-react";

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


export function AuditLogPage({ error, events, filters, loading, onFilterChange, onRefresh, onReset, role }) {
  const confirmedCount = events.filter((event) => Boolean(event.confirm_generation)).length;
  return (
    <>
      <section className="status-strip compact" aria-label="ERP Audit Log status">
        <Metric label="Events" value={formatNumber(events.length)} tone="teal" />
        <Metric label="Confirmed" value={formatNumber(confirmedCount)} tone="green" />
        <Metric label="Role" value={role} tone={role === "Auditor" ? "amber" : "violet"} />
      </section>

      <section className="content-grid">
        <Panel title="ERP Audit Log" meta="metadata/workflow_operations.json" wide>
          <div className="module-intro module-intro-actions">
            <p>
              Workflow commits append standardized operation events. This view reads the ledger without mutating it and handles older records that do not yet contain RBAC metadata.
            </p>
            <div className="control-grid compact">
              <button className="control-button compact" disabled={loading} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact" disabled={loading} onClick={onReset} type="button">
                <X size={16} />
                <span>Reset</span>
              </button>
            </div>
          </div>
          {error && <StatusNotice tone="red" title="Audit Log unavailable" message={error} />}
          <AuditLogFilters filters={filters} loading={loading} onFilterChange={onFilterChange} />
          {events.length ? <AuditLogTable events={events} /> : <div className="empty-state tall">No audit events match the current filters.</div>}
        </Panel>
      </section>
    </>
  );
}

function AuditLogFilters({ filters, loading, onFilterChange }) {
  const domainOptions = [
    "",
    "Administration",
    "General Ledger",
    "Accounts Payable",
    "Accounts Receivable",
    "Procurement",
    "Inventory",
    "Fixed Assets",
  ];
  return (
    <div className="report-filter-grid audit-filter-grid">
      <label className="form-field">
        <span>Module</span>
        <input disabled={loading} onChange={(event) => onFilterChange("module", event.target.value)} value={filters.module} />
      </label>
      <label className="form-field">
        <span>Domain</span>
        <select disabled={loading} onChange={(event) => onFilterChange("domain", event.target.value)} value={filters.domain}>
          {domainOptions.map((option) => (
            <option key={option || "all"} value={option}>
              {option || "All domains"}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Workflow</span>
        <input disabled={loading} onChange={(event) => onFilterChange("workflow", event.target.value)} value={filters.workflow} />
      </label>
      <label className="form-field">
        <span>Action</span>
        <input disabled={loading} onChange={(event) => onFilterChange("action", event.target.value)} value={filters.action} />
      </label>
      <label className="form-field">
        <span>Actor</span>
        <input disabled={loading} onChange={(event) => onFilterChange("actor", event.target.value)} value={filters.actor} />
      </label>
      <label className="form-field">
        <span>Record type</span>
        <input disabled={loading} onChange={(event) => onFilterChange("record_type", event.target.value)} value={filters.record_type} />
      </label>
      <label className="form-field">
        <span>Record ID</span>
        <input disabled={loading} onChange={(event) => onFilterChange("record_id", event.target.value)} value={filters.record_id} />
      </label>
      <label className="form-field">
        <span>Start date</span>
        <input disabled={loading} onChange={(event) => onFilterChange("start_date", event.target.value)} type="date" value={filters.start_date} />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input disabled={loading} onChange={(event) => onFilterChange("end_date", event.target.value)} type="date" value={filters.end_date} />
      </label>
      <label className="form-field">
        <span>Confirmed</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("confirm_generation", event.target.value)}
          value={filters.confirm_generation}
        >
          <option value="">Any</option>
          <option value="true">Confirmed</option>
          <option value="false">Unconfirmed</option>
        </select>
      </label>
      <label className="form-field">
        <span>Status before</span>
        <input disabled={loading} onChange={(event) => onFilterChange("status_before", event.target.value)} value={filters.status_before} />
      </label>
      <label className="form-field">
        <span>Status after</span>
        <input disabled={loading} onChange={(event) => onFilterChange("status_after", event.target.value)} value={filters.status_after} />
      </label>
    </div>
  );
}

function AuditLogTable({ events }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Operation</th>
            <th>Workflow</th>
            <th>Action</th>
            <th>Actor</th>
            <th>Timestamp</th>
            <th>Record</th>
            <th>Status</th>
            <th>Confirm</th>
            <th>Authorization</th>
          </tr>
        </thead>
        <tbody>
          {events.map((event) => (
            <tr key={event.operation_id}>
              <td>{event.operation_id}</td>
              <td>{[event.module, event.domain, event.workflow].filter(Boolean).join(" / ")}</td>
              <td>{event.action || "Not recorded"}</td>
              <td>{event.actor || "Not recorded"}</td>
              <td>{formatTimestamp(event.timestamp)}</td>
              <td>{[event.record_type, event.record_id].filter(Boolean).join(" / ") || "Not recorded"}</td>
              <td>{[event.status_before, event.status_after].filter(Boolean).join(" to ") || "Not recorded"}</td>
              <td>
                <StatusBadge status={event.confirm_generation ? "Confirmed" : "Unconfirmed"} />
              </td>
              <td>{auditAuthorizationLabel(event)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function formatTimestamp(value) {
  if (!value) return "Not recorded";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function auditAuthorizationLabel(event) {
  const role = event.role && event.role !== "not_recorded" ? event.role : "Role not recorded";
  const result = event.authorization_result && event.authorization_result !== "not_recorded" ? event.authorization_result : "legacy event";
  const permission = event.permission_checked && event.permission_checked !== "not_recorded" ? event.permission_checked : "";
  return [role, result, permission].filter(Boolean).join(" / ");
}
