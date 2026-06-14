import { Boxes, CircleDollarSign, ClipboardList, Database, FileOutput, PackageSearch, ShieldCheck, UsersRound } from "lucide-react";

const erpDashboardModules = [
  {
    label: "General Ledger",
    description: "Accounts, fiscal periods, journal governance, and close controls.",
    status: "Workflows live",
    route: "General Ledger",
    icon: CircleDollarSign,
  },
  {
    label: "Cash Management",
    description: "Bank accounts, cash ledger, cash position, and bank reconciliation.",
    status: "Reconciliation live",
    route: "Cash Management",
    icon: CircleDollarSign,
  },
  {
    label: "Subledger Posting",
    description: "Source-linked AP, AR, Cash, and Fixed Asset posting into GL.",
    status: "Workbench live",
    route: "Subledger Posting",
    icon: ClipboardList,
  },
  {
    label: "Budget Management",
    description: "Budget versions, budget lines, approval controls, and Budget vs Actual.",
    status: "Planning live",
    route: "Budget Management",
    icon: ClipboardList,
  },
  {
    label: "Forecast Management",
    description: "Forecast versions, assumptions, lifecycle controls, and Forecast vs Budget/Actual.",
    status: "Forecasting live",
    route: "Forecast Management",
    icon: ClipboardList,
  },
  {
    label: "AP",
    description: "Vendor controls, invoice matching, liabilities, and payment runs.",
    status: "Workflows live",
    route: "Accounts Payable",
    icon: FileOutput,
  },
  {
    label: "AR",
    description: "Customer billing, receivables, cash application, and aging controls.",
    status: "Workflows live",
    route: "Accounts Receivable",
    icon: UsersRound,
  },
  {
    label: "Procurement",
    description: "Purchase requisitions, purchase orders, receiving, and match readiness.",
    status: "Workflows live",
    route: "Procurement",
    icon: PackageSearch,
  },
  {
    label: "Inventory",
    description: "Item master, warehouses, transfers, cycle counts, and movement controls.",
    status: "Workflows live",
    route: "Inventory",
    icon: Boxes,
  },
  {
    label: "Fixed Assets",
    description: "Capitalization, depreciation, transfers, disposals, and asset register.",
    status: "Lifecycle workflows live",
    route: "Fixed Assets",
    icon: Database,
  },
  {
    label: "Reporting",
    description: "Trial balance, statements, Budget vs Actual, aging, valuation, and registers.",
    status: "Reports live",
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

export function ErpDashboardPage({ onNavigate }) {
  return (
    <>
      <section className="erp-module-grid" aria-label="ERP module readiness">
        {erpDashboardModules.map(({ description, icon: Icon, label, route, status }) => (
          <button className="erp-module-card" key={label} onClick={() => onNavigate(route)} type="button">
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
              ["Posting", "Active", "Subledger sources can create linked Posted GL journals."],
            ]}
          />
        </Panel>
        <Panel title="Transactional Scope" meta="ERP platform">
          <div className="empty-state tall">
            ERP module pages host modal-first workflows across GL, subledger posting, AP, AR, Procurement, Inventory, Fixed Assets, Cash, Administration, Budget, and Forecast.
          </div>
        </Panel>
      </section>
    </>
  );
}
