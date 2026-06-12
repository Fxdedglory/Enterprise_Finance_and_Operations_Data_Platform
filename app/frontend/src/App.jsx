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
  "ERP Dashboard": "/erp-dashboard",
  "General Ledger": "/finance/general-ledger",
  "Accounts Payable": "/finance/accounts-payable",
  "Accounts Receivable": "/finance/accounts-receivable",
  Procurement: "/procurement",
  Inventory: "/inventory",
  "Fixed Assets": "/finance/fixed-assets",
  "Financial Reporting": "/reporting",
  "ERP Administration": "/administration",
  "Audit Log": "/administration/audit-log",
  "Simulator Dashboard": "/dashboard",
  Customers: "/customers",
  Vendors: "/vendors",
  Items: "/items",
  "Simulator Inventory": "/simulator/inventory",
  "Production Orders": "/production-orders",
  "Simulator Finance": "/finance",
  "Simulator Procurement": "/simulator/procurement",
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

const navGroups = [
  { label: "ERP Home", items: [["ERP Dashboard", Gauge]] },
  {
    label: "Finance",
    items: [
      ["General Ledger", CircleDollarSign],
      ["Accounts Payable", FileOutput],
      ["Accounts Receivable", UsersRound],
      ["Fixed Assets", Database],
    ],
  },
  { label: "Procurement", items: [["Procurement", PackageSearch]] },
  { label: "Inventory", items: [["Inventory", Boxes]] },
  { label: "Reporting", items: [["Financial Reporting", ClipboardList]] },
  {
    label: "Administration",
    items: [
      ["ERP Administration", ShieldCheck],
      ["Audit Log", ClipboardCheck],
    ],
  },
  {
    label: "Simulator",
    items: [
      ["Simulator Dashboard", Gauge],
      ["Customers", UsersRound],
      ["Vendors", PackageSearch],
      ["Items", Boxes],
      ["Simulator Inventory", Boxes],
      ["Production Orders", Factory],
      ["Simulator Finance", CircleDollarSign],
      ["Simulator Procurement", PackageSearch],
      ["Quality", ClipboardCheck],
      ["Exports", FileOutput],
      ["Simulator Health", HeartPulse],
    ],
  },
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
  "Simulator Inventory": [
    ["Inventory Movements", "sap", "inventory_movements", ["inventory_movement_id", "movement_type", "plant_id", "material_id", "quantity", "valuation_amount"]],
    ["Batches", "sap", "batches_lots", ["batch_id", "material_id", "plant_id", "batch_status", "release_status"]],
  ],
  "Production Orders": [
    ["Production Orders", "sap", "production_orders", ["production_order_id", "plant_id", "material_id", "order_status", "planned_quantity", "actual_good_quantity"]],
    ["Site Status", "sap", "site_operations_status", ["plant_id", "production_capacity_percent", "open_production_orders", "open_quality_events", "status_summary"]],
  ],
  "Simulator Finance": [
    ["Invoices", "netsuite", "invoices", ["invoice_id", "customer_id", "invoice_status", "subtotal_amount", "total_amount"]],
    ["GL Lines", "netsuite", "transaction_lines", ["transaction_id", "account_id", "debit_amount", "credit_amount", "memo"]],
  ],
  "Simulator Procurement": [
    ["Purchase Orders", "netsuite", "purchase_orders", ["purchase_order_id", "vendor_id", "po_status", "total_amount", "receipt_plant_id"]],
    ["Vendor Bills", "netsuite", "vendor_bills", ["vendor_bill_id", "vendor_id", "purchase_order_id", "bill_status", "amount_remaining"]],
  ],
  Quality: [
    ["Nonconformance Events", "sap", "nonconformance_events", ["event_number", "plant_id", "event_type", "severity", "event_status", "estimated_quality_cost"]],
    ["Inspection Lots", "sap", "inspection_lots", ["inspection_lot_id", "material_id", "batch_id", "inspection_status", "usage_decision"]],
  ],
};

const erpDashboardModules = [
  {
    label: "General Ledger",
    description: "Accounts, fiscal periods, journal governance, and close controls.",
    status: "Foundation ready",
    route: "General Ledger",
    icon: CircleDollarSign,
  },
  {
    label: "AP",
    description: "Vendor invoices, approvals, liabilities, and payment run controls.",
    status: "Workflow pending",
    route: "Accounts Payable",
    icon: FileOutput,
  },
  {
    label: "AR",
    description: "Customer billing, receivables, cash application, and aging controls.",
    status: "Workflow pending",
    route: "Accounts Receivable",
    icon: UsersRound,
  },
  {
    label: "Procurement",
    description: "Requisitions, purchase orders, receiving, and match readiness.",
    status: "Workflow pending",
    route: "Procurement",
    icon: PackageSearch,
  },
  {
    label: "Inventory",
    description: "Item master, warehouses, transfers, cycle counts, and movement controls.",
    status: "Workflow pending",
    route: "Inventory",
    icon: Boxes,
  },
  {
    label: "Fixed Assets",
    description: "Capitalization, depreciation, transfers, disposals, and asset register.",
    status: "Workflow pending",
    route: "Fixed Assets",
    icon: Database,
  },
  {
    label: "Reporting",
    description: "Trial balance, aging, valuation, register, and statement packages.",
    status: "Workflow pending",
    route: "Financial Reporting",
    icon: ClipboardList,
  },
  {
    label: "Administration",
    description: "Approval rules, numbering, workflow configuration, roles, and audit.",
    status: "Foundation ready",
    route: "ERP Administration",
    icon: ShieldCheck,
  },
];

const erpPageConfig = {
  "General Ledger": {
    description: "Control the financial book of record through governed accounts, journals, periods, and close readiness.",
    statusCards: [
      ["Chart of Accounts", "Pending", "Master-data workflow begins in the next domain sprint."],
      ["Journal Entries", "Pending", "Draft, approval, post, reversal, and lock controls are not active yet."],
      ["Fiscal Periods", "Pending", "Open, soft-close, final-close, and override controls will be added later."],
    ],
  },
  "Accounts Payable": {
    description: "Manage vendor obligations with invoice validation, approval, posting, and payment controls.",
    statusCards: [
      ["Vendor Controls", "Pending", "Vendor create/edit/hold/block workflows are not active yet."],
      ["Invoice Approval", "Pending", "Duplicate checks, match status, and posting are planned for later sprints."],
      ["Payment Runs", "Pending", "Batch preview, approval, and cash-impact commit controls are pending."],
    ],
  },
  "Accounts Receivable": {
    description: "Manage customers, invoices, cash application, balances, and credit-control readiness.",
    statusCards: [
      ["Customer Controls", "Pending", "Customer master-data workflows are not active yet."],
      ["Customer Invoices", "Pending", "Invoice preview, posting, voiding, and balance updates are planned."],
      ["Cash Receipts", "Pending", "Partial, full, and unapplied receipt application will be added later."],
    ],
  },
  Procurement: {
    description: "Coordinate requisitions, purchase orders, receiving, and invoice matching through governed workflows.",
    statusCards: [
      ["Requisitions", "Pending", "Request, submit, approve, reject, and convert controls are planned."],
      ["Purchase Orders", "Pending", "Issue, revision, receipt, and close controls are not active yet."],
      ["Receiving", "Pending", "Quantity tolerance and inventory-update workflows will be added later."],
    ],
  },
  Inventory: {
    description: "Prepare item, warehouse, movement, transfer, adjustment, and cycle count controls.",
    statusCards: [
      ["Item Master", "Pending", "Item create/edit/block workflows are planned after foundation hardening."],
      ["Warehouses", "Pending", "Warehouse configuration and transaction eligibility are not active yet."],
      ["Cycle Counts", "Pending", "Variance preview, approval, and adjustment commits are pending."],
    ],
  },
  "Fixed Assets": {
    description: "Prepare asset register, acquisition, depreciation, transfer, and disposal controls.",
    statusCards: [
      ["Asset Register", "Pending", "Asset acquisition and capitalization preview workflows are not active yet."],
      ["Depreciation", "Pending", "Schedule generation and depreciation posting are planned."],
      ["Disposal", "Pending", "Gain/loss preview and disposal audit controls are pending."],
    ],
  },
  "Financial Reporting": {
    description: "Prepare financial report packages that read committed and posted operational ERP records.",
    statusCards: [
      ["Trial Balance", "Pending", "Reports will exclude draft data once posting workflows exist."],
      ["AP / AR Aging", "Pending", "Aging reports need invoice and cash/payment workflow records."],
      ["Inventory / Assets", "Pending", "Valuation and asset reporting await committed subledger records."],
    ],
  },
  "ERP Administration": {
    description: "Configure approval rules, periods, numbering, posting controls, role permissions, and workflow settings.",
    statusCards: [
      ["Approval Rules", "Pending", "Rule preview and commit screens will use the ERP-01 audit foundation."],
      ["Numbering", "Pending", "Sequence collision checks are planned for administration workflows."],
      ["Roles", "Pending", "Role-aware action gates will be connected in a later hardening sprint."],
    ],
  },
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
  if (routePath === "/") return "ERP Dashboard";
  return routeToSection[routePath] ?? "ERP Dashboard";
}

function urlForSection(section) {
  return `${appBasePath()}${sectionRoutes[section] ?? sectionRoutes["ERP Dashboard"]}`;
}

function domainSummaryKey(section) {
  const keys = {
    Customers: "customers",
    Vendors: "vendors",
    Items: "inventory",
    "Simulator Inventory": "inventory",
    "Production Orders": "manufacturing",
    "Simulator Finance": "finance",
    "Simulator Procurement": "vendors",
    Quality: "quality",
  };
  return keys[section] ?? section.toLowerCase();
}

function isErpSection(section) {
  return section === "ERP Dashboard" || section === "Audit Log" || Boolean(erpPageConfig[section]);
}

function sectionDescription(section) {
  if (section === "ERP Dashboard") {
    return "Transactional ERP workspace for governed preview, commit, and audit-ready workflows.";
  }
  if (section === "Audit Log") {
    return "Readiness view for workflow operation events captured by the ERP-01 audit foundation.";
  }
  if (erpPageConfig[section]) return erpPageConfig[section].description;
  return "Regenerative medicine manufacturing source system console";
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
      window.history.replaceState({}, "", urlForSection("ERP Dashboard"));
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
  const activeDescription = sectionDescription(active);
  const activeMode = isErpSection(active) ? "Transactional ERP" : "ERP Simulator";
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
      <aside className="sidebar" aria-label="ERP platform sections">
        <div className="brand">
          <Database size={22} />
          <div>
            <strong>ERP Platform</strong>
            <span>Transactions + Simulator</span>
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
        <nav className="section-nav">
          {navGroups.map((group) => (
            <div className="nav-group" key={group.label}>
              <span className="nav-group-label">{group.label}</span>
              {group.items.map(([label, Icon]) => (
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
            </div>
          ))}
        </nav>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div className="title-block">
            <div className="eyebrow">
              <ShieldCheck size={15} />
              <span>{activeMode}</span>
            </div>
            <h1>{active}</h1>
            <p>{activeDescription}</p>
          </div>
          <div className="topbar-tools">
            <div className="toolbar-status" aria-label="Build and environment">
              <span>{summary.environment ?? "local"}</span>
              <strong>v{summary.version ?? "0.1.0"}</strong>
            </div>
            <div className="public-dashboard-note">
              {isErpSection(active)
                ? "ERP shell: workflow pages are placeholders until later transactional sprints add modal preview and commit flows."
                : "Simulator: source-system KPIs and operational views. Write actions are collapsed under Admin controls."}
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

        {active === "ERP Dashboard" && <ErpDashboardPage onNavigate={navigateToSection} />}

        {erpPageConfig[active] && (
          <ErpPlaceholderPage
            description={erpPageConfig[active].description}
            statusCards={erpPageConfig[active].statusCards}
            title={active}
          />
        )}

        {active === "Audit Log" && <AuditLogPlaceholder />}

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

function ErpDashboardPage({ onNavigate }) {
  return (
    <>
      <section className="erp-module-grid" aria-label="ERP module readiness">
        {erpDashboardModules.map(({ description, icon: Icon, label, route, status }) => (
          <button
            className="erp-module-card"
            key={label}
            onClick={() => onNavigate(route)}
            type="button"
          >
            <Icon size={20} />
            <span>{label}</span>
            <strong>{status}</strong>
            <p>{description}</p>
          </button>
        ))}
      </section>

      <section className="content-grid">
        <Panel title="Workflow Foundation" meta="ERP-01 ready" wide>
          <ReadinessCards
            cards={[
              ["Preview", "Ready", "Standard preview response shape and hash helpers are available."],
              ["Commit", "Ready", "Commit helpers enforce X-Confirm-Generation: true before audit append."],
              ["Audit", "Ready", "Workflow events append to metadata/workflow_operations.json."],
              ["Domain Workflows", "Pending", "Transactional pages will be activated in later sprints."],
            ]}
          />
        </Panel>
        <Panel title="Transactional Empty State" meta="shell only">
          <div className="empty-state tall">
            ERP module pages are ready to host modal-first workflows. No GL, AP, AR, Procurement, Inventory, Fixed Assets, or Reporting transactions are enabled yet.
          </div>
        </Panel>
      </section>
    </>
  );
}

function ErpPlaceholderPage({ description, statusCards, title }) {
  return (
    <section className="content-grid">
      <Panel title={`${title} Readiness`} meta="transactional shell" wide>
        <div className="module-intro">
          <p>{description}</p>
        </div>
        <ReadinessCards cards={statusCards} />
      </Panel>
      <Panel title="Workflow Empty State" meta="future sprint">
        <div className="empty-state tall">
          Transactional workflows for this module will be added in later ERP sprints using modal forms, non-mutating previews, confirmed commits, and workflow audit events.
        </div>
      </Panel>
    </section>
  );
}

function AuditLogPlaceholder() {
  return (
    <section className="content-grid">
      <Panel title="Audit Log Readiness" meta="metadata/workflow_operations.json" wide>
        <div className="module-intro">
          <p>
            ERP-01 initialized the workflow operation ledger at metadata/workflow_operations.json. Future commit endpoints will append audit events after X-Confirm-Generation confirmation.
          </p>
        </div>
        <ReadinessCards
          cards={[
            ["Ledger", "Ready", "metadata/workflow_operations.json exists and starts as an empty array."],
            ["Event Shape", "Ready", "Operation ID, module, domain, workflow, actor, timestamp, preview hash, and summaries are standardized."],
            ["Audit Page", "Placeholder", "Read and filter controls will be connected after ERP audit API routes are added."],
          ]}
        />
      </Panel>
      <Panel title="Audit Empty State" meta="no committed operations">
        <div className="empty-state tall">
          No transactional ERP workflow events are shown yet because domain commit endpoints have not been implemented.
        </div>
      </Panel>
    </section>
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
