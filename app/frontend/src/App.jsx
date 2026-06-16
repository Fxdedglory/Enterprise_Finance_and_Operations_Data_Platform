import {
  Activity,
  AlertTriangle,
  Archive,
  Ban,
  Boxes,
  CheckCircle2,
  CircleDollarSign,
  ClipboardCheck,
  ClipboardList,
  Database,
  Edit3,
  Eye,
  Factory,
  FileOutput,
  Gauge,
  HeartPulse,
  Lock,
  PackageSearch,
  Play,
  Plus,
  RefreshCw,
  Save,
  ShieldCheck,
  Unlock,
  UsersRound,
  X,
} from "lucide-react";
import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from "react";

function lazyNamed(loader, exportName) {
  return lazy(() => loader().then((module) => ({ default: module[exportName] })));
}

const AccountsPayablePage = lazyNamed(() => import("./AccountsPayablePage.jsx"), "AccountsPayablePage");
const AccountsReceivablePage = lazyNamed(() => import("./AccountsReceivablePage.jsx"), "AccountsReceivablePage");
const AdministrationPage = lazyNamed(() => import("./AdministrationPage.jsx"), "AdministrationPage");
const AuditLogPage = lazyNamed(() => import("./AuditLogPage.jsx"), "AuditLogPage");
const BudgetManagementPage = lazyNamed(() => import("./BudgetManagementPage.jsx"), "BudgetManagementPage");
const CashManagementPage = lazyNamed(() => import("./CashManagementPage.jsx"), "CashManagementPage");
const ErpDashboardPage = lazyNamed(() => import("./ErpDashboardPage.jsx"), "ErpDashboardPage");
const FinancialReportingPage = lazyNamed(() => import("./FinancialReportingPage.jsx"), "FinancialReportingPage");
const GeneralLedgerPage = lazyNamed(() => import("./GeneralLedgerPage.jsx"), "GeneralLedgerPage");
const ForecastManagementPage = lazyNamed(() => import("./ForecastManagementPage.jsx"), "ForecastManagementPage");
const ProcurementPage = lazyNamed(() => import("./ProcurementPage.jsx"), "ProcurementPage");
const FixedAssetsPage = lazyNamed(() => import("./FixedAssetsPage.jsx"), "FixedAssetsPage");
const InventoryPage = lazyNamed(() => import("./InventoryPage.jsx"), "InventoryPage");
const SubledgerPostingWorkbenchPage = lazyNamed(
  () => import("./SubledgerPostingWorkbenchPage.jsx"),
  "SubledgerPostingWorkbenchPage",
);

function detectAppBasePath() {
  if (typeof window === "undefined") return "";
  return window.location.pathname === "/ERP" || window.location.pathname.startsWith("/ERP/")
    ? "/ERP"
    : "";
}

const configuredApiBase = import.meta.env.VITE_API_BASE_URL;
const API_BASE = configuredApiBase ? configuredApiBase.replace(/\/$/, "") : detectAppBasePath();

const defaultErpUser = "system.local";
const defaultErpRole = "System Admin";
const erpRoles = [
  "System Admin",
  "ERP Admin",
  "Controller",
  "Accountant",
  "AP Specialist",
  "AR Specialist",
  "Procurement Manager",
  "Inventory Manager",
  "Fixed Asset Manager",
  "Auditor",
];

function readLocalStorage(key, fallback) {
  if (typeof window === "undefined") return fallback;
  return window.localStorage.getItem(key) || fallback;
}

function writeLocalStorage(key, value) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(key, value);
}

function erpAuthHeaders() {
  return {
    "X-ERP-User": readLocalStorage("erpUser", defaultErpUser),
    "X-ERP-Role": readLocalStorage("erpRole", defaultErpRole),
  };
}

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
  "Subledger Posting": "/finance/subledger-posting",
  "Cash Management": "/finance/cash-management",
  "Accounts Payable": "/finance/accounts-payable",
  "Accounts Receivable": "/finance/accounts-receivable",
  Procurement: "/procurement",
  Inventory: "/inventory",
  "Fixed Assets": "/finance/fixed-assets",
  "Financial Reporting": "/reporting",
  "Budget Management": "/planning/budget-management",
  "Forecast Management": "/planning/forecast-management",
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
      ["Subledger Posting", ClipboardList],
      ["Cash Management", CircleDollarSign],
      ["Accounts Payable", FileOutput],
      ["Accounts Receivable", UsersRound],
      ["Fixed Assets", Database],
    ],
  },
  { label: "Procurement", items: [["Procurement", PackageSearch]] },
  { label: "Inventory", items: [["Inventory", Boxes]] },
  { label: "Reporting", items: [["Financial Reporting", ClipboardList], ["Budget Management", ClipboardCheck], ["Forecast Management", ClipboardList]] },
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

const sectionNavGroup = navGroups.reduce((acc, group) => {
  group.items.forEach(([label]) => {
    acc[label] = group.label;
  });
  return acc;
}, {});

const routeHelperText = {
  "ERP Dashboard": "Launcher cards stay internal to this app; production launch is still gated outside this repo.",
  "General Ledger": "Maintain accounts, fiscal periods, and journal workflows with preview before commit.",
  "Subledger Posting": "Post eligible AP, AR, Cash, Inventory, and Fixed Asset sources into linked GL journals.",
  "Cash Management": "Review bank setup, ledger activity, cash position, statements, and reconciliation readiness.",
  "Accounts Payable": "Manage vendor eligibility, invoice matching, payment runs, and audit-backed liabilities.",
  "Accounts Receivable": "Manage customer eligibility, invoice posting, credit holds, receipts, and open balances.",
  Procurement: "Convert requisitions to purchase orders, receive goods, and preserve purchasing audit evidence.",
  Inventory: "Maintain item and warehouse masters, post movements, review stock, and track cycle-count readiness.",
  "Fixed Assets": "Control asset capitalization, depreciation, transfers, disposals, and register reporting.",
  "Financial Reporting": "Read posted ERP records into close, statement, aging, valuation, and register views.",
  "Budget Management": "Govern budget versions and lines, then compare approved plans to posted GL actuals.",
  "Forecast Management": "Govern forecast versions, assumptions, and variance reporting against budget and actuals.",
  "ERP Administration": "Configure ERP foundations and review RBAC without changing production identity policy.",
  "Audit Log": "Filter append-only workflow operations without mutating records or weakening audit controls.",
  "Simulator Dashboard": "Generate and inspect local demo source data that feeds the simulator views.",
  Customers: "Inspect generated customer and sales-order source records.",
  Vendors: "Inspect generated vendor and purchase-order source records.",
  Items: "Inspect generated item master and costing source records.",
  "Simulator Inventory": "Inspect generated inventory movement, batch, and lot source records.",
  "Production Orders": "Inspect generated manufacturing order and plant status source records.",
  "Simulator Finance": "Inspect generated invoice and GL line source records.",
  "Simulator Procurement": "Inspect generated purchase order and vendor bill source records.",
  Quality: "Inspect generated inspection and nonconformance source records.",
  Exports: "Review local export batches and manifest files without deploying production integrations.",
  "Simulator Health": "Review local generator, validation, and source-data health signals.",
};

function workflowModeForSection(section) {
  if (section === "Audit Log") return "Read-only audit";
  if (section === "ERP Administration") return "Admin/RBAC review";
  if (section === "Financial Reporting") return "Read-only reporting";
  if (section === "ERP Dashboard") return "Module launcher";
  if (isErpSection(section)) return "Preview -> Commit";
  return "Simulator data";
}

function statusToken(value) {
  return String(value || "unknown")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

function tableCellValue(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (Array.isArray(value)) return `${value.length} item${value.length === 1 ? "" : "s"}`;
  if (typeof value === "object") return "Structured value";
  return String(value);
}

function annotateResponsiveTables() {
  if (typeof document === "undefined") return;
  document.querySelectorAll(".table-wrap table, .table-scroll table").forEach((table) => {
    const headers = Array.from(table.querySelectorAll("thead th")).map((header) => header.textContent?.trim() ?? "");
    if (!headers.length) return;
    table.querySelectorAll("tbody tr").forEach((row) => {
      let columnOffset = 0;
      Array.from(row.children).forEach((cell, index) => {
        const header = headers[index + columnOffset] ?? headers[index] ?? "";
        if (header) cell.setAttribute("data-label", header);
        const span = Number(cell.getAttribute("colspan") ?? "1");
        if (span > 1) columnOffset += span - 1;
      });
    });
  });
}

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

const erpPageConfig = {
  "General Ledger": {
    description: "Maintain accounts, fiscal periods, journals, and subledger-to-GL posting controls.",
    statusCards: [
      ["Chart of Accounts", "Active", "Create, edit, and status changes use ERP audit controls."],
      ["Fiscal Periods", "Active", "Open, close, and explicit reopen controls are audit-backed."],
      ["Journal Entries", "Active", "Draft through void controls are audit-backed."],
    ],
  },
  "Subledger Posting": {
    description: "Post source documents to linked GL journals.",
    statusCards: [
      ["Eligible Documents", "Active", "Posted sources are screened for links, rules, accounts, and periods."],
      ["Posting Runs", "Active", "Preview and commit create linked Posted journals."],
      ["Exceptions", "Active", "Hard errors block posting; warnings stay visible."],
    ],
  },
  "Accounts Payable": {
    description: "Manage vendors, invoices, matching, payments, and audit-backed AP workflows.",
    statusCards: [
      ["Vendor Management", "Active", "Create, hold, block, and inactive controls use ERP audit controls."],
      ["AP Invoices", "Active", "Non-PO and PO-backed invoices support match, approval, post, and void."],
      ["Payment Runs", "Active", "Posted invoices can be batched, approved, scheduled, and paid."],
    ],
  },
  "Cash Management": {
    description: "Maintain bank accounts, cash ledger entries, cash position, and reconciliation.",
    statusCards: [
      ["Bank Accounts", "Active", "Create, activate, inactivate, and close cash accounts."],
      ["Cash Ledger", "Active", "Draft, post, and void entries use preview and commit."],
      ["Cash Position", "Read Only", "Posted ledger activity reports cash by bank account."],
    ],
  },
  "Accounts Receivable": {
    description: "Manage customer master data, invoice eligibility, credit holds, and AR workflow readiness.",
    statusCards: [
      ["Customer Controls", "Active", "Customer master-data workflows use ERP preview and audit controls."],
      ["Customer Invoices", "Pending", "Invoice preview, posting, voiding, and balance updates are planned."],
      ["Cash Receipts", "Pending", "Partial, full, and unapplied receipt application will be added later."],
    ],
  },
  Procurement: {
    description: "Create requisitions and governed purchase orders before receiving and matching.",
    statusCards: [
      ["Vendor Dependency", "Available", "AP vendors provide Active-only eligibility for PO workflows."],
      ["Purchase Requisitions", "Active", "Draft through cancel controls use ERP audit controls."],
      ["Purchase Orders", "Active", "Draft through issue and cancel controls are audit-backed."],
    ],
  },
  Inventory: {
    description: "Maintain item and warehouse master data, record inventory transactions, and review derived stock balances.",
    statusCards: [
      ["Item Master", "Active", "Create, edit, block, inactive, and retire controls are audit-backed."],
      ["Warehouses", "Active", "Configuration and transaction eligibility are audit-backed."],
      ["Transactions", "Active", "Receipts, issues, transfers, adjustments, post, and void use preview."],
      ["Cycle Counts", "Pending", "Variance preview, approval, and adjustment commits are pending."],
    ],
  },
  "Fixed Assets": {
    description: "Maintain assets, depreciation, transfers, disposals, and audit-backed FA workflows.",
    statusCards: [
      ["Asset Register", "Active", "Draft acquisitions use non-mutating previews and commits."],
      ["Capitalization", "Active", "Validates service dates, open periods, and GL accounts."],
      ["Depreciation", "Active", "Generate through post controls cover straight-line schedules."],
      ["Transfers", "Active", "Movement routes through approval, post, and void controls."],
      ["Disposals", "Active", "Gain/loss preview and posting update status and book value."],
    ],
  },
  "Financial Reporting": {
    description: "Review posted ledger, AP, AR, inventory, cash, and fixed asset reports.",
    statusCards: [
      ["Trial Balance", "Active", "Posted journal lines aggregate into debit, credit, and net balances."],
      ["Financial Statements", "Active", "Statements read posted GL activity."],
      ["AP Aging", "Active", "Posted AP invoices age by open balance and currency."],
      ["Vendor Balances", "Active", "Open invoices and payments roll up by vendor."],
      ["AR Aging", "Active", "Posted AR invoices age by open balance and due date."],
      ["Customer Balances", "Active", "Open invoices and unapplied cash roll up by customer."],
      ["Inventory Valuation", "Active", "Posted inventory uses Item Master standard cost."],
      ["Fixed Asset Reports", "Active", "Asset, forecast, and disposal reports read committed FA data."],
    ],
  },
  "Budget Management": {
    description: "Maintain budgets and compare active plans to posted GL actuals.",
    statusCards: [
      ["Budget Versions", "Active", "Draft, submit, approve, activate, lock, and archive controls are audit-backed."],
      ["Budget Lines", "Active", "Draft budgets accept account, period, department, and project amounts."],
      ["Budget vs Actual", "Read Only", "Posted GL actuals compare to selected budgets without audit append."],
    ],
  },
  "ERP Administration": {
    description: "Configure approvals, terms, tax, numbering, posting, currencies, and settings.",
    statusCards: [
      ["Configuration Foundation", "Active", "Eight admin areas use modal preview, commit, and audit append."],
      ["CSV/JSON Persistence", "Active", "Configuration records write to data/erp and JSON settings."],
      ["Role Controls", "Pending", "Role-aware action gates remain a later hardening sprint."],
    ],
  },
};

const chartAccountTypes = ["Asset", "Liability", "Equity", "Revenue", "Expense"];
const cashFlowSections = ["Operating Activities", "Investing Activities", "Financing Activities", "Unclassified Cash Activity"];
const normalBalances = ["Debit", "Credit"];
const chartAccountStatuses = ["Draft", "Active", "Blocked", "Retired"];
const adminConfigStatuses = ["Draft", "Active", "Inactive", "Retired"];
const fiscalPeriodStatuses = ["Future", "Open", "Soft Closed", "Closed"];
const journalEntryStatuses = ["Draft", "Pending Approval", "Approved", "Rejected", "Posted", "Voided"];
const vendorStatuses = ["Draft", "Active", "On Hold", "Blocked", "Inactive"];
const vendorTypes = ["Supplier", "Service Provider", "Contractor", "Tax Authority", "Other"];
const vendorPaymentTerms = ["Due on Receipt", "Net 15", "Net 30", "Net 45", "Net 60"];
const vendorCurrencies = ["USD", "CAD", "EUR", "GBP", "JPY"];
const customerStatuses = ["Draft", "Active", "Credit Hold", "Blocked", "Inactive"];
const customerTypes = ["Commercial", "Government", "Healthcare", "Education", "Individual", "Other"];
const customerPaymentTerms = ["Due on Receipt", "Net 15", "Net 30", "Net 45", "Net 60"];
const customerCurrencies = ["USD", "CAD", "EUR", "GBP", "JPY"];
const arAgingBuckets = ["Current", "1-30", "31-60", "61-90", "Over 90"];
const bankAccountTypes = ["Checking", "Savings", "Money Market", "Credit Card", "Petty Cash", "Other"];
const bankAccountStatuses = ["Draft", "Active", "Inactive", "Closed"];
const cashTransactionTypes = ["Receipt", "Disbursement", "Transfer", "Adjustment", "Opening Balance"];
const cashLedgerStatuses = ["Draft", "Posted", "Voided"];
const cashDirections = ["Inflow", "Outflow"];
const bankStatementStatuses = ["Draft", "Submitted", "Voided"];
const bankReconciliationStatuses = ["Draft", "Matching", "Pending Approval", "Approved", "Posted", "Rejected", "Reopened", "Voided"];
const bankReconciliationMatchTypes = ["Exact", "Manual", "Reference Match", "Amount Match", "Date Amount Match"];
const apInvoiceTypes = ["Non-PO", "PO-Backed"];
const apPaymentStatuses = ["Not Scheduled", "Payment Scheduled", "Paid"];
const paymentMethods = ["ACH", "Check", "Wire", "Virtual Card", "Manual"];
const cashReceiptPaymentMethods = ["ACH", "Check", "Wire", "Card", "Electronic", "Cash", "Manual"];
const itemTypes = ["Inventory", "Non-Inventory", "Service", "Consumable"];
const itemValuationMethods = ["Standard Cost", "Average Cost", "FIFO"];
const itemStatuses = ["Draft", "Active", "Blocked", "Inactive", "Retired"];
const warehouseTypes = ["Main", "Distribution", "Production", "Quarantine", "Service", "Virtual"];
const warehouseStatuses = ["Draft", "Active", "Blocked", "Inactive", "Retired"];
const inventoryTransactionTypes = ["Receipt", "Issue", "Transfer", "Adjustment"];
const adjustmentDirections = ["Increase", "Decrease"];
const cycleCountTypes = ["Cycle", "Full", "Spot", "ABC"];
const fixedAssetTypes = ["Equipment", "Vehicle", "Furniture", "Building", "Leasehold Improvement", "Software", "Other"];
const fixedAssetDepreciationMethods = ["Straight Line", "None"];
const fixedAssetStatuses = ["Draft", "Active", "Impaired", "Retired", "Disposed"];
const fixedAssetCapitalizationStatuses = ["Draft", "Capitalized", "Not Capitalized"];
const depreciationScheduleStatuses = ["Draft", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"];
const fixedAssetLifecycleStatuses = ["Draft", "Pending Approval", "Approved", "Posted", "Rejected", "Voided"];
const fixedAssetDisposalMethods = ["Sale", "Scrap", "Donation", "Retirement", "Trade-In", "Loss/Theft", "Other"];
const requisitionStatuses = ["Draft", "Pending Approval", "Approved", "Rejected", "Converted to PO", "Canceled"];
const requisitionCategories = ["Supplies", "Services", "Equipment", "Maintenance", "Software", "Other"];
const requisitionCurrencies = ["USD", "CAD", "EUR", "GBP", "JPY"];
const requisitionApprovalThreshold = 5000;
const purchaseOrderStatuses = [
  "Draft",
  "Pending Approval",
  "Approved",
  "Rejected",
  "Issued",
  "Partially Received",
  "Received",
  "Closed",
  "Canceled",
];

const adminConfigSelectOptions = {
  currency: ["USD", "CAD", "EUR", "GBP", "JPY"],
  currency_code: ["USD", "CAD", "EUR", "GBP", "JPY"],
  module: ["General Ledger", "Accounts Payable", "Accounts Receivable", "Procurement", "Inventory", "Fixed Assets", "Reporting", "Administration"],
  reason_type: ["Adjustment", "Approval", "Rejection", "Void", "Retirement", "Other"],
  setting_type: ["string", "boolean", "number", "date", "json"],
  tax_type: ["Sales", "Use", "VAT", "GST", "Exempt"],
};

const adminConfigAreas = [
  {
    key: "approval-rules",
    title: "Approval Rules",
    endpoint: "approval-rules",
    idField: "approval_rule_id",
    codeField: "rule_code",
    nameField: "rule_name",
    description: "Threshold-based approval scaffolds by module, workflow, amount, currency, and approver role.",
    fields: [
      ["rule_code", "Rule code"],
      ["rule_name", "Rule name"],
      ["module", "Module"],
      ["workflow", "Workflow"],
      ["threshold_amount", "Threshold amount", "number"],
      ["currency", "Currency"],
      ["approver_role", "Approver role"],
      ["effective_date", "Effective date", "date"],
      ["retired_date", "Retired date", "date"],
    ],
    defaults: { currency: "USD", threshold_amount: "0.00", effective_date: todayIso() },
  },
  {
    key: "payment-terms",
    title: "Payment Terms",
    endpoint: "payment-terms",
    idField: "payment_terms_id",
    codeField: "terms_code",
    nameField: "terms_name",
    description: "Reusable payable and receivable terms for future module integration.",
    fields: [
      ["terms_code", "Terms code"],
      ["terms_name", "Terms name"],
      ["due_days", "Due days", "number"],
      ["discount_days", "Discount days", "number"],
      ["discount_percent", "Discount percent", "number"],
    ],
    defaults: { due_days: "30", discount_days: "0", discount_percent: "0.00" },
  },
  {
    key: "tax-codes",
    title: "Tax Codes",
    endpoint: "tax-codes",
    idField: "tax_code_id",
    codeField: "tax_code",
    nameField: "tax_name",
    description: "Tax code and rate catalog for later AP, AR, Procurement, and reporting controls.",
    fields: [
      ["tax_code", "Tax code"],
      ["tax_name", "Tax name"],
      ["tax_rate", "Tax rate", "number"],
      ["tax_type", "Tax type"],
    ],
    defaults: { tax_rate: "0.00", tax_type: "Sales" },
  },
  {
    key: "numbering-sequences",
    title: "Numbering Sequences",
    endpoint: "numbering-sequences",
    idField: "numbering_sequence_id",
    codeField: "sequence_code",
    nameField: "document_type",
    description: "Document numbering scaffold with prefix, next number, and padding preview.",
    fields: [
      ["sequence_code", "Sequence code"],
      ["module", "Module"],
      ["document_type", "Document type"],
      ["prefix", "Prefix"],
      ["next_number", "Next number", "number"],
      ["padding", "Padding", "number"],
    ],
    defaults: { next_number: "1", padding: "5" },
  },
  {
    key: "reason-codes",
    title: "Reason Codes",
    endpoint: "reason-codes",
    idField: "reason_code_id",
    codeField: "reason_code",
    nameField: "reason_name",
    description: "Action reason catalog by module and workflow for future controlled transitions.",
    fields: [
      ["reason_code", "Reason code"],
      ["reason_name", "Reason name"],
      ["module", "Module"],
      ["workflow", "Workflow"],
      ["reason_type", "Reason type"],
    ],
    defaults: { reason_type: "Adjustment" },
  },
  {
    key: "posting-rules",
    title: "Posting Rules",
    endpoint: "posting-rules",
    idField: "posting_rule_id",
    codeField: "rule_code",
    nameField: "workflow",
    description: "Debit and credit account defaults validated against Active posting GL accounts.",
    fields: [
      ["rule_code", "Rule code"],
      ["module", "Module"],
      ["workflow", "Workflow"],
      ["debit_account_code", "Debit account"],
      ["credit_account_code", "Credit account"],
    ],
    defaults: {},
  },
  {
    key: "currencies",
    title: "Currencies",
    endpoint: "currencies",
    idField: "currency_id",
    codeField: "currency_code",
    nameField: "currency_name",
    description: "Currency catalog with uppercase ISO-style codes and decimal precision.",
    fields: [
      ["currency_code", "Currency code"],
      ["currency_name", "Currency name"],
      ["decimal_places", "Decimal places", "number"],
    ],
    defaults: { currency_code: "USD", decimal_places: "2" },
  },
  {
    key: "module-settings",
    title: "Module Settings",
    endpoint: "module-settings",
    idField: "setting_id",
    codeField: "setting_key",
    nameField: "module",
    description: "Typed module-level key/value settings stored in JSON for later workflow consumption.",
    fields: [
      ["module", "Module"],
      ["setting_key", "Setting key"],
      ["setting_value", "Setting value"],
      ["setting_type", "Setting type"],
    ],
    defaults: { setting_type: "string" },
  },
];

const erpRoleMatrix = [
  ["System Admin", "All ERP permissions across administration, workflows, reports, close, and audit log."],
  ["ERP Admin", "Administration configuration, Cash Management configuration, module/report read, preview, and audit log read."],
  ["Controller", "General Ledger approvals/posting/voids, Cash Management post/void, financial close, reports, and audit log read."],
  ["Accountant", "General Ledger and Cash Management workflow commits, previews, module reads, and reports without admin rights."],
  ["AP Specialist", "Accounts Payable vendor, invoice, payment run, Cash Management read, AP report, and AP action scope."],
  ["AR Specialist", "Accounts Receivable customer, invoice, cash receipt, Cash Management read, AR report, and AR action scope."],
  ["Procurement Manager", "Requisition, purchase order, receiving, procurement preview, and commit scope."],
  ["Inventory Manager", "Inventory items, warehouses, transactions, cycle counts, and inventory posting scope."],
  ["Fixed Asset Manager", "Fixed asset register, depreciation, transfer, disposal, and posting scope."],
  ["Auditor", "Read-only module, report, and audit log access. Mutating commits are disabled."],
];

function canManageAdminConfig(role) {
  return ["System Admin", "ERP Admin"].includes(role);
}

function defaultAuditLogFilters() {
  return {
    module: "",
    domain: "",
    workflow: "",
    action: "",
    record_type: "",
    record_id: "",
    actor: "",
    start_date: "",
    end_date: "",
    confirm_generation: "",
    status_before: "",
    status_after: "",
  };
}

function auditLogQueryString(filters) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== "") params.set(key, value);
  });
  params.set("limit", "250");
  return params.toString();
}

function defaultAnalyticsEventFilters() {
  return {
    module: "",
    domain: "",
    workflow: "",
    action: "",
    record_type: "",
    record_id: "",
    actor: "",
    role: "",
    start_date: "",
    end_date: "",
    status_before: "",
    status_after: "",
    source_workflow: "",
    source_operation_id: "",
  };
}

function defaultAnalyticsLineageForm() {
  return {
    record_type: "chart_of_account",
    record_id: "",
  };
}

function analyticsQueryString(filters, limit = "") {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== "") params.set(key, value);
  });
  if (limit) params.set("limit", limit);
  return params.toString();
}

async function getJson(path) {
  const response = await fetch(apiUrl(path), { headers: { Accept: "application/json", ...erpAuthHeaders() } });
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  return response.json();
}

function defaultAdminConfigData() {
  return adminConfigAreas.reduce((acc, area) => {
    acc[area.key] = [];
    return acc;
  }, {});
}

function adminConfigArea(areaKey) {
  return adminConfigAreas.find((area) => area.key === areaKey) ?? adminConfigAreas[0];
}

function defaultAdminConfigForm(areaKey, record = {}) {
  const area = adminConfigArea(areaKey);
  return {
    ...area.defaults,
    ...area.fields.reduce((acc, [field]) => {
      acc[field] = record[field] ?? area.defaults[field] ?? "";
      return acc;
    }, {}),
    status: record.status ?? "Draft",
    actor: record.updated_by || record.created_by || "erp.admin@example.com",
  };
}

function adminConfigRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      status: modal.targetStatus,
      actor: form.actor,
      retired_date: form.retired_date,
    };
  }
  const area = adminConfigArea(modal?.areaKey);
  return {
    ...area.fields.reduce((acc, [field]) => {
      acc[field] = form[field] ?? "";
      return acc;
    }, {}),
    status: form.status,
    actor: form.actor,
  };
}

function defaultChartAccountForm(account = {}) {
  return {
    account_code: account.account_code ?? "",
    account_name: account.account_name ?? "",
    account_type: account.account_type ?? "Asset",
    normal_balance: account.normal_balance ?? "Debit",
    parent_account_code: account.parent_account_code ?? "",
    is_posting_account: account.is_posting_account ?? true,
    status: account.status ?? "Draft",
    effective_date: account.effective_date || todayIso(),
    retired_date: account.retired_date ?? "",
    actor: account.updated_by || account.created_by || "erp.user@example.com",
  };
}

function defaultFiscalPeriodForm(period = {}) {
  return {
    fiscal_year: period.fiscal_year ?? String(new Date().getFullYear()),
    period_number: period.period_number ?? "",
    period_name: period.period_name ?? "",
    start_date: period.start_date || todayIso(),
    end_date: period.end_date || todayIso(),
    status: period.status ?? "Future",
    is_adjustment_period: period.is_adjustment_period ?? false,
    actor: period.updated_by || period.created_by || "erp.user@example.com",
  };
}

function defaultJournalLine(line = {}, index = 1) {
  return {
    account_code: line.account_code ?? "",
    department: line.department ?? "",
    project: line.project ?? "",
    debit: line.debit ?? (index === 1 ? "100.00" : "0.00"),
    credit: line.credit ?? (index === 2 ? "100.00" : "0.00"),
    memo: line.memo ?? "",
  };
}

function defaultJournalEntryForm(journal = {}) {
  const sourceLines = Array.isArray(journal.lines) && journal.lines.length ? journal.lines : [{}, {}];
  return {
    journal_number: journal.journal_number ?? "",
    journal_date: journal.journal_date || todayIso(),
    posting_date: journal.posting_date || todayIso(),
    period_id: journal.period_id ?? "",
    source: journal.source ?? "Manual",
    description: journal.description ?? "",
    actor: journal.updated_by || journal.created_by || "erp.user@example.com",
    reason: "",
    lines: sourceLines.map((line, index) => defaultJournalLine(line, index + 1)),
  };
}

function defaultVendorForm(vendor = {}) {
  return {
    vendor_number: vendor.vendor_number ?? "",
    vendor_name: vendor.vendor_name ?? "",
    vendor_type: vendor.vendor_type ?? "Supplier",
    tax_id: vendor.tax_id ?? "",
    payment_terms: vendor.payment_terms ?? "Net 30",
    default_currency: vendor.default_currency ?? "USD",
    status: vendor.status ?? "Draft",
    address_line1: vendor.address_line1 ?? "",
    address_line2: vendor.address_line2 ?? "",
    city: vendor.city ?? "",
    state: vendor.state ?? "",
    postal_code: vendor.postal_code ?? "",
    country: vendor.country ?? "US",
    contact_name: vendor.contact_name ?? "",
    contact_email: vendor.contact_email ?? "",
    contact_phone: vendor.contact_phone ?? "",
    banking_reference: vendor.banking_reference ?? "",
    actor: vendor.updated_by || vendor.created_by || "erp.user@example.com",
  };
}

function defaultCustomerForm(customer = {}) {
  return {
    customer_number: customer.customer_number ?? "",
    customer_name: customer.customer_name ?? "",
    customer_type: customer.customer_type ?? "Commercial",
    tax_id: customer.tax_id ?? "",
    payment_terms: customer.payment_terms ?? "Net 30",
    default_currency: customer.default_currency ?? "USD",
    credit_limit: customer.credit_limit ?? "0.00",
    status: customer.status ?? "Draft",
    billing_address_line1: customer.billing_address_line1 ?? "",
    billing_address_line2: customer.billing_address_line2 ?? "",
    billing_city: customer.billing_city ?? "",
    billing_state: customer.billing_state ?? "",
    billing_postal_code: customer.billing_postal_code ?? "",
    billing_country: customer.billing_country ?? "US",
    shipping_address_line1: customer.shipping_address_line1 ?? "",
    shipping_address_line2: customer.shipping_address_line2 ?? "",
    shipping_city: customer.shipping_city ?? "",
    shipping_state: customer.shipping_state ?? "",
    shipping_postal_code: customer.shipping_postal_code ?? "",
    shipping_country: customer.shipping_country ?? customer.billing_country ?? "US",
    contact_name: customer.contact_name ?? "",
    contact_email: customer.contact_email ?? "",
    contact_phone: customer.contact_phone ?? "",
    actor: customer.updated_by || customer.created_by || "erp.user@example.com",
  };
}

function defaultArInvoiceLine(line = {}) {
  const quantity = line.quantity ?? "1";
  const unitPrice = line.unit_price ?? "0.00";
  return {
    item_description: line.item_description ?? "",
    category: line.category ?? "Services",
    quantity,
    unit_price: unitPrice,
    line_amount: line.line_amount ?? "",
    revenue_account_code: line.revenue_account_code ?? "",
    department: line.department ?? "",
    project: line.project ?? "",
    memo: line.memo ?? "",
  };
}

function defaultArInvoiceForm(invoice = {}) {
  const sourceLines = Array.isArray(invoice.lines) && invoice.lines.length ? invoice.lines : [{}];
  return {
    invoice_number: invoice.invoice_number ?? "",
    customer_id: invoice.customer_id ?? "",
    invoice_date: invoice.invoice_date || todayIso(),
    due_date: invoice.due_date || todayIso(),
    posting_date: invoice.posting_date || todayIso(),
    period_id: invoice.period_id ?? "",
    payment_terms: invoice.payment_terms ?? "Net 30",
    currency: invoice.currency ?? "USD",
    tax_amount: invoice.tax_amount ?? "0.00",
    shipping_amount: invoice.shipping_amount ?? "0.00",
    discount_amount: invoice.discount_amount ?? "0.00",
    credit_hold_override: invoice.credit_hold_override ?? false,
    credit_hold_override_reason: invoice.credit_hold_override_reason ?? "",
    notes: invoice.notes ?? "",
    actor: invoice.updated_by || invoice.created_by || "ar.user@example.com",
    reason: "",
    lines: sourceLines.map((line) => defaultArInvoiceLine(line)),
  };
}

function cashReceiptApplicationReduction(line) {
  const applicationAmount = Number(line.application_amount || 0);
  const discountTaken = Number(line.discount_taken || 0);
  const writeoffAmount = Number(line.writeoff_amount || 0);
  const safeApplication = Number.isFinite(applicationAmount) ? applicationAmount : 0;
  const safeDiscount = Number.isFinite(discountTaken) ? discountTaken : 0;
  const safeWriteoff = Number.isFinite(writeoffAmount) ? writeoffAmount : 0;
  return safeApplication + safeDiscount + safeWriteoff;
}

function cashReceiptOpenAfter(line) {
  const openBefore = Number(line.invoice_open_amount_before || 0);
  const safeOpenBefore = Number.isFinite(openBefore) ? openBefore : 0;
  return (safeOpenBefore - cashReceiptApplicationReduction(line)).toFixed(2);
}

function defaultCashReceiptApplication(line = {}, invoice = null) {
  const source = invoice ?? line;
  const applicationAmount = line.application_amount ?? source.suggested_application_amount ?? source.open_amount ?? "0.00";
  const discountTaken = line.discount_taken ?? "0.00";
  const writeoffAmount = line.writeoff_amount ?? "0.00";
  const openBefore = line.invoice_open_amount_before ?? source.open_amount ?? "0.00";
  const nextLine = {
    ar_invoice_id: line.ar_invoice_id ?? source.ar_invoice_id ?? "",
    invoice_number: line.invoice_number ?? source.invoice_number ?? "",
    customer_id: line.customer_id ?? source.customer_id ?? "",
    customer_number: line.customer_number ?? source.customer_number ?? "",
    invoice_total_amount: line.invoice_total_amount ?? source.total_amount ?? "0.00",
    invoice_open_amount_before: openBefore,
    application_amount: applicationAmount,
    discount_taken: discountTaken,
    writeoff_amount: writeoffAmount,
    invoice_open_amount_after: line.invoice_open_amount_after ?? "0.00",
    invoice_payment_status_before: line.invoice_payment_status_before ?? source.payment_status ?? "Unpaid",
    invoice_payment_status_after: line.invoice_payment_status_after ?? source.payment_status ?? "Unpaid",
    memo: line.memo ?? "",
  };
  return {
    ...nextLine,
    invoice_open_amount_after: line.invoice_open_amount_after ?? cashReceiptOpenAfter(nextLine),
  };
}

function defaultCashReceiptForm(receipt = {}) {
  const sourceApplications = Array.isArray(receipt.applications) && receipt.applications.length
    ? receipt.applications
    : [];
  return {
    receipt_number: receipt.receipt_number ?? "",
    customer_id: receipt.customer_id ?? "",
    receipt_date: receipt.receipt_date || todayIso(),
    posting_date: receipt.posting_date || todayIso(),
    period_id: receipt.period_id ?? "",
    payment_method: receipt.payment_method ?? "ACH",
    payment_reference: receipt.payment_reference ?? "",
    currency: receipt.currency ?? "USD",
    receipt_amount: receipt.receipt_amount ?? "0.00",
    notes: receipt.notes ?? "",
    actor: receipt.updated_by || receipt.created_by || "ar.receipts@example.com",
    void_reason: "",
    selected_invoice_id: "",
    applications: sourceApplications.map((line) => defaultCashReceiptApplication(line)),
  };
}

function defaultBankAccountForm(account = {}) {
  return {
    bank_account_code: account.bank_account_code ?? "",
    bank_account_name: account.bank_account_name ?? "",
    bank_name: account.bank_name ?? "",
    account_type: account.account_type ?? "Checking",
    currency: account.currency ?? "USD",
    gl_account_code: account.gl_account_code ?? "",
    status: account.status ?? "Draft",
    opening_balance: account.opening_balance ?? "0.00",
    opening_balance_date: account.opening_balance_date || todayIso(),
    masked_account_number: account.masked_account_number ?? "",
    routing_reference: account.routing_reference ?? "",
    notes: account.notes ?? "",
    actor: account.updated_by || account.created_by || "cash.manager@example.com",
  };
}

function defaultCashLedgerEntryForm(entry = {}, bankAccount = null) {
  const selectedBank = bankAccount ?? entry;
  return {
    cash_entry_number: entry.cash_entry_number ?? "",
    bank_account_id: entry.bank_account_id ?? selectedBank?.bank_account_id ?? "",
    bank_account_code: entry.bank_account_code ?? selectedBank?.bank_account_code ?? "",
    transaction_date: entry.transaction_date || todayIso(),
    posting_date: entry.posting_date || todayIso(),
    period_id: entry.period_id ?? "",
    transaction_type: entry.transaction_type ?? "Receipt",
    direction: entry.direction ?? "Inflow",
    source_module: entry.source_module ?? "Manual",
    source_document_type: entry.source_document_type ?? "",
    source_document_id: entry.source_document_id ?? "",
    payment_method: entry.payment_method ?? "ACH",
    payment_reference: entry.payment_reference ?? "",
    currency: entry.currency ?? selectedBank?.currency ?? "USD",
    amount: entry.amount ?? "0.00",
    debit_account_code: entry.debit_account_code ?? selectedBank?.gl_account_code ?? "",
    credit_account_code: entry.credit_account_code ?? "",
    memo: entry.memo ?? "",
    actor: entry.updated_by || entry.created_by || "cash.manager@example.com",
    void_reason: "",
  };
}

function defaultCashPositionFilters(filters = {}) {
  return {
    as_of_date: filters.as_of_date ?? todayIso(),
    bank_account_code: filters.bank_account_code ?? "",
    currency: filters.currency ?? "",
    account_type: filters.account_type ?? "",
    status: filters.status ?? "",
    include_inactive: filters.include_inactive ?? false,
    include_zero_balance: filters.include_zero_balance ?? true,
  };
}

function defaultBankStatementLine(line = {}, index = 0, bankAccount = null) {
  return {
    line_number: line.line_number ?? String(index + 1),
    transaction_date: line.transaction_date || todayIso(),
    description: line.description ?? "",
    reference_number: line.reference_number ?? "",
    direction: line.direction ?? "Inflow",
    amount: line.amount ?? "0.00",
    currency: line.currency ?? bankAccount?.currency ?? "USD",
    running_balance: line.running_balance ?? "",
    memo: line.memo ?? "",
  };
}

function defaultBankStatementForm(statement = {}, bankAccount = null) {
  const selectedBank = bankAccount ?? statement;
  const sourceLines = Array.isArray(statement.lines) && statement.lines.length
    ? statement.lines
    : Array.isArray(statement.bank_statement_lines) && statement.bank_statement_lines.length
      ? statement.bank_statement_lines
      : [];
  return {
    statement_number: statement.statement_number ?? "",
    bank_account_id: statement.bank_account_id ?? selectedBank?.bank_account_id ?? "",
    bank_account_code: statement.bank_account_code ?? selectedBank?.bank_account_code ?? "",
    statement_start_date: statement.statement_start_date || todayIso(),
    statement_end_date: statement.statement_end_date || todayIso(),
    opening_balance: statement.opening_balance ?? selectedBank?.current_balance ?? "0.00",
    closing_balance: statement.closing_balance ?? selectedBank?.current_balance ?? "0.00",
    currency: statement.currency ?? selectedBank?.currency ?? "USD",
    source_type: statement.source_type ?? "Manual",
    notes: statement.notes ?? "",
    actor: statement.updated_by || statement.created_by || "cash.reconciliation@example.com",
    void_reason: "",
    lines: sourceLines.length
      ? sourceLines.map((line, index) => defaultBankStatementLine(line, index, selectedBank))
      : [defaultBankStatementLine({}, 0, selectedBank)],
  };
}

function defaultBankReconciliationForm(reconciliation = {}, bankAccount = null, statement = null) {
  const selectedBank = bankAccount ?? reconciliation;
  const selectedStatement = statement ?? reconciliation;
  return {
    reconciliation_number: reconciliation.reconciliation_number ?? "",
    bank_account_id: reconciliation.bank_account_id ?? selectedBank?.bank_account_id ?? "",
    bank_account_code: reconciliation.bank_account_code ?? selectedBank?.bank_account_code ?? "",
    bank_statement_id: reconciliation.bank_statement_id ?? selectedStatement?.bank_statement_id ?? "",
    reconciliation_date: reconciliation.reconciliation_date || selectedStatement?.statement_end_date || todayIso(),
    actor: reconciliation.updated_by || reconciliation.created_by || "cash.reconciliation@example.com",
    rejection_reason: "",
    reopen_reason: "",
    void_reason: "",
    use_suggestions: true,
    matches: [],
  };
}

function defaultBankReconciliationStatusFilters(filters = {}) {
  return {
    as_of_date: filters.as_of_date ?? todayIso(),
    bank_account_code: filters.bank_account_code ?? "",
    currency: filters.currency ?? "",
    status: filters.status ?? "",
    include_zero_activity: filters.include_zero_activity ?? true,
  };
}

function defaultApInvoiceLine(line = {}) {
  const quantity = line.quantity_invoiced ?? line.quantity_received ?? "1";
  const unitPrice = line.unit_price ?? "0.00";
  return {
    po_line_id: line.po_line_id ?? "",
    receipt_line_id: line.receipt_line_id ?? "",
    item_description: line.item_description ?? "",
    category: line.category ?? "Services",
    quantity_invoiced: quantity,
    quantity_received: line.quantity_received ?? "0",
    unit_price: unitPrice,
    line_amount: line.line_amount ?? "",
    gl_account_code: line.gl_account_code ?? "",
    department: line.department ?? "",
    project: line.project ?? "",
    memo: line.memo ?? "",
  };
}

function defaultApInvoiceForm(invoice = {}, sourceOrder = null) {
  const sourceLines = Array.isArray(invoice.lines) && invoice.lines.length
    ? invoice.lines
    : Array.isArray(sourceOrder?.lines) && sourceOrder.lines.length
    ? sourceOrder.lines.filter((line) => Number(line.quantity_received || 0) > 0)
    : [{}];
  return {
    invoice_number: invoice.invoice_number ?? "",
    vendor_id: invoice.vendor_id ?? sourceOrder?.vendor_id ?? "",
    vendor_invoice_number: invoice.vendor_invoice_number ?? "",
    invoice_type: invoice.invoice_type ?? (sourceOrder ? "PO-Backed" : "Non-PO"),
    po_id: invoice.po_id ?? sourceOrder?.po_id ?? "",
    receipt_id: invoice.receipt_id ?? "",
    invoice_date: invoice.invoice_date || todayIso(),
    due_date: invoice.due_date || todayIso(),
    posting_date: invoice.posting_date || todayIso(),
    period_id: invoice.period_id ?? "",
    payment_terms: invoice.payment_terms ?? "Net 30",
    currency: invoice.currency ?? "USD",
    tax_amount: invoice.tax_amount ?? "0.00",
    shipping_amount: invoice.shipping_amount ?? "0.00",
    hold_reason: invoice.hold_reason ?? "",
    actor: invoice.updated_by || invoice.created_by || "erp.user@example.com",
    reason: "",
    lines: sourceLines.map((line) => defaultApInvoiceLine(line)),
  };
}

function defaultPaymentRunLine(line = {}, invoice = null) {
  const source = invoice ?? line;
  const paymentAmount = line.payment_amount ?? source.suggested_payment_amount ?? source.open_amount ?? source.total_amount ?? "0.00";
  const discountAmount = line.discount_amount ?? "0.00";
  return {
    ap_invoice_id: line.ap_invoice_id ?? source.ap_invoice_id ?? "",
    invoice_number: line.invoice_number ?? source.invoice_number ?? "",
    vendor_id: line.vendor_id ?? source.vendor_id ?? "",
    vendor_invoice_number: line.vendor_invoice_number ?? source.vendor_invoice_number ?? "",
    due_date: line.due_date ?? source.due_date ?? "",
    invoice_total_amount: line.invoice_total_amount ?? source.total_amount ?? source.open_amount ?? "0.00",
    payment_amount: paymentAmount,
    discount_amount: discountAmount,
    net_payment_amount: line.net_payment_amount ?? (Number(paymentAmount || 0) - Number(discountAmount || 0)).toFixed(2),
    payment_status_before: line.payment_status_before ?? source.payment_status ?? "Not Scheduled",
    payment_status_after: line.payment_status_after ?? source.payment_status ?? "Not Scheduled",
    memo: line.memo ?? "",
  };
}

function defaultPaymentRunForm(paymentRun = {}) {
  const sourceLines = Array.isArray(paymentRun.lines) && paymentRun.lines.length ? paymentRun.lines : [];
  return {
    payment_run_number: paymentRun.payment_run_number ?? "",
    payment_date: paymentRun.payment_date || todayIso(),
    payment_method: paymentRun.payment_method ?? "ACH",
    currency: paymentRun.currency ?? "USD",
    payment_reference: paymentRun.payment_reference ?? "",
    notes: paymentRun.notes ?? "",
    actor: paymentRun.updated_by || paymentRun.created_by || "ap.payments@example.com",
    reason: "",
    selected_invoice_id: "",
    lines: sourceLines.map((line) => defaultPaymentRunLine(line)),
  };
}

function defaultInventoryItemForm(item = {}) {
  const itemType = item.item_type ?? "Inventory";
  return {
    item_number: item.item_number ?? "",
    item_name: item.item_name ?? "",
    item_type: itemType,
    category: item.category ?? "",
    uom: item.uom ?? "EA",
    track_inventory: item.track_inventory ?? ["Inventory", "Consumable"].includes(itemType),
    standard_cost: item.standard_cost ?? "0.00",
    valuation_method: item.valuation_method ?? "Standard Cost",
    default_purchase_account_code: item.default_purchase_account_code ?? "",
    inventory_asset_account_code: item.inventory_asset_account_code ?? "",
    cogs_account_code: item.cogs_account_code ?? "",
    status: item.status ?? "Draft",
    effective_date: item.effective_date || todayIso(),
    retired_date: item.retired_date ?? "",
    actor: item.updated_by || item.created_by || "inventory.manager@example.com",
  };
}

function defaultWarehouseForm(warehouse = {}) {
  return {
    warehouse_code: warehouse.warehouse_code ?? "",
    warehouse_name: warehouse.warehouse_name ?? "",
    warehouse_type: warehouse.warehouse_type ?? "Main",
    site_code: warehouse.site_code ?? "",
    status: warehouse.status ?? "Draft",
    manager: warehouse.manager ?? "",
    address_line1: warehouse.address_line1 ?? "",
    address_line2: warehouse.address_line2 ?? "",
    city: warehouse.city ?? "",
    state: warehouse.state ?? "",
    postal_code: warehouse.postal_code ?? "",
    country: warehouse.country ?? "US",
    allow_negative_stock: warehouse.allow_negative_stock ?? false,
    actor: warehouse.updated_by || warehouse.created_by || "warehouse.manager@example.com",
  };
}

function defaultFixedAssetForm(asset = {}) {
  return {
    asset_id: asset.asset_id ?? "",
    asset_number: asset.asset_number ?? "",
    asset_name: asset.asset_name ?? "",
    asset_category: asset.asset_category ?? "",
    asset_type: asset.asset_type ?? "Equipment",
    description: asset.description ?? "",
    acquisition_date: asset.acquisition_date || todayIso(),
    placed_in_service_date: asset.placed_in_service_date ?? "",
    posting_date: asset.posting_date || "",
    period_id: asset.period_id ?? "",
    acquisition_cost: asset.acquisition_cost ?? "0.00",
    salvage_value: asset.salvage_value ?? "0.00",
    useful_life_months: asset.useful_life_months ?? "60",
    depreciation_method: asset.depreciation_method ?? "Straight Line",
    depreciation_start_date: asset.depreciation_start_date ?? "",
    location: asset.location ?? "",
    department: asset.department ?? "",
    custodian: asset.custodian ?? "",
    vendor_id: asset.vendor_id ?? "",
    ap_invoice_id: asset.ap_invoice_id ?? "",
    po_id: asset.po_id ?? "",
    serial_number: asset.serial_number ?? "",
    manufacturer: asset.manufacturer ?? "",
    model: asset.model ?? "",
    asset_account_code: asset.asset_account_code ?? "",
    accumulated_depreciation_account_code: asset.accumulated_depreciation_account_code ?? "",
    depreciation_expense_account_code: asset.depreciation_expense_account_code ?? "",
    gain_loss_account_code: asset.gain_loss_account_code ?? "",
    notes: asset.notes ?? "",
    status: asset.status ?? "Draft",
    capitalization_status: asset.capitalization_status ?? "Draft",
    retired_date: asset.retired_at ?? "",
    actor: asset.updated_by || asset.created_by || asset.capitalized_by || "fixed.assets@example.com",
  };
}

function defaultDepreciationScheduleForm(schedule = {}, asset = null, openPeriod = null) {
  const sourceAsset = asset ?? schedule;
  return {
    depreciation_schedule_id: schedule.depreciation_schedule_id ?? "",
    schedule_number: schedule.schedule_number ?? "",
    asset_id: schedule.asset_id ?? sourceAsset.asset_id ?? "",
    asset_number: schedule.asset_number ?? sourceAsset.asset_number ?? "",
    asset_name: schedule.asset_name ?? sourceAsset.asset_name ?? "",
    depreciation_start_date:
      schedule.depreciation_start_date ?? sourceAsset.depreciation_start_date ?? sourceAsset.placed_in_service_date ?? "",
    notes: schedule.notes ?? "",
    posting_date: schedule.posting_date || openPeriod?.start_date || todayIso(),
    period_id: schedule.period_id || openPeriod?.period_id || "",
    reason: schedule.rejection_reason || schedule.void_reason || "",
    actor: schedule.updated_by || schedule.created_by || schedule.submitted_by || "fixed.assets@example.com",
  };
}

function defaultFixedAssetTransferForm(transfer = {}, asset = null) {
  const sourceAsset = asset ?? transfer;
  return {
    fixed_asset_transfer_id: transfer.fixed_asset_transfer_id ?? "",
    transfer_number: transfer.transfer_number ?? "",
    asset_id: transfer.asset_id ?? sourceAsset.asset_id ?? "",
    asset_number: transfer.asset_number ?? sourceAsset.asset_number ?? "",
    asset_name: transfer.asset_name ?? sourceAsset.asset_name ?? "",
    transfer_date: transfer.transfer_date || todayIso(),
    from_location: transfer.from_location ?? sourceAsset.location ?? "",
    to_location: transfer.to_location ?? sourceAsset.location ?? "",
    from_department: transfer.from_department ?? sourceAsset.department ?? "",
    to_department: transfer.to_department ?? sourceAsset.department ?? "",
    from_custodian: transfer.from_custodian ?? sourceAsset.custodian ?? "",
    to_custodian: transfer.to_custodian ?? sourceAsset.custodian ?? "",
    reason_code: transfer.reason_code ?? "",
    notes: transfer.notes ?? "",
    reason: transfer.rejection_reason || transfer.void_reason || "",
    actor: transfer.updated_by || transfer.created_by || transfer.submitted_by || "fixed.assets@example.com",
  };
}

function defaultFixedAssetDisposalForm(disposal = {}, asset = null, openPeriod = null) {
  const sourceAsset = asset ?? disposal;
  return {
    fixed_asset_disposal_id: disposal.fixed_asset_disposal_id ?? "",
    disposal_number: disposal.disposal_number ?? "",
    asset_id: disposal.asset_id ?? sourceAsset.asset_id ?? "",
    asset_number: disposal.asset_number ?? sourceAsset.asset_number ?? "",
    asset_name: disposal.asset_name ?? sourceAsset.asset_name ?? "",
    disposal_date: disposal.disposal_date || todayIso(),
    posting_date: disposal.posting_date || openPeriod?.start_date || todayIso(),
    period_id: disposal.period_id || openPeriod?.period_id || "",
    disposal_method: disposal.disposal_method ?? "Sale",
    acquisition_cost: disposal.acquisition_cost ?? sourceAsset.acquisition_cost ?? "0.00",
    accumulated_depreciation: disposal.accumulated_depreciation ?? sourceAsset.accumulated_depreciation ?? "0.00",
    net_book_value_before_disposal:
      disposal.net_book_value_before_disposal ?? sourceAsset.net_book_value ?? "0.00",
    disposal_proceeds: disposal.disposal_proceeds ?? "0.00",
    disposal_costs: disposal.disposal_costs ?? "0.00",
    gain_loss_amount: disposal.gain_loss_amount ?? "",
    asset_account_code: disposal.asset_account_code ?? sourceAsset.asset_account_code ?? "",
    accumulated_depreciation_account_code:
      disposal.accumulated_depreciation_account_code ?? sourceAsset.accumulated_depreciation_account_code ?? "",
    gain_loss_account_code: disposal.gain_loss_account_code ?? sourceAsset.gain_loss_account_code ?? "",
    cash_or_receivable_account_code: disposal.cash_or_receivable_account_code ?? "",
    buyer_or_recipient: disposal.buyer_or_recipient ?? "",
    reference_number: disposal.reference_number ?? "",
    notes: disposal.notes ?? "",
    reason: disposal.rejection_reason || disposal.void_reason || "",
    actor: disposal.updated_by || disposal.created_by || disposal.submitted_by || "fixed.assets@example.com",
  };
}

function defaultInventoryTransactionLine(line = {}, item = null) {
  const source = item ?? line;
  return {
    item_id: line.item_id ?? source.item_id ?? "",
    item_number: line.item_number ?? source.item_number ?? "",
    source_warehouse_id: line.source_warehouse_id ?? "",
    source_warehouse_code: line.source_warehouse_code ?? "",
    destination_warehouse_id: line.destination_warehouse_id ?? "",
    destination_warehouse_code: line.destination_warehouse_code ?? "",
    quantity: line.quantity ?? "1",
    unit_cost: line.unit_cost ?? source.standard_cost ?? "0.00",
    total_cost: line.total_cost ?? "",
    movement_direction: line.movement_direction ?? "Increase",
    memo: line.memo ?? "",
  };
}

function defaultInventoryTransactionForm(transaction = {}) {
  const sourceLines = Array.isArray(transaction.lines) && transaction.lines.length ? transaction.lines : [{}];
  return {
    transaction_number: transaction.transaction_number ?? "",
    transaction_type: transaction.transaction_type ?? "Receipt",
    transaction_date: transaction.transaction_date || todayIso(),
    source_document_type: transaction.source_document_type ?? "Manual",
    source_document_id: transaction.source_document_id ?? "",
    reason_code: transaction.reason_code ?? "",
    memo: transaction.memo ?? "",
    actor: transaction.updated_by || transaction.created_by || transaction.posted_by || "inventory.manager@example.com",
    void_reason: "",
    lines: sourceLines.map((line) => defaultInventoryTransactionLine(line)),
  };
}

function defaultCycleCountLine(line = {}, item = null, warehouse = null, stockBalances = []) {
  const source = item ?? line;
  const warehouseId = line.warehouse_id ?? warehouse?.warehouse_id ?? "";
  const balance = stockBalances.find(
    (candidate) => candidate.item_id === (source.item_id ?? line.item_id) && candidate.warehouse_id === warehouseId,
  );
  return {
    cycle_count_line_id: line.cycle_count_line_id ?? "",
    item_id: line.item_id ?? source.item_id ?? "",
    item_number: line.item_number ?? source.item_number ?? "",
    item_name: line.item_name ?? source.item_name ?? "",
    warehouse_id: warehouseId,
    warehouse_code: line.warehouse_code ?? warehouse?.warehouse_code ?? "",
    system_quantity: line.system_quantity ?? balance?.quantity_on_hand ?? "0",
    counted_quantity: line.counted_quantity ?? "",
    variance_quantity: line.variance_quantity ?? "",
    unit_cost: line.unit_cost ?? source.standard_cost ?? "0.00",
    variance_value: line.variance_value ?? "",
    variance_reason_code: line.variance_reason_code ?? "",
    memo: line.memo ?? "",
  };
}

function defaultCycleCountForm(cycleCount = {}) {
  const sourceLines = Array.isArray(cycleCount.lines) && cycleCount.lines.length ? cycleCount.lines : [];
  return {
    count_number: cycleCount.count_number ?? "",
    count_type: cycleCount.count_type ?? "Cycle",
    warehouse_id: cycleCount.warehouse_id ?? "",
    warehouse_code: cycleCount.warehouse_code ?? "",
    count_date: cycleCount.count_date || todayIso(),
    variance_threshold_quantity: cycleCount.variance_threshold_quantity ?? "0",
    variance_threshold_value: cycleCount.variance_threshold_value ?? "0.00",
    notes: cycleCount.notes ?? "",
    actor: cycleCount.updated_by || cycleCount.created_by || cycleCount.started_by || "inventory.manager@example.com",
    reason: cycleCount.rejection_reason || cycleCount.cancel_reason || "",
    lines: sourceLines.map((line) => defaultCycleCountLine(line)),
  };
}

function defaultRequisitionLine(line = {}) {
  return {
    item_description: line.item_description ?? "",
    category: line.category ?? "Supplies",
    quantity: line.quantity ?? "1",
    unit_price: line.unit_price ?? "0.00",
    gl_account_code: line.gl_account_code ?? "",
    department: line.department ?? "",
    project: line.project ?? "",
    memo: line.memo ?? "",
  };
}

function defaultPurchaseRequisitionForm(requisition = {}) {
  const sourceLines = Array.isArray(requisition.lines) && requisition.lines.length ? requisition.lines : [{}];
  return {
    requisition_number: requisition.requisition_number ?? "",
    requester: requisition.requester ?? "",
    department: requisition.department ?? "",
    cost_center: requisition.cost_center ?? "",
    requested_date: requisition.requested_date || todayIso(),
    needed_by_date: requisition.needed_by_date || todayIso(),
    preferred_vendor_id: requisition.preferred_vendor_id ?? "",
    business_justification: requisition.business_justification ?? "",
    currency: requisition.currency ?? "USD",
    actor: requisition.updated_by || requisition.created_by || "erp.user@example.com",
    reason: "",
    lines: sourceLines.map((line) => defaultRequisitionLine(line)),
  };
}

function defaultPurchaseOrderLine(line = {}) {
  return {
    source_requisition_line_id: line.source_requisition_line_id ?? line.requisition_line_id ?? "",
    item_description: line.item_description ?? "",
    category: line.category ?? "Supplies",
    quantity_ordered: line.quantity_ordered ?? line.quantity ?? "1",
    quantity_received: line.quantity_received ?? "0",
    unit_price: line.unit_price ?? "0.00",
    gl_account_code: line.gl_account_code ?? "",
    department: line.department ?? "",
    project: line.project ?? "",
    memo: line.memo ?? "",
  };
}

function defaultPurchaseOrderForm(order = {}, sourceRequisition = null) {
  const sourceLines = Array.isArray(order.lines) && order.lines.length
    ? order.lines
    : Array.isArray(sourceRequisition?.lines) && sourceRequisition.lines.length
    ? sourceRequisition.lines
    : [{}];
  return {
    po_number: order.po_number ?? "",
    source_requisition_id: order.source_requisition_id ?? sourceRequisition?.requisition_id ?? "",
    vendor_id: order.vendor_id ?? sourceRequisition?.preferred_vendor_id ?? "",
    buyer: order.buyer ?? sourceRequisition?.requester ?? "",
    department: order.department ?? sourceRequisition?.department ?? "",
    cost_center: order.cost_center ?? sourceRequisition?.cost_center ?? "",
    order_date: order.order_date || todayIso(),
    expected_delivery_date: order.expected_delivery_date || sourceRequisition?.needed_by_date || todayIso(),
    payment_terms: order.payment_terms ?? "Net 30",
    currency: order.currency ?? sourceRequisition?.currency ?? "USD",
    tax_amount: order.tax_amount ?? "0.00",
    shipping_amount: order.shipping_amount ?? "0.00",
    notes: order.notes ?? "",
    actor: order.updated_by || order.created_by || "erp.user@example.com",
    reason: "",
    lines: sourceLines.map((line) => defaultPurchaseOrderLine(line)),
  };
}

const emptyTrialBalanceReport = {
  report: "Trial Balance",
  status: "ok",
  rows: [],
  row_count: 0,
  total_debits: "0.00",
  total_credits: "0.00",
  total_net_debits: "0.00",
  total_net_credits: "0.00",
  is_balanced: true,
  generated_at: "",
  filters_applied: {},
};

const emptyGlDetailReport = {
  report: "GL Detail",
  status: "ok",
  rows: [],
  row_count: 0,
  journal_count: 0,
  account_count: 0,
  total_debits: "0.00",
  total_credits: "0.00",
  total_net_debits: "0.00",
  total_net_credits: "0.00",
  is_balanced: true,
  generated_at: "",
  filters_applied: {},
  report_basis: "posted_journals",
};

const emptyJournalRegisterReport = {
  report: "Journal Register",
  status: "ok",
  rows: [],
  row_count: 0,
  journal_count: 0,
  line_count: 0,
  total_debits: "0.00",
  total_credits: "0.00",
  posted_journal_count: 0,
  draft_journal_count: 0,
  pending_approval_journal_count: 0,
  approved_journal_count: 0,
  rejected_journal_count: 0,
  voided_journal_count: 0,
  generated_at: "",
  filters_applied: {},
};

const emptyIncomeStatementReport = {
  report: "Income Statement",
  status: "ok",
  rows: [],
  row_count: 0,
  total_revenue: "0.00",
  total_expense: "0.00",
  gross_profit: "0.00",
  gross_profit_available: false,
  gross_profit_note: "not_available_without_cost_of_goods_sold_classification",
  operating_income: "0.00",
  operating_income_available: false,
  operating_income_note: "not_available_without_operating_classification",
  net_income: "0.00",
  generated_at: "",
  fiscal_year: "",
  period_id: "",
  period_status: "",
  close_status: "",
  close_run_number: "",
  filters_applied: {},
  report_basis: "posted_journals",
  report_basis_note: "Posted journal entries only are included.",
};

const emptyBalanceSheetReport = {
  report: "Balance Sheet",
  status: "ok",
  rows: [],
  row_count: 0,
  total_assets: "0.00",
  total_liabilities: "0.00",
  total_equity: "0.00",
  current_period_net_income: "0.00",
  liabilities_and_equity: "0.00",
  accounting_equation_difference: "0.00",
  is_balanced: true,
  generated_at: "",
  as_of_date: "",
  fiscal_year: "",
  period_id: "",
  period_status: "",
  close_status: "",
  close_run_number: "",
  filters_applied: {},
  report_basis: "posted_journals",
  report_basis_note: "Posted journal entries only are included.",
};

const emptyCashFlowStatementReport = {
  report: "Cash Flow Statement",
  status: "ok",
  rows: [],
  row_count: 0,
  beginning_cash_balance: "0.00",
  operating_cash_flow: "0.00",
  investing_cash_flow: "0.00",
  financing_cash_flow: "0.00",
  unclassified_cash_flow: "0.00",
  net_change_in_cash: "0.00",
  ending_cash_balance: "0.00",
  calculated_ending_cash_balance: "0.00",
  cash_reconciliation_difference: "0.00",
  is_reconciled: true,
  cash_account_count: 0,
  generated_at: "",
  fiscal_year: "",
  period_id: "",
  start_date: "",
  end_date: "",
  period_status: "",
  close_status: "",
  close_run_number: "",
  filters_applied: {},
  report_basis: "posted_journals",
  report_basis_note: "Posted journal entries only are included.",
  mapping_basis: "financial_statement_mappings_json_with_safe_defaults",
  mapping_status: "cash_accounts_missing",
  mapping_message: "",
  cash_account_codes: [],
};

const emptyCashPositionReport = {
  status: "ok",
  generated_at: "",
  as_of_date: "",
  account_count: 0,
  currency: "",
  total_opening_balance: "0.00",
  total_inflows: "0.00",
  total_outflows: "0.00",
  total_net_activity: "0.00",
  total_cash_balance: "0.00",
  filters_applied: {},
  report_basis: "Opening balance plus Posted cash ledger activity; Draft and Voided entries are excluded.",
  rows: [],
  source_references: {
    ap_payment_obligations: [],
    ar_unapplied_cash: { unapplied_cash_amount: "0.00", receipts: [], count: 0 },
  },
};

const emptyBankReconciliationStatusReport = {
  status: "ok",
  generated_at: "",
  as_of_date: "",
  account_count: 0,
  reconciled_account_count: 0,
  unreconciled_account_count: 0,
  total_book_balance: "0.00",
  total_statement_balance: "0.00",
  total_reconciliation_difference: "0.00",
  filters_applied: {},
  report_basis: "Read-only status over Active bank accounts, Submitted statements, Posted cash ledger entries, and committed reconciliation matches.",
  rows: [],
};

const emptyInventoryValuationReport = {
  report: "Inventory Valuation",
  status: "ok",
  rows: [],
  total_quantity_on_hand: "0",
  total_inventory_value: "0.00",
  row_count: 0,
  item_count: 0,
  warehouse_count: 0,
  missing_cost_count: 0,
  generated_at: "",
  as_of_date: "",
  filters_applied: {},
  valuation_method_basis: "Standard Cost",
};

const emptyArAgingReport = {
  report: "AR Aging",
  status: "ok",
  rows: [],
  row_count: 0,
  as_of_date: "",
  currency: "",
  current_amount: "0.00",
  bucket_1_30_amount: "0.00",
  bucket_31_60_amount: "0.00",
  bucket_61_90_amount: "0.00",
  bucket_over_90_amount: "0.00",
  total_open_amount: "0.00",
  invoice_count: 0,
  customer_count: 0,
  totals_by_currency: [],
  generated_at: "",
  filters_applied: {},
};

const emptyCustomerBalanceReport = {
  report: "Customer Balances",
  status: "ok",
  rows: [],
  row_count: 0,
  as_of_date: "",
  currency: "",
  customer_count: 0,
  open_invoice_count: 0,
  total_open_amount: "0.00",
  total_current_amount: "0.00",
  total_past_due_amount: "0.00",
  total_unapplied_cash_amount: "0.00",
  total_net_balance: "0.00",
  credit_hold_customer_count: 0,
  totals_by_currency: [],
  generated_at: "",
  filters_applied: {},
};

const emptyApAgingReport = {
  report: "AP Aging",
  status: "ok",
  rows: [],
  row_count: 0,
  as_of_date: "",
  currency: "",
  current_amount: "0.00",
  bucket_1_30_amount: "0.00",
  bucket_31_60_amount: "0.00",
  bucket_61_90_amount: "0.00",
  bucket_over_90_amount: "0.00",
  total_open_amount: "0.00",
  total_scheduled_amount: "0.00",
  total_paid_amount: "0.00",
  invoice_count: 0,
  vendor_count: 0,
  totals_by_currency: [],
  generated_at: "",
  filters_applied: {},
};

const emptyVendorBalanceReport = {
  report: "Vendor Balances",
  status: "ok",
  rows: [],
  row_count: 0,
  as_of_date: "",
  currency: "",
  vendor_count: 0,
  open_invoice_count: 0,
  total_invoice_amount: "0.00",
  total_open_amount: "0.00",
  total_current_amount: "0.00",
  total_past_due_amount: "0.00",
  total_scheduled_payment_amount: "0.00",
  total_paid_amount: "0.00",
  total_net_payable_balance: "0.00",
  blocked_or_on_hold_vendor_count: 0,
  totals_by_currency: [],
  generated_at: "",
  filters_applied: {},
};

const emptyFixedAssetRegisterReport = {
  report: "Fixed Asset Register",
  status: "ok",
  rows: [],
  row_count: 0,
  asset_count: 0,
  active_asset_count: 0,
  disposed_asset_count: 0,
  retired_asset_count: 0,
  total_acquisition_cost: "0.00",
  total_depreciable_basis: "0.00",
  total_accumulated_depreciation: "0.00",
  total_net_book_value: "0.00",
  generated_at: "",
  as_of_date: "",
  filters_applied: {},
};

const emptyFixedAssetForecastReport = {
  report: "Depreciation Forecast",
  status: "ok",
  rows: [],
  row_count: 0,
  forecast_line_count: 0,
  asset_count: 0,
  total_remaining_depreciable_amount: "0.00",
  total_forecast_depreciation_amount: "0.00",
  generated_at: "",
  as_of_date: "",
  filters_applied: {},
};

const emptyFixedAssetDisposalReport = {
  report: "Fixed Asset Disposal Register",
  status: "ok",
  rows: [],
  row_count: 0,
  disposal_count: 0,
  posted_disposal_count: 0,
  total_acquisition_cost: "0.00",
  total_accumulated_depreciation: "0.00",
  total_net_book_value_before_disposal: "0.00",
  total_disposal_proceeds: "0.00",
  total_disposal_costs: "0.00",
  total_gain_loss_amount: "0.00",
  generated_at: "",
  filters_applied: {},
};

const emptyFinancialCloseDashboard = {
  status: "ok",
  periods: [],
  runs: [],
  latest_run: null,
  latest_results: [],
  summary: {
    run_count: 0,
    ready_count: 0,
    blocked_count: 0,
    soft_closed_count: 0,
    closed_count: 0,
    latest_hard_blockers: 0,
    latest_warnings: 0,
    latest_passes: 0,
  },
  generated_at: "",
};

function defaultTrialBalanceFilters() {
  return {
    fiscal_year: "",
    period_id: "",
    start_date: "",
    end_date: "",
    account_code: "",
    account_type: "",
    include_zero_activity: false,
  };
}

function defaultGlDetailFilters() {
  return {
    fiscal_year: "",
    period_id: "",
    start_date: "",
    end_date: "",
    account_code: "",
    account_type: "",
    department: "",
    project: "",
    source: "",
    include_unposted: false,
  };
}

function defaultJournalRegisterFilters() {
  return {
    fiscal_year: "",
    period_id: "",
    start_date: "",
    end_date: "",
    source: "",
    journal_status: "",
    journal_number: "",
    created_by: "",
    approved_by: "",
    posted_by: "",
  };
}

function defaultIncomeStatementFilters() {
  return {
    fiscal_year: "",
    period_id: "",
    start_date: "",
    end_date: "",
    as_of_date: "",
    department: "",
    project: "",
    account_code: "",
    account_type: "",
    include_zero_activity: false,
    include_unposted: false,
  };
}

function defaultBalanceSheetFilters() {
  return {
    fiscal_year: "",
    period_id: "",
    start_date: "",
    end_date: "",
    as_of_date: "",
    department: "",
    project: "",
    account_code: "",
    account_type: "",
    include_zero_activity: false,
    include_unposted: false,
  };
}

function defaultCashFlowStatementFilters() {
  return {
    fiscal_year: "",
    period_id: "",
    start_date: "",
    end_date: "",
    as_of_date: "",
    department: "",
    project: "",
    cash_account_code: "",
    section: "",
    include_zero_activity: false,
    include_unposted: false,
  };
}

function defaultInventoryValuationFilters() {
  return {
    as_of_date: "",
    item_id: "",
    item_number: "",
    warehouse_id: "",
    warehouse_code: "",
    category: "",
    item_type: "",
    valuation_method: "",
    include_zero_quantity: false,
  };
}

function defaultArAgingFilters() {
  return {
    as_of_date: todayIso(),
    customer_id: "",
    customer_number: "",
    customer_status: "",
    currency: "",
    aging_bucket: "",
    include_zero_balance: false,
  };
}

function defaultCustomerBalanceFilters() {
  return {
    as_of_date: todayIso(),
    customer_id: "",
    customer_number: "",
    customer_status: "",
    currency: "",
    include_zero_balance: false,
    include_unapplied_cash: true,
  };
}

function defaultApAgingFilters() {
  return {
    as_of_date: todayIso(),
    vendor_id: "",
    vendor_number: "",
    vendor_status: "",
    currency: "",
    aging_bucket: "",
    payment_status: "",
    include_zero_balance: false,
    include_scheduled_payments: true,
  };
}

function defaultVendorBalanceFilters() {
  return {
    as_of_date: todayIso(),
    vendor_id: "",
    vendor_number: "",
    vendor_status: "",
    currency: "",
    include_zero_balance: false,
    include_scheduled_payments: true,
  };
}

function defaultFixedAssetRegisterFilters() {
  return {
    as_of_date: todayIso(),
    asset_number: "",
    asset_category: "",
    asset_type: "",
    status: "",
    department: "",
    location: "",
    include_disposed: false,
    include_retired: false,
  };
}

function defaultFixedAssetForecastFilters() {
  return {
    as_of_date: todayIso(),
    asset_number: "",
    asset_category: "",
    asset_type: "",
    depreciation_method: "",
    department: "",
    location: "",
  };
}

function defaultFixedAssetDisposalFilters() {
  return {
    start_date: "",
    end_date: "",
    asset_number: "",
    asset_category: "",
    disposal_method: "",
    status: "",
    approval_status: "",
  };
}

function defaultFinancialCloseForm(periods = []) {
  const currentYear = String(new Date().getFullYear());
  const selectedPeriod = periods.find((period) => ["Open", "Soft Closed"].includes(period.status)) ?? periods[0] ?? {};
  const fiscalYear = selectedPeriod.fiscal_year ?? currentYear;
  const periodNumber = selectedPeriod.period_number ?? "";
  return {
    close_run_number: `FC-${fiscalYear}${periodNumber ? `-${String(periodNumber).padStart(2, "0")}` : ""}`,
    fiscal_year: fiscalYear,
    period_id: selectedPeriod.period_id ?? "",
    actor: "finance.close@example.com",
    notes: "Financial close readiness review",
    reason: "",
  };
}

function financialCloseRequestBody(form) {
  return {
    close_run_number: form.close_run_number,
    fiscal_year: form.fiscal_year,
    period_id: form.period_id,
    actor: form.actor,
    notes: form.notes,
    reason: form.reason,
  };
}

function financialCloseWorkflowPath(action, phase) {
  return `/api/erp/financial-close/${action}/${phase}`;
}

function validationErrorsFromPayload(payload) {
  const detailErrors = payload?.detail?.errors;
  if (Array.isArray(detailErrors)) return detailErrors;
  const validationErrors = payload?.validation?.errors;
  if (Array.isArray(validationErrors)) return validationErrors;
  const detail = payload?.detail;
  if (detail?.message) {
    return [{ field: "workflow", message: detail.message, code: detail.status ?? "error" }];
  }
  if (typeof detail === "string") {
    return [{ field: "workflow", message: detail, code: "error" }];
  }
  return [];
}

function chartAccountRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      status: modal.targetStatus,
      actor: form.actor,
      retired_date: form.retired_date,
    };
  }
  const common = {
    account_name: form.account_name,
    account_type: form.account_type,
    normal_balance: form.normal_balance,
    parent_account_code: form.parent_account_code,
    is_posting_account: Boolean(form.is_posting_account),
    effective_date: form.effective_date,
    retired_date: form.retired_date,
    actor: form.actor,
  };
  if (modal?.mode === "edit") return common;
  return {
    account_code: form.account_code,
    status: form.status,
    ...common,
  };
}

function chartAccountWorkflowPath(modal, phase) {
  const basePath = "/api/erp/gl/chart-of-accounts";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.account.account_id}/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.account.account_id}/status/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function fiscalPeriodRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      status: modal.targetStatus,
      actor: form.actor,
      reopen: Boolean(modal.reopen),
    };
  }
  const common = {
    period_name: form.period_name,
    start_date: form.start_date,
    end_date: form.end_date,
    is_adjustment_period: Boolean(form.is_adjustment_period),
    actor: form.actor,
  };
  if (modal?.mode === "edit") return common;
  return {
    fiscal_year: form.fiscal_year,
    period_number: form.period_number,
    status: form.status,
    ...common,
  };
}

function fiscalPeriodWorkflowPath(modal, phase) {
  const basePath = "/api/erp/gl/fiscal-periods";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.period.period_id}/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.period.period_id}/status/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function journalEntryRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      actor: form.actor,
      reason: form.reason,
    };
  }
  const common = {
    journal_date: form.journal_date,
    posting_date: form.posting_date,
    period_id: form.period_id,
    source: form.source,
    description: form.description,
    actor: form.actor,
    lines: form.lines.map((line) => ({
      account_code: line.account_code,
      department: line.department,
      project: line.project,
      debit: line.debit,
      credit: line.credit,
      memo: line.memo,
    })),
  };
  if (modal?.mode === "edit") return common;
  return {
    journal_number: form.journal_number,
    ...common,
  };
}

function journalEntryWorkflowPath(modal, phase) {
  const basePath = "/api/erp/gl/journal-entries";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.journal.journal_id}/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.journal.journal_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function vendorRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      status: modal.targetStatus,
      actor: form.actor,
    };
  }
  const common = {
    vendor_name: form.vendor_name,
    vendor_type: form.vendor_type,
    tax_id: form.tax_id,
    payment_terms: form.payment_terms,
    default_currency: form.default_currency,
    address_line1: form.address_line1,
    address_line2: form.address_line2,
    city: form.city,
    state: form.state,
    postal_code: form.postal_code,
    country: form.country,
    contact_name: form.contact_name,
    contact_email: form.contact_email,
    contact_phone: form.contact_phone,
    banking_reference: form.banking_reference,
    actor: form.actor,
  };
  if (modal?.mode === "edit") return common;
  return {
    vendor_number: form.vendor_number,
    status: form.status,
    ...common,
  };
}

function vendorWorkflowPath(modal, phase) {
  const basePath = "/api/erp/ap/vendors";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.vendor.vendor_id}/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.vendor.vendor_id}/status/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function customerRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      status: modal.targetStatus,
      actor: form.actor,
    };
  }
  const common = {
    customer_name: form.customer_name,
    customer_type: form.customer_type,
    tax_id: form.tax_id,
    payment_terms: form.payment_terms,
    default_currency: form.default_currency,
    credit_limit: form.credit_limit,
    billing_address_line1: form.billing_address_line1,
    billing_address_line2: form.billing_address_line2,
    billing_city: form.billing_city,
    billing_state: form.billing_state,
    billing_postal_code: form.billing_postal_code,
    billing_country: form.billing_country,
    shipping_address_line1: form.shipping_address_line1,
    shipping_address_line2: form.shipping_address_line2,
    shipping_city: form.shipping_city,
    shipping_state: form.shipping_state,
    shipping_postal_code: form.shipping_postal_code,
    shipping_country: form.shipping_country,
    contact_name: form.contact_name,
    contact_email: form.contact_email,
    contact_phone: form.contact_phone,
    actor: form.actor,
  };
  if (modal?.mode === "edit") return common;
  return {
    customer_number: form.customer_number,
    status: form.status,
    ...common,
  };
}

function customerWorkflowPath(modal, phase) {
  const basePath = "/api/erp/ar/customers";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.customer.customer_id}/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.customer.customer_id}/status/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function arInvoiceLineAmount(line) {
  const quantity = Number(line.quantity || 0);
  const unitPrice = Number(line.unit_price || 0);
  if (!Number.isFinite(quantity) || !Number.isFinite(unitPrice)) return "0.00";
  return (quantity * unitPrice).toFixed(2);
}

function arInvoiceTotals(form, status = "") {
  const subtotal = form.lines.reduce((total, line) => total + Number(arInvoiceLineAmount(line)), 0);
  const tax = Number(form.tax_amount || 0);
  const shipping = Number(form.shipping_amount || 0);
  const discount = Number(form.discount_amount || 0);
  const safeTax = Number.isFinite(tax) ? tax : 0;
  const safeShipping = Number.isFinite(shipping) ? shipping : 0;
  const safeDiscount = Number.isFinite(discount) ? discount : 0;
  const total = subtotal + safeTax + safeShipping - safeDiscount;
  return {
    subtotal,
    tax: safeTax,
    shipping: safeShipping,
    discount: safeDiscount,
    total,
    open: status === "Posted" ? total : 0,
  };
}

function arInvoiceRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      reason: form.reason,
      posting_date: form.posting_date,
      period_id: form.period_id,
      credit_hold_override: form.credit_hold_override,
      credit_hold_override_reason: form.credit_hold_override_reason,
    };
  }
  const common = {
    customer_id: form.customer_id,
    invoice_date: form.invoice_date,
    due_date: form.due_date,
    posting_date: form.posting_date,
    period_id: form.period_id,
    payment_terms: form.payment_terms,
    currency: form.currency,
    tax_amount: form.tax_amount,
    shipping_amount: form.shipping_amount,
    discount_amount: form.discount_amount,
    credit_hold_override: form.credit_hold_override,
    credit_hold_override_reason: form.credit_hold_override_reason,
    notes: form.notes,
    actor: form.actor,
    lines: form.lines.map((line) => ({
      item_description: line.item_description,
      category: line.category,
      quantity: line.quantity,
      unit_price: line.unit_price,
      line_amount: arInvoiceLineAmount(line),
      revenue_account_code: line.revenue_account_code,
      department: line.department,
      project: line.project,
      memo: line.memo,
    })),
  };
  if (modal?.mode === "edit") return common;
  return {
    invoice_number: form.invoice_number,
    ...common,
  };
}

function arInvoiceWorkflowPath(modal, phase) {
  const basePath = "/api/erp/ar/invoices";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.invoice.ar_invoice_id}/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.invoice.ar_invoice_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function cashReceiptTotals(form) {
  const receiptAmount = Number(form.receipt_amount || 0);
  const appliedAmount = form.applications.reduce(
    (sum, line) => sum + Number(line.application_amount || 0),
    0,
  );
  const invoiceReduction = form.applications.reduce(
    (sum, line) => sum + cashReceiptApplicationReduction(line),
    0,
  );
  const safeReceipt = Number.isFinite(receiptAmount) ? receiptAmount : 0;
  const safeApplied = Number.isFinite(appliedAmount) ? appliedAmount : 0;
  const safeReduction = Number.isFinite(invoiceReduction) ? invoiceReduction : 0;
  return {
    receiptAmount: safeReceipt,
    appliedAmount: safeApplied,
    invoiceReduction: safeReduction,
    unappliedAmount: safeReceipt - safeApplied,
    applicationCount: form.applications.length,
  };
}

function cashReceiptRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      posting_date: form.posting_date,
      period_id: form.period_id,
      void_reason: form.void_reason,
    };
  }
  if (modal?.mode === "apply") {
    return {
      actor: form.actor,
      applications: form.applications.map((line) => ({
        ar_invoice_id: line.ar_invoice_id,
        application_amount: line.application_amount,
        discount_taken: line.discount_taken,
        writeoff_amount: line.writeoff_amount,
        memo: line.memo,
      })),
    };
  }
  const common = {
    customer_id: form.customer_id,
    receipt_date: form.receipt_date,
    posting_date: form.posting_date,
    period_id: form.period_id,
    payment_method: form.payment_method,
    payment_reference: form.payment_reference,
    currency: form.currency,
    receipt_amount: form.receipt_amount,
    notes: form.notes,
    actor: form.actor,
    applications: form.applications.map((line) => ({
      ar_invoice_id: line.ar_invoice_id,
      application_amount: line.application_amount,
      discount_taken: line.discount_taken,
      writeoff_amount: line.writeoff_amount,
      memo: line.memo,
    })),
  };
  if (modal?.mode === "edit") return common;
  return {
    receipt_number: form.receipt_number,
    ...common,
  };
}

function cashReceiptWorkflowPath(modal, phase) {
  const basePath = "/api/erp/ar/cash-receipts";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.cashReceipt.cash_receipt_id}/${phase}`;
  }
  if (modal?.mode === "apply") {
    return `${basePath}/${modal.cashReceipt.cash_receipt_id}/apply/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.cashReceipt.cash_receipt_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function bankAccountRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      status: modal.targetStatus,
      actor: form.actor,
    };
  }
  const common = {
    bank_account_name: form.bank_account_name,
    bank_name: form.bank_name,
    account_type: form.account_type,
    currency: form.currency,
    gl_account_code: form.gl_account_code,
    opening_balance: form.opening_balance,
    opening_balance_date: form.opening_balance_date,
    masked_account_number: form.masked_account_number,
    routing_reference: form.routing_reference,
    notes: form.notes,
    actor: form.actor,
  };
  if (modal?.mode === "edit") return common;
  return {
    bank_account_code: form.bank_account_code,
    status: form.status,
    ...common,
  };
}

function bankAccountWorkflowPath(modal, phase) {
  const basePath = "/api/erp/cash/bank-accounts";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.bankAccount.bank_account_id}/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.bankAccount.bank_account_id}/status/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function cashLedgerEntryRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      posting_date: form.posting_date,
      period_id: form.period_id,
      void_reason: form.void_reason,
    };
  }
  return {
    cash_entry_number: form.cash_entry_number,
    bank_account_id: form.bank_account_id,
    bank_account_code: form.bank_account_code,
    transaction_date: form.transaction_date,
    posting_date: form.posting_date,
    period_id: form.period_id,
    transaction_type: form.transaction_type,
    direction: form.direction,
    source_module: form.source_module,
    source_document_type: form.source_document_type,
    source_document_id: form.source_document_id,
    payment_method: form.payment_method,
    payment_reference: form.payment_reference,
    currency: form.currency,
    amount: form.amount,
    debit_account_code: form.debit_account_code,
    credit_account_code: form.credit_account_code,
    memo: form.memo,
    actor: form.actor,
  };
}

function cashLedgerEntryWorkflowPath(modal, phase) {
  const basePath = "/api/erp/cash/ledger-entries";
  if (modal?.mode === "action") {
    return `${basePath}/${modal.entry.cash_ledger_entry_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function cashPositionQuery(filters) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (typeof value === "boolean") {
      if (value) params.set(key, "true");
      return;
    }
    if (value !== "") params.set(key, value);
  });
  const query = params.toString();
  return query ? `?${query}` : "";
}

function bankStatementRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      void_reason: form.void_reason,
    };
  }
  const common = {
    bank_account_id: form.bank_account_id,
    bank_account_code: form.bank_account_code,
    statement_start_date: form.statement_start_date,
    statement_end_date: form.statement_end_date,
    opening_balance: form.opening_balance,
    closing_balance: form.closing_balance,
    currency: form.currency,
    source_type: form.source_type,
    notes: form.notes,
    actor: form.actor,
    lines: form.lines.map((line) => ({
      line_number: line.line_number,
      transaction_date: line.transaction_date,
      description: line.description,
      reference_number: line.reference_number,
      direction: line.direction,
      amount: line.amount,
      currency: line.currency,
      running_balance: line.running_balance,
      memo: line.memo,
    })),
  };
  if (modal?.mode === "edit") return common;
  return {
    statement_number: form.statement_number,
    ...common,
  };
}

function bankStatementWorkflowPath(modal, phase) {
  const basePath = "/api/erp/cash/bank-statements";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.statement.bank_statement_id}/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.statement.bank_statement_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function bankReconciliationRequestBody(form, modal) {
  if (modal?.mode === "match") {
    return {
      actor: form.actor,
      use_suggestions: form.use_suggestions,
      matches: form.matches.map((match) => ({
        bank_statement_line_id: match.bank_statement_line_id,
        cash_ledger_entry_id: match.cash_ledger_entry_id,
        match_type: match.match_type,
        memo: match.memo,
      })),
    };
  }
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      rejection_reason: form.rejection_reason,
      reopen_reason: form.reopen_reason,
      void_reason: form.void_reason,
    };
  }
  const common = {
    bank_account_id: form.bank_account_id,
    bank_account_code: form.bank_account_code,
    bank_statement_id: form.bank_statement_id,
    reconciliation_date: form.reconciliation_date,
    actor: form.actor,
  };
  if (modal?.mode === "edit") {
    return {
      reconciliation_date: form.reconciliation_date,
      actor: form.actor,
    };
  }
  return {
    reconciliation_number: form.reconciliation_number,
    ...common,
  };
}

function bankReconciliationWorkflowPath(modal, phase) {
  const basePath = "/api/erp/cash/bank-reconciliations";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.reconciliation.bank_reconciliation_id}/${phase}`;
  }
  if (modal?.mode === "match") {
    return `${basePath}/${modal.reconciliation.bank_reconciliation_id}/match/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.reconciliation.bank_reconciliation_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function bankReconciliationStatusQuery(filters) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (typeof value === "boolean") {
      if (value) params.set(key, "true");
      return;
    }
    if (value !== "") params.set(key, value);
  });
  const query = params.toString();
  return query ? `?${query}` : "";
}

function apInvoiceLineAmount(line) {
  const quantity = Number(line.quantity_invoiced || 0);
  const unitPrice = Number(line.unit_price || 0);
  if (!Number.isFinite(quantity) || !Number.isFinite(unitPrice)) return "0.00";
  return (quantity * unitPrice).toFixed(2);
}

function apInvoiceTotals(form) {
  const subtotal = form.lines.reduce((total, line) => total + Number(apInvoiceLineAmount(line)), 0);
  const tax = Number(form.tax_amount || 0);
  const shipping = Number(form.shipping_amount || 0);
  return {
    subtotal,
    tax: Number.isFinite(tax) ? tax : 0,
    shipping: Number.isFinite(shipping) ? shipping : 0,
    total: subtotal + (Number.isFinite(tax) ? tax : 0) + (Number.isFinite(shipping) ? shipping : 0),
  };
}

function apInvoiceRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      reason: form.reason,
      posting_date: form.posting_date,
      period_id: form.period_id,
    };
  }
  const common = {
    vendor_id: form.vendor_id,
    vendor_invoice_number: form.vendor_invoice_number,
    invoice_type: form.invoice_type,
    po_id: form.invoice_type === "PO-Backed" ? form.po_id : "",
    receipt_id: form.invoice_type === "PO-Backed" ? form.receipt_id : "",
    invoice_date: form.invoice_date,
    due_date: form.due_date,
    posting_date: form.posting_date,
    period_id: form.period_id,
    payment_terms: form.payment_terms,
    currency: form.currency,
    tax_amount: form.tax_amount,
    shipping_amount: form.shipping_amount,
    hold_reason: form.hold_reason,
    actor: form.actor,
    lines: form.lines.map((line) => ({
      po_line_id: form.invoice_type === "PO-Backed" ? line.po_line_id : "",
      receipt_line_id: form.invoice_type === "PO-Backed" ? line.receipt_line_id : "",
      item_description: line.item_description,
      category: line.category,
      quantity_invoiced: line.quantity_invoiced,
      unit_price: line.unit_price,
      line_amount: apInvoiceLineAmount(line),
      gl_account_code: line.gl_account_code,
      department: line.department,
      project: line.project,
      memo: line.memo,
    })),
  };
  if (modal?.mode === "edit") return common;
  return {
    invoice_number: form.invoice_number,
    ...common,
  };
}

function apInvoiceWorkflowPath(modal, phase) {
  const basePath = "/api/erp/ap/invoices";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.invoice.ap_invoice_id}/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.invoice.ap_invoice_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function paymentRunLineNet(line) {
  const paymentAmount = Number(line.payment_amount || 0);
  const discountAmount = Number(line.discount_amount || 0);
  if (!Number.isFinite(paymentAmount) || !Number.isFinite(discountAmount)) return "0.00";
  return (paymentAmount - discountAmount).toFixed(2);
}

function paymentRunTotals(form) {
  const total = form.lines.reduce((sum, line) => sum + Number(paymentRunLineNet(line)), 0);
  return {
    invoiceCount: form.lines.length,
    totalPaymentAmount: Number.isFinite(total) ? total : 0,
  };
}

function paymentRunRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      reason: form.reason,
      payment_reference: form.payment_reference,
    };
  }
  const common = {
    payment_date: form.payment_date,
    payment_method: form.payment_method,
    currency: form.currency,
    payment_reference: form.payment_reference,
    notes: form.notes,
    actor: form.actor,
    lines: form.lines.map((line) => ({
      ap_invoice_id: line.ap_invoice_id,
      payment_amount: line.payment_amount,
      discount_amount: line.discount_amount,
      memo: line.memo,
    })),
  };
  if (modal?.mode === "edit") return common;
  return {
    payment_run_number: form.payment_run_number,
    ...common,
  };
}

function paymentRunWorkflowPath(modal, phase) {
  const basePath = "/api/erp/ap/payment-runs";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.paymentRun.payment_run_id}/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.paymentRun.payment_run_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function inventoryItemRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      status: modal.targetStatus,
      actor: form.actor,
      retired_date: form.retired_date,
    };
  }
  const common = {
    item_name: form.item_name,
    item_type: form.item_type,
    category: form.category,
    uom: form.uom,
    track_inventory: Boolean(form.track_inventory),
    standard_cost: form.standard_cost,
    valuation_method: form.valuation_method,
    default_purchase_account_code: form.default_purchase_account_code,
    inventory_asset_account_code: form.inventory_asset_account_code,
    cogs_account_code: form.cogs_account_code,
    effective_date: form.effective_date,
    retired_date: form.retired_date,
    actor: form.actor,
  };
  if (modal?.mode === "edit") return common;
  return {
    item_number: form.item_number,
    status: form.status,
    ...common,
  };
}

function inventoryItemWorkflowPath(modal, phase) {
  const basePath = "/api/erp/inventory/items";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.item.item_id}/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.item.item_id}/status/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function warehouseRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      status: modal.targetStatus,
      actor: form.actor,
    };
  }
  const common = {
    warehouse_name: form.warehouse_name,
    warehouse_type: form.warehouse_type,
    site_code: form.site_code,
    manager: form.manager,
    address_line1: form.address_line1,
    address_line2: form.address_line2,
    city: form.city,
    state: form.state,
    postal_code: form.postal_code,
    country: form.country,
    allow_negative_stock: Boolean(form.allow_negative_stock),
    actor: form.actor,
  };
  if (modal?.mode === "edit") return common;
  return {
    warehouse_code: form.warehouse_code,
    status: form.status,
    ...common,
  };
}

function warehouseWorkflowPath(modal, phase) {
  const basePath = "/api/erp/inventory/warehouses";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.warehouse.warehouse_id}/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.warehouse.warehouse_id}/status/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function fixedAssetBookAmounts(form) {
  const acquisitionCost = Number(form.acquisition_cost || 0);
  const salvageValue = Number(form.salvage_value || 0);
  const safeCost = Number.isFinite(acquisitionCost) ? acquisitionCost : 0;
  const safeSalvage = Number.isFinite(salvageValue) ? salvageValue : 0;
  return {
    acquisitionCost: safeCost,
    salvageValue: safeSalvage,
    depreciableBasis: Math.max(safeCost - safeSalvage, 0),
    accumulatedDepreciation: 0,
    netBookValue: safeCost,
  };
}

function fixedAssetRequestBody(form, modal) {
  if (modal?.mode === "capitalize") {
    return {
      actor: form.actor,
      placed_in_service_date: form.placed_in_service_date,
      posting_date: form.posting_date,
      period_id: form.period_id,
    };
  }
  if (modal?.mode === "status") {
    return {
      status: modal.targetStatus,
      actor: form.actor,
      retired_date: form.retired_date,
    };
  }
  const common = {
    asset_name: form.asset_name,
    asset_category: form.asset_category,
    asset_type: form.asset_type,
    description: form.description,
    acquisition_date: form.acquisition_date,
    placed_in_service_date: form.placed_in_service_date,
    posting_date: form.posting_date,
    period_id: form.period_id,
    acquisition_cost: form.acquisition_cost,
    salvage_value: form.salvage_value,
    useful_life_months: form.useful_life_months,
    depreciation_method: form.depreciation_method,
    depreciation_start_date: form.depreciation_start_date,
    location: form.location,
    department: form.department,
    custodian: form.custodian,
    vendor_id: form.vendor_id,
    ap_invoice_id: form.ap_invoice_id,
    po_id: form.po_id,
    serial_number: form.serial_number,
    manufacturer: form.manufacturer,
    model: form.model,
    asset_account_code: form.asset_account_code,
    accumulated_depreciation_account_code: form.accumulated_depreciation_account_code,
    depreciation_expense_account_code: form.depreciation_expense_account_code,
    gain_loss_account_code: form.gain_loss_account_code,
    notes: form.notes,
    actor: form.actor,
  };
  if (modal?.mode === "edit") return common;
  return {
    asset_number: form.asset_number,
    ...common,
  };
}

function fixedAssetWorkflowPath(modal, phase) {
  const basePath = "/api/erp/fa/fixed-assets";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.asset.asset_id}/${phase}`;
  }
  if (modal?.mode === "capitalize") {
    return `${basePath}/${modal.asset.asset_id}/capitalize/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.asset.asset_id}/status/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function depreciationScheduleRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      reason: form.reason,
      posting_date: form.posting_date,
      period_id: form.period_id,
    };
  }
  if (modal?.mode === "edit") {
    return {
      depreciation_start_date: form.depreciation_start_date,
      notes: form.notes,
      actor: form.actor,
    };
  }
  return {
    schedule_number: form.schedule_number,
    asset_id: form.asset_id,
    asset_number: form.asset_number,
    depreciation_start_date: form.depreciation_start_date,
    notes: form.notes,
    actor: form.actor,
  };
}

function depreciationScheduleWorkflowPath(modal, phase) {
  const basePath = "/api/erp/fa/depreciation-schedules";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.schedule.depreciation_schedule_id}/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.schedule.depreciation_schedule_id}/${modal.actionKey}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function fixedAssetTransferRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      reason: form.reason,
    };
  }
  const common = {
    asset_id: form.asset_id,
    asset_number: form.asset_number,
    transfer_date: form.transfer_date,
    to_location: form.to_location,
    to_department: form.to_department,
    to_custodian: form.to_custodian,
    reason_code: form.reason_code,
    notes: form.notes,
    actor: form.actor,
  };
  if (modal?.mode === "edit") return common;
  return {
    transfer_number: form.transfer_number,
    ...common,
  };
}

function fixedAssetTransferWorkflowPath(modal, phase) {
  const basePath = "/api/erp/fa/fixed-asset-transfers";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.transfer.fixed_asset_transfer_id}/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.transfer.fixed_asset_transfer_id}/${modal.actionKey}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function fixedAssetDisposalRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      reason: form.reason,
      posting_date: form.posting_date,
      period_id: form.period_id,
    };
  }
  const common = {
    asset_id: form.asset_id,
    asset_number: form.asset_number,
    disposal_date: form.disposal_date,
    posting_date: form.posting_date,
    period_id: form.period_id,
    disposal_method: form.disposal_method,
    disposal_proceeds: form.disposal_proceeds,
    disposal_costs: form.disposal_costs,
    asset_account_code: form.asset_account_code,
    accumulated_depreciation_account_code: form.accumulated_depreciation_account_code,
    gain_loss_account_code: form.gain_loss_account_code,
    cash_or_receivable_account_code: form.cash_or_receivable_account_code,
    buyer_or_recipient: form.buyer_or_recipient,
    reference_number: form.reference_number,
    notes: form.notes,
    actor: form.actor,
  };
  if (modal?.mode === "edit") return common;
  return {
    disposal_number: form.disposal_number,
    ...common,
  };
}

function fixedAssetDisposalWorkflowPath(modal, phase) {
  const basePath = "/api/erp/fa/fixed-asset-disposals";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.disposal.fixed_asset_disposal_id}/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.disposal.fixed_asset_disposal_id}/${modal.actionKey}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function inventoryTransactionLineTotal(line) {
  const quantity = Number(line.quantity || 0);
  const unitCost = Number(line.unit_cost || 0);
  if (!Number.isFinite(quantity) || !Number.isFinite(unitCost)) return "0.00";
  return (quantity * unitCost).toFixed(2);
}

function inventoryTransactionTotals(form) {
  return form.lines.reduce(
    (totals, line) => ({
      quantity: totals.quantity + Number(line.quantity || 0),
      cost: totals.cost + Number(inventoryTransactionLineTotal(line)),
    }),
    { quantity: 0, cost: 0 },
  );
}

function inventoryTransactionRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      void_reason: form.void_reason,
    };
  }
  const common = {
    transaction_type: form.transaction_type,
    transaction_date: form.transaction_date,
    source_document_type: form.source_document_type,
    source_document_id: form.source_document_id,
    reason_code: form.reason_code,
    memo: form.memo,
    actor: form.actor,
    lines: form.lines.map((line) => ({
      item_id: line.item_id,
      item_number: line.item_number,
      source_warehouse_id: line.source_warehouse_id,
      source_warehouse_code: line.source_warehouse_code,
      destination_warehouse_id: line.destination_warehouse_id,
      destination_warehouse_code: line.destination_warehouse_code,
      quantity: line.quantity,
      unit_cost: line.unit_cost,
      total_cost: inventoryTransactionLineTotal(line),
      movement_direction: line.movement_direction,
      memo: line.memo,
    })),
  };
  if (modal?.mode === "edit") return common;
  return {
    transaction_number: form.transaction_number,
    ...common,
  };
}

function inventoryTransactionWorkflowPath(modal, phase) {
  const basePath = "/api/erp/inventory/transactions";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.transaction.inventory_transaction_id}/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.transaction.inventory_transaction_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function cycleCountLineVariance(line) {
  if (line.counted_quantity === "") return "";
  const counted = Number(line.counted_quantity || 0);
  const systemQuantity = Number(line.system_quantity || 0);
  if (!Number.isFinite(counted) || !Number.isFinite(systemQuantity)) return "";
  return counted - systemQuantity;
}

function cycleCountLineVarianceValue(line) {
  const variance = cycleCountLineVariance(line);
  const unitCost = Number(line.unit_cost || 0);
  if (variance === "" || !Number.isFinite(unitCost)) return "";
  return (variance * unitCost).toFixed(2);
}

function cycleCountTotals(form) {
  return form.lines.reduce(
    (totals, line) => {
      const variance = cycleCountLineVariance(line);
      const varianceValue = cycleCountLineVarianceValue(line);
      return {
        systemQuantity: totals.systemQuantity + Number(line.system_quantity || 0),
        countedQuantity:
          line.counted_quantity === "" ? totals.countedQuantity : totals.countedQuantity + Number(line.counted_quantity || 0),
        varianceQuantity: totals.varianceQuantity + (variance === "" ? 0 : Number(variance)),
        varianceValue: totals.varianceValue + (varianceValue === "" ? 0 : Number(varianceValue)),
      };
    },
    { systemQuantity: 0, countedQuantity: 0, varianceQuantity: 0, varianceValue: 0 },
  );
}

function cycleCountRequestBody(form, modal) {
  if (modal?.mode === "action") {
    return {
      actor: form.actor,
      reason: form.reason,
    };
  }
  if (modal?.mode === "results") {
    return {
      actor: form.actor,
      lines: form.lines.map((line) => ({
        cycle_count_line_id: line.cycle_count_line_id,
        item_id: line.item_id,
        item_number: line.item_number,
        counted_quantity: line.counted_quantity,
        variance_reason_code: line.variance_reason_code,
        memo: line.memo,
      })),
    };
  }
  const common = {
    count_type: form.count_type,
    warehouse_id: form.warehouse_id,
    warehouse_code: form.warehouse_code,
    count_date: form.count_date,
    variance_threshold_quantity: form.variance_threshold_quantity,
    variance_threshold_value: form.variance_threshold_value,
    notes: form.notes,
    actor: form.actor,
    lines: form.lines.map((line) => ({
      item_id: line.item_id,
      item_number: line.item_number,
      counted_quantity: line.counted_quantity,
      variance_reason_code: line.variance_reason_code,
      memo: line.memo,
    })),
  };
  if (modal?.mode === "edit") return common;
  return {
    count_number: form.count_number,
    ...common,
  };
}

function cycleCountWorkflowPath(modal, phase) {
  const basePath = "/api/erp/inventory/cycle-counts";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.cycleCount.cycle_count_id}/${phase}`;
  }
  if (modal?.mode === "results") {
    return `${basePath}/${modal.cycleCount.cycle_count_id}/results/${phase}`;
  }
  if (modal?.mode === "action") {
    return `${basePath}/${modal.cycleCount.cycle_count_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function requisitionLineAmount(line) {
  const quantity = Number(line.quantity || 0);
  const unitPrice = Number(line.unit_price || 0);
  if (!Number.isFinite(quantity) || !Number.isFinite(unitPrice)) return "0.00";
  return (quantity * unitPrice).toFixed(2);
}

function requisitionTotals(lines) {
  return lines.reduce((total, line) => total + Number(requisitionLineAmount(line)), 0);
}

function purchaseRequisitionRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      actor: form.actor,
      reason: form.reason,
    };
  }
  const common = {
    requester: form.requester,
    department: form.department,
    cost_center: form.cost_center,
    requested_date: form.requested_date,
    needed_by_date: form.needed_by_date,
    preferred_vendor_id: form.preferred_vendor_id,
    business_justification: form.business_justification,
    currency: form.currency,
    actor: form.actor,
    lines: form.lines.map((line) => ({
      item_description: line.item_description,
      category: line.category,
      quantity: line.quantity,
      unit_price: line.unit_price,
      line_amount: requisitionLineAmount(line),
      gl_account_code: line.gl_account_code,
      department: line.department,
      project: line.project,
      memo: line.memo,
    })),
  };
  if (modal?.mode === "edit") return common;
  return {
    requisition_number: form.requisition_number,
    ...common,
  };
}

function purchaseRequisitionWorkflowPath(modal, phase) {
  const basePath = "/api/erp/procurement/requisitions";
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.requisition.requisition_id}/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.requisition.requisition_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function purchaseOrderLineAmount(line) {
  const quantity = Number(line.quantity_ordered || 0);
  const unitPrice = Number(line.unit_price || 0);
  if (!Number.isFinite(quantity) || !Number.isFinite(unitPrice)) return "0.00";
  return (quantity * unitPrice).toFixed(2);
}

function purchaseOrderTotals(form) {
  const subtotal = form.lines.reduce((total, line) => total + Number(purchaseOrderLineAmount(line)), 0);
  const tax = Number(form.tax_amount || 0);
  const shipping = Number(form.shipping_amount || 0);
  return {
    subtotal,
    tax: Number.isFinite(tax) ? tax : 0,
    shipping: Number.isFinite(shipping) ? shipping : 0,
    total: subtotal + (Number.isFinite(tax) ? tax : 0) + (Number.isFinite(shipping) ? shipping : 0),
  };
}

function purchaseOrderRequestBody(form, modal) {
  if (modal?.mode === "status") {
    return {
      actor: form.actor,
      reason: form.reason,
    };
  }
  if (modal?.mode === "fromRequisition") {
    return {
      po_number: form.po_number,
      source_requisition_id: form.source_requisition_id,
      vendor_id: form.vendor_id,
      buyer: form.buyer,
      order_date: form.order_date,
      expected_delivery_date: form.expected_delivery_date,
      payment_terms: form.payment_terms,
      currency: form.currency,
      tax_amount: form.tax_amount,
      shipping_amount: form.shipping_amount,
      notes: form.notes,
      actor: form.actor,
    };
  }
  const common = {
    vendor_id: form.vendor_id,
    buyer: form.buyer,
    department: form.department,
    cost_center: form.cost_center,
    order_date: form.order_date,
    expected_delivery_date: form.expected_delivery_date,
    payment_terms: form.payment_terms,
    currency: form.currency,
    tax_amount: form.tax_amount,
    shipping_amount: form.shipping_amount,
    notes: form.notes,
    actor: form.actor,
    lines: form.lines.map((line) => ({
      source_requisition_line_id: line.source_requisition_line_id,
      item_description: line.item_description,
      category: line.category,
      quantity_ordered: line.quantity_ordered,
      quantity_received: line.quantity_received,
      unit_price: line.unit_price,
      line_amount: purchaseOrderLineAmount(line),
      gl_account_code: line.gl_account_code,
      department: line.department,
      project: line.project,
      memo: line.memo,
    })),
  };
  if (modal?.mode === "edit") return common;
  return {
    po_number: form.po_number,
    source_requisition_id: form.source_requisition_id,
    ...common,
  };
}

function purchaseOrderWorkflowPath(modal, phase) {
  const basePath = "/api/erp/procurement/purchase-orders";
  if (modal?.mode === "fromRequisition") {
    return `${basePath}/from-requisition/${phase}`;
  }
  if (modal?.mode === "edit") {
    return `${basePath}/${modal.order.po_id}/${phase}`;
  }
  if (modal?.mode === "status") {
    return `${basePath}/${modal.order.po_id}/${modal.action}/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function defaultReceiptLine(line = {}) {
  const ordered = Number(line.quantity_ordered || 0);
  const previouslyReceived = Number(line.quantity_previously_received ?? line.quantity_received ?? 0);
  const remaining = Math.max(ordered - previouslyReceived, 0);
  const received = line.quantity_received ?? (remaining > 0 ? String(remaining) : "0");
  return {
    po_line_id: line.po_line_id ?? "",
    item_description: line.item_description ?? "",
    quantity_ordered: line.quantity_ordered ?? "0",
    quantity_previously_received: line.quantity_previously_received ?? line.quantity_received ?? "0",
    quantity_received: received,
    quantity_accepted: line.quantity_accepted ?? received,
    quantity_rejected: line.quantity_rejected ?? "0",
    rejection_reason: line.rejection_reason ?? "",
    remaining_quantity: line.remaining_quantity ?? String(remaining),
    memo: line.memo ?? "",
  };
}

function defaultReceiptForm(receipt = {}, sourceOrder = null) {
  const sourceLines = Array.isArray(receipt.lines) && receipt.lines.length
    ? receipt.lines
    : Array.isArray(sourceOrder?.lines) && sourceOrder.lines.length
    ? sourceOrder.lines.filter((line) => Number(line.remaining_quantity ?? 0) > 0)
    : [{}];
  return {
    receipt_number: receipt.receipt_number ?? "",
    po_id: receipt.po_id ?? sourceOrder?.po_id ?? "",
    received_date: receipt.received_date || todayIso(),
    receiver: receipt.receiver ?? "",
    packing_slip_number: receipt.packing_slip_number ?? "",
    carrier: receipt.carrier ?? "",
    tracking_number: receipt.tracking_number ?? "",
    notes: receipt.notes ?? "",
    actor: receipt.updated_by || receipt.created_by || receipt.posted_by || "erp.user@example.com",
    void_reason: "",
    lines: sourceLines.map((line) => defaultReceiptLine(line)),
  };
}

function receiptRequestBody(form, modal) {
  if (modal?.mode === "void") {
    return {
      actor: form.actor,
      void_reason: form.void_reason,
    };
  }
  return {
    receipt_number: form.receipt_number,
    po_id: form.po_id,
    received_date: form.received_date,
    receiver: form.receiver,
    packing_slip_number: form.packing_slip_number,
    carrier: form.carrier,
    tracking_number: form.tracking_number,
    notes: form.notes,
    actor: form.actor,
    lines: form.lines.map((line) => ({
      po_line_id: line.po_line_id,
      quantity_received: line.quantity_received,
      quantity_accepted: line.quantity_accepted,
      quantity_rejected: line.quantity_rejected,
      rejection_reason: line.rejection_reason,
      memo: line.memo,
    })),
  };
}

function receiptWorkflowPath(modal, phase) {
  const basePath = "/api/erp/procurement/receipts";
  if (modal?.mode === "void") {
    return `${basePath}/${modal.receipt.receipt_id}/void/${phase}`;
  }
  return `${basePath}/${phase}`;
}

function receiptTotals(form) {
  return form.lines.reduce((total, line) => total + Number(line.quantity_received || 0), 0);
}

function receiptLineRemainingAfter(line) {
  const ordered = Number(line.quantity_ordered || 0);
  const previouslyReceived = Number(line.quantity_previously_received || 0);
  const receivingNow = Number(line.quantity_received || 0);
  return Math.max(ordered - previouslyReceived - receivingNow, 0);
}

function journalTotals(lines) {
  return lines.reduce(
    (totals, line) => ({
      debit: totals.debit + Number(line.debit || 0),
      credit: totals.credit + Number(line.credit || 0),
    }),
    { debit: 0, credit: 0 },
  );
}

function trialBalanceQuery(filters) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (typeof value === "boolean") {
      if (value) params.set(key, "true");
      return;
    }
    if (String(value || "").trim()) {
      params.set(key, String(value).trim());
    }
  });
  const query = params.toString();
  return query ? `?${query}` : "";
}

function inventoryValuationQuery(filters) {
  return trialBalanceQuery(filters);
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

function formatMoney(value) {
  return Number(value ?? 0).toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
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
  return section === "ERP Dashboard" || section === "Audit Log" || section === "Forecast Management" || Boolean(erpPageConfig[section]);
}

function sectionDescription(section) {
  if (section === "ERP Dashboard") {
    return "Transactional ERP workspace for governed preview, commit, and audit-ready workflows.";
  }
  if (section === "Audit Log") {
    return "Readiness view for workflow operation events captured by the ERP-01 audit foundation.";
  }
  if (section === "Forecast Management") return "Forecast versions, lines, assumptions, and Forecast vs Budget/Actual.";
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
  const [erpUser, setErpUser] = useState(() => readLocalStorage("erpUser", defaultErpUser));
  const [erpRole, setErpRole] = useState(() => readLocalStorage("erpRole", defaultErpRole));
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
  const [chartAccounts, setChartAccounts] = useState([]);
  const [chartAccountsLoading, setChartAccountsLoading] = useState(false);
  const [chartAccountBusy, setChartAccountBusy] = useState(false);
  const [chartAccountModal, setChartAccountModal] = useState(null);
  const [chartAccountForm, setChartAccountForm] = useState(() => defaultChartAccountForm());
  const [chartAccountPreview, setChartAccountPreview] = useState(null);
  const [chartAccountErrors, setChartAccountErrors] = useState([]);
  const [fiscalPeriods, setFiscalPeriods] = useState([]);
  const [fiscalPeriodsLoading, setFiscalPeriodsLoading] = useState(false);
  const [fiscalPeriodBusy, setFiscalPeriodBusy] = useState(false);
  const [fiscalPeriodModal, setFiscalPeriodModal] = useState(null);
  const [fiscalPeriodForm, setFiscalPeriodForm] = useState(() => defaultFiscalPeriodForm());
  const [fiscalPeriodPreview, setFiscalPeriodPreview] = useState(null);
  const [fiscalPeriodErrors, setFiscalPeriodErrors] = useState([]);
  const [journalEntries, setJournalEntries] = useState([]);
  const [journalEntriesLoading, setJournalEntriesLoading] = useState(false);
  const [journalEntryBusy, setJournalEntryBusy] = useState(false);
  const [journalEntryModal, setJournalEntryModal] = useState(null);
  const [journalEntryForm, setJournalEntryForm] = useState(() => defaultJournalEntryForm());
  const [journalEntryPreview, setJournalEntryPreview] = useState(null);
  const [journalEntryErrors, setJournalEntryErrors] = useState([]);
  const [vendors, setVendors] = useState([]);
  const [vendorsLoading, setVendorsLoading] = useState(false);
  const [vendorBusy, setVendorBusy] = useState(false);
  const [vendorModal, setVendorModal] = useState(null);
  const [vendorForm, setVendorForm] = useState(() => defaultVendorForm());
  const [vendorPreview, setVendorPreview] = useState(null);
  const [vendorErrors, setVendorErrors] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [customersLoading, setCustomersLoading] = useState(false);
  const [customerBusy, setCustomerBusy] = useState(false);
  const [customerModal, setCustomerModal] = useState(null);
  const [customerForm, setCustomerForm] = useState(() => defaultCustomerForm());
  const [customerPreview, setCustomerPreview] = useState(null);
  const [customerErrors, setCustomerErrors] = useState([]);
  const [arInvoices, setArInvoices] = useState([]);
  const [arInvoicesLoading, setArInvoicesLoading] = useState(false);
  const [arInvoiceBusy, setArInvoiceBusy] = useState(false);
  const [arInvoiceModal, setArInvoiceModal] = useState(null);
  const [arInvoiceForm, setArInvoiceForm] = useState(() => defaultArInvoiceForm());
  const [arInvoicePreview, setArInvoicePreview] = useState(null);
  const [arInvoiceErrors, setArInvoiceErrors] = useState([]);
  const [cashReceipts, setCashReceipts] = useState([]);
  const [cashReceiptsLoading, setCashReceiptsLoading] = useState(false);
  const [eligibleCashReceiptInvoices, setEligibleCashReceiptInvoices] = useState([]);
  const [cashReceiptBusy, setCashReceiptBusy] = useState(false);
  const [cashReceiptModal, setCashReceiptModal] = useState(null);
  const [cashReceiptForm, setCashReceiptForm] = useState(() => defaultCashReceiptForm());
  const [cashReceiptPreview, setCashReceiptPreview] = useState(null);
  const [cashReceiptErrors, setCashReceiptErrors] = useState([]);
  const [bankAccounts, setBankAccounts] = useState([]);
  const [bankAccountsLoading, setBankAccountsLoading] = useState(false);
  const [bankAccountBusy, setBankAccountBusy] = useState(false);
  const [bankAccountModal, setBankAccountModal] = useState(null);
  const [bankAccountForm, setBankAccountForm] = useState(() => defaultBankAccountForm());
  const [bankAccountPreview, setBankAccountPreview] = useState(null);
  const [bankAccountErrors, setBankAccountErrors] = useState([]);
  const [cashLedgerEntries, setCashLedgerEntries] = useState([]);
  const [cashLedgerEntriesLoading, setCashLedgerEntriesLoading] = useState(false);
  const [cashLedgerEntryBusy, setCashLedgerEntryBusy] = useState(false);
  const [cashLedgerEntryModal, setCashLedgerEntryModal] = useState(null);
  const [cashLedgerEntryForm, setCashLedgerEntryForm] = useState(() => defaultCashLedgerEntryForm());
  const [cashLedgerEntryPreview, setCashLedgerEntryPreview] = useState(null);
  const [cashLedgerEntryErrors, setCashLedgerEntryErrors] = useState([]);
  const [bankStatements, setBankStatements] = useState([]);
  const [bankStatementsLoading, setBankStatementsLoading] = useState(false);
  const [bankStatementBusy, setBankStatementBusy] = useState(false);
  const [bankStatementModal, setBankStatementModal] = useState(null);
  const [bankStatementForm, setBankStatementForm] = useState(() => defaultBankStatementForm());
  const [bankStatementPreview, setBankStatementPreview] = useState(null);
  const [bankStatementErrors, setBankStatementErrors] = useState([]);
  const [bankReconciliations, setBankReconciliations] = useState([]);
  const [bankReconciliationsLoading, setBankReconciliationsLoading] = useState(false);
  const [bankReconciliationBusy, setBankReconciliationBusy] = useState(false);
  const [bankReconciliationModal, setBankReconciliationModal] = useState(null);
  const [bankReconciliationForm, setBankReconciliationForm] = useState(() => defaultBankReconciliationForm());
  const [bankReconciliationPreview, setBankReconciliationPreview] = useState(null);
  const [bankReconciliationErrors, setBankReconciliationErrors] = useState([]);
  const [apInvoices, setApInvoices] = useState([]);
  const [apInvoicesLoading, setApInvoicesLoading] = useState(false);
  const [apInvoiceBusy, setApInvoiceBusy] = useState(false);
  const [apInvoiceModal, setApInvoiceModal] = useState(null);
  const [apInvoiceForm, setApInvoiceForm] = useState(() => defaultApInvoiceForm());
  const [apInvoicePreview, setApInvoicePreview] = useState(null);
  const [apInvoiceErrors, setApInvoiceErrors] = useState([]);
  const [paymentRuns, setPaymentRuns] = useState([]);
  const [paymentRunsLoading, setPaymentRunsLoading] = useState(false);
  const [eligiblePaymentInvoices, setEligiblePaymentInvoices] = useState([]);
  const [paymentRunBusy, setPaymentRunBusy] = useState(false);
  const [paymentRunModal, setPaymentRunModal] = useState(null);
  const [paymentRunForm, setPaymentRunForm] = useState(() => defaultPaymentRunForm());
  const [paymentRunPreview, setPaymentRunPreview] = useState(null);
  const [paymentRunErrors, setPaymentRunErrors] = useState([]);
  const [inventoryItems, setInventoryItems] = useState([]);
  const [inventoryItemsLoading, setInventoryItemsLoading] = useState(false);
  const [inventoryItemBusy, setInventoryItemBusy] = useState(false);
  const [inventoryItemModal, setInventoryItemModal] = useState(null);
  const [inventoryItemForm, setInventoryItemForm] = useState(() => defaultInventoryItemForm());
  const [inventoryItemPreview, setInventoryItemPreview] = useState(null);
  const [inventoryItemErrors, setInventoryItemErrors] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [warehousesLoading, setWarehousesLoading] = useState(false);
  const [warehouseBusy, setWarehouseBusy] = useState(false);
  const [warehouseModal, setWarehouseModal] = useState(null);
  const [warehouseForm, setWarehouseForm] = useState(() => defaultWarehouseForm());
  const [warehousePreview, setWarehousePreview] = useState(null);
  const [warehouseErrors, setWarehouseErrors] = useState([]);
  const [inventoryTransactions, setInventoryTransactions] = useState([]);
  const [inventoryTransactionsLoading, setInventoryTransactionsLoading] = useState(false);
  const [stockBalances, setStockBalances] = useState([]);
  const [stockBalancesLoading, setStockBalancesLoading] = useState(false);
  const [cycleCounts, setCycleCounts] = useState([]);
  const [cycleCountsLoading, setCycleCountsLoading] = useState(false);
  const [cycleCountBusy, setCycleCountBusy] = useState(false);
  const [cycleCountModal, setCycleCountModal] = useState(null);
  const [cycleCountForm, setCycleCountForm] = useState(() => defaultCycleCountForm());
  const [cycleCountPreview, setCycleCountPreview] = useState(null);
  const [cycleCountErrors, setCycleCountErrors] = useState([]);
  const [inventoryTransactionBusy, setInventoryTransactionBusy] = useState(false);
  const [inventoryTransactionModal, setInventoryTransactionModal] = useState(null);
  const [inventoryTransactionForm, setInventoryTransactionForm] = useState(() => defaultInventoryTransactionForm());
  const [inventoryTransactionPreview, setInventoryTransactionPreview] = useState(null);
  const [inventoryTransactionErrors, setInventoryTransactionErrors] = useState([]);
  const [fixedAssets, setFixedAssets] = useState([]);
  const [fixedAssetsLoading, setFixedAssetsLoading] = useState(false);
  const [fixedAssetBusy, setFixedAssetBusy] = useState(false);
  const [fixedAssetModal, setFixedAssetModal] = useState(null);
  const [fixedAssetForm, setFixedAssetForm] = useState(() => defaultFixedAssetForm());
  const [fixedAssetPreview, setFixedAssetPreview] = useState(null);
  const [fixedAssetErrors, setFixedAssetErrors] = useState([]);
  const [depreciationSchedules, setDepreciationSchedules] = useState([]);
  const [depreciationSchedulesLoading, setDepreciationSchedulesLoading] = useState(false);
  const [depreciationScheduleBusy, setDepreciationScheduleBusy] = useState(false);
  const [depreciationScheduleModal, setDepreciationScheduleModal] = useState(null);
  const [depreciationScheduleForm, setDepreciationScheduleForm] = useState(() => defaultDepreciationScheduleForm());
  const [depreciationSchedulePreview, setDepreciationSchedulePreview] = useState(null);
  const [depreciationScheduleErrors, setDepreciationScheduleErrors] = useState([]);
  const [fixedAssetTransfers, setFixedAssetTransfers] = useState([]);
  const [fixedAssetTransfersLoading, setFixedAssetTransfersLoading] = useState(false);
  const [fixedAssetTransferBusy, setFixedAssetTransferBusy] = useState(false);
  const [fixedAssetTransferModal, setFixedAssetTransferModal] = useState(null);
  const [fixedAssetTransferForm, setFixedAssetTransferForm] = useState(() => defaultFixedAssetTransferForm());
  const [fixedAssetTransferPreview, setFixedAssetTransferPreview] = useState(null);
  const [fixedAssetTransferErrors, setFixedAssetTransferErrors] = useState([]);
  const [fixedAssetDisposals, setFixedAssetDisposals] = useState([]);
  const [fixedAssetDisposalsLoading, setFixedAssetDisposalsLoading] = useState(false);
  const [fixedAssetDisposalBusy, setFixedAssetDisposalBusy] = useState(false);
  const [fixedAssetDisposalModal, setFixedAssetDisposalModal] = useState(null);
  const [fixedAssetDisposalForm, setFixedAssetDisposalForm] = useState(() => defaultFixedAssetDisposalForm());
  const [fixedAssetDisposalPreview, setFixedAssetDisposalPreview] = useState(null);
  const [fixedAssetDisposalErrors, setFixedAssetDisposalErrors] = useState([]);
  const [purchaseRequisitions, setPurchaseRequisitions] = useState([]);
  const [purchaseRequisitionsLoading, setPurchaseRequisitionsLoading] = useState(false);
  const [purchaseRequisitionBusy, setPurchaseRequisitionBusy] = useState(false);
  const [purchaseRequisitionModal, setPurchaseRequisitionModal] = useState(null);
  const [purchaseRequisitionForm, setPurchaseRequisitionForm] = useState(() => defaultPurchaseRequisitionForm());
  const [purchaseRequisitionPreview, setPurchaseRequisitionPreview] = useState(null);
  const [purchaseRequisitionErrors, setPurchaseRequisitionErrors] = useState([]);
  const [purchaseOrders, setPurchaseOrders] = useState([]);
  const [purchaseOrdersLoading, setPurchaseOrdersLoading] = useState(false);
  const [purchaseOrderBusy, setPurchaseOrderBusy] = useState(false);
  const [purchaseOrderModal, setPurchaseOrderModal] = useState(null);
  const [purchaseOrderForm, setPurchaseOrderForm] = useState(() => defaultPurchaseOrderForm());
  const [purchaseOrderPreview, setPurchaseOrderPreview] = useState(null);
  const [purchaseOrderErrors, setPurchaseOrderErrors] = useState([]);
  const [receipts, setReceipts] = useState([]);
  const [receiptsLoading, setReceiptsLoading] = useState(false);
  const [receiptBusy, setReceiptBusy] = useState(false);
  const [receiptModal, setReceiptModal] = useState(null);
  const [receiptForm, setReceiptForm] = useState(() => defaultReceiptForm());
  const [receiptPreview, setReceiptPreview] = useState(null);
  const [receiptErrors, setReceiptErrors] = useState([]);
  const [adminConfigRecords, setAdminConfigRecords] = useState(() => defaultAdminConfigData());
  const [adminConfigLoading, setAdminConfigLoading] = useState(false);
  const [adminConfigBusy, setAdminConfigBusy] = useState(false);
  const [adminConfigModal, setAdminConfigModal] = useState(null);
  const [adminConfigForm, setAdminConfigForm] = useState(() => defaultAdminConfigForm("approval-rules"));
  const [adminConfigPreview, setAdminConfigPreview] = useState(null);
  const [adminConfigErrors, setAdminConfigErrors] = useState([]);
  const [auditLogEvents, setAuditLogEvents] = useState([]);
  const [auditLogFilters, setAuditLogFilters] = useState(() => defaultAuditLogFilters());
  const [auditLogLoading, setAuditLogLoading] = useState(false);
  const [auditLogError, setAuditLogError] = useState("");
  const [analyticsTaxonomy, setAnalyticsTaxonomy] = useState({ subject_areas: [], entries: [] });
  const [analyticsSummary, setAnalyticsSummary] = useState(null);
  const [analyticsEvents, setAnalyticsEvents] = useState([]);
  const [analyticsDataQuality, setAnalyticsDataQuality] = useState(null);
  const [analyticsModuleCoverage, setAnalyticsModuleCoverage] = useState({ modules: [] });
  const [analyticsLineage, setAnalyticsLineage] = useState(null);
  const [analyticsFilters, setAnalyticsFilters] = useState(() => defaultAnalyticsEventFilters());
  const [analyticsLineageForm, setAnalyticsLineageForm] = useState(() => defaultAnalyticsLineageForm());
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [analyticsError, setAnalyticsError] = useState("");
  const [trialBalanceReport, setTrialBalanceReport] = useState(emptyTrialBalanceReport);
  const [trialBalanceFilters, setTrialBalanceFilters] = useState(() => defaultTrialBalanceFilters());
  const [trialBalanceLoading, setTrialBalanceLoading] = useState(false);
  const [trialBalanceError, setTrialBalanceError] = useState("");
  const [glDetailReport, setGlDetailReport] = useState(emptyGlDetailReport);
  const [glDetailFilters, setGlDetailFilters] = useState(() => defaultGlDetailFilters());
  const [glDetailLoading, setGlDetailLoading] = useState(false);
  const [glDetailError, setGlDetailError] = useState("");
  const [journalRegisterReport, setJournalRegisterReport] = useState(emptyJournalRegisterReport);
  const [journalRegisterFilters, setJournalRegisterFilters] = useState(() => defaultJournalRegisterFilters());
  const [journalRegisterLoading, setJournalRegisterLoading] = useState(false);
  const [journalRegisterError, setJournalRegisterError] = useState("");
  const [incomeStatementReport, setIncomeStatementReport] = useState(emptyIncomeStatementReport);
  const [incomeStatementFilters, setIncomeStatementFilters] = useState(() => defaultIncomeStatementFilters());
  const [incomeStatementLoading, setIncomeStatementLoading] = useState(false);
  const [incomeStatementError, setIncomeStatementError] = useState("");
  const [balanceSheetReport, setBalanceSheetReport] = useState(emptyBalanceSheetReport);
  const [balanceSheetFilters, setBalanceSheetFilters] = useState(() => defaultBalanceSheetFilters());
  const [balanceSheetLoading, setBalanceSheetLoading] = useState(false);
  const [balanceSheetError, setBalanceSheetError] = useState("");
  const [cashFlowStatementReport, setCashFlowStatementReport] = useState(emptyCashFlowStatementReport);
  const [cashFlowStatementFilters, setCashFlowStatementFilters] = useState(() => defaultCashFlowStatementFilters());
  const [cashFlowStatementLoading, setCashFlowStatementLoading] = useState(false);
  const [cashFlowStatementError, setCashFlowStatementError] = useState("");
  const [cashPositionReport, setCashPositionReport] = useState(emptyCashPositionReport);
  const [cashPositionFilters, setCashPositionFilters] = useState(() => defaultCashPositionFilters());
  const [cashPositionLoading, setCashPositionLoading] = useState(false);
  const [cashPositionError, setCashPositionError] = useState("");
  const [bankReconciliationStatusReport, setBankReconciliationStatusReport] = useState(emptyBankReconciliationStatusReport);
  const [bankReconciliationStatusFilters, setBankReconciliationStatusFilters] = useState(() => defaultBankReconciliationStatusFilters());
  const [bankReconciliationStatusLoading, setBankReconciliationStatusLoading] = useState(false);
  const [bankReconciliationStatusError, setBankReconciliationStatusError] = useState("");
  const [inventoryValuationReport, setInventoryValuationReport] = useState(emptyInventoryValuationReport);
  const [inventoryValuationFilters, setInventoryValuationFilters] = useState(() => defaultInventoryValuationFilters());
  const [inventoryValuationLoading, setInventoryValuationLoading] = useState(false);
  const [inventoryValuationError, setInventoryValuationError] = useState("");
  const [arAgingReport, setArAgingReport] = useState(emptyArAgingReport);
  const [arAgingFilters, setArAgingFilters] = useState(() => defaultArAgingFilters());
  const [arAgingLoading, setArAgingLoading] = useState(false);
  const [arAgingError, setArAgingError] = useState("");
  const [customerBalanceReport, setCustomerBalanceReport] = useState(emptyCustomerBalanceReport);
  const [customerBalanceFilters, setCustomerBalanceFilters] = useState(() => defaultCustomerBalanceFilters());
  const [customerBalanceLoading, setCustomerBalanceLoading] = useState(false);
  const [customerBalanceError, setCustomerBalanceError] = useState("");
  const [apAgingReport, setApAgingReport] = useState(emptyApAgingReport);
  const [apAgingFilters, setApAgingFilters] = useState(() => defaultApAgingFilters());
  const [apAgingLoading, setApAgingLoading] = useState(false);
  const [apAgingError, setApAgingError] = useState("");
  const [vendorBalanceReport, setVendorBalanceReport] = useState(emptyVendorBalanceReport);
  const [vendorBalanceFilters, setVendorBalanceFilters] = useState(() => defaultVendorBalanceFilters());
  const [vendorBalanceLoading, setVendorBalanceLoading] = useState(false);
  const [vendorBalanceError, setVendorBalanceError] = useState("");
  const [fixedAssetRegisterReport, setFixedAssetRegisterReport] = useState(emptyFixedAssetRegisterReport);
  const [fixedAssetRegisterFilters, setFixedAssetRegisterFilters] = useState(() => defaultFixedAssetRegisterFilters());
  const [fixedAssetRegisterLoading, setFixedAssetRegisterLoading] = useState(false);
  const [fixedAssetRegisterError, setFixedAssetRegisterError] = useState("");
  const [fixedAssetForecastReport, setFixedAssetForecastReport] = useState(emptyFixedAssetForecastReport);
  const [fixedAssetForecastFilters, setFixedAssetForecastFilters] = useState(() => defaultFixedAssetForecastFilters());
  const [fixedAssetForecastLoading, setFixedAssetForecastLoading] = useState(false);
  const [fixedAssetForecastError, setFixedAssetForecastError] = useState("");
  const [fixedAssetDisposalReport, setFixedAssetDisposalReport] = useState(emptyFixedAssetDisposalReport);
  const [fixedAssetDisposalFilters, setFixedAssetDisposalFilters] = useState(() => defaultFixedAssetDisposalFilters());
  const [fixedAssetDisposalLoading, setFixedAssetDisposalLoading] = useState(false);
  const [fixedAssetDisposalError, setFixedAssetDisposalError] = useState("");
  const [financialCloseDashboard, setFinancialCloseDashboard] = useState(emptyFinancialCloseDashboard);
  const [financialCloseForm, setFinancialCloseForm] = useState(() => defaultFinancialCloseForm());
  const [financialCloseLoading, setFinancialCloseLoading] = useState(false);
  const [financialCloseBusy, setFinancialCloseBusy] = useState(false);
  const [financialClosePreview, setFinancialClosePreview] = useState(null);
  const [financialCloseErrors, setFinancialCloseErrors] = useState([]);
  const [financialCloseError, setFinancialCloseError] = useState("");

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

  function updateErpRole(value) {
    setErpRole(value);
    writeLocalStorage("erpRole", value);
    setMessage(`ERP role set to ${value}`);
  }

  function updateErpUser(value) {
    setErpUser(value);
    writeLocalStorage("erpUser", value || defaultErpUser);
  }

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

  const loadChartAccounts = useCallback(async () => {
    setChartAccountsLoading(true);
    try {
      const payload = await getJson("/api/erp/gl/chart-of-accounts");
      setChartAccounts(payload.accounts ?? []);
      setChartAccountErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Chart of Accounts unavailable";
      setChartAccountErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setChartAccountsLoading(false);
    }
  }, []);

  const loadFiscalPeriods = useCallback(async () => {
    setFiscalPeriodsLoading(true);
    try {
      const payload = await getJson("/api/erp/gl/fiscal-periods");
      setFiscalPeriods(payload.periods ?? []);
      setFiscalPeriodErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Fiscal Periods unavailable";
      setFiscalPeriodErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setFiscalPeriodsLoading(false);
    }
  }, []);

  const loadJournalEntries = useCallback(async () => {
    setJournalEntriesLoading(true);
    try {
      const payload = await getJson("/api/erp/gl/journal-entries");
      setJournalEntries(payload.journals ?? []);
      setJournalEntryErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Journal Entries unavailable";
      setJournalEntryErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setJournalEntriesLoading(false);
    }
  }, []);

  const loadVendors = useCallback(async () => {
    setVendorsLoading(true);
    try {
      const payload = await getJson("/api/erp/ap/vendors");
      setVendors(payload.vendors ?? []);
      setVendorErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Vendor Management unavailable";
      setVendorErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setVendorsLoading(false);
    }
  }, []);

  const loadCustomers = useCallback(async () => {
    setCustomersLoading(true);
    try {
      const payload = await getJson("/api/erp/ar/customers");
      setCustomers(payload.customers ?? []);
      setCustomerErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Customer Management unavailable";
      setCustomerErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setCustomersLoading(false);
    }
  }, []);

  const loadArInvoices = useCallback(async () => {
    setArInvoicesLoading(true);
    try {
      const payload = await getJson("/api/erp/ar/invoices");
      setArInvoices(payload.ar_invoices ?? []);
      setArInvoiceErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "AR Invoices unavailable";
      setArInvoiceErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setArInvoicesLoading(false);
    }
  }, []);

  const loadCashReceipts = useCallback(async () => {
    setCashReceiptsLoading(true);
    try {
      const payload = await getJson("/api/erp/ar/cash-receipts");
      setCashReceipts(payload.cash_receipts ?? []);
      setCashReceiptErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Cash Receipts unavailable";
      setCashReceiptErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setCashReceiptsLoading(false);
    }
  }, []);

  const loadEligibleCashReceiptInvoices = useCallback(async (customerId = "") => {
    try {
      const query = customerId ? `?customer_id=${encodeURIComponent(customerId)}` : "";
      const payload = await getJson(`/api/erp/ar/cash-receipts/eligible-invoices${query}`);
      setEligibleCashReceiptInvoices(payload.eligible_ar_invoices ?? []);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Eligible AR invoices unavailable";
      setCashReceiptErrors([{ field: "workflow", message: nextMessage, code: "eligible_load_failed" }]);
      setMessage(nextMessage);
    }
  }, []);

  const loadBankAccounts = useCallback(async () => {
    setBankAccountsLoading(true);
    try {
      const payload = await getJson("/api/erp/cash/bank-accounts");
      setBankAccounts(payload.bank_accounts ?? []);
      setBankAccountErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Bank Accounts unavailable";
      setBankAccountErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setBankAccountsLoading(false);
    }
  }, []);

  const loadCashLedgerEntries = useCallback(async () => {
    setCashLedgerEntriesLoading(true);
    try {
      const payload = await getJson("/api/erp/cash/ledger-entries");
      setCashLedgerEntries(payload.cash_ledger_entries ?? []);
      setCashLedgerEntryErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Cash Ledger unavailable";
      setCashLedgerEntryErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setCashLedgerEntriesLoading(false);
    }
  }, []);

  const loadBankStatements = useCallback(async () => {
    setBankStatementsLoading(true);
    try {
      const payload = await getJson("/api/erp/cash/bank-statements");
      setBankStatements(payload.bank_statements ?? []);
      setBankStatementErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Bank Statements unavailable";
      setBankStatementErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setBankStatementsLoading(false);
    }
  }, []);

  const loadBankReconciliations = useCallback(async () => {
    setBankReconciliationsLoading(true);
    try {
      const payload = await getJson("/api/erp/cash/bank-reconciliations");
      setBankReconciliations(payload.bank_reconciliations ?? []);
      setBankReconciliationErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Bank Reconciliations unavailable";
      setBankReconciliationErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setBankReconciliationsLoading(false);
    }
  }, []);

  const loadApInvoices = useCallback(async () => {
    setApInvoicesLoading(true);
    try {
      const payload = await getJson("/api/erp/ap/invoices");
      setApInvoices(payload.ap_invoices ?? []);
      setApInvoiceErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "AP Invoices unavailable";
      setApInvoiceErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setApInvoicesLoading(false);
    }
  }, []);

  const loadPaymentRuns = useCallback(async () => {
    setPaymentRunsLoading(true);
    try {
      const payload = await getJson("/api/erp/ap/payment-runs");
      setPaymentRuns(payload.payment_runs ?? []);
      setPaymentRunErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Payment Runs unavailable";
      setPaymentRunErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setPaymentRunsLoading(false);
    }
  }, []);

  const loadEligiblePaymentInvoices = useCallback(async () => {
    try {
      const payload = await getJson("/api/erp/ap/payment-runs/eligible-invoices");
      setEligiblePaymentInvoices(payload.eligible_invoices ?? []);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Eligible AP invoices unavailable";
      setPaymentRunErrors([{ field: "eligible_invoices", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    }
  }, []);

  const loadInventoryItems = useCallback(async () => {
    setInventoryItemsLoading(true);
    try {
      const payload = await getJson("/api/erp/inventory/items");
      setInventoryItems(payload.items ?? []);
      setInventoryItemErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Item Master unavailable";
      setInventoryItemErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setInventoryItemsLoading(false);
    }
  }, []);

  const loadWarehouses = useCallback(async () => {
    setWarehousesLoading(true);
    try {
      const payload = await getJson("/api/erp/inventory/warehouses");
      setWarehouses(payload.warehouses ?? []);
      setWarehouseErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Warehouses unavailable";
      setWarehouseErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setWarehousesLoading(false);
    }
  }, []);

  const loadInventoryTransactions = useCallback(async () => {
    setInventoryTransactionsLoading(true);
    try {
      const payload = await getJson("/api/erp/inventory/transactions");
      setInventoryTransactions(payload.inventory_transactions ?? []);
      setInventoryTransactionErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Inventory Transactions unavailable";
      setInventoryTransactionErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setInventoryTransactionsLoading(false);
    }
  }, []);

  const loadStockBalances = useCallback(async () => {
    setStockBalancesLoading(true);
    try {
      const payload = await getJson("/api/erp/inventory/stock-balances");
      setStockBalances(payload.stock_balances ?? []);
      setInventoryTransactionErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Stock Balances unavailable";
      setInventoryTransactionErrors([{ field: "stock_balances", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setStockBalancesLoading(false);
    }
  }, []);

  const loadCycleCounts = useCallback(async () => {
    setCycleCountsLoading(true);
    try {
      const payload = await getJson("/api/erp/inventory/cycle-counts");
      setCycleCounts(payload.cycle_counts ?? []);
      setCycleCountErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Cycle Counts unavailable";
      setCycleCountErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setCycleCountsLoading(false);
    }
  }, []);

  const loadFixedAssets = useCallback(async () => {
    setFixedAssetsLoading(true);
    try {
      const payload = await getJson("/api/erp/fa/fixed-assets");
      setFixedAssets(payload.fixed_assets ?? []);
      setFixedAssetErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Fixed Assets unavailable";
      setFixedAssetErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setFixedAssetsLoading(false);
    }
  }, []);

  const loadDepreciationSchedules = useCallback(async () => {
    setDepreciationSchedulesLoading(true);
    try {
      const payload = await getJson("/api/erp/fa/depreciation-schedules");
      setDepreciationSchedules(payload.depreciation_schedules ?? []);
      setDepreciationScheduleErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Depreciation schedules unavailable";
      setDepreciationScheduleErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setDepreciationSchedulesLoading(false);
    }
  }, []);

  const loadFixedAssetTransfers = useCallback(async () => {
    setFixedAssetTransfersLoading(true);
    try {
      const payload = await getJson("/api/erp/fa/fixed-asset-transfers");
      setFixedAssetTransfers(payload.fixed_asset_transfers ?? []);
      setFixedAssetTransferErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Fixed Asset transfers unavailable";
      setFixedAssetTransferErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setFixedAssetTransfersLoading(false);
    }
  }, []);

  const loadFixedAssetDisposals = useCallback(async () => {
    setFixedAssetDisposalsLoading(true);
    try {
      const payload = await getJson("/api/erp/fa/fixed-asset-disposals");
      setFixedAssetDisposals(payload.fixed_asset_disposals ?? []);
      setFixedAssetDisposalErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Fixed Asset disposals unavailable";
      setFixedAssetDisposalErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setFixedAssetDisposalsLoading(false);
    }
  }, []);

  const loadPurchaseRequisitions = useCallback(async () => {
    setPurchaseRequisitionsLoading(true);
    try {
      const payload = await getJson("/api/erp/procurement/requisitions");
      setPurchaseRequisitions(payload.requisitions ?? []);
      setPurchaseRequisitionErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Purchase Requisitions unavailable";
      setPurchaseRequisitionErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setPurchaseRequisitionsLoading(false);
    }
  }, []);

  const loadPurchaseOrders = useCallback(async () => {
    setPurchaseOrdersLoading(true);
    try {
      const payload = await getJson("/api/erp/procurement/purchase-orders");
      setPurchaseOrders(payload.purchase_orders ?? []);
      setPurchaseOrderErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Purchase Orders unavailable";
      setPurchaseOrderErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setPurchaseOrdersLoading(false);
    }
  }, []);

  const loadReceipts = useCallback(async () => {
    setReceiptsLoading(true);
    try {
      const payload = await getJson("/api/erp/procurement/receipts");
      setReceipts(payload.receipts ?? []);
      setReceiptErrors([]);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Receiving unavailable";
      setReceiptErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setReceiptsLoading(false);
    }
  }, []);

  const loadAdminConfig = useCallback(async () => {
    setAdminConfigLoading(true);
    setAdminConfigErrors([]);
    try {
      const responses = await Promise.all(
        adminConfigAreas.map(async (area) => [area.key, await getJson(`/api/erp/admin/${area.endpoint}`)]),
      );
      setAdminConfigRecords(
        responses.reduce((acc, [key, payload]) => {
          acc[key] = payload.records ?? [];
          return acc;
        }, defaultAdminConfigData()),
      );
      setMessage("ERP Administration configuration refreshed");
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "ERP Administration configuration unavailable";
      setAdminConfigErrors([{ field: "configuration", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setAdminConfigLoading(false);
    }
  }, []);

  const loadAuditLog = useCallback(async (filters = auditLogFilters) => {
    setAuditLogLoading(true);
    setAuditLogError("");
    try {
      const query = auditLogQueryString(filters);
      const payload = await getJson(`/api/erp/admin/audit-log${query ? `?${query}` : ""}`);
      setAuditLogEvents(payload.events ?? []);
      setMessage(`Audit Log refreshed with ${formatNumber(payload.count ?? 0)} events`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "ERP Audit Log unavailable";
      setAuditLogEvents([]);
      setAuditLogError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setAuditLogLoading(false);
    }
  }, [auditLogFilters]);

  const loadAnalyticsReadiness = useCallback(async (filters = analyticsFilters) => {
    setAnalyticsLoading(true);
    setAnalyticsError("");
    try {
      const query = analyticsQueryString(filters);
      const eventQuery = analyticsQueryString(filters, "75");
      const suffix = query ? `?${query}` : "";
      const eventSuffix = eventQuery ? `?${eventQuery}` : "";
      const [taxonomy, summary, events, dataQuality, coverage] = await Promise.all([
        getJson("/api/erp/analytics/event-taxonomy"),
        getJson(`/api/erp/analytics/workflow-summary${suffix}`),
        getJson(`/api/erp/analytics/workflow-events${eventSuffix}`),
        getJson(`/api/erp/analytics/data-quality${suffix}`),
        getJson(`/api/erp/analytics/module-coverage${suffix}`),
      ]);
      setAnalyticsTaxonomy(taxonomy);
      setAnalyticsSummary(summary);
      setAnalyticsEvents(events.events ?? []);
      setAnalyticsDataQuality(dataQuality);
      setAnalyticsModuleCoverage(coverage);
      setMessage(`Analytics Readiness refreshed with ${formatNumber(events.count ?? 0)} events`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Analytics Readiness unavailable";
      setAnalyticsEvents([]);
      setAnalyticsError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setAnalyticsLoading(false);
    }
  }, [analyticsFilters]);

  const fetchTrialBalanceReport = useCallback(async (filters) => {
    setTrialBalanceLoading(true);
    setTrialBalanceError("");
    try {
      const payload = await getJson(`/api/erp/reports/trial-balance${trialBalanceQuery(filters)}`);
      setTrialBalanceReport(payload);
      setMessage(payload.is_balanced ? "Trial Balance report balanced" : "Trial Balance report out of balance");
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Trial Balance unavailable";
      setTrialBalanceReport(emptyTrialBalanceReport);
      setTrialBalanceError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setTrialBalanceLoading(false);
    }
  }, []);

  const fetchGlDetailReport = useCallback(async (filters) => {
    setGlDetailLoading(true);
    setGlDetailError("");
    try {
      const payload = await getJson(`/api/erp/reports/gl-detail${trialBalanceQuery(filters)}`);
      setGlDetailReport(payload);
      setMessage(`GL Detail refreshed with ${formatNumber(payload.row_count ?? 0)} journal lines`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "GL Detail unavailable";
      setGlDetailReport(emptyGlDetailReport);
      setGlDetailError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setGlDetailLoading(false);
    }
  }, []);

  const fetchJournalRegisterReport = useCallback(async (filters) => {
    setJournalRegisterLoading(true);
    setJournalRegisterError("");
    try {
      const payload = await getJson(`/api/erp/reports/journal-register${trialBalanceQuery(filters)}`);
      setJournalRegisterReport(payload);
      setMessage(`Journal Register refreshed with ${formatNumber(payload.journal_count ?? 0)} journals`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Journal Register unavailable";
      setJournalRegisterReport(emptyJournalRegisterReport);
      setJournalRegisterError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setJournalRegisterLoading(false);
    }
  }, []);

  const fetchIncomeStatementReport = useCallback(async (filters) => {
    setIncomeStatementLoading(true);
    setIncomeStatementError("");
    try {
      const payload = await getJson(`/api/erp/reports/income-statement${trialBalanceQuery(filters)}`);
      setIncomeStatementReport(payload);
      setMessage(`Income Statement refreshed with net income ${formatMoney(payload.net_income)}`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Income Statement unavailable";
      setIncomeStatementReport(emptyIncomeStatementReport);
      setIncomeStatementError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setIncomeStatementLoading(false);
    }
  }, []);

  const fetchBalanceSheetReport = useCallback(async (filters) => {
    setBalanceSheetLoading(true);
    setBalanceSheetError("");
    try {
      const payload = await getJson(`/api/erp/reports/balance-sheet${trialBalanceQuery(filters)}`);
      setBalanceSheetReport(payload);
      setMessage(payload.is_balanced ? "Balance Sheet refreshed and balanced" : "Balance Sheet refreshed with reconciliation difference");
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Balance Sheet unavailable";
      setBalanceSheetReport(emptyBalanceSheetReport);
      setBalanceSheetError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setBalanceSheetLoading(false);
    }
  }, []);

  const fetchCashFlowStatementReport = useCallback(async (filters) => {
    setCashFlowStatementLoading(true);
    setCashFlowStatementError("");
    try {
      const payload = await getJson(`/api/erp/reports/cash-flow-statement${trialBalanceQuery(filters)}`);
      setCashFlowStatementReport(payload);
      setMessage(
        payload.is_reconciled
          ? `Cash Flow Statement refreshed with net change ${formatMoney(payload.net_change_in_cash)}`
          : "Cash Flow Statement refreshed with reconciliation difference",
      );
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Cash Flow Statement unavailable";
      setCashFlowStatementReport(emptyCashFlowStatementReport);
      setCashFlowStatementError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setCashFlowStatementLoading(false);
    }
  }, []);

  const fetchCashPositionReport = useCallback(async (filters) => {
    setCashPositionLoading(true);
    setCashPositionError("");
    try {
      const payload = await getJson(`/api/erp/reports/cash-position${cashPositionQuery(filters)}`);
      setCashPositionReport(payload);
      setMessage(`Cash Position refreshed at ${formatMoney(payload.total_cash_balance)}`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Cash Position unavailable";
      setCashPositionReport(emptyCashPositionReport);
      setCashPositionError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setCashPositionLoading(false);
    }
  }, []);

  const fetchBankReconciliationStatusReport = useCallback(async (filters) => {
    setBankReconciliationStatusLoading(true);
    setBankReconciliationStatusError("");
    try {
      const payload = await getJson(`/api/erp/reports/bank-reconciliation-status${bankReconciliationStatusQuery(filters)}`);
      setBankReconciliationStatusReport(payload);
      setMessage(`Bank Reconciliation Status refreshed for ${formatNumber(payload.account_count ?? 0)} accounts`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Bank Reconciliation Status unavailable";
      setBankReconciliationStatusReport(emptyBankReconciliationStatusReport);
      setBankReconciliationStatusError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setBankReconciliationStatusLoading(false);
    }
  }, []);

  const fetchInventoryValuationReport = useCallback(async (filters) => {
    setInventoryValuationLoading(true);
    setInventoryValuationError("");
    try {
      const payload = await getJson(`/api/erp/reports/inventory-valuation${inventoryValuationQuery(filters)}`);
      setInventoryValuationReport(payload);
      const missingCosts = Number(payload.missing_cost_count || 0);
      setMessage(
        missingCosts
          ? `Inventory Valuation refreshed with ${missingCosts} missing cost ${missingCosts === 1 ? "row" : "rows"}`
          : `Inventory Valuation refreshed at ${formatMoney(payload.total_inventory_value)}`,
      );
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Inventory Valuation unavailable";
      setInventoryValuationReport(emptyInventoryValuationReport);
      setInventoryValuationError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setInventoryValuationLoading(false);
    }
  }, []);

  const fetchArAgingReport = useCallback(async (filters) => {
    setArAgingLoading(true);
    setArAgingError("");
    try {
      const payload = await getJson(`/api/erp/reports/ar-aging${trialBalanceQuery(filters)}`);
      setArAgingReport(payload);
      setMessage(`AR Aging refreshed with ${formatNumber(payload.row_count ?? 0)} invoice rows`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "AR Aging unavailable";
      setArAgingReport(emptyArAgingReport);
      setArAgingError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setArAgingLoading(false);
    }
  }, []);

  const fetchCustomerBalanceReport = useCallback(async (filters) => {
    setCustomerBalanceLoading(true);
    setCustomerBalanceError("");
    try {
      const payload = await getJson(`/api/erp/reports/customer-balances${trialBalanceQuery(filters)}`);
      setCustomerBalanceReport(payload);
      setMessage(`Customer Balances refreshed with ${formatNumber(payload.row_count ?? 0)} customer rows`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Customer Balances unavailable";
      setCustomerBalanceReport(emptyCustomerBalanceReport);
      setCustomerBalanceError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setCustomerBalanceLoading(false);
    }
  }, []);

  const fetchApAgingReport = useCallback(async (filters) => {
    setApAgingLoading(true);
    setApAgingError("");
    try {
      const query = trialBalanceQuery({
        ...filters,
        include_scheduled_payments: String(Boolean(filters.include_scheduled_payments)),
      });
      const payload = await getJson(`/api/erp/reports/ap-aging${query}`);
      setApAgingReport(payload);
      setMessage(`AP Aging refreshed with ${formatNumber(payload.row_count ?? 0)} invoice rows`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "AP Aging unavailable";
      setApAgingReport(emptyApAgingReport);
      setApAgingError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setApAgingLoading(false);
    }
  }, []);

  const fetchVendorBalanceReport = useCallback(async (filters) => {
    setVendorBalanceLoading(true);
    setVendorBalanceError("");
    try {
      const query = trialBalanceQuery({
        ...filters,
        include_scheduled_payments: String(Boolean(filters.include_scheduled_payments)),
      });
      const payload = await getJson(`/api/erp/reports/vendor-balances${query}`);
      setVendorBalanceReport(payload);
      setMessage(`Vendor Balances refreshed with ${formatNumber(payload.row_count ?? 0)} vendor rows`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Vendor Balances unavailable";
      setVendorBalanceReport(emptyVendorBalanceReport);
      setVendorBalanceError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setVendorBalanceLoading(false);
    }
  }, []);

  const fetchFixedAssetRegisterReport = useCallback(async (filters) => {
    setFixedAssetRegisterLoading(true);
    setFixedAssetRegisterError("");
    try {
      const payload = await getJson(`/api/erp/reports/fixed-asset-register${trialBalanceQuery(filters)}`);
      setFixedAssetRegisterReport(payload);
      setMessage(`Fixed Asset Register refreshed with ${formatNumber(payload.asset_count ?? 0)} assets`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Fixed Asset Register unavailable";
      setFixedAssetRegisterReport(emptyFixedAssetRegisterReport);
      setFixedAssetRegisterError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setFixedAssetRegisterLoading(false);
    }
  }, []);

  const fetchFixedAssetForecastReport = useCallback(async (filters) => {
    setFixedAssetForecastLoading(true);
    setFixedAssetForecastError("");
    try {
      const payload = await getJson(`/api/erp/reports/depreciation-forecast${trialBalanceQuery(filters)}`);
      setFixedAssetForecastReport(payload);
      setMessage(`Depreciation Forecast refreshed with ${formatNumber(payload.forecast_line_count ?? 0)} lines`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Depreciation Forecast unavailable";
      setFixedAssetForecastReport(emptyFixedAssetForecastReport);
      setFixedAssetForecastError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setFixedAssetForecastLoading(false);
    }
  }, []);

  const fetchFixedAssetDisposalReport = useCallback(async (filters) => {
    setFixedAssetDisposalLoading(true);
    setFixedAssetDisposalError("");
    try {
      const payload = await getJson(`/api/erp/reports/fixed-asset-disposals${trialBalanceQuery(filters)}`);
      setFixedAssetDisposalReport(payload);
      setMessage(`Disposal Register refreshed with ${formatNumber(payload.disposal_count ?? 0)} disposals`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Disposal Register unavailable";
      setFixedAssetDisposalReport(emptyFixedAssetDisposalReport);
      setFixedAssetDisposalError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setFixedAssetDisposalLoading(false);
    }
  }, []);

  const fetchFinancialCloseDashboard = useCallback(async () => {
    setFinancialCloseLoading(true);
    setFinancialCloseError("");
    try {
      const payload = await getJson("/api/erp/financial-close/dashboard");
      setFinancialCloseDashboard(payload);
      setFinancialCloseForm((current) => {
        const periodStillAvailable = payload.periods?.some((period) => period.period_id === current.period_id);
        return current.period_id && periodStillAvailable ? current : defaultFinancialCloseForm(payload.periods ?? []);
      });
      setMessage(`Financial Close dashboard refreshed with ${formatNumber(payload.runs?.length ?? 0)} close runs`);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Financial Close dashboard unavailable";
      setFinancialCloseDashboard(emptyFinancialCloseDashboard);
      setFinancialCloseError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setFinancialCloseLoading(false);
    }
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

  async function postFinancialCloseWorkflow(action, phase, { confirm = false } = {}) {
    const response = await fetch(apiUrl(financialCloseWorkflowPath(action, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(financialCloseRequestBody(financialCloseForm)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewFinancialCloseWorkflow(action) {
    setFinancialCloseBusy(true);
    setFinancialClosePreview(null);
    setFinancialCloseErrors([]);
    try {
      const payload = await postFinancialCloseWorkflow(action, "preview");
      setFinancialClosePreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setFinancialCloseErrors(errors);
      setMessage(errors.length ? "Financial Close validation needs attention" : "Financial Close preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setFinancialCloseErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setFinancialCloseBusy(false);
    }
  }

  async function commitFinancialCloseWorkflow(action) {
    if (!financialClosePreview?.validation?.valid) return;
    setFinancialCloseBusy(true);
    setFinancialCloseErrors([]);
    try {
      await postFinancialCloseWorkflow(action, "commit", { confirm: true });
      setMessage("Financial Close workflow committed");
      setFinancialClosePreview(null);
      await Promise.all([fetchFinancialCloseDashboard(), loadFiscalPeriods()]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setFinancialCloseErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setFinancialCloseBusy(false);
    }
  }

  async function postChartAccountWorkflow(phase, { confirm = false } = {}) {
    if (!chartAccountModal) return null;
    const response = await fetch(apiUrl(chartAccountWorkflowPath(chartAccountModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(chartAccountRequestBody(chartAccountForm, chartAccountModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewChartAccountWorkflow() {
    if (!chartAccountModal) return;
    setChartAccountBusy(true);
    setChartAccountPreview(null);
    setChartAccountErrors([]);
    try {
      const payload = await postChartAccountWorkflow("preview");
      setChartAccountPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setChartAccountErrors(errors);
      setMessage(errors.length ? "Chart of Accounts validation needs attention" : "Chart of Accounts preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setChartAccountErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setChartAccountBusy(false);
    }
  }

  async function commitChartAccountWorkflow() {
    if (!chartAccountModal || !chartAccountPreview?.validation?.valid) return;
    setChartAccountBusy(true);
    setChartAccountErrors([]);
    try {
      await postChartAccountWorkflow("commit", { confirm: true });
      setMessage("Chart of Accounts workflow committed");
      setChartAccountModal(null);
      setChartAccountPreview(null);
      setChartAccountForm(defaultChartAccountForm());
      await loadChartAccounts();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setChartAccountErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setChartAccountBusy(false);
    }
  }

  async function postFiscalPeriodWorkflow(phase, { confirm = false } = {}) {
    if (!fiscalPeriodModal) return null;
    const response = await fetch(apiUrl(fiscalPeriodWorkflowPath(fiscalPeriodModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(fiscalPeriodRequestBody(fiscalPeriodForm, fiscalPeriodModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewFiscalPeriodWorkflow() {
    if (!fiscalPeriodModal) return;
    setFiscalPeriodBusy(true);
    setFiscalPeriodPreview(null);
    setFiscalPeriodErrors([]);
    try {
      const payload = await postFiscalPeriodWorkflow("preview");
      setFiscalPeriodPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setFiscalPeriodErrors(errors);
      setMessage(errors.length ? "Fiscal Period validation needs attention" : "Fiscal Period preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setFiscalPeriodErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setFiscalPeriodBusy(false);
    }
  }

  async function commitFiscalPeriodWorkflow() {
    if (!fiscalPeriodModal || !fiscalPeriodPreview?.validation?.valid) return;
    setFiscalPeriodBusy(true);
    setFiscalPeriodErrors([]);
    try {
      await postFiscalPeriodWorkflow("commit", { confirm: true });
      setMessage("Fiscal Period workflow committed");
      setFiscalPeriodModal(null);
      setFiscalPeriodPreview(null);
      setFiscalPeriodForm(defaultFiscalPeriodForm());
      await loadFiscalPeriods();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setFiscalPeriodErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setFiscalPeriodBusy(false);
    }
  }

  async function postJournalEntryWorkflow(phase, { confirm = false } = {}) {
    if (!journalEntryModal) return null;
    const response = await fetch(apiUrl(journalEntryWorkflowPath(journalEntryModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(journalEntryRequestBody(journalEntryForm, journalEntryModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewJournalEntryWorkflow() {
    if (!journalEntryModal) return;
    setJournalEntryBusy(true);
    setJournalEntryPreview(null);
    setJournalEntryErrors([]);
    try {
      const payload = await postJournalEntryWorkflow("preview");
      setJournalEntryPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setJournalEntryErrors(errors);
      setMessage(errors.length ? "Journal Entry validation needs attention" : "Journal Entry preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setJournalEntryErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setJournalEntryBusy(false);
    }
  }

  async function commitJournalEntryWorkflow() {
    if (!journalEntryModal || !journalEntryPreview?.validation?.valid) return;
    setJournalEntryBusy(true);
    setJournalEntryErrors([]);
    try {
      await postJournalEntryWorkflow("commit", { confirm: true });
      setMessage("Journal Entry workflow committed");
      setJournalEntryModal(null);
      setJournalEntryPreview(null);
      setJournalEntryForm(defaultJournalEntryForm());
      await loadJournalEntries();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setJournalEntryErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setJournalEntryBusy(false);
    }
  }

  async function postVendorWorkflow(phase, { confirm = false } = {}) {
    if (!vendorModal) return null;
    const response = await fetch(apiUrl(vendorWorkflowPath(vendorModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(vendorRequestBody(vendorForm, vendorModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewVendorWorkflow() {
    if (!vendorModal) return;
    setVendorBusy(true);
    setVendorPreview(null);
    setVendorErrors([]);
    try {
      const payload = await postVendorWorkflow("preview");
      setVendorPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setVendorErrors(errors);
      setMessage(errors.length ? "Vendor validation needs attention" : "Vendor Management preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setVendorErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setVendorBusy(false);
    }
  }

  async function commitVendorWorkflow() {
    if (!vendorModal || !vendorPreview?.validation?.valid) return;
    setVendorBusy(true);
    setVendorErrors([]);
    try {
      await postVendorWorkflow("commit", { confirm: true });
      setMessage("Vendor Management workflow committed");
      setVendorModal(null);
      setVendorPreview(null);
      setVendorForm(defaultVendorForm());
      await loadVendors();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setVendorErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setVendorBusy(false);
    }
  }

  async function postCustomerWorkflow(phase, { confirm = false } = {}) {
    if (!customerModal) return null;
    const response = await fetch(apiUrl(customerWorkflowPath(customerModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(customerRequestBody(customerForm, customerModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewCustomerWorkflow() {
    if (!customerModal) return;
    setCustomerBusy(true);
    setCustomerPreview(null);
    setCustomerErrors([]);
    try {
      const payload = await postCustomerWorkflow("preview");
      setCustomerPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setCustomerErrors(errors);
      setMessage(errors.length ? "Customer validation needs attention" : "Customer Management preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setCustomerErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setCustomerBusy(false);
    }
  }

  async function commitCustomerWorkflow() {
    if (!customerModal || !customerPreview?.validation?.valid) return;
    setCustomerBusy(true);
    setCustomerErrors([]);
    try {
      await postCustomerWorkflow("commit", { confirm: true });
      setMessage("Customer Management workflow committed");
      setCustomerModal(null);
      setCustomerPreview(null);
      setCustomerForm(defaultCustomerForm());
      await loadCustomers();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setCustomerErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setCustomerBusy(false);
    }
  }

  async function postArInvoiceWorkflow(phase, { confirm = false } = {}) {
    if (!arInvoiceModal) return null;
    const response = await fetch(apiUrl(arInvoiceWorkflowPath(arInvoiceModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(arInvoiceRequestBody(arInvoiceForm, arInvoiceModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewArInvoiceWorkflow() {
    if (!arInvoiceModal) return;
    setArInvoiceBusy(true);
    setArInvoicePreview(null);
    setArInvoiceErrors([]);
    try {
      const payload = await postArInvoiceWorkflow("preview");
      setArInvoicePreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setArInvoiceErrors(errors);
      setMessage(errors.length ? "AR Invoice validation needs attention" : "AR Invoice preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setArInvoiceErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setArInvoiceBusy(false);
    }
  }

  async function commitArInvoiceWorkflow() {
    if (!arInvoiceModal || !arInvoicePreview?.validation?.valid) return;
    setArInvoiceBusy(true);
    setArInvoiceErrors([]);
    try {
      await postArInvoiceWorkflow("commit", { confirm: true });
      setMessage("AR Invoice workflow committed");
      setArInvoiceModal(null);
      setArInvoicePreview(null);
      setArInvoiceForm(defaultArInvoiceForm());
      await loadArInvoices();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setArInvoiceErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setArInvoiceBusy(false);
    }
  }

  async function postCashReceiptWorkflow(phase, { confirm = false } = {}) {
    if (!cashReceiptModal) return null;
    const response = await fetch(apiUrl(cashReceiptWorkflowPath(cashReceiptModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(cashReceiptRequestBody(cashReceiptForm, cashReceiptModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewCashReceiptWorkflow() {
    if (!cashReceiptModal) return;
    setCashReceiptBusy(true);
    setCashReceiptPreview(null);
    setCashReceiptErrors([]);
    try {
      const payload = await postCashReceiptWorkflow("preview");
      setCashReceiptPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setCashReceiptErrors(errors);
      setMessage(errors.length ? "Cash Receipt validation needs attention" : "Cash Receipt preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setCashReceiptErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setCashReceiptBusy(false);
    }
  }

  async function commitCashReceiptWorkflow() {
    if (!cashReceiptModal || !cashReceiptPreview?.validation?.valid) return;
    setCashReceiptBusy(true);
    setCashReceiptErrors([]);
    try {
      await postCashReceiptWorkflow("commit", { confirm: true });
      setMessage("Cash Receipt workflow committed");
      setCashReceiptModal(null);
      setCashReceiptPreview(null);
      setCashReceiptForm(defaultCashReceiptForm());
      await Promise.all([loadCashReceipts(), loadArInvoices(), loadEligibleCashReceiptInvoices()]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setCashReceiptErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setCashReceiptBusy(false);
    }
  }

  async function postBankAccountWorkflow(phase, { confirm = false } = {}) {
    if (!bankAccountModal) return null;
    const response = await fetch(apiUrl(bankAccountWorkflowPath(bankAccountModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(bankAccountRequestBody(bankAccountForm, bankAccountModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewBankAccountWorkflow() {
    if (!bankAccountModal) return;
    setBankAccountBusy(true);
    setBankAccountPreview(null);
    setBankAccountErrors([]);
    try {
      const payload = await postBankAccountWorkflow("preview");
      setBankAccountPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setBankAccountErrors(errors);
      setMessage(errors.length ? "Bank Account validation needs attention" : "Bank Account preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setBankAccountErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setBankAccountBusy(false);
    }
  }

  async function commitBankAccountWorkflow() {
    if (!bankAccountModal || !bankAccountPreview?.validation?.valid) return;
    setBankAccountBusy(true);
    setBankAccountErrors([]);
    try {
      await postBankAccountWorkflow("commit", { confirm: true });
      setMessage("Bank Account workflow committed");
      setBankAccountModal(null);
      setBankAccountPreview(null);
      setBankAccountForm(defaultBankAccountForm());
      await Promise.all([loadBankAccounts(), fetchCashPositionReport(cashPositionFilters)]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setBankAccountErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setBankAccountBusy(false);
    }
  }

  async function postCashLedgerEntryWorkflow(phase, { confirm = false } = {}) {
    if (!cashLedgerEntryModal) return null;
    const response = await fetch(apiUrl(cashLedgerEntryWorkflowPath(cashLedgerEntryModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(cashLedgerEntryRequestBody(cashLedgerEntryForm, cashLedgerEntryModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewCashLedgerEntryWorkflow() {
    if (!cashLedgerEntryModal) return;
    setCashLedgerEntryBusy(true);
    setCashLedgerEntryPreview(null);
    setCashLedgerEntryErrors([]);
    try {
      const payload = await postCashLedgerEntryWorkflow("preview");
      setCashLedgerEntryPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setCashLedgerEntryErrors(errors);
      setMessage(errors.length ? "Cash Ledger validation needs attention" : "Cash Ledger preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setCashLedgerEntryErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setCashLedgerEntryBusy(false);
    }
  }

  async function commitCashLedgerEntryWorkflow() {
    if (!cashLedgerEntryModal || !cashLedgerEntryPreview?.validation?.valid) return;
    setCashLedgerEntryBusy(true);
    setCashLedgerEntryErrors([]);
    try {
      await postCashLedgerEntryWorkflow("commit", { confirm: true });
      setMessage(cashLedgerEntryModal.mode === "action" ? "Cash Ledger action committed" : "Cash Ledger entry committed");
      setCashLedgerEntryModal(null);
      setCashLedgerEntryPreview(null);
      setCashLedgerEntryForm(defaultCashLedgerEntryForm());
      await Promise.all([
        loadCashLedgerEntries(),
        loadBankAccounts(),
        fetchCashPositionReport(cashPositionFilters),
      ]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setCashLedgerEntryErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setCashLedgerEntryBusy(false);
    }
  }

  async function postBankStatementWorkflow(phase, { confirm = false } = {}) {
    if (!bankStatementModal) return null;
    const response = await fetch(apiUrl(bankStatementWorkflowPath(bankStatementModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(bankStatementRequestBody(bankStatementForm, bankStatementModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewBankStatementWorkflow() {
    if (!bankStatementModal) return;
    setBankStatementBusy(true);
    setBankStatementPreview(null);
    setBankStatementErrors([]);
    try {
      const payload = await postBankStatementWorkflow("preview");
      setBankStatementPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setBankStatementErrors(errors);
      setMessage(errors.length ? "Bank Statement validation needs attention" : "Bank Statement preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setBankStatementErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setBankStatementBusy(false);
    }
  }

  async function commitBankStatementWorkflow() {
    if (!bankStatementModal || !bankStatementPreview?.validation?.valid) return;
    setBankStatementBusy(true);
    setBankStatementErrors([]);
    try {
      await postBankStatementWorkflow("commit", { confirm: true });
      setMessage(bankStatementModal.mode === "action" ? "Bank Statement action committed" : "Bank Statement committed");
      setBankStatementModal(null);
      setBankStatementPreview(null);
      setBankStatementForm(defaultBankStatementForm());
      await Promise.all([
        loadBankStatements(),
        fetchBankReconciliationStatusReport(bankReconciliationStatusFilters),
      ]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setBankStatementErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setBankStatementBusy(false);
    }
  }

  async function postBankReconciliationWorkflow(phase, { confirm = false } = {}) {
    if (!bankReconciliationModal) return null;
    const response = await fetch(apiUrl(bankReconciliationWorkflowPath(bankReconciliationModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(bankReconciliationRequestBody(bankReconciliationForm, bankReconciliationModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewBankReconciliationWorkflow() {
    if (!bankReconciliationModal) return;
    setBankReconciliationBusy(true);
    setBankReconciliationPreview(null);
    setBankReconciliationErrors([]);
    try {
      const payload = await postBankReconciliationWorkflow("preview");
      setBankReconciliationPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setBankReconciliationErrors(errors);
      setMessage(errors.length ? "Bank Reconciliation validation needs attention" : "Bank Reconciliation preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setBankReconciliationErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setBankReconciliationBusy(false);
    }
  }

  async function commitBankReconciliationWorkflow() {
    if (!bankReconciliationModal || !bankReconciliationPreview?.validation?.valid) return;
    setBankReconciliationBusy(true);
    setBankReconciliationErrors([]);
    try {
      await postBankReconciliationWorkflow("commit", { confirm: true });
      setMessage(bankReconciliationModal.mode === "action" ? "Bank Reconciliation action committed" : "Bank Reconciliation committed");
      setBankReconciliationModal(null);
      setBankReconciliationPreview(null);
      setBankReconciliationForm(defaultBankReconciliationForm());
      await Promise.all([
        loadBankReconciliations(),
        loadBankStatements(),
        loadCashLedgerEntries(),
        fetchCashPositionReport(cashPositionFilters),
        fetchBankReconciliationStatusReport(bankReconciliationStatusFilters),
      ]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setBankReconciliationErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setBankReconciliationBusy(false);
    }
  }

  async function postApInvoiceWorkflow(phase, { confirm = false } = {}) {
    if (!apInvoiceModal) return null;
    const response = await fetch(apiUrl(apInvoiceWorkflowPath(apInvoiceModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(apInvoiceRequestBody(apInvoiceForm, apInvoiceModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewApInvoiceWorkflow() {
    if (!apInvoiceModal) return;
    setApInvoiceBusy(true);
    setApInvoicePreview(null);
    setApInvoiceErrors([]);
    try {
      const payload = await postApInvoiceWorkflow("preview");
      setApInvoicePreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setApInvoiceErrors(errors);
      setMessage(errors.length ? "AP Invoice validation needs attention" : "AP Invoice preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setApInvoiceErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setApInvoiceBusy(false);
    }
  }

  async function commitApInvoiceWorkflow() {
    if (!apInvoiceModal || !apInvoicePreview?.validation?.valid) return;
    setApInvoiceBusy(true);
    setApInvoiceErrors([]);
    try {
      await postApInvoiceWorkflow("commit", { confirm: true });
      setMessage("AP Invoice workflow committed");
      setApInvoiceModal(null);
      setApInvoicePreview(null);
      setApInvoiceForm(defaultApInvoiceForm());
      await loadApInvoices();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setApInvoiceErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setApInvoiceBusy(false);
    }
  }

  async function postPaymentRunWorkflow(phase, { confirm = false } = {}) {
    if (!paymentRunModal) return null;
    const response = await fetch(apiUrl(paymentRunWorkflowPath(paymentRunModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(paymentRunRequestBody(paymentRunForm, paymentRunModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewPaymentRunWorkflow() {
    if (!paymentRunModal) return;
    setPaymentRunBusy(true);
    setPaymentRunPreview(null);
    setPaymentRunErrors([]);
    try {
      const payload = await postPaymentRunWorkflow("preview");
      setPaymentRunPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setPaymentRunErrors(errors);
      setMessage(errors.length ? "Payment Run validation needs attention" : "Payment Run preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setPaymentRunErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setPaymentRunBusy(false);
    }
  }

  async function commitPaymentRunWorkflow() {
    if (!paymentRunModal || !paymentRunPreview?.validation?.valid) return;
    setPaymentRunBusy(true);
    setPaymentRunErrors([]);
    try {
      await postPaymentRunWorkflow("commit", { confirm: true });
      setMessage("Payment Run workflow committed");
      setPaymentRunModal(null);
      setPaymentRunPreview(null);
      setPaymentRunForm(defaultPaymentRunForm());
      await Promise.all([loadPaymentRuns(), loadEligiblePaymentInvoices(), loadApInvoices()]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setPaymentRunErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setPaymentRunBusy(false);
    }
  }

  async function postInventoryItemWorkflow(phase, { confirm = false } = {}) {
    if (!inventoryItemModal) return null;
    const response = await fetch(apiUrl(inventoryItemWorkflowPath(inventoryItemModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(inventoryItemRequestBody(inventoryItemForm, inventoryItemModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewInventoryItemWorkflow() {
    if (!inventoryItemModal) return;
    setInventoryItemBusy(true);
    setInventoryItemPreview(null);
    setInventoryItemErrors([]);
    try {
      const payload = await postInventoryItemWorkflow("preview");
      setInventoryItemPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setInventoryItemErrors(errors);
      setMessage(errors.length ? "Item Master validation needs attention" : "Item Master preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setInventoryItemErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setInventoryItemBusy(false);
    }
  }

  async function commitInventoryItemWorkflow() {
    if (!inventoryItemModal || !inventoryItemPreview?.validation?.valid) return;
    setInventoryItemBusy(true);
    setInventoryItemErrors([]);
    try {
      await postInventoryItemWorkflow("commit", { confirm: true });
      setMessage("Item Master workflow committed");
      setInventoryItemModal(null);
      setInventoryItemPreview(null);
      setInventoryItemForm(defaultInventoryItemForm());
      await loadInventoryItems();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setInventoryItemErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setInventoryItemBusy(false);
    }
  }

  async function postWarehouseWorkflow(phase, { confirm = false } = {}) {
    if (!warehouseModal) return null;
    const response = await fetch(apiUrl(warehouseWorkflowPath(warehouseModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(warehouseRequestBody(warehouseForm, warehouseModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewWarehouseWorkflow() {
    if (!warehouseModal) return;
    setWarehouseBusy(true);
    setWarehousePreview(null);
    setWarehouseErrors([]);
    try {
      const payload = await postWarehouseWorkflow("preview");
      setWarehousePreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setWarehouseErrors(errors);
      setMessage(errors.length ? "Warehouse validation needs attention" : "Warehouse preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setWarehouseErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setWarehouseBusy(false);
    }
  }

  async function commitWarehouseWorkflow() {
    if (!warehouseModal || !warehousePreview?.validation?.valid) return;
    setWarehouseBusy(true);
    setWarehouseErrors([]);
    try {
      await postWarehouseWorkflow("commit", { confirm: true });
      setMessage("Warehouse workflow committed");
      setWarehouseModal(null);
      setWarehousePreview(null);
      setWarehouseForm(defaultWarehouseForm());
      await loadWarehouses();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setWarehouseErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setWarehouseBusy(false);
    }
  }

  async function postInventoryTransactionWorkflow(phase, { confirm = false } = {}) {
    if (!inventoryTransactionModal) return null;
    const response = await fetch(apiUrl(inventoryTransactionWorkflowPath(inventoryTransactionModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(inventoryTransactionRequestBody(inventoryTransactionForm, inventoryTransactionModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewInventoryTransactionWorkflow() {
    if (!inventoryTransactionModal) return;
    setInventoryTransactionBusy(true);
    setInventoryTransactionPreview(null);
    setInventoryTransactionErrors([]);
    try {
      const payload = await postInventoryTransactionWorkflow("preview");
      setInventoryTransactionPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setInventoryTransactionErrors(errors);
      setMessage(errors.length ? "Inventory Transaction validation needs attention" : "Inventory Transaction preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setInventoryTransactionErrors(
        errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }],
      );
      setMessage(fallback);
    } finally {
      setInventoryTransactionBusy(false);
    }
  }

  async function commitInventoryTransactionWorkflow() {
    if (!inventoryTransactionModal || !inventoryTransactionPreview?.validation?.valid) return;
    setInventoryTransactionBusy(true);
    setInventoryTransactionErrors([]);
    try {
      await postInventoryTransactionWorkflow("commit", { confirm: true });
      setMessage("Inventory Transaction workflow committed");
      setInventoryTransactionModal(null);
      setInventoryTransactionPreview(null);
      setInventoryTransactionForm(defaultInventoryTransactionForm());
      await Promise.all([loadInventoryTransactions(), loadStockBalances()]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setInventoryTransactionErrors(
        errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }],
      );
      setMessage(fallback);
    } finally {
      setInventoryTransactionBusy(false);
    }
  }

  async function postCycleCountWorkflow(phase, { confirm = false } = {}) {
    if (!cycleCountModal) return null;
    const response = await fetch(apiUrl(cycleCountWorkflowPath(cycleCountModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(cycleCountRequestBody(cycleCountForm, cycleCountModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewCycleCountWorkflow() {
    if (!cycleCountModal) return;
    setCycleCountBusy(true);
    setCycleCountPreview(null);
    setCycleCountErrors([]);
    try {
      const payload = await postCycleCountWorkflow("preview");
      setCycleCountPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setCycleCountErrors(errors);
      setMessage(errors.length ? "Cycle Count validation needs attention" : "Cycle Count preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setCycleCountErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setCycleCountBusy(false);
    }
  }

  async function commitCycleCountWorkflow() {
    if (!cycleCountModal || !cycleCountPreview?.validation?.valid) return;
    setCycleCountBusy(true);
    setCycleCountErrors([]);
    try {
      await postCycleCountWorkflow("commit", { confirm: true });
      setMessage("Cycle Count workflow committed");
      setCycleCountModal(null);
      setCycleCountPreview(null);
      setCycleCountForm(defaultCycleCountForm());
      await Promise.all([loadCycleCounts(), loadInventoryTransactions(), loadStockBalances()]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setCycleCountErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setCycleCountBusy(false);
    }
  }

  async function postFixedAssetWorkflow(phase, { confirm = false } = {}) {
    if (!fixedAssetModal) return null;
    const response = await fetch(apiUrl(fixedAssetWorkflowPath(fixedAssetModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(fixedAssetRequestBody(fixedAssetForm, fixedAssetModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewFixedAssetWorkflow() {
    if (!fixedAssetModal) return;
    setFixedAssetBusy(true);
    setFixedAssetPreview(null);
    setFixedAssetErrors([]);
    try {
      const payload = await postFixedAssetWorkflow("preview");
      setFixedAssetPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setFixedAssetErrors(errors);
      setMessage(errors.length ? "Fixed Asset validation needs attention" : "Fixed Asset preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setFixedAssetErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setFixedAssetBusy(false);
    }
  }

  async function commitFixedAssetWorkflow() {
    if (!fixedAssetModal || !fixedAssetPreview?.validation?.valid) return;
    setFixedAssetBusy(true);
    setFixedAssetErrors([]);
    try {
      await postFixedAssetWorkflow("commit", { confirm: true });
      setMessage("Fixed Asset workflow committed");
      setFixedAssetModal(null);
      setFixedAssetPreview(null);
      setFixedAssetForm(defaultFixedAssetForm());
      await loadFixedAssets();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setFixedAssetErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setFixedAssetBusy(false);
    }
  }

  async function postDepreciationScheduleWorkflow(phase, { confirm = false } = {}) {
    if (!depreciationScheduleModal) return null;
    const response = await fetch(apiUrl(depreciationScheduleWorkflowPath(depreciationScheduleModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(depreciationScheduleRequestBody(depreciationScheduleForm, depreciationScheduleModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewDepreciationScheduleWorkflow() {
    if (!depreciationScheduleModal) return;
    setDepreciationScheduleBusy(true);
    setDepreciationSchedulePreview(null);
    setDepreciationScheduleErrors([]);
    try {
      const payload = await postDepreciationScheduleWorkflow("preview");
      setDepreciationSchedulePreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setDepreciationScheduleErrors(errors);
      setMessage(errors.length ? "Depreciation validation needs attention" : "Depreciation preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setDepreciationScheduleErrors(
        errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }],
      );
      setMessage(fallback);
    } finally {
      setDepreciationScheduleBusy(false);
    }
  }

  async function commitDepreciationScheduleWorkflow() {
    if (!depreciationScheduleModal || !depreciationSchedulePreview?.validation?.valid) return;
    setDepreciationScheduleBusy(true);
    setDepreciationScheduleErrors([]);
    try {
      await postDepreciationScheduleWorkflow("commit", { confirm: true });
      setMessage("Depreciation workflow committed");
      setDepreciationScheduleModal(null);
      setDepreciationSchedulePreview(null);
      setDepreciationScheduleForm(defaultDepreciationScheduleForm());
      await Promise.all([loadDepreciationSchedules(), loadFixedAssets()]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setDepreciationScheduleErrors(
        errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }],
      );
      setMessage(fallback);
    } finally {
      setDepreciationScheduleBusy(false);
    }
  }

  async function postFixedAssetTransferWorkflow(phase, { confirm = false } = {}) {
    if (!fixedAssetTransferModal) return null;
    const response = await fetch(apiUrl(fixedAssetTransferWorkflowPath(fixedAssetTransferModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(fixedAssetTransferRequestBody(fixedAssetTransferForm, fixedAssetTransferModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewFixedAssetTransferWorkflow() {
    if (!fixedAssetTransferModal) return;
    setFixedAssetTransferBusy(true);
    setFixedAssetTransferPreview(null);
    setFixedAssetTransferErrors([]);
    try {
      const payload = await postFixedAssetTransferWorkflow("preview");
      setFixedAssetTransferPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setFixedAssetTransferErrors(errors);
      setMessage(errors.length ? "Asset Transfer validation needs attention" : "Asset Transfer preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setFixedAssetTransferErrors(
        errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }],
      );
      setMessage(fallback);
    } finally {
      setFixedAssetTransferBusy(false);
    }
  }

  async function commitFixedAssetTransferWorkflow() {
    if (!fixedAssetTransferModal || !fixedAssetTransferPreview?.validation?.valid) return;
    setFixedAssetTransferBusy(true);
    setFixedAssetTransferErrors([]);
    try {
      await postFixedAssetTransferWorkflow("commit", { confirm: true });
      setMessage("Asset Transfer workflow committed");
      setFixedAssetTransferModal(null);
      setFixedAssetTransferPreview(null);
      setFixedAssetTransferForm(defaultFixedAssetTransferForm());
      await Promise.all([loadFixedAssetTransfers(), loadFixedAssets()]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setFixedAssetTransferErrors(
        errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }],
      );
      setMessage(fallback);
    } finally {
      setFixedAssetTransferBusy(false);
    }
  }

  async function postFixedAssetDisposalWorkflow(phase, { confirm = false } = {}) {
    if (!fixedAssetDisposalModal) return null;
    const response = await fetch(apiUrl(fixedAssetDisposalWorkflowPath(fixedAssetDisposalModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(fixedAssetDisposalRequestBody(fixedAssetDisposalForm, fixedAssetDisposalModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewFixedAssetDisposalWorkflow() {
    if (!fixedAssetDisposalModal) return;
    setFixedAssetDisposalBusy(true);
    setFixedAssetDisposalPreview(null);
    setFixedAssetDisposalErrors([]);
    try {
      const payload = await postFixedAssetDisposalWorkflow("preview");
      setFixedAssetDisposalPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setFixedAssetDisposalErrors(errors);
      setMessage(errors.length ? "Asset Disposal validation needs attention" : "Asset Disposal preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setFixedAssetDisposalErrors(
        errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }],
      );
      setMessage(fallback);
    } finally {
      setFixedAssetDisposalBusy(false);
    }
  }

  async function commitFixedAssetDisposalWorkflow() {
    if (!fixedAssetDisposalModal || !fixedAssetDisposalPreview?.validation?.valid) return;
    setFixedAssetDisposalBusy(true);
    setFixedAssetDisposalErrors([]);
    try {
      await postFixedAssetDisposalWorkflow("commit", { confirm: true });
      setMessage("Asset Disposal workflow committed");
      setFixedAssetDisposalModal(null);
      setFixedAssetDisposalPreview(null);
      setFixedAssetDisposalForm(defaultFixedAssetDisposalForm());
      await Promise.all([loadFixedAssetDisposals(), loadFixedAssets()]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setFixedAssetDisposalErrors(
        errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }],
      );
      setMessage(fallback);
    } finally {
      setFixedAssetDisposalBusy(false);
    }
  }

  async function postPurchaseRequisitionWorkflow(phase, { confirm = false } = {}) {
    if (!purchaseRequisitionModal) return null;
    const response = await fetch(apiUrl(purchaseRequisitionWorkflowPath(purchaseRequisitionModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(purchaseRequisitionRequestBody(purchaseRequisitionForm, purchaseRequisitionModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewPurchaseRequisitionWorkflow() {
    if (!purchaseRequisitionModal) return;
    setPurchaseRequisitionBusy(true);
    setPurchaseRequisitionPreview(null);
    setPurchaseRequisitionErrors([]);
    try {
      const payload = await postPurchaseRequisitionWorkflow("preview");
      setPurchaseRequisitionPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setPurchaseRequisitionErrors(errors);
      setMessage(errors.length ? "Purchase Requisition validation needs attention" : "Purchase Requisition preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setPurchaseRequisitionErrors(
        errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }],
      );
      setMessage(fallback);
    } finally {
      setPurchaseRequisitionBusy(false);
    }
  }

  async function commitPurchaseRequisitionWorkflow() {
    if (!purchaseRequisitionModal || !purchaseRequisitionPreview?.validation?.valid) return;
    setPurchaseRequisitionBusy(true);
    setPurchaseRequisitionErrors([]);
    try {
      await postPurchaseRequisitionWorkflow("commit", { confirm: true });
      setMessage("Purchase Requisition workflow committed");
      setPurchaseRequisitionModal(null);
      setPurchaseRequisitionPreview(null);
      setPurchaseRequisitionForm(defaultPurchaseRequisitionForm());
      await loadPurchaseRequisitions();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setPurchaseRequisitionErrors(
        errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }],
      );
      setMessage(fallback);
    } finally {
      setPurchaseRequisitionBusy(false);
    }
  }

  async function postPurchaseOrderWorkflow(phase, { confirm = false } = {}) {
    if (!purchaseOrderModal) return null;
    const response = await fetch(apiUrl(purchaseOrderWorkflowPath(purchaseOrderModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(purchaseOrderRequestBody(purchaseOrderForm, purchaseOrderModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewPurchaseOrderWorkflow() {
    if (!purchaseOrderModal) return;
    setPurchaseOrderBusy(true);
    setPurchaseOrderPreview(null);
    setPurchaseOrderErrors([]);
    try {
      const payload = await postPurchaseOrderWorkflow("preview");
      setPurchaseOrderPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setPurchaseOrderErrors(errors);
      setMessage(errors.length ? "Purchase Order validation needs attention" : "Purchase Order preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setPurchaseOrderErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setPurchaseOrderBusy(false);
    }
  }

  async function commitPurchaseOrderWorkflow() {
    if (!purchaseOrderModal || !purchaseOrderPreview?.validation?.valid) return;
    setPurchaseOrderBusy(true);
    setPurchaseOrderErrors([]);
    try {
      await postPurchaseOrderWorkflow("commit", { confirm: true });
      setMessage("Purchase Order workflow committed");
      setPurchaseOrderModal(null);
      setPurchaseOrderPreview(null);
      setPurchaseOrderForm(defaultPurchaseOrderForm());
      await Promise.all([loadPurchaseOrders(), loadPurchaseRequisitions()]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setPurchaseOrderErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setPurchaseOrderBusy(false);
    }
  }

  async function postReceiptWorkflow(phase, { confirm = false } = {}) {
    if (!receiptModal) return null;
    const response = await fetch(apiUrl(receiptWorkflowPath(receiptModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(receiptRequestBody(receiptForm, receiptModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewReceiptWorkflow() {
    if (!receiptModal) return;
    setReceiptBusy(true);
    setReceiptPreview(null);
    setReceiptErrors([]);
    try {
      const payload = await postReceiptWorkflow("preview");
      setReceiptPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setReceiptErrors(errors);
      setMessage(errors.length ? "Receiving validation needs attention" : "Receiving preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setReceiptErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setReceiptBusy(false);
    }
  }

  async function commitReceiptWorkflow() {
    if (!receiptModal || !receiptPreview?.validation?.valid) return;
    setReceiptBusy(true);
    setReceiptErrors([]);
    try {
      await postReceiptWorkflow("commit", { confirm: true });
      setMessage(receiptModal.mode === "void" ? "Receipt void committed" : "Receiving workflow committed");
      setReceiptModal(null);
      setReceiptPreview(null);
      setReceiptForm(defaultReceiptForm());
      await Promise.all([loadReceipts(), loadPurchaseOrders()]);
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setReceiptErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setReceiptBusy(false);
    }
  }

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

  useEffect(() => {
    if (active === "General Ledger") {
      Promise.all([loadChartAccounts(), loadFiscalPeriods(), loadJournalEntries()]).catch((loadError) => {
        setMessage(loadError instanceof Error ? loadError.message : "General Ledger data unavailable");
      });
    }
  }, [active, loadChartAccounts, loadFiscalPeriods, loadJournalEntries]);

  useEffect(() => {
    if (active === "Accounts Payable") {
      Promise.all([
        loadVendors(),
        loadApInvoices(),
        loadPaymentRuns(),
        loadEligiblePaymentInvoices(),
        loadPurchaseOrders(),
        loadReceipts(),
        loadChartAccounts(),
        loadFiscalPeriods(),
      ]).catch((loadError) => {
        setMessage(loadError instanceof Error ? loadError.message : "Accounts Payable data unavailable");
      });
    }
  }, [
    active,
    loadApInvoices,
    loadChartAccounts,
    loadEligiblePaymentInvoices,
    loadFiscalPeriods,
    loadPaymentRuns,
    loadPurchaseOrders,
    loadReceipts,
    loadVendors,
  ]);

  useEffect(() => {
    if (active === "Accounts Receivable") {
      Promise.all([
        loadCustomers(),
        loadArInvoices(),
        loadCashReceipts(),
        loadEligibleCashReceiptInvoices(),
        loadChartAccounts(),
        loadFiscalPeriods(),
      ]).catch((loadError) => {
        setMessage(loadError instanceof Error ? loadError.message : "Accounts Receivable data unavailable");
      });
    }
  }, [
    active,
    loadArInvoices,
    loadCashReceipts,
    loadChartAccounts,
    loadCustomers,
    loadEligibleCashReceiptInvoices,
    loadFiscalPeriods,
  ]);

  useEffect(() => {
    if (active === "Cash Management") {
      Promise.all([
        loadBankAccounts(),
        loadCashLedgerEntries(),
        loadBankStatements(),
        loadBankReconciliations(),
        loadChartAccounts(),
        loadFiscalPeriods(),
        fetchCashPositionReport(cashPositionFilters),
        fetchBankReconciliationStatusReport(bankReconciliationStatusFilters),
      ]).catch((loadError) => {
        setMessage(loadError instanceof Error ? loadError.message : "Cash Management data unavailable");
      });
    }
  }, [
    active,
    fetchBankReconciliationStatusReport,
    fetchCashPositionReport,
    loadBankAccounts,
    loadBankReconciliations,
    loadBankStatements,
    loadCashLedgerEntries,
    loadChartAccounts,
    loadFiscalPeriods,
  ]);

  useEffect(() => {
    if (active === "Procurement") {
      Promise.all([loadPurchaseRequisitions(), loadPurchaseOrders(), loadReceipts(), loadVendors(), loadChartAccounts()]).catch((loadError) => {
        setMessage(loadError instanceof Error ? loadError.message : "Procurement data unavailable");
      });
    }
  }, [active, loadChartAccounts, loadPurchaseOrders, loadPurchaseRequisitions, loadReceipts, loadVendors]);

  useEffect(() => {
    if (active === "Inventory") {
      Promise.all([
        loadInventoryItems(),
        loadWarehouses(),
        loadInventoryTransactions(),
        loadStockBalances(),
        loadCycleCounts(),
        loadChartAccounts(),
      ]).catch((loadError) => {
        setMessage(loadError instanceof Error ? loadError.message : "Inventory data unavailable");
      });
    }
  }, [
    active,
    loadChartAccounts,
    loadCycleCounts,
    loadInventoryItems,
    loadInventoryTransactions,
    loadStockBalances,
    loadWarehouses,
  ]);

  useEffect(() => {
    if (active === "Fixed Assets") {
      Promise.all([
        loadFixedAssets(),
        loadDepreciationSchedules(),
        loadFixedAssetTransfers(),
        loadFixedAssetDisposals(),
        loadChartAccounts(),
        loadFiscalPeriods(),
      ]).catch((loadError) => {
        setMessage(loadError instanceof Error ? loadError.message : "Fixed Assets data unavailable");
      });
    }
  }, [
    active,
    loadChartAccounts,
    loadDepreciationSchedules,
    loadFiscalPeriods,
    loadFixedAssetDisposals,
    loadFixedAssets,
    loadFixedAssetTransfers,
  ]);

  useEffect(() => {
    if (active === "Financial Reporting") {
      fetchTrialBalanceReport(trialBalanceFilters);
      fetchGlDetailReport(glDetailFilters);
      fetchJournalRegisterReport(journalRegisterFilters);
      fetchIncomeStatementReport(incomeStatementFilters);
      fetchBalanceSheetReport(balanceSheetFilters);
      fetchCashFlowStatementReport(cashFlowStatementFilters);
      fetchCashPositionReport(cashPositionFilters);
      fetchInventoryValuationReport(inventoryValuationFilters);
      fetchArAgingReport(arAgingFilters);
      fetchCustomerBalanceReport(customerBalanceFilters);
      fetchFinancialCloseDashboard();
    }
  }, [
    active,
    fetchArAgingReport,
    fetchBalanceSheetReport,
    fetchCashFlowStatementReport,
    fetchCashPositionReport,
    fetchCustomerBalanceReport,
    fetchFinancialCloseDashboard,
    fetchGlDetailReport,
    fetchIncomeStatementReport,
    fetchInventoryValuationReport,
    fetchJournalRegisterReport,
    fetchTrialBalanceReport,
  ]);

  useEffect(() => {
    if (active === "ERP Administration") {
      loadAdminConfig();
      loadAnalyticsReadiness();
    }
  }, [active, loadAdminConfig, loadAnalyticsReadiness]);

  useEffect(() => {
    if (active === "Audit Log") {
      loadAuditLog();
    }
  }, [active, loadAuditLog]);

  useEffect(() => {
    if (typeof window === "undefined") return undefined;
    let frame = window.requestAnimationFrame(annotateResponsiveTables);
    const scheduleAnnotation = () => {
      window.cancelAnimationFrame(frame);
      frame = window.requestAnimationFrame(annotateResponsiveTables);
    };
    const observer = new MutationObserver(scheduleAnnotation);
    observer.observe(document.querySelector(".workspace") ?? document.body, { childList: true, subtree: true });
    return () => {
      window.cancelAnimationFrame(frame);
      observer.disconnect();
    };
  }, []);

  const totalRows = useMemo(() => sumCounts(summary.row_counts), [summary]);
  const validationTone = validation.status === "passed" ? "green" : "red";
  const activeDescription = sectionDescription(active);
  const activeMode = isErpSection(active) ? "Transactional ERP" : "ERP Simulator";
  const activeGroup = sectionNavGroup[active] ?? "Workspace";
  const activeRoute = sectionRoutes[active] ?? sectionRoutes["ERP Dashboard"];
  const activeWorkflowMode = workflowModeForSection(active);
  const activeHelper = routeHelperText[active] ?? "Review the current ERP workspace without changing production launch state.";
  const showLaunchBoundary = isErpSection(active);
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

  function resetBankAccountModal() {
    setBankAccountModal(null);
    setBankAccountForm(defaultBankAccountForm());
    setBankAccountPreview(null);
    setBankAccountErrors([]);
  }

  function openBankAccountCreate() {
    setBankAccountModal({ mode: "create", title: "Create Bank Account" });
    setBankAccountForm(defaultBankAccountForm());
    setBankAccountPreview(null);
    setBankAccountErrors([]);
  }

  function openBankAccountEdit(bankAccount) {
    setBankAccountModal({ mode: "edit", title: "Edit Bank Account", bankAccount });
    setBankAccountForm(defaultBankAccountForm(bankAccount));
    setBankAccountPreview(null);
    setBankAccountErrors([]);
  }

  function openBankAccountStatus(bankAccount, targetStatus) {
    setBankAccountModal({
      mode: "status",
      title: `${targetStatus} Bank Account`,
      bankAccount,
      targetStatus,
    });
    setBankAccountForm(defaultBankAccountForm({ ...bankAccount, status: targetStatus }));
    setBankAccountPreview(null);
    setBankAccountErrors([]);
  }

  function updateBankAccountForm(field, value) {
    setBankAccountForm((current) => ({ ...current, [field]: value }));
    setBankAccountPreview(null);
    setBankAccountErrors([]);
  }

  function resetCashLedgerEntryModal() {
    setCashLedgerEntryModal(null);
    setCashLedgerEntryForm(defaultCashLedgerEntryForm());
    setCashLedgerEntryPreview(null);
    setCashLedgerEntryErrors([]);
  }

  function openCashLedgerEntryCreate() {
    const activeBank = bankAccounts.find((account) => account.status === "Active") ?? bankAccounts[0] ?? null;
    setCashLedgerEntryModal({ mode: "create", title: "Create Cash Ledger Entry" });
    setCashLedgerEntryForm(defaultCashLedgerEntryForm({}, activeBank));
    setCashLedgerEntryPreview(null);
    setCashLedgerEntryErrors([]);
  }

  function openCashLedgerEntryAction(entry, action) {
    setCashLedgerEntryModal({
      mode: "action",
      title: action === "void" ? "Void Cash Ledger Entry" : "Post Cash Ledger Entry",
      entry,
      action,
    });
    setCashLedgerEntryForm(defaultCashLedgerEntryForm(entry));
    setCashLedgerEntryPreview(null);
    setCashLedgerEntryErrors([]);
  }

  function updateCashLedgerEntryForm(field, value) {
    setCashLedgerEntryForm((current) => {
      if (field === "bank_account_id") {
        const bankAccount = bankAccounts.find((account) => account.bank_account_id === value);
        return {
          ...current,
          bank_account_id: value,
          bank_account_code: bankAccount?.bank_account_code ?? "",
          currency: bankAccount?.currency ?? current.currency,
          debit_account_code: bankAccount?.gl_account_code ?? current.debit_account_code,
        };
      }
      return { ...current, [field]: value };
    });
    setCashLedgerEntryPreview(null);
    setCashLedgerEntryErrors([]);
  }

  function updateCashPositionFilter(field, value) {
    setCashPositionFilters((current) => ({ ...current, [field]: value }));
  }

  function resetCashPositionFilters() {
    const nextFilters = defaultCashPositionFilters();
    setCashPositionFilters(nextFilters);
    fetchCashPositionReport(nextFilters);
  }

  function resetBankStatementModal() {
    setBankStatementModal(null);
    setBankStatementForm(defaultBankStatementForm());
    setBankStatementPreview(null);
    setBankStatementErrors([]);
  }

  function openBankStatementCreate() {
    const activeBank = bankAccounts.find((account) => account.status === "Active") ?? bankAccounts[0] ?? null;
    setBankStatementModal({ mode: "create", title: "Create Bank Statement" });
    setBankStatementForm(defaultBankStatementForm({}, activeBank));
    setBankStatementPreview(null);
    setBankStatementErrors([]);
  }

  function openBankStatementEdit(statement) {
    setBankStatementModal({ mode: "edit", title: "Edit Bank Statement", statement });
    setBankStatementForm(defaultBankStatementForm(statement));
    setBankStatementPreview(null);
    setBankStatementErrors([]);
  }

  function openBankStatementAction(statement, action) {
    setBankStatementModal({
      mode: "action",
      title: action === "void" ? "Void Bank Statement" : "Submit Bank Statement",
      statement,
      action,
    });
    setBankStatementForm(defaultBankStatementForm(statement));
    setBankStatementPreview(null);
    setBankStatementErrors([]);
  }

  function updateBankStatementForm(field, value) {
    setBankStatementForm((current) => {
      if (field === "bank_account_id") {
        const bankAccount = bankAccounts.find((account) => account.bank_account_id === value);
        return {
          ...current,
          bank_account_id: value,
          bank_account_code: bankAccount?.bank_account_code ?? "",
          currency: bankAccount?.currency ?? current.currency,
          lines: current.lines.map((line) => ({ ...line, currency: bankAccount?.currency ?? line.currency })),
        };
      }
      return { ...current, [field]: value };
    });
    setBankStatementPreview(null);
    setBankStatementErrors([]);
  }

  function updateBankStatementLine(index, field, value) {
    setBankStatementForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => (lineIndex === index ? { ...line, [field]: value } : line)),
    }));
    setBankStatementPreview(null);
    setBankStatementErrors([]);
  }

  function addBankStatementLine() {
    setBankStatementForm((current) => ({
      ...current,
      lines: [...current.lines, defaultBankStatementLine({}, current.lines.length, { currency: current.currency })],
    }));
    setBankStatementPreview(null);
  }

  function removeBankStatementLine(index) {
    setBankStatementForm((current) => ({
      ...current,
      lines: current.lines.filter((_, lineIndex) => lineIndex !== index),
    }));
    setBankStatementPreview(null);
    setBankStatementErrors([]);
  }

  function resetBankReconciliationModal() {
    setBankReconciliationModal(null);
    setBankReconciliationForm(defaultBankReconciliationForm());
    setBankReconciliationPreview(null);
    setBankReconciliationErrors([]);
  }

  function openBankReconciliationCreate() {
    const statement = bankStatements.find((item) => item.status === "Submitted") ?? bankStatements[0] ?? null;
    const bankAccount = bankAccounts.find((account) => account.bank_account_id === statement?.bank_account_id) ?? null;
    setBankReconciliationModal({ mode: "create", title: "Create Bank Reconciliation" });
    setBankReconciliationForm(defaultBankReconciliationForm({}, bankAccount, statement));
    setBankReconciliationPreview(null);
    setBankReconciliationErrors([]);
  }

  function openBankReconciliationEdit(reconciliation) {
    setBankReconciliationModal({ mode: "edit", title: "Edit Bank Reconciliation", reconciliation });
    setBankReconciliationForm(defaultBankReconciliationForm(reconciliation));
    setBankReconciliationPreview(null);
    setBankReconciliationErrors([]);
  }

  function openBankReconciliationMatch(reconciliation) {
    setBankReconciliationModal({ mode: "match", title: "Match Reconciliation Lines", reconciliation });
    setBankReconciliationForm(defaultBankReconciliationForm(reconciliation));
    setBankReconciliationPreview(null);
    setBankReconciliationErrors([]);
  }

  function openBankReconciliationAction(reconciliation, action) {
    const label = action.charAt(0).toUpperCase() + action.slice(1);
    setBankReconciliationModal({
      mode: "action",
      title: `${label} Bank Reconciliation`,
      reconciliation,
      action,
    });
    setBankReconciliationForm(defaultBankReconciliationForm(reconciliation));
    setBankReconciliationPreview(null);
    setBankReconciliationErrors([]);
  }

  function updateBankReconciliationForm(field, value) {
    setBankReconciliationForm((current) => {
      if (field === "bank_statement_id") {
        const statement = bankStatements.find((item) => item.bank_statement_id === value);
        const bankAccount = bankAccounts.find((account) => account.bank_account_id === statement?.bank_account_id);
        return {
          ...current,
          bank_statement_id: value,
          bank_account_id: bankAccount?.bank_account_id ?? current.bank_account_id,
          bank_account_code: bankAccount?.bank_account_code ?? current.bank_account_code,
          reconciliation_date: statement?.statement_end_date ?? current.reconciliation_date,
        };
      }
      return { ...current, [field]: value };
    });
    setBankReconciliationPreview(null);
    setBankReconciliationErrors([]);
  }

  function updateBankReconciliationMatch(index, field, value) {
    setBankReconciliationForm((current) => ({
      ...current,
      matches: current.matches.map((match, matchIndex) => (matchIndex === index ? { ...match, [field]: value } : match)),
    }));
    setBankReconciliationPreview(null);
    setBankReconciliationErrors([]);
  }

  function addBankReconciliationMatch() {
    setBankReconciliationForm((current) => ({
      ...current,
      matches: [
        ...current.matches,
        {
          bank_statement_line_id: "",
          cash_ledger_entry_id: "",
          match_type: "Manual",
          memo: "",
        },
      ],
      use_suggestions: false,
    }));
    setBankReconciliationPreview(null);
  }

  function removeBankReconciliationMatch(index) {
    setBankReconciliationForm((current) => ({
      ...current,
      matches: current.matches.filter((_, matchIndex) => matchIndex !== index),
    }));
    setBankReconciliationPreview(null);
    setBankReconciliationErrors([]);
  }

  function updateBankReconciliationStatusFilter(field, value) {
    setBankReconciliationStatusFilters((current) => ({ ...current, [field]: value }));
  }

  function resetBankReconciliationStatusFilters() {
    const nextFilters = defaultBankReconciliationStatusFilters();
    setBankReconciliationStatusFilters(nextFilters);
    fetchBankReconciliationStatusReport(nextFilters);
  }

  function resetChartAccountModal() {
    setChartAccountModal(null);
    setChartAccountForm(defaultChartAccountForm());
    setChartAccountPreview(null);
    setChartAccountErrors([]);
  }

  function openChartAccountCreate() {
    setChartAccountModal({ mode: "create", title: "Create Account" });
    setChartAccountForm(defaultChartAccountForm());
    setChartAccountPreview(null);
    setChartAccountErrors([]);
  }

  function openChartAccountEdit(account) {
    setChartAccountModal({ mode: "edit", title: "Edit Account", account });
    setChartAccountForm(defaultChartAccountForm(account));
    setChartAccountPreview(null);
    setChartAccountErrors([]);
  }

  function openChartAccountStatus(account, targetStatus) {
    setChartAccountModal({
      mode: "status",
      title: `${targetStatus} Account`,
      account,
      targetStatus,
    });
    setChartAccountForm(
      defaultChartAccountForm({
        ...account,
        status: targetStatus,
        retired_date: targetStatus === "Retired" ? account.retired_date || todayIso() : account.retired_date,
      }),
    );
    setChartAccountPreview(null);
    setChartAccountErrors([]);
  }

  function updateChartAccountForm(field, value) {
    setChartAccountForm((current) => ({ ...current, [field]: value }));
    setChartAccountPreview(null);
    setChartAccountErrors([]);
  }

  function resetFiscalPeriodModal() {
    setFiscalPeriodModal(null);
    setFiscalPeriodForm(defaultFiscalPeriodForm());
    setFiscalPeriodPreview(null);
    setFiscalPeriodErrors([]);
  }

  function openFiscalPeriodCreate() {
    setFiscalPeriodModal({ mode: "create", title: "Create Fiscal Period" });
    setFiscalPeriodForm(defaultFiscalPeriodForm());
    setFiscalPeriodPreview(null);
    setFiscalPeriodErrors([]);
  }

  function openFiscalPeriodEdit(period) {
    setFiscalPeriodModal({ mode: "edit", title: "Edit Fiscal Period", period });
    setFiscalPeriodForm(defaultFiscalPeriodForm(period));
    setFiscalPeriodPreview(null);
    setFiscalPeriodErrors([]);
  }

  function openFiscalPeriodStatus(period, targetStatus, options = {}) {
    setFiscalPeriodModal({
      mode: "status",
      title: options.reopen ? "Reopen Fiscal Period" : `${targetStatus} Fiscal Period`,
      period,
      targetStatus,
      reopen: Boolean(options.reopen),
    });
    setFiscalPeriodForm(defaultFiscalPeriodForm({ ...period, status: targetStatus }));
    setFiscalPeriodPreview(null);
    setFiscalPeriodErrors([]);
  }

  function updateFiscalPeriodForm(field, value) {
    setFiscalPeriodForm((current) => ({ ...current, [field]: value }));
    setFiscalPeriodPreview(null);
    setFiscalPeriodErrors([]);
  }

  function resetJournalEntryModal() {
    setJournalEntryModal(null);
    setJournalEntryForm(defaultJournalEntryForm());
    setJournalEntryPreview(null);
    setJournalEntryErrors([]);
  }

  function openJournalEntryCreate() {
    const openPeriod = fiscalPeriods.find((period) => period.status === "Open");
    setJournalEntryModal({ mode: "create", title: "Create Journal Entry" });
    setJournalEntryForm(
      defaultJournalEntryForm({
        period_id: openPeriod?.period_id ?? "",
        posting_date: openPeriod?.start_date || todayIso(),
        journal_date: openPeriod?.start_date || todayIso(),
      }),
    );
    setJournalEntryPreview(null);
    setJournalEntryErrors([]);
  }

  async function openJournalEntryEdit(journal) {
    setJournalEntryBusy(true);
    setJournalEntryErrors([]);
    try {
      const detail = await getJson(`/api/erp/gl/journal-entries/${journal.journal_id}`);
      setJournalEntryModal({ mode: "edit", title: "Edit Draft Journal", journal: detail });
      setJournalEntryForm(defaultJournalEntryForm(detail));
      setJournalEntryPreview(null);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "Journal detail unavailable";
      setJournalEntryErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setJournalEntryBusy(false);
    }
  }

  function openJournalEntryAction(journal, action, targetStatus) {
    setJournalEntryModal({
      mode: "status",
      title: journalActionTitle(action),
      journal,
      action,
      targetStatus,
    });
    setJournalEntryForm(defaultJournalEntryForm(journal));
    setJournalEntryPreview(null);
    setJournalEntryErrors([]);
  }

  function updateJournalEntryForm(field, value) {
    setJournalEntryForm((current) => ({ ...current, [field]: value }));
    setJournalEntryPreview(null);
    setJournalEntryErrors([]);
  }

  function updateJournalEntryLine(index, field, value) {
    setJournalEntryForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => (lineIndex === index ? { ...line, [field]: value } : line)),
    }));
    setJournalEntryPreview(null);
    setJournalEntryErrors([]);
  }

  function addJournalEntryLine() {
    setJournalEntryForm((current) => ({
      ...current,
      lines: [...current.lines, defaultJournalLine({}, current.lines.length + 1)],
    }));
    setJournalEntryPreview(null);
    setJournalEntryErrors([]);
  }

  function removeJournalEntryLine(index) {
    setJournalEntryForm((current) => ({
      ...current,
      lines: current.lines.filter((_line, lineIndex) => lineIndex !== index),
    }));
    setJournalEntryPreview(null);
    setJournalEntryErrors([]);
  }

  function resetVendorModal() {
    setVendorModal(null);
    setVendorForm(defaultVendorForm());
    setVendorPreview(null);
    setVendorErrors([]);
  }

  function openVendorCreate() {
    setVendorModal({ mode: "create", title: "Create Vendor" });
    setVendorForm(defaultVendorForm());
    setVendorPreview(null);
    setVendorErrors([]);
  }

  function openVendorEdit(vendor) {
    setVendorModal({ mode: "edit", title: "Edit Vendor", vendor });
    setVendorForm(defaultVendorForm(vendor));
    setVendorPreview(null);
    setVendorErrors([]);
  }

  function openVendorStatus(vendor, targetStatus) {
    setVendorModal({
      mode: "status",
      title: `${targetStatus} Vendor`,
      vendor,
      targetStatus,
    });
    setVendorForm(defaultVendorForm({ ...vendor, status: targetStatus }));
    setVendorPreview(null);
    setVendorErrors([]);
  }

  function updateVendorForm(field, value) {
    setVendorForm((current) => ({ ...current, [field]: value }));
    setVendorPreview(null);
    setVendorErrors([]);
  }

  function resetCustomerModal() {
    setCustomerModal(null);
    setCustomerForm(defaultCustomerForm());
    setCustomerPreview(null);
    setCustomerErrors([]);
  }

  function openCustomerCreate() {
    setCustomerModal({ mode: "create", title: "Create Customer" });
    setCustomerForm(defaultCustomerForm());
    setCustomerPreview(null);
    setCustomerErrors([]);
  }

  function openCustomerEdit(customer) {
    setCustomerModal({ mode: "edit", title: "Edit Customer", customer });
    setCustomerForm(defaultCustomerForm(customer));
    setCustomerPreview(null);
    setCustomerErrors([]);
  }

  function openCustomerStatus(customer, targetStatus) {
    setCustomerModal({
      mode: "status",
      title: `${targetStatus} Customer`,
      customer,
      targetStatus,
    });
    setCustomerForm(defaultCustomerForm({ ...customer, status: targetStatus }));
    setCustomerPreview(null);
    setCustomerErrors([]);
  }

  function updateCustomerForm(field, value) {
    setCustomerForm((current) => ({ ...current, [field]: value }));
    setCustomerPreview(null);
    setCustomerErrors([]);
  }

  function resetArInvoiceModal() {
    setArInvoiceModal(null);
    setArInvoiceForm(defaultArInvoiceForm());
    setArInvoicePreview(null);
    setArInvoiceErrors([]);
  }

  function openArInvoiceCreate() {
    const openPeriod = fiscalPeriods.find((period) => period.status === "Open");
    setArInvoiceModal({ mode: "create", title: "Create AR Invoice" });
    setArInvoiceForm(defaultArInvoiceForm({ period_id: openPeriod?.period_id ?? "" }));
    setArInvoicePreview(null);
    setArInvoiceErrors([]);
  }

  async function openArInvoiceEdit(invoice) {
    setArInvoiceBusy(true);
    setArInvoiceErrors([]);
    try {
      const detail = await getJson(`/api/erp/ar/invoices/${invoice.ar_invoice_id}`);
      setArInvoiceModal({ mode: "edit", title: "Edit Draft AR Invoice", invoice: detail });
      setArInvoiceForm(defaultArInvoiceForm(detail));
      setArInvoicePreview(null);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "AR invoice detail unavailable";
      setArInvoiceErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setArInvoiceBusy(false);
    }
  }

  function openArInvoiceAction(invoice, action, targetStatus) {
    const openPeriod = fiscalPeriods.find((period) => period.status === "Open");
    setArInvoiceModal({
      mode: "action",
      title: arInvoiceActionTitle(action),
      invoice,
      action,
      targetStatus,
    });
    setArInvoiceForm(
      defaultArInvoiceForm({
        ...invoice,
        posting_date: invoice.posting_date || openPeriod?.start_date || todayIso(),
        period_id: invoice.period_id || openPeriod?.period_id || "",
      }),
    );
    setArInvoicePreview(null);
    setArInvoiceErrors([]);
  }

  function updateArInvoiceForm(field, value) {
    setArInvoiceForm((current) => ({ ...current, [field]: value }));
    setArInvoicePreview(null);
    setArInvoiceErrors([]);
  }

  function updateArInvoiceLine(index, field, value) {
    setArInvoiceForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => (lineIndex === index ? { ...line, [field]: value } : line)),
    }));
    setArInvoicePreview(null);
    setArInvoiceErrors([]);
  }

  function addArInvoiceLine() {
    setArInvoiceForm((current) => ({
      ...current,
      lines: [...current.lines, defaultArInvoiceLine()],
    }));
    setArInvoicePreview(null);
    setArInvoiceErrors([]);
  }

  function removeArInvoiceLine(index) {
    setArInvoiceForm((current) => ({
      ...current,
      lines: current.lines.filter((_line, lineIndex) => lineIndex !== index),
    }));
    setArInvoicePreview(null);
    setArInvoiceErrors([]);
  }

  function resetCashReceiptModal() {
    setCashReceiptModal(null);
    setCashReceiptForm(defaultCashReceiptForm());
    setCashReceiptPreview(null);
    setCashReceiptErrors([]);
  }

  function openCashReceiptCreate() {
    const openPeriod = fiscalPeriods.find((period) => period.status === "Open");
    setCashReceiptModal({ mode: "create", title: "Create Cash Receipt" });
    setCashReceiptForm(defaultCashReceiptForm({ period_id: openPeriod?.period_id ?? "" }));
    setCashReceiptPreview(null);
    setCashReceiptErrors([]);
    loadEligibleCashReceiptInvoices().catch(() => {});
  }

  async function openCashReceiptEdit(cashReceipt) {
    setCashReceiptBusy(true);
    setCashReceiptErrors([]);
    try {
      const detail = await getJson(`/api/erp/ar/cash-receipts/${cashReceipt.cash_receipt_id}`);
      setCashReceiptModal({ mode: "edit", title: "Edit Draft Cash Receipt", cashReceipt: detail });
      setCashReceiptForm(defaultCashReceiptForm(detail));
      setCashReceiptPreview(null);
      await loadEligibleCashReceiptInvoices(detail.customer_id);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "Cash receipt detail unavailable";
      setCashReceiptErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setCashReceiptBusy(false);
    }
  }

  function openCashReceiptAction(cashReceipt, action, targetStatus) {
    const openPeriod = fiscalPeriods.find((period) => period.status === "Open");
    setCashReceiptModal({
      mode: "action",
      title: cashReceiptActionTitle(action),
      cashReceipt,
      action,
      targetStatus,
    });
    setCashReceiptForm(
      defaultCashReceiptForm({
        ...cashReceipt,
        posting_date: cashReceipt.posting_date || openPeriod?.start_date || todayIso(),
        period_id: cashReceipt.period_id || openPeriod?.period_id || "",
      }),
    );
    setCashReceiptPreview(null);
    setCashReceiptErrors([]);
  }

  function updateCashReceiptForm(field, value) {
    setCashReceiptForm((current) => {
      if (field === "customer_id") {
        const selectedCustomer = customers.find((customer) => customer.customer_id === value);
        return {
          ...current,
          customer_id: value,
          currency: selectedCustomer?.default_currency ?? current.currency,
          selected_invoice_id: "",
          applications: [],
        };
      }
      return { ...current, [field]: value };
    });
    setCashReceiptPreview(null);
    setCashReceiptErrors([]);
  }

  function addCashReceiptApplication() {
    setCashReceiptForm((current) => {
      const invoice = eligibleCashReceiptInvoices.find((item) => item.ar_invoice_id === current.selected_invoice_id);
      if (!invoice || current.applications.some((line) => line.ar_invoice_id === invoice.ar_invoice_id)) {
        return current;
      }
      return {
        ...current,
        customer_id: current.customer_id || invoice.customer_id,
        currency: current.currency || invoice.currency || "USD",
        selected_invoice_id: "",
        applications: [...current.applications, defaultCashReceiptApplication({}, invoice)],
      };
    });
    setCashReceiptPreview(null);
    setCashReceiptErrors([]);
  }

  function updateCashReceiptApplication(index, field, value) {
    setCashReceiptForm((current) => ({
      ...current,
      applications: current.applications.map((line, lineIndex) => {
        if (lineIndex !== index) return line;
        const nextLine = { ...line, [field]: value };
        if (["application_amount", "discount_taken", "writeoff_amount"].includes(field)) {
          return { ...nextLine, invoice_open_amount_after: cashReceiptOpenAfter(nextLine) };
        }
        return nextLine;
      }),
    }));
    setCashReceiptPreview(null);
    setCashReceiptErrors([]);
  }

  function removeCashReceiptApplication(index) {
    setCashReceiptForm((current) => ({
      ...current,
      applications: current.applications.filter((_line, lineIndex) => lineIndex !== index),
    }));
    setCashReceiptPreview(null);
    setCashReceiptErrors([]);
  }

  function resetApInvoiceModal() {
    setApInvoiceModal(null);
    setApInvoiceForm(defaultApInvoiceForm());
    setApInvoicePreview(null);
    setApInvoiceErrors([]);
  }

  function openApInvoiceCreate() {
    const openPeriod = fiscalPeriods.find((period) => period.status === "Open");
    setApInvoiceModal({ mode: "create", title: "Create AP Invoice" });
    setApInvoiceForm(defaultApInvoiceForm({ period_id: openPeriod?.period_id ?? "" }));
    setApInvoicePreview(null);
    setApInvoiceErrors([]);
  }

  async function openApInvoiceEdit(invoice) {
    setApInvoiceBusy(true);
    setApInvoiceErrors([]);
    try {
      const detail = await getJson(`/api/erp/ap/invoices/${invoice.ap_invoice_id}`);
      setApInvoiceModal({ mode: "edit", title: "Edit Draft AP Invoice", invoice: detail });
      setApInvoiceForm(defaultApInvoiceForm(detail));
      setApInvoicePreview(null);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "AP invoice detail unavailable";
      setApInvoiceErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setApInvoiceBusy(false);
    }
  }

  function openApInvoiceAction(invoice, action, targetStatus) {
    const openPeriod = fiscalPeriods.find((period) => period.status === "Open");
    setApInvoiceModal({
      mode: "action",
      title: apInvoiceActionTitle(action),
      invoice,
      action,
      targetStatus,
    });
    setApInvoiceForm(
      defaultApInvoiceForm({
        ...invoice,
        posting_date: invoice.posting_date || openPeriod?.start_date || todayIso(),
        period_id: invoice.period_id || openPeriod?.period_id || "",
      }),
    );
    setApInvoicePreview(null);
    setApInvoiceErrors([]);
  }

  async function selectApInvoicePurchaseOrder(poId) {
    if (!poId) {
      setApInvoiceForm((current) => ({ ...current, po_id: "", lines: [defaultApInvoiceLine()] }));
      setApInvoicePreview(null);
      setApInvoiceErrors([]);
      return;
    }
    setApInvoiceBusy(true);
    setApInvoiceErrors([]);
    try {
      const detail = await getJson(`/api/erp/procurement/purchase-orders/${poId}`);
      setApInvoiceModal((current) => (current ? { ...current, order: detail } : current));
      setApInvoiceForm((current) => ({
        ...defaultApInvoiceForm({ ...current, lines: [] }, detail),
        invoice_number: current.invoice_number,
        vendor_invoice_number: current.vendor_invoice_number,
        invoice_date: current.invoice_date,
        due_date: current.due_date,
        posting_date: current.posting_date,
        period_id: current.period_id,
        tax_amount: current.tax_amount,
        shipping_amount: current.shipping_amount,
        hold_reason: current.hold_reason,
        actor: current.actor,
      }));
      setApInvoicePreview(null);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "Purchase order detail unavailable";
      setApInvoiceErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setApInvoiceBusy(false);
    }
  }

  function updateApInvoiceForm(field, value) {
    if (field === "po_id") {
      selectApInvoicePurchaseOrder(value);
      return;
    }
    if (field === "invoice_type" && value === "Non-PO") {
      setApInvoiceForm((current) => ({
        ...current,
        invoice_type: value,
        po_id: "",
        receipt_id: "",
        lines: [defaultApInvoiceLine()],
      }));
    } else {
      setApInvoiceForm((current) => ({ ...current, [field]: value }));
    }
    setApInvoicePreview(null);
    setApInvoiceErrors([]);
  }

  function updateApInvoiceLine(index, field, value) {
    setApInvoiceForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => (lineIndex === index ? { ...line, [field]: value } : line)),
    }));
    setApInvoicePreview(null);
    setApInvoiceErrors([]);
  }

  function addApInvoiceLine() {
    setApInvoiceForm((current) => ({
      ...current,
      lines: [...current.lines, defaultApInvoiceLine()],
    }));
    setApInvoicePreview(null);
    setApInvoiceErrors([]);
  }

  function removeApInvoiceLine(index) {
    setApInvoiceForm((current) => ({
      ...current,
      lines: current.lines.filter((_line, lineIndex) => lineIndex !== index),
    }));
    setApInvoicePreview(null);
    setApInvoiceErrors([]);
  }

  function resetPaymentRunModal() {
    setPaymentRunModal(null);
    setPaymentRunForm(defaultPaymentRunForm());
    setPaymentRunPreview(null);
    setPaymentRunErrors([]);
  }

  function openPaymentRunCreate() {
    setPaymentRunModal({ mode: "create", title: "Create Payment Run" });
    setPaymentRunForm(defaultPaymentRunForm());
    setPaymentRunPreview(null);
    setPaymentRunErrors([]);
  }

  async function openPaymentRunEdit(paymentRun) {
    setPaymentRunBusy(true);
    setPaymentRunErrors([]);
    try {
      const detail = await getJson(`/api/erp/ap/payment-runs/${paymentRun.payment_run_id}`);
      setPaymentRunModal({ mode: "edit", title: "Edit Draft Payment Run", paymentRun: detail });
      setPaymentRunForm(defaultPaymentRunForm(detail));
      setPaymentRunPreview(null);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "Payment run detail unavailable";
      setPaymentRunErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setPaymentRunBusy(false);
    }
  }

  function openPaymentRunAction(paymentRun, action, targetStatus) {
    setPaymentRunModal({
      mode: "action",
      title: paymentRunActionTitle(action),
      paymentRun,
      action,
      targetStatus,
    });
    setPaymentRunForm(defaultPaymentRunForm(paymentRun));
    setPaymentRunPreview(null);
    setPaymentRunErrors([]);
  }

  function updatePaymentRunForm(field, value) {
    setPaymentRunForm((current) => ({ ...current, [field]: value }));
    setPaymentRunPreview(null);
    setPaymentRunErrors([]);
  }

  function addPaymentRunLine() {
    setPaymentRunForm((current) => {
      const invoice = eligiblePaymentInvoices.find((item) => item.ap_invoice_id === current.selected_invoice_id);
      if (!invoice || current.lines.some((line) => line.ap_invoice_id === invoice.ap_invoice_id)) {
        return current;
      }
      return {
        ...current,
        selected_invoice_id: "",
        lines: [...current.lines, defaultPaymentRunLine({}, invoice)],
      };
    });
    setPaymentRunPreview(null);
    setPaymentRunErrors([]);
  }

  function updatePaymentRunLine(index, field, value) {
    setPaymentRunForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => (lineIndex === index ? { ...line, [field]: value } : line)),
    }));
    setPaymentRunPreview(null);
    setPaymentRunErrors([]);
  }

  function removePaymentRunLine(index) {
    setPaymentRunForm((current) => ({
      ...current,
      lines: current.lines.filter((_line, lineIndex) => lineIndex !== index),
    }));
    setPaymentRunPreview(null);
    setPaymentRunErrors([]);
  }

  function resetInventoryItemModal() {
    setInventoryItemModal(null);
    setInventoryItemForm(defaultInventoryItemForm());
    setInventoryItemPreview(null);
    setInventoryItemErrors([]);
  }

  function openInventoryItemCreate() {
    setInventoryItemModal({ mode: "create", title: "Create Item" });
    setInventoryItemForm(defaultInventoryItemForm());
    setInventoryItemPreview(null);
    setInventoryItemErrors([]);
  }

  function openInventoryItemEdit(item) {
    setInventoryItemModal({ mode: "edit", title: "Edit Item", item });
    setInventoryItemForm(defaultInventoryItemForm(item));
    setInventoryItemPreview(null);
    setInventoryItemErrors([]);
  }

  function openInventoryItemStatus(item, targetStatus) {
    setInventoryItemModal({
      mode: "status",
      title: `${targetStatus} Item`,
      item,
      targetStatus,
    });
    setInventoryItemForm(
      defaultInventoryItemForm({
        ...item,
        status: targetStatus,
        retired_date: targetStatus === "Retired" ? item.retired_date || todayIso() : item.retired_date,
      }),
    );
    setInventoryItemPreview(null);
    setInventoryItemErrors([]);
  }

  function updateInventoryItemForm(field, value) {
    if (field === "item_type") {
      setInventoryItemForm((current) => ({
        ...current,
        item_type: value,
        track_inventory: ["Inventory", "Consumable"].includes(value),
      }));
    } else {
      setInventoryItemForm((current) => ({ ...current, [field]: value }));
    }
    setInventoryItemPreview(null);
    setInventoryItemErrors([]);
  }

  function resetWarehouseModal() {
    setWarehouseModal(null);
    setWarehouseForm(defaultWarehouseForm());
    setWarehousePreview(null);
    setWarehouseErrors([]);
  }

  function openWarehouseCreate() {
    setWarehouseModal({ mode: "create", title: "Create Warehouse" });
    setWarehouseForm(defaultWarehouseForm());
    setWarehousePreview(null);
    setWarehouseErrors([]);
  }

  function openWarehouseEdit(warehouse) {
    setWarehouseModal({ mode: "edit", title: "Edit Warehouse", warehouse });
    setWarehouseForm(defaultWarehouseForm(warehouse));
    setWarehousePreview(null);
    setWarehouseErrors([]);
  }

  function openWarehouseStatus(warehouse, targetStatus) {
    setWarehouseModal({
      mode: "status",
      title: `${targetStatus} Warehouse`,
      warehouse,
      targetStatus,
    });
    setWarehouseForm(defaultWarehouseForm({ ...warehouse, status: targetStatus }));
    setWarehousePreview(null);
    setWarehouseErrors([]);
  }

  function updateWarehouseForm(field, value) {
    setWarehouseForm((current) => ({ ...current, [field]: value }));
    setWarehousePreview(null);
    setWarehouseErrors([]);
  }

  function resetInventoryTransactionModal() {
    setInventoryTransactionModal(null);
    setInventoryTransactionForm(defaultInventoryTransactionForm());
    setInventoryTransactionPreview(null);
    setInventoryTransactionErrors([]);
  }

  function openInventoryTransactionCreate() {
    const firstItem = inventoryItems.find((item) => item.status === "Active" && item.track_inventory);
    const firstWarehouse = warehouses.find((warehouse) => warehouse.status === "Active");
    setInventoryTransactionModal({ mode: "create", title: "Create Inventory Transaction" });
    setInventoryTransactionForm(
      defaultInventoryTransactionForm({
        lines: [
          {
            ...(firstItem ? defaultInventoryTransactionLine({}, firstItem) : defaultInventoryTransactionLine()),
            destination_warehouse_id: firstWarehouse?.warehouse_id ?? "",
            destination_warehouse_code: firstWarehouse?.warehouse_code ?? "",
          },
        ],
      }),
    );
    setInventoryTransactionPreview(null);
    setInventoryTransactionErrors([]);
  }

  async function openInventoryTransactionEdit(transaction) {
    setInventoryTransactionBusy(true);
    setInventoryTransactionErrors([]);
    try {
      const detail = await getJson(`/api/erp/inventory/transactions/${transaction.inventory_transaction_id}`);
      setInventoryTransactionModal({ mode: "edit", title: "Edit Inventory Transaction", transaction });
      setInventoryTransactionForm(defaultInventoryTransactionForm({ ...detail.transaction, lines: detail.lines ?? [] }));
      setInventoryTransactionPreview(null);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Inventory transaction detail unavailable";
      setInventoryTransactionErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setInventoryTransactionBusy(false);
    }
  }

  function openInventoryTransactionAction(transaction, action) {
    const titles = {
      post: "Post Inventory Transaction",
      void: "Void Inventory Transaction",
    };
    setInventoryTransactionModal({
      mode: "action",
      title: titles[action] ?? "Inventory Transaction Action",
      transaction,
      action,
    });
    setInventoryTransactionForm(defaultInventoryTransactionForm(transaction));
    setInventoryTransactionPreview(null);
    setInventoryTransactionErrors([]);
  }

  function updateInventoryTransactionForm(field, value) {
    setInventoryTransactionForm((current) => {
      if (field === "transaction_type" && value === "Adjustment") {
        return {
          ...current,
          transaction_type: value,
          lines: current.lines.map((line) => ({ ...line, movement_direction: line.movement_direction || "Increase" })),
        };
      }
      return { ...current, [field]: value };
    });
    setInventoryTransactionPreview(null);
    setInventoryTransactionErrors([]);
  }

  function addInventoryTransactionLine() {
    const firstItem = inventoryItems.find((item) => item.status === "Active" && item.track_inventory);
    setInventoryTransactionForm((current) => ({
      ...current,
      lines: [...current.lines, firstItem ? defaultInventoryTransactionLine({}, firstItem) : defaultInventoryTransactionLine()],
    }));
    setInventoryTransactionPreview(null);
    setInventoryTransactionErrors([]);
  }

  function updateInventoryTransactionLine(index, field, value) {
    setInventoryTransactionForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => {
        if (lineIndex !== index) return line;
        if (field === "item_id") {
          const item = inventoryItems.find((candidate) => candidate.item_id === value);
          return {
            ...line,
            item_id: value,
            item_number: item?.item_number ?? "",
            unit_cost: item?.standard_cost ?? line.unit_cost,
          };
        }
        if (field === "source_warehouse_id") {
          const warehouse = warehouses.find((candidate) => candidate.warehouse_id === value);
          return { ...line, source_warehouse_id: value, source_warehouse_code: warehouse?.warehouse_code ?? "" };
        }
        if (field === "destination_warehouse_id") {
          const warehouse = warehouses.find((candidate) => candidate.warehouse_id === value);
          return { ...line, destination_warehouse_id: value, destination_warehouse_code: warehouse?.warehouse_code ?? "" };
        }
        return { ...line, [field]: value };
      }),
    }));
    setInventoryTransactionPreview(null);
    setInventoryTransactionErrors([]);
  }

  function removeInventoryTransactionLine(index) {
    setInventoryTransactionForm((current) => ({
      ...current,
      lines: current.lines.filter((_line, lineIndex) => lineIndex !== index),
    }));
    setInventoryTransactionPreview(null);
    setInventoryTransactionErrors([]);
  }

  function resetFixedAssetModal() {
    setFixedAssetModal(null);
    setFixedAssetForm(defaultFixedAssetForm());
    setFixedAssetPreview(null);
    setFixedAssetErrors([]);
  }

  function openFixedAssetCreate() {
    setFixedAssetModal({ mode: "create", title: "Create Asset" });
    setFixedAssetForm(defaultFixedAssetForm());
    setFixedAssetPreview(null);
    setFixedAssetErrors([]);
  }

  function openFixedAssetEdit(asset) {
    setFixedAssetModal({ mode: "edit", title: "Edit Asset", asset });
    setFixedAssetForm(defaultFixedAssetForm(asset));
    setFixedAssetPreview(null);
    setFixedAssetErrors([]);
  }

  function openFixedAssetCapitalize(asset) {
    const openPeriod = fiscalPeriods.find((period) => period.status === "Open");
    setFixedAssetModal({ mode: "capitalize", title: "Capitalize Asset", asset });
    setFixedAssetForm(
      defaultFixedAssetForm({
        ...asset,
        placed_in_service_date: asset.placed_in_service_date || todayIso(),
        posting_date: asset.posting_date || openPeriod?.start_date || todayIso(),
        period_id: asset.period_id || openPeriod?.period_id || "",
      }),
    );
    setFixedAssetPreview(null);
    setFixedAssetErrors([]);
  }

  function openFixedAssetStatus(asset, targetStatus) {
    setFixedAssetModal({
      mode: "status",
      title: `${targetStatus} Asset`,
      asset,
      targetStatus,
    });
    setFixedAssetForm(
      defaultFixedAssetForm({
        ...asset,
        status: targetStatus,
        retired_at: targetStatus === "Retired" ? asset.retired_at || todayIso() : asset.retired_at,
      }),
    );
    setFixedAssetPreview(null);
    setFixedAssetErrors([]);
  }

  function updateFixedAssetForm(field, value) {
    setFixedAssetForm((current) => {
      if (field === "depreciation_method" && value === "None") {
        return { ...current, depreciation_method: value, useful_life_months: "", depreciation_start_date: "" };
      }
      if (field === "depreciation_method" && current.useful_life_months === "") {
        return { ...current, depreciation_method: value, useful_life_months: "60" };
      }
      return { ...current, [field]: value };
    });
    setFixedAssetPreview(null);
    setFixedAssetErrors([]);
  }

  function resetDepreciationScheduleModal() {
    setDepreciationScheduleModal(null);
    setDepreciationScheduleForm(defaultDepreciationScheduleForm());
    setDepreciationSchedulePreview(null);
    setDepreciationScheduleErrors([]);
  }

  function openDepreciationScheduleGenerate(asset = null) {
    const selectedAsset =
      asset ??
      fixedAssets.find(
        (candidate) =>
          candidate.status === "Active" &&
          candidate.capitalization_status === "Capitalized" &&
          candidate.depreciation_method !== "None" &&
          Number(candidate.depreciable_basis || 0) > 0,
      ) ??
      null;
    const scheduleNumber = selectedAsset ? `DEP-${selectedAsset.asset_number}-${todayIso().replaceAll("-", "")}` : "";
    setDepreciationScheduleModal({ mode: "create", title: "Generate Depreciation Schedule" });
    setDepreciationScheduleForm(
      defaultDepreciationScheduleForm(
        { schedule_number: scheduleNumber },
        selectedAsset,
        fiscalPeriods.find((period) => period.status === "Open"),
      ),
    );
    setDepreciationSchedulePreview(null);
    setDepreciationScheduleErrors([]);
  }

  function openDepreciationScheduleEdit(schedule) {
    setDepreciationScheduleModal({ mode: "edit", title: "Edit Depreciation Schedule", schedule });
    setDepreciationScheduleForm(
      defaultDepreciationScheduleForm(
        schedule,
        fixedAssets.find((asset) => asset.asset_id === schedule.asset_id),
        fiscalPeriods.find((period) => period.status === "Open"),
      ),
    );
    setDepreciationSchedulePreview(null);
    setDepreciationScheduleErrors([]);
  }

  function openDepreciationScheduleAction(schedule, actionKey) {
    const labels = {
      submit: "Submit Depreciation Schedule",
      approve: "Approve Depreciation Schedule",
      reject: "Reject Depreciation Schedule",
      post: "Post Depreciation Schedule",
      void: "Void Depreciation Schedule",
    };
    setDepreciationScheduleModal({
      mode: "action",
      title: labels[actionKey] ?? "Depreciation Schedule Action",
      schedule,
      actionKey,
    });
    setDepreciationScheduleForm(
      defaultDepreciationScheduleForm(
        schedule,
        fixedAssets.find((asset) => asset.asset_id === schedule.asset_id),
        fiscalPeriods.find((period) => period.status === "Open"),
      ),
    );
    setDepreciationSchedulePreview(null);
    setDepreciationScheduleErrors([]);
  }

  function updateDepreciationScheduleForm(field, value) {
    setDepreciationScheduleForm((current) => {
      if (field === "asset_id") {
        const asset = fixedAssets.find((candidate) => candidate.asset_id === value);
        return {
          ...current,
          asset_id: value,
          asset_number: asset?.asset_number ?? "",
          asset_name: asset?.asset_name ?? "",
          depreciation_start_date:
            current.depreciation_start_date || asset?.depreciation_start_date || asset?.placed_in_service_date || "",
        };
      }
      return { ...current, [field]: value };
    });
    setDepreciationSchedulePreview(null);
    setDepreciationScheduleErrors([]);
  }

  function resetFixedAssetTransferModal() {
    setFixedAssetTransferModal(null);
    setFixedAssetTransferForm(defaultFixedAssetTransferForm());
    setFixedAssetTransferPreview(null);
    setFixedAssetTransferErrors([]);
  }

  function openFixedAssetTransferCreate(asset = null) {
    const selectedAsset =
      asset ??
      fixedAssets.find(
        (candidate) => candidate.status === "Active" && candidate.capitalization_status === "Capitalized",
      ) ??
      null;
    const transferNumber = selectedAsset ? `FAT-${selectedAsset.asset_number}-${todayIso().replaceAll("-", "")}` : "";
    setFixedAssetTransferModal({ mode: "create", title: "Create Asset Transfer" });
    setFixedAssetTransferForm(defaultFixedAssetTransferForm({ transfer_number: transferNumber }, selectedAsset));
    setFixedAssetTransferPreview(null);
    setFixedAssetTransferErrors([]);
  }

  function openFixedAssetTransferEdit(transfer) {
    setFixedAssetTransferModal({ mode: "edit", title: "Edit Asset Transfer", transfer });
    setFixedAssetTransferForm(
      defaultFixedAssetTransferForm(
        transfer,
        fixedAssets.find((asset) => asset.asset_id === transfer.asset_id),
      ),
    );
    setFixedAssetTransferPreview(null);
    setFixedAssetTransferErrors([]);
  }

  function openFixedAssetTransferAction(transfer, actionKey) {
    const labels = {
      submit: "Submit Asset Transfer",
      approve: "Approve Asset Transfer",
      reject: "Reject Asset Transfer",
      post: "Post Asset Transfer",
      void: "Void Asset Transfer",
    };
    setFixedAssetTransferModal({
      mode: "action",
      title: labels[actionKey] ?? "Asset Transfer Action",
      transfer,
      actionKey,
    });
    setFixedAssetTransferForm(
      defaultFixedAssetTransferForm(
        transfer,
        fixedAssets.find((asset) => asset.asset_id === transfer.asset_id),
      ),
    );
    setFixedAssetTransferPreview(null);
    setFixedAssetTransferErrors([]);
  }

  function updateFixedAssetTransferForm(field, value) {
    setFixedAssetTransferForm((current) => {
      if (field === "asset_id") {
        const asset = fixedAssets.find((candidate) => candidate.asset_id === value);
        return {
          ...current,
          asset_id: value,
          asset_number: asset?.asset_number ?? "",
          asset_name: asset?.asset_name ?? "",
          from_location: asset?.location ?? "",
          to_location: asset?.location ?? "",
          from_department: asset?.department ?? "",
          to_department: asset?.department ?? "",
          from_custodian: asset?.custodian ?? "",
          to_custodian: asset?.custodian ?? "",
        };
      }
      return { ...current, [field]: value };
    });
    setFixedAssetTransferPreview(null);
    setFixedAssetTransferErrors([]);
  }

  function resetFixedAssetDisposalModal() {
    setFixedAssetDisposalModal(null);
    setFixedAssetDisposalForm(defaultFixedAssetDisposalForm());
    setFixedAssetDisposalPreview(null);
    setFixedAssetDisposalErrors([]);
  }

  function openFixedAssetDisposalCreate(asset = null) {
    const selectedAsset =
      asset ??
      fixedAssets.find(
        (candidate) => candidate.status === "Active" && candidate.capitalization_status === "Capitalized",
      ) ??
      null;
    const disposalNumber = selectedAsset ? `FAD-${selectedAsset.asset_number}-${todayIso().replaceAll("-", "")}` : "";
    setFixedAssetDisposalModal({ mode: "create", title: "Create Asset Disposal" });
    setFixedAssetDisposalForm(
      defaultFixedAssetDisposalForm(
        { disposal_number: disposalNumber },
        selectedAsset,
        fiscalPeriods.find((period) => period.status === "Open"),
      ),
    );
    setFixedAssetDisposalPreview(null);
    setFixedAssetDisposalErrors([]);
  }

  function openFixedAssetDisposalEdit(disposal) {
    setFixedAssetDisposalModal({ mode: "edit", title: "Edit Asset Disposal", disposal });
    setFixedAssetDisposalForm(
      defaultFixedAssetDisposalForm(
        disposal,
        fixedAssets.find((asset) => asset.asset_id === disposal.asset_id),
        fiscalPeriods.find((period) => period.status === "Open"),
      ),
    );
    setFixedAssetDisposalPreview(null);
    setFixedAssetDisposalErrors([]);
  }

  function openFixedAssetDisposalAction(disposal, actionKey) {
    const labels = {
      submit: "Submit Asset Disposal",
      approve: "Approve Asset Disposal",
      reject: "Reject Asset Disposal",
      post: "Post Asset Disposal",
      void: "Void Asset Disposal",
    };
    setFixedAssetDisposalModal({
      mode: "action",
      title: labels[actionKey] ?? "Asset Disposal Action",
      disposal,
      actionKey,
    });
    setFixedAssetDisposalForm(
      defaultFixedAssetDisposalForm(
        disposal,
        fixedAssets.find((asset) => asset.asset_id === disposal.asset_id),
        fiscalPeriods.find((period) => period.status === "Open"),
      ),
    );
    setFixedAssetDisposalPreview(null);
    setFixedAssetDisposalErrors([]);
  }

  function updateFixedAssetDisposalForm(field, value) {
    setFixedAssetDisposalForm((current) => {
      if (field === "asset_id") {
        const asset = fixedAssets.find((candidate) => candidate.asset_id === value);
        return defaultFixedAssetDisposalForm(
          {
            ...current,
            asset_id: value,
            asset_number: asset?.asset_number ?? "",
            asset_name: asset?.asset_name ?? "",
          },
          asset,
          fiscalPeriods.find((period) => period.status === "Open"),
        );
      }
      return { ...current, [field]: value };
    });
    setFixedAssetDisposalPreview(null);
    setFixedAssetDisposalErrors([]);
  }

  function resetCycleCountModal() {
    setCycleCountModal(null);
    setCycleCountForm(defaultCycleCountForm());
    setCycleCountPreview(null);
    setCycleCountErrors([]);
  }

  function openCycleCountCreate() {
    const firstWarehouse = warehouses.find((warehouse) => warehouse.status === "Active");
    const firstItem = inventoryItems.find((item) => item.status === "Active" && item.track_inventory);
    setCycleCountModal({ mode: "create", title: "Create Cycle Count" });
    setCycleCountForm(
      defaultCycleCountForm({
        warehouse_id: firstWarehouse?.warehouse_id ?? "",
        warehouse_code: firstWarehouse?.warehouse_code ?? "",
        lines: firstItem ? [defaultCycleCountLine({}, firstItem, firstWarehouse, stockBalances)] : [],
      }),
    );
    setCycleCountPreview(null);
    setCycleCountErrors([]);
  }

  async function openCycleCountEdit(cycleCount) {
    setCycleCountBusy(true);
    setCycleCountErrors([]);
    try {
      const detail = await getJson(`/api/erp/inventory/cycle-counts/${cycleCount.cycle_count_id}`);
      setCycleCountModal({ mode: "edit", title: "Edit Cycle Count", cycleCount });
      setCycleCountForm(defaultCycleCountForm({ ...detail.cycle_count, lines: detail.lines ?? [] }));
      setCycleCountPreview(null);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Cycle count detail unavailable";
      setCycleCountErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setCycleCountBusy(false);
    }
  }

  async function openCycleCountResults(cycleCount) {
    setCycleCountBusy(true);
    setCycleCountErrors([]);
    try {
      const detail = await getJson(`/api/erp/inventory/cycle-counts/${cycleCount.cycle_count_id}`);
      setCycleCountModal({ mode: "results", title: "Enter Count Results", cycleCount });
      setCycleCountForm(defaultCycleCountForm({ ...detail.cycle_count, lines: detail.lines ?? [] }));
      setCycleCountPreview(null);
    } catch (loadError) {
      const nextMessage = loadError instanceof Error ? loadError.message : "Cycle count detail unavailable";
      setCycleCountErrors([{ field: "workflow", message: nextMessage, code: "load_failed" }]);
      setMessage(nextMessage);
    } finally {
      setCycleCountBusy(false);
    }
  }

  function openCycleCountAction(cycleCount, action) {
    const titles = {
      start: "Start Cycle Count",
      submit: "Submit Cycle Count",
      approve: "Approve Cycle Count",
      reject: "Reject Cycle Count",
      "post-adjustments": "Post Count Adjustments",
      cancel: "Cancel Cycle Count",
    };
    setCycleCountModal({
      mode: "action",
      title: titles[action] ?? "Cycle Count Action",
      cycleCount,
      action,
    });
    setCycleCountForm(defaultCycleCountForm(cycleCount));
    setCycleCountPreview(null);
    setCycleCountErrors([]);
  }

  function updateCycleCountForm(field, value) {
    setCycleCountForm((current) => {
      if (field === "warehouse_id") {
        const warehouse = warehouses.find((candidate) => candidate.warehouse_id === value);
        return {
          ...current,
          warehouse_id: value,
          warehouse_code: warehouse?.warehouse_code ?? "",
          lines: current.lines.map((line) =>
            defaultCycleCountLine(
              {
                ...line,
                warehouse_id: value,
                warehouse_code: warehouse?.warehouse_code ?? "",
                system_quantity: undefined,
                variance_quantity: undefined,
                variance_value: undefined,
              },
              inventoryItems.find((item) => item.item_id === line.item_id),
              warehouse,
              stockBalances,
            ),
          ),
        };
      }
      return { ...current, [field]: value };
    });
    setCycleCountPreview(null);
    setCycleCountErrors([]);
  }

  function addCycleCountLine() {
    const selectedIds = new Set(cycleCountForm.lines.map((line) => line.item_id));
    const firstItem = inventoryItems.find(
      (item) => item.status === "Active" && item.track_inventory && !selectedIds.has(item.item_id),
    );
    const warehouse = warehouses.find((candidate) => candidate.warehouse_id === cycleCountForm.warehouse_id);
    setCycleCountForm((current) => ({
      ...current,
      lines: firstItem
        ? [...current.lines, defaultCycleCountLine({}, firstItem, warehouse, stockBalances)]
        : [...current.lines, defaultCycleCountLine({}, null, warehouse, stockBalances)],
    }));
    setCycleCountPreview(null);
    setCycleCountErrors([]);
  }

  function updateCycleCountLine(index, field, value) {
    setCycleCountForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => {
        if (lineIndex !== index) return line;
        if (field === "item_id") {
          const item = inventoryItems.find((candidate) => candidate.item_id === value);
          const warehouse = warehouses.find((candidate) => candidate.warehouse_id === current.warehouse_id);
          return defaultCycleCountLine(
            {
              ...line,
              item_id: value,
              item_number: item?.item_number ?? "",
              item_name: item?.item_name ?? "",
              unit_cost: item?.standard_cost ?? line.unit_cost,
              system_quantity: undefined,
              variance_quantity: undefined,
              variance_value: undefined,
            },
            item,
            warehouse,
            stockBalances,
          );
        }
        return { ...line, [field]: value };
      }),
    }));
    setCycleCountPreview(null);
    setCycleCountErrors([]);
  }

  function removeCycleCountLine(index) {
    setCycleCountForm((current) => ({
      ...current,
      lines: current.lines.filter((_line, lineIndex) => lineIndex !== index),
    }));
    setCycleCountPreview(null);
    setCycleCountErrors([]);
  }

  function resetPurchaseRequisitionModal() {
    setPurchaseRequisitionModal(null);
    setPurchaseRequisitionForm(defaultPurchaseRequisitionForm());
    setPurchaseRequisitionPreview(null);
    setPurchaseRequisitionErrors([]);
  }

  function openPurchaseRequisitionCreate() {
    setPurchaseRequisitionModal({ mode: "create", title: "Create Requisition" });
    setPurchaseRequisitionForm(defaultPurchaseRequisitionForm());
    setPurchaseRequisitionPreview(null);
    setPurchaseRequisitionErrors([]);
  }

  async function openPurchaseRequisitionEdit(requisition) {
    setPurchaseRequisitionBusy(true);
    setPurchaseRequisitionErrors([]);
    try {
      const detail = await getJson(`/api/erp/procurement/requisitions/${requisition.requisition_id}`);
      setPurchaseRequisitionModal({ mode: "edit", title: "Edit Draft Requisition", requisition: detail });
      setPurchaseRequisitionForm(defaultPurchaseRequisitionForm(detail));
      setPurchaseRequisitionPreview(null);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "Requisition detail unavailable";
      setPurchaseRequisitionErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setPurchaseRequisitionBusy(false);
    }
  }

  function openPurchaseRequisitionAction(requisition, action, targetStatus) {
    setPurchaseRequisitionModal({
      mode: "status",
      title: requisitionActionTitle(action),
      requisition,
      action,
      targetStatus,
    });
    setPurchaseRequisitionForm(defaultPurchaseRequisitionForm(requisition));
    setPurchaseRequisitionPreview(null);
    setPurchaseRequisitionErrors([]);
  }

  function updatePurchaseRequisitionForm(field, value) {
    setPurchaseRequisitionForm((current) => ({ ...current, [field]: value }));
    setPurchaseRequisitionPreview(null);
    setPurchaseRequisitionErrors([]);
  }

  function updatePurchaseRequisitionLine(index, field, value) {
    setPurchaseRequisitionForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => (lineIndex === index ? { ...line, [field]: value } : line)),
    }));
    setPurchaseRequisitionPreview(null);
    setPurchaseRequisitionErrors([]);
  }

  function addPurchaseRequisitionLine() {
    setPurchaseRequisitionForm((current) => ({
      ...current,
      lines: [...current.lines, defaultRequisitionLine()],
    }));
    setPurchaseRequisitionPreview(null);
    setPurchaseRequisitionErrors([]);
  }

  function removePurchaseRequisitionLine(index) {
    setPurchaseRequisitionForm((current) => ({
      ...current,
      lines: current.lines.filter((_line, lineIndex) => lineIndex !== index),
    }));
    setPurchaseRequisitionPreview(null);
    setPurchaseRequisitionErrors([]);
  }

  function resetPurchaseOrderModal() {
    setPurchaseOrderModal(null);
    setPurchaseOrderForm(defaultPurchaseOrderForm());
    setPurchaseOrderPreview(null);
    setPurchaseOrderErrors([]);
  }

  function openPurchaseOrderCreate() {
    setPurchaseOrderModal({ mode: "create", title: "Create Purchase Order" });
    setPurchaseOrderForm(defaultPurchaseOrderForm());
    setPurchaseOrderPreview(null);
    setPurchaseOrderErrors([]);
  }

  async function openPurchaseOrderFromRequisition(requisition = null) {
    const sourceRequisition = requisition ?? purchaseRequisitions.find((item) => item.status === "Approved");
    if (!sourceRequisition) return;
    setPurchaseOrderBusy(true);
    setPurchaseOrderErrors([]);
    try {
      const detail = await getJson(`/api/erp/procurement/requisitions/${sourceRequisition.requisition_id}`);
      setPurchaseOrderModal({
        mode: "fromRequisition",
        title: "Create PO From Requisition",
        requisition: detail,
      });
      setPurchaseOrderForm(
        defaultPurchaseOrderForm(
          {
            po_number: `PO-${detail.requisition_number}`,
            notes: `Converted from ${detail.requisition_number}`,
          },
          detail,
        ),
      );
      setPurchaseOrderPreview(null);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "Requisition detail unavailable";
      setPurchaseOrderErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setPurchaseOrderBusy(false);
    }
  }

  async function openPurchaseOrderEdit(order) {
    setPurchaseOrderBusy(true);
    setPurchaseOrderErrors([]);
    try {
      const detail = await getJson(`/api/erp/procurement/purchase-orders/${order.po_id}`);
      setPurchaseOrderModal({ mode: "edit", title: "Edit Draft Purchase Order", order: detail });
      setPurchaseOrderForm(defaultPurchaseOrderForm(detail));
      setPurchaseOrderPreview(null);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "Purchase Order detail unavailable";
      setPurchaseOrderErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setPurchaseOrderBusy(false);
    }
  }

  function openPurchaseOrderAction(order, action, targetStatus) {
    setPurchaseOrderModal({
      mode: "status",
      title: purchaseOrderActionTitle(action),
      order,
      action,
      targetStatus,
    });
    setPurchaseOrderForm(defaultPurchaseOrderForm(order));
    setPurchaseOrderPreview(null);
    setPurchaseOrderErrors([]);
  }

  function updatePurchaseOrderForm(field, value) {
    setPurchaseOrderForm((current) => ({ ...current, [field]: value }));
    setPurchaseOrderPreview(null);
    setPurchaseOrderErrors([]);
  }

  function updatePurchaseOrderLine(index, field, value) {
    setPurchaseOrderForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => (lineIndex === index ? { ...line, [field]: value } : line)),
    }));
    setPurchaseOrderPreview(null);
    setPurchaseOrderErrors([]);
  }

  function addPurchaseOrderLine() {
    setPurchaseOrderForm((current) => ({
      ...current,
      lines: [...current.lines, defaultPurchaseOrderLine()],
    }));
    setPurchaseOrderPreview(null);
    setPurchaseOrderErrors([]);
  }

  function removePurchaseOrderLine(index) {
    setPurchaseOrderForm((current) => ({
      ...current,
      lines: current.lines.filter((_line, lineIndex) => lineIndex !== index),
    }));
    setPurchaseOrderPreview(null);
    setPurchaseOrderErrors([]);
  }

  function resetReceiptModal() {
    setReceiptModal(null);
    setReceiptForm(defaultReceiptForm());
    setReceiptPreview(null);
    setReceiptErrors([]);
  }

  async function openReceiptCreate(order = null) {
    const sourceOrder = order ?? purchaseOrders.find((item) => item.receiving_eligible);
    if (!sourceOrder) return;
    setReceiptBusy(true);
    setReceiptErrors([]);
    try {
      const detail = await getJson(`/api/erp/procurement/purchase-orders/${sourceOrder.po_id}`);
      setReceiptModal({ mode: "create", title: "Create Receipt", order: detail });
      setReceiptForm(
        defaultReceiptForm(
          {
            receipt_number: `RCV-${detail.po_number}`,
            receiver: detail.buyer,
            notes: `Receipt against ${detail.po_number}`,
          },
          detail,
        ),
      );
      setReceiptPreview(null);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "Purchase order detail unavailable";
      setReceiptErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setReceiptBusy(false);
    }
  }

  async function selectReceiptPurchaseOrder(poId) {
    if (!poId) {
      setReceiptForm((current) => ({ ...current, po_id: "", lines: [defaultReceiptLine()] }));
      setReceiptPreview(null);
      setReceiptErrors([]);
      return;
    }
    setReceiptBusy(true);
    setReceiptErrors([]);
    try {
      const detail = await getJson(`/api/erp/procurement/purchase-orders/${poId}`);
      setReceiptModal((current) => (current ? { ...current, order: detail } : current));
      setReceiptForm((current) =>
        defaultReceiptForm(
          {
            ...current,
            po_id: detail.po_id,
            receipt_number: current.receipt_number || `RCV-${detail.po_number}`,
            receiver: current.receiver || detail.buyer,
          },
          detail,
        ),
      );
      setReceiptPreview(null);
    } catch (detailError) {
      const nextMessage = detailError instanceof Error ? detailError.message : "Purchase order detail unavailable";
      setReceiptErrors([{ field: "workflow", message: nextMessage, code: "detail_failed" }]);
      setMessage(nextMessage);
    } finally {
      setReceiptBusy(false);
    }
  }

  function openReceiptVoid(receipt) {
    setReceiptModal({ mode: "void", title: "Void Receipt", receipt });
    setReceiptForm(defaultReceiptForm(receipt));
    setReceiptPreview(null);
    setReceiptErrors([]);
  }

  function updateReceiptForm(field, value) {
    if (field === "po_id") {
      selectReceiptPurchaseOrder(value);
      return;
    }
    setReceiptForm((current) => ({ ...current, [field]: value }));
    setReceiptPreview(null);
    setReceiptErrors([]);
  }

  function updateReceiptLine(index, field, value) {
    setReceiptForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => {
        if (lineIndex !== index) return line;
        if (field === "quantity_received") {
          return { ...line, quantity_received: value, quantity_accepted: value, quantity_rejected: "0" };
        }
        return { ...line, [field]: value };
      }),
    }));
    setReceiptPreview(null);
    setReceiptErrors([]);
  }

  function removeReceiptLine(index) {
    setReceiptForm((current) => ({
      ...current,
      lines: current.lines.filter((_line, lineIndex) => lineIndex !== index),
    }));
    setReceiptPreview(null);
    setReceiptErrors([]);
  }

  function resetAdminConfigModal() {
    setAdminConfigModal(null);
    setAdminConfigForm(defaultAdminConfigForm("approval-rules"));
    setAdminConfigPreview(null);
    setAdminConfigErrors([]);
  }

  function openAdminConfigCreate(areaKey) {
    const area = adminConfigArea(areaKey);
    setAdminConfigModal({ mode: "create", areaKey, title: `Create ${area.title}` });
    setAdminConfigForm(defaultAdminConfigForm(areaKey));
    setAdminConfigPreview(null);
    setAdminConfigErrors([]);
  }

  function openAdminConfigEdit(areaKey, record) {
    const area = adminConfigArea(areaKey);
    setAdminConfigModal({ mode: "edit", areaKey, title: `Edit ${area.title}`, record });
    setAdminConfigForm(defaultAdminConfigForm(areaKey, record));
    setAdminConfigPreview(null);
    setAdminConfigErrors([]);
  }

  function openAdminConfigStatus(areaKey, record, targetStatus) {
    const area = adminConfigArea(areaKey);
    setAdminConfigModal({
      mode: "status",
      areaKey,
      title: `${targetStatus} ${area.title}`,
      record,
      targetStatus,
    });
    setAdminConfigForm(
      defaultAdminConfigForm(areaKey, {
        ...record,
        status: targetStatus,
        retired_date: targetStatus === "Retired" ? record.retired_date || todayIso() : record.retired_date,
      }),
    );
    setAdminConfigPreview(null);
    setAdminConfigErrors([]);
  }

  function updateAdminConfigForm(field, value) {
    setAdminConfigForm((current) => ({ ...current, [field]: value }));
    setAdminConfigPreview(null);
    setAdminConfigErrors([]);
  }

  function updateAuditLogFilter(field, value) {
    setAuditLogFilters((current) => ({ ...current, [field]: value }));
  }

  function resetAuditLogFilters() {
    const nextFilters = defaultAuditLogFilters();
    setAuditLogFilters(nextFilters);
    loadAuditLog(nextFilters);
  }

  function updateAnalyticsFilter(field, value) {
    setAnalyticsFilters((current) => ({ ...current, [field]: value }));
  }

  function resetAnalyticsFilters() {
    const nextFilters = defaultAnalyticsEventFilters();
    setAnalyticsFilters(nextFilters);
    loadAnalyticsReadiness(nextFilters);
  }

  function updateAnalyticsLineageForm(field, value) {
    setAnalyticsLineageForm((current) => ({ ...current, [field]: value }));
  }

  async function lookupAnalyticsLineage() {
    if (!analyticsLineageForm.record_type || !analyticsLineageForm.record_id) {
      setAnalyticsLineage({
        status: "not_found",
        lineage_warnings: ["Record type and record id are required."],
      });
      return;
    }
    setAnalyticsLoading(true);
    setAnalyticsError("");
    try {
      const params = new URLSearchParams();
      params.set("record_type", analyticsLineageForm.record_type);
      params.set("record_id", analyticsLineageForm.record_id);
      const payload = await getJson(`/api/erp/analytics/record-lineage?${params.toString()}`);
      setAnalyticsLineage(payload);
      setMessage(`Lineage loaded for ${analyticsLineageForm.record_type} ${analyticsLineageForm.record_id}`);
    } catch (lineageError) {
      const nextMessage = lineageError instanceof Error ? lineageError.message : "Lineage unavailable";
      setAnalyticsLineage(null);
      setAnalyticsError(nextMessage);
      setMessage(nextMessage);
    } finally {
      setAnalyticsLoading(false);
    }
  }

  function adminConfigWorkflowPath(modal, phase) {
    const area = adminConfigArea(modal?.areaKey);
    const basePath = `/api/erp/admin/${area.endpoint}`;
    if (modal?.mode === "edit") {
      return `${basePath}/${modal.record[area.idField]}/${phase}`;
    }
    if (modal?.mode === "status") {
      return `${basePath}/${modal.record[area.idField]}/status/${phase}`;
    }
    return `${basePath}/${phase}`;
  }

  async function postAdminConfigWorkflow(phase, { confirm = false } = {}) {
    if (!adminConfigModal) return null;
    const response = await fetch(apiUrl(adminConfigWorkflowPath(adminConfigModal, phase)), {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...erpAuthHeaders(),
        ...(confirm ? { "X-Confirm-Generation": "true" } : {}),
      },
      body: JSON.stringify(adminConfigRequestBody(adminConfigForm, adminConfigModal)),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errors = validationErrorsFromPayload(payload);
      const message = errors[0]?.message || `HTTP ${response.status}`;
      const apiError = new Error(message);
      apiError.payload = payload;
      throw apiError;
    }
    return payload;
  }

  async function previewAdminConfigWorkflow() {
    if (!adminConfigModal) return;
    setAdminConfigBusy(true);
    setAdminConfigPreview(null);
    setAdminConfigErrors([]);
    try {
      const payload = await postAdminConfigWorkflow("preview");
      setAdminConfigPreview(payload);
      const errors = validationErrorsFromPayload(payload);
      setAdminConfigErrors(errors);
      setMessage(errors.length ? "ERP Administration validation needs attention" : "ERP Administration preview ready");
    } catch (previewError) {
      const errors = validationErrorsFromPayload(previewError.payload);
      const fallback = previewError instanceof Error ? previewError.message : "Preview unavailable";
      setAdminConfigErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "preview_failed" }]);
      setMessage(fallback);
    } finally {
      setAdminConfigBusy(false);
    }
  }

  async function commitAdminConfigWorkflow() {
    if (!adminConfigModal || !adminConfigPreview?.validation?.valid) return;
    setAdminConfigBusy(true);
    setAdminConfigErrors([]);
    try {
      await postAdminConfigWorkflow("commit", { confirm: true });
      setMessage("ERP Administration configuration committed");
      resetAdminConfigModal();
      await loadAdminConfig();
    } catch (commitError) {
      const errors = validationErrorsFromPayload(commitError.payload);
      const fallback = commitError instanceof Error ? commitError.message : "Commit unavailable";
      setAdminConfigErrors(errors.length ? errors : [{ field: "workflow", message: fallback, code: "commit_failed" }]);
      setMessage(fallback);
    } finally {
      setAdminConfigBusy(false);
    }
  }

  function updateTrialBalanceFilter(field, value) {
    setTrialBalanceFilters((current) => ({ ...current, [field]: value }));
  }

  function resetTrialBalanceFilters() {
    const nextFilters = defaultTrialBalanceFilters();
    setTrialBalanceFilters(nextFilters);
    fetchTrialBalanceReport(nextFilters);
  }

  function updateGlDetailFilter(field, value) {
    setGlDetailFilters((current) => ({ ...current, [field]: value }));
  }

  function resetGlDetailFilters() {
    const nextFilters = defaultGlDetailFilters();
    setGlDetailFilters(nextFilters);
    fetchGlDetailReport(nextFilters);
  }

  function updateJournalRegisterFilter(field, value) {
    setJournalRegisterFilters((current) => ({ ...current, [field]: value }));
  }

  function resetJournalRegisterFilters() {
    const nextFilters = defaultJournalRegisterFilters();
    setJournalRegisterFilters(nextFilters);
    fetchJournalRegisterReport(nextFilters);
  }

  function updateIncomeStatementFilter(field, value) {
    setIncomeStatementFilters((current) => ({ ...current, [field]: value }));
  }

  function resetIncomeStatementFilters() {
    const nextFilters = defaultIncomeStatementFilters();
    setIncomeStatementFilters(nextFilters);
    fetchIncomeStatementReport(nextFilters);
  }

  function updateBalanceSheetFilter(field, value) {
    setBalanceSheetFilters((current) => ({ ...current, [field]: value }));
  }

  function resetBalanceSheetFilters() {
    const nextFilters = defaultBalanceSheetFilters();
    setBalanceSheetFilters(nextFilters);
    fetchBalanceSheetReport(nextFilters);
  }

  function updateCashFlowStatementFilter(field, value) {
    setCashFlowStatementFilters((current) => ({ ...current, [field]: value }));
  }

  function resetCashFlowStatementFilters() {
    const nextFilters = defaultCashFlowStatementFilters();
    setCashFlowStatementFilters(nextFilters);
    fetchCashFlowStatementReport(nextFilters);
  }

  function updateInventoryValuationFilter(field, value) {
    setInventoryValuationFilters((current) => ({ ...current, [field]: value }));
  }

  function resetInventoryValuationFilters() {
    const nextFilters = defaultInventoryValuationFilters();
    setInventoryValuationFilters(nextFilters);
    fetchInventoryValuationReport(nextFilters);
  }

  function updateArAgingFilter(field, value) {
    setArAgingFilters((current) => ({ ...current, [field]: value }));
  }

  function resetArAgingFilters() {
    const nextFilters = defaultArAgingFilters();
    setArAgingFilters(nextFilters);
    fetchArAgingReport(nextFilters);
  }

  function updateCustomerBalanceFilter(field, value) {
    setCustomerBalanceFilters((current) => ({ ...current, [field]: value }));
  }

  function resetCustomerBalanceFilters() {
    const nextFilters = defaultCustomerBalanceFilters();
    setCustomerBalanceFilters(nextFilters);
    fetchCustomerBalanceReport(nextFilters);
  }

  function updateApAgingFilter(field, value) {
    setApAgingFilters((current) => ({ ...current, [field]: value }));
  }

  function resetApAgingFilters() {
    const nextFilters = defaultApAgingFilters();
    setApAgingFilters(nextFilters);
    fetchApAgingReport(nextFilters);
  }

  function updateVendorBalanceFilter(field, value) {
    setVendorBalanceFilters((current) => ({ ...current, [field]: value }));
  }

  function resetVendorBalanceFilters() {
    const nextFilters = defaultVendorBalanceFilters();
    setVendorBalanceFilters(nextFilters);
    fetchVendorBalanceReport(nextFilters);
  }

  function updateFixedAssetRegisterFilter(field, value) {
    setFixedAssetRegisterFilters((current) => ({ ...current, [field]: value }));
  }

  function resetFixedAssetRegisterFilters() {
    const nextFilters = defaultFixedAssetRegisterFilters();
    setFixedAssetRegisterFilters(nextFilters);
    fetchFixedAssetRegisterReport(nextFilters);
  }

  function updateFixedAssetForecastFilter(field, value) {
    setFixedAssetForecastFilters((current) => ({ ...current, [field]: value }));
  }

  function resetFixedAssetForecastFilters() {
    const nextFilters = defaultFixedAssetForecastFilters();
    setFixedAssetForecastFilters(nextFilters);
    fetchFixedAssetForecastReport(nextFilters);
  }

  function updateFixedAssetDisposalFilter(field, value) {
    setFixedAssetDisposalFilters((current) => ({ ...current, [field]: value }));
  }

  function resetFixedAssetDisposalFilters() {
    const nextFilters = defaultFixedAssetDisposalFilters();
    setFixedAssetDisposalFilters(nextFilters);
    fetchFixedAssetDisposalReport(nextFilters);
  }

  function updateFinancialCloseForm(field, value) {
    setFinancialCloseForm((current) => {
      if (field === "period_id") {
        const selectedPeriod = financialCloseDashboard.periods?.find((period) => period.period_id === value);
        return {
          ...current,
          period_id: value,
          fiscal_year: selectedPeriod?.fiscal_year ?? current.fiscal_year,
        };
      }
      if (field === "fiscal_year") {
        const selectedPeriod = financialCloseDashboard.periods?.find((period) => period.period_id === current.period_id);
        return {
          ...current,
          fiscal_year: value,
          period_id: selectedPeriod?.fiscal_year === value ? current.period_id : "",
        };
      }
      return { ...current, [field]: value };
    });
    setFinancialClosePreview(null);
    setFinancialCloseErrors([]);
  }

  return (
    <main className="app-shell">
      <aside className="sidebar" aria-label="ERP platform sections">
        <div className="brand">
          <Database size={22} />
          <div>
              <strong>ERP Platform</strong>
              <span>Transactions</span>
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
            <div className="route-meta-row" aria-label="Route context">
              <span>{activeGroup}</span>
              <span>{activeRoute}</span>
              <span>{activeWorkflowMode}</span>
            </div>
            <p>{activeDescription}</p>
            <p className="route-helper-row">{activeHelper}</p>
            {showLaunchBoundary && (
              <p className="launch-boundary-note">
                Production launch remains disabled until ERP hosting, DNS, TLS, health checks, persistence/environment approval, and Product/Security/Ops signoff are complete.
              </p>
            )}
          </div>
          <div className="topbar-tools">
            <div className="erp-role-switcher" aria-label="ERP local role context">
              <label>
                <span>User</span>
                <input onChange={(event) => updateErpUser(event.target.value)} value={erpUser} />
              </label>
              <label>
                <span>Role</span>
                <select onChange={(event) => updateErpRole(event.target.value)} value={erpRole}>
                  {erpRoles.map((role) => (
                    <option key={role} value={role}>
                      {role}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <div className="toolbar-status" aria-label="Build and environment">
              <span>{summary.environment ?? "local"}</span>
              <strong>v{summary.version ?? "0.1.0"}</strong>
            </div>
            <div className="public-dashboard-note">
              {active === "General Ledger"
                ? "GL: accounts, periods, journals, and subledger posting are active."
                : active === "Subledger Posting"
                ? "Subledger Posting: source documents become linked Posted GL journals."
                : active === "Cash Management"
                ? "Cash: accounts, ledger, position, and reconciliation are active."
                : active === "Budget Management"
                ? "Budget: versions, lines, approvals, and Budget vs Actual are active."
                : active === "Accounts Payable"
                ? "AP: vendors, invoices, matching, payment runs, and AP reports are active."
                : active === "Procurement"
                ? "Procurement: requisitions, purchase orders, and receiving use preview and commit."
                : active === "Inventory"
                ? "Inventory: items, warehouses, transactions, stock, and counts are active."
                : active === "Fixed Assets"
                ? "Fixed Assets: assets, depreciation, transfers, disposals, and reports are active."
                : active === "Financial Reporting"
                ? "Reporting: posted ERP records feed GL, statement, AP, AR, inventory, cash, and asset reports."
                : active === "ERP Administration"
                ? "Administration: configuration, RBAC, audit, and analytics readiness are active."
                : isErpSection(active)
                ? "ERP shell: later sprints add more modal workflows."
                : "Simulator: source KPIs and operational views."}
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

        <Suspense fallback={<RouteLoadingFallback active={active} />}>
          {active === "ERP Dashboard" && <ErpDashboardPage onNavigate={navigateToSection} />}

          {active === "Subledger Posting" && <SubledgerPostingWorkbenchPage onNavigate={navigateToSection} />}

          {active === "General Ledger" && (
          <GeneralLedgerPage
            accounts={chartAccounts}
            busy={chartAccountBusy}
            errors={chartAccountErrors}
            form={chartAccountForm}
            loading={chartAccountsLoading}
            modal={chartAccountModal}
            onCloseModal={resetChartAccountModal}
            onCommit={commitChartAccountWorkflow}
            onCreate={openChartAccountCreate}
            onEdit={openChartAccountEdit}
            onFormChange={updateChartAccountForm}
            onPreview={previewChartAccountWorkflow}
            onRefresh={loadChartAccounts}
            onStatusChange={openChartAccountStatus}
            preview={chartAccountPreview}
            fiscalPeriods={fiscalPeriods}
            fiscalPeriodBusy={fiscalPeriodBusy}
            fiscalPeriodErrors={fiscalPeriodErrors}
            fiscalPeriodForm={fiscalPeriodForm}
            fiscalPeriodsLoading={fiscalPeriodsLoading}
            fiscalPeriodModal={fiscalPeriodModal}
            fiscalPeriodPreview={fiscalPeriodPreview}
            journalEntries={journalEntries}
            journalEntriesLoading={journalEntriesLoading}
            journalEntryBusy={journalEntryBusy}
            journalEntryErrors={journalEntryErrors}
            journalEntryForm={journalEntryForm}
            journalEntryModal={journalEntryModal}
            journalEntryPreview={journalEntryPreview}
            onCloseFiscalPeriodModal={resetFiscalPeriodModal}
            onCloseJournalEntryModal={resetJournalEntryModal}
            onCommitFiscalPeriod={commitFiscalPeriodWorkflow}
            onCommitJournalEntry={commitJournalEntryWorkflow}
            onCreateFiscalPeriod={openFiscalPeriodCreate}
            onCreateJournalEntry={openJournalEntryCreate}
            onEditFiscalPeriod={openFiscalPeriodEdit}
            onEditJournalEntry={openJournalEntryEdit}
            onFiscalPeriodFormChange={updateFiscalPeriodForm}
            onFiscalPeriodStatusChange={openFiscalPeriodStatus}
            onJournalEntryAction={openJournalEntryAction}
            onJournalEntryFormChange={updateJournalEntryForm}
            onJournalEntryLineChange={updateJournalEntryLine}
            onJournalEntryLineRemove={removeJournalEntryLine}
            onJournalEntryLineAdd={addJournalEntryLine}
            onOpenBudgetManagement={() => navigateToSection("Budget Management")}
            onOpenForecastManagement={() => navigateToSection("Forecast Management")}
            onOpenAdministration={() => navigateToSection("ERP Administration")}
            onPreviewFiscalPeriod={previewFiscalPeriodWorkflow}
            onPreviewJournalEntry={previewJournalEntryWorkflow}
            onOpenFinancialClose={() => navigateToSection("Financial Reporting")}
            onOpenTrialBalance={() => navigateToSection("Financial Reporting")}
            onRefreshFiscalPeriods={loadFiscalPeriods}
            onRefreshJournalEntries={loadJournalEntries}
          />
          )}

          {active === "Cash Management" && (
          <CashManagementPage
            accounts={chartAccounts}
            bankAccountBusy={bankAccountBusy}
            bankAccountErrors={bankAccountErrors}
            bankAccountForm={bankAccountForm}
            bankAccountLoading={bankAccountsLoading}
            bankAccountModal={bankAccountModal}
            bankAccountPreview={bankAccountPreview}
            bankAccounts={bankAccounts}
            cashLedgerEntries={cashLedgerEntries}
            cashLedgerEntryBusy={cashLedgerEntryBusy}
            cashLedgerEntryErrors={cashLedgerEntryErrors}
            cashLedgerEntryForm={cashLedgerEntryForm}
            cashLedgerEntryLoading={cashLedgerEntriesLoading}
            cashLedgerEntryModal={cashLedgerEntryModal}
            cashLedgerEntryPreview={cashLedgerEntryPreview}
            bankStatements={bankStatements}
            bankStatementBusy={bankStatementBusy}
            bankStatementErrors={bankStatementErrors}
            bankStatementForm={bankStatementForm}
            bankStatementLoading={bankStatementsLoading}
            bankStatementModal={bankStatementModal}
            bankStatementPreview={bankStatementPreview}
            bankReconciliations={bankReconciliations}
            bankReconciliationBusy={bankReconciliationBusy}
            bankReconciliationErrors={bankReconciliationErrors}
            bankReconciliationForm={bankReconciliationForm}
            bankReconciliationLoading={bankReconciliationsLoading}
            bankReconciliationModal={bankReconciliationModal}
            bankReconciliationPreview={bankReconciliationPreview}
            bankReconciliationStatusError={bankReconciliationStatusError}
            bankReconciliationStatusFilters={bankReconciliationStatusFilters}
            bankReconciliationStatusLoading={bankReconciliationStatusLoading}
            bankReconciliationStatusReport={bankReconciliationStatusReport}
            cashPositionError={cashPositionError}
            cashPositionFilters={cashPositionFilters}
            cashPositionLoading={cashPositionLoading}
            cashPositionReport={cashPositionReport}
            fiscalPeriods={fiscalPeriods}
            vendorCurrencies={vendorCurrencies}
            onBankAccountFormChange={updateBankAccountForm}
            onBankAccountStatusChange={openBankAccountStatus}
            onCashLedgerEntryAction={openCashLedgerEntryAction}
            onCashLedgerEntryFormChange={updateCashLedgerEntryForm}
            onBankStatementAction={openBankStatementAction}
            onBankStatementFormChange={updateBankStatementForm}
            onBankStatementLineAdd={addBankStatementLine}
            onBankStatementLineChange={updateBankStatementLine}
            onBankStatementLineRemove={removeBankStatementLine}
            onBankReconciliationAction={openBankReconciliationAction}
            onBankReconciliationFormChange={updateBankReconciliationForm}
            onBankReconciliationMatch={openBankReconciliationMatch}
            onBankReconciliationMatchAdd={addBankReconciliationMatch}
            onBankReconciliationMatchChange={updateBankReconciliationMatch}
            onBankReconciliationMatchRemove={removeBankReconciliationMatch}
            onBankReconciliationStatusFilterChange={updateBankReconciliationStatusFilter}
            onBankReconciliationStatusRefresh={() => fetchBankReconciliationStatusReport(bankReconciliationStatusFilters)}
            onBankReconciliationStatusReset={resetBankReconciliationStatusFilters}
            onCashPositionFilterChange={updateCashPositionFilter}
            onCashPositionRefresh={() => fetchCashPositionReport(cashPositionFilters)}
            onCashPositionReset={resetCashPositionFilters}
            onCloseBankAccountModal={resetBankAccountModal}
            onCloseBankStatementModal={resetBankStatementModal}
            onCloseBankReconciliationModal={resetBankReconciliationModal}
            onCloseCashLedgerEntryModal={resetCashLedgerEntryModal}
            onCommitBankAccount={commitBankAccountWorkflow}
            onCommitBankStatement={commitBankStatementWorkflow}
            onCommitBankReconciliation={commitBankReconciliationWorkflow}
            onCommitCashLedgerEntry={commitCashLedgerEntryWorkflow}
            onCreateBankAccount={openBankAccountCreate}
            onCreateBankStatement={openBankStatementCreate}
            onCreateBankReconciliation={openBankReconciliationCreate}
            onCreateCashLedgerEntry={openCashLedgerEntryCreate}
            onEditBankAccount={openBankAccountEdit}
            onEditBankStatement={openBankStatementEdit}
            onEditBankReconciliation={openBankReconciliationEdit}
            onPreviewBankAccount={previewBankAccountWorkflow}
            onPreviewBankStatement={previewBankStatementWorkflow}
            onPreviewBankReconciliation={previewBankReconciliationWorkflow}
            onPreviewCashLedgerEntry={previewCashLedgerEntryWorkflow}
            onRefreshBankAccounts={loadBankAccounts}
            onRefreshBankStatements={loadBankStatements}
            onRefreshBankReconciliations={loadBankReconciliations}
            onRefreshCashLedgerEntries={loadCashLedgerEntries}
            onOpenFinancialReporting={() => navigateToSection("Financial Reporting")}
          />
          )}

          {active === "Financial Reporting" && (
          <FinancialReportingPage
            apAgingError={apAgingError}
            apAgingFilters={apAgingFilters}
            apAgingLoading={apAgingLoading}
            apAgingReport={apAgingReport}
            arAgingError={arAgingError}
            arAgingFilters={arAgingFilters}
            arAgingLoading={arAgingLoading}
            arAgingReport={arAgingReport}
            customerBalanceError={customerBalanceError}
            customerBalanceFilters={customerBalanceFilters}
            customerBalanceLoading={customerBalanceLoading}
            customerBalanceReport={customerBalanceReport}
            fixedAssetDisposalError={fixedAssetDisposalError}
            fixedAssetDisposalFilters={fixedAssetDisposalFilters}
            fixedAssetDisposalLoading={fixedAssetDisposalLoading}
            fixedAssetDisposalReport={fixedAssetDisposalReport}
            fixedAssetForecastError={fixedAssetForecastError}
            fixedAssetForecastFilters={fixedAssetForecastFilters}
            fixedAssetForecastLoading={fixedAssetForecastLoading}
            fixedAssetForecastReport={fixedAssetForecastReport}
            fixedAssetRegisterError={fixedAssetRegisterError}
            fixedAssetRegisterFilters={fixedAssetRegisterFilters}
            fixedAssetRegisterLoading={fixedAssetRegisterLoading}
            fixedAssetRegisterReport={fixedAssetRegisterReport}
            financialCloseBusy={financialCloseBusy}
            financialCloseDashboard={financialCloseDashboard}
            financialCloseError={financialCloseError}
            financialCloseErrors={financialCloseErrors}
            financialCloseForm={financialCloseForm}
            financialCloseLoading={financialCloseLoading}
            financialClosePreview={financialClosePreview}
            glDetailError={glDetailError}
            glDetailFilters={glDetailFilters}
            glDetailLoading={glDetailLoading}
            glDetailReport={glDetailReport}
            incomeStatementError={incomeStatementError}
            incomeStatementFilters={incomeStatementFilters}
            incomeStatementLoading={incomeStatementLoading}
            incomeStatementReport={incomeStatementReport}
            inventoryValuationError={inventoryValuationError}
            inventoryValuationFilters={inventoryValuationFilters}
            inventoryValuationLoading={inventoryValuationLoading}
            inventoryValuationReport={inventoryValuationReport}
            journalRegisterError={journalRegisterError}
            journalRegisterFilters={journalRegisterFilters}
            journalRegisterLoading={journalRegisterLoading}
            journalRegisterReport={journalRegisterReport}
            balanceSheetError={balanceSheetError}
            balanceSheetFilters={balanceSheetFilters}
            balanceSheetLoading={balanceSheetLoading}
            balanceSheetReport={balanceSheetReport}
            cashFlowStatementError={cashFlowStatementError}
            cashFlowStatementFilters={cashFlowStatementFilters}
            cashFlowStatementLoading={cashFlowStatementLoading}
            cashFlowStatementReport={cashFlowStatementReport}
            cashPositionError={cashPositionError}
            cashPositionFilters={cashPositionFilters}
            cashPositionLoading={cashPositionLoading}
            cashPositionReport={cashPositionReport}
            onOpenBudgetManagement={() => navigateToSection("Budget Management")}
            onOpenForecastManagement={() => navigateToSection("Forecast Management")}
            onOpenSubledgerPosting={() => navigateToSection("Subledger Posting")}
            onOpenAdministration={() => navigateToSection("ERP Administration")}
            onArAgingFilterChange={updateArAgingFilter}
            onArAgingReset={resetArAgingFilters}
            onArAgingRun={() => fetchArAgingReport(arAgingFilters)}
            onCustomerBalanceFilterChange={updateCustomerBalanceFilter}
            onCustomerBalanceReset={resetCustomerBalanceFilters}
            onCustomerBalanceRun={() => fetchCustomerBalanceReport(customerBalanceFilters)}
            onFixedAssetDisposalFilterChange={updateFixedAssetDisposalFilter}
            onFixedAssetDisposalReset={resetFixedAssetDisposalFilters}
            onFixedAssetDisposalRun={() => fetchFixedAssetDisposalReport(fixedAssetDisposalFilters)}
            onFixedAssetForecastFilterChange={updateFixedAssetForecastFilter}
            onFixedAssetForecastReset={resetFixedAssetForecastFilters}
            onFixedAssetForecastRun={() => fetchFixedAssetForecastReport(fixedAssetForecastFilters)}
            onFixedAssetRegisterFilterChange={updateFixedAssetRegisterFilter}
            onFixedAssetRegisterReset={resetFixedAssetRegisterFilters}
            onFixedAssetRegisterRun={() => fetchFixedAssetRegisterReport(fixedAssetRegisterFilters)}
            onFinancialCloseCommit={commitFinancialCloseWorkflow}
            onFinancialCloseFormChange={updateFinancialCloseForm}
            onFinancialClosePreview={previewFinancialCloseWorkflow}
            onFinancialCloseRefresh={fetchFinancialCloseDashboard}
            onGlDetailFilterChange={updateGlDetailFilter}
            onGlDetailReset={resetGlDetailFilters}
            onGlDetailRun={() => fetchGlDetailReport(glDetailFilters)}
            onIncomeStatementFilterChange={updateIncomeStatementFilter}
            onIncomeStatementReset={resetIncomeStatementFilters}
            onIncomeStatementRun={() => fetchIncomeStatementReport(incomeStatementFilters)}
            onInventoryValuationFilterChange={updateInventoryValuationFilter}
            onInventoryValuationReset={resetInventoryValuationFilters}
            onInventoryValuationRun={() => fetchInventoryValuationReport(inventoryValuationFilters)}
            onJournalRegisterFilterChange={updateJournalRegisterFilter}
            onJournalRegisterReset={resetJournalRegisterFilters}
            onJournalRegisterRun={() => fetchJournalRegisterReport(journalRegisterFilters)}
            onBalanceSheetFilterChange={updateBalanceSheetFilter}
            onBalanceSheetReset={resetBalanceSheetFilters}
            onBalanceSheetRun={() => fetchBalanceSheetReport(balanceSheetFilters)}
            onCashFlowStatementFilterChange={updateCashFlowStatementFilter}
            onCashFlowStatementReset={resetCashFlowStatementFilters}
            onCashFlowStatementRun={() => fetchCashFlowStatementReport(cashFlowStatementFilters)}
            onCashPositionFilterChange={updateCashPositionFilter}
            onCashPositionReset={resetCashPositionFilters}
            onCashPositionRun={() => fetchCashPositionReport(cashPositionFilters)}
            onOpenCashManagement={() => navigateToSection("Cash Management")}
            onApAgingFilterChange={updateApAgingFilter}
            onApAgingReset={resetApAgingFilters}
            onApAgingRun={() => fetchApAgingReport(apAgingFilters)}
            onTrialBalanceFilterChange={updateTrialBalanceFilter}
            onTrialBalanceReset={resetTrialBalanceFilters}
            onTrialBalanceRun={() => fetchTrialBalanceReport(trialBalanceFilters)}
            onVendorBalanceFilterChange={updateVendorBalanceFilter}
            onVendorBalanceReset={resetVendorBalanceFilters}
            onVendorBalanceRun={() => fetchVendorBalanceReport(vendorBalanceFilters)}
            trialBalanceError={trialBalanceError}
            trialBalanceFilters={trialBalanceFilters}
            trialBalanceLoading={trialBalanceLoading}
            trialBalanceReport={trialBalanceReport}
            vendorBalanceError={vendorBalanceError}
            vendorBalanceFilters={vendorBalanceFilters}
            vendorBalanceLoading={vendorBalanceLoading}
            vendorBalanceReport={vendorBalanceReport}
          />
          )}

          {active === "Accounts Receivable" && (
          <AccountsReceivablePage
            accounts={chartAccounts}
            arInvoiceBusy={arInvoiceBusy}
            arInvoiceErrors={arInvoiceErrors}
            arInvoiceForm={arInvoiceForm}
            arInvoiceLoading={arInvoicesLoading}
            arInvoiceModal={arInvoiceModal}
            arInvoicePreview={arInvoicePreview}
            arInvoices={arInvoices}
            busy={customerBusy}
            cashReceiptBusy={cashReceiptBusy}
            cashReceiptErrors={cashReceiptErrors}
            cashReceiptForm={cashReceiptForm}
            cashReceiptLoading={cashReceiptsLoading}
            cashReceiptModal={cashReceiptModal}
            cashReceiptPreview={cashReceiptPreview}
            cashReceipts={cashReceipts}
            customers={customers}
            eligibleCashReceiptInvoices={eligibleCashReceiptInvoices}
            errors={customerErrors}
            fiscalPeriods={fiscalPeriods}
            form={customerForm}
            loading={customersLoading}
            modal={customerModal}
            onAddArInvoiceLine={addArInvoiceLine}
            onAddCashReceiptApplication={addCashReceiptApplication}
            onArInvoiceAction={openArInvoiceAction}
            onArInvoiceFormChange={updateArInvoiceForm}
            onArInvoiceLineChange={updateArInvoiceLine}
            onCashReceiptAction={openCashReceiptAction}
            onCashReceiptApplicationChange={updateCashReceiptApplication}
            onCashReceiptFormChange={updateCashReceiptForm}
            onCloseArInvoiceModal={resetArInvoiceModal}
            onCloseCashReceiptModal={resetCashReceiptModal}
            onCloseModal={resetCustomerModal}
            onCommit={commitCustomerWorkflow}
            onCommitArInvoice={commitArInvoiceWorkflow}
            onCommitCashReceipt={commitCashReceiptWorkflow}
            onCreate={openCustomerCreate}
            onCreateArInvoice={openArInvoiceCreate}
            onCreateCashReceipt={openCashReceiptCreate}
            onEdit={openCustomerEdit}
            onEditArInvoice={openArInvoiceEdit}
            onEditCashReceipt={openCashReceiptEdit}
            onFormChange={updateCustomerForm}
            onPreview={previewCustomerWorkflow}
            onPreviewArInvoice={previewArInvoiceWorkflow}
            onPreviewCashReceipt={previewCashReceiptWorkflow}
            onOpenFinancialClose={() => navigateToSection("Financial Reporting")}
            onOpenArReports={() => navigateToSection("Financial Reporting")}
            onOpenCashManagement={() => navigateToSection("Cash Management")}
            onRefresh={loadCustomers}
            onRefreshArInvoices={loadArInvoices}
            onRefreshCashReceipts={loadCashReceipts}
            onRemoveArInvoiceLine={removeArInvoiceLine}
            onRemoveCashReceiptApplication={removeCashReceiptApplication}
            onStatusChange={openCustomerStatus}
            preview={customerPreview}
          />
          )}

          {active === "Accounts Payable" && (
          <AccountsPayablePage
            busy={vendorBusy}
            errors={vendorErrors}
            form={vendorForm}
            loading={vendorsLoading}
            modal={vendorModal}
            onCloseModal={resetVendorModal}
            onCommit={commitVendorWorkflow}
            onCreate={openVendorCreate}
            onEdit={openVendorEdit}
            onFormChange={updateVendorForm}
            onPreview={previewVendorWorkflow}
            onRefresh={loadVendors}
            onStatusChange={openVendorStatus}
            preview={vendorPreview}
            vendors={vendors}
            accounts={chartAccounts}
            apInvoiceBusy={apInvoiceBusy}
            apInvoiceErrors={apInvoiceErrors}
            apInvoiceForm={apInvoiceForm}
            apInvoiceLoading={apInvoicesLoading}
            apInvoiceModal={apInvoiceModal}
            apInvoicePreview={apInvoicePreview}
            apInvoices={apInvoices}
            eligiblePaymentInvoices={eligiblePaymentInvoices}
            fiscalPeriods={fiscalPeriods}
            onAddApInvoiceLine={addApInvoiceLine}
            onAddPaymentRunLine={addPaymentRunLine}
            onApInvoiceAction={openApInvoiceAction}
            onApInvoiceFormChange={updateApInvoiceForm}
            onApInvoiceLineChange={updateApInvoiceLine}
            onCloseApInvoiceModal={resetApInvoiceModal}
            onClosePaymentRunModal={resetPaymentRunModal}
            onCommitApInvoice={commitApInvoiceWorkflow}
            onCommitPaymentRun={commitPaymentRunWorkflow}
            onCreateApInvoice={openApInvoiceCreate}
            onCreatePaymentRun={openPaymentRunCreate}
            onEditApInvoice={openApInvoiceEdit}
            onEditPaymentRun={openPaymentRunEdit}
            onOpenFinancialClose={() => navigateToSection("Financial Reporting")}
            onOpenApReports={() => navigateToSection("Financial Reporting")}
            onOpenCashManagement={() => navigateToSection("Cash Management")}
            onPaymentRunAction={openPaymentRunAction}
            onPaymentRunFormChange={updatePaymentRunForm}
            onPaymentRunLineChange={updatePaymentRunLine}
            onPreviewApInvoice={previewApInvoiceWorkflow}
            onPreviewPaymentRun={previewPaymentRunWorkflow}
            onRefreshApInvoices={loadApInvoices}
            onRefreshPaymentRuns={loadPaymentRuns}
            onRemoveApInvoiceLine={removeApInvoiceLine}
            onRemovePaymentRunLine={removePaymentRunLine}
            orders={purchaseOrders}
            paymentRunBusy={paymentRunBusy}
            paymentRunErrors={paymentRunErrors}
            paymentRunForm={paymentRunForm}
            paymentRunLoading={paymentRunsLoading}
            paymentRunModal={paymentRunModal}
            paymentRunPreview={paymentRunPreview}
            paymentRuns={paymentRuns}
            receipts={receipts}
          />
          )}

          {active === "Procurement" && (
          <ProcurementPage
            accounts={chartAccounts}
            requisitionBusy={purchaseRequisitionBusy}
            requisitionErrors={purchaseRequisitionErrors}
            requisitionForm={purchaseRequisitionForm}
            requisitionLoading={purchaseRequisitionsLoading}
            requisitionModal={purchaseRequisitionModal}
            onAddLine={addPurchaseRequisitionLine}
            onCloseModal={resetPurchaseRequisitionModal}
            onCommit={commitPurchaseRequisitionWorkflow}
            onCreate={openPurchaseRequisitionCreate}
            onEdit={openPurchaseRequisitionEdit}
            onFormChange={updatePurchaseRequisitionForm}
            onLineChange={updatePurchaseRequisitionLine}
            onPreview={previewPurchaseRequisitionWorkflow}
            onRefresh={loadPurchaseRequisitions}
            onRemoveLine={removePurchaseRequisitionLine}
            onStatusChange={openPurchaseRequisitionAction}
            preview={purchaseRequisitionPreview}
            orderBusy={purchaseOrderBusy}
            orderErrors={purchaseOrderErrors}
            orderForm={purchaseOrderForm}
            orderLoading={purchaseOrdersLoading}
            orderModal={purchaseOrderModal}
            orderPreview={purchaseOrderPreview}
            orders={purchaseOrders}
            onAddOrderLine={addPurchaseOrderLine}
            onCloseOrderModal={resetPurchaseOrderModal}
            onCommitOrder={commitPurchaseOrderWorkflow}
            onCreateOrder={openPurchaseOrderCreate}
            onCreateOrderFromRequisition={openPurchaseOrderFromRequisition}
            onEditOrder={openPurchaseOrderEdit}
            onOrderFormChange={updatePurchaseOrderForm}
            onOrderLineChange={updatePurchaseOrderLine}
            onPreviewOrder={previewPurchaseOrderWorkflow}
            onRefreshOrders={loadPurchaseOrders}
            onRemoveOrderLine={removePurchaseOrderLine}
            onOrderStatusChange={openPurchaseOrderAction}
            receiptBusy={receiptBusy}
            receiptErrors={receiptErrors}
            receiptForm={receiptForm}
            receiptLoading={receiptsLoading}
            receiptModal={receiptModal}
            receiptPreview={receiptPreview}
            receipts={receipts}
            onCloseReceiptModal={resetReceiptModal}
            onCommitReceipt={commitReceiptWorkflow}
            onCreateReceipt={openReceiptCreate}
            onPreviewReceipt={previewReceiptWorkflow}
            onReceiptFormChange={updateReceiptForm}
            onReceiptLineChange={updateReceiptLine}
            onRefreshReceipts={loadReceipts}
            onRemoveReceiptLine={removeReceiptLine}
            onVoidReceipt={openReceiptVoid}
            requisitions={purchaseRequisitions}
            vendors={vendors}
          />
          )}

          {active === "Inventory" && (
          <InventoryPage
            accounts={chartAccounts}
            cycleCountBusy={cycleCountBusy}
            cycleCountErrors={cycleCountErrors}
            cycleCountForm={cycleCountForm}
            cycleCountLoading={cycleCountsLoading}
            cycleCountModal={cycleCountModal}
            cycleCountPreview={cycleCountPreview}
            cycleCounts={cycleCounts}
            itemBusy={inventoryItemBusy}
            itemErrors={inventoryItemErrors}
            itemForm={inventoryItemForm}
            itemLoading={inventoryItemsLoading}
            itemModal={inventoryItemModal}
            itemPreview={inventoryItemPreview}
            items={inventoryItems}
            onAddCycleCountLine={addCycleCountLine}
            onAddInventoryTransactionLine={addInventoryTransactionLine}
            onCloseCycleCountModal={resetCycleCountModal}
            onCloseInventoryTransactionModal={resetInventoryTransactionModal}
            onCloseItemModal={resetInventoryItemModal}
            onCloseWarehouseModal={resetWarehouseModal}
            onCommitCycleCount={commitCycleCountWorkflow}
            onCommitInventoryTransaction={commitInventoryTransactionWorkflow}
            onCommitItem={commitInventoryItemWorkflow}
            onCommitWarehouse={commitWarehouseWorkflow}
            onCreateCycleCount={openCycleCountCreate}
            onCreateInventoryTransaction={openInventoryTransactionCreate}
            onCreateItem={openInventoryItemCreate}
            onCreateWarehouse={openWarehouseCreate}
            onCycleCountAction={openCycleCountAction}
            onCycleCountFormChange={updateCycleCountForm}
            onCycleCountLineChange={updateCycleCountLine}
            onEditInventoryTransaction={openInventoryTransactionEdit}
            onEditCycleCount={openCycleCountEdit}
            onEditItem={openInventoryItemEdit}
            onEditWarehouse={openWarehouseEdit}
            onEnterCycleCountResults={openCycleCountResults}
            onInventoryTransactionAction={openInventoryTransactionAction}
            onInventoryTransactionFormChange={updateInventoryTransactionForm}
            onInventoryTransactionLineChange={updateInventoryTransactionLine}
            onItemFormChange={updateInventoryItemForm}
            onItemStatusChange={openInventoryItemStatus}
            onOpenFinancialClose={() => navigateToSection("Financial Reporting")}
            onOpenInventoryValuation={() => navigateToSection("Financial Reporting")}
            onOpenSubledgerPosting={() => navigateToSection("Subledger Posting")}
            onPreviewCycleCount={previewCycleCountWorkflow}
            onPreviewInventoryTransaction={previewInventoryTransactionWorkflow}
            onPreviewItem={previewInventoryItemWorkflow}
            onPreviewWarehouse={previewWarehouseWorkflow}
            onRefreshCycleCounts={loadCycleCounts}
            onRefreshInventoryTransactions={loadInventoryTransactions}
            onRefreshItems={loadInventoryItems}
            onRefreshStockBalances={loadStockBalances}
            onRefreshWarehouses={loadWarehouses}
            onRemoveCycleCountLine={removeCycleCountLine}
            onRemoveInventoryTransactionLine={removeInventoryTransactionLine}
            onWarehouseFormChange={updateWarehouseForm}
            onWarehouseStatusChange={openWarehouseStatus}
            stockBalances={stockBalances}
            stockBalancesLoading={stockBalancesLoading}
            transactionBusy={inventoryTransactionBusy}
            transactionErrors={inventoryTransactionErrors}
            transactionForm={inventoryTransactionForm}
            transactionLoading={inventoryTransactionsLoading}
            transactionModal={inventoryTransactionModal}
            transactionPreview={inventoryTransactionPreview}
            transactions={inventoryTransactions}
            warehouseBusy={warehouseBusy}
            warehouseErrors={warehouseErrors}
            warehouseForm={warehouseForm}
            warehouseLoading={warehousesLoading}
            warehouseModal={warehouseModal}
            warehousePreview={warehousePreview}
            warehouses={warehouses}
          />
          )}

          {active === "Fixed Assets" && (
          <FixedAssetsPage
            accounts={chartAccounts}
            assets={fixedAssets}
            busy={fixedAssetBusy}
            disposalBusy={fixedAssetDisposalBusy}
            disposalErrors={fixedAssetDisposalErrors}
            disposalForm={fixedAssetDisposalForm}
            disposalLoading={fixedAssetDisposalsLoading}
            disposalModal={fixedAssetDisposalModal}
            disposalPreview={fixedAssetDisposalPreview}
            disposals={fixedAssetDisposals}
            depreciationBusy={depreciationScheduleBusy}
            depreciationErrors={depreciationScheduleErrors}
            depreciationForm={depreciationScheduleForm}
            depreciationLoading={depreciationSchedulesLoading}
            depreciationModal={depreciationScheduleModal}
            depreciationPreview={depreciationSchedulePreview}
            depreciationSchedules={depreciationSchedules}
            errors={fixedAssetErrors}
            fiscalPeriods={fiscalPeriods}
            form={fixedAssetForm}
            loading={fixedAssetsLoading}
            modal={fixedAssetModal}
            onCapitalize={openFixedAssetCapitalize}
            onCloseDisposalModal={resetFixedAssetDisposalModal}
            onCloseModal={resetFixedAssetModal}
            onCloseDepreciationModal={resetDepreciationScheduleModal}
            onCloseTransferModal={resetFixedAssetTransferModal}
            onCommit={commitFixedAssetWorkflow}
            onCommitDisposal={commitFixedAssetDisposalWorkflow}
            onCommitDepreciation={commitDepreciationScheduleWorkflow}
            onCommitTransfer={commitFixedAssetTransferWorkflow}
            onCreate={openFixedAssetCreate}
            onCreateDisposal={openFixedAssetDisposalCreate}
            onCreateTransfer={openFixedAssetTransferCreate}
            onDisposalAction={openFixedAssetDisposalAction}
            onDisposalFormChange={updateFixedAssetDisposalForm}
            onDepreciationAction={openDepreciationScheduleAction}
            onDepreciationFormChange={updateDepreciationScheduleForm}
            onEditDisposal={openFixedAssetDisposalEdit}
            onEditDepreciation={openDepreciationScheduleEdit}
            onEdit={openFixedAssetEdit}
            onEditTransfer={openFixedAssetTransferEdit}
            onFormChange={updateFixedAssetForm}
            onGenerateDepreciation={openDepreciationScheduleGenerate}
            onOpenFinancialClose={() => navigateToSection("Financial Reporting")}
            onOpenFixedAssetReports={() => navigateToSection("Financial Reporting")}
            onOpenSubledgerPosting={() => navigateToSection("Subledger Posting")}
            onPreview={previewFixedAssetWorkflow}
            onPreviewDisposal={previewFixedAssetDisposalWorkflow}
            onPreviewDepreciation={previewDepreciationScheduleWorkflow}
            onPreviewTransfer={previewFixedAssetTransferWorkflow}
            onRefresh={loadFixedAssets}
            onRefreshDisposals={loadFixedAssetDisposals}
            onRefreshDepreciation={loadDepreciationSchedules}
            onRefreshTransfers={loadFixedAssetTransfers}
            onStatusChange={openFixedAssetStatus}
            onTransferAction={openFixedAssetTransferAction}
            onTransferFormChange={updateFixedAssetTransferForm}
            transferBusy={fixedAssetTransferBusy}
            transferErrors={fixedAssetTransferErrors}
            transferForm={fixedAssetTransferForm}
            transferLoading={fixedAssetTransfersLoading}
            transferModal={fixedAssetTransferModal}
            transferPreview={fixedAssetTransferPreview}
            transfers={fixedAssetTransfers}
            preview={fixedAssetPreview}
          />
          )}

          {active === "Budget Management" && (
          <BudgetManagementPage
            onOpenFinancialClose={() => navigateToSection("Financial Reporting")}
            onOpenFinancialReporting={() => navigateToSection("Financial Reporting")}
            onOpenForecastManagement={() => navigateToSection("Forecast Management")}
            onOpenGeneralLedger={() => navigateToSection("General Ledger")}
          />
          )}

          {active === "Forecast Management" && (
          <ForecastManagementPage
            onOpenFinancialClose={() => navigateToSection("Financial Reporting")}
            onOpenFinancialReporting={() => navigateToSection("Financial Reporting")}
            onOpenGeneralLedger={() => navigateToSection("General Ledger")}
          />
          )}

          {active === "ERP Administration" && (
          <AdministrationPage
            analytics={{
              dataQuality: analyticsDataQuality,
              error: analyticsError,
              events: analyticsEvents,
              filters: analyticsFilters,
              lineage: analyticsLineage,
              lineageForm: analyticsLineageForm,
              loading: analyticsLoading,
              moduleCoverage: analyticsModuleCoverage,
              onFilterChange: updateAnalyticsFilter,
              onLineageFormChange: updateAnalyticsLineageForm,
              onLineageLookup: lookupAnalyticsLineage,
              onRefresh: () => loadAnalyticsReadiness(analyticsFilters),
              onReset: resetAnalyticsFilters,
              summary: analyticsSummary,
              taxonomy: analyticsTaxonomy,
            }}
            canManage={canManageAdminConfig(erpRole)}
            busy={adminConfigBusy}
            errors={adminConfigErrors}
            form={adminConfigForm}
            loading={adminConfigLoading}
            modal={adminConfigModal}
            onClose={resetAdminConfigModal}
            onCommit={commitAdminConfigWorkflow}
            onCreate={openAdminConfigCreate}
            onEdit={openAdminConfigEdit}
            onFormChange={updateAdminConfigForm}
            onPreview={previewAdminConfigWorkflow}
            onRefresh={loadAdminConfig}
            onNavigate={navigateToSection}
            onStatusChange={openAdminConfigStatus}
            preview={adminConfigPreview}
            records={adminConfigRecords}
            role={erpRole}
          />
          )}

          {active !== "General Ledger" && active !== "Cash Management" && active !== "Financial Reporting" && active !== "Accounts Payable" && active !== "Accounts Receivable" && active !== "Procurement" && active !== "Inventory" && active !== "Fixed Assets" && active !== "Budget Management" && active !== "Forecast Management" && active !== "ERP Administration" && erpPageConfig[active] && (
          <ErpPlaceholderPage
            description={erpPageConfig[active].description}
            statusCards={erpPageConfig[active].statusCards}
            title={active}
          />
          )}

          {active === "Audit Log" && (
          <AuditLogPage
            error={auditLogError}
            events={auditLogEvents}
            filters={auditLogFilters}
            loading={auditLogLoading}
            onFilterChange={updateAuditLogFilter}
            onRefresh={() => loadAuditLog(auditLogFilters)}
            onReset={resetAuditLogFilters}
            role={erpRole}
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
        </Suspense>
      </section>
    </main>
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
          Transactional workflows will be added in later ERP sprints with modal previews, confirmed commits, and audit events.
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

function RouteLoadingFallback({ active }) {
  return (
    <StatusNotice
      tone="teal"
      title="Loading route module"
      message={`${active} is loading its frontend bundle. Workflow state and route context are preserved.`}
    />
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
                <td key={column}>{tableCellValue(row[column])}</td>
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
