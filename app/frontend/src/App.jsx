import {
  Activity,
  AlertTriangle,
  Boxes,
  CheckCircle2,
  CircleDollarSign,
  ClipboardCheck,
  ClipboardList,
  Database,
  Factory,
  FileOutput,
  Gauge,
  HeartPulse,
  PackageSearch,
  Play,
  RefreshCw,
  ShieldCheck,
  UsersRound,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

function detectAppBasePath() {
  if (typeof window === "undefined") return "";
  return window.location.pathname === "/ERP" || window.location.pathname.startsWith("/ERP/")
    ? "/ERP"
    : "";
}

const configuredApiBase = import.meta.env.VITE_API_BASE_URL;
const API_BASE = configuredApiBase ? configuredApiBase.replace(/\/$/, "") : detectAppBasePath();

function apiUrl(path) {
  const cleanPath = `/${String(path || "").replace(/^\/+/, "")}`;
  if (/^https?:\/\//i.test(API_BASE)) {
    return `${API_BASE}${cleanPath}`;
  }
  const basePath = API_BASE || detectAppBasePath();
  const normalizedBase = basePath.replace(/\/+$/, "");
  if (!normalizedBase) return cleanPath;
  if (cleanPath === normalizedBase || cleanPath.startsWith(`${normalizedBase}/api/`)) {
    return cleanPath;
  }
  const withoutDuplicateBase = cleanPath.replace(new RegExp(`^${normalizedBase}/+`, "i"), "/");
  return `${normalizedBase}${withoutDuplicateBase}`;
}

const sectionRoutes = {
  "Simulator Dashboard": "/dashboard",
  Customers: "/customers",
  Vendors: "/vendors",
  Items: "/items",
  Inventory: "/inventory",
  "Production Orders": "/production-orders",
  Finance: "/finance",
  Procurement: "/procurement",
  Quality: "/quality",
  Exports: "/exports",
  "Simulator Health": "/health",
};

const routeToSection = Object.entries(sectionRoutes).reduce((acc, [section, route]) => {
  acc[route] = section;
  return acc;
}, {});

const portfolioLinks = [
  { label: "Home", href: "https://teemails.com" },
  { label: "ERP", href: "/ERP" },
  { label: "HR", href: "/HR" },
  { label: "Clinical", href: "/Clinical" },
  { label: "Monitor", href: "/Monitor" },
  { label: "Analytics", href: "/analytics" },
];

const navItems = [
  ["Simulator Dashboard", Gauge],
  ["Customers", UsersRound],
  ["Vendors", PackageSearch],
  ["Items", Boxes],
  ["Inventory", Boxes],
  ["Production Orders", Factory],
  ["Finance", CircleDollarSign],
  ["Procurement", PackageSearch],
  ["Quality", ClipboardCheck],
  ["Exports", FileOutput],
  ["Simulator Health", HeartPulse],
];

const emptySummary = {
  status: "empty",
  version: "0.1.0",
  build_sha: "local",
  environment: "local",
  row_counts: { netsuite: {}, sap_hana: {} },
  top_tables: [],
  generation_run: null,
  validation: { status: "unknown", issue_count: 0, checked_at: "" },
  exports: { batch_count: 0, latest_batch_id: "", latest_generated_at: "", latest_total_row_count: 0 },
  domains: {
    finance: { invoice_count: 0, invoice_revenue: 0, open_ap_exposure: 0 },
    inventory: { movement_count: 0, movement_valuation: 0, quality_hold_movements: 0 },
    manufacturing: { production_order_count: 0, completed_order_count: 0, completion_rate: 0 },
    quality: { nonconformance_count: 0, estimated_quality_cost: 0 },
    vendors: { vendor_count: 0, high_risk_count: 0 },
    customers: { customer_count: 0 },
  },
};

const emptyGeneratorStatus = {
  status: "idle",
  is_running: false,
  mode: "manual",
  current_run_id: "",
  last_run: null,
  last_validation: { status: "unknown", issue_count: 0, checked_at: "", issues: [] },
  message: "No generation cycle is currently running.",
};

const sampleConfig = {
  Customers: [
    ["Customers", "netsuite", "customers", ["customer_id", "customer_name", "customer_type", "market_segment", "credit_limit"]],
    ["Sales Orders", "netsuite", "sales_orders", ["sales_order_id", "customer_id", "sales_order_status", "backorder_flag", "total_amount"]],
  ],
  Vendors: [
    ["Vendors", "netsuite", "vendors", ["vendor_id", "vendor_name", "vendor_category", "risk_tier", "qualified_supplier_status"]],
    ["Purchase Orders", "netsuite", "purchase_orders", ["purchase_order_id", "vendor_id", "po_status", "total_amount", "receipt_plant_id"]],
  ],
  Items: [
    ["Material Master", "sap", "material_master", ["material_id", "material_number", "material_description", "material_type", "product_family"]],
    ["Material Costs", "sap", "material_cost_records", ["material_cost_record_id", "material_id", "plant_id", "standard_cost", "actual_cost"]],
  ],
  Inventory: [
    ["Inventory Movements", "sap", "inventory_movements", ["inventory_movement_id", "movement_type", "plant_id", "material_id", "quantity", "valuation_amount"]],
    ["Batches", "sap", "batches_lots", ["batch_id", "material_id", "plant_id", "batch_status", "release_status"]],
  ],
  "Production Orders": [
    ["Production Orders", "sap", "production_orders", ["production_order_id", "plant_id", "material_id", "order_status", "planned_quantity", "actual_good_quantity"]],
    ["Site Status", "sap", "site_operations_status", ["plant_id", "production_capacity_percent", "open_production_orders", "open_quality_events", "status_summary"]],
  ],
  Finance: [
    ["Invoices", "netsuite", "invoices", ["invoice_id", "customer_id", "invoice_status", "subtotal_amount", "total_amount"]],
    ["GL Lines", "netsuite", "transaction_lines", ["transaction_id", "account_id", "debit_amount", "credit_amount", "memo"]],
  ],
  Procurement: [
    ["Purchase Orders", "netsuite", "purchase_orders", ["purchase_order_id", "vendor_id", "po_status", "total_amount", "receipt_plant_id"]],
    ["Vendor Bills", "netsuite", "vendor_bills", ["vendor_bill_id", "vendor_id", "purchase_order_id", "bill_status", "amount_remaining"]],
  ],
  Quality: [
    ["Nonconformance Events", "sap", "nonconformance_events", ["event_number", "plant_id", "event_type", "severity", "event_status", "estimated_quality_cost"]],
    ["Inspection Lots", "sap", "inspection_lots", ["inspection_lot_id", "material_id", "batch_id", "inspection_status", "usage_decision"]],
  ],
};

async function getJson(path) {
  const response = await fetch(apiUrl(path), { headers: { Accept: "application/json" } });
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  return response.json();
}

function sumCounts(counts) {
  return Object.values(counts ?? {}).reduce((sourceSum, tables) => {
    return sourceSum + Object.values(tables ?? {}).reduce((sum, count) => sum + Number(count), 0);
  }, 0);
}

function formatNumber(value) {
  return Number(value ?? 0).toLocaleString();
}

function formatCurrency(value) {
  return Number(value ?? 0).toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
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

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

function appBasePath() {
  if (typeof window === "undefined") return "";
  return window.location.pathname === "/ERP" || window.location.pathname.startsWith("/ERP/")
    ? "/ERP"
    : "";
}

function routePathFromLocation() {
  if (typeof window === "undefined") return "/dashboard";
  const basePath = appBasePath();
  const { pathname } = window.location;
  if (basePath && (pathname === basePath || pathname.startsWith(`${basePath}/`))) {
    return pathname.slice(basePath.length) || "/";
  }
  return pathname || "/";
}

function sectionFromLocation() {
  const routePath = routePathFromLocation();
  if (routePath === "/") return "Simulator Dashboard";
  return routeToSection[routePath] ?? "Simulator Dashboard";
}

function urlForSection(section) {
  return `${appBasePath()}${sectionRoutes[section] ?? sectionRoutes["Simulator Dashboard"]}`;
}

function domainSummaryKey(section) {
  const keys = {
    Customers: "customers",
    Vendors: "vendors",
    Items: "inventory",
    Inventory: "inventory",
    "Production Orders": "manufacturing",
    Finance: "finance",
    Procurement: "vendors",
    Quality: "quality",
  };
  return keys[section] ?? section.toLowerCase();
}

function deferHydration(callback) {
  if (typeof window === "undefined") {
    callback();
    return;
  }
  window.setTimeout(callback, 0);
}

function App() {
  const [active, setActive] = useState(() => sectionFromLocation());
  const [summary, setSummary] = useState(emptySummary);
  const [runs, setRuns] = useState([]);
  const [freshness, setFreshness] = useState([]);
  const [validation, setValidation] = useState({ status: "unknown", issue_count: 0, issues: [] });
  const [generatorStatus, setGeneratorStatus] = useState(emptyGeneratorStatus);
  const [generationLogs, setGenerationLogs] = useState([]);
  const [exports, setExports] = useState([]);
  const [exportFiles, setExportFiles] = useState([]);
  const [samples, setSamples] = useState({});
  const [message, setMessage] = useState("Simulator idle");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const syncRoute = () => setActive(sectionFromLocation());
    window.addEventListener("popstate", syncRoute);
    return () => window.removeEventListener("popstate", syncRoute);
  }, []);

  useEffect(() => {
    if (routePathFromLocation() === "/") {
      window.history.replaceState({}, "", urlForSection("Simulator Dashboard"));
    }
  }, []);

  const loadDashboardDetails = useCallback(async () => {
    const [runsResult, logsResult, validationResult, exportsResult, filesResult] = await Promise.allSettled([
      getJson("/api/generation/runs?limit=5"),
      getJson("/api/generation/logs?limit=8"),
      getJson("/api/validation/results"),
      getJson("/api/exports/batches"),
      getJson("/api/exports/files"),
    ]);

    if (runsResult.status === "fulfilled") setRuns(runsResult.value);
    if (logsResult.status === "fulfilled") setGenerationLogs(logsResult.value);
    if (validationResult.status === "fulfilled") setValidation(validationResult.value);
    if (exportsResult.status === "fulfilled") setExports(exportsResult.value);
    if (filesResult.status === "fulfilled") setExportFiles(filesResult.value);
  }, []);

  const loadSamplesForSection = useCallback(async (section) => {
    const sectionSamples = sampleConfig[section];
    if (!sectionSamples) return;
    const samplePayload = await Promise.all(
      sectionSamples.map(([label, source, entity]) =>
        getJson(`/api/samples/${source}/${entity}?limit=8`).then((payload) => ({
          label,
          rows: payload.rows,
        })),
      ),
    );
    setSamples((current) => ({ ...current, ...normalizeRows(samplePayload) }));
  }, []);

  const refreshAll = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [summaryPayload, statusPayload, freshnessPayload] = await Promise.all([
          getJson("/api/dashboard/summary"),
          getJson("/api/generation/status"),
          getJson("/api/monitoring/source-freshness"),
        ]);

      setSummary(summaryPayload);
      setGeneratorStatus(statusPayload);
      setFreshness(normalizeFreshness(freshnessPayload));
      setMessage("Core status refreshed");
      deferHydration(() => {
        loadDashboardDetails().catch((detailError) => {
          setMessage(detailError instanceof Error ? detailError.message : "Detail data unavailable");
        });
      });
    } catch (refreshError) {
      setSummary(emptySummary);
      setRuns([]);
      setFreshness([]);
      setValidation({ status: "unknown", issue_count: 0, issues: [] });
      setGeneratorStatus(emptyGeneratorStatus);
      setGenerationLogs([]);
      setExports([]);
      setExportFiles([]);
      setSamples({});
      setMessage("API offline");
      setError(refreshError instanceof Error ? refreshError.message : "Backend API is unavailable");
    } finally {
      setLoading(false);
    }
  }, [loadDashboardDetails]);

  async function postAction(path, body, successMessage, options = {}) {
    if (options.confirmMessage && !window.confirm(options.confirmMessage)) {
      setMessage("Action cancelled");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const payload = options.requiresConfirmation ? { ...(body ?? {}), confirm: true } : (body ?? {});
      const response = await fetch(apiUrl(path), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const responsePayload = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = responsePayload.detail;
        const detailMessage = typeof detail === "object" ? detail.message : detail;
        throw new Error(detailMessage || `HTTP ${response.status}`);
      }
      setMessage(successMessage);
      await refreshAll();
      await loadSamplesForSection(active);
    } catch (actionError) {
      const nextMessage = actionError instanceof Error ? actionError.message : "Action unavailable";
      setMessage(nextMessage);
      setError(nextMessage);
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  useEffect(() => {
    loadSamplesForSection(active).catch((sampleError) => {
      setMessage(sampleError instanceof Error ? sampleError.message : "Section rows unavailable");
    });
  }, [active, loadSamplesForSection]);

  const totalRows = useMemo(() => sumCounts(summary.row_counts), [summary]);
  const validationTone = validation.status === "passed" ? "green" : "red";
  const seedAction = {
    confirmMessage: "Seed generation replaces the active generated source files. Continue?",
    requiresConfirmation: true,
  };
  const incrementalAction = {
    confirmMessage: "Incremental generation writes a new source activity batch. Continue?",
    requiresConfirmation: true,
  };
  const exportAction = {
    confirmMessage: "Export batch creation writes files under the configured export root. Continue?",
    requiresConfirmation: true,
  };

  function navigateToSection(section) {
    const targetUrl = urlForSection(section);
    if (window.location.pathname !== targetUrl) {
      window.history.pushState({}, "", targetUrl);
    }
    setActive(section);
  }

  return (
    <main className="app-shell">
      <aside className="sidebar" aria-label="Simulator sections">
        <div className="brand">
          <Database size={22} />
          <div>
            <strong>ERP Simulator</strong>
            <span>NetSuite + SAP HANA</span>
          </div>
        </div>
        <div className="portfolio-nav" aria-label="Portfolio navigation">
          <span className="portfolio-label">Portfolio</span>
          {portfolioLinks.map((link) => (
            <a
              className={link.label === "ERP" ? "portfolio-link active" : "portfolio-link"}
              href={link.href}
              key={link.label}
            >
              {link.label}
            </a>
          ))}
        </div>
        <nav>
          {navItems.map(([label, Icon]) => (
            <button
              className={active === label ? "nav-item active" : "nav-item"}
              key={label}
              onClick={() => navigateToSection(label)}
              title={label}
              type="button"
            >
              <Icon size={17} />
              <span>{label}</span>
            </button>
          ))}
        </nav>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div className="title-block">
            <div className="eyebrow">
              <ShieldCheck size={15} />
              <span>ERP Simulator</span>
            </div>
            <h1>{active}</h1>
            <p>Regenerative medicine manufacturing source system console</p>
          </div>
          <div className="topbar-tools">
            <div className="toolbar-status" aria-label="Build and environment">
              <span>{summary.environment ?? "local"}</span>
              <strong>v{summary.version ?? "0.1.0"}</strong>
            </div>
            <div className="public-dashboard-note">
              Public dashboard: source-system KPIs and operational views. Write actions are collapsed under Admin controls.
            </div>
          </div>
        </header>

        {(loading || error) && (
          <StatusNotice
            tone={error ? "red" : "teal"}
            title={error ? "Backend attention needed" : "Loading simulator data"}
            message={error || "Refreshing row counts, generation runs, validation, and export manifests."}
          />
        )}

        {active === "Simulator Dashboard" && (
          <Dashboard
            exports={exports}
            freshness={freshness}
            generatorStatus={generatorStatus}
            generationLogs={generationLogs}
            message={message}
            onAction={postAction}
            busy={busy}
            exportAction={exportAction}
            incrementalAction={incrementalAction}
            loading={loading}
            runs={runs}
            seedAction={seedAction}
            summary={summary}
            totalRows={totalRows}
            validation={validation}
            validationTone={validationTone}
          />
        )}

        {sampleConfig[active] && (
          <DomainPage
            active={active}
            config={sampleConfig[active]}
            samples={samples}
            summary={summary.domains?.[domainSummaryKey(active)] ?? {}}
          />
        )}

        {active === "Exports" && <ExportsPage batches={exports} files={exportFiles} />}

        {active === "Simulator Health" && (
          <HealthPage
            freshness={freshness}
            generationLogs={generationLogs}
            generatorStatus={generatorStatus}
            summary={summary}
            validation={validation}
          />
        )}
      </section>
    </main>
  );
}

function Dashboard({
  busy,
  exportAction,
  exports,
  freshness,
  generationLogs,
  generatorStatus,
  incrementalAction,
  loading,
  message,
  onAction,
  runs,
  seedAction,
  summary,
  totalRows,
  validation,
  validationTone,
}) {
  const latestRun = generatorStatus.last_run ?? runs[0] ?? null;
  const latestValidation = generatorStatus.last_validation ?? validation;
  return (
    <>
      <section className="status-strip" aria-label="Simulator status">
        <Metric label="Simulator" value={summary.status ?? "empty"} tone="green" />
        <Metric label="Generator" value={generatorStatus.status ?? "idle"} tone={generatorStatus.is_running ? "amber" : "teal"} />
        <Metric label="Generated rows" value={formatNumber(totalRows)} tone="teal" />
        <Metric label="Generation runs" value={formatNumber(runs.length)} tone="amber" />
        <Metric label="Validation" value={validation.status ?? "unknown"} tone={validationTone} />
        <Metric label="Exports" value={formatNumber(exports.length)} tone="violet" />
      </section>

      <section className="content-grid">
        <Panel title="Domain Snapshot" meta={message} wide>
          <div className="domain-grid">
            <Snapshot label="Invoice revenue" value={formatCurrency(summary.domains.finance.invoice_revenue)} />
            <Snapshot label="AP exposure" value={formatCurrency(summary.domains.finance.open_ap_exposure)} />
            <Snapshot label="Inventory valuation" value={formatCurrency(summary.domains.inventory.movement_valuation)} />
            <Snapshot label="Quality cost" value={formatCurrency(summary.domains.quality.estimated_quality_cost)} />
            <Snapshot label="Completion rate" value={`${Math.round(summary.domains.manufacturing.completion_rate * 100)}%`} />
            <Snapshot label="High-risk vendors" value={formatNumber(summary.domains.vendors.high_risk_count)} />
          </div>
        </Panel>

        <details className="panel admin-controls-panel">
          <summary>
            <span>Admin / Simulator Controls</span>
            <small>{generatorStatus.mode ?? "manual"}</small>
          </summary>
          <div className="admin-controls-body">
            <div className="warning-note">
              Seed and incremental actions write generated source files. Confirmation is required before the API accepts them.
            </div>
            <div className="control-grid">
              <button
                className="control-button"
                disabled={busy}
                onClick={() => onAction("/api/generation/seed", { seed: 42, scale: 1 }, "Seed generation complete", seedAction)}
                type="button"
              >
                <Play size={16} />
                <span>Run Seed</span>
              </button>
              <button
                className="control-button"
                disabled={busy}
                onClick={() =>
                  onAction(
                    "/api/generation/incremental",
                    { business_date: todayIso(), seed: 42 },
                    "Incremental batch generated",
                    incrementalAction,
                  )
                }
                type="button"
              >
                <RefreshCw size={16} />
                <span>Run Incremental</span>
              </button>
              <button
                className="control-button"
                disabled={busy}
                onClick={() => onAction("/api/generation/validation", {}, "Validation complete")}
                type="button"
              >
                <ClipboardList size={16} />
                <span>Run Validation</span>
              </button>
              <button
                className="control-button"
                disabled={busy}
                onClick={() => onAction("/api/exports/batches", {}, "Export batch created", exportAction)}
                type="button"
              >
                <FileOutput size={16} />
                <span>Create Export</span>
              </button>
            </div>
            <div className="status-detail">
              <span>{loading ? "Refreshing simulator state..." : generatorStatus.message}</span>
              <strong>{latestRun ? `${latestRun.generation_run_id} - ${latestRun.status}` : "No latest run"}</strong>
              <span>
                Latest validation: {latestValidation.status ?? "unknown"} ({latestValidation.issue_count ?? 0} issues)
              </span>
              <span>
                Latest export: {summary.exports?.latest_batch_id || "none"} ({formatNumber(summary.exports?.latest_total_row_count)} rows)
              </span>
            </div>
          </div>
        </details>

        <Panel title="Recent Runs" meta="generation">
          <SimpleList
            empty="No generation runs yet"
            rows={runs}
            render={(run) => (
              <>
                <span>{run.generation_run_id}</span>
                <strong>{run.status}</strong>
              </>
            )}
          />
        </Panel>

        <Panel title="Largest Source Tables" meta="row counts" wide>
          <DataTable
            columns={["source_system", "source_table", "row_count"]}
            rows={summary.top_tables}
          />
        </Panel>

        <Panel title="Source Freshness" meta={`${freshness.length} tables`}>
          <SimpleList
            empty="No freshness records"
            rows={freshness.slice(0, 7)}
            render={(row) => (
              <>
                <span>{row.source_table}</span>
                <strong>{row.status ?? row.row_count ?? "tracked"}</strong>
              </>
            )}
          />
        </Panel>

        <Panel title="Generation Log" meta={`${generationLogs.length} events`}>
          <SimpleList
            empty="No generation log events"
            rows={generationLogs.slice(0, 6)}
            render={(row) => (
              <>
                <span>{row.event ?? row.status ?? "event"}</span>
                <strong>{row.status ?? row.logged_at ?? "logged"}</strong>
              </>
            )}
          />
        </Panel>
      </section>
    </>
  );
}

function DomainPage({ active, config, samples, summary }) {
  return (
    <>
      <section className="status-strip compact" aria-label={`${active} metrics`}>
        {Object.entries(summary).map(([key, value]) => (
          <Metric key={key} label={key.replaceAll("_", " ")} value={typeof value === "number" ? formatNumber(value) : String(value)} tone="teal" />
        ))}
      </section>
      <section className="content-grid">
        {config.map(([label, , , columns]) => (
          <Panel key={label} title={label} meta="sample rows" wide>
            <DataTable columns={columns} rows={samples[label] ?? []} />
          </Panel>
        ))}
      </section>
    </>
  );
}

function ExportsPage({ batches, files }) {
  const latestManifest = batches[0] ?? null;
  return (
    <section className="content-grid">
      <Panel title="Latest Export Manifest" meta={latestManifest?.batch_id ?? "none"} wide>
        <ManifestSummary manifest={latestManifest} />
      </Panel>
      <Panel title="Export Batches" meta={`${batches.length} batches`} wide>
        <DataTable
          columns={["batch_id", "extraction_batch_id", "generated_at", "total_row_count"]}
          rows={batches}
        />
      </Panel>
      <Panel title="Export Files" meta={`${files.length} files`} wide>
        <DataTable
          columns={["batch_id", "file_name", "relative_path", "size_bytes"]}
          rows={files}
        />
      </Panel>
    </section>
  );
}

function HealthPage({ freshness, generationLogs, generatorStatus, summary, validation }) {
  const healthRows = [
    { check: "API status", status: "ok", detail: "FastAPI health endpoint available" },
    { check: "App version", status: summary.version ?? "unknown", detail: `Build ${summary.build_sha ?? "local"}` },
    { check: "Data root", status: summary.status, detail: `${formatNumber(sumCounts(summary.row_counts))} generated rows` },
    { check: "Generator", status: generatorStatus.status, detail: generatorStatus.message },
    { check: "Validation", status: validation.status, detail: `${validation.issue_count ?? 0} open issues` },
    { check: "Freshness", status: freshness.length > 0 ? "tracked" : "empty", detail: `${freshness.length} source tables` },
  ];
  return (
    <section className="content-grid">
      <Panel title="Simulator Health" meta="readiness" wide>
        <DataTable columns={["check", "status", "detail"]} rows={healthRows} />
      </Panel>
      <Panel title="Validation Issues" meta={validation.status ?? "unknown"} wide>
        <DataTable columns={["validation_issue_id", "severity", "description"]} rows={validation.issues ?? []} />
      </Panel>
      <Panel title="Generation Logs" meta={`${generationLogs.length} latest events`} wide>
        <DataTable columns={["logged_at", "event", "status", "message"]} rows={generationLogs} />
      </Panel>
    </section>
  );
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

function Snapshot({ label, value }) {
  return (
    <div className="snapshot">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function SimpleList({ empty, render, rows }) {
  if (!rows?.length) {
    return <div className="empty-state">{empty}</div>;
  }
  return <div className="list-rows">{rows.map((row, index) => <div className="list-row" key={row.batch_id ?? row.generation_run_id ?? row.source_table ?? index}>{render(row)}</div>)}</div>;
}

function DataTable({ columns, empty = "No rows available", rows }) {
  if (!rows?.length) {
    return <div className="empty-state">{empty}</div>;
  }
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column}>{column.replaceAll("_", " ")}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={row.source_primary_key ?? row.id ?? `${columns[0]}-${index}`}>
              {columns.map((column) => (
                <td key={column}>{String(row[column] ?? "")}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ManifestSummary({ manifest }) {
  if (!manifest) {
    return <div className="empty-state">No export manifest available</div>;
  }
  const details = [
    ["Batch", manifest.batch_id],
    ["Extraction batch", manifest.extraction_batch_id],
    ["Generated at", manifest.generated_at],
    ["Total rows", formatNumber(manifest.total_row_count)],
    ["Tables", formatNumber(manifest.tables?.length ?? 0)],
  ];
  return (
    <div className="manifest-grid">
      {details.map(([label, value]) => (
        <div key={label}>
          <span>{label}</span>
          <strong>{value || "none"}</strong>
        </div>
      ))}
    </div>
  );
}

export default App;
