import { AlertTriangle, CheckCircle2, ClipboardList, Link, Play, RefreshCw, Save, X } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

function detectAppBasePath() {
  if (typeof window === "undefined") return "";
  return window.location.pathname === "/ERP" || window.location.pathname.startsWith("/ERP/") ? "/ERP" : "";
}

const configuredApiBase = import.meta.env.VITE_API_BASE_URL;
const API_BASE = configuredApiBase ? configuredApiBase.replace(/\/$/, "") : detectAppBasePath();
const sourceTypes = [
  "",
  "AP Invoice",
  "AP Payment Run",
  "AR Invoice",
  "Cash Receipt",
  "Cash Ledger Entry",
  "Fixed Asset Depreciation Schedule",
  "Inventory Transaction",
  "Fixed Asset Disposal",
];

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

function validationErrorsFromPayload(payload) {
  const validation = payload?.validation ?? payload?.detail?.validation;
  if (Array.isArray(validation?.errors)) return validation.errors;
  const detail = payload?.detail;
  if (Array.isArray(detail)) return detail.map((item) => ({ field: item.loc?.join(".") || "request", message: item.msg, code: item.type }));
  if (typeof detail === "object" && detail?.message) return [{ field: "workflow", message: detail.message, code: detail.status || "error" }];
  if (typeof detail === "string") return [{ field: "workflow", message: detail, code: "error" }];
  return [];
}

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

function formatMoney(value) {
  return Number(value ?? 0).toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function defaultCreateForm() {
  return {
    posting_run_number: `SLP-${todayIso().replaceAll("-", "")}`,
    fiscal_year: todayIso().slice(0, 4),
    period_id: "",
    posting_date: todayIso(),
    notes: "",
    actor: readLocalStorage("erpUser", "controller@example.com"),
  };
}

function queryString(filters) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== "" && value !== false) params.set(key, String(value));
  });
  return params.toString();
}

export function SubledgerPostingWorkbenchPage({ onNavigate }) {
  const [filters, setFilters] = useState({
    fiscal_year: "",
    period_id: "",
    source_document_type: "",
    include_linked: false,
  });
  const [eligibleDocuments, setEligibleDocuments] = useState([]);
  const [runs, setRuns] = useState([]);
  const [exceptions, setExceptions] = useState([]);
  const [links, setLinks] = useState([]);
  const [setupCoverage, setSetupCoverage] = useState([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [errors, setErrors] = useState([]);
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [createForm, setCreateForm] = useState(defaultCreateForm);
  const [selectedSources, setSelectedSources] = useState([]);
  const [createPreview, setCreatePreview] = useState(null);
  const [actionModal, setActionModal] = useState(null);
  const [actionPreview, setActionPreview] = useState(null);

  const loadWorkbench = useCallback(async () => {
    setLoading(true);
    setErrors([]);
    try {
      const query = queryString(filters);
      const [eligiblePayload, runsPayload, exceptionPayload, linkPayload, coveragePayload] = await Promise.all([
        fetchJson(`/api/erp/gl/subledger-posting/eligible-documents${query ? `?${query}` : ""}`),
        fetchJson("/api/erp/gl/subledger-posting/runs"),
        fetchJson("/api/erp/gl/subledger-posting/exceptions"),
        fetchJson("/api/erp/gl/subledger-posting/links"),
        fetchJson("/api/erp/admin/accounting-configuration/coverage"),
      ]);
      setEligibleDocuments(eligiblePayload.documents ?? []);
      setRuns(runsPayload.runs ?? []);
      setExceptions(exceptionPayload.exceptions ?? []);
      setLinks(linkPayload.links ?? []);
      setSetupCoverage(coveragePayload.coverage ?? []);
      setMessage("Subledger posting workbench refreshed");
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadWorkbench();
  }, [loadWorkbench]);

  const readyDocuments = useMemo(
    () => eligibleDocuments.filter((document) => document.posting_status === "Ready" && !document.is_linked),
    [eligibleDocuments],
  );
  const skippedDocuments = useMemo(
    () => eligibleDocuments.filter((document) => document.posting_status === "Skipped" && !document.is_linked),
    [eligibleDocuments],
  );
  const selectableDocuments = useMemo(
    () => eligibleDocuments.filter((document) => ["Ready", "Skipped"].includes(document.posting_status) && !document.is_linked),
    [eligibleDocuments],
  );
  const hardExceptionCount = useMemo(
    () => exceptions.filter((exception) => exception.severity === "Hard Error").length,
    [exceptions],
  );
  const setupReadiness = useMemo(() => {
    const blockers = setupCoverage.reduce((total, row) => total + Number(row.hard_blocker_count || 0), 0);
    const warnings = setupCoverage.reduce((total, row) => total + Number(row.warning_count || 0), 0);
    return {
      status: blockers ? "Blocked" : warnings ? "Warning" : "Ready",
      detail: `${blockers} blockers, ${warnings} warnings`,
    };
  }, [setupCoverage]);
  const totalReadyAmount = useMemo(
    () => readyDocuments.reduce((total, document) => total + Number(document.debit_total || 0), 0),
    [readyDocuments],
  );
  const canCreatePostingRun = selectableDocuments.length > 0;
  const createPostingRunDisabledReason = loading
    ? "Posting run creation is waiting for workbench refresh to finish."
    : "Posting run creation requires at least one unlinked Ready or Skipped source document.";

  function updateFilter(field, value) {
    setFilters((current) => ({ ...current, [field]: value }));
  }

  function openCreateModal() {
    setCreateForm((current) => ({ ...current, fiscal_year: filters.fiscal_year || current.fiscal_year, period_id: filters.period_id || current.period_id }));
    setSelectedSources([]);
    setCreatePreview(null);
    setErrors([]);
    setCreateModalOpen(true);
  }

  function closeCreateModal() {
    setCreateModalOpen(false);
    setCreatePreview(null);
    setSelectedSources([]);
    setErrors([]);
  }

  function updateCreateForm(field, value) {
    setCreateForm((current) => ({ ...current, [field]: value }));
    setCreatePreview(null);
  }

  function toggleSource(document) {
    const key = `${document.source_document_type}::${document.source_document_id}`;
    setSelectedSources((current) =>
      current.some((item) => item.key === key)
        ? current.filter((item) => item.key !== key)
        : [
            ...current,
            {
              key,
              source_document_type: document.source_document_type,
              source_document_id: document.source_document_id,
              label: `${document.source_document_type} ${document.source_document_number}`,
            },
          ],
    );
    setCreatePreview(null);
  }

  function createPayload() {
    return {
      ...createForm,
      source_documents: selectedSources.map(({ source_document_type, source_document_id }) => ({
        source_document_type,
        source_document_id,
      })),
    };
  }

  async function previewCreateRun() {
    setLoading(true);
    setErrors([]);
    try {
      const payload = await fetchJson("/api/erp/gl/subledger-posting/runs/preview", {
        method: "POST",
        body: JSON.stringify(createPayload()),
      });
      setCreatePreview(payload);
      setErrors(validationErrorsFromPayload(payload));
      setMessage(payload.validation?.valid ? "Posting run preview ready" : "Posting run validation needs attention");
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function commitCreateRun() {
    if (!createPreview?.validation?.valid) return;
    setLoading(true);
    setErrors([]);
    try {
      await fetchJson("/api/erp/gl/subledger-posting/runs/commit", {
        method: "POST",
        body: JSON.stringify(createPayload()),
        headers: { "X-Confirm-Generation": "true" },
      });
      setMessage("Posting run committed");
      closeCreateModal();
      await loadWorkbench();
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  function openActionModal(run, action) {
    setActionModal({ run, action, actor: readLocalStorage("erpUser", "controller@example.com"), reason: "" });
    setActionPreview(null);
    setErrors([]);
  }

  function closeActionModal() {
    setActionModal(null);
    setActionPreview(null);
    setErrors([]);
  }

  function updateActionModal(field, value) {
    setActionModal((current) => ({ ...current, [field]: value }));
    setActionPreview(null);
  }

  async function previewAction() {
    if (!actionModal) return;
    setLoading(true);
    setErrors([]);
    const path = `/api/erp/gl/subledger-posting/runs/${actionModal.run.subledger_posting_run_id}/${actionModal.action}/preview`;
    try {
      const payload = await fetchJson(path, {
        method: "POST",
        body: JSON.stringify({ actor: actionModal.actor, reason: actionModal.reason }),
      });
      setActionPreview(payload);
      setErrors(validationErrorsFromPayload(payload));
      setMessage(payload.validation?.valid ? `${actionModal.action} preview ready` : `${actionModal.action} validation needs attention`);
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function commitAction() {
    if (!actionModal || !actionPreview?.validation?.valid) return;
    setLoading(true);
    setErrors([]);
    const path = `/api/erp/gl/subledger-posting/runs/${actionModal.run.subledger_posting_run_id}/${actionModal.action}/commit`;
    try {
      await fetchJson(path, {
        method: "POST",
        body: JSON.stringify({ actor: actionModal.actor, reason: actionModal.reason }),
        headers: { "X-Confirm-Generation": "true" },
      });
      setMessage(`Posting run ${actionModal.action} committed`);
      closeActionModal();
      await loadWorkbench();
    } catch (error) {
      setErrors(validationErrorsFromPayload(error.payload));
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="erp-page">
      <section className="module-hero">
        <div>
          <span className="eyebrow">General Ledger</span>
          <h2>Subledger Posting Workbench</h2>
          <p>
            Review eligible posted source documents, create controlled posting runs, resolve exceptions, and post source-linked
            General Ledger journals.
          </p>
        </div>
        <div className="hero-actions">
          <button className="control-button compact" disabled={loading} onClick={loadWorkbench} type="button">
            <RefreshCw size={15} /> Refresh
          </button>
          <button
            aria-label="Create Posting Run"
            className="control-button compact primary"
            data-workflow-probe="subledger-create-run"
            disabled={loading || !canCreatePostingRun}
            onClick={openCreateModal}
            title={loading || !canCreatePostingRun ? createPostingRunDisabledReason : "Create Posting Run"}
            type="button"
          >
            <ClipboardList size={15} /> Create Posting Run
          </button>
        </div>
      </section>

      <section className="snapshot-grid">
        <MetricCard label="Eligible Documents" value={eligibleDocuments.length} detail={`${readyDocuments.length} ready, ${skippedDocuments.length} no impact`} />
        <MetricCard label="Ready Amount" value={formatMoney(totalReadyAmount)} detail="Unlinked ready debit total" />
        <MetricCard label="Posting Runs" value={runs.length} detail={`${runs.filter((run) => run.status === "Posted").length} posted`} />
        <MetricCard label="Hard Exceptions" value={hardExceptionCount} detail="Block posting commits" />
        <MetricCard label="Setup Readiness" value={setupReadiness.status} detail={setupReadiness.detail} />
      </section>

      {message && <StatusNotice title="Workbench status" message={message} />}
      {!loading && !canCreatePostingRun && (
        <StatusNotice
          title="Posting run creation gated"
          message="No unlinked Ready or Skipped source documents are available. Resolve posting exceptions or clear filters before creating a posting run."
        />
      )}
      {errors.length > 0 && <ValidationList errors={errors} />}

      <section className="panel">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">Filters</span>
            <h3>Eligible Source Documents</h3>
          </div>
          <div className="form-grid compact">
            <label>
              <span>Fiscal year</span>
              <input value={filters.fiscal_year} onChange={(event) => updateFilter("fiscal_year", event.target.value)} />
            </label>
            <label>
              <span>Period</span>
              <input value={filters.period_id} onChange={(event) => updateFilter("period_id", event.target.value)} />
            </label>
            <label>
              <span>Document type</span>
              <select value={filters.source_document_type} onChange={(event) => updateFilter("source_document_type", event.target.value)}>
                {sourceTypes.map((type) => (
                  <option key={type || "all"} value={type}>
                    {type || "All document types"}
                  </option>
                ))}
              </select>
            </label>
            <label className="checkbox-field">
              <input
                checked={filters.include_linked}
                onChange={(event) => updateFilter("include_linked", event.target.checked)}
                type="checkbox"
              />
              <span>Include linked</span>
            </label>
          </div>
        </div>
        <EligibleDocumentsTable documents={eligibleDocuments} />
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">Lifecycle</span>
            <h3>Posting Runs</h3>
          </div>
        </div>
        <RunsTable onAction={openActionModal} runs={runs} />
      </section>

      <section className="two-column-grid">
        <article className="panel">
          <div className="panel-heading">
            <div>
              <span className="eyebrow">Controls</span>
              <h3>Posting Exceptions</h3>
            </div>
          </div>
          <ExceptionsTable exceptions={exceptions} />
        </article>
        <article className="panel">
          <div className="panel-heading">
            <div>
              <span className="eyebrow">Lineage</span>
              <h3>Subledger GL Links</h3>
            </div>
          </div>
          <LinksTable links={links} />
        </article>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">Connected Surfaces</span>
            <h3>Accounting Workbench Links</h3>
          </div>
        </div>
        <div className="action-row wrap">
          {["Financial Reporting", "Accounts Payable", "Accounts Receivable", "Cash Management", "Inventory", "Fixed Assets"].map((target) => (
            <button className="control-button compact" key={target} onClick={() => onNavigate?.(target)} type="button">
              <Link size={14} /> {target}
            </button>
          ))}
        </div>
      </section>

      {createModalOpen && (
        <PostingRunModal
          eligibleDocuments={selectableDocuments}
          errors={errors}
          form={createForm}
          loading={loading}
          onClose={closeCreateModal}
          onCommit={commitCreateRun}
          onFormChange={updateCreateForm}
          onPreview={previewCreateRun}
          onToggleSource={toggleSource}
          preview={createPreview}
          selectedSources={selectedSources}
        />
      )}

      {actionModal && (
        <PostingActionModal
          errors={errors}
          loading={loading}
          modal={actionModal}
          onClose={closeActionModal}
          onCommit={commitAction}
          onModalChange={updateActionModal}
          onPreview={previewAction}
          preview={actionPreview}
        />
      )}
    </div>
  );
}

function MetricCard({ label, value, detail }) {
  return (
    <article className="snapshot-card">
      <span>{label}</span>
      <strong>{value}</strong>
      <p>{detail}</p>
    </article>
  );
}

function EligibleDocumentsTable({ documents }) {
  if (!documents.length) {
    return <EmptyState title="No eligible documents" message="Posted source documents without GL links will appear here." />;
  }
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>Document</th>
            <th>Source</th>
            <th>Period</th>
            <th>Status</th>
              <th>Debit</th>
              <th>Credit</th>
              <th>Diagnostics</th>
              <th>Exceptions</th>
            </tr>
        </thead>
        <tbody>
          {documents.map((document) => (
            <tr key={`${document.source_document_type}-${document.source_document_id}`}>
              <td>
                <strong>{document.source_document_number}</strong>
                <span>{document.source_document_type}</span>
              </td>
              <td>{document.source_domain}</td>
              <td>{document.period_id || "Unmapped"}</td>
              <td>
                <StatusBadge status={document.is_linked ? "Linked" : document.posting_status} />
              </td>
              <td>{formatMoney(document.debit_total)}</td>
              <td>{formatMoney(document.credit_total)}</td>
              <td>{document.diagnostic_check_codes || "Ready"}</td>
              <td>{document.exception_summary || "None"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function RunsTable({ runs, onAction }) {
  if (!runs.length) {
    return <EmptyState title="No posting runs" message="Create a posting run from eligible source documents." />;
  }
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>Run</th>
            <th>Period</th>
            <th>Status</th>
            <th>Documents</th>
            <th>Journals</th>
            <th>Total</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <tr key={run.subledger_posting_run_id}>
              <td>
                <strong>{run.posting_run_number}</strong>
                <span>{run.posting_date}</span>
              </td>
              <td>{run.period_id}</td>
              <td>
                <StatusBadge status={run.status} />
              </td>
              <td>
                {run.ready_document_count} ready / {run.exception_document_count} exception
              </td>
              <td>{run.journal_count}</td>
              <td>{formatMoney(run.total_debit)}</td>
              <td>
                <div className="action-row">
                  <button className="icon-button" disabled={run.status !== "Ready"} onClick={() => onAction(run, "post")} title="Post run" type="button">
                    <Play size={14} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={!["Ready", "Exception", "Draft"].includes(run.status)}
                    onClick={() => onAction(run, "cancel")}
                    title="Cancel run"
                    type="button"
                  >
                    <X size={14} />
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

function ExceptionsTable({ exceptions }) {
  if (!exceptions.length) {
    return <EmptyState title="No posting exceptions" message="Missing posting rules and invalid distributions appear here." />;
  }
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>Document</th>
            <th>Severity</th>
            <th>Diagnostic</th>
            <th>Exception</th>
            <th>Remediation</th>
          </tr>
        </thead>
        <tbody>
          {exceptions.map((exception) => (
            <tr key={exception.subledger_posting_exception_id}>
              <td>
                <strong>{exception.source_document_number}</strong>
                <span>{exception.source_document_type}</span>
              </td>
              <td>
                <StatusBadge status={exception.severity} />
              </td>
              <td>{exception.diagnostic_check_code || "Unmapped"}</td>
              <td>{exception.exception_summary}</td>
              <td>{exception.recommended_remediation}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function LinksTable({ links }) {
  if (!links.length) {
    return <EmptyState title="No GL links" message="Posted run links will connect source documents to posted journals." />;
  }
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>Source</th>
            <th>Journal</th>
            <th>Period</th>
            <th>Posted</th>
          </tr>
        </thead>
        <tbody>
          {links.map((link) => (
            <tr key={link.subledger_gl_link_id}>
              <td>
                <strong>{link.source_document_number}</strong>
                <span>{link.source_document_type}</span>
              </td>
              <td>{link.journal_number}</td>
              <td>{link.period_id}</td>
              <td>{link.posted_at || "Pending"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function PostingRunModal({
  eligibleDocuments,
  errors,
  form,
  loading,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  onToggleSource,
  preview,
  selectedSources,
}) {
  const selectedKeys = new Set(selectedSources.map((item) => item.key));
  return (
    <div className="modal-backdrop" role="presentation">
      <div className="workflow-modal wide" role="dialog" aria-modal="true" aria-labelledby="posting-run-title">
        <div className="modal-header">
          <div>
            <span className="eyebrow">Preview then commit</span>
            <h3 id="posting-run-title">Create Posting Run</h3>
          </div>
          <button className="icon-button" onClick={onClose} type="button">
            <X size={16} />
          </button>
        </div>
        <div className="form-grid">
          <label>
            <span>Run number</span>
            <input value={form.posting_run_number} onChange={(event) => onFormChange("posting_run_number", event.target.value)} />
          </label>
          <label>
            <span>Fiscal year</span>
            <input value={form.fiscal_year} onChange={(event) => onFormChange("fiscal_year", event.target.value)} />
          </label>
          <label>
            <span>Period</span>
            <input value={form.period_id} onChange={(event) => onFormChange("period_id", event.target.value)} />
          </label>
          <label>
            <span>Posting date</span>
            <input type="date" value={form.posting_date} onChange={(event) => onFormChange("posting_date", event.target.value)} />
          </label>
          <label className="full-span">
            <span>Notes</span>
            <textarea rows={2} value={form.notes} onChange={(event) => onFormChange("notes", event.target.value)} />
          </label>
        </div>
        <SourceSelector documents={eligibleDocuments} onToggle={onToggleSource} selectedKeys={selectedKeys} />
        {errors.length > 0 && <ValidationList errors={errors} />}
        {preview && <PreviewSummary preview={preview} />}
        <div className="modal-actions">
          <button className="control-button" onClick={onClose} type="button">
            Cancel
          </button>
          <button className="control-button" disabled={loading} onClick={onPreview} type="button">
            <CheckCircle2 size={15} /> Preview
          </button>
          <button className="control-button primary" disabled={loading || !preview?.validation?.valid} onClick={onCommit} type="button">
            <Save size={15} /> Commit
          </button>
        </div>
      </div>
    </div>
  );
}

function SourceSelector({ documents, selectedKeys, onToggle }) {
  if (!documents.length) {
    return <EmptyState title="No selectable source documents" message="Resolve exceptions or clear filters before creating a posting run." />;
  }
  return (
    <div className="selector-list">
      {documents.map((document) => {
        const key = `${document.source_document_type}::${document.source_document_id}`;
        return (
          <label className="selector-row" key={key}>
            <input checked={selectedKeys.has(key)} onChange={() => onToggle(document)} type="checkbox" />
            <span>
              <strong>{document.source_document_type} {document.source_document_number}</strong>
              <small>{document.period_id} | {document.posting_status} | {formatMoney(document.debit_total)}</small>
            </span>
          </label>
        );
      })}
    </div>
  );
}

function PostingActionModal({ errors, loading, modal, onClose, onCommit, onModalChange, onPreview, preview }) {
  const title = modal.action === "post" ? "Post Posting Run" : "Cancel Posting Run";
  return (
    <div className="modal-backdrop" role="presentation">
      <div className="workflow-modal" role="dialog" aria-modal="true" aria-labelledby="posting-action-title">
        <div className="modal-header">
          <div>
            <span className="eyebrow">Preview then commit</span>
            <h3 id="posting-action-title">{title}</h3>
          </div>
          <button className="icon-button" onClick={onClose} type="button">
            <X size={16} />
          </button>
        </div>
        <section className="status-notice teal">
          <strong>{modal.run.posting_run_number}</strong>
          <span>{modal.run.ready_document_count} ready document(s), {modal.run.exception_document_count} exception document(s)</span>
        </section>
        <div className="form-grid single">
          <label>
            <span>Actor</span>
            <input value={modal.actor} onChange={(event) => onModalChange("actor", event.target.value)} />
          </label>
          {modal.action === "cancel" && (
            <label>
              <span>Reason</span>
              <textarea rows={3} value={modal.reason} onChange={(event) => onModalChange("reason", event.target.value)} />
            </label>
          )}
        </div>
        {errors.length > 0 && <ValidationList errors={errors} />}
        {preview && <PreviewSummary preview={preview} />}
        <div className="modal-actions">
          <button className="control-button" onClick={onClose} type="button">
            Close
          </button>
          <button className="control-button" disabled={loading} onClick={onPreview} type="button">
            <CheckCircle2 size={15} /> Preview
          </button>
          <button className="control-button primary" disabled={loading || !preview?.validation?.valid} onClick={onCommit} type="button">
            <Save size={15} /> Commit
          </button>
        </div>
      </div>
    </div>
  );
}

function PreviewSummary({ preview }) {
  const run = preview.preview?.run ?? {};
  const journals = preview.preview?.journal_previews ?? [];
  const exceptions = preview.preview?.exceptions ?? [];
  return (
    <section className="preview-panel">
      <div className="preview-grid">
        <MetricCard label="Status" value={run.status ?? "Preview"} detail={`${run.ready_document_count ?? 0} ready document(s)`} />
        <MetricCard label="Journals" value={journals.length} detail="Posted journals to create" />
        <MetricCard label="Debit" value={formatMoney(run.total_debit)} detail="Preview total" />
        <MetricCard label="Credit" value={formatMoney(run.total_credit)} detail="Preview total" />
      </div>
      {journals.length > 0 && (
        <div className="table-scroll">
          <table className="data-table compact">
            <thead>
              <tr>
                <th>Journal</th>
                <th>Description</th>
                <th>Debit</th>
                <th>Credit</th>
              </tr>
            </thead>
            <tbody>
              {journals.map((journal) => (
                <tr key={journal.journal_id}>
                  <td>{journal.journal_number}</td>
                  <td>{journal.description}</td>
                  <td>{formatMoney(journal.total_debit)}</td>
                  <td>{formatMoney(journal.total_credit)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {exceptions.length > 0 && <ExceptionsTable exceptions={exceptions} />}
    </section>
  );
}

function ValidationList({ errors }) {
  return (
    <div className="validation-list" role="alert">
      <AlertTriangle size={16} />
      <div>
        <strong>Validation needs attention</strong>
        <ul>
          {errors.map((error, index) => (
            <li key={`${error.field}-${error.code}-${index}`}>
              {error.field}: {error.message}
            </li>
          ))}
        </ul>
      </div>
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
