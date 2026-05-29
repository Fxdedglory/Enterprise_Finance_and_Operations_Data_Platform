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
  UsersRound,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

const navItems = [
  ["Simulator Dashboard", Gauge],
  ["Finance", CircleDollarSign],
  ["Inventory", Boxes],
  ["Manufacturing", Factory],
  ["Quality", ClipboardCheck],
  ["Vendors", PackageSearch],
  ["Customers", UsersRound],
  ["Exports", FileOutput],
  ["Simulator Health", HeartPulse],
];

const emptySummary = {
  status: "empty",
  row_counts: { netsuite: {}, sap_hana: {} },
  top_tables: [],
  generation_run: null,
  validation: { status: "unknown", issue_count: 0, checked_at: "" },
  exports: { batch_count: 0 },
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
  Finance: [
    ["Invoices", "netsuite", "invoices", ["invoice_id", "customer_id", "invoice_status", "subtotal_amount", "total_amount"]],
    ["GL Lines", "netsuite", "transaction_lines", ["transaction_id", "account_id", "debit_amount", "credit_amount", "memo"]],
  ],
  Inventory: [
    ["Inventory Movements", "sap", "inventory_movements", ["inventory_movement_id", "movement_type", "plant_id", "material_id", "quantity", "valuation_amount"]],
    ["Batches", "sap", "batches_lots", ["batch_id", "material_id", "plant_id", "batch_status", "release_status"]],
  ],
  Manufacturing: [
    ["Production Orders", "sap", "production_orders", ["production_order_id", "plant_id", "material_id", "order_status", "planned_quantity", "actual_good_quantity"]],
    ["Site Status", "sap", "site_operations_status", ["plant_id", "production_capacity_percent", "open_production_orders", "open_quality_events", "status_summary"]],
  ],
  Quality: [
    ["Nonconformance Events", "sap", "nonconformance_events", ["event_number", "plant_id", "event_type", "severity", "event_status", "estimated_quality_cost"]],
    ["Inspection Lots", "sap", "inspection_lots", ["inspection_lot_id", "material_id", "batch_id", "inspection_status", "usage_decision"]],
  ],
  Vendors: [
    ["Vendors", "netsuite", "vendors", ["vendor_id", "vendor_name", "vendor_category", "risk_tier", "qualified_supplier_status"]],
    ["Purchase Orders", "netsuite", "purchase_orders", ["purchase_order_id", "vendor_id", "po_status", "total_amount", "receipt_plant_id"]],
  ],
  Customers: [
    ["Customers", "netsuite", "customers", ["customer_id", "customer_name", "customer_type", "market_segment", "credit_limit"]],
    ["Sales Orders", "netsuite", "sales_orders", ["sales_order_id", "customer_id", "sales_order_status", "backorder_flag", "total_amount"]],
  ],
};

async function getJson(path) {
  const response = await fetch(`${API_BASE}${path}`);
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

function App() {
  const [active, setActive] = useState("Simulator Dashboard");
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

  const refreshAll = useCallback(async () => {
    try {
      const [
        summaryPayload,
        runsPayload,
        statusPayload,
        logsPayload,
        freshnessPayload,
        validationPayload,
        exportsPayload,
        filesPayload,
      ] = await Promise.all([
          getJson("/api/dashboard/summary"),
          getJson("/api/generation/runs?limit=5"),
          getJson("/api/generation/status"),
          getJson("/api/generation/logs?limit=8"),
          getJson("/api/monitoring/source-freshness"),
          getJson("/api/validation/results"),
          getJson("/api/exports/batches"),
          getJson("/api/exports/files"),
        ]);

      const sampleRequests = Object.values(sampleConfig)
        .flat()
        .map(([label, source, entity]) =>
          getJson(`/api/samples/${source}/${entity}?limit=8`).then((payload) => ({
            label,
            rows: payload.rows,
          })),
        );
      const samplePayload = await Promise.all(sampleRequests);

      setSummary(summaryPayload);
      setRuns(runsPayload);
      setGeneratorStatus(statusPayload);
      setGenerationLogs(logsPayload);
      setFreshness(freshnessPayload);
      setValidation(validationPayload);
      setExports(exportsPayload);
      setExportFiles(filesPayload);
      setSamples(normalizeRows(samplePayload));
      setMessage("Status refreshed");
    } catch {
      setSummary(emptySummary);
      setGeneratorStatus(emptyGeneratorStatus);
      setMessage("API offline");
    }
  }, []);

  async function postAction(path, body, successMessage) {
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body ?? {}),
      });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      await response.json();
      setMessage(successMessage);
      await refreshAll();
    } catch {
      setMessage("Action unavailable");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const totalRows = useMemo(() => sumCounts(summary.row_counts), [summary]);
  const validationTone = validation.status === "passed" ? "green" : "red";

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
        <nav>
          {navItems.map(([label, Icon]) => (
            <button
              className={active === label ? "nav-item active" : "nav-item"}
              key={label}
              onClick={() => setActive(label)}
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
          <div>
            <h1>{active}</h1>
            <p>Regenerative medicine manufacturing source simulator</p>
          </div>
          <div className="actions">
            <button
              disabled={busy}
              onClick={() => postAction("/api/generation/seed", { seed: 42, scale: 1 }, "Seed generation complete")}
              title="Run seed generation"
              type="button"
            >
              <Play size={16} />
              <span>Seed</span>
            </button>
            <button
              disabled={busy}
              onClick={() =>
                postAction(
                  "/api/generation/incremental",
                  { business_date: "2026-05-28", seed: 42 },
                  "Incremental batch generated",
                )
              }
              title="Generate incremental batch"
              type="button"
            >
              <RefreshCw size={16} />
              <span>Incremental</span>
            </button>
            <button
              disabled={busy}
              onClick={() => postAction("/api/generation/validation", {}, "Validation complete")}
              title="Run validation"
              type="button"
            >
              <ClipboardList size={16} />
              <span>Validate</span>
            </button>
            <button
              disabled={busy}
              onClick={() => postAction("/api/exports/batches", {}, "Export batch created")}
              title="Export source batch"
              type="button"
            >
              <FileOutput size={16} />
              <span>Export</span>
            </button>
          </div>
        </header>

        {active === "Simulator Dashboard" && (
          <Dashboard
            exports={exports}
            freshness={freshness}
            generatorStatus={generatorStatus}
            generationLogs={generationLogs}
            message={message}
            onAction={postAction}
            busy={busy}
            runs={runs}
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
            summary={summary.domains?.[active.toLowerCase()] ?? {}}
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
  exports,
  freshness,
  generationLogs,
  generatorStatus,
  message,
  onAction,
  runs,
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

        <Panel title="Simulator Controls" meta={generatorStatus.mode ?? "manual"}>
          <div className="control-grid">
            <button
              className="control-button"
              disabled={busy}
              onClick={() => onAction("/api/generation/seed", { seed: 42, scale: 1 }, "Seed generation complete")}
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
                  { business_date: "2026-05-28", seed: 42 },
                  "Incremental batch generated",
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
          </div>
          <div className="status-detail">
            <span>{generatorStatus.message}</span>
            <strong>{latestRun ? `${latestRun.generation_run_id} - ${latestRun.status}` : "No latest run"}</strong>
            <span>
              Latest validation: {latestValidation.status ?? "unknown"} ({latestValidation.issue_count ?? 0} issues)
            </span>
          </div>
        </Panel>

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
  return (
    <section className="content-grid">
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
  if (!rows.length) {
    return <div className="empty-state">{empty}</div>;
  }
  return <div className="list-rows">{rows.map((row, index) => <div className="list-row" key={row.batch_id ?? row.generation_run_id ?? row.source_table ?? index}>{render(row)}</div>)}</div>;
}

function DataTable({ columns, rows }) {
  if (!rows.length) {
    return <div className="empty-state">No rows available</div>;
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

export default App;
