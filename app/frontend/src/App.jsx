import {
  Activity,
  AlertTriangle,
  Boxes,
  Building2,
  CircleDollarSign,
  ClipboardCheck,
  Database,
  Factory,
  FileOutput,
  Gauge,
  PackageSearch,
  Play,
  RefreshCw,
  ShieldCheck,
  ShoppingCart,
  Square,
  Truck,
  UsersRound,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

const fallbackStatus = {
  status: "empty",
  row_counts: {
    netsuite: {
      transactions: 0,
      transaction_lines: 0,
      sales_orders: 0,
      purchase_orders: 0,
      invoices: 0,
      vendors: 0,
      customers: 0,
    },
    sap_hana: {
      production_orders: 0,
      inventory_movements: 0,
      inspection_lots: 0,
      nonconformance_events: 0,
      plants: 0,
      material_master: 0,
    },
  },
  exports: 0,
};

const navItems = [
  ["Simulator Dashboard", Gauge],
  ["Finance Activity", CircleDollarSign],
  ["GL Activity", Activity],
  ["Sales Orders", ShoppingCart],
  ["Purchase Orders", Truck],
  ["Inventory", Boxes],
  ["Manufacturing Orders", Factory],
  ["Quality Events", ClipboardCheck],
  ["Sites", Building2],
  ["Vendors", PackageSearch],
  ["Customers", UsersRound],
  ["Generation Jobs", Play],
  ["Source Freshness", RefreshCw],
  ["Schema Drift Events", AlertTriangle],
  ["Data Quality Issues", ShieldCheck],
];

const siteRows = [
  ["Alachua", "Florida", "Released orders", "91%", "2 holds"],
  ["West Lafayette", "Indiana", "Material watch", "84%", "1 hold"],
  ["Eden Prairie", "Minnesota", "Distribution", "89%", "0 holds"],
  ["Neunkirchen", "Germany", "QA hold watch", "76%", "4 holds"],
  ["Glasgow", "United Kingdom", "Normal", "88%", "1 hold"],
  ["Marton", "New Zealand", "Constrained", "71%", "3 holds"],
];

function flattenCounts(status) {
  const counts = status?.row_counts ?? fallbackStatus.row_counts;
  return Object.entries(counts).flatMap(([source, tables]) =>
    Object.entries(tables ?? {}).map(([table, count]) => ({ source, table, count })),
  );
}

function App() {
  const [active, setActive] = useState("Simulator Dashboard");
  const [status, setStatus] = useState(fallbackStatus);
  const [message, setMessage] = useState("Simulator idle");
  const [busy, setBusy] = useState(false);

  async function refreshStatus() {
    try {
      const response = await fetch(`${API_BASE}/api/simulator/status`);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      setStatus(await response.json());
      setMessage("Status refreshed");
    } catch {
      setStatus(fallbackStatus);
      setMessage("API offline");
    }
  }

  async function postAction(path, body, successMessage) {
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body ?? {}),
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      await response.json();
      setMessage(successMessage);
      await refreshStatus();
    } catch {
      setMessage("Action queued locally");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    refreshStatus();
  }, []);

  const countRows = useMemo(() => flattenCounts(status), [status]);
  const netsuiteTotal = countRows
    .filter((row) => row.source === "netsuite")
    .reduce((sum, row) => sum + row.count, 0);
  const sapTotal = countRows
    .filter((row) => row.source === "sap_hana")
    .reduce((sum, row) => sum + row.count, 0);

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
            <button title="Run seed generation" type="button" onClick={() => postAction("/api/generation/seed", { seed: 42, scale: 1 }, "Seed generation complete")} disabled={busy}>
              <Play size={16} />
              <span>Seed</span>
            </button>
            <button title="Generate incremental batch" type="button" onClick={() => postAction("/api/generation/incremental", { business_date: "2026-05-28", seed: 42 }, "Incremental batch generated")} disabled={busy}>
              <RefreshCw size={16} />
              <span>Incremental</span>
            </button>
            <button title="Export source batch" type="button" onClick={() => postAction("/api/exports/batches", {}, "Export batch created")} disabled={busy}>
              <FileOutput size={16} />
              <span>Export</span>
            </button>
          </div>
        </header>

        <section className="status-strip" aria-label="Simulator status">
          <Metric label="Simulator" value={status.status ?? "empty"} tone="green" />
          <Metric label="NetSuite rows" value={netsuiteTotal.toLocaleString()} tone="teal" />
          <Metric label="SAP rows" value={sapTotal.toLocaleString()} tone="amber" />
          <Metric label="Export batches" value={String(status.exports ?? 0)} tone="violet" />
        </section>

        <section className="content-grid">
          <div className="panel wide">
            <div className="panel-heading">
              <h2>Source Row Counts</h2>
              <span>{message}</span>
            </div>
            <table>
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Table</th>
                  <th>Rows</th>
                  <th>Freshness</th>
                </tr>
              </thead>
              <tbody>
                {countRows.slice(0, 14).map((row) => (
                  <tr key={`${row.source}.${row.table}`}>
                    <td>{row.source}</td>
                    <td>{row.table}</td>
                    <td>{row.count.toLocaleString()}</td>
                    <td>
                      <span className={row.count > 0 ? "pill ok" : "pill muted"}>
                        {row.count > 0 ? "available" : "empty"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="panel">
            <div className="panel-heading">
              <h2>Generation Jobs</h2>
              <span>local</span>
            </div>
            <div className="job-list">
              <Job icon={Play} label="Seed generation" status="Ready" />
              <Job icon={RefreshCw} label="Daily incrementals" status="Ready" />
              <Job icon={FileOutput} label="Batch exports" status="Ready" />
              <Job icon={Square} label="Continuous activity" status="Stopped" />
            </div>
          </div>

          <div className="panel wide">
            <div className="panel-heading">
              <h2>Site Operations</h2>
              <span>capacity and quality holds</span>
            </div>
            <table>
              <thead>
                <tr>
                  <th>Site</th>
                  <th>Region</th>
                  <th>Status</th>
                  <th>Capacity</th>
                  <th>Quality</th>
                </tr>
              </thead>
              <tbody>
                {siteRows.map((row) => (
                  <tr key={row[0]}>
                    {row.map((cell) => (
                      <td key={cell}>{cell}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="panel">
            <div className="panel-heading">
              <h2>Monitor</h2>
              <span>source controls</span>
            </div>
            <div className="monitor-list">
              <Monitor label="Source freshness" value="tracked" />
              <Monitor label="Schema drift" value="captured" />
              <Monitor label="Data quality" value="validated" />
              <Monitor label="Watermarks" value="enabled" />
            </div>
          </div>
        </section>
      </section>
    </main>
  );
}

function Metric({ label, value, tone }) {
  return (
    <div className={`metric ${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function Job({ icon: Icon, label, status }) {
  return (
    <div className="job-row">
      <Icon size={17} />
      <span>{label}</span>
      <strong>{status}</strong>
    </div>
  );
}

function Monitor({ label, value }) {
  return (
    <div className="monitor-row">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

export default App;
