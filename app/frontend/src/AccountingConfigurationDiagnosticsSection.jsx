import { CalendarCheck, ClipboardCheck, Eye, Link, Play, RefreshCw, Save, Search, XCircle } from "lucide-react";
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

function todayRemediationNumber() {
  return `ACR-${new Date().toISOString().slice(0, 10).replaceAll("-", "")}`;
}

async function fetchEnterpriseConfigurationResolvers() {
  const [
    currencies,
    paymentTerms,
    taxCodes,
    reasonCodes,
    nextNumber,
    approvalRule,
    postingRule,
    moduleSetting,
  ] = await Promise.all([
    fetchJson("/api/erp/admin/config-resolvers/currencies"),
    fetchJson("/api/erp/admin/config-resolvers/payment-terms"),
    fetchJson("/api/erp/admin/config-resolvers/tax-codes"),
    fetchJson("/api/erp/admin/config-resolvers/reason-codes"),
    fetchJson("/api/erp/admin/config-resolvers/next-number?sequence_code=AP_INVOICE&module=Accounts%20Payable&document_type=AP%20Invoice"),
    fetchJson("/api/erp/admin/config-resolvers/approval-rule?module=Accounts%20Payable&workflow=AP%20Invoices&amount=1000&currency=USD"),
    fetchJson("/api/erp/admin/config-resolvers/posting-rule?module=Accounts%20Payable&workflow=AP%20Invoice&source_document_type=AP%20Invoice&accounting_event=AP%20Invoice%20Liability"),
    fetchJson("/api/erp/admin/config-resolvers/module-setting?module=Accounts%20Payable&setting_key=default_payment_terms"),
  ]);
  return {
    currencies,
    paymentTerms,
    taxCodes,
    reasonCodes,
    nextNumber,
    approvalRule,
    postingRule,
    moduleSetting,
  };
}

export function AccountingConfigurationDiagnosticsSection({ onOpenFinancialClose, onOpenPostingRules, onOpenSubledgerPosting }) {
  const [filters, setFilters] = useState({ module: "", workflow: "", source_document_type: "", severity: "", status: "" });
  const [resolver, setResolver] = useState({ module: "Accounts Payable", workflow: "AP Invoice", source_document_type: "AP Invoice", accounting_event: "AP Invoice Liability" });
  const [diagnostics, setDiagnostics] = useState([]);
  const [summary, setSummary] = useState({});
  const [persistedCount, setPersistedCount] = useState(0);
  const [coverage, setCoverage] = useState([]);
  const [resolverResult, setResolverResult] = useState(null);
  const [enterpriseResolver, setEnterpriseResolver] = useState(null);
  const [templates, setTemplates] = useState([]);
  const [remediationRuns, setRemediationRuns] = useState([]);
  const [remediationActions, setRemediationActions] = useState([]);
  const [preview, setPreview] = useState(null);
  const [remediationPreview, setRemediationPreview] = useState(null);
  const [applyPreview, setApplyPreview] = useState(null);
  const [accountInputs, setAccountInputs] = useState({});
  const [message, setMessage] = useState("");
  const [errors, setErrors] = useState([]);
  const [loading, setLoading] = useState(false);

  const loadDiagnostics = useCallback(async () => {
    setLoading(true);
    setErrors([]);
    try {
      const query = queryString(filters);
      const [diagnosticPayload, coveragePayload, templatePayload, runPayload, actionPayload, resolverPayload] = await Promise.all([
        fetchJson(`/api/erp/admin/accounting-configuration/diagnostics${query ? `?${query}` : ""}`),
        fetchJson("/api/erp/admin/accounting-configuration/coverage"),
        fetchJson("/api/erp/admin/accounting-configuration/posting-rule-templates"),
        fetchJson("/api/erp/admin/accounting-configuration/remediation-runs"),
        fetchJson("/api/erp/admin/accounting-configuration/remediation-actions"),
        fetchEnterpriseConfigurationResolvers(),
      ]);
      setDiagnostics(diagnosticPayload.diagnostics ?? []);
      setSummary(diagnosticPayload.summary ?? {});
      setPersistedCount(diagnosticPayload.persisted_count ?? 0);
      setCoverage(coveragePayload.coverage ?? []);
      setTemplates(templatePayload.templates ?? []);
      setRemediationRuns(runPayload.remediation_runs ?? []);
      setRemediationActions(actionPayload.remediation_actions ?? []);
      setEnterpriseResolver(resolverPayload);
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

  function updateAccountInput(actionId, value) {
    setAccountInputs((current) => ({ ...current, [actionId]: value }));
    setApplyPreview(null);
  }

  async function previewRemediationPlan() {
    setLoading(true);
    setErrors([]);
    try {
      const payload = await fetchJson("/api/erp/admin/accounting-configuration/remediation-runs/preview", {
        method: "POST",
        body: JSON.stringify({
          remediation_run_number: todayRemediationNumber(),
          module: filters.module,
          workflow: filters.workflow,
          source_document_type: filters.source_document_type,
          actor: readLocalStorage("erpUser", "erp.admin@example.com"),
        }),
      });
      setRemediationPreview(payload);
      setErrors(validationErrorsFromPayload(payload));
      setMessage(payload.validation?.valid ? "Remediation plan preview ready" : "Remediation plan needs attention");
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function commitRemediationPlan() {
    if (!remediationPreview?.validation?.valid) return;
    setLoading(true);
    setErrors([]);
    try {
      await fetchJson("/api/erp/admin/accounting-configuration/remediation-runs/commit", {
        method: "POST",
        body: JSON.stringify(remediationPreview.request_summary),
        headers: { "X-Confirm-Generation": "true" },
      });
      setRemediationPreview(null);
      setMessage("Remediation plan committed");
      await loadDiagnostics();
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function previewApplyRemediation(runId) {
    if (!runId) return;
    setLoading(true);
    setErrors([]);
    try {
      const payload = await fetchJson(`/api/erp/admin/accounting-configuration/remediation-runs/${runId}/apply/preview`, {
        method: "POST",
        body: JSON.stringify({
          actor: readLocalStorage("erpUser", "erp.admin@example.com"),
          account_selections: accountInputs,
        }),
      });
      setApplyPreview(payload);
      setErrors(validationErrorsFromPayload(payload));
      setMessage(payload.validation?.valid ? "Apply preview ready" : "Apply preview needs valid account selections");
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function commitApplyRemediation(runId) {
    if (!runId || !applyPreview?.validation?.valid) return;
    setLoading(true);
    setErrors([]);
    try {
      await fetchJson(`/api/erp/admin/accounting-configuration/remediation-runs/${runId}/apply/commit`, {
        method: "POST",
        body: JSON.stringify({
          actor: readLocalStorage("erpUser", "erp.admin@example.com"),
          account_selections: accountInputs,
        }),
        headers: { "X-Confirm-Generation": "true" },
      });
      setApplyPreview(null);
      setMessage("Remediation plan applied");
      await loadDiagnostics();
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function skipRemediationAction(actionId) {
    setLoading(true);
    setErrors([]);
    try {
      await fetchJson(`/api/erp/admin/accounting-configuration/remediation-actions/${actionId}/skip/commit`, {
        method: "POST",
        body: JSON.stringify({ actor: readLocalStorage("erpUser", "erp.admin@example.com") }),
        headers: { "X-Confirm-Generation": "true" },
      });
      setMessage("Remediation action skipped");
      await loadDiagnostics();
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function cancelRemediationRun(runId) {
    setLoading(true);
    setErrors([]);
    try {
      await fetchJson(`/api/erp/admin/accounting-configuration/remediation-runs/${runId}/cancel/commit`, {
        method: "POST",
        body: JSON.stringify({ actor: readLocalStorage("erpUser", "erp.admin@example.com") }),
        headers: { "X-Confirm-Generation": "true" },
      });
      setApplyPreview(null);
      setMessage("Remediation run canceled");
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
          <button className="control-button compact" disabled={loading} onClick={onOpenFinancialClose} type="button">
            <CalendarCheck size={15} />
            <span>Financial Close</span>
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

      <EnterpriseConfigurationResolverPanel data={enterpriseResolver} />

      <RemediationPanel
        runs={remediationRuns}
        actions={remediationActions}
        preview={remediationPreview}
        applyPreview={applyPreview}
        accountInputs={accountInputs}
        loading={loading}
        onPreviewPlan={previewRemediationPlan}
        onCommitPlan={commitRemediationPlan}
        onPreviewApply={previewApplyRemediation}
        onCommitApply={commitApplyRemediation}
        onSkipAction={skipRemediationAction}
        onCancelRun={cancelRemediationRun}
        onAccountChange={updateAccountInput}
      />

      <PostingRuleTemplatesTable templates={templates} />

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

function EnterpriseConfigurationResolverPanel({ data }) {
  const [lookupInputs, setLookupInputs] = useState({
    nextNumber: { sequence_code: "", module: "Accounts Payable", document_type: "AP Invoice" },
    paymentTerms: { payment_terms: "Net 30", document_date: new Date().toISOString().slice(0, 10), due_date: "" },
    tax: { tax_code: "", taxable_amount: "100.00", supplied_tax_amount: "" },
    approval: { module: "Accounts Payable", workflow: "AP Invoices", amount: "1000", currency: "USD" },
    reason: { reason_code: "", module: "Inventory", workflow: "Inventory Transactions", reason_type: "Adjustment" },
    moduleSetting: { module: "Accounts Payable", setting_key: "require_payment_reference_for_paid_runs", default: "true" },
    posting: { module: "Accounts Payable", workflow: "AP Invoice", source_document_type: "AP Invoice", accounting_event: "AP Invoice Liability" },
  });
  const [lookupResults, setLookupResults] = useState({});
  const [lookupError, setLookupError] = useState("");

  if (!data) {
    return <EmptyState title="Configuration resolvers loading" message="Active enterprise configuration lookups will appear after refresh." />;
  }

  function updateLookup(section, field, value) {
    setLookupInputs((current) => ({ ...current, [section]: { ...current[section], [field]: value } }));
  }

  async function runLookup(section) {
    setLookupError("");
    const endpoints = {
      nextNumber: `/api/erp/admin/config-resolvers/next-number?${queryString(lookupInputs.nextNumber)}`,
      paymentTerms: `/api/erp/admin/config-resolvers/payment-terms/due-date?${queryString(lookupInputs.paymentTerms)}`,
      tax: `/api/erp/admin/config-resolvers/tax-calculation?${queryString(lookupInputs.tax)}`,
      approval: `/api/erp/admin/config-resolvers/approval-rule?${queryString(lookupInputs.approval)}`,
      reason: `/api/erp/admin/config-resolvers/reason-code-source?${queryString(lookupInputs.reason)}`,
      moduleSetting: `/api/erp/admin/config-resolvers/module-setting?${queryString(lookupInputs.moduleSetting)}`,
      posting: `/api/erp/admin/config-resolvers/posting-rule?${queryString(lookupInputs.posting)}`,
    };
    try {
      const payload = await fetchJson(endpoints[section]);
      setLookupResults((current) => ({ ...current, [section]: payload }));
    } catch (error) {
      setLookupError(error.message);
    }
  }

  const nextNumber = data.nextNumber?.next_number ?? {};
  const approval = data.approvalRule?.approval_rule_applied ?? {};
  const posting = data.postingRule?.posting_rule_resolver ?? {};
  const setting = data.moduleSetting?.module_setting ?? {};
  const activeNextNumber = lookupResults.nextNumber?.next_number ?? nextNumber;
  const paymentTerms = lookupResults.paymentTerms?.payment_terms_metadata ?? {};
  const tax = lookupResults.tax?.tax_calculation ?? {};
  const activeApproval = lookupResults.approval?.approval_rule_applied ?? approval;
  const reason = lookupResults.reason?.reason_code_source ?? {};
  const activeSetting = lookupResults.moduleSetting?.module_setting ?? setting;
  const activePosting = lookupResults.posting?.posting_rule_resolver ?? posting;
  return (
    <section className="panel wide">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">Enterprise Configuration</span>
          <h3>Resolver Lookups</h3>
        </div>
      </div>
      {lookupError && <StatusNotice title="Resolver lookup failed" message={lookupError} />}
      <div className="snapshot-grid">
        <MetricCard label="Currencies" value={formatNumber(data.currencies?.count)} detail="Active currency records" />
        <MetricCard label="Payment Terms" value={formatNumber(data.paymentTerms?.count)} detail="Active terms records" />
        <MetricCard label="Tax Codes" value={formatNumber(data.taxCodes?.count)} detail="Active tax records" />
        <MetricCard label="Reason Codes" value={formatNumber(data.reasonCodes?.count)} detail="Active reason records" />
      </div>
      <div className="content-grid">
        <ResolverLookupForm
          title="Next Number"
          fields={[
            ["sequence_code", "Sequence"],
            ["module", "Module"],
            ["document_type", "Document Type"],
          ]}
          values={lookupInputs.nextNumber}
          onChange={(field, value) => updateLookup("nextNumber", field, value)}
          onResolve={() => runLookup("nextNumber")}
        />
        <ResolverLookupForm
          title="Payment Terms"
          fields={[
            ["payment_terms", "Terms"],
            ["document_date", "Document Date"],
            ["due_date", "Due Date"],
          ]}
          values={lookupInputs.paymentTerms}
          onChange={(field, value) => updateLookup("paymentTerms", field, value)}
          onResolve={() => runLookup("paymentTerms")}
        />
        <ResolverLookupForm
          title="Tax Calculation"
          fields={[
            ["tax_code", "Tax Code"],
            ["taxable_amount", "Taxable Amount"],
            ["supplied_tax_amount", "Supplied Tax"],
          ]}
          values={lookupInputs.tax}
          onChange={(field, value) => updateLookup("tax", field, value)}
          onResolve={() => runLookup("tax")}
        />
        <ResolverLookupForm
          title="Approval Rule"
          fields={[
            ["module", "Module"],
            ["workflow", "Workflow"],
            ["amount", "Amount"],
            ["currency", "Currency"],
          ]}
          values={lookupInputs.approval}
          onChange={(field, value) => updateLookup("approval", field, value)}
          onResolve={() => runLookup("approval")}
        />
        <ResolverLookupForm
          title="Reason Code"
          fields={[
            ["reason_code", "Reason"],
            ["module", "Module"],
            ["workflow", "Workflow"],
            ["reason_type", "Type"],
          ]}
          values={lookupInputs.reason}
          onChange={(field, value) => updateLookup("reason", field, value)}
          onResolve={() => runLookup("reason")}
        />
        <ResolverLookupForm
          title="Module Setting"
          fields={[
            ["module", "Module"],
            ["setting_key", "Setting"],
            ["default", "Default"],
          ]}
          values={lookupInputs.moduleSetting}
          onChange={(field, value) => updateLookup("moduleSetting", field, value)}
          onResolve={() => runLookup("moduleSetting")}
        />
        <ResolverLookupForm
          title="Posting Rule"
          fields={[
            ["module", "Module"],
            ["workflow", "Workflow"],
            ["source_document_type", "Source Type"],
            ["accounting_event", "Event"],
          ]}
          values={lookupInputs.posting}
          onChange={(field, value) => updateLookup("posting", field, value)}
          onResolve={() => runLookup("posting")}
        />
      </div>
      <div className="content-grid">
        <ResolverLookupCard
          title="Next Number"
          status={activeNextNumber.configured ? "Resolved" : "Needs Configuration"}
          primary={activeNextNumber.document_number || "No active sequence"}
          detail={activeNextNumber.message}
        />
        <ResolverLookupCard
          title="Payment Terms"
          status={paymentTerms.configured ? "Resolved" : "Manual Fallback"}
          primary={paymentTerms.due_date_suggestion || paymentTerms.terms_code || "No due date suggestion"}
          detail={paymentTerms.message || "Run a terms lookup to preview due-date metadata."}
        />
        <ResolverLookupCard
          title="Tax Calculation"
          status={tax.valid === false ? "Invalid Configuration" : tax.configured ? "Resolved" : "Manual Fallback"}
          primary={tax.calculated_tax_amount || "Manual tax amount"}
          detail={tax.message || "Run a tax lookup to preview configured tax rate."}
        />
        <ResolverLookupCard
          title="Approval Rule"
          status={activeApproval.configured ? "Resolved" : "Needs Configuration"}
          primary={activeApproval.rule_code || "No matching rule"}
          detail={activeApproval.message}
        />
        <ResolverLookupCard
          title="Reason Code"
          status={reason.configured ? "Resolved" : reason.source === "inactive" ? "Invalid Configuration" : "Manual Fallback"}
          primary={reason.reason_code || "No reason selected"}
          detail={reason.message || "Run a reason lookup to validate a workflow reason."}
        />
        <ResolverLookupCard
          title="Module Setting"
          status={activeSetting.configured ? "Resolved" : "Default"}
          primary={String(activeSetting.effective_value ?? activeSetting.setting_value ?? "No active setting")}
          detail={activeSetting.message}
        />
        <ResolverLookupCard
          title="Posting Rule"
          status={activePosting.configured ? "Resolved" : "Needs Configuration"}
          primary={activePosting.posting_rule?.rule_code || "No active posting rule"}
          detail={activePosting.message}
        />
      </div>
    </section>
  );
}

function ResolverLookupForm({ title, fields, values, onChange, onResolve }) {
  return (
    <article className="snapshot-card">
      <span>{title}</span>
      <div className="control-grid compact">
        {fields.map(([field, label]) => (
          <label key={field}>
            {label}
            <input value={values[field] ?? ""} onChange={(event) => onChange(field, event.target.value)} />
          </label>
        ))}
      </div>
      <button className="control-button compact" onClick={onResolve} type="button">
        <Search size={15} />
        <span>Lookup</span>
      </button>
    </article>
  );
}

function ResolverLookupCard({ title, status, primary, detail }) {
  return (
    <article className="snapshot-card">
      <span>{title}</span>
      <strong>{primary}</strong>
      <StatusBadge status={status} />
      <small>{detail}</small>
    </article>
  );
}

function RemediationPanel({
  runs,
  actions,
  preview,
  applyPreview,
  accountInputs,
  loading,
  onPreviewPlan,
  onCommitPlan,
  onPreviewApply,
  onCommitApply,
  onSkipAction,
  onCancelRun,
  onAccountChange,
}) {
  const activeRun = runs.find((run) => ["Draft", "Ready", "Partially Applied"].includes(run.status)) ?? runs[0];
  const runActions = activeRun ? actions.filter((action) => action.remediation_run_id === activeRun.remediation_run_id) : [];
  return (
    <section className="panel wide">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">Guided Remediation</span>
          <h3>Remediation Plan</h3>
        </div>
        <div className="control-grid compact">
          <button className="control-button compact" disabled={loading} onClick={onPreviewPlan} type="button">
            <Eye size={15} />
            <span>Generate Preview</span>
          </button>
          <button className="control-button compact primary" disabled={loading || !preview?.validation?.valid} onClick={onCommitPlan} type="button">
            <Save size={15} />
            <span>Commit Plan</span>
          </button>
        </div>
      </div>
      <div className="module-intro">
        <p>
          Remediation plans translate diagnostic findings into controlled posting-rule setup actions. Apply only after each required account role has a valid Active posting account.
        </p>
      </div>
      {preview && <RemediationPreview preview={preview} />}
      {activeRun ? (
        <>
          <div className="snapshot-grid">
            <MetricCard label="Run" value={activeRun.remediation_run_number} detail={activeRun.status} />
            <MetricCard label="Actions" value={formatNumber(runActions.length)} detail="Proposed setup actions" />
            <MetricCard label="Before" value={activeRun.readiness_status_before || "Blocked"} detail={`${activeRun.hard_blocker_count_before || 0} blockers`} />
            <MetricCard label="After" value={activeRun.readiness_status_after || activeRun.readiness_status_before || "Pending"} detail="Updated after apply" />
          </div>
          {applyPreview && <ApplyPreview preview={applyPreview} />}
          <div className="hero-actions">
            <button className="control-button compact" disabled={loading || !runActions.length} onClick={() => onPreviewApply(activeRun.remediation_run_id)} type="button">
              <Eye size={15} />
              <span>Preview Apply</span>
            </button>
            <button className="control-button compact primary" disabled={loading || !applyPreview?.validation?.valid} onClick={() => onCommitApply(activeRun.remediation_run_id)} type="button">
              <Play size={15} />
              <span>Apply Plan</span>
            </button>
            <button className="control-button compact" disabled={loading || !["Draft", "Ready"].includes(activeRun.status)} onClick={() => onCancelRun(activeRun.remediation_run_id)} type="button">
              <XCircle size={15} />
              <span>Cancel Draft</span>
            </button>
          </div>
          <RemediationActionsTable
            actions={runActions}
            accountInputs={accountInputs}
            loading={loading}
            onAccountChange={onAccountChange}
            onSkipAction={onSkipAction}
          />
        </>
      ) : (
        <EmptyState title="No remediation plans" message="Generate a plan from current diagnostics to propose posting-rule setup fixes." />
      )}
    </section>
  );
}

function RemediationPreview({ preview }) {
  const run = preview.preview?.run ?? {};
  const actions = preview.preview?.actions ?? [];
  return (
    <section className="preview-panel">
      <div className="preview-grid">
        <MetricCard label="Preview Plan" value={run.remediation_run_number || preview.record_id} detail="No remediation records persisted" />
        <MetricCard label="Actions" value={formatNumber(actions.length)} detail="Proposed from diagnostics" />
        <MetricCard label="Readiness" value={run.readiness_status_before || "Pending"} detail="Before remediation" />
        <MetricCard label="Needs Accounts" value={formatNumber(actions.filter((action) => action.validation_status === "Requires Account Selection").length)} detail="Selection required before apply" />
      </div>
    </section>
  );
}

function ApplyPreview({ preview }) {
  const summary = preview.preview?.summary ?? {};
  return (
    <section className="preview-panel">
      <div className="preview-grid">
        <MetricCard label="Selected" value={formatNumber(summary.selected_action_count)} detail="Actions in apply preview" />
        <MetricCard label="Ready" value={formatNumber(summary.ready_action_count)} detail="Valid account mappings" />
        <MetricCard label="Needs Accounts" value={formatNumber(summary.requires_account_selection_count)} detail="Cannot apply yet" />
        <MetricCard label="Manual Review" value={formatNumber(summary.manual_review_count)} detail="Outside posting-rule automation" />
      </div>
    </section>
  );
}

function RemediationActionsTable({ actions, accountInputs, loading, onAccountChange, onSkipAction }) {
  if (!actions.length) {
    return <EmptyState title="No remediation actions" message="Committed remediation plans will list proposed setup actions here." />;
  }
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>Diagnostic</th>
            <th>Target</th>
            <th>Account Selection</th>
            <th>Status</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          {actions.map((action) => (
            <tr key={action.remediation_action_id}>
              <td>
                <strong>{action.check_code}</strong>
                <span>{action.issue_summary}</span>
              </td>
              <td>
                <strong>{action.target_rule_code || action.target_config_type}</strong>
                <span>{action.action_type} / {action.account_role}</span>
              </td>
              <td>
                <input
                  aria-label={`Account for ${action.check_code}`}
                  disabled={loading || ["Applied", "Skipped", "Failed"].includes(action.action_status)}
                  onChange={(event) => onAccountChange(action.remediation_action_id, event.target.value)}
                  placeholder={action.proposed_account_code || "Account code"}
                  value={accountInputs[action.remediation_action_id] ?? action.proposed_account_code ?? ""}
                />
                <span>{action.proposed_account_name || action.recommended_remediation}</span>
              </td>
              <td>
                <StatusBadge status={action.validation_status || "Proposed"} />
                <StatusBadge status={action.action_status || "Proposed"} />
              </td>
              <td>
                <button className="control-button compact" disabled={loading || !["Proposed", "Ready"].includes(action.action_status)} onClick={() => onSkipAction(action.remediation_action_id)} type="button">
                  <XCircle size={15} />
                  <span>Skip</span>
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function PostingRuleTemplatesTable({ templates }) {
  if (!templates.length) {
    return <EmptyState title="No posting rule templates" message="Template scaffolds appear after the Accounting Configuration service loads." />;
  }
  return (
    <section className="panel wide">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">Templates</span>
          <h3>Posting Rule Setup Templates</h3>
        </div>
      </div>
      <div className="table-scroll">
        <table className="data-table compact">
          <thead>
            <tr>
              <th>Template</th>
              <th>Workflow</th>
              <th>Account Roles</th>
              <th>Guidance</th>
            </tr>
          </thead>
          <tbody>
            {templates.slice(0, 18).map((template) => (
              <tr key={template.template_code}>
                <td>
                  <strong>{template.template_name}</strong>
                  <span>{template.recommended_rule_code}</span>
                </td>
                <td>
                  <strong>{template.module}</strong>
                  <span>{template.workflow} / {template.accounting_event}</span>
                </td>
                <td>
                  <strong>{(template.required_account_roles ?? []).join(", ") || "None"}</strong>
                  <span>{(template.optional_account_roles ?? []).join(", ")}</span>
                </td>
                <td>{template.remediation_guidance}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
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
  const token = String(status || "unknown")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return <span className={`status-badge ${token}`}>{status}</span>;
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
