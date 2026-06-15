import { Archive, Ban, CheckCircle2, ClipboardList, Edit3, Eye, Lock, Play, Plus, RefreshCw, Save, ShieldCheck, X } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

const forecastScenarios = ["Base Forecast", "Latest Estimate", "Optimistic", "Pessimistic", "What-If"];
const forecastStatuses = ["Draft", "Pending Approval", "Approved", "Active", "Locked", "Rejected", "Archived"];
const currencies = ["USD", "CAD", "EUR", "GBP", "JPY"];

function detectAppBasePath() {
  if (typeof window === "undefined") return "";
  return window.location.pathname === "/ERP" || window.location.pathname.startsWith("/ERP/") ? "/ERP" : "";
}

const configuredApiBase = import.meta.env.VITE_API_BASE_URL;
const API_BASE = configuredApiBase ? configuredApiBase.replace(/\/$/, "") : detectAppBasePath();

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

async function getJson(path) {
  const response = await fetch(apiUrl(path), { headers: { Accept: "application/json", ...erpAuthHeaders() } });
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

function defaultForecastVersionForm(record = {}) {
  return {
    forecast_version_code: record.forecast_version_code ?? `FCST-${todayIso().slice(0, 4)}-BASE`,
    forecast_version_name: record.forecast_version_name ?? `${todayIso().slice(0, 4)} Base Forecast`,
    fiscal_year: record.fiscal_year ?? todayIso().slice(0, 4),
    scenario: record.scenario ?? "Base Forecast",
    forecast_cycle: record.forecast_cycle ?? "Q1",
    baseline_budget_version_id: record.baseline_budget_version_id ?? "",
    baseline_budget_version_code: record.baseline_budget_version_code ?? "",
    currency: record.currency ?? "USD",
    description: record.description ?? "",
    actor: readLocalStorage("erpUser", "forecast.manager@example.com"),
    rejection_reason: "",
  };
}

function defaultForecastLineForm(record = {}, versions = []) {
  const draftVersion = versions.find((version) => version.status === "Draft") ?? versions[0] ?? {};
  return {
    forecast_version_id: record.forecast_version_id ?? draftVersion.forecast_version_id ?? "",
    forecast_version_code: record.forecast_version_code ?? draftVersion.forecast_version_code ?? "",
    period_id: record.period_id ?? "",
    account_code: record.account_code ?? "",
    department: record.department ?? "",
    project: record.project ?? "",
    forecast_amount: record.forecast_amount ?? "0.00",
    currency: record.currency ?? draftVersion.currency ?? "USD",
    driver_name: record.driver_name ?? "",
    driver_value: record.driver_value ?? "",
    driver_rate: record.driver_rate ?? "",
    assumption_id: record.assumption_id ?? "",
    memo: record.memo ?? "",
    actor: readLocalStorage("erpUser", "forecast.manager@example.com"),
    void_reason: "",
  };
}

function defaultForecastAssumptionForm(record = {}, versions = []) {
  const draftVersion = versions.find((version) => version.status === "Draft") ?? versions[0] ?? {};
  return {
    forecast_version_id: record.forecast_version_id ?? draftVersion.forecast_version_id ?? "",
    forecast_version_code: record.forecast_version_code ?? draftVersion.forecast_version_code ?? "",
    assumption_code: record.assumption_code ?? "RUN-RATE",
    assumption_name: record.assumption_name ?? "Run rate",
    assumption_type: record.assumption_type ?? "Driver",
    assumption_value: record.assumption_value ?? "0.00",
    assumption_unit: record.assumption_unit ?? "",
    status: record.status ?? "Active",
    memo: record.memo ?? "",
    actor: readLocalStorage("erpUser", "forecast.manager@example.com"),
  };
}

function defaultForecastVsBudgetActualFilters() {
  return {
    fiscal_year: todayIso().slice(0, 4),
    period_id: "",
    forecast_version_code: "",
    budget_version_code: "",
    scenario: "",
    forecast_cycle: "",
    account_code: "",
    account_type: "",
    department: "",
    project: "",
    currency: "",
    include_zero_budget: false,
    include_zero_forecast: false,
    include_zero_actual: true,
    variance_threshold_percent: "",
  };
}

const emptyForecastVsBudgetActualReport = {
  rows: [],
  row_count: 0,
  account_count: 0,
  total_budget_amount: "0.00",
  total_forecast_amount: "0.00",
  total_actual_amount: "0.00",
  total_forecast_vs_budget_amount: "0.00",
  total_actual_vs_forecast_amount: "0.00",
  total_actual_vs_budget_amount: "0.00",
  favorable_variance_count: 0,
  unfavorable_variance_count: 0,
};

function forecastVersionRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return { actor: form.actor, rejection_reason: form.rejection_reason };
  }
  return {
    forecast_version_code: form.forecast_version_code,
    forecast_version_name: form.forecast_version_name,
    fiscal_year: form.fiscal_year,
    scenario: form.scenario,
    forecast_cycle: form.forecast_cycle,
    baseline_budget_version_id: form.baseline_budget_version_id,
    baseline_budget_version_code: form.baseline_budget_version_code,
    currency: form.currency,
    description: form.description,
    actor: form.actor,
  };
}

function forecastLineRequestBody(form, modal) {
  if (modal?.mode === "action") return { actor: form.actor, void_reason: form.void_reason };
  return {
    forecast_version_id: form.forecast_version_id,
    forecast_version_code: form.forecast_version_code,
    period_id: form.period_id,
    account_code: form.account_code,
    department: form.department,
    project: form.project,
    forecast_amount: form.forecast_amount,
    currency: form.currency,
    driver_name: form.driver_name,
    driver_value: form.driver_value,
    driver_rate: form.driver_rate,
    assumption_id: form.assumption_id,
    memo: form.memo,
    actor: form.actor,
  };
}

function forecastAssumptionRequestBody(form) {
  return {
    forecast_version_id: form.forecast_version_id,
    forecast_version_code: form.forecast_version_code,
    assumption_code: form.assumption_code,
    assumption_name: form.assumption_name,
    assumption_type: form.assumption_type,
    assumption_value: form.assumption_value,
    assumption_unit: form.assumption_unit,
    status: form.status,
    memo: form.memo,
    actor: form.actor,
  };
}

function forecastVsBudgetActualQuery(filters) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (typeof value === "boolean") {
      if (value) params.set(key, "true");
      return;
    }
    if (String(value || "").trim()) params.set(key, String(value).trim());
  });
  const query = params.toString();
  return query ? `?${query}` : "";
}

export function ForecastManagementPage({ onOpenFinancialReporting, onOpenGeneralLedger, onOpenFinancialClose }) {
  const [versions, setVersions] = useState([]);
  const [lines, setLines] = useState([]);
  const [assumptions, setAssumptions] = useState([]);
  const [budgetVersions, setBudgetVersions] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [periods, setPeriods] = useState([]);
  const [versionModal, setVersionModal] = useState(null);
  const [lineModal, setLineModal] = useState(null);
  const [assumptionModal, setAssumptionModal] = useState(null);
  const [versionForm, setVersionForm] = useState(() => defaultForecastVersionForm());
  const [lineForm, setLineForm] = useState(() => defaultForecastLineForm());
  const [assumptionForm, setAssumptionForm] = useState(() => defaultForecastAssumptionForm());
  const [versionPreview, setVersionPreview] = useState(null);
  const [linePreview, setLinePreview] = useState(null);
  const [assumptionPreview, setAssumptionPreview] = useState(null);
  const [versionErrors, setVersionErrors] = useState([]);
  const [lineErrors, setLineErrors] = useState([]);
  const [assumptionErrors, setAssumptionErrors] = useState([]);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [report, setReport] = useState(emptyForecastVsBudgetActualReport);
  const [reportFilters, setReportFilters] = useState(() => defaultForecastVsBudgetActualFilters());
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState("");
  const [message, setMessage] = useState("");

  const loadVersions = useCallback(async () => {
    const payload = await getJson("/api/erp/forecast/versions");
    setVersions(payload.forecast_versions ?? []);
  }, []);

  const loadLines = useCallback(async () => {
    const payload = await getJson("/api/erp/forecast/lines");
    setLines(payload.forecast_lines ?? []);
  }, []);

  const loadAssumptions = useCallback(async () => {
    const payload = await getJson("/api/erp/forecast/assumptions");
    setAssumptions(payload.forecast_assumptions ?? []);
  }, []);

  const loadBudgetVersions = useCallback(async () => {
    const payload = await getJson("/api/erp/budget/versions");
    setBudgetVersions(payload.budget_versions ?? []);
  }, []);

  const loadReferenceData = useCallback(async () => {
    const [accountsPayload, periodsPayload] = await Promise.all([
      getJson("/api/erp/gl/chart-of-accounts"),
      getJson("/api/erp/gl/fiscal-periods"),
    ]);
    setAccounts(accountsPayload.accounts ?? []);
    setPeriods(periodsPayload.periods ?? []);
  }, []);

  const fetchReport = useCallback(async (filters = reportFilters) => {
    setReportLoading(true);
    setReportError("");
    try {
      const payload = await getJson(`/api/erp/reports/forecast-vs-budget-actual${forecastVsBudgetActualQuery(filters)}`);
      setReport(payload);
    } catch (error) {
      const nextMessage = error instanceof Error ? error.message : "Forecast vs Budget/Actual unavailable";
      setReportError(nextMessage);
      setReport(emptyForecastVsBudgetActualReport);
    } finally {
      setReportLoading(false);
    }
  }, [reportFilters]);

  const refreshAll = useCallback(async () => {
    setLoading(true);
    try {
      await Promise.all([loadVersions(), loadLines(), loadAssumptions(), loadBudgetVersions(), loadReferenceData()]);
      await fetchReport(reportFilters);
      setVersionErrors([]);
      setLineErrors([]);
      setAssumptionErrors([]);
    } catch (error) {
      const nextMessage = error instanceof Error ? error.message : "Forecast Management unavailable";
      setMessage(nextMessage);
    } finally {
      setLoading(false);
    }
  }, [fetchReport, loadAssumptions, loadBudgetVersions, loadLines, loadReferenceData, loadVersions, reportFilters]);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const draftVersions = useMemo(() => versions.filter((version) => version.status === "Draft"), [versions]);
  const activeVersions = useMemo(() => versions.filter((version) => version.status === "Active"), [versions]);
  const totalForecast = useMemo(
    () => versions.reduce((total, version) => total + Number(version.total_forecast_amount || 0), 0),
    [versions],
  );

  function resetVersionModal() {
    setVersionModal(null);
    setVersionForm(defaultForecastVersionForm());
    setVersionPreview(null);
    setVersionErrors([]);
  }

  function resetLineModal() {
    setLineModal(null);
    setLineForm(defaultForecastLineForm({}, versions));
    setLinePreview(null);
    setLineErrors([]);
  }

  function resetAssumptionModal() {
    setAssumptionModal(null);
    setAssumptionForm(defaultForecastAssumptionForm({}, versions));
    setAssumptionPreview(null);
    setAssumptionErrors([]);
  }

  function openVersionCreate() {
    setVersionModal({ mode: "create", title: "Create Forecast Version" });
    setVersionForm(defaultForecastVersionForm());
    setVersionPreview(null);
    setVersionErrors([]);
  }

  function openVersionEdit(version) {
    setVersionModal({ mode: "edit", title: "Edit Forecast Version", version });
    setVersionForm(defaultForecastVersionForm(version));
    setVersionPreview(null);
    setVersionErrors([]);
  }

  function openVersionAction(version, action) {
    setVersionModal({ mode: "action", title: `${actionLabel(action)} Forecast Version`, version, action });
    setVersionForm(defaultForecastVersionForm(version));
    setVersionPreview(null);
    setVersionErrors([]);
  }

  function openLineCreate() {
    setLineModal({ mode: "create", title: "Create Forecast Line" });
    setLineForm(defaultForecastLineForm({}, versions));
    setLinePreview(null);
    setLineErrors([]);
  }

  function openLineEdit(line) {
    setLineModal({ mode: "edit", title: "Edit Forecast Line", line });
    setLineForm(defaultForecastLineForm(line, versions));
    setLinePreview(null);
    setLineErrors([]);
  }

  function openLineAction(line, action) {
    setLineModal({ mode: "action", title: `${actionLabel(action)} Forecast Line`, line, action });
    setLineForm(defaultForecastLineForm(line, versions));
    setLinePreview(null);
    setLineErrors([]);
  }

  function openAssumptionCreate() {
    setAssumptionModal({ mode: "create", title: "Create Forecast Assumption" });
    setAssumptionForm(defaultForecastAssumptionForm({}, versions));
    setAssumptionPreview(null);
    setAssumptionErrors([]);
  }

  function openAssumptionEdit(assumption) {
    setAssumptionModal({ mode: "edit", title: "Edit Forecast Assumption", assumption });
    setAssumptionForm(defaultForecastAssumptionForm(assumption, versions));
    setAssumptionPreview(null);
    setAssumptionErrors([]);
  }

  function updateVersionForm(field, value) {
    setVersionForm((current) => ({ ...current, [field]: value }));
    setVersionPreview(null);
    setVersionErrors([]);
  }

  function updateLineForm(field, value) {
    setLineForm((current) => {
      if (field === "forecast_version_id") {
        const selected = versions.find((version) => version.forecast_version_id === value);
        return {
          ...current,
          forecast_version_id: value,
          forecast_version_code: selected?.forecast_version_code ?? "",
          currency: selected?.currency ?? current.currency,
        };
      }
      return { ...current, [field]: value };
    });
    setLinePreview(null);
    setLineErrors([]);
  }

  function updateAssumptionForm(field, value) {
    setAssumptionForm((current) => {
      if (field === "forecast_version_id") {
        const selected = versions.find((version) => version.forecast_version_id === value);
        return {
          ...current,
          forecast_version_id: value,
          forecast_version_code: selected?.forecast_version_code ?? "",
        };
      }
      return { ...current, [field]: value };
    });
    setAssumptionPreview(null);
    setAssumptionErrors([]);
  }

  function updateReportFilter(field, value) {
    setReportFilters((current) => ({ ...current, [field]: value }));
  }

  function resetReportFilters() {
    const nextFilters = defaultForecastVsBudgetActualFilters();
    setReportFilters(nextFilters);
    fetchReport(nextFilters);
  }

  function versionPath(phase) {
    const base = "/api/erp/forecast/versions";
    if (versionModal?.mode === "edit") return `${base}/${versionModal.version.forecast_version_id}/${phase}`;
    if (versionModal?.mode === "action") return `${base}/${versionModal.version.forecast_version_id}/${versionModal.action}/${phase}`;
    return `${base}/${phase}`;
  }

  function linePath(phase) {
    const base = "/api/erp/forecast/lines";
    if (lineModal?.mode === "edit") return `${base}/${lineModal.line.forecast_line_id}/${phase}`;
    if (lineModal?.mode === "action") return `${base}/${lineModal.line.forecast_line_id}/${lineModal.action}/${phase}`;
    return `${base}/${phase}`;
  }

  function assumptionPath(phase) {
    const base = "/api/erp/forecast/assumptions";
    if (assumptionModal?.mode === "edit") return `${base}/${assumptionModal.assumption.forecast_assumption_id}/${phase}`;
    return `${base}/${phase}`;
  }

  async function postWorkflow(path, body, confirm = false) {
    const response = await fetch(apiUrl(path), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(body),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const error = new Error(errors[0]?.message || `HTTP ${response.status}`);
      error.payload = payload;
      throw error;
    }
    return payload;
  }

  async function previewVersion() {
    if (!versionModal) return;
    setBusy(true);
    setVersionErrors([]);
    try {
      const payload = await postWorkflow(versionPath("preview"), forecastVersionRequestBody(versionForm, versionModal));
      setVersionPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setVersionErrors(errors);
      setMessage(errors.length ? "Forecast version validation needs attention" : "Forecast version preview ready");
    } catch (error) {
      const errors = validationErrorsFromPayload(error.payload);
      setVersionErrors(errors.length ? errors : [{ field: "workflow", code: "preview_failed", message: error.message }]);
    } finally {
      setBusy(false);
    }
  }

  async function commitVersion() {
    if (!versionModal || !versionPreview?.validation?.valid) return;
    setBusy(true);
    try {
      await postWorkflow(versionPath("commit"), forecastVersionRequestBody(versionForm, versionModal), true);
      resetVersionModal();
      await Promise.all([loadVersions(), loadLines(), loadAssumptions()]);
      await fetchReport(reportFilters);
      setMessage("Forecast version committed");
    } catch (error) {
      const errors = validationErrorsFromPayload(error.payload);
      setVersionErrors(errors.length ? errors : [{ field: "workflow", code: "commit_failed", message: error.message }]);
    } finally {
      setBusy(false);
    }
  }

  async function previewLine() {
    if (!lineModal) return;
    setBusy(true);
    setLineErrors([]);
    try {
      const payload = await postWorkflow(linePath("preview"), forecastLineRequestBody(lineForm, lineModal));
      setLinePreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setLineErrors(errors);
      setMessage(errors.length ? "Forecast line validation needs attention" : "Forecast line preview ready");
    } catch (error) {
      const errors = validationErrorsFromPayload(error.payload);
      setLineErrors(errors.length ? errors : [{ field: "workflow", code: "preview_failed", message: error.message }]);
    } finally {
      setBusy(false);
    }
  }

  async function commitLine() {
    if (!lineModal || !linePreview?.validation?.valid) return;
    setBusy(true);
    try {
      await postWorkflow(linePath("commit"), forecastLineRequestBody(lineForm, lineModal), true);
      resetLineModal();
      await Promise.all([loadVersions(), loadLines()]);
      await fetchReport(reportFilters);
      setMessage("Forecast line committed");
    } catch (error) {
      const errors = validationErrorsFromPayload(error.payload);
      setLineErrors(errors.length ? errors : [{ field: "workflow", code: "commit_failed", message: error.message }]);
    } finally {
      setBusy(false);
    }
  }

  async function previewAssumption() {
    if (!assumptionModal) return;
    setBusy(true);
    setAssumptionErrors([]);
    try {
      const payload = await postWorkflow(assumptionPath("preview"), forecastAssumptionRequestBody(assumptionForm));
      setAssumptionPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setAssumptionErrors(errors);
      setMessage(errors.length ? "Forecast assumption validation needs attention" : "Forecast assumption preview ready");
    } catch (error) {
      const errors = validationErrorsFromPayload(error.payload);
      setAssumptionErrors(errors.length ? errors : [{ field: "workflow", code: "preview_failed", message: error.message }]);
    } finally {
      setBusy(false);
    }
  }

  async function commitAssumption() {
    if (!assumptionModal || !assumptionPreview?.validation?.valid) return;
    setBusy(true);
    try {
      await postWorkflow(assumptionPath("commit"), forecastAssumptionRequestBody(assumptionForm), true);
      resetAssumptionModal();
      await Promise.all([loadVersions(), loadAssumptions()]);
      setMessage("Forecast assumption committed");
    } catch (error) {
      const errors = validationErrorsFromPayload(error.payload);
      setAssumptionErrors(errors.length ? errors : [{ field: "workflow", code: "commit_failed", message: error.message }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <section className="status-strip compact" aria-label="Forecast Management status">
        <Metric label="Versions" value={formatNumber(versions.length)} tone="teal" />
        <Metric label="Draft" value={formatNumber(draftVersions.length)} tone="amber" />
        <Metric label="Active" value={formatNumber(activeVersions.length)} tone="green" />
        <Metric label="Lines" value={formatNumber(lines.length)} tone="violet" />
        <Metric label="Assumptions" value={formatNumber(assumptions.length)} tone="amber" />
        <Metric label="Forecast" value={formatMoney(totalForecast)} tone="green" />
        <Metric label="Actual vs fcst" value={formatMoney(report.total_actual_vs_forecast_amount)} tone={Number(report.total_actual_vs_forecast_amount || 0) <= 0 ? "green" : "red"} />
      </section>

      {message && <StatusNotice title="Forecast Management" message={message} />}

      <section className="content-grid">
        <Panel title="Forecast Versions" meta={loading ? "loading" : `${versions.length} versions`} wide>
          <div className="module-intro module-intro-actions">
            <p>Govern planning scenarios with Draft, approval, activation, lock, and archive controls before Forecast vs Budget/Actual reporting.</p>
            <div className="table-actions">
              <button className="control-button compact" disabled={loading} onClick={refreshAll} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={busy} onClick={openVersionCreate} type="button">
                <Plus size={16} />
                <span>Create Version</span>
              </button>
            </div>
          </div>
          {versionErrors.length > 0 && !versionModal && <ValidationErrors errors={versionErrors} />}
          {versions.length ? (
            <ForecastVersionsTable busy={busy} onAction={openVersionAction} onEdit={openVersionEdit} versions={versions} />
          ) : (
            <div className="empty-state tall">No forecast versions exist yet. Create a Draft version before entering forecast lines.</div>
          )}
        </Panel>

        <Panel title="Planning Controls" meta="ERP-12 active">
          <ReadinessCards
            cards={[
              ["Scenarios", "Base/Latest", "Optimistic, Pessimistic, and What-If remain documented future scenarios."],
              ["Activation", "Controlled", "Only one Active version is allowed per fiscal year, scenario, cycle, and currency."],
              ["Basis", "Budget + GL", "Forecast vs Budget/Actual uses active or selected budgets and Posted journals only."],
            ]}
          />
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Forecast Lines" meta={`${lines.length} lines`} wide>
          <div className="module-intro module-intro-actions">
            <p>Enter period/account forecast amounts against Active posting accounts and fiscal periods while the version is Draft.</p>
            <div className="table-actions">
              <button className="control-button compact" disabled={loading} onClick={loadLines} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={busy || draftVersions.length === 0} onClick={openLineCreate} type="button">
                <Plus size={16} />
                <span>Create Line</span>
              </button>
            </div>
          </div>
          {lineErrors.length > 0 && !lineModal && <ValidationErrors errors={lineErrors} />}
          {lines.length ? (
            <ForecastLinesTable busy={busy} lines={lines} onAction={openLineAction} onEdit={openLineEdit} versions={versions} />
          ) : (
            <div className="empty-state tall">No forecast lines exist yet. Draft forecast versions accept account and period planning amounts.</div>
          )}
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Forecast Assumptions" meta={`${assumptions.length} assumptions`} wide>
          <div className="module-intro module-intro-actions">
            <p>Maintain driver and planning assumptions that can be referenced by Draft forecast lines.</p>
            <div className="table-actions">
              <button className="control-button compact" disabled={loading} onClick={loadAssumptions} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={busy || draftVersions.length === 0} onClick={openAssumptionCreate} type="button">
                <Plus size={16} />
                <span>Create Assumption</span>
              </button>
            </div>
          </div>
          {assumptionErrors.length > 0 && !assumptionModal && <ValidationErrors errors={assumptionErrors} />}
          {assumptions.length ? (
            <ForecastAssumptionsTable assumptions={assumptions} busy={busy} onEdit={openAssumptionEdit} versions={versions} />
          ) : (
            <div className="empty-state tall">No forecast assumptions exist yet. Draft forecast versions can store driver assumptions for later line entry.</div>
          )}
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Forecast vs Budget/Actual" meta={reportLoading ? "loading" : `${report.row_count ?? 0} rows`} wide>
          <div className="module-intro module-intro-actions">
            <p>Compare active or selected forecast lines to Posted GL actuals with variance status by account, period, department, and project.</p>
            <div className="table-actions">
              <button className="control-button compact" onClick={onOpenGeneralLedger} type="button">
                <ClipboardList size={16} />
                <span>Open GL</span>
              </button>
              <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
                <ShieldCheck size={16} />
                <span>Close View</span>
              </button>
              <button className="control-button compact primary" disabled={reportLoading} onClick={() => fetchReport(reportFilters)} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <ForecastReportFilters
            accounts={accounts}
            filters={reportFilters}
            onChange={updateReportFilter}
            onReset={resetReportFilters}
            periods={periods}
            budgetVersions={budgetVersions}
            versions={versions}
          />
          {reportError && <ValidationErrors errors={[{ field: "forecast_vs_budget_actual", code: "load_failed", message: reportError }]} />}
          <div className="status-strip compact" aria-label="Forecast vs Budget/Actual totals">
            <Metric label="Budget" value={formatMoney(report.total_budget_amount)} tone="amber" />
            <Metric label="Forecast" value={formatMoney(report.total_forecast_amount)} tone="green" />
            <Metric label="Actual" value={formatMoney(report.total_actual_amount)} tone="teal" />
            <Metric label="Fcst vs budget" value={formatMoney(report.total_forecast_vs_budget_amount)} tone="violet" />
            <Metric label="Actual vs fcst" value={formatMoney(report.total_actual_vs_forecast_amount)} tone={Number(report.total_actual_vs_forecast_amount || 0) <= 0 ? "green" : "red"} />
            <Metric label="Favorable" value={formatNumber(report.favorable_variance_count)} tone="green" />
            <Metric label="Unfavorable" value={formatNumber(report.unfavorable_variance_count)} tone="red" />
          </div>

          {report.rows?.length ? (
            <ForecastVsBudgetActualTable rows={report.rows} />
          ) : (
            <div className="empty-state tall">No Forecast vs Budget/Actual rows match the current filters. Active forecast versions and Posted GL actuals will appear here.</div>
          )}
          <div className="module-intro">
            <p>
              Financial Reporting can read the same Forecast vs Budget/Actual API; this page owns forecast setup and report controls.
              <button className="text-link-button" onClick={onOpenFinancialReporting} type="button">Open Financial Reporting</button>
            </p>
          </div>
        </Panel>
      </section>

      {versionModal && (
        <ForecastVersionModal
          busy={busy}
          errors={versionErrors}
          form={versionForm}
          modal={versionModal}
          onClose={resetVersionModal}
          onCommit={commitVersion}
          onFormChange={updateVersionForm}
          onPreview={previewVersion}
          preview={versionPreview}
          budgetVersions={budgetVersions}
        />
      )}
      {lineModal && (
        <ForecastLineModal
          accounts={accounts}
          busy={busy}
          errors={lineErrors}
          form={lineForm}
          modal={lineModal}
          onClose={resetLineModal}
          onCommit={commitLine}
          onFormChange={updateLineForm}
          onPreview={previewLine}
          periods={periods}
          preview={linePreview}
          versions={versions}
          assumptions={assumptions}
        />
      )}
      {assumptionModal && (
        <ForecastAssumptionModal
          busy={busy}
          errors={assumptionErrors}
          form={assumptionForm}
          modal={assumptionModal}
          onClose={resetAssumptionModal}
          onCommit={commitAssumption}
          onFormChange={updateAssumptionForm}
          onPreview={previewAssumption}
          preview={assumptionPreview}
          versions={versions}
        />
      )}
    </>
  );
}
function ForecastVersionsTable({ busy, versions, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Version</th>
            <th>Year</th>
            <th>Scenario</th>
            <th>Cycle</th>
            <th>Currency</th>
            <th>Baseline</th>
            <th>Forecast</th>
            <th>Lines</th>
            <th>Assumptions</th>
            <th>Status</th>
            <th>Approval</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {versions.map((version) => (
            <tr key={version.forecast_version_id}>
              <td>
                <div className="stacked-cell">
                  <span>{version.forecast_version_code}</span>
                  <small>{version.forecast_version_name}</small>
                </div>
              </td>
              <td>{version.fiscal_year}</td>
              <td>{version.scenario}</td>
              <td>{version.forecast_cycle}</td>
              <td>{version.currency}</td>
              <td>{version.baseline_budget_version_code || "None"}</td>
              <td>{formatMoney(version.total_forecast_amount)}</td>
              <td>{formatNumber(version.line_count)}</td>
              <td>{formatNumber(version.assumption_count)}</td>
              <td><StatusBadge status={version.status} /></td>
              <td>{version.approval_status}</td>
              <td>
                <div className="row-actions">
                  <button className="icon-button" disabled={busy || version.status !== "Draft"} onClick={() => onEdit(version)} title="Edit forecast version" type="button">
                    <Edit3 size={15} />
                  </button>
                  {forecastVersionActions(version).map(({ action, icon: Icon, label }) => (
                    <button className="icon-button" disabled={busy} key={action} onClick={() => onAction(version, action)} title={label} type="button">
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

function ForecastLinesTable({ busy, lines, onAction, onEdit, versions }) {
  const versionsById = new Map(versions.map((version) => [version.forecast_version_id, version]));
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Version</th>
            <th>Period</th>
            <th>Account</th>
            <th>Department</th>
            <th>Project</th>
            <th>Forecast</th>
            <th>Driver</th>
            <th>Assumption</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {lines.map((line) => {
            const version = versionsById.get(line.forecast_version_id);
            const editable = version?.status === "Draft" && line.line_status === "Active";
            return (
              <tr key={line.forecast_line_id}>
                <td>{line.forecast_version_code}</td>
                <td>{line.period_number || line.period_id}</td>
                <td>
                  <div className="stacked-cell">
                    <span>{line.account_code}</span>
                    <small>{line.account_name}</small>
                  </div>
                </td>
                <td>{line.department || "None"}</td>
                <td>{line.project || "None"}</td>
                <td>{formatMoney(line.forecast_amount)}</td>
                <td>{line.driver_name ? `${line.driver_name}: ${line.driver_value || "0"} x ${line.driver_rate || "0"}` : "Manual"}</td>
                <td>{line.assumption_id || "None"}</td>
                <td><StatusBadge status={line.line_status} /></td>
                <td>
                  <div className="row-actions">
                    <button className="icon-button" disabled={busy || !editable} onClick={() => onEdit(line)} title="Edit forecast line" type="button">
                      <Edit3 size={15} />
                    </button>
                    <button className="icon-button" disabled={busy || !editable} onClick={() => onAction(line, "void")} title="Void forecast line" type="button">
                      <Archive size={15} />
                    </button>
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

function ForecastAssumptionsTable({ assumptions, busy, onEdit, versions }) {
  const versionsById = new Map(versions.map((version) => [version.forecast_version_id, version]));
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Version</th>
            <th>Assumption</th>
            <th>Type</th>
            <th>Value</th>
            <th>Status</th>
            <th>Memo</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {assumptions.map((assumption) => {
            const version = versionsById.get(assumption.forecast_version_id);
            const editable = version?.status === "Draft";
            return (
              <tr key={assumption.forecast_assumption_id}>
                <td>{assumption.forecast_version_code}</td>
                <td>
                  <div className="stacked-cell">
                    <span>{assumption.assumption_code}</span>
                    <small>{assumption.assumption_name}</small>
                  </div>
                </td>
                <td>{assumption.assumption_type}</td>
                <td>{[assumption.assumption_value, assumption.assumption_unit].filter(Boolean).join(" ")}</td>
                <td><StatusBadge status={assumption.status} /></td>
                <td>{assumption.memo || "None"}</td>
                <td>
                  <button className="icon-button" disabled={busy || !editable} onClick={() => onEdit(assumption)} title="Edit forecast assumption" type="button">
                    <Edit3 size={15} />
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function ForecastReportFilters({ accounts, budgetVersions, filters, onChange, onReset, periods, versions }) {
  const postingAccounts = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  return (
    <div className="filter-bar">
      <label>
        <span>Fiscal year</span>
        <input onChange={(event) => onChange("fiscal_year", event.target.value)} value={filters.fiscal_year} />
      </label>
      <label>
        <span>Forecast version</span>
        <select onChange={(event) => onChange("forecast_version_code", event.target.value)} value={filters.forecast_version_code}>
          <option value="">Active versions</option>
          {versions.map((version) => (
            <option key={version.forecast_version_id} value={version.forecast_version_code}>{version.forecast_version_code}</option>
          ))}
        </select>
      </label>
      <label>
        <span>Budget version</span>
        <select onChange={(event) => onChange("budget_version_code", event.target.value)} value={filters.budget_version_code}>
          <option value="">Baseline or active</option>
          {budgetVersions.map((version) => (
            <option key={version.budget_version_id} value={version.budget_version_code}>{version.budget_version_code}</option>
          ))}
        </select>
      </label>
      <label>
        <span>Scenario</span>
        <select onChange={(event) => onChange("scenario", event.target.value)} value={filters.scenario}>
          <option value="">All scenarios</option>
          {forecastScenarios.map((scenario) => <option key={scenario} value={scenario}>{scenario}</option>)}
        </select>
      </label>
      <label>
        <span>Cycle</span>
        <input onChange={(event) => onChange("forecast_cycle", event.target.value)} value={filters.forecast_cycle} />
      </label>
      <label>
        <span>Period</span>
        <select onChange={(event) => onChange("period_id", event.target.value)} value={filters.period_id}>
          <option value="">All periods</option>
          {periods.map((period) => (
            <option key={period.period_id} value={period.period_id}>{period.period_name || period.period_id}</option>
          ))}
        </select>
      </label>
      <label>
        <span>Account</span>
        <select onChange={(event) => onChange("account_code", event.target.value)} value={filters.account_code}>
          <option value="">All accounts</option>
          {postingAccounts.map((account) => (
            <option key={account.account_id} value={account.account_code}>{account.account_code} - {account.account_name}</option>
          ))}
        </select>
      </label>
      <label>
        <span>Department</span>
        <input onChange={(event) => onChange("department", event.target.value)} value={filters.department} />
      </label>
      <label>
        <span>Project</span>
        <input onChange={(event) => onChange("project", event.target.value)} value={filters.project} />
      </label>
      <label className="checkbox-field">
        <input checked={filters.include_zero_budget} onChange={(event) => onChange("include_zero_budget", event.target.checked)} type="checkbox" />
        <span>Zero budget</span>
      </label>
      <label className="checkbox-field">
        <input checked={filters.include_zero_forecast} onChange={(event) => onChange("include_zero_forecast", event.target.checked)} type="checkbox" />
        <span>Zero forecast</span>
      </label>
      <label className="checkbox-field">
        <input checked={filters.include_zero_actual} onChange={(event) => onChange("include_zero_actual", event.target.checked)} type="checkbox" />
        <span>Zero actual</span>
      </label>
      <button className="control-button compact" onClick={onReset} type="button">
        <RefreshCw size={16} />
        <span>Reset</span>
      </button>
    </div>
  );
}

function ForecastVsBudgetActualTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Version</th>
            <th>Period</th>
            <th>Account</th>
            <th>Dimension</th>
            <th>Budget</th>
            <th>Forecast</th>
            <th>Actual</th>
            <th>Fcst vs budget</th>
            <th>Actual vs fcst</th>
            <th>Status</th>
            <th>Activity</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.forecast_version_id}-${row.period_id}-${row.account_code}-${row.department}-${row.project}`}>
              <td>{row.forecast_version_code}</td>
              <td>{row.period_number || row.period_id}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.account_code}</span>
                  <small>{row.account_name}</small>
                </div>
              </td>
              <td>{[row.department || "No department", row.project || "No project"].join(" / ")}</td>
              <td>{formatMoney(row.budget_amount)}</td>
              <td>{formatMoney(row.forecast_amount)}</td>
              <td>{formatMoney(row.actual_amount)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.forecast_vs_budget_amount)}</span>
                  <small>{row.forecast_vs_budget_percent}%</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.actual_vs_forecast_amount)}</span>
                  <small>{row.actual_vs_forecast_percent}%</small>
                </div>
              </td>
              <td><StatusBadge status={row.variance_status} /></td>
              <td>{formatNumber(row.actual_activity_count)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ForecastVersionModal({ budgetVersions, busy, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview }) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewVersion = preview?.preview?.forecast_version;
  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <ModalHeading onClose={onClose} title={modal.title} eyebrow="Forecast Versions" />
        {modal.mode === "action" ? (
          <div className="status-change-summary">
            <span>Requested action</span>
            <strong>{modal.version.forecast_version_code} {modal.action}</strong>
            <p>Forecast version actions are previewed before confirmed commit and audit append.</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} value={form.actor} />
            </label>
            {modal.action === "reject" && (
              <label className="form-field">
                <span>Rejection reason</span>
                <input onChange={(event) => onFormChange("rejection_reason", event.target.value)} value={form.rejection_reason} />
              </label>
            )}
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Version code</span>
              <input disabled={modal.mode === "edit"} onChange={(event) => onFormChange("forecast_version_code", event.target.value)} value={form.forecast_version_code} />
            </label>
            <label className="form-field">
              <span>Name</span>
              <input onChange={(event) => onFormChange("forecast_version_name", event.target.value)} value={form.forecast_version_name} />
            </label>
            <label className="form-field">
              <span>Fiscal year</span>
              <input onChange={(event) => onFormChange("fiscal_year", event.target.value)} value={form.fiscal_year} />
            </label>
            <label className="form-field">
              <span>Scenario</span>
              <select onChange={(event) => onFormChange("scenario", event.target.value)} value={form.scenario}>
                {forecastScenarios.map((scenario) => <option key={scenario} value={scenario}>{scenario}</option>)}
              </select>
            </label>
            <label className="form-field">
              <span>Forecast cycle</span>
              <input onChange={(event) => onFormChange("forecast_cycle", event.target.value)} value={form.forecast_cycle} />
            </label>
            <label className="form-field">
              <span>Baseline budget</span>
              <select onChange={(event) => onFormChange("baseline_budget_version_code", event.target.value)} value={form.baseline_budget_version_code}>
                <option value="">No baseline</option>
                {budgetVersions.map((version) => (
                  <option key={version.budget_version_id} value={version.budget_version_code}>{version.budget_version_code}</option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Currency</span>
              <select onChange={(event) => onFormChange("currency", event.target.value)} value={form.currency}>
                {currencies.map((currency) => <option key={currency} value={currency}>{currency}</option>)}
              </select>
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} value={form.actor} />
            </label>
            <label className="form-field span-2">
              <span>Description</span>
              <input onChange={(event) => onFormChange("description", event.target.value)} value={form.description} />
            </label>
          </div>
        )}
        <ValidationErrors errors={errors} />
        {previewVersion && (
          <PreviewSummary
            items={[
              ["Version", previewVersion.forecast_version_code],
              ["Status", preview.preview.status_before ? `${preview.preview.status_before} to ${preview.preview.status_after}` : preview.preview.status_after],
              ["Scenario", previewVersion.scenario],
              ["Cycle", previewVersion.forecast_cycle],
              ["Forecast", formatMoney(previewVersion.total_forecast_amount)],
            ]}
          />
        )}
        <WorkflowActions busy={busy} canCommit={canCommit} onClose={onClose} onCommit={onCommit} onPreview={onPreview} />
      </section>
    </div>
  );
}

function ForecastLineModal({ accounts, assumptions, busy, errors, form, modal, onClose, onCommit, onFormChange, onPreview, periods, preview, versions }) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewLine = preview?.preview?.forecast_line;
  const draftVersions = versions.filter((version) => version.status === "Draft");
  const postingAccounts = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  const activeAssumptions = assumptions.filter(
    (assumption) => assumption.status === "Active" && (!form.forecast_version_id || assumption.forecast_version_id === form.forecast_version_id),
  );
  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <ModalHeading onClose={onClose} title={modal.title} eyebrow="Forecast Lines" />
        {modal.mode === "action" ? (
          <div className="status-change-summary">
            <span>Requested action</span>
            <strong>{modal.line.account_code} {modal.action}</strong>
            <p>Voiding a forecast line keeps historical evidence and removes the line from active forecast totals.</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} value={form.actor} />
            </label>
            <label className="form-field">
              <span>Void reason</span>
              <input onChange={(event) => onFormChange("void_reason", event.target.value)} value={form.void_reason} />
            </label>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Forecast version</span>
              <select disabled={modal.mode === "edit"} onChange={(event) => onFormChange("forecast_version_id", event.target.value)} value={form.forecast_version_id}>
                <option value="">Select draft version</option>
                {draftVersions.map((version) => (
                  <option key={version.forecast_version_id} value={version.forecast_version_id}>{version.forecast_version_code}</option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Period</span>
              <select onChange={(event) => onFormChange("period_id", event.target.value)} value={form.period_id}>
                <option value="">Select period</option>
                {periods.map((period) => <option key={period.period_id} value={period.period_id}>{period.period_name || period.period_id}</option>)}
              </select>
            </label>
            <label className="form-field">
              <span>Account</span>
              <select onChange={(event) => onFormChange("account_code", event.target.value)} value={form.account_code}>
                <option value="">Select account</option>
                {postingAccounts.map((account) => <option key={account.account_id} value={account.account_code}>{account.account_code} - {account.account_name}</option>)}
              </select>
            </label>
            <label className="form-field">
              <span>Forecast amount</span>
              <input onChange={(event) => onFormChange("forecast_amount", event.target.value)} step="0.01" type="number" value={form.forecast_amount} />
            </label>
            <label className="form-field">
              <span>Currency</span>
              <select onChange={(event) => onFormChange("currency", event.target.value)} value={form.currency}>
                {currencies.map((currency) => <option key={currency} value={currency}>{currency}</option>)}
              </select>
            </label>
            <label className="form-field">
              <span>Department</span>
              <input onChange={(event) => onFormChange("department", event.target.value)} value={form.department} />
            </label>
            <label className="form-field">
              <span>Project</span>
              <input onChange={(event) => onFormChange("project", event.target.value)} value={form.project} />
            </label>
            <label className="form-field">
              <span>Driver</span>
              <input onChange={(event) => onFormChange("driver_name", event.target.value)} value={form.driver_name} />
            </label>
            <label className="form-field">
              <span>Driver value</span>
              <input onChange={(event) => onFormChange("driver_value", event.target.value)} step="0.01" type="number" value={form.driver_value} />
            </label>
            <label className="form-field">
              <span>Driver rate</span>
              <input onChange={(event) => onFormChange("driver_rate", event.target.value)} step="0.01" type="number" value={form.driver_rate} />
            </label>
            <label className="form-field">
              <span>Assumption</span>
              <select onChange={(event) => onFormChange("assumption_id", event.target.value)} value={form.assumption_id}>
                <option value="">No assumption</option>
                {activeAssumptions.map((assumption) => (
                  <option key={assumption.forecast_assumption_id} value={assumption.forecast_assumption_id}>
                    {assumption.forecast_version_code} - {assumption.assumption_code}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} value={form.actor} />
            </label>
            <label className="form-field span-2">
              <span>Memo</span>
              <input onChange={(event) => onFormChange("memo", event.target.value)} value={form.memo} />
            </label>
          </div>
        )}
        <ValidationErrors errors={errors} />
        {previewLine && (
          <PreviewSummary
            items={[
              ["Version", previewLine.forecast_version_code],
              ["Account", previewLine.account_code],
              ["Period", previewLine.period_number || previewLine.period_id],
              ["Forecast", formatMoney(previewLine.forecast_amount)],
            ]}
          />
        )}
        <WorkflowActions busy={busy} canCommit={canCommit} onClose={onClose} onCommit={onCommit} onPreview={onPreview} />
      </section>
    </div>
  );
}

function ForecastAssumptionModal({ busy, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview, versions }) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewAssumption = preview?.preview?.forecast_assumption;
  const draftVersions = versions.filter((version) => version.status === "Draft");
  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <ModalHeading onClose={onClose} title={modal.title} eyebrow="Forecast Assumptions" />
        <div className="form-grid">
          <label className="form-field">
            <span>Forecast version</span>
            <select disabled={modal.mode === "edit"} onChange={(event) => onFormChange("forecast_version_id", event.target.value)} value={form.forecast_version_id}>
              <option value="">Select draft version</option>
              {draftVersions.map((version) => (
                <option key={version.forecast_version_id} value={version.forecast_version_id}>{version.forecast_version_code}</option>
              ))}
            </select>
          </label>
          <label className="form-field">
            <span>Assumption code</span>
            <input onChange={(event) => onFormChange("assumption_code", event.target.value)} value={form.assumption_code} />
          </label>
          <label className="form-field">
            <span>Name</span>
            <input onChange={(event) => onFormChange("assumption_name", event.target.value)} value={form.assumption_name} />
          </label>
          <label className="form-field">
            <span>Type</span>
            <input onChange={(event) => onFormChange("assumption_type", event.target.value)} value={form.assumption_type} />
          </label>
          <label className="form-field">
            <span>Value</span>
            <input onChange={(event) => onFormChange("assumption_value", event.target.value)} step="0.01" type="number" value={form.assumption_value} />
          </label>
          <label className="form-field">
            <span>Unit</span>
            <input onChange={(event) => onFormChange("assumption_unit", event.target.value)} value={form.assumption_unit} />
          </label>
          <label className="form-field">
            <span>Status</span>
            <select onChange={(event) => onFormChange("status", event.target.value)} value={form.status}>
              <option value="Active">Active</option>
              <option value="Inactive">Inactive</option>
            </select>
          </label>
          <label className="form-field">
            <span>Actor</span>
            <input onChange={(event) => onFormChange("actor", event.target.value)} value={form.actor} />
          </label>
          <label className="form-field span-2">
            <span>Memo</span>
            <input onChange={(event) => onFormChange("memo", event.target.value)} value={form.memo} />
          </label>
        </div>
        <ValidationErrors errors={errors} />
        {previewAssumption && (
          <PreviewSummary
            items={[
              ["Version", previewAssumption.forecast_version_code],
              ["Assumption", previewAssumption.assumption_code],
              ["Value", [previewAssumption.assumption_value, previewAssumption.assumption_unit].filter(Boolean).join(" ")],
              ["Status", previewAssumption.status],
            ]}
          />
        )}
        <WorkflowActions busy={busy} canCommit={canCommit} onClose={onClose} onCommit={onCommit} onPreview={onPreview} />
      </section>
    </div>
  );
}

function forecastVersionActions(version) {
  if (version.status === "Draft") return [{ action: "submit", label: "Submit forecast version", icon: Play }];
  if (version.status === "Pending Approval") {
    return [
      { action: "approve", label: "Approve forecast version", icon: CheckCircle2 },
      { action: "reject", label: "Reject forecast version", icon: Ban },
    ];
  }
  if (version.status === "Approved") return [{ action: "activate", label: "Activate forecast version", icon: ShieldCheck }];
  if (version.status === "Active") {
    return [
      { action: "lock", label: "Lock forecast version", icon: Lock },
      { action: "archive", label: "Archive forecast version", icon: Archive },
    ];
  }
  if (version.status === "Locked") return [{ action: "archive", label: "Archive forecast version", icon: Archive }];
  return [];
}

function actionLabel(action) {
  return String(action || "").replace(/(^|-)([a-z])/g, (_match, prefix, char) => `${prefix ? " " : ""}${char.toUpperCase()}`);
}

function ModalHeading({ eyebrow, onClose, title }) {
  return (
    <div className="modal-heading">
      <div>
        <span>{eyebrow}</span>
        <h2>{title}</h2>
      </div>
      <button className="icon-button" onClick={onClose} title="Close" type="button">
        <X size={17} />
      </button>
    </div>
  );
}

function WorkflowActions({ busy, canCommit, onClose, onCommit, onPreview }) {
  return (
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
  );
}

function PreviewSummary({ items }) {
  return (
    <div className="preview-summary">
      {items.map(([label, value]) => (
        <div key={label}>
          <span>{label}</span>
          <strong>{value}</strong>
        </div>
      ))}
    </div>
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

function StatusBadge({ status }) {
  const token = String(status || "unknown")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return <span className={`status-badge ${token}`}>{status}</span>;
}

function Metric({ label, value, tone }) {
  return (
    <div className={`metric-card ${tone || "teal"}`}>
      <span>{label}</span>
      <strong>{value}</strong>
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

function StatusNotice({ title, message }) {
  return (
    <section className="status-notice teal">
      <strong>{title}</strong>
      <span>{message}</span>
    </section>
  );
}
