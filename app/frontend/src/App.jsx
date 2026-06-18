import React, { useEffect, useMemo, useState } from "react";
import {
  ERP_USER_ID,
  getErpHealth,
  getErpRecentEvents,
  sendErpEvent
} from "./api";
import "./styles.css";

const portfolioNavItems = [
  {
    "label": "Home",
    "href": "https://teemails.com/"
  },
  {
    "label": "ERP",
    "href": "https://teemails.com/ERP"
  },
  {
    "label": "HR",
    "href": "https://teemails.com/HR"
  },
  {
    "label": "Clinical",
    "href": "https://teemails.com/Clinical"
  },
  {
    "label": "Monitor",
    "href": "https://teemails.com/Monitor"
  },
  {
    "label": "Analytics",
    "href": "https://teemails.com/Analytics"
  },
  {
    "label": "About-me",
    "href": "https://teemails.com/about-me"
  }
];
const appNavItems = [
  {
    "label": "Command Center",
    "path": "/ERP/",
    "key": "dashboard"
  },
  {
    "label": "Finance",
    "path": "/ERP/finance",
    "key": "finance"
  },
  {
    "label": "Procurement",
    "path": "/ERP/procurement",
    "key": "procurement"
  },
  {
    "label": "Inventory",
    "path": "/ERP/inventory",
    "key": "inventory"
  },
  {
    "label": "Operations",
    "path": "/ERP/operations",
    "key": "operations"
  },
  {
    "label": "Reports",
    "path": "/ERP/reports",
    "key": "reports"
  },
  {
    "label": "Administration",
    "path": "/ERP/administration",
    "key": "administration"
  }
];
const moduleConfigs = {
  "dashboard": {
    "eyebrow": "Meridian ERP",
    "title": "Finance and operations command center.",
    "description": "Manage finance, procurement, inventory, operations, close, and reporting in a red Meridian-style workspace.",
    "panelTitle": "Current operating cycle",
    "panelText": "June 2026 close \u00b7 Day 3",
    "panelStatus": "ERP rebuild active",
    "primaryTable": "finance",
    "secondaryTable": "operations",
    "workbenchTitle": "Priority Workbench",
    "rolesTitle": "ERP Operating Roles"
  },
  "finance": {
    "title": "Finance",
    "eyebrow": "General ledger, AP, AR, close",
    "description": "Control the monthly close, journal posting, subledger reconciliation, invoice matching, cash application, and financial reporting.",
    "idPrefix": "FIN",
    "owner": "Controller",
    "rows": [
      {
        "id": "GL-2026-0618-001",
        "description": "Accrual journal",
        "status": "Controller Review",
        "owner": "$84,200"
      },
      {
        "id": "AP-INV-90442",
        "description": "Three-way match exception",
        "status": "Needs Buyer",
        "owner": "$17,890"
      },
      {
        "id": "AR-CUST-2188",
        "description": "Cash receipt batch",
        "status": "Ready to Post",
        "owner": "$126,500"
      },
      {
        "id": "CLOSE-06-REV",
        "description": "Revenue cutoff checklist",
        "status": "In Progress",
        "owner": "12 tasks"
      }
    ],
    "actions": [
      {
        "eventType": "erp.journal.created",
        "label": "Create Journal",
        "idPrefix": "GL",
        "rowDescription": "New manual journal entry",
        "rowStatus": "Created",
        "owner": "Controller"
      },
      {
        "eventType": "erp.ap_invoice.matched",
        "label": "Run AP Match",
        "idPrefix": "AP",
        "rowDescription": "AP three-way match run",
        "rowStatus": "Matched",
        "owner": "AP Analyst"
      },
      {
        "eventType": "erp.close_task.completed",
        "label": "Complete Close Task",
        "idPrefix": "CLOSE",
        "rowDescription": "Close task completion",
        "rowStatus": "Completed",
        "owner": "Controller"
      },
      {
        "eventType": "erp.cash_receipt.posted",
        "label": "Post Cash Receipt",
        "idPrefix": "AR",
        "rowDescription": "Cash receipt posting",
        "rowStatus": "Posted",
        "owner": "AR Analyst"
      }
    ]
  },
  "procurement": {
    "title": "Procurement",
    "eyebrow": "Vendors, requisitions, POs, receiving",
    "description": "Manage supplier onboarding, purchase requisitions, purchase orders, receiving, invoice exceptions, and vendor scorecards.",
    "idPrefix": "PROC",
    "owner": "Buyer",
    "rows": [
      {
        "id": "REQ-10488",
        "description": "Packaging supplies",
        "status": "Pending Approval",
        "owner": "$24,300"
      },
      {
        "id": "PO-77818",
        "description": "Sterile kits supplier",
        "status": "Sent to Vendor",
        "owner": "$118,400"
      },
      {
        "id": "VEN-204",
        "description": "Northline Materials",
        "status": "Active",
        "owner": "98.4% score"
      },
      {
        "id": "RCV-55012",
        "description": "Dock receipt variance",
        "status": "Exception",
        "owner": "3 lines"
      }
    ],
    "actions": [
      {
        "eventType": "erp.requisition.created",
        "label": "Create Requisition",
        "idPrefix": "REQ",
        "rowDescription": "New purchase requisition",
        "rowStatus": "Created",
        "owner": "Buyer"
      },
      {
        "eventType": "erp.purchase_order.created",
        "label": "Create Purchase Order",
        "idPrefix": "PO",
        "rowDescription": "New purchase order",
        "rowStatus": "Created",
        "owner": "Buyer"
      },
      {
        "eventType": "erp.purchase_order.approved",
        "label": "Approve PO",
        "idPrefix": "PO",
        "rowDescription": "Purchase order approval",
        "rowStatus": "Approved",
        "owner": "Procurement Manager"
      },
      {
        "eventType": "erp.vendor.reviewed",
        "label": "Review Vendor",
        "idPrefix": "VEN",
        "rowDescription": "Vendor scorecard review",
        "rowStatus": "Reviewed",
        "owner": "Vendor Manager"
      }
    ]
  },
  "inventory": {
    "title": "Inventory",
    "eyebrow": "Items, warehouses, lots, adjustments",
    "description": "Track item master data, warehouse balances, lot controls, cycle counts, transfers, adjustments, and valuation.",
    "idPrefix": "INV",
    "owner": "Inventory Manager",
    "rows": [
      {
        "id": "ITEM-10024",
        "description": "Clinical kit assembly",
        "status": "In Stock",
        "owner": "14,280 ea"
      },
      {
        "id": "WH-WCUS-01",
        "description": "West Central DC",
        "status": "Available",
        "owner": "91.2% capacity"
      },
      {
        "id": "ADJ-4419",
        "description": "Cycle count adjustment",
        "status": "Pending Review",
        "owner": "-42 ea"
      },
      {
        "id": "LOT-882019",
        "description": "Quality hold lot",
        "status": "Hold",
        "owner": "$41,900"
      }
    ],
    "actions": [
      {
        "eventType": "erp.item.created",
        "label": "Create Item",
        "idPrefix": "ITEM",
        "rowDescription": "New item master record",
        "rowStatus": "Created",
        "owner": "Inventory Manager"
      },
      {
        "eventType": "erp.inventory.adjustment.created",
        "label": "Create Adjustment",
        "idPrefix": "ADJ",
        "rowDescription": "Inventory adjustment",
        "rowStatus": "Created",
        "owner": "Inventory Analyst"
      },
      {
        "eventType": "erp.inventory.transfer.created",
        "label": "Create Transfer",
        "idPrefix": "XFER",
        "rowDescription": "Warehouse transfer",
        "rowStatus": "Created",
        "owner": "Warehouse Lead"
      },
      {
        "eventType": "erp.cycle_count.approved",
        "label": "Approve Cycle Count",
        "idPrefix": "COUNT",
        "rowDescription": "Cycle count approval",
        "rowStatus": "Approved",
        "owner": "Inventory Manager"
      }
    ]
  },
  "operations": {
    "title": "Operations",
    "eyebrow": "Work orders, quality, maintenance",
    "description": "Coordinate work orders, manufacturing activities, supplier quality, maintenance schedules, and planning readiness.",
    "idPrefix": "OPS",
    "owner": "Operations Planner",
    "rows": [
      {
        "id": "WO-83012",
        "description": "Kit assembly run",
        "status": "Released",
        "owner": "72%"
      },
      {
        "id": "QIR-2091",
        "description": "Supplier nonconformance",
        "status": "CAPA Open",
        "owner": "High"
      },
      {
        "id": "MAINT-601",
        "description": "Line calibration",
        "status": "Scheduled",
        "owner": "Tomorrow"
      },
      {
        "id": "PLAN-06-W3",
        "description": "Demand plan refresh",
        "status": "Published",
        "owner": "v4"
      }
    ],
    "actions": [
      {
        "eventType": "erp.work_order.released",
        "label": "Release Work Order",
        "idPrefix": "WO",
        "rowDescription": "Work order released",
        "rowStatus": "Released",
        "owner": "Production Lead"
      },
      {
        "eventType": "erp.quality_issue.created",
        "label": "Create Quality Issue",
        "idPrefix": "QIR",
        "rowDescription": "Quality issue record",
        "rowStatus": "Created",
        "owner": "Quality Manager"
      },
      {
        "eventType": "erp.maintenance_order.scheduled",
        "label": "Schedule Maintenance",
        "idPrefix": "MAINT",
        "rowDescription": "Maintenance order",
        "rowStatus": "Scheduled",
        "owner": "Maintenance Lead"
      },
      {
        "eventType": "erp.plan.published",
        "label": "Publish Plan",
        "idPrefix": "PLAN",
        "rowDescription": "Demand plan publication",
        "rowStatus": "Published",
        "owner": "Planner"
      }
    ]
  },
  "reports": {
    "title": "Reports",
    "eyebrow": "ERP analytics readiness",
    "description": "Prepare ERP marts for Power BI: financial summary, procurement performance, inventory valuation, operational throughput, and exception management.",
    "idPrefix": "RPT",
    "owner": "Analytics",
    "rows": [
      {
        "id": "RPT-FIN-001",
        "description": "Executive finance summary",
        "status": "Ready",
        "owner": "Power BI"
      },
      {
        "id": "RPT-PROC-002",
        "description": "Supplier performance",
        "status": "Ready",
        "owner": "Power BI"
      },
      {
        "id": "RPT-INV-003",
        "description": "Inventory valuation",
        "status": "Draft",
        "owner": "Snowflake"
      },
      {
        "id": "RPT-OPS-004",
        "description": "Throughput and quality",
        "status": "Draft",
        "owner": "Snowflake"
      }
    ],
    "actions": [
      {
        "eventType": "erp.report.run",
        "label": "Run Report",
        "idPrefix": "RPT",
        "rowDescription": "Report execution",
        "rowStatus": "Run",
        "owner": "Analytics"
      },
      {
        "eventType": "erp.report.exported",
        "label": "Export Report",
        "idPrefix": "EXP",
        "rowDescription": "Report export",
        "rowStatus": "Exported",
        "owner": "Analytics"
      },
      {
        "eventType": "erp.analytics.snapshot.created",
        "label": "Create Snapshot",
        "idPrefix": "SNAP",
        "rowDescription": "Analytics snapshot",
        "rowStatus": "Created",
        "owner": "Data Engineering"
      },
      {
        "eventType": "erp.reconciliation.reported",
        "label": "Run Reconciliation",
        "idPrefix": "REC",
        "rowDescription": "Reconciliation run",
        "rowStatus": "Run",
        "owner": "Controller"
      }
    ]
  },
  "administration": {
    "title": "Administration",
    "eyebrow": "Users, security, integrations, data lake",
    "description": "Configure ERP roles, integration settings, approval policy, audit evidence, and data lake telemetry.",
    "idPrefix": "ADM",
    "owner": "System Administrator",
    "rows": [
      {
        "id": "ROLE-CONTROLLER",
        "description": "Finance controller role",
        "status": "Active",
        "owner": "12 users"
      },
      {
        "id": "ROLE-BUYER",
        "description": "Procurement buyer role",
        "status": "Active",
        "owner": "8 users"
      },
      {
        "id": "INT-SNOWFLAKE",
        "description": "Snowflake analytics feed",
        "status": "Planned",
        "owner": "Phase 2"
      },
      {
        "id": "INT-DATALAKE",
        "description": "Azure data lake event stream",
        "status": "Connected",
        "owner": "raw/apps/erp/events"
      }
    ],
    "actions": [
      {
        "eventType": "erp.admin.user.created",
        "label": "Create User",
        "idPrefix": "USR",
        "rowDescription": "ERP user account",
        "rowStatus": "Created",
        "owner": "System Administrator"
      },
      {
        "eventType": "erp.admin.role.updated",
        "label": "Update Role",
        "idPrefix": "ROLE",
        "rowDescription": "Role permission update",
        "rowStatus": "Updated",
        "owner": "System Administrator"
      },
      {
        "eventType": "erp.admin.integration.created",
        "label": "Create Integration",
        "idPrefix": "INT",
        "rowDescription": "Integration connection",
        "rowStatus": "Created",
        "owner": "Data Engineering"
      },
      {
        "eventType": "erp.admin.audit.exported",
        "label": "Export Audit Log",
        "idPrefix": "AUD",
        "rowDescription": "Audit evidence export",
        "rowStatus": "Exported",
        "owner": "Auditor"
      }
    ]
  }
};
const dashboardMetrics = [
  {
    "label": "Revenue",
    "value": "$18.4M",
    "delta": "+8.2%",
    "tone": "good"
  },
  {
    "label": "Open AP",
    "value": "$1.26M",
    "delta": "-4.1%",
    "tone": "good"
  },
  {
    "label": "Inventory Value",
    "value": "$7.8M",
    "delta": "+2.4%",
    "tone": "neutral"
  },
  {
    "label": "Close Progress",
    "value": "86%",
    "delta": "Day 3",
    "tone": "warning"
  }
];
const roleCards = [
  [
    "Controller",
    "Owns close, journals, reconciliation, financial controls, and reporting readiness."
  ],
  [
    "Buyer",
    "Creates requisitions, manages purchase orders, receiving exceptions, and vendor scorecards."
  ],
  [
    "Inventory Manager",
    "Controls item master, warehouses, lots, counts, adjustments, and valuation evidence."
  ],
  [
    "Operations Planner",
    "Coordinates work orders, quality issues, maintenance, and demand plan publication."
  ]
];

const basePath = "/ERP/";
const appName = "Meridian ERP";
const modulePrefix = "erp";
const classPrefix = "erp";
const userId = ERP_USER_ID;
const getHealth = getErpHealth;
const getRecentEvents = getErpRecentEvents;
const sendEvent = sendErpEvent;

function getCurrentPath() {
  const pathname = window.location.pathname;

  if (pathname === basePath.slice(0, -1)) {
    return basePath;
  }

  return pathname.startsWith(basePath.slice(0, -1)) ? pathname : basePath;
}

function pageKey(pathname) {
  const match = appNavItems
    .filter((item) => item.path !== basePath)
    .sort((left, right) => right.path.length - left.path.length)
    .find((item) => pathname.startsWith(item.path));

  return match?.key || "dashboard";
}

function makeId(prefix) {
  return `${prefix}-${Date.now().toString().slice(-6)}-${Math.random().toString(16).slice(2, 6)}`.toUpperCase();
}

function statusTone(status = "") {
  const normalized = String(status).toLowerCase();

  if (
    normalized.includes("ready") ||
    normalized.includes("active") ||
    normalized.includes("confirmed") ||
    normalized.includes("approved") ||
    normalized.includes("pass") ||
    normalized.includes("posted") ||
    normalized.includes("published") ||
    normalized.includes("completed")
  ) return "good";

  if (
    normalized.includes("urgent") ||
    normalized.includes("exception") ||
    normalized.includes("risk") ||
    normalized.includes("hold") ||
    normalized.includes("capa") ||
    normalized.includes("pending") ||
    normalized.includes("needs") ||
    normalized.includes("created")
  ) return "warning";

  return "neutral";
}

function emitDomainEvent(eventType, payload = {}) {
  sendEvent({
    eventType,
    aggregateType: payload.aggregateType || "ui",
    aggregateId: payload.aggregateId || payload.path || `${modulePrefix}-ui`,
    actorUserId: userId,
    sensitivityClassification: "public_internal",
    payload: {
      ...payload,
      emittedAt: new Date().toISOString()
    }
  });
}

function PortfolioRibbon() {
  return (
    <header className="portfolio-ribbon">
      <a className="portfolio-brand" href="https://teemails.com/">
        <span className="portfolio-mark">T</span>
        <span>
          <strong>teemails</strong>
          <small>Portfolio workspace</small>
        </span>
      </a>

      <nav className="portfolio-nav" aria-label="Portfolio navigation">
        {portfolioNavItems.map((item) => (
          <a
            key={item.label}
            className={item.label === "ERP" ? "active" : ""}
            href={item.href}
            onClick={() => emitDomainEvent(`${modulePrefix}.portfolio.nav_clicked`, { label: item.label, href: item.href })}
          >
            {item.label}
          </a>
        ))}
      </nav>
    </header>
  );
}

function StatusPill({ children, tone = "neutral" }) {
  return <span className={`status-pill ${tone}`}>{children}</span>;
}

function DataTable({ rows }) {
  return (
    <div className={`${classPrefix}-table`}>
      {rows.map((row) => (
        <div className={`${classPrefix}-table-row`} key={row.id}>
          <strong>{row.id}</strong>
          <span>{row.description}</span>
          <StatusPill tone={statusTone(row.status)}>{row.status}</StatusPill>
          <b>{row.owner}</b>
        </div>
      ))}
    </div>
  );
}

function createActionRow(action, moduleKey, moduleConfig) {
  const timestamp = new Date();
  const id = makeId(action.idPrefix || moduleConfig.idPrefix || moduleKey.toUpperCase());

  return {
    id,
    description: action.rowDescription || action.label,
    status: action.rowStatus || "Created",
    owner: action.owner || moduleConfig.owner || "Operations",
    createdAt: timestamp.toISOString(),
    sourceAction: action.label,
    sourceEventType: action.eventType
  };
}

function DashboardPage({ worklists }) {
  const priorityRows = [
    ...(worklists[moduleConfigs.dashboard.primaryTable] || []).slice(0, 2),
    ...(worklists[moduleConfigs.dashboard.secondaryTable] || []).slice(0, 2)
  ];

  return (
    <>
      <section className="hero-card">
        <div>
          <p className="eyebrow">{moduleConfigs.dashboard.eyebrow}</p>
          <h1>{moduleConfigs.dashboard.title}</h1>
          <p>{moduleConfigs.dashboard.description}</p>
        </div>

        <div className="hero-panel">
          <strong>{moduleConfigs.dashboard.panelTitle}</strong>
          <span>{moduleConfigs.dashboard.panelText}</span>
          <StatusPill tone="good">{moduleConfigs.dashboard.panelStatus}</StatusPill>
        </div>
      </section>

      <section className="metric-grid">
        {dashboardMetrics.map((metric) => (
          <article className="metric-card" key={metric.label}>
            <span>{metric.label}</span>
            <strong>{metric.value}</strong>
            <StatusPill tone={metric.tone}>{metric.delta}</StatusPill>
          </article>
        ))}
      </section>

      <section className="two-column">
        <Card title={moduleConfigs.dashboard.workbenchTitle}>
          <DataTable rows={priorityRows} />
        </Card>

        <Card title={moduleConfigs.dashboard.rolesTitle}>
          <div className="role-grid">
            {roleCards.map(([role, description]) => (
              <div className="role-card" key={role}>
                <strong>{role}</strong>
                <span>{description}</span>
              </div>
            ))}
          </div>
        </Card>
      </section>
    </>
  );
}

function ModulePage({ moduleKey, config, rows, onAction }) {
  return (
    <>
      <section className="module-header-card">
        <div>
          <p className="eyebrow">{config.eyebrow}</p>
          <h1>{config.title}</h1>
          <p>{config.description}</p>
        </div>

        <div className="action-grid">
          {config.actions.map((action) => (
            <button
              key={action.eventType}
              type="button"
              onClick={() => onAction(moduleKey, action)}
            >
              {action.label}
            </button>
          ))}
        </div>
      </section>

      <Card title={`${config.title} Worklist`}>
        <DataTable rows={rows} />
      </Card>
    </>
  );
}

function AdministrationPage({ worklists, onAction }) {
  const [health, setHealth] = useState(null);
  const [events, setEvents] = useState([]);
  const [status, setStatus] = useState("Loading event API state");

  function refreshApiState() {
    setStatus("Loading event API state");

    Promise.allSettled([getHealth(), getRecentEvents(10)])
      .then(([healthResult, eventsResult]) => {
        if (healthResult.status === "fulfilled") {
          setHealth(healthResult.value);
        }

        if (eventsResult.status === "fulfilled") {
          setEvents(Array.isArray(eventsResult.value?.events) ? eventsResult.value.events : []);
        }

        if (healthResult.status === "fulfilled" || eventsResult.status === "fulfilled") {
          setStatus("Connected");
        } else {
          setStatus("Event API pending");
        }
      })
      .catch(() => setStatus("Event API pending"));
  }

  useEffect(() => {
    refreshApiState();
  }, []);

  const config = moduleConfigs.administration;

  return (
    <>
      <ModulePage
        moduleKey="administration"
        config={config}
        rows={worklists.administration}
        onAction={onAction}
      />

      <Card title={`${appName} Data Lake Events`}>
        <div className="admin-api-panel">
          <div>
            <p className="muted">
              Recent {appName} domain events written to the Azure data lake through the {appName} App Service managed identity.
            </p>
            <StatusPill tone={status === "Connected" ? "good" : "warning"}>{status}</StatusPill>
          </div>

          <button type="button" onClick={refreshApiState}>Refresh API State</button>
        </div>

        {health && (
          <pre className="json-block">{JSON.stringify(health, null, 2)}</pre>
        )}

        {events.length > 0 ? (
          <div className="event-list">
            {events.slice(0, 8).map((event, index) => (
              <div className="event-row" key={event.event_id || event.blob_name || index}>
                <strong>{event.event_type || `${modulePrefix}.event`}</strong>
                <span>{event.blob_name || event.aggregate_id || event.event_id}</span>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty-state">
            <strong>No recent events returned yet.</strong>
            <span>Use the action buttons to generate data lake events.</span>
          </div>
        )}
      </Card>
    </>
  );
}

function Card({ title, children }) {
  return (
    <section className="card">
      <div className="card-title">
        <h2>{title}</h2>
      </div>
      {children}
    </section>
  );
}

function initialWorklists() {
  return Object.fromEntries(
    Object.entries(moduleConfigs)
      .filter(([key]) => key !== "dashboard")
      .map(([key, config]) => [key, config.rows || []])
  );
}

function App() {
  const [path, setPath] = useState(getCurrentPath());
  const [worklists, setWorklists] = useState(initialWorklists);

  const key = useMemo(() => pageKey(path), [path]);

  useEffect(() => {
    function onPopState() {
      setPath(getCurrentPath());
    }

    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  useEffect(() => {
    emitDomainEvent(`${modulePrefix}.page.viewed`, {
      path,
      page: key,
      aggregateType: "page"
    });

    document.title = key === "dashboard" ? `${appName} | teemails` : `${appName} | ${key}`;
  }, [path, key]);

  useEffect(() => {
    const dateKey = new Date().toISOString().slice(0, 10);
    const storageKey = `${modulePrefix}-table-snapshot-${dateKey}`;

    if (window.localStorage.getItem(storageKey)) {
      return;
    }

    const tables = Object.fromEntries(
      Object.entries(worklists).map(([tableName, rows]) => [
        tableName,
        rows.map((row) => ({ ...row }))
      ])
    );

    emitDomainEvent(`${modulePrefix}.table.snapshot`, {
      aggregateType: "table_snapshot",
      aggregateId: `${modulePrefix}.tables.${dateKey}`,
      tables,
      tableNames: Object.keys(tables)
    });

    window.localStorage.setItem(storageKey, "true");
  }, []);

  function navigate(nextPath) {
    window.history.pushState({}, "", nextPath);
    setPath(getCurrentPath());

    emitDomainEvent(`${modulePrefix}.app.nav_clicked`, {
      path: nextPath,
      page: pageKey(nextPath)
    });
  }

  function handleAction(moduleKey, action) {
    const config = moduleConfigs[moduleKey];
    const row = createActionRow(action, moduleKey, config);

    setWorklists((current) => ({
      ...current,
      [moduleKey]: [row, ...(current[moduleKey] || [])]
    }));

    emitDomainEvent(action.eventType, {
      aggregateType: moduleKey,
      aggregateId: row.id,
      module: config.title,
      action: action.label,
      row
    });

    emitDomainEvent(`${modulePrefix}.table.row.created`, {
      aggregateType: "table",
      aggregateId: `${modulePrefix}.${moduleKey}.${row.id}`,
      table: moduleKey,
      row
    });
  }

  let content = <DashboardPage worklists={worklists} />;

  if (key !== "dashboard" && key !== "administration") {
    content = (
      <ModulePage
        moduleKey={key}
        config={moduleConfigs[key]}
        rows={worklists[key] || []}
        onAction={handleAction}
      />
    );
  }

  if (key === "administration") {
    content = <AdministrationPage worklists={worklists} onAction={handleAction} />;
  }

  return (
    <>
      <PortfolioRibbon />

      <div className={`${classPrefix}-shell`}>
        <aside className={`${classPrefix}-sidebar`}>
          <div className={`${classPrefix}-product`}>
            <span className={`${classPrefix}-product-mark`}>{"E"}</span>
            <div>
              <strong>{appName}</strong>
              <small>{"Finance & Operations"}</small>
            </div>
          </div>

          <nav className={`${classPrefix}-nav`} aria-label={`${appName} navigation`}>
            {appNavItems.map((item) => (
              <button
                key={item.path}
                type="button"
                className={path === item.path || (item.path !== basePath && path.startsWith(item.path)) ? "active" : ""}
                onClick={() => navigate(item.path)}
              >
                {item.label}
              </button>
            ))}
          </nav>

          <div className="sidebar-footer">
            <span>Environment</span>
            <strong>Portfolio Dev</strong>
            <StatusPill tone="good">Events live</StatusPill>
          </div>
        </aside>

        <main className={`${classPrefix}-main`}>
          {content}
        </main>
      </div>
    </>
  );
}

export default App;
