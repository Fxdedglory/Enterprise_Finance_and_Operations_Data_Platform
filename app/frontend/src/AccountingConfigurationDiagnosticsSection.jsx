import { ClipboardCheck, Eye, Link, Play, RefreshCw, Save } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

function detectAppBasePath() {
  if (typeof window === "undefined") return "";
  return window.location.pathname === "/ERP" || window.location.pathname.startsWith("/ERP/") ? "/ERP" : "";
}

const configuredApiBase = import.meta.env.VITE_API_BASE_URL;
const API_BASE = configuredApiBase ? configuredApiBase.replace(/\/$/, "") : detectAppBasePath();
const modules = ["", "Accounts Payable", "Accounts Receivable", "Cash Management", "Inventory", "Fixed Assets", "General Ledger"];
const severities = ["", "Hard Blocker", "Warning", "Pass"];
const statuses = ["", "Needs Configuration", "Invalid Configuration", "Ready", "Not Applicable"];

function apiUrl(path) {
  const cleanPath = `/${String(path || "").replace(/^\/+/, "")}`;
  if (/^https?:\/\//i.test(API_BASE)) return `${API_BASE}${cleanPath}`;
  const normalizedBase = (API_BASE || detectAppBasePath()).replace(/\/+$/, "");
  return normalizedBase ? `${normalizedBase}${cleanPath}` : cleanPath;
}

function readLocalStorage(key, fallback) {
  if (typeof window === "undefined") return fallback;
  return window.localStorage.getItem(key) || fallback;
}

function erpAuthHeaders() {
  return {
    "X-ERP-User": readLocalStorage("erpUser", "system.local"),
    "X-ERP-Role": readLocalStorage("erpRole", "System Admin"),
  };
}

async function fetchJson(path, options = {}) {
  const response = await fetch(apiUrl(path), {
    ...options,
    headers: {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...erpAuthHeaders(),
      ...(options.headers ?? {}),
    },
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(payload?.detail?.message || payload?.detail || `HTTP ${response.status}`);
    error.payload = payload;
    throw error;
  }
  return payload;
}

function queryString(values) {
  const params = new URLSearchParams();
  Object.entries(values).forEach(([key, value]) => {
    if (value) params.set(key, String(value));
  });
  return params.toString();
}

function validationErrorsFromPayload(payload) {
  const validation = payload?.validation ?? payload?.detail?.validation;
  if (Array.isArray(validation?.errors)) return validation.errors;
  const detail = payload?.detail;
  if (Array.isArray(detail)) return detail.map((item) => ({ field: item.loc?.join(".") || "request", message: item.msg, code: item.type }));
  if (typeof detail === "object" && detail?.message) return [{ field: "workflow", message: detail.message, code: detail.status || "error" }];
  if (typeof detail === "string") return [{ field: "workflow", message: detail, code: "error" }];
  return [];
}

function formatNumber(value) {
  return Number(value ?? 0).toLocaleString();
}

function todayRunNumber() {
  return `ACD-${new Date().toISOString().slice(0, 10).replaceAll("-", "")}`;
}

export function AccountingConfigurationDiagnosticsSection({ onOpenPostingRules, onOpenSubledgerPosting }) {
  const [filters, setFilters] = useState({ module: "", workflow: "", source_document_type: "", severity: "", status: "" });
  const [resolver, setResolver] = useState({ module: "Accounts Payable", workflow: "AP Invoice", source_document_type: "AP Invoice", accounting_event: "AP Invoice Liability" });
  const [diagnostics, setDiagnostics] = useState([]);
  const [summary, setSummary] = useState({});
  const [persistedCount, setPersistedCount] = useState(0);
  const [coverage, setCoverage] = useState([]);
  const [resolverResult, setResolverResult] = useState(null);
  const [preview, setPreview] = useState(null);
  const [message, setMessage] = useState("");
  const [errors, setErrors] = useState([]);
  const [loading, setLoading] = useState(false);

  const loadDiagnostics = useCallback(async () => {
    setLoading(true);
    setErrors([]);
    try {
      const query = queryString(filters);
      const [diagnosticPayload, coveragePayload] = await Promise.all([
        fetchJson(`/api/erp/admin/accounting-configuration/diagnostics${query ? `?${query}` : ""}`),
        fetchJson("/api/erp/admin/accounting-configuration/coverage"),
      ]);
      setDiagnostics(diagnosticPayload.diagnostics ?? []);
      setSummary(diagnosticPayload.summary ?? {});
      setPersistedCount(diagnosticPayload.persisted_count ?? 0);
      setCoverage(coveragePayload.coverage ?? []);
      setMessage("Accounting configuration diagnostics refreshed");
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadDiagnostics();
  }, [loadDiagnostics]);

  const blockerCount = Number(summary.hard_blocker_count ?? 0);
  const warningCount = Number(summary.warning_count ?? 0);
  const passCount = Number(summary.pass_count ?? 0);
  const visibleFindings = useMemo(() => diagnostics.slice(0, 24), [diagnostics]);

  function updateFilter(field, value) {
    setFilters((current) => ({ ...current, [field]: value }));
    setPreview(null);
  }

  function updateResolver(field, value) {
    setResolver((current) => ({ ...current, [field]: value }));
  }

  async function resolvePostingRule() {
    setLoading(true);
    setErrors([]);
    try {
      const query = queryString(resolver);
      const payload = await fetchJson(`/api/erp/admin/accounting-configuration/posting-rule-resolver?${query}`);
      setResolverResult(payload);
      setMessage(payload.matched ? "Posting rule mapping resolved" : "No active posting rule matched");
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function previewDiagnostics() {
    setLoading(true);
    setErrors([]);
    try {
      const payload = await fetchJson("/api/erp/admin/accounting-configuration/diagnostics/preview", {
        method: "POST",
        body: JSON.stringify({
          diagnostic_run_number: todayRunNumber(),
          module: filters.module,
          workflow: filters.workflow,
          source_document_type: filters.source_document_type,
          actor: readLocalStorage("erpUser", "erp.admin@example.com"),
        }),
      });
      setPreview(payload);
      setErrors(validationErrorsFromPayload(payload));
      setMessage(payload.validation?.valid ? "Diagnostics preview ready" : "Diagnostics validation needs attention");
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function commitDiagnostics() {
    if (!preview?.validation?.valid) return;
    setLoading(true);
    setErrors([]);
    try {
      await fetchJson("/api/erp/admin/accounting-configuration/diagnostics/commit", {
        method: "POST",
        body: JSON.stringify(preview.request_summary),
        headers: { "X-Confirm-Generation": "true" },
      });
      setPreview(null);
      setMessage("Diagnostics evidence committed");
      await loadDiagnostics();
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel wide">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">Accounting Configuration</span>
          <h3>Diagnostics and Posting Rule Coverage</h3>
        </div>
        <div className="control-grid compact">
          <button className="control-button compact" disabled={loading} onClick={onOpenPostingRules} type="button">
            <Link size={15} />
            <span>Posting Rules</span>
          </button>
          <button className="control-button compact" disabled={loading} onClick={onOpenSubledgerPosting} type="button">
            <ClipboardCheck size={15} />
            <span>Subledger Posting</span>
          </button>
          <button className="control-button compact" disabled={loading} onClick={loadDiagnostics} type="button">
            <RefreshCw size={15} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      <div className="module-intro">
        <p>
          Setup diagnostics validate posting rules, cash account mappings, item accounts, fixed asset accounts, and active
          posting GL accounts before Subledger Posting and close readiness consume them.
        </p>
      </div>

      <div className="snapshot-grid">
        <MetricCard label="Hard Blockers" value={formatNumber(blockerCount)} detail="Required setup missing or invalid" />
        <MetricCard label="Warnings" value={formatNumber(warningCount)} detail="Optional or future setup gaps" />
        <MetricCard label="Passing Checks" value={formatNumber(passCount)} detail="Active posting setup confirmed" />
        <MetricCard label="Evidence Rows" value={formatNumber(persistedCount)} detail="Committed diagnostic evidence rows" />
      </div>

      <div className="form-grid compact">
        <label>
          <span>Module</span>
          <select value={filters.module} onChange={(event) => updateFilter("module", event.target.value)}>
            {modules.map((module) => (
              <option key={module || "all"} value={module}>
                {module || "All modules"}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>Workflow</span>
          <input value={filters.workflow} onChange={(event) => updateFilter("workflow", event.target.value)} />
        </label>
        <label>
          <span>Source document</span>
          <input value={filters.source_document_type} onChange={(event) => updateFilter("source_document_type", event.target.value)} />
        </label>
        <label>
          <span>Severity</span>
          <select value={filters.severity} onChange={(event) => updateFilter("severity", event.target.value)}>
            {severities.map((severity) => (
              <option key={severity || "all"} value={severity}>
                {severity || "All severities"}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>Status</span>
          <select value={filters.status} onChange={(event) => updateFilter("status", event.target.value)}>
            {statuses.map((status) => (
              <option key={status || "all"} value={status}>
                {status || "All statuses"}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="hero-actions">
        <button className="control-button compact" disabled={loading} onClick={previewDiagnostics} type="button">
          <Eye size={15} />
          <span>Preview Run</span>
        </button>
        <button className="control-button compact primary" disabled={loading || !preview?.validation?.valid} onClick={commitDiagnostics} type="button">
          <Save size={15} />
          <span>Commit Evidence</span>
        </button>
      </div>

      {message && <StatusNotice title="Diagnostics status" message={message} />}
      {errors.length > 0 && <ValidationList errors={errors} />}
      {preview && <PreviewSummary preview={preview} />}

      <section className="content-grid">
        <CoverageTable rows={coverage} />
        <ResolverPanel resolver={resolver} result={resolverResult} onChange={updateResolver} onResolve={resolvePostingRule} loading={loading} />
      </section>

      <DiagnosticsTable diagnostics={visibleFindings} total={diagnostics.length} />
    </section>
  );
}

function MetricCard({ label, value, detail }) {
  return (
    <article className="snapshot-card">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{detail}</small>
    </article>
  );
}

function PreviewSummary({ preview }) {
  const summary = preview.preview?.summary ?? {};
  return (
    <section className="preview-panel">
      <div className="preview-grid">
        <MetricCard label="Preview Run" value={preview.record_id} detail="No diagnostic rows were persisted" />
        <MetricCard label="Hard Blockers" value={formatNumber(summary.hard_blocker_count)} detail="Commit evidence only after review" />
        <MetricCard label="Warnings" value={formatNumber(summary.warning_count)} detail="Optional setup gaps" />
        <MetricCard label="Diagnostics" value={formatNumber(preview.preview?.diagnostics?.length)} detail="Rows to persist on commit" />
      </div>
    </section>
  );
}

function CoverageTable({ rows }) {
  if (!rows.length) {
    return <EmptyState title="No coverage rows" message="Diagnostics coverage appears after setup checks run." />;
  }
  return (
    <section className="panel">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">Coverage</span>
          <h3>Module Readiness</h3>
        </div>
      </div>
      <div className="table-scroll">
        <table className="data-table compact">
          <thead>
            <tr>
              <th>Module</th>
              <th>Status</th>
              <th>Checks</th>
              <th>Findings</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.module}>
                <td>
                  <strong>{row.module}</strong>
                  <span>{(row.workflows_checked ?? []).join(", ")}</span>
                </td>
                <td><StatusBadge status={row.readiness_status} /></td>
                <td>{formatNumber(row.check_count)}</td>
                <td>{formatNumber(row.hard_blocker_count)} hard / {formatNumber(row.warning_count)} warnings</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function ResolverPanel({ resolver, result, onChange, onResolve, loading }) {
  return (
    <section className="panel">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">Resolver</span>
          <h3>Posting Rule Lookup</h3>
        </div>
        <button className="control-button compact" disabled={loading} onClick={onResolve} type="button">
          <Play size={15} />
          <span>Resolve</span>
        </button>
      </div>
      <div className="form-grid compact">
        {["module", "workflow", "source_document_type", "accounting_event"].map((field) => (
          <label key={field}>
            <span>{field.replaceAll("_", " ")}</span>
            <input value={resolver[field]} onChange={(event) => onChange(field, event.target.value)} />
          </label>
        ))}
      </div>
      {result && (
        <div className="preview-panel">
          <StatusBadge status={result.matched ? "Resolved" : "Needs Configuration"} />
          <p>{result.message}</p>
          {result.account_mappings?.length > 0 && (
            <div className="table-scroll">
              <table className="data-table compact">
                <thead>
                  <tr>
                    <th>Role</th>
                    <th>Account</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {result.account_mappings.map((mapping) => (
                    <tr key={`${mapping.account_role}-${mapping.account_code}`}>
                      <td>{mapping.account_role}</td>
                      <td>{mapping.account_code} {mapping.account_name}</td>
                      <td><StatusBadge status={mapping.account_valid ? "Ready" : "Invalid Configuration"} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </section>
  );
}

function DiagnosticsTable({ diagnostics, total }) {
  if (!diagnostics.length) {
    return <EmptyState title="No diagnostics" message="No setup diagnostics matched the current filters." />;
  }
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>Check</th>
            <th>Module</th>
            <th>Severity</th>
            <th>Account</th>
            <th>Remediation</th>
          </tr>
        </thead>
        <tbody>
          {diagnostics.map((item) => (
            <tr key={item.accounting_diagnostic_id}>
              <td>
                <strong>{item.check_code}</strong>
                <span>{item.check_name}</span>
              </td>
              <td>
                <strong>{item.module}</strong>
                <span>{item.workflow}</span>
              </td>
              <td><StatusBadge status={item.severity} /></td>
              <td>
                {item.configured_account_code || "Not configured"}
                <span>{item.configured_account_name || item.required_account_role}</span>
              </td>
              <td>
                <strong>{item.issue_summary}</strong>
                <span>{item.recommended_remediation}</span>
                <small>{item.evidence_reference}</small>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {total > diagnostics.length && <div className="empty-state">Showing {formatNumber(diagnostics.length)} of {formatNumber(total)} diagnostics.</div>}
    </div>
  );
}

function ValidationList({ errors }) {
  return (
    <div className="validation-list" role="alert">
      <strong>Validation needs attention</strong>
      <ul>
        {errors.map((error, index) => (
          <li key={`${error.field}-${error.code}-${index}`}>{error.field}: {error.message}</li>
        ))}
      </ul>
    </div>
  );
}

function StatusBadge({ status }) {
  return <span className={`status-badge ${String(status).toLowerCase().replaceAll(" ", "-")}`}>{status}</span>;
}

function StatusNotice({ title, message }) {
  return (
    <section className="status-notice teal">
      <strong>{title}</strong>
      <span>{message}</span>
    </section>
  );
}

function EmptyState({ title, message }) {
  return (
    <div className="empty-state">
      <strong>{title}</strong>
      <span>{message}</span>
    </div>
  );
}
