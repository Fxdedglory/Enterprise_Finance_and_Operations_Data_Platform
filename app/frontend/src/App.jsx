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
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  BankAccountModal,
  BankReconciliationModal,
  BankReconciliationStatusTable,
  BankReconciliationsTable,
  BankStatementModal,
  BankStatementsTable,
  CashLedgerEntryModal,
} from "./BankReconciliationWorkflow.jsx";
import { AccountingConfigurationDiagnosticsSection } from "./AccountingConfigurationDiagnosticsSection.jsx";
import { BudgetManagementPage } from "./BudgetManagementPage.jsx";
import { ErpDashboardPage } from "./ErpDashboardPage.jsx";
import { ForecastManagementPage } from "./ForecastManagementPage.jsx";
import { SubledgerPostingWorkbenchPage } from "./SubledgerPostingWorkbenchPage.jsx";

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
            <p>{activeDescription}</p>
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
          <ErpAdministrationPage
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
      </section>
    </main>
  );
}

function GeneralLedgerPage({
  accounts,
  busy,
  errors,
  fiscalPeriodBusy,
  fiscalPeriodErrors,
  fiscalPeriodForm,
  fiscalPeriodModal,
  fiscalPeriodPreview,
  fiscalPeriods,
  fiscalPeriodsLoading,
  form,
  journalEntries,
  journalEntriesLoading,
  journalEntryBusy,
  journalEntryErrors,
  journalEntryForm,
  journalEntryModal,
  journalEntryPreview,
  loading,
  modal,
  onCloseModal,
  onCloseFiscalPeriodModal,
  onCloseJournalEntryModal,
  onCommit,
  onCommitFiscalPeriod,
  onCommitJournalEntry,
  onCreate,
  onCreateFiscalPeriod,
  onCreateJournalEntry,
  onEdit,
  onEditFiscalPeriod,
  onEditJournalEntry,
  onFiscalPeriodFormChange,
  onFiscalPeriodStatusChange,
  onFormChange,
  onJournalEntryAction,
  onJournalEntryFormChange,
  onJournalEntryLineAdd,
  onJournalEntryLineChange,
  onJournalEntryLineRemove,
  onOpenBudgetManagement,
  onOpenForecastManagement,
  onOpenAdministration,
  onOpenFinancialClose,
  onOpenTrialBalance,
  onPreview,
  onPreviewFiscalPeriod,
  onPreviewJournalEntry,
  onRefresh,
  onRefreshFiscalPeriods,
  onRefreshJournalEntries,
  onStatusChange,
  preview,
}) {
  const sortedAccounts = [...accounts].sort((left, right) =>
    String(left.account_code).localeCompare(String(right.account_code)),
  );
  const sortedFiscalPeriods = [...fiscalPeriods].sort((left, right) => {
    const yearCompare = String(left.fiscal_year).localeCompare(String(right.fiscal_year));
    if (yearCompare) return yearCompare;
    return Number(left.period_number || 0) - Number(right.period_number || 0);
  });
  const sortedJournalEntries = [...journalEntries].sort((left, right) =>
    String(right.journal_date).localeCompare(String(left.journal_date)) ||
    String(right.journal_number).localeCompare(String(left.journal_number)),
  );
  const activeCount = accounts.filter((account) => account.status === "Active").length;
  const openPeriodCount = fiscalPeriods.filter((period) => period.status === "Open").length;
  const pendingJournalCount = journalEntries.filter((journal) => journal.status === "Pending Approval").length;
  const postedJournalCount = journalEntries.filter((journal) => journal.status === "Posted").length;

  return (
    <>
      <section className="status-strip compact" aria-label="General Ledger Chart of Accounts status">
        <Metric label="Accounts" value={formatNumber(accounts.length)} tone="teal" />
        <Metric label="Active" value={formatNumber(activeCount)} tone="green" />
        <Metric label="Periods" value={formatNumber(fiscalPeriods.length)} tone="violet" />
        <Metric label="Open periods" value={formatNumber(openPeriodCount)} tone="green" />
        <Metric label="Journals" value={formatNumber(journalEntries.length)} tone="teal" />
        <Metric label="Posted" value={formatNumber(postedJournalCount)} tone="green" />
      </section>

      <section className="content-grid">
        <Panel title="Chart of Accounts" meta={loading ? "loading" : `${accounts.length} accounts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Govern account master data with non-mutating previews, confirmed commits, CSV persistence, and ERP workflow audit events.
            </p>
            <div className="table-actions">
              <button className="control-button compact" onClick={onOpenBudgetManagement} type="button">
                <ClipboardList size={16} />
                <span>Budgets</span>
              </button>
              <button className="control-button compact" onClick={onOpenForecastManagement} type="button">
                <ClipboardList size={16} />
                <span>Forecasts</span>
              </button>
              <button className="control-button compact" onClick={onOpenAdministration} type="button">
                <ClipboardCheck size={16} />
                <span>Accounting Config</span>
              </button>
              <button className="control-button compact" disabled={busy} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={busy} onClick={onCreate} type="button">
                <Plus size={16} />
                <span>Create Account</span>
              </button>
            </div>
          </div>

          {errors.length > 0 && !modal && <ValidationErrors errors={errors} />}

          {sortedAccounts.length ? (
            <ChartAccountsTable
              accounts={sortedAccounts}
              busy={busy}
              onEdit={onEdit}
              onStatusChange={onStatusChange}
            />
          ) : (
            <div className="empty-state tall">
              No General Ledger accounts exist yet. Create the first Chart of Accounts record to begin building the book of record.
            </div>
          )}
        </Panel>

        <Panel title="Workflow Readiness" meta="ERP-03 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, and status changes preview validation and impact before writing."],
              ["Commit", "Confirmed", "Commit actions send X-Confirm-Generation: true and persist CSV updates."],
              ["Audit", "Appending", "Each account, period, and journal commit appends a General Ledger audit event."],
              ["Cash Flow", "Read Only", "Financial Reporting includes a Cash Flow Statement derived from posted GL cash-account activity."],
            ]}
          />
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Fiscal Periods" meta={fiscalPeriodsLoading ? "loading" : `${fiscalPeriods.length} periods`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Control period posting eligibility with single-open-period validation, explicit reopen, confirmed commits, and audit events.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={fiscalPeriodBusy} onClick={onRefreshFiscalPeriods} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={fiscalPeriodBusy} onClick={onCreateFiscalPeriod} type="button">
                <Plus size={16} />
                <span>Create Fiscal Period</span>
              </button>
            </div>
          </div>

          {fiscalPeriodErrors.length > 0 && !fiscalPeriodModal && <ValidationErrors errors={fiscalPeriodErrors} />}

          {sortedFiscalPeriods.length ? (
            <FiscalPeriodsTable
              busy={fiscalPeriodBusy}
              onEdit={onEditFiscalPeriod}
              onStatusChange={onFiscalPeriodStatusChange}
              periods={sortedFiscalPeriods}
            />
          ) : (
            <div className="empty-state tall">
              No fiscal periods exist yet. Create the first fiscal period before journal posting controls are added.
            </div>
          )}
        </Panel>

        <Panel title="Posting Control" meta="foundation">
          <ReadinessCards
            cards={[
              ["Single Open Period", "Enforced", "Only one period may be Open within a fiscal year."],
              ["Reopen", "Explicit", "Closed periods require an explicit reopen action and audit event."],
              ["Journal Posting", "Active", "Posting uses the fiscal-period open-date helper before commit."],
            ]}
          />
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Journal Entries" meta={journalEntriesLoading ? "loading" : `${journalEntries.length} journals`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Create balanced manual journals, submit for approval, approve or reject, and post only into open fiscal periods.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={journalEntryBusy} onClick={onRefreshJournalEntries} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={journalEntryBusy} onClick={onCreateJournalEntry} type="button">
                <Plus size={16} />
                <span>Create Journal Entry</span>
              </button>
            </div>
          </div>

          {journalEntryErrors.length > 0 && !journalEntryModal && <ValidationErrors errors={journalEntryErrors} />}

          {sortedJournalEntries.length ? (
            <JournalEntriesTable
              busy={journalEntryBusy}
              journals={sortedJournalEntries}
              onAction={onJournalEntryAction}
              onEdit={onEditJournalEntry}
            />
          ) : (
            <div className="empty-state tall">
              No operational journal entries exist yet. Create a balanced draft after active posting accounts and an open fiscal period are available.
            </div>
          )}
        </Panel>

        <Panel title="Journal Control" meta="ERP-03 active">
          <ReadinessCards
            cards={[
              ["Pending Approval", formatNumber(pendingJournalCount), "Submitted journals wait here until approve or reject."],
              ["Posting", "Guarded", "Approved journals require open-period validation at post time."],
              ["Statuses", formatNumber(journalEntryStatuses.length), "Posted reversal is documented for a later workflow and is not implemented."],
            ]}
          />
          <div className="status-detail">
            <strong>Posted journal balances feed Trial Balance, GL Detail, and Journal Register reporting.</strong>
            <button className="control-button compact" onClick={onOpenTrialBalance} type="button">
              <ClipboardList size={16} />
              <span>Open GL Reports</span>
            </button>
            <button className="control-button compact" onClick={onOpenTrialBalance} type="button">
              <ClipboardList size={16} />
              <span>Open Statements</span>
            </button>
            <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
              <ClipboardCheck size={16} />
              <span>Open Close Dashboard</span>
            </button>
          </div>
        </Panel>
      </section>

      {modal && (
        <ChartAccountModal
          busy={busy}
          errors={errors}
          form={form}
          modal={modal}
          onClose={onCloseModal}
          onCommit={onCommit}
          onFormChange={onFormChange}
          onPreview={onPreview}
          preview={preview}
        />
      )}
      {fiscalPeriodModal && (
        <FiscalPeriodModal
          busy={fiscalPeriodBusy}
          errors={fiscalPeriodErrors}
          form={fiscalPeriodForm}
          modal={fiscalPeriodModal}
          onClose={onCloseFiscalPeriodModal}
          onCommit={onCommitFiscalPeriod}
          onFormChange={onFiscalPeriodFormChange}
          onPreview={onPreviewFiscalPeriod}
          preview={fiscalPeriodPreview}
        />
      )}
      {journalEntryModal && (
        <JournalEntryModal
          accounts={accounts}
          busy={journalEntryBusy}
          errors={journalEntryErrors}
          fiscalPeriods={fiscalPeriods}
          form={journalEntryForm}
          modal={journalEntryModal}
          onAddLine={onJournalEntryLineAdd}
          onClose={onCloseJournalEntryModal}
          onCommit={onCommitJournalEntry}
          onFormChange={onJournalEntryFormChange}
          onLineChange={onJournalEntryLineChange}
          onPreview={onPreviewJournalEntry}
          onRemoveLine={onJournalEntryLineRemove}
          preview={journalEntryPreview}
        />
      )}
    </>
  );
}

function CashManagementPage({
  accounts,
  bankAccountBusy,
  bankAccountErrors,
  bankAccountForm,
  bankAccountLoading,
  bankAccountModal,
  bankAccountPreview,
  bankAccounts,
  cashLedgerEntries,
  cashLedgerEntryBusy,
  cashLedgerEntryErrors,
  cashLedgerEntryForm,
  cashLedgerEntryLoading,
  cashLedgerEntryModal,
  cashLedgerEntryPreview,
  bankStatements,
  bankStatementBusy,
  bankStatementErrors,
  bankStatementForm,
  bankStatementLoading,
  bankStatementModal,
  bankStatementPreview,
  bankReconciliations,
  bankReconciliationBusy,
  bankReconciliationErrors,
  bankReconciliationForm,
  bankReconciliationLoading,
  bankReconciliationModal,
  bankReconciliationPreview,
  bankReconciliationStatusError,
  bankReconciliationStatusFilters,
  bankReconciliationStatusLoading,
  bankReconciliationStatusReport,
  cashPositionError,
  cashPositionFilters,
  cashPositionLoading,
  cashPositionReport,
  fiscalPeriods,
  onBankAccountFormChange,
  onBankAccountStatusChange,
  onBankStatementAction,
  onBankStatementFormChange,
  onBankStatementLineAdd,
  onBankStatementLineChange,
  onBankStatementLineRemove,
  onBankReconciliationAction,
  onBankReconciliationFormChange,
  onBankReconciliationMatch,
  onBankReconciliationMatchAdd,
  onBankReconciliationMatchChange,
  onBankReconciliationMatchRemove,
  onBankReconciliationStatusFilterChange,
  onBankReconciliationStatusRefresh,
  onBankReconciliationStatusReset,
  onCashLedgerEntryAction,
  onCashLedgerEntryFormChange,
  onCashPositionFilterChange,
  onCashPositionRefresh,
  onCashPositionReset,
  onCloseBankAccountModal,
  onCloseBankStatementModal,
  onCloseBankReconciliationModal,
  onCloseCashLedgerEntryModal,
  onCommitBankAccount,
  onCommitBankStatement,
  onCommitBankReconciliation,
  onCommitCashLedgerEntry,
  onCreateBankAccount,
  onCreateBankStatement,
  onCreateBankReconciliation,
  onCreateCashLedgerEntry,
  onEditBankAccount,
  onEditBankStatement,
  onEditBankReconciliation,
  onPreviewBankAccount,
  onPreviewBankStatement,
  onPreviewBankReconciliation,
  onPreviewCashLedgerEntry,
  onRefreshBankAccounts,
  onRefreshBankStatements,
  onRefreshBankReconciliations,
  onRefreshCashLedgerEntries,
  onOpenFinancialReporting,
}) {
  const sortedBankAccounts = [...bankAccounts].sort((left, right) =>
    String(left.bank_account_code).localeCompare(String(right.bank_account_code)),
  );
  const sortedLedgerEntries = [...cashLedgerEntries].sort((left, right) =>
    String(right.transaction_date).localeCompare(String(left.transaction_date)) ||
    String(right.cash_entry_number).localeCompare(String(left.cash_entry_number)),
  );
  const sortedBankStatements = [...bankStatements].sort((left, right) =>
    String(right.statement_end_date).localeCompare(String(left.statement_end_date)) ||
    String(right.statement_number).localeCompare(String(left.statement_number)),
  );
  const sortedBankReconciliations = [...bankReconciliations].sort((left, right) =>
    String(right.reconciliation_date).localeCompare(String(left.reconciliation_date)) ||
    String(right.reconciliation_number).localeCompare(String(left.reconciliation_number)),
  );
  const submittedStatementCount = bankStatements.filter((statement) => statement.status === "Submitted").length;
  const postedReconciliationCount = bankReconciliations.filter((reconciliation) => reconciliation.status === "Posted").length;
  const pendingReconciliationCount = bankReconciliations.filter((reconciliation) =>
    ["Draft", "Matching", "Pending Approval", "Approved", "Reopened"].includes(reconciliation.status),
  ).length;
  const activeBankCount = bankAccounts.filter((account) => account.status === "Active").length;
  const draftLedgerCount = cashLedgerEntries.filter((entry) => entry.status === "Draft").length;
  const postedLedgerCount = cashLedgerEntries.filter((entry) => entry.status === "Posted").length;
  const unreconciledCount = cashLedgerEntries.filter(
    (entry) => entry.status === "Posted" && entry.reconciled_status !== "Reconciled",
  ).length;
  const currentBalance = bankAccounts.reduce((total, account) => total + Number(account.current_balance || 0), 0);

  return (
    <>
      <section className="status-strip compact" aria-label="Cash Management status">
        <Metric label="Bank accounts" value={formatNumber(bankAccounts.length)} tone="teal" />
        <Metric label="Active banks" value={formatNumber(activeBankCount)} tone="green" />
        <Metric label="Cash ledger" value={formatNumber(cashLedgerEntries.length)} tone="teal" />
        <Metric label="Draft entries" value={formatNumber(draftLedgerCount)} tone="amber" />
        <Metric label="Posted entries" value={formatNumber(postedLedgerCount)} tone="green" />
        <Metric label="Unreconciled" value={formatNumber(unreconciledCount)} tone="violet" />
        <Metric label="Statements" value={formatNumber(bankStatements.length)} tone="teal" />
        <Metric label="Submitted" value={formatNumber(submittedStatementCount)} tone="green" />
        <Metric label="Reconciliations" value={formatNumber(bankReconciliations.length)} tone="violet" />
        <Metric label="Posted recs" value={formatNumber(postedReconciliationCount)} tone="green" />
        <Metric label="Book cash" value={formatMoney(currentBalance)} tone="green" />
      </section>

      <section className="content-grid">
        <Panel title="Bank Accounts" meta={bankAccountLoading ? "loading" : `${bankAccounts.length} accounts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Maintain bank and petty cash accounts with GL cash account mappings, status controls, CSV persistence, and audit-backed commits.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={bankAccountBusy} onClick={onRefreshBankAccounts} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={bankAccountBusy} onClick={onCreateBankAccount} type="button">
                <Plus size={16} />
                <span>Create Bank Account</span>
              </button>
            </div>
          </div>

          {bankAccountErrors.length > 0 && !bankAccountModal && <ValidationErrors errors={bankAccountErrors} />}

          {sortedBankAccounts.length ? (
            <BankAccountsTable
              bankAccounts={sortedBankAccounts}
              busy={bankAccountBusy}
              onEdit={onEditBankAccount}
              onStatusChange={onBankAccountStatusChange}
            />
          ) : (
            <div className="empty-state tall">
              No bank accounts exist yet. Create an Active account with a GL cash account mapping before posting cash ledger entries.
            </div>
          )}
        </Panel>

        <Panel title="Cash Controls" meta="ERP-11 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Bank account and cash ledger actions validate before CSV writes."],
              ["Commit", "Confirmed", "Commit actions send X-Confirm-Generation: true before audit append."],
              ["GL Mapping", "Required", "Active bank accounts must reference Active posting Chart of Accounts records."],
              ["Reconciliation", "Active", "Manual statement entry, exact/manual matching, approval, posting, and evidence capture are enabled."],
            ]}
          />
          <div className="status-detail">
            <strong>Cash Position is a Cash Management report; Cash Flow remains GL statement reporting.</strong>
            <button className="control-button compact" onClick={onOpenFinancialReporting} type="button">
              <ClipboardList size={16} />
              <span>Open Financial Reporting</span>
            </button>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Cash Ledger" meta={cashLedgerEntryLoading ? "loading" : `${cashLedgerEntries.length} entries`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Create draft receipts, disbursements, transfers, adjustments, and opening entries, then post or void through controlled modal preview.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cashLedgerEntryBusy} onClick={onRefreshCashLedgerEntries} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={cashLedgerEntryBusy || activeBankCount === 0}
                onClick={onCreateCashLedgerEntry}
                type="button"
              >
                <CircleDollarSign size={16} />
                <span>Create Cash Entry</span>
              </button>
            </div>
          </div>

          {cashLedgerEntryErrors.length > 0 && !cashLedgerEntryModal && <ValidationErrors errors={cashLedgerEntryErrors} />}

          {sortedLedgerEntries.length ? (
            <CashLedgerEntriesTable
              busy={cashLedgerEntryBusy}
              entries={sortedLedgerEntries}
              onAction={onCashLedgerEntryAction}
            />
          ) : (
            <div className="empty-state tall">
              No cash ledger entries exist yet. Create a draft entry after at least one Active bank account is configured.
            </div>
          )}
        </Panel>

        <Panel title="Ledger Controls" meta="cash book">
          <ReadinessCards
            cards={[
              ["Posting", "Open period", "Posting requires an Open fiscal period and an Active bank account."],
              ["Balances", "Derived", "Posted inflows and outflows refresh bank current balances and Cash Position."],
              ["Void", "Supported", "Posted entries can be voided with a reason; draft and voided entries do not affect cash."],
            ]}
          />
          <div className="status-detail">
            <strong>{formatNumber(draftLedgerCount)} draft cash entries are waiting for review.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Cash Position" meta={cashPositionLoading ? "loading" : `${cashPositionReport.account_count ?? 0} accounts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Review opening balance plus Posted cash ledger activity by bank account. Draft and Voided entries are excluded from the book cash total.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cashPositionLoading} onClick={onCashPositionReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={cashPositionLoading} onClick={onCashPositionRefresh} type="button">
                <ClipboardList size={16} />
                <span>Run Position</span>
              </button>
            </div>
          </div>

          <div className="filter-bar">
            <label>
              <span>As of</span>
              <input
                onChange={(event) => onCashPositionFilterChange("as_of_date", event.target.value)}
                type="date"
                value={cashPositionFilters.as_of_date}
              />
            </label>
            <label>
              <span>Bank</span>
              <select
                onChange={(event) => onCashPositionFilterChange("bank_account_code", event.target.value)}
                value={cashPositionFilters.bank_account_code}
              >
                <option value="">All banks</option>
                {bankAccounts.map((account) => (
                  <option key={account.bank_account_id} value={account.bank_account_code}>
                    {account.bank_account_code} - {account.bank_account_name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Currency</span>
              <select
                onChange={(event) => onCashPositionFilterChange("currency", event.target.value)}
                value={cashPositionFilters.currency}
              >
                <option value="">All</option>
                {vendorCurrencies.map((currency) => (
                  <option key={currency} value={currency}>
                    {currency}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Type</span>
              <select
                onChange={(event) => onCashPositionFilterChange("account_type", event.target.value)}
                value={cashPositionFilters.account_type}
              >
                <option value="">All</option>
                {bankAccountTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Status</span>
              <select
                onChange={(event) => onCashPositionFilterChange("status", event.target.value)}
                value={cashPositionFilters.status}
              >
                <option value="">Active default</option>
                {bankAccountStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="checkbox-field">
              <input
                checked={cashPositionFilters.include_inactive}
                onChange={(event) => onCashPositionFilterChange("include_inactive", event.target.checked)}
                type="checkbox"
              />
              <span>Inactive</span>
            </label>
            <label className="checkbox-field">
              <input
                checked={cashPositionFilters.include_zero_balance}
                onChange={(event) => onCashPositionFilterChange("include_zero_balance", event.target.checked)}
                type="checkbox"
              />
              <span>Zero balances</span>
            </label>
          </div>

          {cashPositionError && <ValidationErrors errors={[{ field: "cash_position", code: "load_failed", message: cashPositionError }]} />}

          <div className="status-strip compact" aria-label="Cash Position totals">
            <Metric label="Opening" value={formatMoney(cashPositionReport.total_opening_balance)} tone="teal" />
            <Metric label="Inflows" value={formatMoney(cashPositionReport.total_inflows)} tone="green" />
            <Metric label="Outflows" value={formatMoney(cashPositionReport.total_outflows)} tone="amber" />
            <Metric label="Net activity" value={formatMoney(cashPositionReport.total_net_activity)} tone="violet" />
            <Metric label="Cash balance" value={formatMoney(cashPositionReport.total_cash_balance)} tone="green" />
          </div>

          {cashPositionReport.rows?.length ? (
            <CashPositionTable rows={cashPositionReport.rows} />
          ) : (
            <div className="empty-state tall">
              No cash position rows match the current filters. Active bank accounts with opening balance or Posted ledger activity will appear here.
            </div>
          )}
          <div className="status-detail">
            <strong>Bank Reconciliation Status below compares this book cash to submitted bank statement balances and unmatched activity.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Bank Statements" meta={bankStatementLoading ? "loading" : `${bankStatements.length} statements`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Enter controlled bank statement headers and lines for manual reconciliation. Submitted statements become eligible for reconciliation matching.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={bankStatementBusy} onClick={onRefreshBankStatements} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={bankStatementBusy || activeBankCount === 0}
                onClick={onCreateBankStatement}
                type="button"
              >
                <ClipboardList size={16} />
                <span>Create Statement</span>
              </button>
            </div>
          </div>

          {bankStatementErrors.length > 0 && !bankStatementModal && <ValidationErrors errors={bankStatementErrors} />}

          {sortedBankStatements.length ? (
            <BankStatementsTable
              busy={bankStatementBusy}
              statements={sortedBankStatements}
              onAction={onBankStatementAction}
              onEdit={onEditBankStatement}
            />
          ) : (
            <div className="empty-state tall">
              No bank statements exist yet. Create and submit a statement before starting Bank Reconciliation.
            </div>
          )}
        </Panel>

        <Panel title="Statement Controls" meta="manual intake">
          <ReadinessCards
            cards={[
              ["Draft", "Editable", "Draft statements may be updated before submission."],
              ["Submitted", "Locked", "Submitted statements are eligible for reconciliation and no longer editable."],
              ["External Feeds", "Future", "Imported bank feeds remain outside this sprint."],
            ]}
          />
          <div className="status-detail">
            <strong>{formatNumber(submittedStatementCount)} submitted statements are available for reconciliation.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Bank Reconciliations" meta={bankReconciliationLoading ? "loading" : `${bankReconciliations.length} reconciliations`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Match Submitted bank statement lines to Posted Unreconciled cash ledger entries, then submit, approve, and post reconciliation evidence.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={bankReconciliationBusy} onClick={onRefreshBankReconciliations} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={bankReconciliationBusy || submittedStatementCount === 0}
                onClick={onCreateBankReconciliation}
                type="button"
              >
                <ShieldCheck size={16} />
                <span>Create Reconciliation</span>
              </button>
            </div>
          </div>

          {bankReconciliationErrors.length > 0 && !bankReconciliationModal && <ValidationErrors errors={bankReconciliationErrors} />}

          {sortedBankReconciliations.length ? (
            <BankReconciliationsTable
              busy={bankReconciliationBusy}
              reconciliations={sortedBankReconciliations}
              onAction={onBankReconciliationAction}
              onEdit={onEditBankReconciliation}
              onMatch={onBankReconciliationMatch}
            />
          ) : (
            <div className="empty-state tall">
              No bank reconciliations exist yet. Create one from a Submitted statement to preview exact matches and commit evidence.
            </div>
          )}
        </Panel>

        <Panel title="Reconciliation Controls" meta="cash close">
          <ReadinessCards
            cards={[
              ["Matching", "Controlled", "Match commits update statement lines but leave cash ledger entries Unreconciled until posting."],
              ["Approval", "Required", "Posting requires an Approved reconciliation with zero difference."],
              ["Reopen", "Supported", "Posted reconciliations can be reopened with a reason when safe reversal is needed."],
            ]}
          />
          <div className="status-detail">
            <strong>{formatNumber(pendingReconciliationCount)} reconciliations are still open for close review.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Bank Reconciliation Status" meta={bankReconciliationStatusLoading ? "loading" : `${bankReconciliationStatusReport.account_count ?? 0} accounts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Read-only reconciliation status compares book cash, latest Submitted bank statement balance, unmatched statement lines, and Posted Unreconciled ledger activity.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={bankReconciliationStatusLoading} onClick={onBankReconciliationStatusReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={bankReconciliationStatusLoading} onClick={onBankReconciliationStatusRefresh} type="button">
                <ClipboardCheck size={16} />
                <span>Run Status</span>
              </button>
            </div>
          </div>

          <div className="filter-bar">
            <label>
              <span>As of</span>
              <input
                onChange={(event) => onBankReconciliationStatusFilterChange("as_of_date", event.target.value)}
                type="date"
                value={bankReconciliationStatusFilters.as_of_date}
              />
            </label>
            <label>
              <span>Bank</span>
              <select
                onChange={(event) => onBankReconciliationStatusFilterChange("bank_account_code", event.target.value)}
                value={bankReconciliationStatusFilters.bank_account_code}
              >
                <option value="">All banks</option>
                {bankAccounts.map((account) => (
                  <option key={account.bank_account_id} value={account.bank_account_code}>
                    {account.bank_account_code} - {account.bank_account_name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Status</span>
              <select
                onChange={(event) => onBankReconciliationStatusFilterChange("status", event.target.value)}
                value={bankReconciliationStatusFilters.status}
              >
                <option value="">All</option>
                {bankReconciliationStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="checkbox-field">
              <input
                checked={bankReconciliationStatusFilters.include_zero_activity}
                onChange={(event) => onBankReconciliationStatusFilterChange("include_zero_activity", event.target.checked)}
                type="checkbox"
              />
              <span>Zero activity</span>
            </label>
          </div>

          {bankReconciliationStatusError && <ValidationErrors errors={[{ field: "bank_reconciliation_status", code: "load_failed", message: bankReconciliationStatusError }]} />}

          <div className="status-strip compact" aria-label="Bank Reconciliation Status totals">
            <Metric label="Book balance" value={formatMoney(bankReconciliationStatusReport.total_book_balance)} tone="green" />
            <Metric label="Statement balance" value={formatMoney(bankReconciliationStatusReport.total_statement_balance)} tone="teal" />
            <Metric label="Difference" value={formatMoney(bankReconciliationStatusReport.total_reconciliation_difference)} tone={Number(bankReconciliationStatusReport.total_reconciliation_difference || 0) === 0 ? "green" : "red"} />
            <Metric label="Reconciled" value={formatNumber(bankReconciliationStatusReport.reconciled_account_count)} tone="green" />
            <Metric label="Unreconciled" value={formatNumber(bankReconciliationStatusReport.unreconciled_account_count)} tone="amber" />
          </div>

          {bankReconciliationStatusReport.rows?.length ? (
            <BankReconciliationStatusTable rows={bankReconciliationStatusReport.rows} />
          ) : (
            <div className="empty-state tall">
              No reconciliation status rows match the current filters. Active bank accounts with statement or cash activity will appear here.
            </div>
          )}
        </Panel>
      </section>

      {bankAccountModal && (
        <BankAccountModal
          accounts={accounts}
          busy={bankAccountBusy}
          errors={bankAccountErrors}
          form={bankAccountForm}
          modal={bankAccountModal}
          onClose={onCloseBankAccountModal}
          onCommit={onCommitBankAccount}
          onFormChange={onBankAccountFormChange}
          onPreview={onPreviewBankAccount}
          preview={bankAccountPreview}
        />
      )}
      {cashLedgerEntryModal && (
        <CashLedgerEntryModal
          accounts={accounts}
          bankAccounts={bankAccounts}
          busy={cashLedgerEntryBusy}
          errors={cashLedgerEntryErrors}
          fiscalPeriods={fiscalPeriods}
          form={cashLedgerEntryForm}
          modal={cashLedgerEntryModal}
          onClose={onCloseCashLedgerEntryModal}
          onCommit={onCommitCashLedgerEntry}
          onFormChange={onCashLedgerEntryFormChange}
          onPreview={onPreviewCashLedgerEntry}
          preview={cashLedgerEntryPreview}
        />
      )}
      {bankStatementModal && (
        <BankStatementModal
          bankAccounts={bankAccounts}
          busy={bankStatementBusy}
          errors={bankStatementErrors}
          form={bankStatementForm}
          modal={bankStatementModal}
          onClose={onCloseBankStatementModal}
          onCommit={onCommitBankStatement}
          onFormChange={onBankStatementFormChange}
          onLineAdd={onBankStatementLineAdd}
          onLineChange={onBankStatementLineChange}
          onLineRemove={onBankStatementLineRemove}
          onPreview={onPreviewBankStatement}
          preview={bankStatementPreview}
        />
      )}
      {bankReconciliationModal && (
        <BankReconciliationModal
          bankAccounts={bankAccounts}
          bankStatements={bankStatements}
          busy={bankReconciliationBusy}
          cashLedgerEntries={cashLedgerEntries}
          errors={bankReconciliationErrors}
          form={bankReconciliationForm}
          modal={bankReconciliationModal}
          onClose={onCloseBankReconciliationModal}
          onCommit={onCommitBankReconciliation}
          onFormChange={onBankReconciliationFormChange}
          onMatchAdd={onBankReconciliationMatchAdd}
          onMatchChange={onBankReconciliationMatchChange}
          onMatchRemove={onBankReconciliationMatchRemove}
          onPreview={onPreviewBankReconciliation}
          preview={bankReconciliationPreview}
        />
      )}
    </>
  );
}

function BankAccountsTable({ bankAccounts, busy, onEdit, onStatusChange }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Code</th>
            <th>Name</th>
            <th>Bank</th>
            <th>Type</th>
            <th>Currency</th>
            <th>GL account</th>
            <th>Balance</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {bankAccounts.map((account) => (
            <tr key={account.bank_account_id}>
              <td>{account.bank_account_code}</td>
              <td>{account.bank_account_name}</td>
              <td>{account.bank_name || "Petty cash"}</td>
              <td>{account.account_type}</td>
              <td>{account.currency}</td>
              <td>{account.gl_account_code || "Not mapped"}</td>
              <td>{formatMoney(account.current_balance)}</td>
              <td>
                <StatusBadge status={account.status} />
              </td>
              <td>{account.updated_at || account.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || account.status === "Closed"}
                    onClick={() => onEdit(account)}
                    title="Edit bank account"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {bankAccountActionsFor(account).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(account, status)}
                      title={label}
                      type="button"
                    >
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

function bankAccountActionsFor(account) {
  if (account.status === "Draft") {
    return [
      { status: "Active", label: "Activate bank account", icon: Play },
      { status: "Inactive", label: "Inactivate bank account", icon: Lock },
      { status: "Closed", label: "Close bank account", icon: Archive },
    ];
  }
  if (account.status === "Active") {
    return [
      { status: "Inactive", label: "Inactivate bank account", icon: Lock },
      { status: "Closed", label: "Close bank account", icon: Archive },
    ];
  }
  if (account.status === "Inactive") {
    return [
      { status: "Active", label: "Reactivate bank account", icon: Unlock },
      { status: "Closed", label: "Close bank account", icon: Archive },
    ];
  }
  return [];
}

function CashLedgerEntriesTable({ busy, entries, onAction }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Entry</th>
            <th>Bank</th>
            <th>Date</th>
            <th>Type</th>
            <th>Direction</th>
            <th>Amount</th>
            <th>Period</th>
            <th>Reconciled</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => (
            <tr key={entry.cash_ledger_entry_id}>
              <td>{entry.cash_entry_number}</td>
              <td>
                <div className="stacked-cell">
                  <span>{entry.bank_account_code}</span>
                  <small>{entry.bank_account_name || entry.bank_account_id}</small>
                </div>
              </td>
              <td>{entry.posting_date || entry.transaction_date}</td>
              <td>{entry.transaction_type}</td>
              <td>{entry.direction}</td>
              <td>{formatMoney(entry.amount)}</td>
              <td>{entry.period_id || "Not posted"}</td>
              <td>{entry.reconciled_status}</td>
              <td>
                <StatusBadge status={entry.status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || entry.status !== "Draft"}
                    onClick={() => onAction(entry, "post")}
                    title="Post cash ledger entry"
                    type="button"
                  >
                    <Play size={15} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={busy || entry.status !== "Posted"}
                    onClick={() => onAction(entry, "void")}
                    title="Void posted cash ledger entry"
                    type="button"
                  >
                    <Archive size={15} />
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

function CashPositionTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Bank</th>
            <th>Type</th>
            <th>Currency</th>
            <th>Opening</th>
            <th>Inflows</th>
            <th>Outflows</th>
            <th>Net</th>
            <th>Cash balance</th>
            <th>Unreconciled</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.bank_account_id}>
              <td>
                <div className="stacked-cell">
                  <span>{row.bank_account_code}</span>
                  <small>{row.bank_account_name}</small>
                </div>
              </td>
              <td>{row.account_type}</td>
              <td>{row.currency}</td>
              <td>{formatMoney(row.opening_balance)}</td>
              <td>{formatMoney(row.inflow_amount)}</td>
              <td>{formatMoney(row.outflow_amount)}</td>
              <td>{formatMoney(row.net_activity)}</td>
              <td>{formatMoney(row.cash_balance)}</td>
              <td>{formatNumber(row.unreconciled_activity_count)}</td>
              <td>
                <StatusBadge status={row.status} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function AccountsReceivablePage({
  accounts,
  arInvoiceBusy,
  arInvoiceErrors,
  arInvoiceForm,
  arInvoiceLoading,
  arInvoiceModal,
  arInvoicePreview,
  arInvoices,
  busy,
  cashReceiptBusy,
  cashReceiptErrors,
  cashReceiptForm,
  cashReceiptLoading,
  cashReceiptModal,
  cashReceiptPreview,
  cashReceipts,
  customers,
  eligibleCashReceiptInvoices,
  errors,
  fiscalPeriods,
  form,
  loading,
  modal,
  onAddArInvoiceLine,
  onAddCashReceiptApplication,
  onArInvoiceAction,
  onArInvoiceFormChange,
  onArInvoiceLineChange,
  onCashReceiptAction,
  onCashReceiptApplicationChange,
  onCashReceiptFormChange,
  onCloseArInvoiceModal,
  onCloseCashReceiptModal,
  onCloseModal,
  onCommit,
  onCommitArInvoice,
  onCommitCashReceipt,
  onCreate,
  onCreateArInvoice,
  onCreateCashReceipt,
  onEdit,
  onEditArInvoice,
  onEditCashReceipt,
  onFormChange,
  onPreview,
  onPreviewArInvoice,
  onPreviewCashReceipt,
  onOpenFinancialClose,
  onOpenArReports,
  onOpenCashManagement,
  onRefresh,
  onRefreshArInvoices,
  onRefreshCashReceipts,
  onRemoveArInvoiceLine,
  onRemoveCashReceiptApplication,
  onStatusChange,
  preview,
}) {
  const sortedCustomers = [...customers].sort((left, right) =>
    String(left.customer_number).localeCompare(String(right.customer_number)),
  );
  const sortedInvoices = [...arInvoices].sort((left, right) =>
    String(right.invoice_date).localeCompare(String(left.invoice_date)) ||
    String(right.invoice_number).localeCompare(String(left.invoice_number)),
  );
  const sortedCashReceipts = [...cashReceipts].sort((left, right) =>
    String(right.receipt_date).localeCompare(String(left.receipt_date)) ||
    String(right.receipt_number).localeCompare(String(left.receipt_number)),
  );
  const activeCount = customers.filter((customer) => customer.status === "Active").length;
  const creditHoldCount = customers.filter((customer) => customer.status === "Credit Hold").length;
  const blockedCount = customers.filter((customer) => customer.status === "Blocked").length;
  const invoiceEligibleCount = customers.filter((customer) => customer.invoice_eligible).length;
  const totalCreditLimit = customers.reduce((total, customer) => total + Number(customer.credit_limit || 0), 0);
  const pendingApprovalCount = arInvoices.filter((invoice) => invoice.status === "Pending Approval").length;
  const approvedCount = arInvoices.filter((invoice) => invoice.status === "Approved").length;
  const postedOpenAmount = arInvoices
    .filter((invoice) => invoice.status === "Posted" && invoice.payment_status !== "Paid")
    .reduce((total, invoice) => total + Number(invoice.open_amount || 0), 0);
  const postedCashAmount = cashReceipts
    .filter((receipt) => receipt.status === "Posted")
    .reduce((total, receipt) => total + Number(receipt.receipt_amount || 0), 0);
  const unappliedCashAmount = cashReceipts
    .filter((receipt) => receipt.status === "Posted")
    .reduce((total, receipt) => total + Number(receipt.unapplied_amount || 0), 0);
  const draftCashCount = cashReceipts.filter((receipt) => receipt.status === "Draft").length;

  return (
    <>
      <section className="status-strip compact" aria-label="Accounts Receivable Customer Management status">
        <Metric label="Customers" value={formatNumber(customers.length)} tone="teal" />
        <Metric label="Active" value={formatNumber(activeCount)} tone="green" />
        <Metric label="Invoice eligible" value={formatNumber(invoiceEligibleCount)} tone="green" />
        <Metric label="Credit hold" value={formatNumber(creditHoldCount)} tone="amber" />
        <Metric label="Blocked" value={formatNumber(blockedCount)} tone="red" />
        <Metric label="Credit limit" value={formatMoney(totalCreditLimit)} tone="violet" />
        <Metric label="AR invoices" value={formatNumber(arInvoices.length)} tone="teal" />
        <Metric label="Pending approval" value={formatNumber(pendingApprovalCount)} tone="amber" />
        <Metric label="Approved" value={formatNumber(approvedCount)} tone="green" />
        <Metric label="Open AR" value={formatMoney(postedOpenAmount)} tone="violet" />
        <Metric label="Cash receipts" value={formatNumber(cashReceipts.length)} tone="teal" />
        <Metric label="Posted cash" value={formatMoney(postedCashAmount)} tone="green" />
        <Metric label="Unapplied cash" value={formatMoney(unappliedCashAmount)} tone="amber" />
      </section>

      <section className="content-grid">
        <Panel title="Customer Management" meta={loading ? "loading" : `${customers.length} customers`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Govern customer master data with non-mutating previews, confirmed commits, invoice eligibility controls, credit holds, and Accounts Receivable audit events.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={busy} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={busy} onClick={onCreate} type="button">
                <Plus size={16} />
                <span>Create Customer</span>
              </button>
            </div>
          </div>

          {errors.length > 0 && !modal && <ValidationErrors errors={errors} />}

          {sortedCustomers.length ? (
            <CustomersTable
              busy={busy}
              customers={sortedCustomers}
              onEdit={onEdit}
              onStatusChange={onStatusChange}
            />
          ) : (
            <div className="empty-state tall">
              No Accounts Receivable customers exist yet. Create a customer before AR invoices, cash receipts, and AR aging are activated.
            </div>
          )}
        </Panel>

        <Panel title="Customer Governance" meta="ERP-07 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Customer create, edit, and status changes validate before writing CSV data."],
              ["Commit", "Confirmed", "Commit actions send X-Confirm-Generation: true before persistence."],
              ["Eligibility", "Active only", "Future AR invoice workflows can transact only with Active customers."],
              ["Credit Hold", "Controlled", "Credit Hold customers are visible and blocked from future invoice posting without override."],
            ]}
          />
          <div className="status-detail">
            <strong>Inactive customer reactivation remains a future explicit workflow.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="AR Invoices" meta={arInvoiceLoading ? "loading" : `${arInvoices.length} invoices`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Create customer invoices, preview accounting, route approval, post receivables, and feed AR reports.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={arInvoiceBusy} onClick={onRefreshArInvoices} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={arInvoiceBusy || invoiceEligibleCount === 0}
                onClick={onCreateArInvoice}
                type="button"
              >
                <CircleDollarSign size={16} />
                <span>Create AR Invoice</span>
              </button>
            </div>
          </div>

          {arInvoiceErrors.length > 0 && !arInvoiceModal && <ValidationErrors errors={arInvoiceErrors} />}

          {sortedInvoices.length ? (
            <ArInvoicesTable
              busy={arInvoiceBusy}
              invoices={sortedInvoices}
              onAction={onArInvoiceAction}
              onEdit={onEditArInvoice}
            />
          ) : (
            <div className="empty-state tall">
              No AR invoices exist yet. Create an invoice for an Active customer, then submit, approve, and post it into open receivables.
            </div>
          )}
        </Panel>

        <Panel title="Invoice Controls" meta="ERP-07 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, submit, approve, reject, post, and void actions validate before writing."],
              ["Credit", "Controlled", "Credit Hold customers block posting unless an override and reason are supplied."],
              ["Posting", "Open period", "Posting requires an Open fiscal period and exposes open amount for cash application."],
              ["Accounting", "Previewed", "Debit AR and credit revenue, tax, shipping, and discount distributions persist for future reporting."],
            ]}
          />
          <div className="status-detail">
            <strong>AR Aging and Customer Balance reports are available in Financial Reporting.</strong>
            <button className="control-button compact" onClick={onOpenArReports} type="button">
              <ClipboardList size={16} />
              <span>Open AR Reports</span>
            </button>
            <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
              <ClipboardCheck size={16} />
              <span>Open Close Dashboard</span>
            </button>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Cash Receipts" meta={cashReceiptLoading ? "loading" : `${cashReceipts.length} receipts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Record customer cash, apply it to Posted invoices, preview balances, post receipts, and void with reversal.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cashReceiptBusy} onClick={onRefreshCashReceipts} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={cashReceiptBusy || activeCount === 0}
                onClick={onCreateCashReceipt}
                type="button"
              >
                <CircleDollarSign size={16} />
                <span>Create Cash Receipt</span>
              </button>
            </div>
          </div>

          {cashReceiptErrors.length > 0 && !cashReceiptModal && <ValidationErrors errors={cashReceiptErrors} />}

          {sortedCashReceipts.length ? (
            <CashReceiptsTable
              busy={cashReceiptBusy}
              cashReceipts={sortedCashReceipts}
              onAction={onCashReceiptAction}
              onEdit={onEditCashReceipt}
            />
          ) : (
            <div className="empty-state tall">
              No cash receipts exist yet. Create a receipt for an Active customer, optionally apply it to eligible Posted invoices, then preview and post it.
            </div>
          )}
        </Panel>

        <Panel title="Receipt Controls" meta="ERP-07 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, apply, post, and void actions validate before writing."],
              ["Application", "Invoice-safe", "Draft receipts do not touch invoices; Posted receipts reduce open AR balances."],
              ["Unapplied", "Supported", "Receipts can retain unapplied cash when cash exceeds applied invoice amounts."],
              ["Reversal", "Controlled", "Void restores invoice balances when no later balance changes make reversal unsafe."],
            ]}
          />
          <div className="status-detail">
            <strong>{formatNumber(draftCashCount)} draft cash receipts are waiting for preview and post.</strong>
            <button className="control-button compact" onClick={onOpenCashManagement} type="button">
              <CircleDollarSign size={16} />
              <span>Open Cash Management</span>
            </button>
          </div>
        </Panel>
      </section>

      {modal && (
        <CustomerModal
          busy={busy}
          errors={errors}
          form={form}
          modal={modal}
          onClose={onCloseModal}
          onCommit={onCommit}
          onFormChange={onFormChange}
          onPreview={onPreview}
          preview={preview}
        />
      )}
      {arInvoiceModal && (
        <ArInvoiceModal
          accounts={accounts}
          busy={arInvoiceBusy}
          customers={customers}
          errors={arInvoiceErrors}
          fiscalPeriods={fiscalPeriods}
          form={arInvoiceForm}
          modal={arInvoiceModal}
          onAddLine={onAddArInvoiceLine}
          onClose={onCloseArInvoiceModal}
          onCommit={onCommitArInvoice}
          onFormChange={onArInvoiceFormChange}
          onLineChange={onArInvoiceLineChange}
          onPreview={onPreviewArInvoice}
          onRemoveLine={onRemoveArInvoiceLine}
          preview={arInvoicePreview}
        />
      )}
      {cashReceiptModal && (
        <CashReceiptModal
          busy={cashReceiptBusy}
          customers={customers}
          eligibleInvoices={eligibleCashReceiptInvoices}
          errors={cashReceiptErrors}
          fiscalPeriods={fiscalPeriods}
          form={cashReceiptForm}
          modal={cashReceiptModal}
          onAddApplication={onAddCashReceiptApplication}
          onApplicationChange={onCashReceiptApplicationChange}
          onClose={onCloseCashReceiptModal}
          onCommit={onCommitCashReceipt}
          onFormChange={onCashReceiptFormChange}
          onPreview={onPreviewCashReceipt}
          onRemoveApplication={onRemoveCashReceiptApplication}
          preview={cashReceiptPreview}
        />
      )}
    </>
  );
}

function AccountsPayablePage({
  accounts,
  apInvoiceBusy,
  apInvoiceErrors,
  apInvoiceForm,
  apInvoiceLoading,
  apInvoiceModal,
  apInvoicePreview,
  apInvoices,
  busy,
  eligiblePaymentInvoices,
  errors,
  fiscalPeriods,
  form,
  loading,
  modal,
  onAddApInvoiceLine,
  onAddPaymentRunLine,
  onApInvoiceAction,
  onApInvoiceFormChange,
  onApInvoiceLineChange,
  onCloseModal,
  onCloseApInvoiceModal,
  onClosePaymentRunModal,
  onCommit,
  onCommitApInvoice,
  onCommitPaymentRun,
  onCreate,
  onCreateApInvoice,
  onCreatePaymentRun,
  onEdit,
  onEditApInvoice,
  onEditPaymentRun,
  onFormChange,
  onOpenFinancialClose,
  onOpenApReports,
  onOpenCashManagement,
  onPaymentRunAction,
  onPaymentRunFormChange,
  onPaymentRunLineChange,
  onPreview,
  onPreviewApInvoice,
  onPreviewPaymentRun,
  onRefresh,
  onRefreshApInvoices,
  onRefreshPaymentRuns,
  onRemoveApInvoiceLine,
  onRemovePaymentRunLine,
  onStatusChange,
  orders,
  paymentRunBusy,
  paymentRunErrors,
  paymentRunForm,
  paymentRunLoading,
  paymentRunModal,
  paymentRunPreview,
  paymentRuns,
  preview,
  receipts,
  vendors,
}) {
  const sortedVendors = [...vendors].sort((left, right) =>
    String(left.vendor_number).localeCompare(String(right.vendor_number)),
  );
  const sortedInvoices = [...apInvoices].sort((left, right) =>
    String(right.invoice_date).localeCompare(String(left.invoice_date)) ||
    String(right.invoice_number).localeCompare(String(left.invoice_number)),
  );
  const sortedPaymentRuns = [...paymentRuns].sort((left, right) =>
    String(right.payment_date).localeCompare(String(left.payment_date)) ||
    String(right.payment_run_number).localeCompare(String(left.payment_run_number)),
  );
  const activeCount = vendors.filter((vendor) => vendor.status === "Active").length;
  const onHoldCount = vendors.filter((vendor) => vendor.status === "On Hold").length;
  const blockedCount = vendors.filter((vendor) => vendor.status === "Blocked").length;
  const pendingApprovalCount = apInvoices.filter((invoice) => invoice.status === "Pending Approval").length;
  const matchExceptionCount = apInvoices.filter((invoice) => invoice.match_status === "Match Exception").length;
  const scheduledRunCount = paymentRuns.filter((run) => run.status === "Scheduled").length;
  const eligiblePaymentAmount = eligiblePaymentInvoices.reduce(
    (total, invoice) => total + Number(invoice.open_amount || invoice.total_amount || 0),
    0,
  );
  const postedOpenAmount = apInvoices
    .filter((invoice) => invoice.status === "Posted" && invoice.payment_status !== "Paid")
    .reduce((total, invoice) => total + Number(invoice.total_amount || 0), 0);
  const matchingEligibleOrders = orders.filter((order) => order.invoice_matching_eligible);

  return (
    <>
      <section className="status-strip compact" aria-label="Accounts Payable Vendor Management status">
        <Metric label="Vendors" value={formatNumber(vendors.length)} tone="teal" />
        <Metric label="Active" value={formatNumber(activeCount)} tone="green" />
        <Metric label="On hold" value={formatNumber(onHoldCount)} tone="amber" />
        <Metric label="Blocked" value={formatNumber(blockedCount)} tone="red" />
        <Metric label="AP invoices" value={formatNumber(apInvoices.length)} tone="teal" />
        <Metric label="Pending approval" value={formatNumber(pendingApprovalCount)} tone="amber" />
        <Metric label="Match exceptions" value={formatNumber(matchExceptionCount)} tone="red" />
        <Metric label="Open liability" value={formatMoney(postedOpenAmount)} tone="violet" />
        <Metric label="Payment runs" value={formatNumber(paymentRuns.length)} tone="teal" />
        <Metric label="Pay eligible" value={formatMoney(eligiblePaymentAmount)} tone="green" />
        <Metric label="Scheduled runs" value={formatNumber(scheduledRunCount)} tone="amber" />
      </section>

      <section className="content-grid">
        <Panel title="Vendor Management" meta={loading ? "loading" : `${vendors.length} vendors`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Govern supplier master data with non-mutating previews, confirmed commits, Active-only transaction eligibility, and Accounts Payable audit events.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={busy} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={busy} onClick={onCreate} type="button">
                <Plus size={16} />
                <span>Create Vendor</span>
              </button>
            </div>
          </div>

          {errors.length > 0 && !modal && <ValidationErrors errors={errors} />}

          {sortedVendors.length ? (
            <VendorsTable
              busy={busy}
              onEdit={onEdit}
              onStatusChange={onStatusChange}
              vendors={sortedVendors}
            />
          ) : (
            <div className="empty-state tall">
              No Accounts Payable vendors exist yet. Create the first vendor before AP invoice and procurement workflows are activated.
            </div>
          )}
        </Panel>

        <Panel title="Vendor Governance" meta="ERP-04 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Vendor create, edit, and status changes validate before writing CSV data."],
              ["Commit", "Confirmed", "Commit actions send X-Confirm-Generation: true before persistence."],
              ["Eligibility", "Active only", "AP invoice and PO workflows can transact only with Active vendors."],
              ["Audit", "Appending", "Each vendor commit appends an Accounts Payable workflow operation event."],
            ]}
          />
          <div className="status-detail">
            <strong>Inactive vendor reactivation remains a future explicit workflow.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="AP Invoices" meta={apInvoiceLoading ? "loading" : `${apInvoices.length} invoices`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Enter supplier invoices, preview PO/receipt matching, route approvals, post liabilities, and feed Payment Runs.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={apInvoiceBusy} onClick={onRefreshApInvoices} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={apInvoiceBusy || activeCount === 0}
                onClick={onCreateApInvoice}
                type="button"
              >
                <CircleDollarSign size={16} />
                <span>Create AP Invoice</span>
              </button>
            </div>
          </div>

          {apInvoiceErrors.length > 0 && !apInvoiceModal && <ValidationErrors errors={apInvoiceErrors} />}

          {sortedInvoices.length ? (
            <ApInvoicesTable
              busy={apInvoiceBusy}
              invoices={sortedInvoices}
              onAction={onApInvoiceAction}
              onEdit={onEditApInvoice}
            />
          ) : (
            <div className="empty-state tall">
              No AP invoices exist yet. Create a Non-PO invoice or match a supplier invoice to a received purchase order.
            </div>
          )}
        </Panel>

        <Panel title="Invoice Controls" meta="ERP-05 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, match, submit, approve, reject, post, and void actions validate before writing."],
              ["Matching", "Receipt backed", "PO-backed invoices compare vendor, PO line, received quantity, uninvoiced quantity, and price."],
              ["Posting", "Controlled", "Posting requires an open fiscal period and keeps GL journal automation as a near-term follow-up."],
              ["Payment", "Active", "Posted, unheld, unpaid invoices can be selected by Payment Runs."],
            ]}
          />
          <div className="status-detail">
            <strong>AP Aging and Vendor Balance reports are available in Financial Reporting.</strong>
            <button className="control-button compact" onClick={onOpenApReports} type="button">
              <ClipboardList size={16} />
              <span>Open AP Reports</span>
            </button>
            <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
              <ClipboardCheck size={16} />
              <span>Open Close Dashboard</span>
            </button>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Payment Runs" meta={paymentRunLoading ? "loading" : `${paymentRuns.length} runs`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Batch posted AP invoices, preview cash impact, route approval, schedule payments, and mark paid.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={paymentRunBusy} onClick={onRefreshPaymentRuns} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={paymentRunBusy || eligiblePaymentInvoices.length === 0}
                onClick={onCreatePaymentRun}
                type="button"
              >
                <CircleDollarSign size={16} />
                <span>Create Payment Run</span>
              </button>
            </div>
          </div>

          {paymentRunErrors.length > 0 && !paymentRunModal && <ValidationErrors errors={paymentRunErrors} />}

          {sortedPaymentRuns.length ? (
            <PaymentRunsTable
              busy={paymentRunBusy}
              onAction={onPaymentRunAction}
              onEdit={onEditPaymentRun}
              paymentRuns={sortedPaymentRuns}
            />
          ) : (
            <div className="empty-state tall">
              No payment runs exist yet. Post AP invoices, then create a controlled payment batch from eligible unpaid obligations.
            </div>
          )}
        </Panel>

        <Panel title="Payment Controls" meta="ERP-05 active">
          <ReadinessCards
            cards={[
              ["Eligibility", "Active", "Only Posted, unpaid, unheld invoices with Active vendors can be selected."],
              ["Approval", "Controlled", "Draft payment runs submit to approval before scheduling."],
              ["Scheduling", "Status update", "Scheduled runs set invoice payment status to Payment Scheduled."],
              ["Paid", "Reference required", "Paid commits require a payment reference and set invoices to Paid."],
            ]}
          />
          <div className="status-detail">
            <strong>Payment reversal remains a future integration; Cash Management now hosts bank accounts and cash position.</strong>
            <button className="control-button compact" onClick={onOpenCashManagement} type="button">
              <CircleDollarSign size={16} />
              <span>Open Cash Management</span>
            </button>
          </div>
        </Panel>
      </section>

      {modal && (
        <VendorModal
          busy={busy}
          errors={errors}
          form={form}
          modal={modal}
          onClose={onCloseModal}
          onCommit={onCommit}
          onFormChange={onFormChange}
          onPreview={onPreview}
          preview={preview}
        />
      )}
      {apInvoiceModal && (
        <ApInvoiceModal
          accounts={accounts}
          busy={apInvoiceBusy}
          errors={apInvoiceErrors}
          fiscalPeriods={fiscalPeriods}
          form={apInvoiceForm}
          matchingEligibleOrders={matchingEligibleOrders}
          modal={apInvoiceModal}
          onAddLine={onAddApInvoiceLine}
          onClose={onCloseApInvoiceModal}
          onCommit={onCommitApInvoice}
          onFormChange={onApInvoiceFormChange}
          onLineChange={onApInvoiceLineChange}
          onPreview={onPreviewApInvoice}
          onRemoveLine={onRemoveApInvoiceLine}
          preview={apInvoicePreview}
          receipts={receipts}
          vendors={vendors}
        />
      )}
      {paymentRunModal && (
        <PaymentRunModal
          busy={paymentRunBusy}
          eligibleInvoices={eligiblePaymentInvoices}
          errors={paymentRunErrors}
          form={paymentRunForm}
          modal={paymentRunModal}
          onAddLine={onAddPaymentRunLine}
          onClose={onClosePaymentRunModal}
          onCommit={onCommitPaymentRun}
          onFormChange={onPaymentRunFormChange}
          onLineChange={onPaymentRunLineChange}
          onPreview={onPreviewPaymentRun}
          onRemoveLine={onRemovePaymentRunLine}
          preview={paymentRunPreview}
        />
      )}
    </>
  );
}

function PaymentRunsTable({ busy, onAction, onEdit, paymentRuns }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Run</th>
            <th>Date</th>
            <th>Method</th>
            <th>Invoices</th>
            <th>Amount</th>
            <th>Reference</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {paymentRuns.map((run) => (
            <tr key={run.payment_run_id}>
              <td>
                <div className="stacked-cell">
                  <span>{run.payment_run_number}</span>
                  <small>{run.payment_run_id}</small>
                </div>
              </td>
              <td>{run.payment_date}</td>
              <td>{run.payment_method}</td>
              <td>{formatNumber(run.total_invoice_count)}</td>
              <td>{formatMoney(run.total_payment_amount)}</td>
              <td>{run.payment_reference || "Not set"}</td>
              <td>
                <StatusBadge status={run.status} />
              </td>
              <td>{run.updated_at || run.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || run.status !== "Draft"}
                    onClick={() => onEdit(run)}
                    title="Edit draft payment run"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {paymentRunActionsFor(run).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(run, action, status)}
                      title={label}
                      type="button"
                    >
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

function paymentRunActionsFor(run) {
  if (run.status === "Draft") {
    return [
      { action: "submit", status: "Pending Approval", label: "Submit payment run", icon: Play },
      { action: "cancel", status: "Canceled", label: "Cancel draft payment run", icon: Archive },
    ];
  }
  if (run.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve payment run", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject payment run", icon: Ban },
    ];
  }
  if (run.status === "Approved") {
    return [
      { action: "schedule", status: "Scheduled", label: "Schedule payment run", icon: ClipboardCheck },
      { action: "cancel", status: "Canceled", label: "Cancel approved payment run", icon: Archive },
    ];
  }
  if (run.status === "Scheduled") {
    return [
      { action: "paid", status: "Paid", label: "Mark payment run paid", icon: CircleDollarSign },
      { action: "void", status: "Voided", label: "Void scheduled payment run", icon: Archive },
    ];
  }
  if (run.status === "Rejected") {
    return [{ action: "cancel", status: "Canceled", label: "Cancel rejected payment run", icon: Archive }];
  }
  return [];
}

function paymentRunActionTitle(action) {
  const titles = {
    submit: "Submit Payment Run",
    approve: "Approve Payment Run",
    reject: "Reject Payment Run",
    schedule: "Schedule Payment Run",
    paid: "Mark Payment Run Paid",
    cancel: "Cancel Payment Run",
    void: "Void Payment Run",
  };
  return titles[action] ?? "Payment Run Action";
}

function InventoryPage({
  accounts,
  cycleCountBusy,
  cycleCountErrors,
  cycleCountForm,
  cycleCountLoading,
  cycleCountModal,
  cycleCountPreview,
  cycleCounts,
  itemBusy,
  itemErrors,
  itemForm,
  itemLoading,
  itemModal,
  itemPreview,
  items,
  onAddCycleCountLine,
  onAddInventoryTransactionLine,
  onCloseCycleCountModal,
  onCloseInventoryTransactionModal,
  onCloseItemModal,
  onCloseWarehouseModal,
  onCommitCycleCount,
  onCommitInventoryTransaction,
  onCommitItem,
  onCommitWarehouse,
  onCreateCycleCount,
  onCreateInventoryTransaction,
  onCreateItem,
  onCreateWarehouse,
  onCycleCountAction,
  onCycleCountFormChange,
  onCycleCountLineChange,
  onEditCycleCount,
  onEditInventoryTransaction,
  onEditItem,
  onEditWarehouse,
  onEnterCycleCountResults,
  onInventoryTransactionAction,
  onInventoryTransactionFormChange,
  onInventoryTransactionLineChange,
  onItemFormChange,
  onItemStatusChange,
  onOpenFinancialClose,
  onOpenInventoryValuation,
  onOpenSubledgerPosting,
  onPreviewCycleCount,
  onPreviewInventoryTransaction,
  onPreviewItem,
  onPreviewWarehouse,
  onRefreshCycleCounts,
  onRefreshInventoryTransactions,
  onRefreshItems,
  onRefreshStockBalances,
  onRefreshWarehouses,
  onRemoveCycleCountLine,
  onRemoveInventoryTransactionLine,
  onWarehouseFormChange,
  onWarehouseStatusChange,
  stockBalances,
  stockBalancesLoading,
  transactionBusy,
  transactionErrors,
  transactionForm,
  transactionLoading,
  transactionModal,
  transactionPreview,
  transactions,
  warehouseBusy,
  warehouseErrors,
  warehouseForm,
  warehouseLoading,
  warehouseModal,
  warehousePreview,
  warehouses,
}) {
  const sortedItems = [...items].sort((left, right) =>
    String(left.item_number).localeCompare(String(right.item_number)),
  );
  const sortedWarehouses = [...warehouses].sort((left, right) =>
    String(left.warehouse_code).localeCompare(String(right.warehouse_code)),
  );
  const sortedTransactions = [...transactions].sort((left, right) =>
    String(right.transaction_date).localeCompare(String(left.transaction_date)) ||
    String(right.transaction_number).localeCompare(String(left.transaction_number)),
  );
  const sortedCycleCounts = [...cycleCounts].sort((left, right) =>
    String(right.count_date).localeCompare(String(left.count_date)) ||
    String(right.count_number).localeCompare(String(left.count_number)),
  );
  const sortedBalances = [...stockBalances].sort((left, right) =>
    String(left.item_number).localeCompare(String(right.item_number)) ||
    String(left.warehouse_code).localeCompare(String(right.warehouse_code)),
  );
  const activeItems = items.filter((item) => item.status === "Active").length;
  const trackedItems = items.filter((item) => item.track_inventory).length;
  const activeWarehouses = warehouses.filter((warehouse) => warehouse.status === "Active").length;
  const negativeStockWarehouses = warehouses.filter((warehouse) => warehouse.allow_negative_stock).length;
  const postedTransactions = transactions.filter((transaction) => transaction.status === "Posted").length;
  const openCycleCounts = cycleCounts.filter((count) =>
    ["Draft", "Counting", "Pending Review", "Approved", "Rejected"].includes(count.status),
  ).length;
  const quantityOnHand = stockBalances.reduce((sum, balance) => sum + Number(balance.quantity_on_hand || 0), 0);

  return (
    <>
      <section className="status-strip compact" aria-label="Inventory item and warehouse status">
        <Metric label="Items" value={formatNumber(items.length)} tone="teal" />
        <Metric label="Active items" value={formatNumber(activeItems)} tone="green" />
        <Metric label="Tracked" value={formatNumber(trackedItems)} tone="violet" />
        <Metric label="Warehouses" value={formatNumber(warehouses.length)} tone="teal" />
        <Metric label="Active warehouses" value={formatNumber(activeWarehouses)} tone="green" />
        <Metric label="Posted txns" value={formatNumber(postedTransactions)} tone="green" />
        <Metric label="Open counts" value={formatNumber(openCycleCounts)} tone="violet" />
        <Metric label="Qty on hand" value={formatNumber(quantityOnHand)} tone="amber" />
      </section>

      <section className="content-grid">
        <Panel title="Inventory Transactions" meta={transactionLoading ? "loading" : `${transactions.length} transactions`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Create manual receipts, issues, transfers, and adjustments with previewed stock impact before posting to derived balances.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={transactionBusy} onClick={onRefreshInventoryTransactions} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={transactionBusy} onClick={onCreateInventoryTransaction} type="button">
                <Plus size={16} />
                <span>Create Transaction</span>
              </button>
            </div>
          </div>

          {transactionErrors.length > 0 && !transactionModal && <ValidationErrors errors={transactionErrors} />}

          {sortedTransactions.length ? (
            <InventoryTransactionsTable
              busy={transactionBusy}
              onAction={onInventoryTransactionAction}
              onEdit={onEditInventoryTransaction}
              transactions={sortedTransactions}
            />
          ) : (
            <div className="empty-state tall">
              No inventory transactions exist yet. Create a Draft transaction, preview it, then post it to affect stock balances.
            </div>
          )}
        </Panel>

        <Panel title="Cycle Counts" meta={cycleCountLoading ? "loading" : `${cycleCounts.length} counts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Compare counted quantities with posted stock balances, route variances for approval, and post controlled adjustment transactions.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cycleCountBusy} onClick={onRefreshCycleCounts} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={cycleCountBusy} onClick={onCreateCycleCount} type="button">
                <Plus size={16} />
                <span>Create Cycle Count</span>
              </button>
            </div>
          </div>

          {cycleCountErrors.length > 0 && !cycleCountModal && <ValidationErrors errors={cycleCountErrors} />}

          {sortedCycleCounts.length ? (
            <CycleCountsTable
              busy={cycleCountBusy}
              cycleCounts={sortedCycleCounts}
              onAction={onCycleCountAction}
              onEdit={onEditCycleCount}
              onResults={onEnterCycleCountResults}
            />
          ) : (
            <div className="empty-state tall">
              No cycle counts exist yet. Create a Draft count, start counting, submit results, then approve and post variances.
            </div>
          )}
        </Panel>

        <Panel title="Stock Balances" meta={stockBalancesLoading ? "loading" : `${stockBalances.length} balances`}>
          <div className="module-intro module-intro-actions">
            <p>Posted transactions derive quantity on hand and inventory value by item and warehouse.</p>
            <div className="table-actions">
              <button className="control-button compact" onClick={onOpenInventoryValuation} type="button">
                <FileOutput size={16} />
                <span>Valuation Report</span>
              </button>
              <button className="control-button compact" onClick={onOpenSubledgerPosting} type="button">
                <ClipboardList size={16} />
                <span>Posting Workbench</span>
              </button>
              <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
                <ClipboardCheck size={16} />
                <span>Close Dashboard</span>
              </button>
              <button className="control-button compact" disabled={stockBalancesLoading} onClick={onRefreshStockBalances} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
            </div>
          </div>
          {sortedBalances.length ? (
            <StockBalancesTable balances={sortedBalances} />
          ) : (
            <div className="empty-state tall">
              No posted stock balances exist. Draft and Voided transactions do not affect quantity on hand.
            </div>
          )}
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Item Master" meta={itemLoading ? "loading" : `${items.length} items`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Maintain item identity, stocking behavior, standard cost, valuation method, and GL account references before inventory transactions are introduced.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={itemBusy} onClick={onRefreshItems} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={itemBusy} onClick={onCreateItem} type="button">
                <Plus size={16} />
                <span>Create Item</span>
              </button>
            </div>
          </div>

          {itemErrors.length > 0 && !itemModal && <ValidationErrors errors={itemErrors} />}

          {sortedItems.length ? (
            <InventoryItemsTable
              busy={itemBusy}
              items={sortedItems}
              onEdit={onEditItem}
              onStatusChange={onItemStatusChange}
            />
          ) : (
            <div className="empty-state tall">
              No inventory items exist yet. Create item master records before stock movements, valuation, transfers, and cycle counts are activated.
            </div>
          )}
        </Panel>

        <Panel title="Item Controls" meta="ERP-06 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Item create, edit, and status changes validate before writing CSV data."],
              ["Tracking", "Controlled", "Inventory and Consumable items default to tracked inventory."],
              ["Cost", "Standard", "Standard cost feeds the current Inventory Valuation report."],
              ["Eligibility", "Active only", "Blocked, Inactive, and Retired items are excluded from future transactions."],
            ]}
          />
          <div className="status-detail">
            <strong>Posted inventory transactions feed valuation and Subledger Posting GL links.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Warehouses" meta={warehouseLoading ? "loading" : `${warehouses.length} warehouses`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Maintain warehouse sites, transaction eligibility, manager ownership, address metadata, and negative-stock policy for inventory movements.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={warehouseBusy} onClick={onRefreshWarehouses} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={warehouseBusy} onClick={onCreateWarehouse} type="button">
                <Plus size={16} />
                <span>Create Warehouse</span>
              </button>
            </div>
          </div>

          {warehouseErrors.length > 0 && !warehouseModal && <ValidationErrors errors={warehouseErrors} />}

          {sortedWarehouses.length ? (
            <WarehousesTable
              busy={warehouseBusy}
              onEdit={onEditWarehouse}
              onStatusChange={onWarehouseStatusChange}
              warehouses={sortedWarehouses}
            />
          ) : (
            <div className="empty-state tall">
              No warehouses exist yet. Create a warehouse before stock receipt, issue, transfer, and adjustment workflows are activated.
            </div>
          )}
        </Panel>

        <Panel title="Warehouse Controls" meta="ERP-06 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Warehouse create, edit, and status changes validate before writing CSV data."],
              ["Eligibility", "Active only", "Blocked, Inactive, and Retired warehouses are excluded from future inventory transactions."],
              ["Policy", "Captured", "Negative-stock permission is stored for future transaction validation."],
              ["Audit", "Appending", "Each warehouse commit appends an Inventory workflow operation event."],
            ]}
          />
          <div className="status-detail">
            <strong>Receiving still does not create inventory movements automatically in ERP-06-02.</strong>
          </div>
        </Panel>
      </section>

      {transactionModal && (
        <InventoryTransactionModal
          busy={transactionBusy}
          errors={transactionErrors}
          form={transactionForm}
          items={items}
          modal={transactionModal}
          onAddLine={onAddInventoryTransactionLine}
          onClose={onCloseInventoryTransactionModal}
          onCommit={onCommitInventoryTransaction}
          onFormChange={onInventoryTransactionFormChange}
          onLineChange={onInventoryTransactionLineChange}
          onPreview={onPreviewInventoryTransaction}
          onRemoveLine={onRemoveInventoryTransactionLine}
          preview={transactionPreview}
          stockBalances={stockBalances}
          warehouses={warehouses}
        />
      )}
      {cycleCountModal && (
        <CycleCountModal
          busy={cycleCountBusy}
          errors={cycleCountErrors}
          form={cycleCountForm}
          items={items}
          modal={cycleCountModal}
          onAddLine={onAddCycleCountLine}
          onClose={onCloseCycleCountModal}
          onCommit={onCommitCycleCount}
          onFormChange={onCycleCountFormChange}
          onLineChange={onCycleCountLineChange}
          onPreview={onPreviewCycleCount}
          onRemoveLine={onRemoveCycleCountLine}
          preview={cycleCountPreview}
          stockBalances={stockBalances}
          warehouses={warehouses}
        />
      )}
      {itemModal && (
        <InventoryItemModal
          accounts={accounts}
          busy={itemBusy}
          errors={itemErrors}
          form={itemForm}
          modal={itemModal}
          onClose={onCloseItemModal}
          onCommit={onCommitItem}
          onFormChange={onItemFormChange}
          onPreview={onPreviewItem}
          preview={itemPreview}
        />
      )}
      {warehouseModal && (
        <WarehouseModal
          busy={warehouseBusy}
          errors={warehouseErrors}
          form={warehouseForm}
          modal={warehouseModal}
          onClose={onCloseWarehouseModal}
          onCommit={onCommitWarehouse}
          onFormChange={onWarehouseFormChange}
          onPreview={onPreviewWarehouse}
          preview={warehousePreview}
        />
      )}
    </>
  );
}

function InventoryTransactionsTable({ busy, onAction, onEdit, transactions }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Transaction</th>
            <th>Type</th>
            <th>Date</th>
            <th>Lines</th>
            <th>Quantity</th>
            <th>Total cost</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {transactions.map((transaction) => (
            <tr key={transaction.inventory_transaction_id}>
              <td>
                <div className="stacked-cell">
                  <span>{transaction.transaction_number}</span>
                  <small>{transaction.source_document_type || "Manual"}</small>
                </div>
              </td>
              <td>{transaction.transaction_type}</td>
              <td>{transaction.transaction_date}</td>
              <td>{formatNumber(transaction.line_count)}</td>
              <td>{formatNumber(transaction.total_quantity)}</td>
              <td>{formatMoney(transaction.total_cost)}</td>
              <td>
                <StatusBadge status={transaction.status} />
              </td>
              <td>{transaction.updated_at || transaction.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || transaction.status !== "Draft"}
                    onClick={() => onEdit(transaction)}
                    title="Edit draft transaction"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {inventoryTransactionActionsFor(transaction).map(({ action, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(transaction, action)}
                      title={label}
                      type="button"
                    >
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

function StockBalancesTable({ balances }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Item</th>
            <th>Warehouse</th>
            <th>Quantity on hand</th>
            <th>Inventory value</th>
            <th>Last transaction</th>
          </tr>
        </thead>
        <tbody>
          {balances.map((balance) => (
            <tr key={`${balance.item_id}-${balance.warehouse_id}`}>
              <td>
                <div className="stacked-cell">
                  <span>{balance.item_number}</span>
                  <small>{balance.item_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{balance.warehouse_code}</span>
                  <small>{balance.warehouse_name}</small>
                </div>
              </td>
              <td>{formatNumber(balance.quantity_on_hand)}</td>
              <td>{formatMoney(balance.inventory_value)}</td>
              <td>{balance.last_transaction_date || "No posted movement"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CycleCountsTable({ busy, cycleCounts, onAction, onEdit, onResults }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Count</th>
            <th>Warehouse</th>
            <th>Date</th>
            <th>Lines</th>
            <th>Variance</th>
            <th>Adjustment</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {cycleCounts.map((count) => (
            <tr key={count.cycle_count_id}>
              <td>
                <div className="stacked-cell">
                  <span>{count.count_number}</span>
                  <small>{count.count_type}</small>
                </div>
              </td>
              <td>{count.warehouse_code || count.warehouse_id}</td>
              <td>{count.count_date}</td>
              <td>{formatNumber(count.total_line_count || count.line_count)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{formatNumber(count.total_variance_quantity)}</span>
                  <small>{formatMoney(count.total_variance_value)}</small>
                </div>
              </td>
              <td>{count.adjustment_transaction_id || "None"}</td>
              <td>
                <StatusBadge status={count.status} />
              </td>
              <td>{count.updated_at || count.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || count.status !== "Draft"}
                    onClick={() => onEdit(count)}
                    title="Edit draft cycle count"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={busy || count.status !== "Counting"}
                    onClick={() => onResults(count)}
                    title="Enter count results"
                    type="button"
                  >
                    <ClipboardList size={15} />
                  </button>
                  {cycleCountActionsFor(count).map(({ action, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(count, action)}
                      title={label}
                      type="button"
                    >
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

function cycleCountActionsFor(count) {
  if (count.status === "Draft") {
    return [
      { action: "start", label: "Start cycle count", icon: Play },
      { action: "cancel", label: "Cancel cycle count", icon: Ban },
    ];
  }
  if (count.status === "Counting") {
    return [
      { action: "submit", label: "Submit cycle count", icon: ClipboardCheck },
      { action: "cancel", label: "Cancel cycle count", icon: Ban },
    ];
  }
  if (count.status === "Pending Review") {
    return [
      { action: "approve", label: "Approve cycle count", icon: CheckCircle2 },
      { action: "reject", label: "Reject cycle count", icon: Ban },
    ];
  }
  if (count.status === "Approved") {
    return [{ action: "post-adjustments", label: "Post count adjustments", icon: Save }];
  }
  if (count.status === "Rejected") {
    return [{ action: "cancel", label: "Cancel rejected cycle count", icon: Ban }];
  }
  return [];
}

function CycleCountModal({
  busy,
  errors,
  form,
  items,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
  stockBalances,
  warehouses,
}) {
  const canCommit = preview?.validation?.valid;
  const previewCount = preview?.preview?.cycle_count;
  const totals = cycleCountTotals(form);
  const activeTrackedItems = items.filter((item) => item.status === "Active" && item.track_inventory);
  const activeWarehouses = warehouses.filter((warehouse) => warehouse.status === "Active");
  const selectedWarehouse = warehouses.find((warehouse) => warehouse.warehouse_id === form.warehouse_id);
  const isAction = modal.mode === "action";
  const isResults = modal.mode === "results";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Inventory / Cycle Counts</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={16} />
          </button>
        </div>

        {isAction ? (
          <div className="status-change-summary">
            <span>Requested action</span>
            <strong>
              {modal.cycleCount.count_number} / {cycleCountActionLabel(modal.action)}
            </strong>
            <p>{cycleCountActionDescription(modal.action)}</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {(modal.action === "reject" || modal.action === "cancel") && (
              <label className="form-field">
                <span>{modal.action === "reject" ? "Rejection reason" : "Cancel reason"}</span>
                <input onChange={(event) => onFormChange("reason", event.target.value)} value={form.reason} />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Count number</span>
                <input
                  disabled={modal.mode === "edit" || isResults}
                  onChange={(event) => onFormChange("count_number", event.target.value)}
                  value={form.count_number}
                />
              </label>
              <label className="form-field">
                <span>Count type</span>
                <select
                  disabled={isResults}
                  onChange={(event) => onFormChange("count_type", event.target.value)}
                  value={form.count_type}
                >
                  {cycleCountTypes.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Warehouse</span>
                <select
                  disabled={isResults}
                  onChange={(event) => onFormChange("warehouse_id", event.target.value)}
                  value={form.warehouse_id}
                >
                  <option value="">Select warehouse</option>
                  {form.warehouse_id && !activeWarehouses.some((warehouse) => warehouse.warehouse_id === form.warehouse_id) && (
                    <option value={form.warehouse_id}>{form.warehouse_code || form.warehouse_id}</option>
                  )}
                  {activeWarehouses.map((warehouse) => (
                    <option key={warehouse.warehouse_id} value={warehouse.warehouse_id}>
                      {warehouse.warehouse_code} - {warehouse.warehouse_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Count date</span>
                <input
                  disabled={isResults}
                  onChange={(event) => onFormChange("count_date", event.target.value)}
                  type="date"
                  value={form.count_date}
                />
              </label>
              <label className="form-field">
                <span>Quantity threshold</span>
                <input
                  disabled={isResults}
                  onChange={(event) => onFormChange("variance_threshold_quantity", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.variance_threshold_quantity}
                />
              </label>
              <label className="form-field">
                <span>Value threshold</span>
                <input
                  disabled={isResults}
                  onChange={(event) => onFormChange("variance_threshold_value", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.variance_threshold_value}
                />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input disabled={isResults} onChange={(event) => onFormChange("notes", event.target.value)} value={form.notes} />
              </label>
              <label className="form-field span-2">
                <span>Actor</span>
                <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
              </label>
            </div>

            <CycleCountLinesEditor
              activeTrackedItems={activeTrackedItems}
              form={form}
              mode={modal.mode}
              onAddLine={onAddLine}
              onLineChange={onLineChange}
              onRemoveLine={onRemoveLine}
              selectedWarehouse={selectedWarehouse}
              stockBalances={stockBalances}
            />

            <div className="preview-summary">
              <div>
                <span>Lines</span>
                <strong>{formatNumber(form.lines.length)}</strong>
              </div>
              <div>
                <span>System qty</span>
                <strong>{formatNumber(totals.systemQuantity)}</strong>
              </div>
              <div>
                <span>Counted qty</span>
                <strong>{formatNumber(totals.countedQuantity)}</strong>
              </div>
              <div>
                <span>Variance value</span>
                <strong>{formatMoney(totals.varianceValue)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewCount && (
          <div className="preview-summary">
            <div>
              <span>Count</span>
              <strong>{previewCount.count_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Variance qty</span>
              <strong>{formatNumber(previewCount.total_variance_quantity)}</strong>
            </div>
            <div>
              <span>Variance value</span>
              <strong>{formatMoney(previewCount.total_variance_value)}</strong>
            </div>
          </div>
        )}

        {preview?.preview?.adjustment_effect?.length > 0 && (
          <div className="status-detail">
            <strong>Previewed adjustment effect:</strong>
            <span>
              {preview.preview.adjustment_effect
                .map((effect) => `${effect.item_number} ${effect.quantity_delta} at ${effect.warehouse_code}`)
                .join("; ")}
            </span>
          </div>
        )}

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
      </section>
    </div>
  );
}

function CycleCountLinesEditor({
  activeTrackedItems,
  form,
  mode,
  onAddLine,
  onLineChange,
  onRemoveLine,
  selectedWarehouse,
}) {
  const isResults = mode === "results";
  return (
    <div className="line-editor">
      <div className="line-editor-heading">
        <strong>Count Lines</strong>
        {!isResults && (
          <button className="control-button compact" onClick={onAddLine} type="button">
            <Plus size={16} />
            <span>Add Line</span>
          </button>
        )}
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Item</th>
              <th>System qty</th>
              <th>Counted qty</th>
              <th>Variance qty</th>
              <th>Variance value</th>
              <th>Reason</th>
              <th>Memo</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {form.lines.map((line, index) => {
              const variance = cycleCountLineVariance(line);
              const varianceValue = cycleCountLineVarianceValue(line);
              return (
                <tr key={`${index}-${line.cycle_count_line_id || line.item_id || "new"}`}>
                  <td>
                    <select
                      disabled={isResults}
                      onChange={(event) => onLineChange(index, "item_id", event.target.value)}
                      value={line.item_id}
                    >
                      <option value="">Select item</option>
                      {line.item_id && !activeTrackedItems.some((item) => item.item_id === line.item_id) && (
                        <option value={line.item_id}>{line.item_number || line.item_id}</option>
                      )}
                      {activeTrackedItems.map((item) => (
                        <option key={item.item_id} value={item.item_id}>
                          {item.item_number} - {item.item_name}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <div className="stacked-cell">
                      <span>{formatNumber(line.system_quantity)}</span>
                      <small>{selectedWarehouse?.warehouse_code || line.warehouse_code || "warehouse"}</small>
                    </div>
                  </td>
                  <td>
                    <input
                      min="0"
                      onChange={(event) => onLineChange(index, "counted_quantity", event.target.value)}
                      step="0.01"
                      type="number"
                      value={line.counted_quantity}
                    />
                  </td>
                  <td>{variance === "" ? "Pending" : formatNumber(variance)}</td>
                  <td>{varianceValue === "" ? "Pending" : formatMoney(varianceValue)}</td>
                  <td>
                    <input
                      onChange={(event) => onLineChange(index, "variance_reason_code", event.target.value)}
                      value={line.variance_reason_code}
                    />
                  </td>
                  <td>
                    <input onChange={(event) => onLineChange(index, "memo", event.target.value)} value={line.memo} />
                  </td>
                  <td>
                    <button
                      className="icon-button"
                      disabled={isResults || form.lines.length <= 1}
                      onClick={() => onRemoveLine(index)}
                      title="Remove line"
                      type="button"
                    >
                      <X size={15} />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function cycleCountActionLabel(action) {
  const labels = {
    start: "Start",
    submit: "Submit",
    approve: "Approve",
    reject: "Reject",
    "post-adjustments": "Post Adjustments",
    cancel: "Cancel",
  };
  return labels[action] ?? "Action";
}

function cycleCountActionDescription(action) {
  const descriptions = {
    start: "Starting refreshes system quantities from posted stock balances and opens result entry.",
    submit: "Submitting moves the count to review after all counted quantities and variance reasons are present.",
    approve: "Approving releases the count for controlled adjustment posting.",
    reject: "Rejecting records the review reason and prevents posting until a future recount workflow is added.",
    "post-adjustments": "Posting creates a posted inventory adjustment transaction when variances exist.",
    cancel: "Canceling closes the count without posting inventory adjustments.",
  };
  return descriptions[action] ?? "Preview the workflow action before committing it.";
}

function inventoryTransactionActionsFor(transaction) {
  if (transaction.status === "Draft") {
    return [{ action: "post", label: "Post transaction", icon: Play }];
  }
  if (transaction.status === "Posted") {
    return [{ action: "void", label: "Void transaction", icon: Ban }];
  }
  return [];
}

function InventoryTransactionModal({
  busy,
  errors,
  form,
  items,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
  stockBalances,
  warehouses,
}) {
  const canCommit = preview?.validation?.valid;
  const previewTransaction = preview?.preview?.transaction;
  const totals = inventoryTransactionTotals(form);
  const activeTrackedItems = items.filter((item) => item.status === "Active" && item.track_inventory);
  const activeWarehouses = warehouses.filter((warehouse) => warehouse.status === "Active");

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Inventory / Transactions</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={16} />
          </button>
        </div>

        {modal.mode === "action" ? (
          <div className="status-change-summary">
            <span>Requested action</span>
            <strong>
              {modal.transaction.transaction_number} / {modal.action === "post" ? "Post" : "Void"}
            </strong>
            <p>
              Posting includes the transaction in stock balances. Voiding removes its balance effect while retaining audit history.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {modal.action === "void" && (
              <label className="form-field">
                <span>Void reason</span>
                <input onChange={(event) => onFormChange("void_reason", event.target.value)} value={form.void_reason} />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Transaction number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("transaction_number", event.target.value)}
                  value={form.transaction_number}
                />
              </label>
              <label className="form-field">
                <span>Type</span>
                <select onChange={(event) => onFormChange("transaction_type", event.target.value)} value={form.transaction_type}>
                  {inventoryTransactionTypes.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Transaction date</span>
                <input
                  onChange={(event) => onFormChange("transaction_date", event.target.value)}
                  type="date"
                  value={form.transaction_date}
                />
              </label>
              <label className="form-field">
                <span>Source document type</span>
                <input onChange={(event) => onFormChange("source_document_type", event.target.value)} value={form.source_document_type} />
              </label>
              <label className="form-field">
                <span>Source document ID</span>
                <input onChange={(event) => onFormChange("source_document_id", event.target.value)} value={form.source_document_id} />
              </label>
              <label className="form-field">
                <span>Reason code</span>
                <input onChange={(event) => onFormChange("reason_code", event.target.value)} value={form.reason_code} />
              </label>
              <label className="form-field span-2">
                <span>Memo</span>
                <input onChange={(event) => onFormChange("memo", event.target.value)} value={form.memo} />
              </label>
              <label className="form-field span-2">
                <span>Actor</span>
                <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
              </label>
            </div>

            <InventoryTransactionLinesEditor
              activeTrackedItems={activeTrackedItems}
              activeWarehouses={activeWarehouses}
              form={form}
              onAddLine={onAddLine}
              onLineChange={onLineChange}
              onRemoveLine={onRemoveLine}
            />

            <div className="preview-summary">
              <div>
                <span>Line count</span>
                <strong>{formatNumber(form.lines.length)}</strong>
              </div>
              <div>
                <span>Total quantity</span>
                <strong>{formatNumber(totals.quantity)}</strong>
              </div>
              <div>
                <span>Total cost</span>
                <strong>{formatMoney(totals.cost)}</strong>
              </div>
              <div>
                <span>Balance timing</span>
                <strong>After post</strong>
              </div>
            </div>

            <InventoryStockWarnings form={form} stockBalances={stockBalances} warehouses={warehouses} />
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewTransaction && (
          <div className="preview-summary">
            <div>
              <span>Transaction</span>
              <strong>{previewTransaction.transaction_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Type</span>
              <strong>{previewTransaction.transaction_type}</strong>
            </div>
            <div>
              <span>Quantity</span>
              <strong>{formatNumber(previewTransaction.total_quantity)}</strong>
            </div>
            <div>
              <span>Total cost</span>
              <strong>{formatMoney(previewTransaction.total_cost)}</strong>
            </div>
          </div>
        )}

        {preview?.preview?.stock_balance_effect?.length > 0 && (
          <div className="status-detail">
            <strong>Previewed stock effect:</strong>
            <span>
              {preview.preview.stock_balance_effect
                .map((effect) => `${effect.item_number} ${effect.quantity_delta} at ${effect.warehouse_code}`)
                .join("; ")}
            </span>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function InventoryTransactionLinesEditor({
  activeTrackedItems,
  activeWarehouses,
  form,
  onAddLine,
  onLineChange,
  onRemoveLine,
}) {
  return (
    <div className="line-editor">
      <div className="line-editor-heading">
        <strong>Transaction Lines</strong>
        <button className="control-button compact" onClick={onAddLine} type="button">
          <Plus size={16} />
          <span>Add Line</span>
        </button>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Item</th>
              <th>Source</th>
              <th>Destination</th>
              <th>Direction</th>
              <th>Qty</th>
              <th>Unit cost</th>
              <th>Total</th>
              <th>Memo</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {form.lines.map((line, index) => (
              <tr key={`${index}-${line.item_id || "new"}`}>
                <td>
                  <select onChange={(event) => onLineChange(index, "item_id", event.target.value)} value={line.item_id}>
                    <option value="">Select item</option>
                    {activeTrackedItems.map((item) => (
                      <option key={item.item_id} value={item.item_id}>
                        {item.item_number} - {item.item_name}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <select onChange={(event) => onLineChange(index, "source_warehouse_id", event.target.value)} value={line.source_warehouse_id}>
                    <option value="">None</option>
                    {activeWarehouses.map((warehouse) => (
                      <option key={warehouse.warehouse_id} value={warehouse.warehouse_id}>
                        {warehouse.warehouse_code}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <select
                    onChange={(event) => onLineChange(index, "destination_warehouse_id", event.target.value)}
                    value={line.destination_warehouse_id}
                  >
                    <option value="">None</option>
                    {activeWarehouses.map((warehouse) => (
                      <option key={warehouse.warehouse_id} value={warehouse.warehouse_id}>
                        {warehouse.warehouse_code}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <select
                    disabled={form.transaction_type !== "Adjustment"}
                    onChange={(event) => onLineChange(index, "movement_direction", event.target.value)}
                    value={form.transaction_type === "Adjustment" ? line.movement_direction : ""}
                  >
                    <option value="">Auto</option>
                    {adjustmentDirections.map((direction) => (
                      <option key={direction} value={direction}>
                        {direction}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <input
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity}
                  />
                </td>
                <td>
                  <input
                    min="0"
                    onChange={(event) => onLineChange(index, "unit_cost", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.unit_cost}
                  />
                </td>
                <td>{formatMoney(inventoryTransactionLineTotal(line))}</td>
                <td>
                  <input onChange={(event) => onLineChange(index, "memo", event.target.value)} value={line.memo} />
                </td>
                <td>
                  <button
                    className="icon-button"
                    disabled={form.lines.length <= 1}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function InventoryStockWarnings({ form, stockBalances, warehouses }) {
  const warnings = form.lines.flatMap((line, index) => {
    const warehouseId =
      form.transaction_type === "Issue" ||
      form.transaction_type === "Transfer" ||
      (form.transaction_type === "Adjustment" && line.movement_direction === "Decrease")
        ? line.source_warehouse_id
        : "";
    if (!warehouseId || !line.item_id) return [];
    const warehouse = warehouses.find((candidate) => candidate.warehouse_id === warehouseId);
    if (warehouse?.allow_negative_stock) return [];
    const balance = stockBalances.find(
      (candidate) => candidate.item_id === line.item_id && candidate.warehouse_id === warehouseId,
    );
    const quantityOnHand = Number(balance?.quantity_on_hand || 0);
    const requested = Number(line.quantity || 0);
    if (requested <= quantityOnHand) return [];
    return [
      {
        index,
        quantityOnHand,
        requested,
        warehouseCode: warehouse?.warehouse_code ?? "warehouse",
      },
    ];
  });
  if (!warnings.length) return null;
  return (
    <div className="status-detail">
      <strong>Stock availability warning</strong>
      {warnings.map((warning) => (
        <span key={`${warning.index}-${warning.warehouseCode}`}>
          Line {warning.index + 1} requests {formatNumber(warning.requested)} from {warning.warehouseCode}; current
          quantity on hand is {formatNumber(warning.quantityOnHand)}.
        </span>
      ))}
    </div>
  );
}

function InventoryItemsTable({ busy, items, onEdit, onStatusChange }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Item</th>
            <th>Type</th>
            <th>Category</th>
            <th>UOM</th>
            <th>Tracked</th>
            <th>Standard cost</th>
            <th>Valuation</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.item_id}>
              <td>
                <div className="stacked-cell">
                  <span>{item.item_number}</span>
                  <small>{item.item_name}</small>
                </div>
              </td>
              <td>{item.item_type}</td>
              <td>{item.category}</td>
              <td>{item.uom}</td>
              <td>{item.track_inventory ? "Yes" : "No"}</td>
              <td>{formatMoney(item.standard_cost)}</td>
              <td>{item.valuation_method || "None"}</td>
              <td>
                <StatusBadge status={item.status} />
              </td>
              <td>{item.updated_at || item.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || item.status === "Retired"}
                    onClick={() => onEdit(item)}
                    title="Edit item"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {inventoryItemActionsFor(item).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(item, status)}
                      title={label}
                      type="button"
                    >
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

function WarehousesTable({ busy, onEdit, onStatusChange, warehouses }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Warehouse</th>
            <th>Type</th>
            <th>Site</th>
            <th>Manager</th>
            <th>Location</th>
            <th>Negative stock</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {warehouses.map((warehouse) => (
            <tr key={warehouse.warehouse_id}>
              <td>
                <div className="stacked-cell">
                  <span>{warehouse.warehouse_code}</span>
                  <small>{warehouse.warehouse_name}</small>
                </div>
              </td>
              <td>{warehouse.warehouse_type}</td>
              <td>{warehouse.site_code}</td>
              <td>{warehouse.manager || "Unassigned"}</td>
              <td>{[warehouse.city, warehouse.state, warehouse.country].filter(Boolean).join(", ") || "Not set"}</td>
              <td>{warehouse.allow_negative_stock ? "Allowed" : "Blocked"}</td>
              <td>
                <StatusBadge status={warehouse.status} />
              </td>
              <td>{warehouse.updated_at || warehouse.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || warehouse.status === "Retired"}
                    onClick={() => onEdit(warehouse)}
                    title="Edit warehouse"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {warehouseActionsFor(warehouse).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(warehouse, status)}
                      title={label}
                      type="button"
                    >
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

function inventoryItemActionsFor(item) {
  if (item.status === "Draft") {
    return [
      { status: "Active", label: "Activate item", icon: CheckCircle2 },
      { status: "Inactive", label: "Make item inactive", icon: Archive },
    ];
  }
  if (item.status === "Active") {
    return [
      { status: "Blocked", label: "Block item", icon: Ban },
      { status: "Inactive", label: "Make item inactive", icon: Archive },
      { status: "Retired", label: "Retire item", icon: Lock },
    ];
  }
  if (item.status === "Blocked") {
    return [
      { status: "Active", label: "Activate item", icon: CheckCircle2 },
      { status: "Inactive", label: "Make item inactive", icon: Archive },
    ];
  }
  if (item.status === "Inactive") {
    return [{ status: "Retired", label: "Retire item", icon: Lock }];
  }
  return [];
}

function warehouseActionsFor(warehouse) {
  if (warehouse.status === "Draft") {
    return [
      { status: "Active", label: "Activate warehouse", icon: CheckCircle2 },
      { status: "Inactive", label: "Make warehouse inactive", icon: Archive },
    ];
  }
  if (warehouse.status === "Active") {
    return [
      { status: "Blocked", label: "Block warehouse", icon: Ban },
      { status: "Inactive", label: "Make warehouse inactive", icon: Archive },
      { status: "Retired", label: "Retire warehouse", icon: Lock },
    ];
  }
  if (warehouse.status === "Blocked") {
    return [
      { status: "Active", label: "Activate warehouse", icon: CheckCircle2 },
      { status: "Inactive", label: "Make warehouse inactive", icon: Archive },
    ];
  }
  if (warehouse.status === "Inactive") {
    return [{ status: "Retired", label: "Retire warehouse", icon: Lock }];
  }
  return [];
}

function InventoryItemModal({ accounts, busy, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview }) {
  const canCommit = preview?.validation?.valid;
  const previewItem = preview?.preview?.item;
  const postingAccounts = accounts.filter((account) => account.status === "Active" && account.is_posting_account);

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Inventory / Item Master</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={16} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested status change</span>
            <strong>
              {modal.item.item_number} from {modal.item.status} to {modal.targetStatus}
            </strong>
            <p>
              Status changes update future transaction eligibility and append an Inventory Item Master audit event.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {modal.targetStatus === "Retired" && (
              <label className="form-field">
                <span>Retired date</span>
                <input
                  onChange={(event) => onFormChange("retired_date", event.target.value)}
                  type="date"
                  value={form.retired_date}
                />
              </label>
            )}
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Item number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("item_number", event.target.value)}
                value={form.item_number}
              />
            </label>
            <label className="form-field">
              <span>Item name</span>
              <input onChange={(event) => onFormChange("item_name", event.target.value)} value={form.item_name} />
            </label>
            <label className="form-field">
              <span>Item type</span>
              <select onChange={(event) => onFormChange("item_type", event.target.value)} value={form.item_type}>
                {itemTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Category</span>
              <input onChange={(event) => onFormChange("category", event.target.value)} value={form.category} />
            </label>
            <label className="form-field">
              <span>UOM</span>
              <input onChange={(event) => onFormChange("uom", event.target.value)} value={form.uom} />
            </label>
            <label className="form-field checkbox-field">
              <input
                checked={Boolean(form.track_inventory)}
                onChange={(event) => onFormChange("track_inventory", event.target.checked)}
                type="checkbox"
              />
              <span>Track inventory</span>
            </label>
            <label className="form-field">
              <span>Standard cost</span>
              <input
                min="0"
                onChange={(event) => onFormChange("standard_cost", event.target.value)}
                step="0.01"
                type="number"
                value={form.standard_cost}
              />
            </label>
            <label className="form-field">
              <span>Valuation method</span>
              <select onChange={(event) => onFormChange("valuation_method", event.target.value)} value={form.valuation_method}>
                {itemValuationMethods.map((method) => (
                  <option key={method} value={method}>
                    {method}
                  </option>
                ))}
              </select>
            </label>
            <AccountCodeField
              accounts={postingAccounts}
              label="Purchase account"
              onChange={(value) => onFormChange("default_purchase_account_code", value)}
              value={form.default_purchase_account_code}
            />
            <AccountCodeField
              accounts={postingAccounts}
              label="Inventory asset account"
              onChange={(value) => onFormChange("inventory_asset_account_code", value)}
              value={form.inventory_asset_account_code}
            />
            <AccountCodeField
              accounts={postingAccounts}
              label="COGS account"
              onChange={(value) => onFormChange("cogs_account_code", value)}
              value={form.cogs_account_code}
            />
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select onChange={(event) => onFormChange("status", event.target.value)} value={form.status}>
                  {itemStatuses.map((status) => (
                    <option key={status} value={status}>
                      {status}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Effective date</span>
              <input
                onChange={(event) => onFormChange("effective_date", event.target.value)}
                type="date"
                value={form.effective_date}
              />
            </label>
            <label className="form-field">
              <span>Retired date</span>
              <input
                onChange={(event) => onFormChange("retired_date", event.target.value)}
                type="date"
                value={form.retired_date}
              />
            </label>
            <label className="form-field span-2">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewItem && (
          <div className="preview-summary">
            <div>
              <span>Item</span>
              <strong>{previewItem.item_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Tracked</span>
              <strong>{preview.preview.inventory_tracked_after_commit ? "Yes" : "No"}</strong>
            </div>
            <div>
              <span>Standard cost</span>
              <strong>{formatMoney(preview.preview.standard_cost_after_commit)}</strong>
            </div>
            <div>
              <span>Eligible</span>
              <strong>{preview.preview.transaction_eligible_after_commit ? "Yes" : "No"}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function WarehouseModal({ busy, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview }) {
  const canCommit = preview?.validation?.valid;
  const previewWarehouse = preview?.preview?.warehouse;

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Inventory / Warehouses</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={16} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested status change</span>
            <strong>
              {modal.warehouse.warehouse_code} from {modal.warehouse.status} to {modal.targetStatus}
            </strong>
            <p>
              Status changes update future warehouse transaction eligibility and append an Inventory Warehouses audit event.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Warehouse code</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("warehouse_code", event.target.value)}
                value={form.warehouse_code}
              />
            </label>
            <label className="form-field">
              <span>Warehouse name</span>
              <input onChange={(event) => onFormChange("warehouse_name", event.target.value)} value={form.warehouse_name} />
            </label>
            <label className="form-field">
              <span>Warehouse type</span>
              <select onChange={(event) => onFormChange("warehouse_type", event.target.value)} value={form.warehouse_type}>
                {warehouseTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Site code</span>
              <input onChange={(event) => onFormChange("site_code", event.target.value)} value={form.site_code} />
            </label>
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select onChange={(event) => onFormChange("status", event.target.value)} value={form.status}>
                  {warehouseStatuses.map((status) => (
                    <option key={status} value={status}>
                      {status}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Manager</span>
              <input onChange={(event) => onFormChange("manager", event.target.value)} value={form.manager} />
            </label>
            <label className="form-field">
              <span>Address line 1</span>
              <input onChange={(event) => onFormChange("address_line1", event.target.value)} value={form.address_line1} />
            </label>
            <label className="form-field">
              <span>Address line 2</span>
              <input onChange={(event) => onFormChange("address_line2", event.target.value)} value={form.address_line2} />
            </label>
            <label className="form-field">
              <span>City</span>
              <input onChange={(event) => onFormChange("city", event.target.value)} value={form.city} />
            </label>
            <label className="form-field">
              <span>State</span>
              <input onChange={(event) => onFormChange("state", event.target.value)} value={form.state} />
            </label>
            <label className="form-field">
              <span>Postal code</span>
              <input onChange={(event) => onFormChange("postal_code", event.target.value)} value={form.postal_code} />
            </label>
            <label className="form-field">
              <span>Country</span>
              <input onChange={(event) => onFormChange("country", event.target.value)} value={form.country} />
            </label>
            <label className="form-field checkbox-field span-2">
              <input
                checked={Boolean(form.allow_negative_stock)}
                onChange={(event) => onFormChange("allow_negative_stock", event.target.checked)}
                type="checkbox"
              />
              <span>Allow negative stock</span>
            </label>
            <label className="form-field span-2">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewWarehouse && (
          <div className="preview-summary">
            <div>
              <span>Warehouse</span>
              <strong>{previewWarehouse.warehouse_code}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Type</span>
              <strong>{previewWarehouse.warehouse_type}</strong>
            </div>
            <div>
              <span>Negative stock</span>
              <strong>{previewWarehouse.allow_negative_stock ? "Allowed" : "Blocked"}</strong>
            </div>
            <div>
              <span>Eligible</span>
              <strong>{preview.preview.transaction_eligible_after_commit ? "Yes" : "No"}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function FixedAssetsPage({
  accounts,
  assets,
  busy,
  disposalBusy,
  disposalErrors,
  disposalForm,
  disposalLoading,
  disposalModal,
  disposalPreview,
  disposals,
  depreciationBusy,
  depreciationErrors,
  depreciationForm,
  depreciationLoading,
  depreciationModal,
  depreciationPreview,
  depreciationSchedules,
  errors,
  fiscalPeriods,
  form,
  loading,
  modal,
  onCapitalize,
  onCloseDisposalModal,
  onCloseModal,
  onCloseDepreciationModal,
  onCloseTransferModal,
  onCommit,
  onCommitDisposal,
  onCommitDepreciation,
  onCommitTransfer,
  onCreate,
  onCreateDisposal,
  onCreateTransfer,
  onDisposalAction,
  onDisposalFormChange,
  onDepreciationAction,
  onDepreciationFormChange,
  onEditDisposal,
  onEditDepreciation,
  onEdit,
  onEditTransfer,
  onFormChange,
  onGenerateDepreciation,
  onOpenFinancialClose,
  onOpenFixedAssetReports,
  onOpenSubledgerPosting,
  onPreview,
  onPreviewDisposal,
  onPreviewDepreciation,
  onPreviewTransfer,
  onRefresh,
  onRefreshDisposals,
  onRefreshDepreciation,
  onRefreshTransfers,
  onStatusChange,
  onTransferAction,
  onTransferFormChange,
  transferBusy,
  transferErrors,
  transferForm,
  transferLoading,
  transferModal,
  transferPreview,
  transfers,
  preview,
}) {
  const sortedAssets = [...assets].sort(
    (left, right) =>
      String(right.acquisition_date).localeCompare(String(left.acquisition_date)) ||
      String(left.asset_number).localeCompare(String(right.asset_number)),
  );
  const draftCount = assets.filter((asset) => asset.status === "Draft").length;
  const activeCount = assets.filter((asset) => asset.status === "Active").length;
  const capitalizedCount = assets.filter((asset) => asset.capitalization_status === "Capitalized").length;
  const acquisitionCost = assets.reduce((total, asset) => total + Number(asset.acquisition_cost || 0), 0);
  const netBookValue = assets.reduce((total, asset) => total + Number(asset.net_book_value || 0), 0);
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open").length;
  const postedSchedules = depreciationSchedules.filter((schedule) => schedule.status === "Posted").length;
  const approvedSchedules = depreciationSchedules.filter((schedule) => schedule.status === "Approved").length;
  const postedTransfers = transfers.filter((transfer) => transfer.status === "Posted").length;
  const postedDisposals = disposals.filter((disposal) => disposal.status === "Posted").length;
  const eligibleDepreciationAssets = assets.filter(
    (asset) =>
      asset.status === "Active" &&
      asset.capitalization_status === "Capitalized" &&
      asset.depreciation_method !== "None" &&
      Number(asset.depreciable_basis || 0) > Number(asset.accumulated_depreciation || 0),
  );
  const activeCapitalizedAssets = assets.filter(
    (asset) => asset.status === "Active" && asset.capitalization_status === "Capitalized",
  );
  const sortedTransfers = [...transfers].sort(
    (left, right) =>
      String(right.transfer_date).localeCompare(String(left.transfer_date)) ||
      String(left.transfer_number).localeCompare(String(right.transfer_number)),
  );
  const sortedDisposals = [...disposals].sort(
    (left, right) =>
      String(right.disposal_date).localeCompare(String(left.disposal_date)) ||
      String(left.disposal_number).localeCompare(String(right.disposal_number)),
  );
  const latestScheduleByAsset = new Map();
  for (const schedule of depreciationSchedules) {
    const current = latestScheduleByAsset.get(schedule.asset_id);
    if (!current || String(schedule.updated_at || schedule.depreciation_start_date).localeCompare(String(current.updated_at || current.depreciation_start_date)) >= 0) {
      latestScheduleByAsset.set(schedule.asset_id, schedule);
    }
  }

  return (
    <>
      <section className="status-strip compact" aria-label="Fixed Assets register status">
        <Metric label="Assets" value={formatNumber(assets.length)} tone="teal" />
        <Metric label="Draft" value={formatNumber(draftCount)} tone="amber" />
        <Metric label="Active" value={formatNumber(activeCount)} tone="green" />
        <Metric label="Capitalized" value={formatNumber(capitalizedCount)} tone="green" />
        <Metric label="Acquisition cost" value={formatMoney(acquisitionCost)} tone="violet" />
        <Metric label="Net book" value={formatMoney(netBookValue)} tone="teal" />
        <Metric label="Dep schedules" value={formatNumber(depreciationSchedules.length)} tone="violet" />
        <Metric label="Posted" value={formatNumber(postedSchedules)} tone="green" />
        <Metric label="Transfers" value={formatNumber(transfers.length)} tone="teal" />
        <Metric label="Disposals" value={formatNumber(disposals.length)} tone="amber" />
        <Metric label="Open periods" value={formatNumber(openPeriods)} tone="green" />
      </section>

      <section className="content-grid">
        <Panel title="Asset Register" meta={loading ? "loading" : `${assets.length} assets`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Capture fixed asset acquisitions as Draft register records, preview accounting impact, and commit only after validation passes.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={busy} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={busy} onClick={onCreate} type="button">
                <Plus size={16} />
                <span>Create Asset</span>
              </button>
            </div>
          </div>

          {errors.length > 0 && !modal && <ValidationErrors errors={errors} />}

          {sortedAssets.length ? (
            <FixedAssetsTable
              assets={sortedAssets}
              busy={busy}
              latestScheduleByAsset={latestScheduleByAsset}
              onCapitalize={onCapitalize}
              onCreateDisposal={onCreateDisposal}
              onCreateTransfer={onCreateTransfer}
              onEdit={onEdit}
              onGenerateDepreciation={onGenerateDepreciation}
              onStatusChange={onStatusChange}
            />
          ) : (
            <div className="empty-state tall">
              No fixed assets exist yet. Create a Draft acquisition record, preview its book values, then capitalize it after an open fiscal period is available.
            </div>
          )}
        </Panel>

        <Panel title="Acquisition Controls" meta="ERP-08 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, capitalization, and status actions validate before CSV writes."],
              ["Confirmation", "Required", "Commit endpoints require X-Confirm-Generation: true before audit append."],
              ["Book Values", "Captured", "Cost, salvage, depreciable basis, accumulated depreciation, and net book value are stored."],
              ["Audit", "Appending", "Asset and depreciation commits append Fixed Assets workflow operation events."],
            ]}
          />
          <div className="status-detail">
            <strong>Asset acquisition stores register and accounting readiness data; depreciation posting now updates accumulated depreciation and net book value.</strong>
          </div>
          <button className="control-button compact primary" onClick={onOpenFixedAssetReports} type="button">
            <ClipboardList size={16} />
            <span>Open Fixed Asset Reports</span>
          </button>
          <button className="control-button compact" onClick={onOpenFinancialClose} type="button">
            <ClipboardCheck size={16} />
            <span>Open Close Dashboard</span>
          </button>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel
          title="Depreciation Schedules"
          meta={depreciationLoading ? "loading" : `${depreciationSchedules.length} schedules`}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Generate straight-line schedules for Active capitalized assets, route them through approval, then post depreciation into fixed asset book values.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={depreciationBusy} onClick={onRefreshDepreciation} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={depreciationBusy || eligibleDepreciationAssets.length === 0}
                onClick={() => onGenerateDepreciation()}
                type="button"
              >
                <Plus size={16} />
                <span>Generate Schedule</span>
              </button>
            </div>
          </div>

          {depreciationErrors.length > 0 && !depreciationModal && <ValidationErrors errors={depreciationErrors} />}

          {depreciationSchedules.length ? (
            <DepreciationSchedulesTable
              busy={depreciationBusy}
              onAction={onDepreciationAction}
              onEdit={onEditDepreciation}
              schedules={depreciationSchedules}
            />
          ) : (
            <div className="empty-state tall">
              No depreciation schedules exist yet. Generate a Straight Line schedule for an Active capitalized asset, preview the lines, then submit it for approval.
            </div>
          )}
        </Panel>

        <Panel title="Depreciation Controls" meta="ERP-08-02 active">
          <ReadinessCards
            cards={[
              ["Eligible assets", formatNumber(eligibleDepreciationAssets.length), "Active, Capitalized, depreciable assets can generate schedules."],
              ["Approved", formatNumber(approvedSchedules), "Approved schedules are ready for posting into fixed asset book values."],
              ["Posting", openPeriods ? "Open period" : "Period needed", "Posting validates fiscal period eligibility before CSV writes."],
              ["GL Journals", "Future", "Depreciation posting records accounting impact but does not create GL journals yet."],
            ]}
          />
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Asset Transfers" meta={transferLoading ? "loading" : `${transfers.length} transfers`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Move Active capitalized assets between locations, departments, or custodians through submit, approve, and post controls.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={transferBusy} onClick={onRefreshTransfers} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={transferBusy || activeCapitalizedAssets.length === 0}
                onClick={() => onCreateTransfer()}
                type="button"
              >
                <Plus size={16} />
                <span>Create Transfer</span>
              </button>
            </div>
          </div>

          {transferErrors.length > 0 && !transferModal && <ValidationErrors errors={transferErrors} />}

          {sortedTransfers.length ? (
            <FixedAssetTransfersTable
              busy={transferBusy}
              onAction={onTransferAction}
              onEdit={onEditTransfer}
              transfers={sortedTransfers}
            />
          ) : (
            <div className="empty-state tall">
              No asset transfers exist yet. Create a transfer for an Active capitalized asset, preview the before/after values, then submit it for approval.
            </div>
          )}
        </Panel>

        <Panel title="Transfer Controls" meta="ERP-08-03 active">
          <ReadinessCards
            cards={[
              ["Eligible assets", formatNumber(activeCapitalizedAssets.length), "Active, Capitalized assets can enter transfer or disposal workflows."],
              ["Posted transfers", formatNumber(postedTransfers), "Posting updates the asset register location, department, and custodian."],
              ["Immutable", "Posted", "Posted and Voided transfer records cannot be edited through the draft workflow."],
              ["Audit", "Appending", "Each transfer commit appends a Fixed Assets workflow operation event."],
            ]}
          />
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Asset Disposals" meta={disposalLoading ? "loading" : `${disposals.length} disposals`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Dispose Active capitalized assets, preview current book value and gain/loss, then post the asset to Disposed status.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={disposalBusy} onClick={onRefreshDisposals} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={disposalBusy || activeCapitalizedAssets.length === 0}
                onClick={() => onCreateDisposal()}
                type="button"
              >
                <Plus size={16} />
                <span>Create Disposal</span>
              </button>
              <button className="control-button compact" onClick={onOpenSubledgerPosting} type="button">
                <ClipboardList size={16} />
                <span>Posting Workbench</span>
              </button>
            </div>
          </div>

          {disposalErrors.length > 0 && !disposalModal && <ValidationErrors errors={disposalErrors} />}

          {sortedDisposals.length ? (
            <FixedAssetDisposalsTable
              busy={disposalBusy}
              disposals={sortedDisposals}
              onAction={onDisposalAction}
              onEdit={onEditDisposal}
            />
          ) : (
            <div className="empty-state tall">
              No asset disposals exist yet. Create a disposal to preview proceeds, costs, net book value, and gain/loss before approval.
            </div>
          )}
        </Panel>

        <Panel title="Disposal Controls" meta="ERP-08-03 active">
          <ReadinessCards
            cards={[
              ["Posted disposals", formatNumber(postedDisposals), "Posting marks the fixed asset Disposed and sets active net book value to zero."],
              ["Book value", "Preserved", "The disposal record keeps acquisition cost, accumulated depreciation, and pre-disposal NBV."],
              ["Period", openPeriods ? "Available" : "Needed", "Disposal posting validates Open fiscal period eligibility."],
              ["GL Journals", "Future", "Disposal previews accounting impact; source-linked journal creation remains a follow-up."],
            ]}
          />
        </Panel>
      </section>

      {modal && (
        <FixedAssetModal
          accounts={accounts}
          busy={busy}
          errors={errors}
          fiscalPeriods={fiscalPeriods}
          form={form}
          modal={modal}
          onClose={onCloseModal}
          onCommit={onCommit}
          onFormChange={onFormChange}
          onPreview={onPreview}
          preview={preview}
        />
      )}

      {depreciationModal && (
        <DepreciationScheduleModal
          assets={eligibleDepreciationAssets}
          busy={depreciationBusy}
          errors={depreciationErrors}
          fiscalPeriods={fiscalPeriods}
          form={depreciationForm}
          modal={depreciationModal}
          onClose={onCloseDepreciationModal}
          onCommit={onCommitDepreciation}
          onFormChange={onDepreciationFormChange}
          onPreview={onPreviewDepreciation}
          preview={depreciationPreview}
        />
      )}

      {transferModal && (
        <FixedAssetTransferModal
          assets={activeCapitalizedAssets}
          busy={transferBusy}
          errors={transferErrors}
          form={transferForm}
          modal={transferModal}
          onClose={onCloseTransferModal}
          onCommit={onCommitTransfer}
          onFormChange={onTransferFormChange}
          onPreview={onPreviewTransfer}
          preview={transferPreview}
        />
      )}

      {disposalModal && (
        <FixedAssetDisposalModal
          accounts={accounts}
          assets={activeCapitalizedAssets}
          busy={disposalBusy}
          errors={disposalErrors}
          fiscalPeriods={fiscalPeriods}
          form={disposalForm}
          modal={disposalModal}
          onClose={onCloseDisposalModal}
          onCommit={onCommitDisposal}
          onFormChange={onDisposalFormChange}
          onPreview={onPreviewDisposal}
          preview={disposalPreview}
        />
      )}
    </>
  );
}

function FixedAssetsTable({
  assets,
  busy,
  latestScheduleByAsset,
  onCapitalize,
  onCreateDisposal,
  onCreateTransfer,
  onEdit,
  onGenerateDepreciation,
  onStatusChange,
}) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Asset</th>
            <th>Type</th>
            <th>Dates</th>
            <th>Book value</th>
            <th>Depreciation</th>
            <th>Capitalization</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {assets.map((asset) => {
            const latestSchedule = latestScheduleByAsset.get(asset.asset_id);
            const depreciationReady =
              asset.status === "Active" &&
              asset.capitalization_status === "Capitalized" &&
              asset.depreciation_method !== "None" &&
              Number(asset.depreciable_basis || 0) > Number(asset.accumulated_depreciation || 0);
            const lifecycleReady = asset.status === "Active" && asset.capitalization_status === "Capitalized";
            return (
              <tr key={asset.asset_id}>
                <td>
                  <div className="stacked-cell">
                    <span>{asset.asset_number}</span>
                    <small>{asset.asset_name}</small>
                  </div>
                </td>
                <td>
                  <div className="stacked-cell">
                    <span>{asset.asset_type}</span>
                    <small>{asset.asset_category}</small>
                  </div>
                </td>
                <td>
                  <div className="stacked-cell">
                    <span>{asset.acquisition_date}</span>
                    <small>{asset.placed_in_service_date ? `Service ${asset.placed_in_service_date}` : "Not in service"}</small>
                  </div>
                </td>
                <td>
                  <div className="stacked-cell">
                    <span>{formatMoney(asset.net_book_value)}</span>
                    <small>Accum {formatMoney(asset.accumulated_depreciation)}</small>
                  </div>
                </td>
                <td>
                  <div className="stacked-cell">
                    <span>{depreciationReady ? "Ready" : asset.depreciation_method === "None" ? "Not depreciable" : "Not ready"}</span>
                    <small>{latestSchedule ? `${latestSchedule.schedule_number} ${latestSchedule.status}` : "No schedule"}</small>
                  </div>
                </td>
                <td>
                  <StatusBadge status={asset.capitalization_status} />
                </td>
                <td>
                  <StatusBadge status={asset.status} />
                </td>
                <td>
                  <div className="row-actions">
                    <button
                      className="icon-button"
                      disabled={busy || asset.status !== "Draft"}
                      onClick={() => onEdit(asset)}
                      title="Edit draft fixed asset"
                      type="button"
                    >
                      <Edit3 size={15} />
                    </button>
                    <button
                      className="icon-button"
                      disabled={busy || asset.status !== "Draft" || asset.capitalization_status === "Capitalized"}
                      onClick={() => onCapitalize(asset)}
                      title="Capitalize fixed asset"
                      type="button"
                    >
                      <Play size={15} />
                    </button>
                    <button
                      className="icon-button"
                      disabled={busy || !depreciationReady}
                      onClick={() => onGenerateDepreciation(asset)}
                      title="Generate depreciation schedule"
                      type="button"
                    >
                      <CircleDollarSign size={15} />
                    </button>
                    <button
                      className="icon-button"
                      disabled={busy || !lifecycleReady}
                      onClick={() => onCreateTransfer(asset)}
                      title="Create asset transfer"
                      type="button"
                    >
                      <ClipboardCheck size={15} />
                    </button>
                    <button
                      className="icon-button"
                      disabled={busy || !lifecycleReady}
                      onClick={() => onCreateDisposal(asset)}
                      title="Create asset disposal"
                      type="button"
                    >
                      <Archive size={15} />
                    </button>
                    {fixedAssetActionsFor(asset).map(({ icon: Icon, label, status }) => (
                      <button
                        className="icon-button"
                        disabled={busy}
                        key={status}
                        onClick={() => onStatusChange(asset, status)}
                        title={label}
                        type="button"
                      >
                        <Icon size={15} />
                      </button>
                    ))}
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

function FixedAssetTransfersTable({ busy, onAction, onEdit, transfers }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Transfer</th>
            <th>Asset</th>
            <th>Movement</th>
            <th>Custodian</th>
            <th>Status</th>
            <th>Approval</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {transfers.map((transfer) => (
            <tr key={transfer.fixed_asset_transfer_id}>
              <td>
                <div className="stacked-cell">
                  <span>{transfer.transfer_number}</span>
                  <small>{transfer.transfer_date}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{transfer.asset_number}</span>
                  <small>{transfer.asset_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{transfer.from_location || "None"} to {transfer.to_location || "None"}</span>
                  <small>{transfer.from_department || "None"} to {transfer.to_department || "None"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{transfer.to_custodian || "Unassigned"}</span>
                  <small>From {transfer.from_custodian || "unassigned"}</small>
                </div>
              </td>
              <td>
                <StatusBadge status={transfer.status} />
              </td>
              <td>
                <StatusBadge status={transfer.approval_status} />
              </td>
              <td>{transfer.updated_at || transfer.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || transfer.status !== "Draft"}
                    onClick={() => onEdit(transfer)}
                    title="Edit draft transfer"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {fixedAssetLifecycleActionsFor(transfer).map(({ actionKey, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={actionKey}
                      onClick={() => onAction(transfer, actionKey)}
                      title={label}
                      type="button"
                    >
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

function FixedAssetDisposalsTable({ busy, disposals, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Disposal</th>
            <th>Asset</th>
            <th>Book value</th>
            <th>Proceeds</th>
            <th>Gain/loss</th>
            <th>Status</th>
            <th>Approval</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {disposals.map((disposal) => (
            <tr key={disposal.fixed_asset_disposal_id}>
              <td>
                <div className="stacked-cell">
                  <span>{disposal.disposal_number}</span>
                  <small>{disposal.disposal_date} / {disposal.disposal_method}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{disposal.asset_number}</span>
                  <small>{disposal.asset_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(disposal.net_book_value_before_disposal)}</span>
                  <small>Accum {formatMoney(disposal.accumulated_depreciation)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(disposal.disposal_proceeds)}</span>
                  <small>Costs {formatMoney(disposal.disposal_costs)}</small>
                </div>
              </td>
              <td>{formatMoney(disposal.gain_loss_amount)}</td>
              <td>
                <StatusBadge status={disposal.status} />
              </td>
              <td>
                <StatusBadge status={disposal.approval_status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || disposal.status !== "Draft"}
                    onClick={() => onEdit(disposal)}
                    title="Edit draft disposal"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {fixedAssetLifecycleActionsFor(disposal).map(({ actionKey, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={actionKey}
                      onClick={() => onAction(disposal, actionKey)}
                      title={label}
                      type="button"
                    >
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

function fixedAssetLifecycleActionsFor(record) {
  if (record.status === "Draft") {
    return [
      { actionKey: "submit", label: "Submit for approval", icon: Play },
      { actionKey: "void", label: "Void draft", icon: Ban },
    ];
  }
  if (record.status === "Pending Approval") {
    return [
      { actionKey: "approve", label: "Approve", icon: CheckCircle2 },
      { actionKey: "reject", label: "Reject", icon: X },
    ];
  }
  if (record.status === "Approved") {
    return [{ actionKey: "post", label: "Post", icon: Save }];
  }
  if (record.status === "Rejected") {
    return [{ actionKey: "void", label: "Void rejected record", icon: Ban }];
  }
  return [];
}

function DepreciationSchedulesTable({ busy, onAction, onEdit, schedules }) {
  const sortedSchedules = [...schedules].sort(
    (left, right) =>
      String(right.depreciation_start_date).localeCompare(String(left.depreciation_start_date)) ||
      String(left.schedule_number).localeCompare(String(right.schedule_number)),
  );
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Schedule</th>
            <th>Asset</th>
            <th>Method</th>
            <th>Amounts</th>
            <th>Book value</th>
            <th>Status</th>
            <th>Approval</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {sortedSchedules.map((schedule) => (
            <tr key={schedule.depreciation_schedule_id}>
              <td>
                <div className="stacked-cell">
                  <span>{schedule.schedule_number}</span>
                  <small>{schedule.depreciation_start_date} to {schedule.depreciation_end_date || "pending"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{schedule.asset_number}</span>
                  <small>{schedule.asset_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{schedule.depreciation_method}</span>
                  <small>{schedule.line_count || 0} lines</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(schedule.scheduled_depreciation_amount)}</span>
                  <small>Posted {formatMoney(schedule.posted_depreciation_amount)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(schedule.net_book_value_after)}</span>
                  <small>Before {formatMoney(schedule.net_book_value_before)}</small>
                </div>
              </td>
              <td>
                <StatusBadge status={schedule.status} />
              </td>
              <td>
                <StatusBadge status={schedule.approval_status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || schedule.status !== "Draft"}
                    onClick={() => onEdit(schedule)}
                    title="Edit draft depreciation schedule"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {depreciationScheduleActionsFor(schedule).map(({ actionKey, icon: Icon, label }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={actionKey}
                      onClick={() => onAction(schedule, actionKey)}
                      title={label}
                      type="button"
                    >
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

function depreciationScheduleActionsFor(schedule) {
  if (schedule.status === "Draft") {
    return [
      { actionKey: "submit", label: "Submit depreciation schedule", icon: Play },
      { actionKey: "void", label: "Void depreciation schedule", icon: Ban },
    ];
  }
  if (schedule.status === "Pending Approval") {
    return [
      { actionKey: "approve", label: "Approve depreciation schedule", icon: CheckCircle2 },
      { actionKey: "reject", label: "Reject depreciation schedule", icon: X },
    ];
  }
  if (schedule.status === "Approved") {
    return [{ actionKey: "post", label: "Post depreciation schedule", icon: Save }];
  }
  if (schedule.status === "Rejected") {
    return [{ actionKey: "void", label: "Void rejected depreciation schedule", icon: Ban }];
  }
  return [];
}

function fixedAssetActionsFor(asset) {
  if (asset.status === "Draft") {
    return [{ status: "Retired", label: "Retire draft asset", icon: Ban }];
  }
  if (asset.status === "Active") {
    return [
      { status: "Impaired", label: "Mark impaired", icon: AlertTriangle },
      { status: "Retired", label: "Retire asset", icon: Ban },
    ];
  }
  if (asset.status === "Impaired") {
    return [
      { status: "Active", label: "Reactivate impaired asset", icon: Unlock },
      { status: "Retired", label: "Retire asset", icon: Ban },
    ];
  }
  return [];
}

function FixedAssetTransferModal({ assets, busy, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview }) {
  const canCommit = preview?.validation?.valid;
  const previewTransfer = preview?.preview?.transfer;
  const isAction = modal.mode === "action";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Fixed Assets / Transfers</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={16} />
          </button>
        </div>

        {isAction ? (
          <div className="status-change-summary">
            <span>Requested action</span>
            <strong>
              {modal.transfer.transfer_number} / {fixedAssetLifecycleActionLabel(modal.actionKey)}
            </strong>
            <p>{fixedAssetLifecycleActionDescription(modal.actionKey, "transfer")}</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {(modal.actionKey === "reject" || modal.actionKey === "void") && (
              <label className="form-field">
                <span>{modal.actionKey === "reject" ? "Rejection reason" : "Void reason"}</span>
                <input onChange={(event) => onFormChange("reason", event.target.value)} value={form.reason} />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Transfer number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("transfer_number", event.target.value)}
                  value={form.transfer_number}
                />
              </label>
              <label className="form-field">
                <span>Asset</span>
                <select onChange={(event) => onFormChange("asset_id", event.target.value)} value={form.asset_id}>
                  <option value="">Select asset</option>
                  {form.asset_id && !assets.some((asset) => asset.asset_id === form.asset_id) && (
                    <option value={form.asset_id}>{form.asset_number || form.asset_id}</option>
                  )}
                  {assets.map((asset) => (
                    <option key={asset.asset_id} value={asset.asset_id}>
                      {asset.asset_number} - {asset.asset_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Transfer date</span>
                <input onChange={(event) => onFormChange("transfer_date", event.target.value)} type="date" value={form.transfer_date} />
              </label>
              <label className="form-field">
                <span>Reason code</span>
                <input onChange={(event) => onFormChange("reason_code", event.target.value)} value={form.reason_code} />
              </label>
              <label className="form-field">
                <span>Current location</span>
                <input disabled value={form.from_location} />
              </label>
              <label className="form-field">
                <span>New location</span>
                <input onChange={(event) => onFormChange("to_location", event.target.value)} value={form.to_location} />
              </label>
              <label className="form-field">
                <span>Current department</span>
                <input disabled value={form.from_department} />
              </label>
              <label className="form-field">
                <span>New department</span>
                <input onChange={(event) => onFormChange("to_department", event.target.value)} value={form.to_department} />
              </label>
              <label className="form-field">
                <span>Current custodian</span>
                <input disabled value={form.from_custodian} />
              </label>
              <label className="form-field">
                <span>New custodian</span>
                <input onChange={(event) => onFormChange("to_custodian", event.target.value)} value={form.to_custodian} />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input onChange={(event) => onFormChange("notes", event.target.value)} value={form.notes} />
              </label>
              <label className="form-field span-2">
                <span>Actor</span>
                <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
              </label>
            </div>

            <div className="preview-summary">
              <div>
                <span>Asset</span>
                <strong>{form.asset_number || "Select"}</strong>
              </div>
              <div>
                <span>Location</span>
                <strong>{form.from_location || "None"} to {form.to_location || "None"}</strong>
              </div>
              <div>
                <span>Department</span>
                <strong>{form.from_department || "None"} to {form.to_department || "None"}</strong>
              </div>
              <div>
                <span>Custodian</span>
                <strong>{form.to_custodian || "Unassigned"}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewTransfer && (
          <div className="preview-summary">
            <div>
              <span>Transfer</span>
              <strong>{previewTransfer.transfer_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Location</span>
              <strong>{previewTransfer.from_location || "None"} to {previewTransfer.to_location || "None"}</strong>
            </div>
            <div>
              <span>Department</span>
              <strong>{previewTransfer.from_department || "None"} to {previewTransfer.to_department || "None"}</strong>
            </div>
          </div>
        )}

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
      </section>
    </div>
  );
}

function FixedAssetDisposalModal({
  accounts,
  assets,
  busy,
  errors,
  fiscalPeriods,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  preview,
}) {
  const canCommit = preview?.validation?.valid;
  const previewDisposal = preview?.preview?.disposal;
  const accountingImpact = preview?.preview?.accounting_impact ?? {};
  const isAction = modal.mode === "action";
  const postingAccounts = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Fixed Assets / Disposals</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={16} />
          </button>
        </div>

        {isAction ? (
          <div className="status-change-summary">
            <span>Requested action</span>
            <strong>
              {modal.disposal.disposal_number} / {fixedAssetLifecycleActionLabel(modal.actionKey)}
            </strong>
            <p>{fixedAssetLifecycleActionDescription(modal.actionKey, "disposal")}</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {modal.actionKey === "post" && (
              <div className="form-grid">
                <label className="form-field">
                  <span>Posting date</span>
                  <input onChange={(event) => onFormChange("posting_date", event.target.value)} type="date" value={form.posting_date} />
                </label>
                <label className="form-field">
                  <span>Fiscal period</span>
                  <select onChange={(event) => onFormChange("period_id", event.target.value)} value={form.period_id}>
                    <option value="">Select period</option>
                    {openPeriods.map((period) => (
                      <option key={period.period_id} value={period.period_id}>
                        {period.period_name} ({period.period_id})
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            )}
            {(modal.actionKey === "reject" || modal.actionKey === "void") && (
              <label className="form-field">
                <span>{modal.actionKey === "reject" ? "Rejection reason" : "Void reason"}</span>
                <input onChange={(event) => onFormChange("reason", event.target.value)} value={form.reason} />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Disposal number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("disposal_number", event.target.value)}
                  value={form.disposal_number}
                />
              </label>
              <label className="form-field">
                <span>Asset</span>
                <select onChange={(event) => onFormChange("asset_id", event.target.value)} value={form.asset_id}>
                  <option value="">Select asset</option>
                  {form.asset_id && !assets.some((asset) => asset.asset_id === form.asset_id) && (
                    <option value={form.asset_id}>{form.asset_number || form.asset_id}</option>
                  )}
                  {assets.map((asset) => (
                    <option key={asset.asset_id} value={asset.asset_id}>
                      {asset.asset_number} - {asset.asset_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Disposal date</span>
                <input onChange={(event) => onFormChange("disposal_date", event.target.value)} type="date" value={form.disposal_date} />
              </label>
              <label className="form-field">
                <span>Method</span>
                <select onChange={(event) => onFormChange("disposal_method", event.target.value)} value={form.disposal_method}>
                  {fixedAssetDisposalMethods.map((method) => (
                    <option key={method} value={method}>
                      {method}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Posting date</span>
                <input onChange={(event) => onFormChange("posting_date", event.target.value)} type="date" value={form.posting_date} />
              </label>
              <label className="form-field">
                <span>Fiscal period</span>
                <select onChange={(event) => onFormChange("period_id", event.target.value)} value={form.period_id}>
                  <option value="">Select period</option>
                  {form.period_id && !openPeriods.some((period) => period.period_id === form.period_id) && (
                    <option value={form.period_id}>{form.period_id}</option>
                  )}
                  {openPeriods.map((period) => (
                    <option key={period.period_id} value={period.period_id}>
                      {period.period_name} ({period.period_id})
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Proceeds</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("disposal_proceeds", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.disposal_proceeds}
                />
              </label>
              <label className="form-field">
                <span>Disposal costs</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("disposal_costs", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.disposal_costs}
                />
              </label>
              <AccountCodeField
                accounts={postingAccounts}
                label="Asset account"
                onChange={(value) => onFormChange("asset_account_code", value)}
                value={form.asset_account_code}
              />
              <AccountCodeField
                accounts={postingAccounts}
                label="Accumulated depreciation account"
                onChange={(value) => onFormChange("accumulated_depreciation_account_code", value)}
                value={form.accumulated_depreciation_account_code}
              />
              <AccountCodeField
                accounts={postingAccounts}
                label="Gain/loss account"
                onChange={(value) => onFormChange("gain_loss_account_code", value)}
                value={form.gain_loss_account_code}
              />
              <AccountCodeField
                accounts={postingAccounts}
                label="Cash or receivable account"
                onChange={(value) => onFormChange("cash_or_receivable_account_code", value)}
                value={form.cash_or_receivable_account_code}
              />
              <label className="form-field">
                <span>Buyer or recipient</span>
                <input onChange={(event) => onFormChange("buyer_or_recipient", event.target.value)} value={form.buyer_or_recipient} />
              </label>
              <label className="form-field">
                <span>Reference number</span>
                <input onChange={(event) => onFormChange("reference_number", event.target.value)} value={form.reference_number} />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input onChange={(event) => onFormChange("notes", event.target.value)} value={form.notes} />
              </label>
              <label className="form-field span-2">
                <span>Actor</span>
                <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
              </label>
            </div>

            <div className="preview-summary">
              <div>
                <span>Asset</span>
                <strong>{form.asset_number || "Select"}</strong>
              </div>
              <div>
                <span>Net book</span>
                <strong>{formatMoney(form.net_book_value_before_disposal)}</strong>
              </div>
              <div>
                <span>Proceeds</span>
                <strong>{formatMoney(form.disposal_proceeds)}</strong>
              </div>
              <div>
                <span>Costs</span>
                <strong>{formatMoney(form.disposal_costs)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewDisposal && (
          <div className="preview-summary">
            <div>
              <span>Disposal</span>
              <strong>{previewDisposal.disposal_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Net book</span>
              <strong>{formatMoney(previewDisposal.net_book_value_before_disposal)}</strong>
            </div>
            <div>
              <span>Gain/loss</span>
              <strong>{formatMoney(previewDisposal.gain_loss_amount)}</strong>
            </div>
          </div>
        )}

        {previewDisposal && (
          <div className="status-detail">
            <strong>Accounting impact</strong>
            <span>
              Proceeds {formatMoney(accountingImpact.proceeds_debit)}, accumulated depreciation {formatMoney(accountingImpact.accumulated_depreciation_debit)}, fixed asset cost {formatMoney(accountingImpact.acquisition_cost_credit)}, gain/loss {formatMoney(accountingImpact.gain_loss_amount)}.
            </span>
          </div>
        )}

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
      </section>
    </div>
  );
}

function fixedAssetLifecycleActionLabel(action) {
  const labels = {
    submit: "Submit",
    approve: "Approve",
    reject: "Reject",
    post: "Post",
    void: "Void",
  };
  return labels[action] ?? "Action";
}

function fixedAssetLifecycleActionDescription(action, workflow) {
  const noun = workflow === "disposal" ? "disposal" : "transfer";
  const descriptions = {
    submit: `Submitting routes the ${noun} for approval without changing the asset register.`,
    approve: `Approving releases the ${noun} for posting.`,
    reject: `Rejecting records a review reason and leaves the asset register unchanged.`,
    post:
      workflow === "disposal"
        ? "Posting marks the asset Disposed and sets active net book value to zero."
        : "Posting updates location, department, and custodian on the asset register.",
    void: `Voiding closes the ${noun} without deleting its audit history.`,
  };
  return descriptions[action] ?? "Preview the workflow action before committing it.";
}

function DepreciationScheduleModal({
  assets,
  busy,
  errors,
  fiscalPeriods,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewSchedule = preview?.preview?.schedule;
  const previewLines = preview?.preview?.lines ?? [];
  const depreciationSummary = preview?.preview?.depreciation_summary ?? {};
  const accountingImpact = preview?.preview?.accounting_impact ?? {};
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");
  const isAction = modal?.mode === "action";
  const isPost = modal?.actionKey === "post";
  const needsReason = modal?.actionKey === "reject" || modal?.actionKey === "void";

  return (
    <div className="modal-backdrop" role="presentation">
      <section aria-modal="true" className="workflow-modal" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Fixed Assets / Depreciation</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close modal" type="button">
            <X size={16} />
          </button>
        </div>

        {isAction ? (
          <div className="form-grid">
            <label className="form-field">
              <span>Schedule</span>
              <input disabled value={`${modal.schedule.schedule_number} - ${modal.schedule.status}`} />
            </label>
            <label className="form-field">
              <span>Asset</span>
              <input disabled value={`${modal.schedule.asset_number} - ${modal.schedule.asset_name}`} />
            </label>
            <label className="form-field">
              <span>Action</span>
              <input disabled value={modal.actionKey} />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {isPost && (
              <>
                <label className="form-field">
                  <span>Posting date</span>
                  <input onChange={(event) => onFormChange("posting_date", event.target.value)} type="date" value={form.posting_date} />
                </label>
                <label className="form-field">
                  <span>Fiscal period</span>
                  <select onChange={(event) => onFormChange("period_id", event.target.value)} value={form.period_id}>
                    <option value="">Select open period</option>
                    {openPeriods.map((period) => (
                      <option key={period.period_id} value={period.period_id}>
                        {period.period_name} ({period.start_date} to {period.end_date})
                      </option>
                    ))}
                  </select>
                </label>
              </>
            )}
            {needsReason && (
              <label className="form-field span-2">
                <span>Reason</span>
                <textarea onChange={(event) => onFormChange("reason", event.target.value)} rows={2} value={form.reason} />
              </label>
            )}
            <div className="status-detail span-2">
              <strong>
                Posting updates the fixed asset accumulated depreciation and net book value. Posted reversal and GL journal creation remain future workflows.
              </strong>
            </div>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Schedule number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("schedule_number", event.target.value)}
                value={form.schedule_number}
              />
            </label>
            <label className="form-field">
              <span>Asset</span>
              <select disabled={modal.mode === "edit"} onChange={(event) => onFormChange("asset_id", event.target.value)} value={form.asset_id}>
                <option value="">Select depreciable asset</option>
                {assets.map((asset) => (
                  <option key={asset.asset_id} value={asset.asset_id}>
                    {asset.asset_number} - {asset.asset_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Depreciation start</span>
              <input
                onChange={(event) => onFormChange("depreciation_start_date", event.target.value)}
                type="date"
                value={form.depreciation_start_date}
              />
            </label>
            <label className="form-field">
              <span>Status</span>
              <select disabled value={modal.schedule?.status ?? "Draft"}>
                {depreciationScheduleStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field span-2">
              <span>Notes</span>
              <textarea onChange={(event) => onFormChange("notes", event.target.value)} rows={2} value={form.notes} />
            </label>
            <label className="form-field span-2">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewSchedule && (
          <>
            <div className="preview-summary">
              <div>
                <span>Schedule</span>
                <strong>{previewSchedule.schedule_number}</strong>
              </div>
              <div>
                <span>Status</span>
                <strong>
                  {preview.preview.status_before
                    ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                    : preview.preview.status_after}
                </strong>
              </div>
              <div>
                <span>Lines</span>
                <strong>{formatNumber(depreciationSummary.line_count || previewLines.length)}</strong>
              </div>
              <div>
                <span>Scheduled</span>
                <strong>{formatMoney(depreciationSummary.scheduled_depreciation_amount)}</strong>
              </div>
              <div>
                <span>Posted</span>
                <strong>{formatMoney(depreciationSummary.posted_depreciation_amount)}</strong>
              </div>
            </div>
            <div className="preview-summary">
              <div>
                <span>Prior accumulated</span>
                <strong>{formatMoney(depreciationSummary.prior_accumulated_depreciation)}</strong>
              </div>
              <div>
                <span>Book before</span>
                <strong>{formatMoney(depreciationSummary.net_book_value_before)}</strong>
              </div>
              <div>
                <span>Book after</span>
                <strong>{formatMoney(depreciationSummary.net_book_value_after)}</strong>
              </div>
              <div>
                <span>Debit expense</span>
                <strong>{formatMoney(accountingImpact.debit_depreciation_expense)}</strong>
              </div>
              <div>
                <span>Credit accum dep</span>
                <strong>{formatMoney(accountingImpact.credit_accumulated_depreciation)}</strong>
              </div>
            </div>
            {previewLines.length > 0 && (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Line</th>
                      <th>Date</th>
                      <th>Period</th>
                      <th>Depreciation</th>
                      <th>Accum after</th>
                      <th>Book after</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {previewLines.slice(0, 12).map((line) => (
                      <tr key={line.depreciation_schedule_line_id}>
                        <td>{line.line_number}</td>
                        <td>{line.depreciation_date}</td>
                        <td>{line.period_name || line.period_id}</td>
                        <td>{formatMoney(line.depreciation_amount)}</td>
                        <td>{formatMoney(line.accumulated_depreciation_after)}</td>
                        <td>{formatMoney(line.net_book_value_after)}</td>
                        <td>
                          <StatusBadge status={line.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function FixedAssetModal({
  accounts,
  busy,
  errors,
  fiscalPeriods,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewAsset = preview?.preview?.asset;
  const accountingImpact = preview?.preview?.accounting_impact ?? {};
  const depreciationReadiness = preview?.preview?.depreciation_readiness ?? {};
  const amounts = fixedAssetBookAmounts(form);
  const postingAccounts = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");
  const isStatusAction = modal?.mode === "status";
  const isCapitalization = modal?.mode === "capitalize";

  return (
    <div className="modal-backdrop" role="presentation">
      <section aria-modal="true" className="workflow-modal" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Fixed Assets / Asset Register</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close modal" type="button">
            <X size={16} />
          </button>
        </div>

        {isStatusAction ? (
          <div className="status-change-summary">
            <span>Requested status change</span>
            <strong>
              {modal.asset.asset_number} from {modal.asset.status} to {modal.targetStatus}
            </strong>
            <p>Status changes append a Fixed Assets workflow audit event and do not create accounting entries.</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {modal.targetStatus === "Retired" && (
              <label className="form-field">
                <span>Retired date</span>
                <input
                  onChange={(event) => onFormChange("retired_date", event.target.value)}
                  type="date"
                  value={form.retired_date}
                />
              </label>
            )}
          </div>
        ) : isCapitalization ? (
          <div className="form-grid">
            <label className="form-field">
              <span>Asset</span>
              <input disabled value={`${modal.asset.asset_number} - ${modal.asset.asset_name}`} />
            </label>
            <label className="form-field">
              <span>Placed in service</span>
              <input
                onChange={(event) => onFormChange("placed_in_service_date", event.target.value)}
                type="date"
                value={form.placed_in_service_date}
              />
            </label>
            <label className="form-field">
              <span>Posting date</span>
              <input onChange={(event) => onFormChange("posting_date", event.target.value)} type="date" value={form.posting_date} />
            </label>
            <label className="form-field">
              <span>Fiscal period</span>
              <select onChange={(event) => onFormChange("period_id", event.target.value)} value={form.period_id}>
                <option value="">Select open period</option>
                {openPeriods.map((period) => (
                  <option key={period.period_id} value={period.period_id}>
                    {period.period_name} ({period.start_date} to {period.end_date})
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            <div className="status-detail">
              <strong>Capitalization sets the asset to Active and Capitalized; journal creation and depreciation schedules remain future workflows.</strong>
            </div>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Asset number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("asset_number", event.target.value)}
                value={form.asset_number}
              />
            </label>
            <label className="form-field">
              <span>Asset name</span>
              <input onChange={(event) => onFormChange("asset_name", event.target.value)} value={form.asset_name} />
            </label>
            <label className="form-field">
              <span>Category</span>
              <input onChange={(event) => onFormChange("asset_category", event.target.value)} value={form.asset_category} />
            </label>
            <label className="form-field">
              <span>Asset type</span>
              <select onChange={(event) => onFormChange("asset_type", event.target.value)} value={form.asset_type}>
                {fixedAssetTypes.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Acquisition date</span>
              <input
                onChange={(event) => onFormChange("acquisition_date", event.target.value)}
                type="date"
                value={form.acquisition_date}
              />
            </label>
            <label className="form-field">
              <span>Acquisition cost</span>
              <input
                onChange={(event) => onFormChange("acquisition_cost", event.target.value)}
                step="0.01"
                type="number"
                value={form.acquisition_cost}
              />
            </label>
            <label className="form-field">
              <span>Salvage value</span>
              <input
                onChange={(event) => onFormChange("salvage_value", event.target.value)}
                step="0.01"
                type="number"
                value={form.salvage_value}
              />
            </label>
            <label className="form-field">
              <span>Depreciable basis</span>
              <input disabled value={formatMoney(amounts.depreciableBasis)} />
            </label>
            <label className="form-field">
              <span>Depreciation method</span>
              <select onChange={(event) => onFormChange("depreciation_method", event.target.value)} value={form.depreciation_method}>
                {fixedAssetDepreciationMethods.map((method) => (
                  <option key={method} value={method}>
                    {method}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Useful life months</span>
              <input
                disabled={form.depreciation_method === "None"}
                onChange={(event) => onFormChange("useful_life_months", event.target.value)}
                type="number"
                value={form.useful_life_months}
              />
            </label>
            <label className="form-field">
              <span>Placed in service</span>
              <input
                onChange={(event) => onFormChange("placed_in_service_date", event.target.value)}
                type="date"
                value={form.placed_in_service_date}
              />
            </label>
            <label className="form-field">
              <span>Depreciation start</span>
              <input
                disabled={form.depreciation_method === "None"}
                onChange={(event) => onFormChange("depreciation_start_date", event.target.value)}
                type="date"
                value={form.depreciation_start_date}
              />
            </label>
            <label className="form-field">
              <span>Capitalization</span>
              <select disabled value={form.capitalization_status}>
                {fixedAssetCapitalizationStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Status</span>
              <select disabled value={form.status}>
                {fixedAssetStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Location</span>
              <input onChange={(event) => onFormChange("location", event.target.value)} value={form.location} />
            </label>
            <label className="form-field">
              <span>Department</span>
              <input onChange={(event) => onFormChange("department", event.target.value)} value={form.department} />
            </label>
            <label className="form-field">
              <span>Custodian</span>
              <input onChange={(event) => onFormChange("custodian", event.target.value)} value={form.custodian} />
            </label>
            <label className="form-field">
              <span>Vendor ID</span>
              <input onChange={(event) => onFormChange("vendor_id", event.target.value)} value={form.vendor_id} />
            </label>
            <label className="form-field">
              <span>AP invoice ID</span>
              <input onChange={(event) => onFormChange("ap_invoice_id", event.target.value)} value={form.ap_invoice_id} />
            </label>
            <label className="form-field">
              <span>PO ID</span>
              <input onChange={(event) => onFormChange("po_id", event.target.value)} value={form.po_id} />
            </label>
            <label className="form-field">
              <span>Serial number</span>
              <input onChange={(event) => onFormChange("serial_number", event.target.value)} value={form.serial_number} />
            </label>
            <label className="form-field">
              <span>Manufacturer</span>
              <input onChange={(event) => onFormChange("manufacturer", event.target.value)} value={form.manufacturer} />
            </label>
            <label className="form-field">
              <span>Model</span>
              <input onChange={(event) => onFormChange("model", event.target.value)} value={form.model} />
            </label>
            <AccountCodeField
              accounts={postingAccounts}
              label="Asset account"
              onChange={(value) => onFormChange("asset_account_code", value)}
              value={form.asset_account_code}
            />
            <AccountCodeField
              accounts={postingAccounts}
              label="Accumulated depreciation account"
              onChange={(value) => onFormChange("accumulated_depreciation_account_code", value)}
              value={form.accumulated_depreciation_account_code}
            />
            <AccountCodeField
              accounts={postingAccounts}
              label="Depreciation expense account"
              onChange={(value) => onFormChange("depreciation_expense_account_code", value)}
              value={form.depreciation_expense_account_code}
            />
            <AccountCodeField
              accounts={postingAccounts}
              label="Gain loss account"
              onChange={(value) => onFormChange("gain_loss_account_code", value)}
              value={form.gain_loss_account_code}
            />
            <label className="form-field span-2">
              <span>Description</span>
              <textarea onChange={(event) => onFormChange("description", event.target.value)} rows={2} value={form.description} />
            </label>
            <label className="form-field span-2">
              <span>Notes</span>
              <textarea onChange={(event) => onFormChange("notes", event.target.value)} rows={2} value={form.notes} />
            </label>
            <label className="form-field span-2">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewAsset && (
          <>
            <div className="preview-summary">
              <div>
                <span>Asset</span>
                <strong>
                  {previewAsset.asset_number} - {previewAsset.asset_name}
                </strong>
              </div>
              <div>
                <span>Status</span>
                <strong>
                  {preview.preview.status_before
                    ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                    : preview.preview.status_after}
                </strong>
              </div>
              <div>
                <span>Capitalization</span>
                <strong>{preview.preview.capitalization_status_after}</strong>
              </div>
              <div>
                <span>Depreciable basis</span>
                <strong>{formatMoney(previewAsset.depreciable_basis)}</strong>
              </div>
              <div>
                <span>Net book value</span>
                <strong>{formatMoney(previewAsset.net_book_value)}</strong>
              </div>
            </div>
            <div className="preview-summary">
              <div>
                <span>Posting period</span>
                <strong>{accountingImpact.period_id || "Not selected"}</strong>
              </div>
              <div>
                <span>Capitalized cost</span>
                <strong>{formatMoney(accountingImpact.capitalized_cost)}</strong>
              </div>
              <div>
                <span>Asset account</span>
                <strong>{accountingImpact.asset_account_code || "Not supplied"}</strong>
              </div>
              <div>
                <span>Depreciation ready</span>
                <strong>{depreciationReadiness.eligible_after_capitalization ? "Eligible" : "Not ready"}</strong>
              </div>
              <div>
                <span>Schedule</span>
                <strong>Future workflow</strong>
              </div>
            </div>
          </>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function AccountCodeField({ accounts, label, onChange, value }) {
  return (
    <label className="form-field">
      <span>{label}</span>
      <select onChange={(event) => onChange(event.target.value)} value={value}>
        <option value="">None</option>
        {accounts.map((account) => (
          <option key={account.account_id} value={account.account_code}>
            {account.account_code} - {account.account_name}
          </option>
        ))}
      </select>
    </label>
  );
}

function ApInvoicesTable({ busy, invoices, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Invoice</th>
            <th>Vendor</th>
            <th>Type</th>
            <th>Dates</th>
            <th>Total</th>
            <th>Match</th>
            <th>Approval</th>
            <th>Payment</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {invoices.map((invoice) => (
            <tr key={invoice.ap_invoice_id}>
              <td>
                <div className="stacked-cell">
                  <span>{invoice.invoice_number}</span>
                  <small>{invoice.vendor_invoice_number}</small>
                </div>
              </td>
              <td>{invoice.vendor_id}</td>
              <td>{invoice.invoice_type}</td>
              <td>
                <div className="stacked-cell">
                  <span>{invoice.invoice_date}</span>
                  <small>Due {invoice.due_date}</small>
                </div>
              </td>
              <td>{formatMoney(invoice.total_amount)}</td>
              <td>
                <StatusBadge status={invoice.match_status} />
              </td>
              <td>{invoice.approval_status}</td>
              <td>{invoice.payment_status}</td>
              <td>
                <StatusBadge status={invoice.status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || invoice.status !== "Draft"}
                    onClick={() => onEdit(invoice)}
                    title="Edit draft AP invoice"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {apInvoiceActionsFor(invoice).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(invoice, action, status)}
                      title={label}
                      type="button"
                    >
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

function apInvoiceActionsFor(invoice) {
  if (invoice.status === "Draft") {
    return [
      { action: "submit", status: invoice.invoice_type === "PO-Backed" ? "Pending Match" : "Pending Approval", label: "Submit AP invoice", icon: Play },
      { action: "void", status: "Voided", label: "Void draft AP invoice", icon: Archive },
    ];
  }
  if (invoice.status === "Pending Match" || invoice.status === "Match Exception") {
    return [
      { action: "match", status: "Pending Approval", label: "Match AP invoice", icon: ClipboardCheck },
      { action: "reject", status: "Rejected", label: "Reject AP invoice", icon: Ban },
    ];
  }
  if (invoice.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve AP invoice", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject AP invoice", icon: Ban },
    ];
  }
  if (invoice.status === "Approved") {
    return [{ action: "post", status: "Posted", label: "Post AP invoice", icon: FileOutput }];
  }
  if (invoice.status === "Rejected") {
    return [{ action: "void", status: "Voided", label: "Void rejected AP invoice", icon: Archive }];
  }
  return [];
}

function apInvoiceActionTitle(action) {
  const titles = {
    submit: "Submit AP Invoice",
    match: "Match AP Invoice",
    approve: "Approve AP Invoice",
    reject: "Reject AP Invoice",
    post: "Post AP Invoice",
    void: "Void AP Invoice",
  };
  return titles[action] ?? "AP Invoice Action";
}

function ArInvoicesTable({ busy, invoices, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Invoice</th>
            <th>Customer</th>
            <th>Dates</th>
            <th>Total</th>
            <th>Open</th>
            <th>Approval</th>
            <th>Payment</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {invoices.map((invoice) => (
            <tr key={invoice.ar_invoice_id}>
              <td>{invoice.invoice_number}</td>
              <td>
                <div className="stacked-cell">
                  <span>{invoice.customer_number || invoice.customer_id}</span>
                  <small>{invoice.customer_id}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{invoice.invoice_date}</span>
                  <small>Due {invoice.due_date}</small>
                </div>
              </td>
              <td>{formatMoney(invoice.total_amount)}</td>
              <td>{formatMoney(invoice.open_amount)}</td>
              <td>{invoice.approval_status}</td>
              <td>{invoice.payment_status}</td>
              <td>
                <StatusBadge status={invoice.status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || invoice.status !== "Draft"}
                    onClick={() => onEdit(invoice)}
                    title="Edit draft AR invoice"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {arInvoiceActionsFor(invoice).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(invoice, action, status)}
                      title={label}
                      type="button"
                    >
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

function arInvoiceActionsFor(invoice) {
  if (invoice.status === "Draft") {
    return [
      { action: "submit", status: "Pending Approval", label: "Submit AR invoice", icon: Play },
      { action: "void", status: "Voided", label: "Void draft AR invoice", icon: Archive },
    ];
  }
  if (invoice.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve AR invoice", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject AR invoice", icon: Ban },
    ];
  }
  if (invoice.status === "Approved") {
    return [{ action: "post", status: "Posted", label: "Post AR invoice", icon: FileOutput }];
  }
  if (invoice.status === "Rejected") {
    return [{ action: "void", status: "Voided", label: "Void rejected AR invoice", icon: Archive }];
  }
  return [];
}

function arInvoiceActionTitle(action) {
  const titles = {
    submit: "Submit AR Invoice",
    approve: "Approve AR Invoice",
    reject: "Reject AR Invoice",
    post: "Post AR Invoice",
    void: "Void AR Invoice",
  };
  return titles[action] ?? "AR Invoice Action";
}

function CashReceiptsTable({ busy, cashReceipts, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Receipt</th>
            <th>Customer</th>
            <th>Dates</th>
            <th>Method</th>
            <th>Receipt</th>
            <th>Applied</th>
            <th>Unapplied</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {cashReceipts.map((receipt) => (
            <tr key={receipt.cash_receipt_id}>
              <td>{receipt.receipt_number}</td>
              <td>
                <div className="stacked-cell">
                  <span>{receipt.customer_number || receipt.customer_id}</span>
                  <small>{receipt.customer_id}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{receipt.receipt_date}</span>
                  <small>{receipt.posting_date ? `Posted ${receipt.posting_date}` : "Not posted"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{receipt.payment_method}</span>
                  <small>{receipt.payment_reference || "No reference"}</small>
                </div>
              </td>
              <td>{formatMoney(receipt.receipt_amount)}</td>
              <td>{formatMoney(receipt.applied_amount)}</td>
              <td>{formatMoney(receipt.unapplied_amount)}</td>
              <td>
                <StatusBadge status={receipt.status} />
              </td>
              <td>{receipt.updated_at || receipt.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || receipt.status !== "Draft"}
                    onClick={() => onEdit(receipt)}
                    title="Edit draft cash receipt"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {cashReceiptActionsFor(receipt).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(receipt, action, status)}
                      title={label}
                      type="button"
                    >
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

function cashReceiptActionsFor(receipt) {
  if (receipt.status === "Draft") {
    return [{ action: "post", status: "Posted", label: "Post cash receipt", icon: FileOutput }];
  }
  if (receipt.status === "Posted") {
    return [{ action: "void", status: "Voided", label: "Void cash receipt", icon: Archive }];
  }
  return [];
}

function cashReceiptActionTitle(action) {
  const titles = {
    post: "Post Cash Receipt",
    void: "Void Cash Receipt",
  };
  return titles[action] ?? "Cash Receipt Action";
}

function CustomersTable({ busy, customers, onEdit, onStatusChange }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Customer</th>
            <th>Name</th>
            <th>Type</th>
            <th>Terms</th>
            <th>Currency</th>
            <th>Credit limit</th>
            <th>Invoice</th>
            <th>Credit hold</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {customers.map((customer) => (
            <tr key={customer.customer_id}>
              <td>{customer.customer_number}</td>
              <td>{customer.customer_name}</td>
              <td>{customer.customer_type}</td>
              <td>{customer.payment_terms}</td>
              <td>{customer.default_currency}</td>
              <td>{formatMoney(customer.credit_limit)}</td>
              <td>{customer.invoice_eligible ? "Eligible" : "Not eligible"}</td>
              <td>{customer.credit_hold ? "On hold" : "Clear"}</td>
              <td>
                <StatusBadge status={customer.status} />
              </td>
              <td>{customer.updated_at || customer.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy}
                    onClick={() => onEdit(customer)}
                    title="Edit customer"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {customerStatusActionsFor(customer).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(customer, status)}
                      title={label}
                      type="button"
                    >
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

function customerStatusActionsFor(customer) {
  if (customer.status === "Draft") {
    return [
      { status: "Active", label: "Activate customer", icon: CheckCircle2 },
      { status: "Inactive", label: "Set customer inactive", icon: Archive },
    ];
  }
  if (customer.status === "Active") {
    return [
      { status: "Credit Hold", label: "Place customer on credit hold", icon: Ban },
      { status: "Blocked", label: "Block customer", icon: Lock },
      { status: "Inactive", label: "Set customer inactive", icon: Archive },
    ];
  }
  if (customer.status === "Credit Hold") {
    return [
      { status: "Active", label: "Release credit hold", icon: Unlock },
      { status: "Blocked", label: "Block customer", icon: Lock },
      { status: "Inactive", label: "Set customer inactive", icon: Archive },
    ];
  }
  if (customer.status === "Blocked") {
    return [
      { status: "Credit Hold", label: "Move customer to credit hold", icon: Ban },
      { status: "Inactive", label: "Set customer inactive", icon: Archive },
    ];
  }
  return [];
}

function VendorsTable({ busy, onEdit, onStatusChange, vendors }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Vendor</th>
            <th>Name</th>
            <th>Type</th>
            <th>Terms</th>
            <th>Currency</th>
            <th>Contact</th>
            <th>Eligible</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {vendors.map((vendor) => (
            <tr key={vendor.vendor_id}>
              <td>{vendor.vendor_number}</td>
              <td>{vendor.vendor_name}</td>
              <td>{vendor.vendor_type}</td>
              <td>{vendor.payment_terms}</td>
              <td>{vendor.default_currency}</td>
              <td>{vendor.contact_name || vendor.contact_email || "Not set"}</td>
              <td>{vendor.transaction_eligible ? "Eligible" : "Not eligible"}</td>
              <td>
                <StatusBadge status={vendor.status} />
              </td>
              <td>{vendor.updated_at || vendor.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy}
                    onClick={() => onEdit(vendor)}
                    title="Edit vendor"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {vendorStatusActionsFor(vendor).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(vendor, status)}
                      title={label}
                      type="button"
                    >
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

function vendorStatusActionsFor(vendor) {
  if (vendor.status === "Draft") {
    return [
      { status: "Active", label: "Activate vendor", icon: CheckCircle2 },
      { status: "Inactive", label: "Set vendor inactive", icon: Archive },
    ];
  }
  if (vendor.status === "Active") {
    return [
      { status: "On Hold", label: "Place vendor on hold", icon: Ban },
      { status: "Blocked", label: "Block vendor", icon: Lock },
      { status: "Inactive", label: "Set vendor inactive", icon: Archive },
    ];
  }
  if (vendor.status === "On Hold") {
    return [
      { status: "Active", label: "Release vendor hold", icon: Unlock },
      { status: "Blocked", label: "Block vendor", icon: Lock },
      { status: "Inactive", label: "Set vendor inactive", icon: Archive },
    ];
  }
  if (vendor.status === "Blocked") {
    return [
      { status: "On Hold", label: "Move vendor to on hold", icon: Ban },
      { status: "Inactive", label: "Set vendor inactive", icon: Archive },
    ];
  }
  return [];
}

function ProcurementPage({
  accounts,
  orderBusy,
  orderErrors,
  orderForm,
  orderLoading,
  orderModal,
  orderPreview,
  orders,
  receiptBusy,
  receiptErrors,
  receiptForm,
  receiptLoading,
  receiptModal,
  receiptPreview,
  receipts,
  requisitionBusy,
  requisitionErrors,
  requisitionForm,
  requisitionLoading,
  requisitionModal,
  onAddLine,
  onAddOrderLine,
  onCloseModal,
  onCloseOrderModal,
  onCloseReceiptModal,
  onCommit,
  onCommitOrder,
  onCommitReceipt,
  onCreate,
  onCreateOrder,
  onCreateOrderFromRequisition,
  onCreateReceipt,
  onEdit,
  onEditOrder,
  onFormChange,
  onLineChange,
  onOrderFormChange,
  onOrderLineChange,
  onOrderStatusChange,
  onPreview,
  onPreviewOrder,
  onPreviewReceipt,
  onReceiptFormChange,
  onReceiptLineChange,
  onRefresh,
  onRefreshOrders,
  onRefreshReceipts,
  onRemoveOrderLine,
  onRemoveReceiptLine,
  onRemoveLine,
  onStatusChange,
  onVoidReceipt,
  preview,
  requisitions,
  vendors,
}) {
  const sortedRequisitions = [...requisitions].sort((left, right) =>
    String(right.requested_date).localeCompare(String(left.requested_date)) ||
    String(right.requisition_number).localeCompare(String(left.requisition_number)),
  );
  const sortedOrders = [...orders].sort((left, right) =>
    String(right.order_date).localeCompare(String(left.order_date)) ||
    String(right.po_number).localeCompare(String(left.po_number)),
  );
  const sortedReceipts = [...receipts].sort((left, right) =>
    String(right.received_date).localeCompare(String(left.received_date)) ||
    String(right.receipt_number).localeCompare(String(left.receipt_number)),
  );
  const approvedForPo = requisitions.filter((requisition) => requisition.status === "Approved");
  const receivingEligibleOrders = orders.filter((order) => order.receiving_eligible);
  const pendingCount = requisitions.filter((requisition) => requisition.status === "Pending Approval").length;
  const pendingPoCount = orders.filter((order) => order.status === "Pending Approval").length;
  const postedReceiptCount = receipts.filter((receipt) => receipt.status === "Posted").length;
  const totalReceivedQuantity = receipts.reduce(
    (total, receipt) => total + Number(receipt.total_quantity_received || 0),
    0,
  );

  return (
    <>
      <section className="status-strip compact" aria-label="Procurement workflow status">
        <Metric label="Requisitions" value={formatNumber(requisitions.length)} tone="teal" />
        <Metric label="PO eligible" value={formatNumber(approvedForPo.length)} tone="green" />
        <Metric label="Purchase orders" value={formatNumber(orders.length)} tone="teal" />
        <Metric label="Pending approvals" value={formatNumber(pendingCount + pendingPoCount)} tone="amber" />
        <Metric label="Receiving eligible" value={formatNumber(receivingEligibleOrders.length)} tone="green" />
        <Metric label="Posted receipts" value={formatNumber(postedReceiptCount)} tone="teal" />
        <Metric label="Received qty" value={formatNumber(totalReceivedQuantity)} tone="violet" />
      </section>

      <section className="content-grid">
        <Panel title="Purchase Requisitions" meta={requisitionLoading ? "loading" : `${requisitions.length} requisitions`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Capture internal purchase requests with line-level detail, approval threshold visibility, non-mutating previews, and confirmed commits before PO conversion.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={requisitionBusy} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact primary" disabled={requisitionBusy} onClick={onCreate} type="button">
                <Plus size={16} />
                <span>Create Requisition</span>
              </button>
            </div>
          </div>

          {requisitionErrors.length > 0 && !requisitionModal && <ValidationErrors errors={requisitionErrors} />}

          {sortedRequisitions.length ? (
            <PurchaseRequisitionsTable
              busy={requisitionBusy || orderBusy}
              onEdit={onEdit}
              onCreatePoFromRequisition={onCreateOrderFromRequisition}
              onStatusChange={onStatusChange}
              requisitions={sortedRequisitions}
            />
          ) : (
            <div className="empty-state tall">
              No purchase requisitions exist yet. Create a draft request before purchase order conversion, receiving, and invoice matching.
            </div>
          )}
        </Panel>

        <Panel title="Procurement Control" meta="ERP-04 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, edit, submit, approve, reject, and cancel actions validate before writing."],
              ["Approval", formatMoney(requisitionApprovalThreshold), "Static threshold scaffold; ERP Admin rules will make this configurable later."],
              ["PO Conversion", "Active", "Approved requisitions can create Draft purchase orders and then become Converted to PO."],
              ["Receiving", "Active", "Issued and partially received POs can create posted receipt records with audit append."],
            ]}
          />
          <div className="status-detail">
            <strong>PO revisions, payment reversals, and inventory updates remain future workflows.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Purchase Orders" meta={orderLoading ? "loading" : `${orders.length} purchase orders`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Create vendor-backed purchase orders, convert approved requisitions, move through approval, issue to suppliers, and preserve audit-ready CSV records.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={orderBusy} onClick={onRefreshOrders} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact"
                disabled={orderBusy || approvedForPo.length === 0}
                onClick={() => onCreateOrderFromRequisition()}
                type="button"
              >
                <ClipboardCheck size={16} />
                <span>Create From Requisition</span>
              </button>
              <button className="control-button compact primary" disabled={orderBusy} onClick={onCreateOrder} type="button">
                <Plus size={16} />
                <span>Create PO</span>
              </button>
            </div>
          </div>

          {orderErrors.length > 0 && !orderModal && <ValidationErrors errors={orderErrors} />}

          {sortedOrders.length ? (
            <PurchaseOrdersTable
              busy={orderBusy}
              onEdit={onEditOrder}
              onStatusChange={onOrderStatusChange}
              orders={sortedOrders}
            />
          ) : (
            <div className="empty-state tall">
              No purchase orders exist yet. Create a direct PO or convert an approved requisition before receiving and invoice matching are activated.
            </div>
          )}
        </Panel>

        <Panel title="Purchase Order Control" meta="ERP-04 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Create, conversion, edit, and status actions validate before writing CSV data."],
              ["Commit", "Confirmed", "Commit actions send X-Confirm-Generation: true before persistence and audit append."],
              ["Receiving", "Active", "Issued and partially received POs expose remaining quantities to the Receiving workflow."],
              ["Invoice Match", "Active", "Receipt-backed quantities feed PO-backed AP invoice matching."],
            ]}
          />
          <div className="status-detail">
            <strong>Issued POs are locked from edits until a future revision workflow is implemented.</strong>
          </div>
        </Panel>
      </section>

      <section className="content-grid">
        <Panel title="Receiving" meta={receiptLoading ? "loading" : `${receipts.length} receipts`} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Post receipts against issued POs, capture accepted or rejected quantity, update PO receipts, and control voids.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={receiptBusy} onClick={onRefreshReceipts} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={receiptBusy || receivingEligibleOrders.length === 0}
                onClick={() => onCreateReceipt()}
                type="button"
              >
                <PackageSearch size={16} />
                <span>Create Receipt</span>
              </button>
            </div>
          </div>

          {receiptErrors.length > 0 && !receiptModal && <ValidationErrors errors={receiptErrors} />}

          {sortedReceipts.length ? (
            <ReceiptsTable
              busy={receiptBusy}
              onVoid={onVoidReceipt}
              receipts={sortedReceipts}
            />
          ) : (
            <div className="empty-state tall">
              No receipts exist yet. Issue a purchase order, then post receiving against the remaining PO line quantities.
            </div>
          )}
        </Panel>

        <Panel title="Receiving Control" meta="ERP-04 active">
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Receipt create and void paths validate without mutating receipt or PO CSV data."],
              ["Commit", "Confirmed", "Posted receipts require X-Confirm-Generation: true and append Procurement Receiving audit events."],
              ["PO Quantities", "Updating", "Receipt commits update PO line quantity_received and recalculate Partially Received or Received status."],
              ["Matching", "Active", "Receipt-backed PO quantities are exposed to AP invoice matching."],
            ]}
          />
          <div className="status-detail">
            <strong>Over-receipt tolerances remain a future ERP Administration configuration.</strong>
          </div>
        </Panel>
      </section>

      {requisitionModal && (
        <PurchaseRequisitionModal
          accounts={accounts}
          busy={requisitionBusy}
          errors={requisitionErrors}
          form={requisitionForm}
          modal={requisitionModal}
          onAddLine={onAddLine}
          onClose={onCloseModal}
          onCommit={onCommit}
          onFormChange={onFormChange}
          onLineChange={onLineChange}
          onPreview={onPreview}
          onRemoveLine={onRemoveLine}
          preview={preview}
          vendors={vendors}
        />
      )}
      {orderModal && (
        <PurchaseOrderModal
          accounts={accounts}
          approvedRequisitions={approvedForPo}
          busy={orderBusy}
          errors={orderErrors}
          form={orderForm}
          modal={orderModal}
          onAddLine={onAddOrderLine}
          onClose={onCloseOrderModal}
          onCommit={onCommitOrder}
          onFormChange={onOrderFormChange}
          onLineChange={onOrderLineChange}
          onPreview={onPreviewOrder}
          onRemoveLine={onRemoveOrderLine}
          preview={orderPreview}
          vendors={vendors}
        />
      )}
      {receiptModal && (
        <ReceiptModal
          busy={receiptBusy}
          eligibleOrders={receivingEligibleOrders}
          errors={receiptErrors}
          form={receiptForm}
          modal={receiptModal}
          onClose={onCloseReceiptModal}
          onCommit={onCommitReceipt}
          onFormChange={onReceiptFormChange}
          onLineChange={onReceiptLineChange}
          onPreview={onPreviewReceipt}
          onRemoveLine={onRemoveReceiptLine}
          preview={receiptPreview}
        />
      )}
    </>
  );
}

function PurchaseRequisitionsTable({ busy, onCreatePoFromRequisition, onEdit, onStatusChange, requisitions }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Requisition</th>
            <th>Requester</th>
            <th>Department</th>
            <th>Needed by</th>
            <th>Lines</th>
            <th>Total</th>
            <th>Approval</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {requisitions.map((requisition) => (
            <tr key={requisition.requisition_id}>
              <td>{requisition.requisition_number}</td>
              <td>{requisition.requester}</td>
              <td>{requisition.department || requisition.cost_center}</td>
              <td>{requisition.needed_by_date}</td>
              <td>{formatNumber(requisition.line_count ?? 0)}</td>
              <td>{formatMoney(requisition.total_amount)}</td>
              <td>{requisition.approval_status}</td>
              <td>
                <StatusBadge status={requisition.status} />
              </td>
              <td>{requisition.updated_at || requisition.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || requisition.status !== "Draft"}
                    onClick={() => onEdit(requisition)}
                    title="Edit draft requisition"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={busy || requisition.status !== "Approved"}
                    onClick={() => onCreatePoFromRequisition(requisition)}
                    title="Create purchase order from approved requisition"
                    type="button"
                  >
                    <ClipboardCheck size={15} />
                  </button>
                  {purchaseRequisitionActionsFor(requisition).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onStatusChange(requisition, action, status)}
                      title={label}
                      type="button"
                    >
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

function purchaseRequisitionActionsFor(requisition) {
  if (requisition.status === "Draft") {
    return [
      { action: "submit", status: "Pending Approval", label: "Submit requisition", icon: Play },
      { action: "cancel", status: "Canceled", label: "Cancel requisition", icon: Archive },
    ];
  }
  if (requisition.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve requisition", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject requisition", icon: Ban },
    ];
  }
  if (requisition.status === "Rejected") {
    return [{ action: "cancel", status: "Canceled", label: "Cancel rejected requisition", icon: Archive }];
  }
  return [];
}

function requisitionActionTitle(action) {
  const titles = {
    submit: "Submit Requisition",
    approve: "Approve Requisition",
    reject: "Reject Requisition",
    cancel: "Cancel Requisition",
  };
  return titles[action] ?? "Requisition Action";
}

function PurchaseOrdersTable({ busy, onEdit, onStatusChange, orders }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>PO</th>
            <th>Vendor</th>
            <th>Buyer</th>
            <th>Department</th>
            <th>Delivery</th>
            <th>Lines</th>
            <th>Received</th>
            <th>Total</th>
            <th>Approval</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((order) => (
            <tr key={order.po_id}>
              <td>{order.po_number}</td>
              <td>{order.vendor_id}</td>
              <td>{order.buyer}</td>
              <td>{order.department || order.cost_center}</td>
              <td>{order.expected_delivery_date}</td>
              <td>{formatNumber(order.line_count ?? 0)}</td>
              <td>
                <div className="stacked-cell">
                  <span>
                    {formatNumber(order.quantity_received_total ?? 0)} / {formatNumber(order.quantity_ordered_total ?? 0)}
                  </span>
                  <small>
                    {order.receiving_eligible
                      ? `${formatNumber(order.quantity_remaining_total ?? 0)} remaining`
                      : order.status === "Received"
                      ? "Fully received"
                      : "Not eligible"}
                  </small>
                </div>
              </td>
              <td>{formatMoney(order.total_amount)}</td>
              <td>{order.approval_status}</td>
              <td>
                <StatusBadge status={order.status} />
              </td>
              <td>{order.updated_at || order.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || order.status !== "Draft"}
                    onClick={() => onEdit(order)}
                    title="Edit draft purchase order"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {purchaseOrderActionsFor(order).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onStatusChange(order, action, status)}
                      title={label}
                      type="button"
                    >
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

function purchaseOrderActionsFor(order) {
  if (order.status === "Draft") {
    return [
      { action: "submit", status: "Pending Approval", label: "Submit purchase order", icon: Play },
      { action: "cancel", status: "Canceled", label: "Cancel purchase order", icon: Archive },
    ];
  }
  if (order.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve purchase order", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject purchase order", icon: Ban },
    ];
  }
  if (order.status === "Approved") {
    return [
      { action: "issue", status: "Issued", label: "Issue purchase order", icon: FileOutput },
      { action: "cancel", status: "Canceled", label: "Cancel approved purchase order", icon: Archive },
    ];
  }
  if (order.status === "Rejected") {
    return [{ action: "cancel", status: "Canceled", label: "Cancel rejected purchase order", icon: Archive }];
  }
  return [];
}

function purchaseOrderActionTitle(action) {
  const titles = {
    submit: "Submit Purchase Order",
    approve: "Approve Purchase Order",
    reject: "Reject Purchase Order",
    issue: "Issue Purchase Order",
    cancel: "Cancel Purchase Order",
  };
  return titles[action] ?? "Purchase Order Action";
}

function ReceiptsTable({ busy, onVoid, receipts }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Receipt</th>
            <th>PO</th>
            <th>Vendor</th>
            <th>Received date</th>
            <th>Receiver</th>
            <th>Lines</th>
            <th>Quantity</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {receipts.map((receipt) => (
            <tr key={receipt.receipt_id}>
              <td>{receipt.receipt_number}</td>
              <td>
                <div className="stacked-cell">
                  <span>{receipt.po_number || receipt.po_id}</span>
                  <small>{receipt.po_id}</small>
                </div>
              </td>
              <td>{receipt.vendor_id || "Not assigned"}</td>
              <td>{receipt.received_date}</td>
              <td>{receipt.receiver}</td>
              <td>{formatNumber(receipt.line_count ?? 0)}</td>
              <td>{formatNumber(receipt.total_quantity_received ?? 0)}</td>
              <td>
                <StatusBadge status={receipt.status} />
              </td>
              <td>{receipt.updated_at || receipt.created_at || receipt.posted_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || receipt.status !== "Posted"}
                    onClick={() => onVoid(receipt)}
                    title="Void posted receipt"
                    type="button"
                  >
                    <Archive size={15} />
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

function ReceiptModal({
  busy,
  eligibleOrders,
  errors,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewReceipt = preview?.preview?.receipt;
  const previewLines = preview?.preview?.lines ?? [];
  const previewQuantity = previewLines.reduce((total, line) => total + Number(line.quantity_received || 0), 0);
  const selectedOrder = modal.order ?? eligibleOrders.find((order) => order.po_id === form.po_id);
  const selectorOrders = selectedOrder && !eligibleOrders.some((order) => order.po_id === selectedOrder.po_id)
    ? [selectedOrder, ...eligibleOrders]
    : eligibleOrders;

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Receiving</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "void" ? (
          <div className="status-change-summary">
            <span>Requested reversal</span>
            <strong>
              {modal.receipt.receipt_number} from {modal.receipt.status} to Voided
            </strong>
            <p>
              Voiding reverses receipt-backed PO quantities, recalculates PO receiving status, and appends a Procurement Receiving audit event.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            <label className="form-field">
              <span>Void reason</span>
              <input
                onChange={(event) => onFormChange("void_reason", event.target.value)}
                value={form.void_reason}
              />
            </label>
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Receipt number</span>
                <input
                  onChange={(event) => onFormChange("receipt_number", event.target.value)}
                  value={form.receipt_number}
                />
              </label>
              <label className="form-field">
                <span>Purchase order</span>
                <select
                  disabled={busy}
                  onChange={(event) => onFormChange("po_id", event.target.value)}
                  value={form.po_id}
                >
                  <option value="">Select PO</option>
                  {selectorOrders.map((order) => (
                    <option key={order.po_id} value={order.po_id}>
                      {order.po_number} - {order.vendor_id}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Received date</span>
                <input
                  onChange={(event) => onFormChange("received_date", event.target.value)}
                  type="date"
                  value={form.received_date}
                />
              </label>
              <label className="form-field">
                <span>Receiver</span>
                <input
                  onChange={(event) => onFormChange("receiver", event.target.value)}
                  value={form.receiver}
                />
              </label>
              <label className="form-field">
                <span>Packing slip</span>
                <input
                  onChange={(event) => onFormChange("packing_slip_number", event.target.value)}
                  value={form.packing_slip_number}
                />
              </label>
              <label className="form-field">
                <span>Carrier</span>
                <input
                  onChange={(event) => onFormChange("carrier", event.target.value)}
                  value={form.carrier}
                />
              </label>
              <label className="form-field">
                <span>Tracking</span>
                <input
                  onChange={(event) => onFormChange("tracking_number", event.target.value)}
                  value={form.tracking_number}
                />
              </label>
              <label className="form-field">
                <span>Actor</span>
                <input
                  onChange={(event) => onFormChange("actor", event.target.value)}
                  type="email"
                  value={form.actor}
                />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input
                  onChange={(event) => onFormChange("notes", event.target.value)}
                  value={form.notes}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Receipt Lines</span>
                  <strong>Remaining quantity is calculated from ordered, previously received, and current receipt quantities</strong>
                </div>
              </div>
              <div className="receipt-line-grid header" aria-hidden="true">
                <span>Description</span>
                <span>Ordered</span>
                <span>Prev received</span>
                <span>Receive</span>
                <span>Accepted</span>
                <span>Rejected</span>
                <span>Remaining</span>
                <span>Reject reason</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="receipt-line-grid" key={`${line.po_line_id || "receipt-line"}-${index + 1}`}>
                  <output aria-label={`Receipt line ${index + 1} description`}>{line.item_description || line.po_line_id}</output>
                  <output aria-label={`Receipt line ${index + 1} ordered`}>{formatNumber(line.quantity_ordered)}</output>
                  <output aria-label={`Receipt line ${index + 1} previously received`}>
                    {formatNumber(line.quantity_previously_received)}
                  </output>
                  <input
                    aria-label={`Receipt line ${index + 1} quantity received`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity_received", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity_received}
                  />
                  <input
                    aria-label={`Receipt line ${index + 1} accepted quantity`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity_accepted", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity_accepted}
                  />
                  <input
                    aria-label={`Receipt line ${index + 1} rejected quantity`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity_rejected", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity_rejected}
                  />
                  <output aria-label={`Receipt line ${index + 1} remaining after receipt`}>
                    {formatNumber(receiptLineRemainingAfter(line))}
                  </output>
                  <input
                    aria-label={`Receipt line ${index + 1} rejection reason`}
                    onChange={(event) => onLineChange(index, "rejection_reason", event.target.value)}
                    value={line.rejection_reason}
                  />
                  <input
                    aria-label={`Receipt line ${index + 1} memo`}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy || form.lines.length <= 1}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className="journal-totals balanced">
              <div>
                <span>Lines</span>
                <strong>{formatNumber(form.lines.length)}</strong>
              </div>
              <div>
                <span>Receiving now</span>
                <strong>{formatNumber(receiptTotals(form))}</strong>
              </div>
              <div>
                <span>PO status</span>
                <strong>{selectedOrder?.status ?? "Select PO"}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewReceipt && (
          <div className="preview-summary">
            <div>
              <span>Receipt</span>
              <strong>{previewReceipt.receipt_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>PO status</span>
              <strong>
                {preview.preview.prior_po_status
                  ? `${preview.preview.prior_po_status} to ${preview.preview.new_po_status}`
                  : preview.preview.new_po_status}
              </strong>
            </div>
            <div>
              <span>Quantity</span>
              <strong>{formatNumber(previewQuantity)}</strong>
            </div>
            <div>
              <span>Lines</span>
              <strong>{formatNumber(previewLines.length)}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function ChartAccountsTable({ accounts, busy, onEdit, onStatusChange }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Account</th>
            <th>Name</th>
            <th>Type</th>
            <th>Normal balance</th>
            <th>Parent</th>
            <th>Posting</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {accounts.map((account) => (
            <tr key={account.account_id}>
              <td>{account.account_code}</td>
              <td>{account.account_name}</td>
              <td>{account.account_type}</td>
              <td>{account.normal_balance}</td>
              <td>{account.parent_account_code || "None"}</td>
              <td>{account.is_posting_account ? "Yes" : "No"}</td>
              <td>
                <StatusBadge status={account.status} />
              </td>
              <td>{account.updated_at || account.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || account.status === "Retired"}
                    onClick={() => onEdit(account)}
                    title="Edit account"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {statusActionsFor(account).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={status}
                      onClick={() => onStatusChange(account, status)}
                      title={label}
                      type="button"
                    >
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

function statusActionsFor(account) {
  if (account.status === "Retired") return [];
  if (account.status === "Draft") {
    return [
      { status: "Active", label: "Activate account", icon: CheckCircle2 },
      { status: "Blocked", label: "Block account", icon: Ban },
      { status: "Retired", label: "Retire account", icon: Archive },
    ];
  }
  if (account.status === "Active") {
    return [
      { status: "Blocked", label: "Block account", icon: Ban },
      { status: "Retired", label: "Retire account", icon: Archive },
    ];
  }
  if (account.status === "Blocked") {
    return [
      { status: "Active", label: "Activate account", icon: CheckCircle2 },
      { status: "Retired", label: "Retire account", icon: Archive },
    ];
  }
  return [];
}

function StatusBadge({ status }) {
  return <span className={`status-badge ${String(status).toLowerCase()}`}>{status}</span>;
}

function FiscalPeriodsTable({ busy, onEdit, onStatusChange, periods }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Fiscal year</th>
            <th>Period</th>
            <th>Name</th>
            <th>Start</th>
            <th>End</th>
            <th>Adjustment</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {periods.map((period) => (
            <tr key={period.period_id}>
              <td>{period.fiscal_year}</td>
              <td>{period.period_number}</td>
              <td>{period.period_name}</td>
              <td>{period.start_date}</td>
              <td>{period.end_date}</td>
              <td>{period.is_adjustment_period ? "Yes" : "No"}</td>
              <td>
                <StatusBadge status={period.status} />
              </td>
              <td>{period.updated_at || period.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || period.status === "Closed"}
                    onClick={() => onEdit(period)}
                    title="Edit fiscal period"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {fiscalPeriodActionsFor(period).map(({ icon: Icon, label, reopen, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={`${status}-${label}`}
                      onClick={() => onStatusChange(period, status, { reopen })}
                      title={label}
                      type="button"
                    >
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

function fiscalPeriodActionsFor(period) {
  if (period.status === "Future") {
    return [{ status: "Open", label: "Open period", icon: CheckCircle2 }];
  }
  if (period.status === "Open") {
    return [{ status: "Soft Closed", label: "Soft close period", icon: Ban }];
  }
  if (period.status === "Soft Closed") {
    return [
      { status: "Open", label: "Reopen soft-closed period", icon: Unlock },
      { status: "Closed", label: "Close period", icon: Lock },
    ];
  }
  if (period.status === "Closed") {
    return [{ status: "Open", label: "Reopen closed period", icon: Unlock, reopen: true }];
  }
  return [];
}

function JournalEntriesTable({ busy, journals, onAction, onEdit }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Journal</th>
            <th>Journal date</th>
            <th>Posting date</th>
            <th>Period</th>
            <th>Description</th>
            <th>Debit</th>
            <th>Credit</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {journals.map((journal) => (
            <tr key={journal.journal_id}>
              <td>{journal.journal_number}</td>
              <td>{journal.journal_date}</td>
              <td>{journal.posting_date}</td>
              <td>{journal.period_id}</td>
              <td>{journal.description}</td>
              <td>{formatMoney(journal.total_debit)}</td>
              <td>{formatMoney(journal.total_credit)}</td>
              <td>
                <StatusBadge status={journal.status} />
              </td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || journal.status !== "Draft"}
                    onClick={() => onEdit(journal)}
                    title="Edit draft journal"
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {journalEntryActionsFor(journal).map(({ action, icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy}
                      key={action}
                      onClick={() => onAction(journal, action, status)}
                      title={label}
                      type="button"
                    >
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

function journalEntryActionsFor(journal) {
  if (journal.status === "Draft") {
    return [
      { action: "submit", status: "Pending Approval", label: "Submit journal", icon: Play },
      { action: "void", status: "Voided", label: "Void journal", icon: Archive },
    ];
  }
  if (journal.status === "Pending Approval") {
    return [
      { action: "approve", status: "Approved", label: "Approve journal", icon: CheckCircle2 },
      { action: "reject", status: "Rejected", label: "Reject journal", icon: Ban },
    ];
  }
  if (journal.status === "Approved") {
    return [{ action: "post", status: "Posted", label: "Post journal", icon: Save }];
  }
  if (journal.status === "Rejected") {
    return [
      { action: "return-draft", status: "Draft", label: "Return journal to Draft", icon: Unlock },
      { action: "void", status: "Voided", label: "Void journal", icon: Archive },
    ];
  }
  return [];
}

function journalActionTitle(action) {
  const titles = {
    submit: "Submit Journal",
    approve: "Approve Journal",
    reject: "Reject Journal",
    post: "Post Journal",
    void: "Void Journal",
    "return-draft": "Return Journal to Draft",
  };
  return titles[action] ?? "Journal Action";
}

function ChartAccountModal({
  busy,
  errors,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewAccount = preview?.preview?.account;

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Chart of Accounts</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.account.account_code} from {modal.account.status} to {modal.targetStatus}
            </strong>
            <p>
              Status changes are previewed first and only persist after confirmed commit. Blocked and Retired accounts are never postable.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {modal.targetStatus === "Retired" && (
              <label className="form-field">
                <span>Retired date</span>
                <input
                  onChange={(event) => onFormChange("retired_date", event.target.value)}
                  type="date"
                  value={form.retired_date}
                />
              </label>
            )}
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Account code</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("account_code", event.target.value)}
                value={form.account_code}
              />
            </label>
            <label className="form-field">
              <span>Account name</span>
              <input
                onChange={(event) => onFormChange("account_name", event.target.value)}
                value={form.account_name}
              />
            </label>
            <label className="form-field">
              <span>Account type</span>
              <select
                onChange={(event) => onFormChange("account_type", event.target.value)}
                value={form.account_type}
              >
                {chartAccountTypes.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Normal balance</span>
              <select
                onChange={(event) => onFormChange("normal_balance", event.target.value)}
                value={form.normal_balance}
              >
                {normalBalances.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Parent account code</span>
              <input
                onChange={(event) => onFormChange("parent_account_code", event.target.value)}
                placeholder="Optional"
                value={form.parent_account_code}
              />
            </label>
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select
                  onChange={(event) => onFormChange("status", event.target.value)}
                  value={form.status}
                >
                  {chartAccountStatuses.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Effective date</span>
              <input
                onChange={(event) => onFormChange("effective_date", event.target.value)}
                type="date"
                value={form.effective_date}
              />
            </label>
            <label className="form-field">
              <span>Retired date</span>
              <input
                onChange={(event) => onFormChange("retired_date", event.target.value)}
                type="date"
                value={form.retired_date}
              />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            <label className="checkbox-field">
              <input
                checked={Boolean(form.is_posting_account)}
                onChange={(event) => onFormChange("is_posting_account", event.target.checked)}
                type="checkbox"
              />
              <span>Posting account</span>
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewAccount && (
          <div className="preview-summary">
            <div>
              <span>Account</span>
              <strong>
                {previewAccount.account_code} - {previewAccount.account_name}
              </strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Posting</span>
              <strong>{preview.preview.postable_after_commit ? "Yes" : "No"}</strong>
            </div>
            <div>
              <span>Impact</span>
              <strong>{preview.impact_summary.audit_event === "will_append_on_commit" ? "Audit event ready" : "No write"}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function FiscalPeriodModal({
  busy,
  errors,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewPeriod = preview?.preview?.period;

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Fiscal Periods</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.period.period_name} from {modal.period.status} to {modal.targetStatus}
            </strong>
            <p>
              Fiscal-period status changes are previewed before commit. Closed periods require an explicit reopen action before returning to Open.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Fiscal year</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("fiscal_year", event.target.value)}
                value={form.fiscal_year}
              />
            </label>
            <label className="form-field">
              <span>Period number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("period_number", event.target.value)}
                value={form.period_number}
              />
            </label>
            <label className="form-field">
              <span>Period name</span>
              <input
                onChange={(event) => onFormChange("period_name", event.target.value)}
                value={form.period_name}
              />
            </label>
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select
                  onChange={(event) => onFormChange("status", event.target.value)}
                  value={form.status}
                >
                  {fiscalPeriodStatuses.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Start date</span>
              <input
                onChange={(event) => onFormChange("start_date", event.target.value)}
                type="date"
                value={form.start_date}
              />
            </label>
            <label className="form-field">
              <span>End date</span>
              <input
                onChange={(event) => onFormChange("end_date", event.target.value)}
                type="date"
                value={form.end_date}
              />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            <label className="checkbox-field">
              <input
                checked={Boolean(form.is_adjustment_period)}
                onChange={(event) => onFormChange("is_adjustment_period", event.target.checked)}
                type="checkbox"
              />
              <span>Adjustment period</span>
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewPeriod && (
          <div className="preview-summary">
            <div>
              <span>Period</span>
              <strong>
                FY{previewPeriod.fiscal_year} P{previewPeriod.period_number}
              </strong>
            </div>
            <div>
              <span>Date range</span>
              <strong>
                {previewPeriod.start_date} to {previewPeriod.end_date}
              </strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Posting</span>
              <strong>{preview.preview.posting_allowed_after_commit ? "Allowed" : "Blocked"}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function JournalEntryModal({
  accounts,
  busy,
  errors,
  fiscalPeriods,
  form,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewJournal = preview?.preview?.journal;
  const previewLines = preview?.preview?.lines ?? [];
  const totals = journalTotals(form.lines);
  const balanceDifference = totals.debit - totals.credit;
  const isBalanced = Math.abs(balanceDifference) < 0.005 && totals.debit > 0;
  const accountOptions = accounts.filter(
    (account) => account.status === "Active" && account.is_posting_account,
  );
  const periodOptions = fiscalPeriods.filter((period) => period.status === "Open");

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Journal Entries</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.journal.journal_number} from {modal.journal.status} to {modal.targetStatus}
            </strong>
            <p>
              Journal actions are previewed before commit. Posting rechecks fiscal-period eligibility before the journal is locked.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            <label className="form-field">
              <span>Reason</span>
              <input
                onChange={(event) => onFormChange("reason", event.target.value)}
                placeholder="Optional"
                value={form.reason}
              />
            </label>
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Journal number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("journal_number", event.target.value)}
                  value={form.journal_number}
                />
              </label>
              <label className="form-field">
                <span>Journal date</span>
                <input
                  onChange={(event) => onFormChange("journal_date", event.target.value)}
                  type="date"
                  value={form.journal_date}
                />
              </label>
              <label className="form-field">
                <span>Posting date</span>
                <input
                  onChange={(event) => onFormChange("posting_date", event.target.value)}
                  type="date"
                  value={form.posting_date}
                />
              </label>
              <label className="form-field">
                <span>Fiscal period</span>
                <select
                  onChange={(event) => onFormChange("period_id", event.target.value)}
                  value={form.period_id}
                >
                  <option value="">Select open period</option>
                  {periodOptions.map((period) => (
                    <option key={period.period_id} value={period.period_id}>
                      FY{period.fiscal_year} P{period.period_number} - {period.period_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Source</span>
                <input
                  onChange={(event) => onFormChange("source", event.target.value)}
                  value={form.source}
                />
              </label>
              <label className="form-field">
                <span>Actor</span>
                <input
                  onChange={(event) => onFormChange("actor", event.target.value)}
                  type="email"
                  value={form.actor}
                />
              </label>
              <label className="form-field span-2">
                <span>Description</span>
                <input
                  onChange={(event) => onFormChange("description", event.target.value)}
                  value={form.description}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Lines</span>
                  <strong>Debit and credit must balance before commit</strong>
                </div>
                <button className="control-button compact" disabled={busy} onClick={onAddLine} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              <div className="journal-line-grid header" aria-hidden="true">
                <span>Account</span>
                <span>Department</span>
                <span>Project</span>
                <span>Debit</span>
                <span>Credit</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="journal-line-grid" key={`journal-line-${index + 1}`}>
                  <select
                    aria-label={`Line ${index + 1} account`}
                    onChange={(event) => onLineChange(index, "account_code", event.target.value)}
                    value={line.account_code}
                  >
                    <option value="">Account</option>
                    {accountOptions.map((account) => (
                      <option key={account.account_id} value={account.account_code}>
                        {account.account_code} - {account.account_name}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`Line ${index + 1} department`}
                    onChange={(event) => onLineChange(index, "department", event.target.value)}
                    value={line.department}
                  />
                  <input
                    aria-label={`Line ${index + 1} project`}
                    onChange={(event) => onLineChange(index, "project", event.target.value)}
                    value={line.project}
                  />
                  <input
                    aria-label={`Line ${index + 1} debit`}
                    min="0"
                    onChange={(event) => onLineChange(index, "debit", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.debit}
                  />
                  <input
                    aria-label={`Line ${index + 1} credit`}
                    min="0"
                    onChange={(event) => onLineChange(index, "credit", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.credit}
                  />
                  <input
                    aria-label={`Line ${index + 1} memo`}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy || form.lines.length <= 2}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className={isBalanced ? "journal-totals balanced" : "journal-totals out-of-balance"}>
              <div>
                <span>Debit total</span>
                <strong>{formatMoney(totals.debit)}</strong>
              </div>
              <div>
                <span>Credit total</span>
                <strong>{formatMoney(totals.credit)}</strong>
              </div>
              <div>
                <span>Balance</span>
                <strong>{isBalanced ? "Balanced" : `${formatMoney(Math.abs(balanceDifference))} out`}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewJournal && (
          <div className="preview-summary">
            <div>
              <span>Journal</span>
              <strong>{previewJournal.journal_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Total</span>
              <strong>{formatMoney(previewJournal.total_debit)}</strong>
            </div>
            <div>
              <span>Lines</span>
              <strong>{formatNumber(previewLines.length)}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function PaymentRunModal({
  busy,
  eligibleInvoices,
  errors,
  form,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewRun = preview?.preview?.payment_run;
  const previewLines = preview?.preview?.lines ?? [];
  const paymentStatusUpdates = preview?.preview?.payment_status_updates ?? [];
  const cashImpact = preview?.preview?.cash_impact;
  const totals = paymentRunTotals(form);
  const selectedLineIds = new Set(form.lines.map((line) => line.ap_invoice_id));
  const selectableInvoices = eligibleInvoices.filter((invoice) => !selectedLineIds.has(invoice.ap_invoice_id));
  const isAction = modal.mode === "action";
  const needsReason = isAction && ["reject", "cancel", "void"].includes(modal.action);
  const needsReference = isAction && modal.action === "paid";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Payment Runs</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {isAction ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.paymentRun.payment_run_number} from {modal.paymentRun.status} to {modal.targetStatus}
            </strong>
            <p>
              Payment Run actions are previewed before commit. Scheduling and paid commits update AP invoice payment status without posting bank ledger entries.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {needsReference && (
              <label className="form-field">
                <span>Payment reference</span>
                <input
                  onChange={(event) => onFormChange("payment_reference", event.target.value)}
                  value={form.payment_reference}
                />
              </label>
            )}
            {needsReason && (
              <label className="form-field">
                <span>Reason</span>
                <input
                  onChange={(event) => onFormChange("reason", event.target.value)}
                  value={form.reason}
                />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Run number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("payment_run_number", event.target.value)}
                  value={form.payment_run_number}
                />
              </label>
              <label className="form-field">
                <span>Payment date</span>
                <input
                  onChange={(event) => onFormChange("payment_date", event.target.value)}
                  type="date"
                  value={form.payment_date}
                />
              </label>
              <label className="form-field">
                <span>Payment method</span>
                <select
                  onChange={(event) => onFormChange("payment_method", event.target.value)}
                  value={form.payment_method}
                >
                  {!paymentMethods.includes(form.payment_method) && <option value={form.payment_method}>{form.payment_method}</option>}
                  {paymentMethods.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Currency</span>
                <select
                  onChange={(event) => onFormChange("currency", event.target.value)}
                  value={form.currency}
                >
                  {!vendorCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {vendorCurrencies.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Payment reference</span>
                <input
                  onChange={(event) => onFormChange("payment_reference", event.target.value)}
                  value={form.payment_reference}
                />
              </label>
              <label className="form-field">
                <span>Actor</span>
                <input
                  onChange={(event) => onFormChange("actor", event.target.value)}
                  type="email"
                  value={form.actor}
                />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input
                  onChange={(event) => onFormChange("notes", event.target.value)}
                  value={form.notes}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Eligible Invoices</span>
                  <strong>Select Posted, unpaid AP invoices and preview payment amounts before commit</strong>
                </div>
                <div className="table-actions">
                  <select
                    aria-label="Eligible AP invoice"
                    disabled={busy}
                    onChange={(event) => onFormChange("selected_invoice_id", event.target.value)}
                    value={form.selected_invoice_id}
                  >
                    <option value="">Select eligible invoice</option>
                    {selectableInvoices.map((invoice) => (
                      <option key={invoice.ap_invoice_id} value={invoice.ap_invoice_id}>
                        {invoice.invoice_number} - {invoice.vendor_id} - {formatMoney(invoice.open_amount ?? invoice.total_amount)}
                      </option>
                    ))}
                  </select>
                  <button
                    className="control-button compact"
                    disabled={busy || !form.selected_invoice_id}
                    onClick={onAddLine}
                    type="button"
                  >
                    <Plus size={16} />
                    <span>Add Invoice</span>
                  </button>
                </div>
              </div>
              <div className="payment-run-line-grid header" aria-hidden="true">
                <span>Invoice</span>
                <span>Vendor</span>
                <span>Due</span>
                <span>Invoice total</span>
                <span>Payment</span>
                <span>Discount</span>
                <span>Net</span>
                <span>Status</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="payment-run-line-grid" key={`payment-run-line-${line.ap_invoice_id || index}`}>
                  <output aria-label={`Payment run line ${index + 1} invoice`}>
                    {line.invoice_number || line.ap_invoice_id}
                  </output>
                  <output aria-label={`Payment run line ${index + 1} vendor`}>{line.vendor_id}</output>
                  <output aria-label={`Payment run line ${index + 1} due date`}>{line.due_date}</output>
                  <output aria-label={`Payment run line ${index + 1} invoice total`}>
                    {formatMoney(line.invoice_total_amount)}
                  </output>
                  <input
                    aria-label={`Payment run line ${index + 1} payment amount`}
                    min="0"
                    onChange={(event) => onLineChange(index, "payment_amount", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.payment_amount}
                  />
                  <input
                    aria-label={`Payment run line ${index + 1} discount amount`}
                    min="0"
                    onChange={(event) => onLineChange(index, "discount_amount", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.discount_amount}
                  />
                  <output aria-label={`Payment run line ${index + 1} net payment`}>
                    {formatMoney(paymentRunLineNet(line))}
                  </output>
                  <output aria-label={`Payment run line ${index + 1} payment status`}>
                    {line.payment_status_after || line.payment_status_before}
                  </output>
                  <input
                    aria-label={`Payment run line ${index + 1} memo`}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy}
                    onClick={() => onRemoveLine(index)}
                    title="Remove invoice"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className="journal-totals balanced">
              <div>
                <span>Invoices</span>
                <strong>{formatNumber(totals.invoiceCount)}</strong>
              </div>
              <div>
                <span>Total payment</span>
                <strong>{formatMoney(totals.totalPaymentAmount)}</strong>
              </div>
              <div>
                <span>Eligible remaining</span>
                <strong>{formatNumber(selectableInvoices.length)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewRun && (
          <div className="preview-summary">
            <div>
              <span>Payment run</span>
              <strong>{previewRun.payment_run_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Invoices</span>
              <strong>{formatNumber(previewRun.total_invoice_count)}</strong>
            </div>
            <div>
              <span>Total</span>
              <strong>{formatMoney(previewRun.total_payment_amount)}</strong>
            </div>
            <div>
              <span>Status updates</span>
              <strong>{formatNumber(paymentStatusUpdates.length)}</strong>
            </div>
            <div>
              <span>Reference</span>
              <strong>{previewRun.payment_reference || "Not set"}</strong>
            </div>
          </div>
        )}

        {cashImpact && (
          <div className="preview-summary">
            <div>
              <span>Cash impact</span>
              <strong>{formatMoney(cashImpact.cash_disbursement)}</strong>
            </div>
            <div>
              <span>Method</span>
              <strong>{cashImpact.payment_method || form.payment_method}</strong>
            </div>
            <div>
              <span>Bank ledger</span>
              <strong>{cashImpact.bank_ledger_posting === "not_implemented" ? "Future" : "Ready"}</strong>
            </div>
          </div>
        )}

        {paymentStatusUpdates.length > 0 && (
          <div className="preview-summary">
            <div>
              <span>Invoice updates</span>
              <strong>{formatNumber(paymentStatusUpdates.length)}</strong>
            </div>
            <div>
              <span>Next status</span>
              <strong>{paymentStatusUpdates[0]?.payment_status_after ?? "No change"}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function ApInvoiceModal({
  accounts,
  busy,
  errors,
  fiscalPeriods,
  form,
  matchingEligibleOrders,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
  receipts,
  vendors,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewInvoice = preview?.preview?.invoice;
  const previewLines = preview?.preview?.lines ?? [];
  const previewMatches = preview?.preview?.matches ?? [];
  const accountingImpact = preview?.preview?.accounting_impact;
  const totals = apInvoiceTotals(form);
  const activeVendors = vendors.filter((vendor) => vendor.status === "Active");
  const activeVendorIds = new Set(activeVendors.map((vendor) => vendor.vendor_id));
  const accountOptions = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  const accountCodes = new Set(accountOptions.map((account) => account.account_code));
  const selectedOrder = modal.order ?? matchingEligibleOrders.find((order) => order.po_id === form.po_id);
  const selectorOrders = selectedOrder && !matchingEligibleOrders.some((order) => order.po_id === selectedOrder.po_id)
    ? [selectedOrder, ...matchingEligibleOrders]
    : matchingEligibleOrders;
  const receiptOptions = receipts.filter((receipt) => receipt.po_id === form.po_id && receipt.status === "Posted");
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");
  const isAction = modal.mode === "action";
  const isPoBacked = form.invoice_type === "PO-Backed";
  const needsReason = isAction && ["reject", "void"].includes(modal.action);
  const needsPosting = isAction && modal.action === "post";
  const showMatchSummary = isAction && modal.action === "match";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>AP Invoices</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {isAction ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.invoice.invoice_number} from {modal.invoice.status} to {modal.targetStatus}
            </strong>
            <p>
              AP invoice actions are previewed before commit. Matching exceptions block approval and Posted unpaid invoices can feed Payment Runs.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {needsPosting && (
              <div className="form-grid">
                <label className="form-field">
                  <span>Posting date</span>
                  <input
                    onChange={(event) => onFormChange("posting_date", event.target.value)}
                    type="date"
                    value={form.posting_date}
                  />
                </label>
                <label className="form-field">
                  <span>Fiscal period</span>
                  <select
                    onChange={(event) => onFormChange("period_id", event.target.value)}
                    value={form.period_id}
                  >
                    <option value="">Select open period</option>
                    {form.period_id && !openPeriods.some((period) => period.period_id === form.period_id) && (
                      <option value={form.period_id}>{form.period_id}</option>
                    )}
                    {openPeriods.map((period) => (
                      <option key={period.period_id} value={period.period_id}>
                        {period.fiscal_year} P{period.period_number} - {period.period_name}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            )}
            {needsReason && (
              <label className="form-field">
                <span>Reason</span>
                <input
                  onChange={(event) => onFormChange("reason", event.target.value)}
                  value={form.reason}
                />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Invoice number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("invoice_number", event.target.value)}
                  value={form.invoice_number}
                />
              </label>
              <label className="form-field">
                <span>Vendor invoice</span>
                <input
                  onChange={(event) => onFormChange("vendor_invoice_number", event.target.value)}
                  value={form.vendor_invoice_number}
                />
              </label>
              <label className="form-field">
                <span>Vendor</span>
                <select
                  onChange={(event) => onFormChange("vendor_id", event.target.value)}
                  value={form.vendor_id}
                >
                  <option value="">Select vendor</option>
                  {form.vendor_id && !activeVendorIds.has(form.vendor_id) && (
                    <option value={form.vendor_id}>{form.vendor_id}</option>
                  )}
                  {activeVendors.map((vendor) => (
                    <option key={vendor.vendor_id} value={vendor.vendor_id}>
                      {vendor.vendor_number} - {vendor.vendor_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Invoice type</span>
                <select
                  onChange={(event) => onFormChange("invoice_type", event.target.value)}
                  value={form.invoice_type}
                >
                  {apInvoiceTypes.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              {isPoBacked && (
                <>
                  <label className="form-field">
                    <span>Purchase order</span>
                    <select
                      disabled={busy}
                      onChange={(event) => onFormChange("po_id", event.target.value)}
                      value={form.po_id}
                    >
                      <option value="">Select PO</option>
                      {selectorOrders.map((order) => (
                        <option key={order.po_id} value={order.po_id}>
                          {order.po_number} - {order.vendor_id} - received {formatNumber(order.quantity_received_total ?? 0)}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="form-field">
                    <span>Receipt</span>
                    <select
                      onChange={(event) => onFormChange("receipt_id", event.target.value)}
                      value={form.receipt_id}
                    >
                      <option value="">Any posted receipt</option>
                      {receiptOptions.map((receipt) => (
                        <option key={receipt.receipt_id} value={receipt.receipt_id}>
                          {receipt.receipt_number} - qty {formatNumber(receipt.total_quantity_received ?? 0)}
                        </option>
                      ))}
                    </select>
                  </label>
                </>
              )}
              <label className="form-field">
                <span>Invoice date</span>
                <input
                  onChange={(event) => onFormChange("invoice_date", event.target.value)}
                  type="date"
                  value={form.invoice_date}
                />
              </label>
              <label className="form-field">
                <span>Due date</span>
                <input
                  onChange={(event) => onFormChange("due_date", event.target.value)}
                  type="date"
                  value={form.due_date}
                />
              </label>
              <label className="form-field">
                <span>Payment terms</span>
                <select
                  onChange={(event) => onFormChange("payment_terms", event.target.value)}
                  value={form.payment_terms}
                >
                  {!vendorPaymentTerms.includes(form.payment_terms) && <option value={form.payment_terms}>{form.payment_terms}</option>}
                  {vendorPaymentTerms.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Currency</span>
                <select
                  onChange={(event) => onFormChange("currency", event.target.value)}
                  value={form.currency}
                >
                  {!vendorCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {vendorCurrencies.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Tax</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("tax_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.tax_amount}
                />
              </label>
              <label className="form-field">
                <span>Shipping</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("shipping_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.shipping_amount}
                />
              </label>
              <label className="form-field">
                <span>Actor</span>
                <input
                  onChange={(event) => onFormChange("actor", event.target.value)}
                  type="email"
                  value={form.actor}
                />
              </label>
              <label className="form-field span-2">
                <span>Hold reason</span>
                <input
                  onChange={(event) => onFormChange("hold_reason", event.target.value)}
                  value={form.hold_reason}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Invoice Lines</span>
                  <strong>{isPoBacked ? "PO-backed lines compare invoice quantity and price to received PO quantities" : "Non-PO lines require active posting GL accounts"}</strong>
                </div>
                <button className="control-button compact" disabled={busy || isPoBacked} onClick={onAddLine} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              <div className="ap-invoice-line-grid header" aria-hidden="true">
                <span>Description</span>
                <span>Category</span>
                <span>PO line</span>
                <span>Received</span>
                <span>Qty</span>
                <span>Unit price</span>
                <span>Amount</span>
                <span>GL account</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="ap-invoice-line-grid" key={`ap-invoice-line-${index + 1}`}>
                  <input
                    aria-label={`AP invoice line ${index + 1} description`}
                    onChange={(event) => onLineChange(index, "item_description", event.target.value)}
                    value={line.item_description}
                  />
                  <select
                    aria-label={`AP invoice line ${index + 1} category`}
                    onChange={(event) => onLineChange(index, "category", event.target.value)}
                    value={line.category}
                  >
                    {!requisitionCategories.includes(line.category) && <option value={line.category}>{line.category}</option>}
                    {requisitionCategories.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                  <select
                    aria-label={`AP invoice line ${index + 1} PO line`}
                    disabled={!isPoBacked}
                    onChange={(event) => onLineChange(index, "po_line_id", event.target.value)}
                    value={line.po_line_id}
                  >
                    <option value="">None</option>
                    {selectedOrder?.lines?.map((poLine) => (
                      <option key={poLine.po_line_id} value={poLine.po_line_id}>
                        {poLine.line_number} - {poLine.item_description}
                      </option>
                    ))}
                  </select>
                  <output aria-label={`AP invoice line ${index + 1} received quantity`}>
                    {formatNumber(line.quantity_received || selectedOrder?.lines?.find((item) => item.po_line_id === line.po_line_id)?.quantity_received || 0)}
                  </output>
                  <input
                    aria-label={`AP invoice line ${index + 1} quantity`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity_invoiced", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity_invoiced}
                  />
                  <input
                    aria-label={`AP invoice line ${index + 1} unit price`}
                    min="0"
                    onChange={(event) => onLineChange(index, "unit_price", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.unit_price}
                  />
                  <output aria-label={`AP invoice line ${index + 1} amount`}>{formatMoney(apInvoiceLineAmount(line))}</output>
                  <select
                    aria-label={`AP invoice line ${index + 1} GL account`}
                    onChange={(event) => onLineChange(index, "gl_account_code", event.target.value)}
                    value={line.gl_account_code}
                  >
                    <option value="">Optional</option>
                    {line.gl_account_code && !accountCodes.has(line.gl_account_code) && (
                      <option value={line.gl_account_code}>{line.gl_account_code}</option>
                    )}
                    {accountOptions.map((account) => (
                      <option key={account.account_id} value={account.account_code}>
                        {account.account_code} - {account.account_name}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`AP invoice line ${index + 1} memo`}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy || form.lines.length <= 1}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className="journal-totals balanced">
              <div>
                <span>Subtotal</span>
                <strong>{formatMoney(totals.subtotal)}</strong>
              </div>
              <div>
                <span>Tax + shipping</span>
                <strong>{formatMoney(totals.tax + totals.shipping)}</strong>
              </div>
              <div>
                <span>Total</span>
                <strong>{formatMoney(totals.total)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewInvoice && (
          <div className="preview-summary">
            <div>
              <span>Invoice</span>
              <strong>{previewInvoice.invoice_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Match</span>
              <strong>{previewInvoice.match_status}</strong>
            </div>
            <div>
              <span>Total</span>
              <strong>{formatMoney(previewInvoice.total_amount)}</strong>
            </div>
            <div>
              <span>Payment</span>
              <strong>{previewInvoice.payment_status}</strong>
            </div>
            <div>
              <span>Lines</span>
              <strong>{formatNumber(previewLines.length)}</strong>
            </div>
          </div>
        )}

        {showMatchSummary && previewMatches.length > 0 && (
          <div className="preview-summary">
            <div>
              <span>Matched lines</span>
              <strong>{formatNumber(previewMatches.filter((match) => match.match_status === "Matched").length)}</strong>
            </div>
            <div>
              <span>Exceptions</span>
              <strong>{formatNumber(previewMatches.filter((match) => match.match_status === "Match Exception").length)}</strong>
            </div>
            <div>
              <span>Quantity variance</span>
              <strong>{formatNumber(previewMatches.reduce((total, match) => total + Number(match.quantity_variance || 0), 0))}</strong>
            </div>
            <div>
              <span>Price variance</span>
              <strong>{formatMoney(previewMatches.reduce((total, match) => total + Number(match.price_variance || 0), 0))}</strong>
            </div>
          </div>
        )}

        {accountingImpact && (
          <div className="preview-summary">
            <div>
              <span>Accounting</span>
              <strong>{accountingImpact.journal_creation === "not_implemented" ? "Preview only" : "Ready"}</strong>
            </div>
            <div>
              <span>Debit rows</span>
              <strong>{formatNumber(accountingImpact.debits?.length ?? 0)}</strong>
            </div>
            <div>
              <span>AP credit</span>
              <strong>{formatMoney(accountingImpact.credit?.credit ?? 0)}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function VendorModal({
  busy,
  errors,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewVendor = preview?.preview?.vendor;
  const bankingSummary = preview?.request_summary?.banking_reference_changed
    ? "Change flagged"
    : preview?.request_summary?.banking_reference_supplied
    ? "Supplied"
    : "No change";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Vendor Management</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.vendor.vendor_number} from {modal.vendor.status} to {modal.targetStatus}
            </strong>
            <p>
              Status changes are previewed first and only persist after confirmed commit. Only Active vendors are eligible for AP invoice, payment run, and procurement transactions.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Vendor number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("vendor_number", event.target.value)}
                value={form.vendor_number}
              />
            </label>
            <label className="form-field">
              <span>Vendor name</span>
              <input
                onChange={(event) => onFormChange("vendor_name", event.target.value)}
                value={form.vendor_name}
              />
            </label>
            <label className="form-field">
              <span>Vendor type</span>
              <select
                onChange={(event) => onFormChange("vendor_type", event.target.value)}
                value={form.vendor_type}
              >
                {!vendorTypes.includes(form.vendor_type) && <option value={form.vendor_type}>{form.vendor_type}</option>}
                {vendorTypes.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Payment terms</span>
              <select
                onChange={(event) => onFormChange("payment_terms", event.target.value)}
                value={form.payment_terms}
              >
                {!vendorPaymentTerms.includes(form.payment_terms) && <option value={form.payment_terms}>{form.payment_terms}</option>}
                {vendorPaymentTerms.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Default currency</span>
              <select
                onChange={(event) => onFormChange("default_currency", event.target.value)}
                value={form.default_currency}
              >
                {!vendorCurrencies.includes(form.default_currency) && <option value={form.default_currency}>{form.default_currency}</option>}
                {vendorCurrencies.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Tax ID</span>
              <input
                onChange={(event) => onFormChange("tax_id", event.target.value)}
                value={form.tax_id}
              />
            </label>
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select
                  onChange={(event) => onFormChange("status", event.target.value)}
                  value={form.status}
                >
                  {vendorStatuses.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Country</span>
              <input
                onChange={(event) => onFormChange("country", event.target.value)}
                value={form.country}
              />
            </label>
            <label className="form-field span-2">
              <span>Address line 1</span>
              <input
                onChange={(event) => onFormChange("address_line1", event.target.value)}
                value={form.address_line1}
              />
            </label>
            <label className="form-field span-2">
              <span>Address line 2</span>
              <input
                onChange={(event) => onFormChange("address_line2", event.target.value)}
                value={form.address_line2}
              />
            </label>
            <label className="form-field">
              <span>City</span>
              <input
                onChange={(event) => onFormChange("city", event.target.value)}
                value={form.city}
              />
            </label>
            <label className="form-field">
              <span>State</span>
              <input
                onChange={(event) => onFormChange("state", event.target.value)}
                value={form.state}
              />
            </label>
            <label className="form-field">
              <span>Postal code</span>
              <input
                onChange={(event) => onFormChange("postal_code", event.target.value)}
                value={form.postal_code}
              />
            </label>
            <label className="form-field">
              <span>Contact name</span>
              <input
                onChange={(event) => onFormChange("contact_name", event.target.value)}
                value={form.contact_name}
              />
            </label>
            <label className="form-field">
              <span>Contact email</span>
              <input
                onChange={(event) => onFormChange("contact_email", event.target.value)}
                type="email"
                value={form.contact_email}
              />
            </label>
            <label className="form-field">
              <span>Contact phone</span>
              <input
                onChange={(event) => onFormChange("contact_phone", event.target.value)}
                value={form.contact_phone}
              />
            </label>
            <label className="form-field">
              <span>Banking reference</span>
              <input
                onChange={(event) => onFormChange("banking_reference", event.target.value)}
                value={form.banking_reference}
              />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewVendor && (
          <div className="preview-summary">
            <div>
              <span>Vendor</span>
              <strong>
                {previewVendor.vendor_number} - {previewVendor.vendor_name}
              </strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Eligibility</span>
              <strong>{preview.preview.transaction_eligible_after_commit ? "Eligible" : "Not eligible"}</strong>
            </div>
            <div>
              <span>Banking</span>
              <strong>{bankingSummary}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function PurchaseRequisitionModal({
  accounts,
  busy,
  errors,
  form,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
  vendors,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewRequisition = preview?.preview?.requisition;
  const previewLines = preview?.preview?.lines ?? [];
  const activeVendors = vendors.filter((vendor) => vendor.status === "Active");
  const accountOptions = accounts.filter(
    (account) => account.status === "Active" && account.is_posting_account,
  );
  const totalAmount = requisitionTotals(form.lines);
  const approvalRequired = totalAmount > requisitionApprovalThreshold;
  const needsReason = modal.mode === "status" && ["reject", "cancel"].includes(modal.action);

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Purchase Requisitions</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.requisition.requisition_number} from {modal.requisition.status} to {modal.targetStatus}
            </strong>
            <p>
              Requisition actions are previewed before commit. Approved requisitions can be converted from the Purchase Orders section after approval.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {needsReason && (
              <label className="form-field">
                <span>Reason</span>
                <input
                  onChange={(event) => onFormChange("reason", event.target.value)}
                  value={form.reason}
                />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Requisition number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("requisition_number", event.target.value)}
                  value={form.requisition_number}
                />
              </label>
              <label className="form-field">
                <span>Requester</span>
                <input
                  onChange={(event) => onFormChange("requester", event.target.value)}
                  value={form.requester}
                />
              </label>
              <label className="form-field">
                <span>Department</span>
                <input
                  onChange={(event) => onFormChange("department", event.target.value)}
                  value={form.department}
                />
              </label>
              <label className="form-field">
                <span>Cost center</span>
                <input
                  onChange={(event) => onFormChange("cost_center", event.target.value)}
                  value={form.cost_center}
                />
              </label>
              <label className="form-field">
                <span>Requested date</span>
                <input
                  onChange={(event) => onFormChange("requested_date", event.target.value)}
                  type="date"
                  value={form.requested_date}
                />
              </label>
              <label className="form-field">
                <span>Needed by date</span>
                <input
                  onChange={(event) => onFormChange("needed_by_date", event.target.value)}
                  type="date"
                  value={form.needed_by_date}
                />
              </label>
              <label className="form-field">
                <span>Preferred vendor</span>
                <select
                  onChange={(event) => onFormChange("preferred_vendor_id", event.target.value)}
                  value={form.preferred_vendor_id}
                >
                  <option value="">No preferred vendor</option>
                  {activeVendors.map((vendor) => (
                    <option key={vendor.vendor_id} value={vendor.vendor_id}>
                      {vendor.vendor_number} - {vendor.vendor_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Currency</span>
                <select
                  onChange={(event) => onFormChange("currency", event.target.value)}
                  value={form.currency}
                >
                  {!requisitionCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {requisitionCurrencies.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Actor</span>
                <input
                  onChange={(event) => onFormChange("actor", event.target.value)}
                  type="email"
                  value={form.actor}
                />
              </label>
              <label className="form-field span-2">
                <span>Business justification</span>
                <input
                  onChange={(event) => onFormChange("business_justification", event.target.value)}
                  value={form.business_justification}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Lines</span>
                  <strong>Line amount is calculated from quantity and unit price</strong>
                </div>
                <button className="control-button compact" disabled={busy} onClick={onAddLine} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              <div className="requisition-line-grid header" aria-hidden="true">
                <span>Description</span>
                <span>Category</span>
                <span>Qty</span>
                <span>Unit price</span>
                <span>Amount</span>
                <span>GL account</span>
                <span>Department</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="requisition-line-grid" key={`requisition-line-${index + 1}`}>
                  <input
                    aria-label={`Line ${index + 1} description`}
                    onChange={(event) => onLineChange(index, "item_description", event.target.value)}
                    value={line.item_description}
                  />
                  <select
                    aria-label={`Line ${index + 1} category`}
                    onChange={(event) => onLineChange(index, "category", event.target.value)}
                    value={line.category}
                  >
                    {!requisitionCategories.includes(line.category) && <option value={line.category}>{line.category}</option>}
                    {requisitionCategories.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`Line ${index + 1} quantity`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity}
                  />
                  <input
                    aria-label={`Line ${index + 1} unit price`}
                    min="0"
                    onChange={(event) => onLineChange(index, "unit_price", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.unit_price}
                  />
                  <output aria-label={`Line ${index + 1} amount`}>{formatMoney(requisitionLineAmount(line))}</output>
                  <select
                    aria-label={`Line ${index + 1} GL account`}
                    onChange={(event) => onLineChange(index, "gl_account_code", event.target.value)}
                    value={line.gl_account_code}
                  >
                    <option value="">Optional</option>
                    {accountOptions.map((account) => (
                      <option key={account.account_id} value={account.account_code}>
                        {account.account_code} - {account.account_name}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`Line ${index + 1} department`}
                    onChange={(event) => onLineChange(index, "department", event.target.value)}
                    value={line.department}
                  />
                  <input
                    aria-label={`Line ${index + 1} memo`}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy || form.lines.length <= 1}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className={approvalRequired ? "journal-totals out-of-balance" : "journal-totals balanced"}>
              <div>
                <span>Total</span>
                <strong>{formatMoney(totalAmount)}</strong>
              </div>
              <div>
                <span>Lines</span>
                <strong>{formatNumber(form.lines.length)}</strong>
              </div>
              <div>
                <span>Approval</span>
                <strong>{approvalRequired ? "Required" : "Standard"}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewRequisition && (
          <div className="preview-summary">
            <div>
              <span>Requisition</span>
              <strong>{previewRequisition.requisition_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Total</span>
              <strong>{formatMoney(previewRequisition.total_amount)}</strong>
            </div>
            <div>
              <span>Approval</span>
              <strong>{preview.preview.approval_required ? "Required" : "Standard"}</strong>
            </div>
            <div>
              <span>Lines</span>
              <strong>{formatNumber(previewLines.length)}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function PurchaseOrderModal({
  accounts,
  approvedRequisitions,
  busy,
  errors,
  form,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
  vendors,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewOrder = preview?.preview?.purchase_order;
  const previewLines = preview?.preview?.lines ?? [];
  const activeVendors = vendors.filter((vendor) => vendor.status === "Active");
  const activeVendorIds = new Set(activeVendors.map((vendor) => vendor.vendor_id));
  const accountOptions = accounts.filter(
    (account) => account.status === "Active" && account.is_posting_account,
  );
  const accountCodes = new Set(accountOptions.map((account) => account.account_code));
  const totals = purchaseOrderTotals(form);
  const needsReason = modal.mode === "status" && ["reject", "cancel"].includes(modal.action);
  const linesLocked = modal.mode === "fromRequisition";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Purchase Orders</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.order.po_number} from {modal.order.status} to {modal.targetStatus}
            </strong>
            <p>
              Purchase Order actions are previewed before commit. Issued POs become eligible for receiving and AP invoice matching workflows.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {needsReason && (
              <label className="form-field">
                <span>Reason</span>
                <input
                  onChange={(event) => onFormChange("reason", event.target.value)}
                  value={form.reason}
                />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>PO number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("po_number", event.target.value)}
                  value={form.po_number}
                />
              </label>
              {modal.mode === "fromRequisition" && (
                <label className="form-field">
                  <span>Source requisition</span>
                  <select
                    disabled
                    onChange={(event) => onFormChange("source_requisition_id", event.target.value)}
                    value={form.source_requisition_id}
                  >
                    {approvedRequisitions.map((requisition) => (
                      <option key={requisition.requisition_id} value={requisition.requisition_id}>
                        {requisition.requisition_number}
                      </option>
                    ))}
                    {!approvedRequisitions.some((item) => item.requisition_id === form.source_requisition_id) && (
                      <option value={form.source_requisition_id}>{form.source_requisition_id}</option>
                    )}
                  </select>
                </label>
              )}
              <label className="form-field">
                <span>Vendor</span>
                <select
                  onChange={(event) => onFormChange("vendor_id", event.target.value)}
                  value={form.vendor_id}
                >
                  <option value="">Select vendor</option>
                  {form.vendor_id && !activeVendorIds.has(form.vendor_id) && (
                    <option value={form.vendor_id}>{form.vendor_id}</option>
                  )}
                  {activeVendors.map((vendor) => (
                    <option key={vendor.vendor_id} value={vendor.vendor_id}>
                      {vendor.vendor_number} - {vendor.vendor_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Buyer</span>
                <input
                  onChange={(event) => onFormChange("buyer", event.target.value)}
                  value={form.buyer}
                />
              </label>
              <label className="form-field">
                <span>Department</span>
                <input
                  disabled={modal.mode === "fromRequisition"}
                  onChange={(event) => onFormChange("department", event.target.value)}
                  value={form.department}
                />
              </label>
              <label className="form-field">
                <span>Cost center</span>
                <input
                  disabled={modal.mode === "fromRequisition"}
                  onChange={(event) => onFormChange("cost_center", event.target.value)}
                  value={form.cost_center}
                />
              </label>
              <label className="form-field">
                <span>Order date</span>
                <input
                  onChange={(event) => onFormChange("order_date", event.target.value)}
                  type="date"
                  value={form.order_date}
                />
              </label>
              <label className="form-field">
                <span>Expected delivery</span>
                <input
                  onChange={(event) => onFormChange("expected_delivery_date", event.target.value)}
                  type="date"
                  value={form.expected_delivery_date}
                />
              </label>
              <label className="form-field">
                <span>Payment terms</span>
                <select
                  onChange={(event) => onFormChange("payment_terms", event.target.value)}
                  value={form.payment_terms}
                >
                  {!vendorPaymentTerms.includes(form.payment_terms) && <option value={form.payment_terms}>{form.payment_terms}</option>}
                  {vendorPaymentTerms.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Currency</span>
                <select
                  onChange={(event) => onFormChange("currency", event.target.value)}
                  value={form.currency}
                >
                  {!requisitionCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {requisitionCurrencies.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Tax</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("tax_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.tax_amount}
                />
              </label>
              <label className="form-field">
                <span>Shipping</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("shipping_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.shipping_amount}
                />
              </label>
              <label className="form-field">
                <span>Actor</span>
                <input
                  onChange={(event) => onFormChange("actor", event.target.value)}
                  type="email"
                  value={form.actor}
                />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input
                  onChange={(event) => onFormChange("notes", event.target.value)}
                  value={form.notes}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>{linesLocked ? "Source Lines" : "Lines"}</span>
                  <strong>Line amount is calculated from ordered quantity and unit price</strong>
                </div>
                <button className="control-button compact" disabled={busy || linesLocked} onClick={onAddLine} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              <div className="purchase-order-line-grid header" aria-hidden="true">
                <span>Description</span>
                <span>Category</span>
                <span>Qty ordered</span>
                <span>Unit price</span>
                <span>Amount</span>
                <span>GL account</span>
                <span>Department</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="purchase-order-line-grid" key={`purchase-order-line-${index + 1}`}>
                  <input
                    aria-label={`PO line ${index + 1} description`}
                    disabled={linesLocked}
                    onChange={(event) => onLineChange(index, "item_description", event.target.value)}
                    value={line.item_description}
                  />
                  <select
                    aria-label={`PO line ${index + 1} category`}
                    disabled={linesLocked}
                    onChange={(event) => onLineChange(index, "category", event.target.value)}
                    value={line.category}
                  >
                    {!requisitionCategories.includes(line.category) && <option value={line.category}>{line.category}</option>}
                    {requisitionCategories.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`PO line ${index + 1} quantity ordered`}
                    disabled={linesLocked}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity_ordered", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity_ordered}
                  />
                  <input
                    aria-label={`PO line ${index + 1} unit price`}
                    disabled={linesLocked}
                    min="0"
                    onChange={(event) => onLineChange(index, "unit_price", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.unit_price}
                  />
                  <output aria-label={`PO line ${index + 1} amount`}>{formatMoney(purchaseOrderLineAmount(line))}</output>
                  <select
                    aria-label={`PO line ${index + 1} GL account`}
                    disabled={linesLocked}
                    onChange={(event) => onLineChange(index, "gl_account_code", event.target.value)}
                    value={line.gl_account_code}
                  >
                    <option value="">Optional</option>
                    {line.gl_account_code && !accountCodes.has(line.gl_account_code) && (
                      <option value={line.gl_account_code}>{line.gl_account_code}</option>
                    )}
                    {accountOptions.map((account) => (
                      <option key={account.account_id} value={account.account_code}>
                        {account.account_code} - {account.account_name}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`PO line ${index + 1} department`}
                    disabled={linesLocked}
                    onChange={(event) => onLineChange(index, "department", event.target.value)}
                    value={line.department}
                  />
                  <input
                    aria-label={`PO line ${index + 1} memo`}
                    disabled={linesLocked}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy || linesLocked || form.lines.length <= 1}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className={totals.total >= totals.subtotal ? "journal-totals balanced" : "journal-totals out-of-balance"}>
              <div>
                <span>Subtotal</span>
                <strong>{formatMoney(totals.subtotal)}</strong>
              </div>
              <div>
                <span>Tax + shipping</span>
                <strong>{formatMoney(totals.tax + totals.shipping)}</strong>
              </div>
              <div>
                <span>Total</span>
                <strong>{formatMoney(totals.total)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewOrder && (
          <div className="preview-summary">
            <div>
              <span>Purchase order</span>
              <strong>{previewOrder.po_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Total</span>
              <strong>{formatMoney(previewOrder.total_amount)}</strong>
            </div>
            <div>
              <span>Lines</span>
              <strong>{formatNumber(previewLines.length)}</strong>
            </div>
            <div>
              <span>Receiving</span>
              <strong>{preview.preview.receiving_eligible_after_commit ? "Eligible" : "Not yet"}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function FinancialReportingPage({
  apAgingError,
  apAgingFilters,
  apAgingLoading,
  apAgingReport,
  arAgingError,
  arAgingFilters,
  arAgingLoading,
  arAgingReport,
  customerBalanceError,
  customerBalanceFilters,
  customerBalanceLoading,
  customerBalanceReport,
  fixedAssetDisposalError,
  fixedAssetDisposalFilters,
  fixedAssetDisposalLoading,
  fixedAssetDisposalReport,
  fixedAssetForecastError,
  fixedAssetForecastFilters,
  fixedAssetForecastLoading,
  fixedAssetForecastReport,
  fixedAssetRegisterError,
  fixedAssetRegisterFilters,
  fixedAssetRegisterLoading,
  fixedAssetRegisterReport,
  financialCloseBusy,
  financialCloseDashboard,
  financialCloseError,
  financialCloseErrors,
  financialCloseForm,
  financialCloseLoading,
  financialClosePreview,
  glDetailError,
  glDetailFilters,
  glDetailLoading,
  glDetailReport,
  incomeStatementError,
  incomeStatementFilters,
  incomeStatementLoading,
  incomeStatementReport,
  inventoryValuationError,
  inventoryValuationFilters,
  inventoryValuationLoading,
  inventoryValuationReport,
  journalRegisterError,
  journalRegisterFilters,
  journalRegisterLoading,
  journalRegisterReport,
  balanceSheetError,
  balanceSheetFilters,
  balanceSheetLoading,
  balanceSheetReport,
  cashFlowStatementError,
  cashFlowStatementFilters,
  cashFlowStatementLoading,
  cashFlowStatementReport,
  cashPositionError,
  cashPositionFilters,
  cashPositionLoading,
  cashPositionReport,
  onApAgingFilterChange,
  onApAgingReset,
  onApAgingRun,
  onArAgingFilterChange,
  onArAgingReset,
  onArAgingRun,
  onCustomerBalanceFilterChange,
  onCustomerBalanceReset,
  onCustomerBalanceRun,
  onFixedAssetDisposalFilterChange,
  onFixedAssetDisposalReset,
  onFixedAssetDisposalRun,
  onFixedAssetForecastFilterChange,
  onFixedAssetForecastReset,
  onFixedAssetForecastRun,
  onFixedAssetRegisterFilterChange,
  onFixedAssetRegisterReset,
  onFixedAssetRegisterRun,
  onFinancialCloseCommit,
  onFinancialCloseFormChange,
  onFinancialClosePreview,
  onFinancialCloseRefresh,
  onGlDetailFilterChange,
  onGlDetailReset,
  onGlDetailRun,
  onIncomeStatementFilterChange,
  onIncomeStatementReset,
  onIncomeStatementRun,
  onInventoryValuationFilterChange,
  onInventoryValuationReset,
  onInventoryValuationRun,
  onJournalRegisterFilterChange,
  onJournalRegisterReset,
  onJournalRegisterRun,
  onBalanceSheetFilterChange,
  onBalanceSheetReset,
  onBalanceSheetRun,
  onCashFlowStatementFilterChange,
  onCashFlowStatementReset,
  onCashFlowStatementRun,
  onCashPositionFilterChange,
  onCashPositionReset,
  onCashPositionRun,
  onOpenBudgetManagement,
  onOpenForecastManagement,
  onOpenCashManagement,
  onOpenSubledgerPosting,
  onOpenAdministration,
  onTrialBalanceFilterChange,
  onTrialBalanceReset,
  onTrialBalanceRun,
  onVendorBalanceFilterChange,
  onVendorBalanceReset,
  onVendorBalanceRun,
  trialBalanceError,
  trialBalanceFilters,
  trialBalanceLoading,
  trialBalanceReport,
  vendorBalanceError,
  vendorBalanceFilters,
  vendorBalanceLoading,
  vendorBalanceReport,
}) {
  const trialRows = trialBalanceReport?.rows ?? [];
  const glDetailRows = glDetailReport?.rows ?? [];
  const journalRegisterRows = journalRegisterReport?.rows ?? [];
  const incomeStatementRows = incomeStatementReport?.rows ?? [];
  const balanceSheetRows = balanceSheetReport?.rows ?? [];
  const cashFlowRows = cashFlowStatementReport?.rows ?? [];
  const cashPositionRows = cashPositionReport?.rows ?? [];
  const valuationRows = inventoryValuationReport?.rows ?? [];
  const apAgingRows = apAgingReport?.rows ?? [];
  const arAgingRows = arAgingReport?.rows ?? [];
  const customerBalanceRows = customerBalanceReport?.rows ?? [];
  const vendorBalanceRows = vendorBalanceReport?.rows ?? [];
  const fixedAssetRegisterRows = fixedAssetRegisterReport?.rows ?? [];
  const fixedAssetForecastRows = fixedAssetForecastReport?.rows ?? [];
  const fixedAssetDisposalRows = fixedAssetDisposalReport?.rows ?? [];
  const closeSummary = financialCloseDashboard?.summary ?? emptyFinancialCloseDashboard.summary;
  const closeLatestRun = financialCloseDashboard?.latest_run;
  const closeLatestResults = financialClosePreview?.preview?.check_results ?? financialCloseDashboard?.latest_results ?? [];
  const closePreviewRun = financialClosePreview?.preview?.run ?? closeLatestRun;
  const closeHardBlockers = Number(closePreviewRun?.hard_blocker_count ?? closeSummary.latest_hard_blockers ?? 0);
  const closeWarnings = Number(closePreviewRun?.warning_count ?? closeSummary.latest_warnings ?? 0);
  const closePasses = Number(closePreviewRun?.passed_check_count ?? closeSummary.latest_passes ?? 0);
  const closeReadiness = closePreviewRun?.readiness_status ?? "Not Run";
  const balanceTone = trialBalanceReport?.is_balanced ? "green" : "red";
  const glDetailTone = glDetailReport?.is_balanced ? "green" : "red";
  const balanceSheetTone = balanceSheetReport?.is_balanced ? "green" : "red";
  const cashFlowTone = cashFlowStatementReport?.is_reconciled ? "green" : "red";
  const missingCostCount = Number(inventoryValuationReport?.missing_cost_count || 0);
  const apAgingMultiCurrency = (apAgingReport?.totals_by_currency?.length ?? 0) > 1;
  const arAgingMultiCurrency = (arAgingReport?.totals_by_currency?.length ?? 0) > 1;
  const customerBalanceMultiCurrency = (customerBalanceReport?.totals_by_currency?.length ?? 0) > 1;
  const vendorBalanceMultiCurrency = (vendorBalanceReport?.totals_by_currency?.length ?? 0) > 1;

  return (
    <>
      <section className="status-strip compact" aria-label="Financial report status">
        <Metric label="Trial rows" value={formatNumber(trialBalanceReport?.row_count ?? trialRows.length)} tone="teal" />
        <Metric label="Balance" value={trialBalanceReport?.is_balanced ? "Balanced" : "Out"} tone={balanceTone} />
        <Metric label="GL detail" value={formatNumber(glDetailReport?.row_count ?? glDetailRows.length)} tone="teal" />
        <Metric label="GL basis" value={glDetailReport?.is_balanced ? "Balanced" : "Out"} tone={glDetailTone} />
        <Metric label="Register" value={formatNumber(journalRegisterReport?.journal_count ?? journalRegisterRows.length)} tone="teal" />
        <Metric label="Posted journals" value={formatNumber(journalRegisterReport?.posted_journal_count)} tone="green" />
        <Metric label="Net income" value={formatMoney(incomeStatementReport?.net_income)} tone="green" />
        <Metric label="Assets" value={formatMoney(balanceSheetReport?.total_assets)} tone="teal" />
        <Metric label="BS status" value={balanceSheetReport?.is_balanced ? "Balanced" : "Out"} tone={balanceSheetTone} />
        <Metric label="Cash flow" value={formatMoney(cashFlowStatementReport?.net_change_in_cash)} tone="green" />
        <Metric label="Cash recon" value={cashFlowStatementReport?.is_reconciled ? "Reconciled" : "Out"} tone={cashFlowTone} />
        <Metric label="Cash position" value={formatMoney(cashPositionReport?.total_cash_balance)} tone="green" />
        <Metric label="Bank accounts" value={formatNumber(cashPositionReport?.account_count)} tone="teal" />
        <Metric label="Value rows" value={formatNumber(inventoryValuationReport?.row_count ?? valuationRows.length)} tone="teal" />
        <Metric label="Inventory value" value={formatMoney(inventoryValuationReport?.total_inventory_value)} tone="green" />
        <Metric label="AP aging rows" value={formatNumber(apAgingReport?.row_count ?? apAgingRows.length)} tone="teal" />
        <Metric label="Open AP" value={apAgingMultiCurrency ? "Grouped" : formatMoney(apAgingReport?.total_open_amount)} tone="violet" />
        <Metric label="Vendors" value={formatNumber(vendorBalanceReport?.vendor_count)} tone="teal" />
        <Metric
          label="Net AP"
          value={vendorBalanceMultiCurrency ? "Grouped" : formatMoney(vendorBalanceReport?.total_net_payable_balance)}
          tone="green"
        />
        <Metric label="AR aging rows" value={formatNumber(arAgingReport?.row_count ?? arAgingRows.length)} tone="teal" />
        <Metric label="Open AR" value={arAgingMultiCurrency ? "Grouped" : formatMoney(arAgingReport?.total_open_amount)} tone="violet" />
        <Metric label="Customers" value={formatNumber(customerBalanceReport?.customer_count)} tone="teal" />
        <Metric
          label="Net AR"
          value={customerBalanceMultiCurrency ? "Grouped" : formatMoney(customerBalanceReport?.total_net_balance)}
          tone="green"
        />
        <Metric label="FA assets" value={formatNumber(fixedAssetRegisterReport?.asset_count)} tone="teal" />
        <Metric label="FA NBV" value={formatMoney(fixedAssetRegisterReport?.total_net_book_value)} tone="green" />
        <Metric label="FA forecast" value={formatMoney(fixedAssetForecastReport?.total_forecast_depreciation_amount)} tone="violet" />
        <Metric label="Disposals" value={formatNumber(fixedAssetDisposalReport?.disposal_count)} tone="amber" />
        <Metric label="Missing costs" value={formatNumber(missingCostCount)} tone={missingCostCount ? "amber" : "green"} />
        <Metric label="Close readiness" value={closeReadiness} tone={closeHardBlockers ? "red" : closeWarnings ? "amber" : "green"} />
        <Metric label="Close runs" value={formatNumber(closeSummary.run_count)} tone="teal" />
      </section>

      <section className="content-grid">
        <Panel
          title="Financial Close Dashboard"
          meta={financialCloseLoading ? "loading" : financialCloseDashboard?.generated_at || "not run"}
          wide
        >
          <FinancialCloseDashboardPanel
            busy={financialCloseBusy}
            dashboard={financialCloseDashboard}
            error={financialCloseError}
            errors={financialCloseErrors}
            form={financialCloseForm}
            hardBlockers={closeHardBlockers}
            latestResults={closeLatestResults}
            loading={financialCloseLoading}
            onCommit={onFinancialCloseCommit}
            onFormChange={onFinancialCloseFormChange}
            onOpenBudgetManagement={onOpenBudgetManagement}
            onOpenForecastManagement={onOpenForecastManagement}
            onOpenCashManagement={onOpenCashManagement}
            onOpenSubledgerPosting={onOpenSubledgerPosting}
            onOpenAdministration={onOpenAdministration}
            onPreview={onFinancialClosePreview}
            onRefresh={onFinancialCloseRefresh}
            passes={closePasses}
            preview={financialClosePreview}
            run={closePreviewRun}
            warnings={closeWarnings}
          />
        </Panel>

        <Panel title="Close Controls" meta="ERP-09 active">
          <ReadinessCards
            cards={[
              ["GL", "Checked", "Period, Trial Balance, approved unposted journals, pending journals, and void exclusion are evaluated."],
              ["AP/AR", "Checked", "Invoice matching, approvals, posting status, payment runs, draft cash, and open receivables are surfaced."],
              ["Inventory/FA", "Checked", "Valuation, disposal, depreciation, and Subledger Posting links are reviewed."],
              ["Audit", "Appending", "Readiness, Soft Close, and Final Close commits append Financial Close operation events."],
              ["Statements", "Available", "Income Statement, Balance Sheet, and Cash Flow reports below use posted GL activity and close-period basis notes."],
            ]}
          />
        </Panel>

        <Panel title="Income Statement" meta={incomeStatementLoading ? "loading" : incomeStatementReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Summarizes posted revenue and expense activity for the selected period or date range, with fiscal year-to-date amounts.
            </p>
            <div className="table-actions">
              <button className="control-button compact" onClick={onOpenBudgetManagement} type="button">
                <ClipboardCheck size={16} />
                <span>Budget vs Actual</span>
              </button>
              <button className="control-button compact" onClick={onOpenForecastManagement} type="button">
                <ClipboardList size={16} />
                <span>Forecasts</span>
              </button>
              <button className="control-button compact" disabled={incomeStatementLoading} onClick={onIncomeStatementReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={incomeStatementLoading} onClick={onIncomeStatementRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <FinancialStatementFilters
            filters={incomeStatementFilters}
            loading={incomeStatementLoading}
            onFilterChange={onIncomeStatementFilterChange}
            showAsOfDate={false}
          />

          {incomeStatementError && (
            <ValidationErrors
              errors={[{ field: "income_statement", code: "load_failed", message: incomeStatementError }]}
            />
          )}

          <StatementBasisNote report={incomeStatementReport} />
          <IncomeStatementTotals report={incomeStatementReport} />

          {incomeStatementRows.length ? (
            <IncomeStatementTable rows={incomeStatementRows} />
          ) : (
            <div className="empty-state tall">
              No posted revenue or expense activity matches the current filters. Posted General Ledger journal lines will appear here when available.
            </div>
          )}
        </Panel>

        <Panel title="Balance Sheet" meta={balanceSheetLoading ? "loading" : balanceSheetReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Presents cumulative asset, liability, and equity balances through the selected as-of date or fiscal period cutoff.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={balanceSheetLoading} onClick={onBalanceSheetReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={balanceSheetLoading} onClick={onBalanceSheetRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <FinancialStatementFilters
            filters={balanceSheetFilters}
            loading={balanceSheetLoading}
            onFilterChange={onBalanceSheetFilterChange}
            showAsOfDate
          />

          {balanceSheetError && (
            <ValidationErrors errors={[{ field: "balance_sheet", code: "load_failed", message: balanceSheetError }]} />
          )}

          <StatementBasisNote report={balanceSheetReport} />
          <BalanceSheetTotals report={balanceSheetReport} />

          {balanceSheetRows.length ? (
            <BalanceSheetTable rows={balanceSheetRows} />
          ) : (
            <div className="empty-state tall">
              No posted balance sheet activity matches the current filters. Asset, liability, and equity journal lines will appear here after posting.
            </div>
          )}
        </Panel>

        <Panel title="Cash Flow Statement" meta={cashFlowStatementLoading ? "loading" : cashFlowStatementReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Reconciles beginning cash, period cash activity, and ending cash using posted General Ledger cash-account lines and configurable statement mappings.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cashFlowStatementLoading} onClick={onCashFlowStatementReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={cashFlowStatementLoading} onClick={onCashFlowStatementRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <CashFlowStatementFilters
            filters={cashFlowStatementFilters}
            loading={cashFlowStatementLoading}
            onFilterChange={onCashFlowStatementFilterChange}
          />

          {cashFlowStatementError && (
            <ValidationErrors errors={[{ field: "cash_flow_statement", code: "load_failed", message: cashFlowStatementError }]} />
          )}

          <StatementBasisNote report={cashFlowStatementReport} />
          <CashFlowMappingNote report={cashFlowStatementReport} />
          <CashFlowStatementTotals report={cashFlowStatementReport} />

          {cashFlowRows.length ? (
            <CashFlowStatementTable rows={cashFlowRows} />
          ) : (
            <div className="empty-state tall">
              No posted cash-account activity matches the current filters. Configure cash accounts or post General Ledger activity to populate this statement.
            </div>
          )}
        </Panel>

        <Panel title="Cash Position" meta={cashPositionLoading ? "loading" : cashPositionReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Reads Cash Management bank accounts and Posted cash ledger entries to show book cash by bank account. Bank Reconciliation Status is maintained in Cash Management.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={cashPositionLoading} onClick={onCashPositionReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact" disabled={cashPositionLoading} onClick={onOpenCashManagement} type="button">
                <CircleDollarSign size={16} />
                <span>Open Cash Management</span>
              </button>
              <button className="control-button compact primary" disabled={cashPositionLoading} onClick={onCashPositionRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <div className="filter-bar">
            <label>
              <span>As of</span>
              <input
                onChange={(event) => onCashPositionFilterChange("as_of_date", event.target.value)}
                type="date"
                value={cashPositionFilters.as_of_date}
              />
            </label>
            <label>
              <span>Bank code</span>
              <input
                onChange={(event) => onCashPositionFilterChange("bank_account_code", event.target.value)}
                value={cashPositionFilters.bank_account_code}
              />
            </label>
            <label>
              <span>Currency</span>
              <select
                onChange={(event) => onCashPositionFilterChange("currency", event.target.value)}
                value={cashPositionFilters.currency}
              >
                <option value="">All</option>
                {vendorCurrencies.map((currency) => (
                  <option key={currency} value={currency}>
                    {currency}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Status</span>
              <select
                onChange={(event) => onCashPositionFilterChange("status", event.target.value)}
                value={cashPositionFilters.status}
              >
                <option value="">Active default</option>
                {bankAccountStatuses.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
            </label>
            <label className="checkbox-field">
              <input
                checked={cashPositionFilters.include_inactive}
                onChange={(event) => onCashPositionFilterChange("include_inactive", event.target.checked)}
                type="checkbox"
              />
              <span>Inactive</span>
            </label>
            <label className="checkbox-field">
              <input
                checked={cashPositionFilters.include_zero_balance}
                onChange={(event) => onCashPositionFilterChange("include_zero_balance", event.target.checked)}
                type="checkbox"
              />
              <span>Zero balances</span>
            </label>
          </div>

          {cashPositionError && (
            <ValidationErrors errors={[{ field: "cash_position", code: "load_failed", message: cashPositionError }]} />
          )}

          <div className="status-strip compact" aria-label="Financial Reporting Cash Position totals">
            <Metric label="Opening" value={formatMoney(cashPositionReport?.total_opening_balance)} tone="teal" />
            <Metric label="Inflows" value={formatMoney(cashPositionReport?.total_inflows)} tone="green" />
            <Metric label="Outflows" value={formatMoney(cashPositionReport?.total_outflows)} tone="amber" />
            <Metric label="Cash balance" value={formatMoney(cashPositionReport?.total_cash_balance)} tone="green" />
          </div>

          {cashPositionRows.length ? (
            <CashPositionTable rows={cashPositionRows} />
          ) : (
            <div className="empty-state tall">
              No Cash Management bank-account activity matches the current filters. Create bank accounts or post cash ledger entries to populate this report.
            </div>
          )}
          <div className="status-detail">
            <strong>Use Cash Management to compare this book cash to submitted bank statement balances and posted reconciliation evidence.</strong>
            <button className="control-button compact" onClick={onOpenCashManagement} type="button">
              <ShieldCheck size={16} />
              <span>Open Reconciliation</span>
            </button>
          </div>
        </Panel>

        <Panel title="Trial Balance" meta={trialBalanceLoading ? "loading" : trialBalanceReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Aggregates posted General Ledger journal lines by account. Draft, approval, rejected, and voided journals are excluded.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={trialBalanceLoading} onClick={onTrialBalanceReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={trialBalanceLoading} onClick={onTrialBalanceRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <TrialBalanceFilters
            filters={trialBalanceFilters}
            loading={trialBalanceLoading}
            onFilterChange={onTrialBalanceFilterChange}
          />

          {trialBalanceError && (
            <ValidationErrors
              errors={[{ field: "trial_balance", code: "load_failed", message: trialBalanceError }]}
            />
          )}

          <TrialBalanceTotals report={trialBalanceReport} />

          {trialRows.length ? (
            <TrialBalanceTable rows={trialRows} />
          ) : (
            <div className="empty-state tall">
              No posted journal activity matches the current filters. Posted journal entries will appear here after the General Ledger workflow posts them.
            </div>
          )}
        </Panel>

        <Panel title="GL Detail" meta={glDetailLoading ? "loading" : glDetailReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Lists General Ledger journal lines by posting date. Posted journals are the default basis; unposted rows can be included for operational review.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={glDetailLoading} onClick={onGlDetailReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={glDetailLoading} onClick={onGlDetailRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <GlDetailFilters
            filters={glDetailFilters}
            loading={glDetailLoading}
            onFilterChange={onGlDetailFilterChange}
          />

          {glDetailError && (
            <ValidationErrors errors={[{ field: "gl_detail", code: "load_failed", message: glDetailError }]} />
          )}

          {glDetailReport?.report_basis === "posted_and_unposted_journals" && (
            <div className="warning-note">
              This run includes unposted journals. Use the Journal Status column to separate operational rows from posted ledger activity.
            </div>
          )}

          <GlDetailTotals report={glDetailReport} />

          {glDetailRows.length ? (
            <GlDetailTable rows={glDetailRows} />
          ) : (
            <div className="empty-state tall">
              No General Ledger detail rows match the current filters. Posted journal lines appear here by default after journals are posted.
            </div>
          )}
        </Panel>

        <Panel
          title="Journal Register"
          meta={journalRegisterLoading ? "loading" : journalRegisterReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Lists journal documents across Draft, approval, Posted, Rejected, and Voided states with totals and lifecycle actors.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={journalRegisterLoading}
                onClick={onJournalRegisterReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={journalRegisterLoading}
                onClick={onJournalRegisterRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <JournalRegisterFilters
            filters={journalRegisterFilters}
            loading={journalRegisterLoading}
            onFilterChange={onJournalRegisterFilterChange}
          />

          {journalRegisterError && (
            <ValidationErrors
              errors={[{ field: "journal_register", code: "load_failed", message: journalRegisterError }]}
            />
          )}

          <JournalRegisterTotals report={journalRegisterReport} />

          {journalRegisterRows.length ? (
            <JournalRegisterTable rows={journalRegisterRows} />
          ) : (
            <div className="empty-state tall">
              No journal documents match the current filters. Draft through Voided journals appear here as the journal workflow creates them.
            </div>
          )}
        </Panel>

        <Panel title="Inventory Valuation" meta={inventoryValuationLoading ? "loading" : inventoryValuationReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Values tracked inventory by item and warehouse from Posted inventory transactions, using Item Master Standard Cost.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={inventoryValuationLoading} onClick={onInventoryValuationReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={inventoryValuationLoading} onClick={onInventoryValuationRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <InventoryValuationFilters
            filters={inventoryValuationFilters}
            loading={inventoryValuationLoading}
            onFilterChange={onInventoryValuationFilterChange}
          />

          {inventoryValuationError && (
            <ValidationErrors
              errors={[{ field: "inventory_valuation", code: "load_failed", message: inventoryValuationError }]}
            />
          )}

          {missingCostCount > 0 && (
            <div className="warning-note">
              {formatNumber(missingCostCount)} valuation {missingCostCount === 1 ? "row is" : "rows are"} missing Standard Cost and are valued at 0.00.
            </div>
          )}

          <InventoryValuationTotals report={inventoryValuationReport} />

          {valuationRows.length ? (
            <InventoryValuationTable rows={valuationRows} />
          ) : (
            <div className="empty-state tall">
              No posted tracked inventory quantity matches the current filters. Posted inventory transactions and cycle-count adjustments will appear here.
            </div>
          )}
        </Panel>

        <Panel title="AP Aging" meta={apAgingLoading ? "loading" : apAgingReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Ages Posted AP invoices by due date and open payable balance. Draft, match, approval, rejected, and voided invoices are excluded.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={apAgingLoading} onClick={onApAgingReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={apAgingLoading} onClick={onApAgingRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <ApAgingFilters
            filters={apAgingFilters}
            loading={apAgingLoading}
            onFilterChange={onApAgingFilterChange}
          />

          {apAgingError && <ValidationErrors errors={[{ field: "ap_aging", code: "load_failed", message: apAgingError }]} />}

          <ApAgingTotals report={apAgingReport} />

          {apAgingRows.length ? (
            <ApAgingTable rows={apAgingRows} />
          ) : (
            <div className="empty-state tall">
              No open Posted AP invoices match the current filters. Posted supplier invoices and payment run updates will appear here.
            </div>
          )}
        </Panel>

        <Panel
          title="Vendor Balances"
          meta={vendorBalanceLoading ? "loading" : vendorBalanceReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Aggregates vendor open payables, current and past-due exposure, scheduled payments, and vendor eligibility by currency.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={vendorBalanceLoading}
                onClick={onVendorBalanceReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={vendorBalanceLoading}
                onClick={onVendorBalanceRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <VendorBalanceFilters
            filters={vendorBalanceFilters}
            loading={vendorBalanceLoading}
            onFilterChange={onVendorBalanceFilterChange}
          />

          {vendorBalanceError && (
            <ValidationErrors
              errors={[{ field: "vendor_balances", code: "load_failed", message: vendorBalanceError }]}
            />
          )}

          <VendorBalanceTotals report={vendorBalanceReport} />

          {vendorBalanceRows.length ? (
            <VendorBalanceTable rows={vendorBalanceRows} />
          ) : (
            <div className="empty-state tall">
              No vendor payable balances match the current filters. Vendor balances appear after AP invoices are posted.
            </div>
          )}
        </Panel>

        <Panel title="AR Aging" meta={arAgingLoading ? "loading" : arAgingReport?.generated_at || "not run"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Ages Posted AR invoices by due date and current open amount. Draft, approval, rejected, and voided invoices are excluded.
            </p>
            <div className="table-actions">
              <button className="control-button compact" disabled={arAgingLoading} onClick={onArAgingReset} type="button">
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button className="control-button compact primary" disabled={arAgingLoading} onClick={onArAgingRun} type="button">
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <ArAgingFilters
            filters={arAgingFilters}
            loading={arAgingLoading}
            onFilterChange={onArAgingFilterChange}
          />

          {arAgingError && (
            <ValidationErrors errors={[{ field: "ar_aging", code: "load_failed", message: arAgingError }]} />
          )}

          <ArAgingTotals report={arAgingReport} />

          {arAgingRows.length ? (
            <ArAgingTable rows={arAgingRows} />
          ) : (
            <div className="empty-state tall">
              No open Posted AR invoices match the current filters. Posted invoices with open balances will appear here after AR invoice and cash receipt workflows update balances.
            </div>
          )}
        </Panel>

        <Panel
          title="Customer Balances"
          meta={customerBalanceLoading ? "loading" : customerBalanceReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Aggregates customer open receivables, current and past-due exposure, credit hold status, and unapplied cash visibility.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={customerBalanceLoading}
                onClick={onCustomerBalanceReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={customerBalanceLoading}
                onClick={onCustomerBalanceRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <CustomerBalanceFilters
            filters={customerBalanceFilters}
            loading={customerBalanceLoading}
            onFilterChange={onCustomerBalanceFilterChange}
          />

          {customerBalanceError && (
            <ValidationErrors
              errors={[{ field: "customer_balances", code: "load_failed", message: customerBalanceError }]}
            />
          )}

          <CustomerBalanceTotals report={customerBalanceReport} />

          {customerBalanceRows.length ? (
            <CustomerBalanceTable rows={customerBalanceRows} />
          ) : (
            <div className="empty-state tall">
              No customer balances match the current filters. Posted AR invoices and unapplied Posted cash receipts will appear here when available.
            </div>
          )}
        </Panel>

        <Panel
          title="Fixed Asset Register"
          meta={fixedAssetRegisterLoading ? "loading" : fixedAssetRegisterReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Lists committed fixed asset register records with current book values, latest transfer date, and disposal context.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={fixedAssetRegisterLoading}
                onClick={onFixedAssetRegisterReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={fixedAssetRegisterLoading}
                onClick={onFixedAssetRegisterRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <FixedAssetRegisterFilters
            filters={fixedAssetRegisterFilters}
            loading={fixedAssetRegisterLoading}
            onFilterChange={onFixedAssetRegisterFilterChange}
          />

          {fixedAssetRegisterError && (
            <ValidationErrors
              errors={[{ field: "fixed_asset_register", code: "load_failed", message: fixedAssetRegisterError }]}
            />
          )}

          <FixedAssetRegisterTotals report={fixedAssetRegisterReport} />

          {fixedAssetRegisterRows.length ? (
            <FixedAssetRegisterReportTable rows={fixedAssetRegisterRows} />
          ) : (
            <div className="empty-state tall">
              No fixed assets match the current filters. Capitalized assets appear by default; disposed and retired assets can be included with filters.
            </div>
          )}
        </Panel>

        <Panel
          title="Depreciation Forecast"
          meta={fixedAssetForecastLoading ? "loading" : fixedAssetForecastReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Forecasts remaining straight-line depreciation from committed fixed asset book values without creating schedules.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={fixedAssetForecastLoading}
                onClick={onFixedAssetForecastReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={fixedAssetForecastLoading}
                onClick={onFixedAssetForecastRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <FixedAssetForecastFilters
            filters={fixedAssetForecastFilters}
            loading={fixedAssetForecastLoading}
            onFilterChange={onFixedAssetForecastFilterChange}
          />

          {fixedAssetForecastError && (
            <ValidationErrors
              errors={[{ field: "depreciation_forecast", code: "load_failed", message: fixedAssetForecastError }]}
            />
          )}

          <FixedAssetForecastTotals report={fixedAssetForecastReport} />

          {fixedAssetForecastRows.length ? (
            <FixedAssetForecastReportTable rows={fixedAssetForecastRows} />
          ) : (
            <div className="empty-state tall">
              No remaining depreciation forecast lines match the current filters. Disposed, retired, and non-depreciable assets are excluded by default.
            </div>
          )}
        </Panel>

        <Panel
          title="Disposal Register"
          meta={fixedAssetDisposalLoading ? "loading" : fixedAssetDisposalReport?.generated_at || "not run"}
          wide
        >
          <div className="module-intro module-intro-actions">
            <p>
              Reviews fixed asset disposal workflow records with proceeds, costs, pre-disposal book value, and gain or loss.
            </p>
            <div className="table-actions">
              <button
                className="control-button compact"
                disabled={fixedAssetDisposalLoading}
                onClick={onFixedAssetDisposalReset}
                type="button"
              >
                <RefreshCw size={16} />
                <span>Reset</span>
              </button>
              <button
                className="control-button compact primary"
                disabled={fixedAssetDisposalLoading}
                onClick={onFixedAssetDisposalRun}
                type="button"
              >
                <Play size={16} />
                <span>Run Report</span>
              </button>
            </div>
          </div>

          <FixedAssetDisposalFilters
            filters={fixedAssetDisposalFilters}
            loading={fixedAssetDisposalLoading}
            onFilterChange={onFixedAssetDisposalFilterChange}
          />

          {fixedAssetDisposalError && (
            <ValidationErrors
              errors={[{ field: "fixed_asset_disposals", code: "load_failed", message: fixedAssetDisposalError }]}
            />
          )}

          <FixedAssetDisposalTotals report={fixedAssetDisposalReport} />

          {fixedAssetDisposalRows.length ? (
            <FixedAssetDisposalReportTable rows={fixedAssetDisposalRows} />
          ) : (
            <div className="empty-state tall">
              No fixed asset disposal records match the current filters. Draft through Posted disposal workflow records appear here once created.
            </div>
          )}
        </Panel>

        <Panel title="Report Controls" meta="read only">
          <ReadinessCards
            cards={[
              ["Posted Only", "Enforced", "Trial Balance, Inventory Valuation, and AR reports exclude draft and voided source activity."],
              ["GL Detail", "Read Only", "Posted journals are the default ledger basis; unposted rows are opt-in and visibly marked."],
              ["Journal Register", "All Statuses", "Journal document reporting includes Draft through Voided with lifecycle actor filters."],
              ["Statements", "Read Only", "Income Statement, Balance Sheet, and Cash Flow reports use posted GL activity and close-period basis notes."],
              ["Audit", "No Append", "Report GET requests do not write workflow operation events."],
              ["Fixed Assets", "Read Only", "Asset Register, Depreciation Forecast, and Disposal Register reports read committed FA records."],
              ["Currency", "Grouped", "AR Aging and Customer Balance totals are grouped by currency when more than one currency is present."],
              ["CSV Export", "Follow-up", "Report CSV export remains documented as a near-term enhancement."],
            ]}
          />
        </Panel>
      </section>
    </>
  );
}

function FinancialCloseDashboardPanel({
  busy,
  dashboard,
  error,
  errors,
  form,
  hardBlockers,
  latestResults,
  loading,
  onCommit,
  onFormChange,
  onOpenBudgetManagement,
  onOpenForecastManagement,
  onOpenCashManagement,
  onOpenSubledgerPosting,
  onOpenAdministration,
  onPreview,
  onRefresh,
  passes,
  preview,
  run,
  warnings,
}) {
  const periods = dashboard?.periods ?? [];
  const fiscalYears = [...new Set(periods.map((period) => period.fiscal_year).filter(Boolean))].sort();
  const periodOptions = periods.filter((period) => !form.fiscal_year || period.fiscal_year === form.fiscal_year);
  const latestRun = dashboard?.latest_run;
  const currentAction = preview?.action ?? "";
  const canCommit = (action) => Boolean(preview?.validation?.valid && currentAction === action && !busy);
  const previewRun = preview?.preview?.run;

  return (
    <>
      <div className="module-intro module-intro-actions">
        <p>
          Coordinate close readiness across GL, Cash, AP, AR, Inventory, Fixed Assets, and Subledger Posting before controlled close.
        </p>
        <div className="table-actions">
          <button className="control-button compact" onClick={onOpenBudgetManagement} type="button">
            <ClipboardCheck size={16} />
            <span>Open Budget</span>
          </button>
          <button className="control-button compact" onClick={onOpenForecastManagement} type="button">
            <ClipboardList size={16} />
            <span>Open Forecast</span>
          </button>
          <button className="control-button compact" onClick={onOpenCashManagement} type="button">
            <CircleDollarSign size={16} />
            <span>Open Cash</span>
          </button>
          <button className="control-button compact" onClick={onOpenSubledgerPosting} type="button">
            <ClipboardList size={16} />
            <span>Posting Workbench</span>
          </button>
          <button className="control-button compact" onClick={onOpenAdministration} type="button">
            <ClipboardCheck size={16} />
            <span>Accounting Config</span>
          </button>
          <button className="control-button compact" disabled={loading} onClick={onRefresh} type="button">
            <RefreshCw size={16} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      <div className="report-filter-grid financial-close-filters">
        <label className="form-field">
          <span>Close run</span>
          <input
            disabled={busy}
            onChange={(event) => onFormChange("close_run_number", event.target.value)}
            placeholder="FC-2026-01"
            value={form.close_run_number}
          />
        </label>
        <label className="form-field">
          <span>Fiscal year</span>
          {fiscalYears.length ? (
            <select
              disabled={busy}
              onChange={(event) => onFormChange("fiscal_year", event.target.value)}
              value={form.fiscal_year}
            >
              <option value="">Select year</option>
              {fiscalYears.map((year) => (
                <option key={year} value={year}>
                  {year}
                </option>
              ))}
            </select>
          ) : (
            <input
              disabled={busy}
              onChange={(event) => onFormChange("fiscal_year", event.target.value)}
              placeholder="2026"
              value={form.fiscal_year}
            />
          )}
        </label>
        <label className="form-field">
          <span>Fiscal period</span>
          <select
            disabled={busy || !periods.length}
            onChange={(event) => onFormChange("period_id", event.target.value)}
            value={form.period_id}
          >
            <option value="">Select period</option>
            {periodOptions.map((period) => (
              <option key={period.period_id} value={period.period_id}>
                {period.period_name || period.period_id} - {period.status}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Actor</span>
          <input
            disabled={busy}
            onChange={(event) => onFormChange("actor", event.target.value)}
            placeholder="controller@example.com"
            value={form.actor}
          />
        </label>
        <label className="form-field span-2">
          <span>Notes</span>
          <input
            disabled={busy}
            onChange={(event) => onFormChange("notes", event.target.value)}
            placeholder="Month-end close review"
            value={form.notes}
          />
        </label>
        <label className="form-field span-2">
          <span>Reason</span>
          <input
            disabled={busy}
            onChange={(event) => onFormChange("reason", event.target.value)}
            placeholder="Required for future reopen controls"
            value={form.reason}
          />
        </label>
      </div>

      {(error || errors.length > 0) && (
        <ValidationErrors
          errors={errors.length ? errors : [{ field: "financial_close", code: "load_failed", message: error }]}
        />
      )}

      <div className="financial-close-actions">
        <button className="control-button compact" disabled={busy || loading} onClick={() => onPreview("readiness")} type="button">
          <Eye size={16} />
          <span>Preview Readiness</span>
        </button>
        <button
          className="control-button compact primary"
          disabled={!canCommit("RUN_CLOSE_READINESS")}
          onClick={() => onCommit("readiness")}
          type="button"
        >
          <Save size={16} />
          <span>Commit Readiness</span>
        </button>
        <button className="control-button compact" disabled={busy || loading} onClick={() => onPreview("soft-close")} type="button">
          <Eye size={16} />
          <span>Preview Soft Close</span>
        </button>
        <button
          className="control-button compact primary"
          disabled={!canCommit("SOFT_CLOSE_PERIOD")}
          onClick={() => onCommit("soft-close")}
          type="button"
        >
          <Lock size={16} />
          <span>Commit Soft Close</span>
        </button>
        <button className="control-button compact" disabled={busy || loading} onClick={() => onPreview("final-close")} type="button">
          <Eye size={16} />
          <span>Preview Final Close</span>
        </button>
        <button
          className="control-button compact primary"
          disabled={!canCommit("FINAL_CLOSE_PERIOD")}
          onClick={() => onCommit("final-close")}
          type="button"
        >
          <Lock size={16} />
          <span>Commit Final Close</span>
        </button>
      </div>

      <div className="preview-summary financial-close-summary">
        <div>
          <span>Readiness</span>
          <strong>{run?.readiness_status ?? "Not Run"}</strong>
        </div>
        <div>
          <span>Hard blockers</span>
          <strong>{formatNumber(hardBlockers)}</strong>
        </div>
        <div>
          <span>Warnings</span>
          <strong>{formatNumber(warnings)}</strong>
        </div>
        <div>
          <span>Passes</span>
          <strong>{formatNumber(passes)}</strong>
        </div>
        <div>
          <span>Run status</span>
          <strong>{run?.status ?? latestRun?.status ?? "No run"}</strong>
        </div>
        <div>
          <span>Period</span>
          <strong>{run?.period_name || form.period_id || "Not selected"}</strong>
        </div>
        <div>
          <span>Latest committed</span>
          <strong>{latestRun?.close_run_number ?? "None"}</strong>
        </div>
        <div>
          <span>Preview</span>
          <strong>{previewRun ? financialCloseActionLabel(currentAction) : "Not active"}</strong>
        </div>
      </div>

      <FinancialCloseChecklist rows={latestResults} />
      <FinancialCloseEvidenceTable rows={latestResults} />
    </>
  );
}

function financialCloseActionLabel(action) {
  const labels = {
    RUN_CLOSE_READINESS: "Readiness Check",
    SOFT_CLOSE_PERIOD: "Soft Close",
    FINAL_CLOSE_PERIOD: "Final Close",
  };
  return labels[action] ?? "No preview";
}

function FinancialCloseChecklist({ rows }) {
  const modules = ["General Ledger", "Accounts Payable", "Accounts Receivable", "Inventory", "Fixed Assets"];
  const summaries = modules.map((module) => {
    const moduleRows = rows.filter((row) => row.module === module);
    return {
      module,
      hard: moduleRows.filter((row) => row.severity === "Hard Blocker").length,
      warnings: moduleRows.filter((row) => row.severity === "Warning").length,
      passes: moduleRows.filter((row) => row.severity === "Pass").length,
      count: moduleRows.length,
    };
  });
  return (
    <div className="financial-close-checklist">
      {summaries.map((summary) => (
        <div key={summary.module}>
          <span>{summary.module}</span>
          <strong>{summary.count ? `${summary.passes}/${summary.count} passed` : "No checks yet"}</strong>
          <small>
            {formatNumber(summary.hard)} hard blockers / {formatNumber(summary.warnings)} warnings
          </small>
        </div>
      ))}
    </div>
  );
}

function FinancialCloseEvidenceTable({ rows }) {
  if (!rows.length) {
    return (
      <div className="empty-state tall">
        Run a close readiness preview to see module-by-module evidence before committing close results.
      </div>
    );
  }
  return (
    <div className="table-wrap financial-close-evidence">
      <table>
        <thead>
          <tr>
            <th>Check</th>
            <th>Module</th>
            <th>Severity</th>
            <th>Records</th>
            <th>Amount</th>
            <th>Evidence</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.close_check_result_id || row.check_code}>
              <td>
                <div className="stacked-cell">
                  <span>{row.check_name}</span>
                  <small>{row.details_summary}</small>
                </div>
              </td>
              <td>{row.module}</td>
              <td>
                <CloseSeverityBadge severity={row.severity} />
              </td>
              <td>{formatNumber(row.record_count)}</td>
              <td>{formatMoney(row.amount)}</td>
              <td>{row.evidence_reference}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CloseSeverityBadge({ severity }) {
  const className = String(severity || "Pass").toLowerCase().replace(/\s+/g, "-");
  return <span className={`severity-badge ${className}`}>{severity || "Pass"}</span>;
}

function TrialBalanceFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Fiscal year</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("fiscal_year", event.target.value)}
          placeholder="2026"
          value={filters.fiscal_year}
        />
      </label>
      <label className="form-field">
        <span>Period ID</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("period_id", event.target.value)}
          placeholder="FP-2026-1"
          value={filters.period_id}
        />
      </label>
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Account code</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("account_code", event.target.value)}
          placeholder="1000"
          value={filters.account_code}
        />
      </label>
      <label className="form-field">
        <span>Account type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("account_type", event.target.value)}
          value={filters.account_type}
        >
          <option value="">All account types</option>
          {chartAccountTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_activity)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_activity", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero activity</span>
      </label>
    </div>
  );
}

function GlDetailFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Fiscal year</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("fiscal_year", event.target.value)}
          placeholder="2026"
          value={filters.fiscal_year}
        />
      </label>
      <label className="form-field">
        <span>Period ID</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("period_id", event.target.value)}
          placeholder="FP-2026-1"
          value={filters.period_id}
        />
      </label>
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Account code</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("account_code", event.target.value)}
          placeholder="1000"
          value={filters.account_code}
        />
      </label>
      <label className="form-field">
        <span>Account type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("account_type", event.target.value)}
          value={filters.account_type}
        >
          <option value="">All account types</option>
          {chartAccountTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Department</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("department", event.target.value)}
          placeholder="Ops"
          value={filters.department}
        />
      </label>
      <label className="form-field">
        <span>Project</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("project", event.target.value)}
          placeholder="ERP"
          value={filters.project}
        />
      </label>
      <label className="form-field">
        <span>Source</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("source", event.target.value)}
          placeholder="Manual"
          value={filters.source}
        />
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_unposted)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_unposted", event.target.checked)}
          type="checkbox"
        />
        <span>Include unposted</span>
      </label>
    </div>
  );
}

function JournalRegisterFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Fiscal year</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("fiscal_year", event.target.value)}
          placeholder="2026"
          value={filters.fiscal_year}
        />
      </label>
      <label className="form-field">
        <span>Period ID</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("period_id", event.target.value)}
          placeholder="FP-2026-1"
          value={filters.period_id}
        />
      </label>
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Source</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("source", event.target.value)}
          placeholder="Manual"
          value={filters.source}
        />
      </label>
      <label className="form-field">
        <span>Status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("journal_status", event.target.value)}
          value={filters.journal_status}
        >
          <option value="">All statuses</option>
          {journalEntryStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Journal number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("journal_number", event.target.value)}
          placeholder="JE-100"
          value={filters.journal_number}
        />
      </label>
      <label className="form-field">
        <span>Created by</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("created_by", event.target.value)}
          placeholder="creator@example.com"
          value={filters.created_by}
        />
      </label>
      <label className="form-field">
        <span>Approved by</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("approved_by", event.target.value)}
          placeholder="approver@example.com"
          value={filters.approved_by}
        />
      </label>
      <label className="form-field">
        <span>Posted by</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("posted_by", event.target.value)}
          placeholder="poster@example.com"
          value={filters.posted_by}
        />
      </label>
    </div>
  );
}

function FinancialStatementFilters({ filters, loading, onFilterChange, showAsOfDate }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Fiscal year</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("fiscal_year", event.target.value)}
          placeholder="2026"
          value={filters.fiscal_year}
        />
      </label>
      <label className="form-field">
        <span>Period ID</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("period_id", event.target.value)}
          placeholder="FP-2026-1"
          value={filters.period_id}
        />
      </label>
      {showAsOfDate && (
        <label className="form-field">
          <span>As of date</span>
          <input
            disabled={loading}
            onChange={(event) => onFilterChange("as_of_date", event.target.value)}
            type="date"
            value={filters.as_of_date}
          />
        </label>
      )}
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Account code</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("account_code", event.target.value)}
          placeholder="4000"
          value={filters.account_code}
        />
      </label>
      <label className="form-field">
        <span>Account type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("account_type", event.target.value)}
          value={filters.account_type}
        >
          <option value="">All account types</option>
          {chartAccountTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Department</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("department", event.target.value)}
          placeholder="Ops"
          value={filters.department}
        />
      </label>
      <label className="form-field">
        <span>Project</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("project", event.target.value)}
          placeholder="ERP"
          value={filters.project}
        />
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_activity)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_activity", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero activity</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_unposted)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_unposted", event.target.checked)}
          type="checkbox"
        />
        <span>Include unposted</span>
      </label>
    </div>
  );
}

function CashFlowStatementFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Fiscal year</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("fiscal_year", event.target.value)}
          placeholder="2026"
          value={filters.fiscal_year}
        />
      </label>
      <label className="form-field">
        <span>Period ID</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("period_id", event.target.value)}
          placeholder="FP-2026-1"
          value={filters.period_id}
        />
      </label>
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Cash account</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("cash_account_code", event.target.value)}
          placeholder="1000"
          value={filters.cash_account_code}
        />
      </label>
      <label className="form-field">
        <span>Section</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("section", event.target.value)}
          value={filters.section}
        >
          <option value="">All sections</option>
          {cashFlowSections.map((section) => (
            <option key={section} value={section}>
              {section}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Department</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("department", event.target.value)}
          placeholder="Ops"
          value={filters.department}
        />
      </label>
      <label className="form-field">
        <span>Project</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("project", event.target.value)}
          placeholder="ERP"
          value={filters.project}
        />
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_activity)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_activity", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero activity</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_unposted)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_unposted", event.target.checked)}
          type="checkbox"
        />
        <span>Include unposted</span>
      </label>
    </div>
  );
}

function InventoryValuationFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Item number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("item_number", event.target.value)}
          placeholder="ITEM-100"
          value={filters.item_number}
        />
      </label>
      <label className="form-field">
        <span>Warehouse code</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("warehouse_code", event.target.value)}
          placeholder="MAIN"
          value={filters.warehouse_code}
        />
      </label>
      <label className="form-field">
        <span>Category</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("category", event.target.value)}
          placeholder="Finished Goods"
          value={filters.category}
        />
      </label>
      <label className="form-field">
        <span>Item type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("item_type", event.target.value)}
          value={filters.item_type}
        >
          <option value="">All item types</option>
          {itemTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Valuation method</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("valuation_method", event.target.value)}
          value={filters.valuation_method}
        >
          <option value="">All methods</option>
          {itemValuationMethods.map((method) => (
            <option key={method} value={method}>
              {method}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_quantity)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_quantity", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero quantity</span>
      </label>
    </div>
  );
}

function ApAgingFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Vendor number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("vendor_number", event.target.value)}
          placeholder="V-100"
          value={filters.vendor_number}
        />
      </label>
      <label className="form-field">
        <span>Vendor status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("vendor_status", event.target.value)}
          value={filters.vendor_status}
        >
          <option value="">All statuses</option>
          {vendorStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Currency</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("currency", event.target.value)}
          value={filters.currency}
        >
          <option value="">All currencies</option>
          {vendorCurrencies.map((currency) => (
            <option key={currency} value={currency}>
              {currency}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Aging bucket</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("aging_bucket", event.target.value)}
          value={filters.aging_bucket}
        >
          <option value="">All buckets</option>
          {arAgingBuckets.map((bucket) => (
            <option key={bucket} value={bucket}>
              {bucket}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Payment status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("payment_status", event.target.value)}
          value={filters.payment_status}
        >
          <option value="">All payments</option>
          {apPaymentStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_balance)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_balance", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero balance</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_scheduled_payments)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_scheduled_payments", event.target.checked)}
          type="checkbox"
        />
        <span>Show scheduled</span>
      </label>
    </div>
  );
}

function VendorBalanceFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Vendor number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("vendor_number", event.target.value)}
          placeholder="V-100"
          value={filters.vendor_number}
        />
      </label>
      <label className="form-field">
        <span>Vendor status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("vendor_status", event.target.value)}
          value={filters.vendor_status}
        >
          <option value="">All statuses</option>
          {vendorStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Currency</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("currency", event.target.value)}
          value={filters.currency}
        >
          <option value="">All currencies</option>
          {vendorCurrencies.map((currency) => (
            <option key={currency} value={currency}>
              {currency}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_balance)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_balance", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero balance</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_scheduled_payments)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_scheduled_payments", event.target.checked)}
          type="checkbox"
        />
        <span>Show scheduled</span>
      </label>
    </div>
  );
}

function ArAgingFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Customer number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("customer_number", event.target.value)}
          placeholder="C-100"
          value={filters.customer_number}
        />
      </label>
      <label className="form-field">
        <span>Customer status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("customer_status", event.target.value)}
          value={filters.customer_status}
        >
          <option value="">All statuses</option>
          {customerStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Currency</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("currency", event.target.value)}
          value={filters.currency}
        >
          <option value="">All currencies</option>
          {customerCurrencies.map((currency) => (
            <option key={currency} value={currency}>
              {currency}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Aging bucket</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("aging_bucket", event.target.value)}
          value={filters.aging_bucket}
        >
          <option value="">All buckets</option>
          {arAgingBuckets.map((bucket) => (
            <option key={bucket} value={bucket}>
              {bucket}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_balance)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_balance", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero balance</span>
      </label>
    </div>
  );
}

function CustomerBalanceFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Customer number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("customer_number", event.target.value)}
          placeholder="C-100"
          value={filters.customer_number}
        />
      </label>
      <label className="form-field">
        <span>Customer status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("customer_status", event.target.value)}
          value={filters.customer_status}
        >
          <option value="">All statuses</option>
          {customerStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Currency</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("currency", event.target.value)}
          value={filters.currency}
        >
          <option value="">All currencies</option>
          {customerCurrencies.map((currency) => (
            <option key={currency} value={currency}>
              {currency}
            </option>
          ))}
        </select>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_zero_balance)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_zero_balance", event.target.checked)}
          type="checkbox"
        />
        <span>Include zero balance</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_unapplied_cash)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_unapplied_cash", event.target.checked)}
          type="checkbox"
        />
        <span>Include unapplied cash</span>
      </label>
    </div>
  );
}

function FixedAssetRegisterFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Asset number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_number", event.target.value)}
          placeholder="FA-100"
          value={filters.asset_number}
        />
      </label>
      <label className="form-field">
        <span>Category</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_category", event.target.value)}
          placeholder="Manufacturing Equipment"
          value={filters.asset_category}
        />
      </label>
      <label className="form-field">
        <span>Asset type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("asset_type", event.target.value)}
          value={filters.asset_type}
        >
          <option value="">All types</option>
          {fixedAssetTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("status", event.target.value)}
          value={filters.status}
        >
          <option value="">Default statuses</option>
          {fixedAssetStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Department</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("department", event.target.value)}
          placeholder="Operations"
          value={filters.department}
        />
      </label>
      <label className="form-field">
        <span>Location</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("location", event.target.value)}
          placeholder="DAL"
          value={filters.location}
        />
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_disposed)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_disposed", event.target.checked)}
          type="checkbox"
        />
        <span>Include disposed</span>
      </label>
      <label className="checkbox-field report-checkbox">
        <input
          checked={Boolean(filters.include_retired)}
          disabled={loading}
          onChange={(event) => onFilterChange("include_retired", event.target.checked)}
          type="checkbox"
        />
        <span>Include retired</span>
      </label>
    </div>
  );
}

function FixedAssetForecastFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>As of date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("as_of_date", event.target.value)}
          type="date"
          value={filters.as_of_date}
        />
      </label>
      <label className="form-field">
        <span>Asset number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_number", event.target.value)}
          placeholder="FA-100"
          value={filters.asset_number}
        />
      </label>
      <label className="form-field">
        <span>Category</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_category", event.target.value)}
          placeholder="Manufacturing Equipment"
          value={filters.asset_category}
        />
      </label>
      <label className="form-field">
        <span>Asset type</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("asset_type", event.target.value)}
          value={filters.asset_type}
        >
          <option value="">All types</option>
          {fixedAssetTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Method</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("depreciation_method", event.target.value)}
          value={filters.depreciation_method}
        >
          <option value="">All methods</option>
          {fixedAssetDepreciationMethods.map((method) => (
            <option key={method} value={method}>
              {method}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Department</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("department", event.target.value)}
          placeholder="Operations"
          value={filters.department}
        />
      </label>
      <label className="form-field">
        <span>Location</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("location", event.target.value)}
          placeholder="DAL"
          value={filters.location}
        />
      </label>
    </div>
  );
}

function FixedAssetDisposalFilters({ filters, loading, onFilterChange }) {
  return (
    <div className="report-filter-grid">
      <label className="form-field">
        <span>Start date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("start_date", event.target.value)}
          type="date"
          value={filters.start_date}
        />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("end_date", event.target.value)}
          type="date"
          value={filters.end_date}
        />
      </label>
      <label className="form-field">
        <span>Asset number</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_number", event.target.value)}
          placeholder="FA-100"
          value={filters.asset_number}
        />
      </label>
      <label className="form-field">
        <span>Category</span>
        <input
          disabled={loading}
          onChange={(event) => onFilterChange("asset_category", event.target.value)}
          placeholder="Manufacturing Equipment"
          value={filters.asset_category}
        />
      </label>
      <label className="form-field">
        <span>Method</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("disposal_method", event.target.value)}
          value={filters.disposal_method}
        >
          <option value="">All methods</option>
          {fixedAssetDisposalMethods.map((method) => (
            <option key={method} value={method}>
              {method}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Status</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("status", event.target.value)}
          value={filters.status}
        >
          <option value="">All statuses</option>
          {fixedAssetLifecycleStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Approval</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("approval_status", event.target.value)}
          value={filters.approval_status}
        >
          <option value="">All approvals</option>
          {fixedAssetLifecycleStatuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}

function TrialBalanceTotals({ report }) {
  const statusClass = report?.is_balanced ? "balanced" : "out-of-balance";
  return (
    <div className={`trial-balance-totals ${statusClass}`}>
      <div>
        <span>Total debits</span>
        <strong>{formatMoney(report?.total_debits)}</strong>
      </div>
      <div>
        <span>Total credits</span>
        <strong>{formatMoney(report?.total_credits)}</strong>
      </div>
      <div>
        <span>Net debits</span>
        <strong>{formatMoney(report?.total_net_debits)}</strong>
      </div>
      <div>
        <span>Net credits</span>
        <strong>{formatMoney(report?.total_net_credits)}</strong>
      </div>
      <div>
        <span>Status</span>
        <strong>{report?.is_balanced ? "Balanced" : "Out of balance"}</strong>
      </div>
    </div>
  );
}

function GlDetailTotals({ report }) {
  const statusClass = report?.is_balanced ? "balanced" : "out-of-balance";
  const basisLabel = report?.report_basis === "posted_and_unposted_journals" ? "Posted + unposted" : "Posted";
  return (
    <div className={`trial-balance-totals ${statusClass}`}>
      <div>
        <span>Total debits</span>
        <strong>{formatMoney(report?.total_debits)}</strong>
      </div>
      <div>
        <span>Total credits</span>
        <strong>{formatMoney(report?.total_credits)}</strong>
      </div>
      <div>
        <span>Net debits</span>
        <strong>{formatMoney(report?.total_net_debits)}</strong>
      </div>
      <div>
        <span>Net credits</span>
        <strong>{formatMoney(report?.total_net_credits)}</strong>
      </div>
      <div>
        <span>Rows</span>
        <strong>{formatNumber(report?.row_count)}</strong>
      </div>
      <div>
        <span>Journals</span>
        <strong>{formatNumber(report?.journal_count)}</strong>
      </div>
      <div>
        <span>Accounts</span>
        <strong>{formatNumber(report?.account_count)}</strong>
      </div>
      <div>
        <span>Basis</span>
        <strong>{basisLabel}</strong>
      </div>
      <div>
        <span>Status</span>
        <strong>{report?.is_balanced ? "Balanced" : "Out of balance"}</strong>
      </div>
    </div>
  );
}

function JournalRegisterTotals({ report }) {
  return (
    <div className="trial-balance-totals ar-report-totals balanced">
      <div>
        <span>Journals</span>
        <strong>{formatNumber(report?.journal_count)}</strong>
      </div>
      <div>
        <span>Lines</span>
        <strong>{formatNumber(report?.line_count)}</strong>
      </div>
      <div>
        <span>Total debits</span>
        <strong>{formatMoney(report?.total_debits)}</strong>
      </div>
      <div>
        <span>Total credits</span>
        <strong>{formatMoney(report?.total_credits)}</strong>
      </div>
      <div>
        <span>Posted</span>
        <strong>{formatNumber(report?.posted_journal_count)}</strong>
      </div>
      <div>
        <span>Draft</span>
        <strong>{formatNumber(report?.draft_journal_count)}</strong>
      </div>
      <div>
        <span>Pending</span>
        <strong>{formatNumber(report?.pending_approval_journal_count)}</strong>
      </div>
      <div>
        <span>Approved</span>
        <strong>{formatNumber(report?.approved_journal_count)}</strong>
      </div>
      <div>
        <span>Rejected</span>
        <strong>{formatNumber(report?.rejected_journal_count)}</strong>
      </div>
      <div>
        <span>Voided</span>
        <strong>{formatNumber(report?.voided_journal_count)}</strong>
      </div>
    </div>
  );
}

function StatementBasisNote({ report }) {
  if (!report?.report_basis_note) return null;
  return (
    <div className={report.report_basis === "posted_and_unposted_journals" ? "warning-note" : "status-detail"}>
      <strong>{report.period_status || "Reporting basis"}</strong>
      <span>{report.report_basis_note}</span>
      {report.close_run_number && <small>Close run {report.close_run_number}</small>}
    </div>
  );
}

function IncomeStatementTotals({ report }) {
  return (
    <div className="trial-balance-totals ar-report-totals balanced">
      <div>
        <span>Revenue</span>
        <strong>{formatMoney(report?.total_revenue)}</strong>
      </div>
      <div>
        <span>Expense</span>
        <strong>{formatMoney(report?.total_expense)}</strong>
      </div>
      <div>
        <span>Gross profit</span>
        <strong>{report?.gross_profit_available ? formatMoney(report?.gross_profit) : "N/A"}</strong>
      </div>
      <div>
        <span>Operating income</span>
        <strong>{report?.operating_income_available ? formatMoney(report?.operating_income) : "N/A"}</strong>
      </div>
      <div>
        <span>Net income</span>
        <strong>{formatMoney(report?.net_income)}</strong>
      </div>
      <div>
        <span>Rows</span>
        <strong>{formatNumber(report?.row_count)}</strong>
      </div>
      <div>
        <span>Basis</span>
        <strong>{report?.report_basis === "posted_and_unposted_journals" ? "Posted + unposted" : "Posted"}</strong>
      </div>
    </div>
  );
}

function BalanceSheetTotals({ report }) {
  const statusClass = report?.is_balanced ? "balanced" : "out-of-balance";
  return (
    <div className={`trial-balance-totals ar-report-totals ${statusClass}`}>
      <div>
        <span>Assets</span>
        <strong>{formatMoney(report?.total_assets)}</strong>
      </div>
      <div>
        <span>Liabilities</span>
        <strong>{formatMoney(report?.total_liabilities)}</strong>
      </div>
      <div>
        <span>Equity</span>
        <strong>{formatMoney(report?.total_equity)}</strong>
      </div>
      <div>
        <span>Net income</span>
        <strong>{formatMoney(report?.current_period_net_income)}</strong>
      </div>
      <div>
        <span>L + E</span>
        <strong>{formatMoney(report?.liabilities_and_equity)}</strong>
      </div>
      <div>
        <span>Difference</span>
        <strong>{formatMoney(report?.accounting_equation_difference)}</strong>
      </div>
      <div>
        <span>Status</span>
        <strong>{report?.is_balanced ? "Balanced" : "Out of balance"}</strong>
      </div>
    </div>
  );
}

function CashFlowMappingNote({ report }) {
  if (!report?.mapping_message) return null;
  return (
    <div className={report.mapping_status === "ok" ? "status-detail" : "warning-note"}>
      <strong>{report.mapping_status === "ok" ? "Mapping basis" : "Mapping needed"}</strong>
      <span>{report.mapping_message}</span>
      {report.mapping_basis && <small>{report.mapping_basis}</small>}
    </div>
  );
}

function CashFlowStatementTotals({ report }) {
  const statusClass = report?.is_reconciled ? "balanced" : "out-of-balance";
  return (
    <div className={`trial-balance-totals ar-report-totals ${statusClass}`}>
      <div>
        <span>Beginning cash</span>
        <strong>{formatMoney(report?.beginning_cash_balance)}</strong>
      </div>
      <div>
        <span>Operating</span>
        <strong>{formatMoney(report?.operating_cash_flow)}</strong>
      </div>
      <div>
        <span>Investing</span>
        <strong>{formatMoney(report?.investing_cash_flow)}</strong>
      </div>
      <div>
        <span>Financing</span>
        <strong>{formatMoney(report?.financing_cash_flow)}</strong>
      </div>
      <div>
        <span>Unclassified</span>
        <strong>{formatMoney(report?.unclassified_cash_flow)}</strong>
      </div>
      <div>
        <span>Net change</span>
        <strong>{formatMoney(report?.net_change_in_cash)}</strong>
      </div>
      <div>
        <span>Ending cash</span>
        <strong>{formatMoney(report?.ending_cash_balance)}</strong>
      </div>
      <div>
        <span>Difference</span>
        <strong>{formatMoney(report?.cash_reconciliation_difference)}</strong>
      </div>
      <div>
        <span>Status</span>
        <strong>{report?.is_reconciled ? "Reconciled" : "Out of balance"}</strong>
      </div>
    </div>
  );
}

function InventoryValuationTotals({ report }) {
  const hasMissingCosts = Number(report?.missing_cost_count || 0) > 0;
  return (
    <div className={`trial-balance-totals inventory-valuation-totals ${hasMissingCosts ? "out-of-balance" : "balanced"}`}>
      <div>
        <span>Total quantity</span>
        <strong>{formatNumber(report?.total_quantity_on_hand)}</strong>
      </div>
      <div>
        <span>Total value</span>
        <strong>{formatMoney(report?.total_inventory_value)}</strong>
      </div>
      <div>
        <span>Rows</span>
        <strong>{formatNumber(report?.row_count)}</strong>
      </div>
      <div>
        <span>Items</span>
        <strong>{formatNumber(report?.item_count)}</strong>
      </div>
      <div>
        <span>Warehouses</span>
        <strong>{formatNumber(report?.warehouse_count)}</strong>
      </div>
      <div>
        <span>Missing costs</span>
        <strong>{formatNumber(report?.missing_cost_count)}</strong>
      </div>
    </div>
  );
}

function ApAgingTotals({ report }) {
  const totalsByCurrency = report?.totals_by_currency ?? [];
  return (
    <>
      <div className="trial-balance-totals ar-report-totals balanced">
        <div>
          <span>Current</span>
          <strong>{formatMoney(report?.current_amount)}</strong>
        </div>
        <div>
          <span>1-30</span>
          <strong>{formatMoney(report?.bucket_1_30_amount)}</strong>
        </div>
        <div>
          <span>31-60</span>
          <strong>{formatMoney(report?.bucket_31_60_amount)}</strong>
        </div>
        <div>
          <span>61-90</span>
          <strong>{formatMoney(report?.bucket_61_90_amount)}</strong>
        </div>
        <div>
          <span>Over 90</span>
          <strong>{formatMoney(report?.bucket_over_90_amount)}</strong>
        </div>
        <div>
          <span>Scheduled</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_scheduled_amount)}</strong>
        </div>
        <div>
          <span>Total open</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_open_amount)}</strong>
        </div>
      </div>
      {totalsByCurrency.length > 1 && <CurrencyTotals totals={totalsByCurrency} valueField="total_open_amount" />}
    </>
  );
}

function VendorBalanceTotals({ report }) {
  const totalsByCurrency = report?.totals_by_currency ?? [];
  return (
    <>
      <div className="trial-balance-totals ar-report-totals balanced">
        <div>
          <span>Vendors</span>
          <strong>{formatNumber(report?.vendor_count)}</strong>
        </div>
        <div>
          <span>Open invoices</span>
          <strong>{formatNumber(report?.open_invoice_count)}</strong>
        </div>
        <div>
          <span>Open AP</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_open_amount)}</strong>
        </div>
        <div>
          <span>Current</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_current_amount)}</strong>
        </div>
        <div>
          <span>Past due</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_past_due_amount)}</strong>
        </div>
        <div>
          <span>Scheduled</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_scheduled_payment_amount)}</strong>
        </div>
        <div>
          <span>Net payable</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_net_payable_balance)}</strong>
        </div>
      </div>
      {totalsByCurrency.length > 1 && <CurrencyTotals totals={totalsByCurrency} valueField="total_net_payable_balance" />}
    </>
  );
}

function ArAgingTotals({ report }) {
  const totalsByCurrency = report?.totals_by_currency ?? [];
  return (
    <>
      <div className="trial-balance-totals ar-report-totals balanced">
        <div>
          <span>Current</span>
          <strong>{formatMoney(report?.current_amount)}</strong>
        </div>
        <div>
          <span>1-30</span>
          <strong>{formatMoney(report?.bucket_1_30_amount)}</strong>
        </div>
        <div>
          <span>31-60</span>
          <strong>{formatMoney(report?.bucket_31_60_amount)}</strong>
        </div>
        <div>
          <span>61-90</span>
          <strong>{formatMoney(report?.bucket_61_90_amount)}</strong>
        </div>
        <div>
          <span>Over 90</span>
          <strong>{formatMoney(report?.bucket_over_90_amount)}</strong>
        </div>
        <div>
          <span>Total open</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_open_amount)}</strong>
        </div>
      </div>
      {totalsByCurrency.length > 1 && <CurrencyTotals totals={totalsByCurrency} valueField="total_open_amount" />}
    </>
  );
}

function CustomerBalanceTotals({ report }) {
  const totalsByCurrency = report?.totals_by_currency ?? [];
  return (
    <>
      <div className="trial-balance-totals ar-report-totals balanced">
        <div>
          <span>Customers</span>
          <strong>{formatNumber(report?.customer_count)}</strong>
        </div>
        <div>
          <span>Open invoices</span>
          <strong>{formatNumber(report?.open_invoice_count)}</strong>
        </div>
        <div>
          <span>Open AR</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_open_amount)}</strong>
        </div>
        <div>
          <span>Current</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_current_amount)}</strong>
        </div>
        <div>
          <span>Past due</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_past_due_amount)}</strong>
        </div>
        <div>
          <span>Net balance</span>
          <strong>{totalsByCurrency.length > 1 ? "Grouped" : formatMoney(report?.total_net_balance)}</strong>
        </div>
      </div>
      {totalsByCurrency.length > 1 && <CurrencyTotals totals={totalsByCurrency} valueField="total_net_balance" />}
    </>
  );
}

function CurrencyTotals({ totals, valueField }) {
  return (
    <div className="currency-total-list">
      {totals.map((total) => (
        <div key={total.currency}>
          <span>{total.currency}</span>
          <strong>{formatMoney(total[valueField])}</strong>
        </div>
      ))}
    </div>
  );
}

function FixedAssetRegisterTotals({ report }) {
  return (
    <div className="trial-balance-totals ar-report-totals balanced">
      <div>
        <span>Assets</span>
        <strong>{formatNumber(report?.asset_count)}</strong>
      </div>
      <div>
        <span>Active</span>
        <strong>{formatNumber(report?.active_asset_count)}</strong>
      </div>
      <div>
        <span>Disposed</span>
        <strong>{formatNumber(report?.disposed_asset_count)}</strong>
      </div>
      <div>
        <span>Cost</span>
        <strong>{formatMoney(report?.total_acquisition_cost)}</strong>
      </div>
      <div>
        <span>Accum dep</span>
        <strong>{formatMoney(report?.total_accumulated_depreciation)}</strong>
      </div>
      <div>
        <span>Net book</span>
        <strong>{formatMoney(report?.total_net_book_value)}</strong>
      </div>
    </div>
  );
}

function FixedAssetForecastTotals({ report }) {
  return (
    <div className="trial-balance-totals ar-report-totals balanced">
      <div>
        <span>Lines</span>
        <strong>{formatNumber(report?.forecast_line_count)}</strong>
      </div>
      <div>
        <span>Assets</span>
        <strong>{formatNumber(report?.asset_count)}</strong>
      </div>
      <div>
        <span>Remaining</span>
        <strong>{formatMoney(report?.total_remaining_depreciable_amount)}</strong>
      </div>
      <div>
        <span>Forecast dep</span>
        <strong>{formatMoney(report?.total_forecast_depreciation_amount)}</strong>
      </div>
    </div>
  );
}

function FixedAssetDisposalTotals({ report }) {
  return (
    <div className="trial-balance-totals ar-report-totals balanced">
      <div>
        <span>Disposals</span>
        <strong>{formatNumber(report?.disposal_count)}</strong>
      </div>
      <div>
        <span>Posted</span>
        <strong>{formatNumber(report?.posted_disposal_count)}</strong>
      </div>
      <div>
        <span>NBV before</span>
        <strong>{formatMoney(report?.total_net_book_value_before_disposal)}</strong>
      </div>
      <div>
        <span>Proceeds</span>
        <strong>{formatMoney(report?.total_disposal_proceeds)}</strong>
      </div>
      <div>
        <span>Costs</span>
        <strong>{formatMoney(report?.total_disposal_costs)}</strong>
      </div>
      <div>
        <span>Gain/Loss</span>
        <strong>{formatMoney(report?.total_gain_loss_amount)}</strong>
      </div>
    </div>
  );
}

function FixedAssetRegisterReportTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Asset</th>
            <th>Type</th>
            <th>Status</th>
            <th>Dates</th>
            <th>Book value</th>
            <th>Location</th>
            <th>Source</th>
            <th>Lifecycle</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.asset_id}>
              <td>
                <div className="stacked-cell">
                  <span>{row.asset_number}</span>
                  <small>{row.asset_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.asset_type || "Unknown"}</span>
                  <small>{row.asset_category || "Uncategorized"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <StatusBadge status={row.status || "Unknown"} />
                  <small>{row.capitalization_status || "No capitalization"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.acquisition_date || "No acquisition date"}</span>
                  <small>{row.placed_in_service_date ? `Service ${row.placed_in_service_date}` : "Not in service"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.net_book_value)}</span>
                  <small>Cost {formatMoney(row.acquisition_cost)} / Accum {formatMoney(row.accumulated_depreciation)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.location || "Unassigned"}</span>
                  <small>{row.department || "No department"} / {row.custodian || "No custodian"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.vendor_id || "No vendor"}</span>
                  <small>{row.po_id || row.ap_invoice_id || "No source document"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.last_transfer_date ? `Transfer ${row.last_transfer_date}` : "No transfer"}</span>
                  <small>{row.disposal_date ? `${row.disposal_method} ${row.disposal_date}` : row.lifecycle_note}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function FixedAssetForecastReportTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Asset</th>
            <th>Method</th>
            <th>Book value</th>
            <th>Remaining</th>
            <th>Period</th>
            <th>Forecast</th>
            <th>Projected</th>
            <th>Note</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.asset_id}-${row.forecast_period_id}-${row.forecast_date}`}>
              <td>
                <div className="stacked-cell">
                  <span>{row.asset_number}</span>
                  <small>{row.asset_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.depreciation_method}</span>
                  <small>{row.useful_life_months} months</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.net_book_value)}</span>
                  <small>Basis {formatMoney(row.depreciable_basis)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.remaining_depreciable_amount)}</span>
                  <small>{formatNumber(row.remaining_life_months)} months</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.forecast_period_id}</span>
                  <small>{row.forecast_period_name}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.forecast_date}</span>
                  <small>{formatMoney(row.forecast_depreciation_amount)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.projected_net_book_value)}</span>
                  <small>Accum {formatMoney(row.projected_accumulated_depreciation)}</small>
                </div>
              </td>
              <td>{row.forecast_note}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function FixedAssetDisposalReportTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Disposal</th>
            <th>Asset</th>
            <th>Dates</th>
            <th>Method</th>
            <th>Status</th>
            <th>Book value</th>
            <th>Proceeds</th>
            <th>Gain/Loss</th>
            <th>Reference</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.fixed_asset_disposal_id}>
              <td>
                <div className="stacked-cell">
                  <span>{row.disposal_number}</span>
                  <small>{row.fixed_asset_disposal_id}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.asset_number}</span>
                  <small>{row.asset_name || row.asset_category}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.disposal_date || "No disposal date"}</span>
                  <small>{row.posting_date ? `Post ${row.posting_date}` : "Not posted"}</small>
                </div>
              </td>
              <td>{row.disposal_method || "Unknown"}</td>
              <td>
                <div className="stacked-cell">
                  <StatusBadge status={row.status || "Unknown"} />
                  <small>{row.approval_status || "No approval"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.net_book_value_before_disposal)}</span>
                  <small>Cost {formatMoney(row.acquisition_cost)} / Accum {formatMoney(row.accumulated_depreciation)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.disposal_proceeds)}</span>
                  <small>Costs {formatMoney(row.disposal_costs)}</small>
                </div>
              </td>
              <td>{formatMoney(row.gain_loss_amount)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.buyer_or_recipient || "No recipient"}</span>
                  <small>{row.reference_number || row.journal_id || "No reference"}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function IncomeStatementTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Account</th>
            <th>Section</th>
            <th>Period debits</th>
            <th>Period credits</th>
            <th>Period amount</th>
            <th>YTD debits</th>
            <th>YTD credits</th>
            <th>YTD amount</th>
            <th>Activity</th>
            <th>Posting dates</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.account_code}>
              <td>
                <div className="stacked-cell">
                  <span>{row.account_code}</span>
                  <small>{row.account_name || "Unmapped account"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.statement_section}</span>
                  <small>{row.account_type || "Unknown"}</small>
                </div>
              </td>
              <td>{formatMoney(row.period_debit)}</td>
              <td>{formatMoney(row.period_credit)}</td>
              <td>{formatMoney(row.period_amount)}</td>
              <td>{formatMoney(row.ytd_debit)}</td>
              <td>{formatMoney(row.ytd_credit)}</td>
              <td>{formatMoney(row.ytd_amount)}</td>
              <td>{formatNumber(row.activity_count)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.first_posting_date || "None"}</span>
                  <small>{row.last_posting_date || "None"}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function BalanceSheetTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Account</th>
            <th>Section</th>
            <th>Debit balance</th>
            <th>Credit balance</th>
            <th>Balance amount</th>
            <th>Normal balance</th>
            <th>Activity</th>
            <th>Posting dates</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.account_code}>
              <td>
                <div className="stacked-cell">
                  <span>{row.account_code}</span>
                  <small>{row.account_name || "Unmapped account"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.statement_section}</span>
                  <small>{row.account_type || "Unknown"}</small>
                </div>
              </td>
              <td>{formatMoney(row.debit_balance)}</td>
              <td>{formatMoney(row.credit_balance)}</td>
              <td>{formatMoney(row.balance_amount)}</td>
              <td>{row.normal_balance || "Unknown"}</td>
              <td>{formatNumber(row.activity_count)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.first_posting_date || "None"}</span>
                  <small>{row.last_posting_date || "None"}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CashFlowStatementTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Section</th>
            <th>Activity</th>
            <th>Counterpart</th>
            <th>Cash account</th>
            <th>Journal</th>
            <th>Posting</th>
            <th>Cash inflow</th>
            <th>Cash outflow</th>
            <th>Net cash flow</th>
            <th>Classification</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={`${row.journal_id}-${row.cash_account_code}-${index}`}>
              <td>
                <div className="stacked-cell">
                  <span>{row.section}</span>
                  <small>{row.activity_type || "Cash activity"}</small>
                </div>
              </td>
              <td>{row.description || "No description"}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.account_code || "Unmapped"}</span>
                  <small>{row.account_name || row.account_type || "Unknown"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.cash_account_code}</span>
                  <small>{row.cash_account_name || "Cash account"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.journal_number}</span>
                  <small>{row.journal_id}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.posting_date || "No date"}</span>
                  <small>{row.period_id || "No period"}</small>
                </div>
              </td>
              <td>{formatMoney(row.cash_inflow)}</td>
              <td>{formatMoney(row.cash_outflow)}</td>
              <td>{formatMoney(row.net_cash_flow)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.classification_basis || "default"}</span>
                  <small>{row.classification_note || "Mapped by account defaults"}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function TrialBalanceTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Account</th>
            <th>Name</th>
            <th>Type</th>
            <th>Normal balance</th>
            <th>Debit total</th>
            <th>Credit total</th>
            <th>Net debit</th>
            <th>Net credit</th>
            <th>Activity</th>
            <th>First post</th>
            <th>Last post</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.account_code}>
              <td>{row.account_code}</td>
              <td>{row.account_name || "Unmapped account"}</td>
              <td>{row.account_type || "Unknown"}</td>
              <td>{row.normal_balance || "Unknown"}</td>
              <td>{formatMoney(row.debit_total)}</td>
              <td>{formatMoney(row.credit_total)}</td>
              <td>{formatMoney(row.net_debit)}</td>
              <td>{formatMoney(row.net_credit)}</td>
              <td>{formatNumber(row.activity_count)}</td>
              <td>{row.first_posting_date || "None"}</td>
              <td>{row.last_posting_date || "None"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function GlDetailTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Journal</th>
            <th>Posting</th>
            <th>Period</th>
            <th>Account</th>
            <th>Dimensions</th>
            <th>Debit</th>
            <th>Credit</th>
            <th>Net</th>
            <th>Source</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.journal_id}-${row.line_number}-${row.account_code}`}>
              <td>
                <div className="stacked-cell">
                  <span>{row.journal_number}</span>
                  <small>{row.description || "No description"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.posting_date || "No posting date"}</span>
                  <small>Journal {row.journal_date || "undated"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.period_id || "No period"}</span>
                  <small>
                    FY {row.fiscal_year || "unknown"} P{row.period_number || "?"}
                  </small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.account_code}</span>
                  <small>{row.account_name || row.account_type || "Unmapped account"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.department || "No department"}</span>
                  <small>{row.project || "No project"}</small>
                </div>
              </td>
              <td>{formatMoney(row.debit)}</td>
              <td>{formatMoney(row.credit)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.net_debit)}</span>
                  <small>{formatMoney(row.net_credit)}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.source || "Manual"}</span>
                  <small>{row.memo || "No memo"}</small>
                </div>
              </td>
              <td>
                <StatusBadge status={row.journal_status || "Unknown"} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function JournalRegisterTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Journal</th>
            <th>Dates</th>
            <th>Period</th>
            <th>Source</th>
            <th>Status</th>
            <th>Totals</th>
            <th>Lines</th>
            <th>Created</th>
            <th>Approval</th>
            <th>Posting</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.journal_id}>
              <td>
                <div className="stacked-cell">
                  <span>{row.journal_number}</span>
                  <small>{row.description || "No description"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.journal_date || "No journal date"}</span>
                  <small>{row.posting_date ? `Post ${row.posting_date}` : "No posting date"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.period_id || "No period"}</span>
                  <small>
                    FY {row.fiscal_year || "unknown"} P{row.period_number || "?"}
                  </small>
                </div>
              </td>
              <td>{row.source || "Manual"}</td>
              <td>
                <StatusBadge status={row.status || "Unknown"} />
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{formatMoney(row.total_debit)}</span>
                  <small>{formatMoney(row.total_credit)}</small>
                </div>
              </td>
              <td>{formatNumber(row.line_count)}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.created_by || "Unknown"}</span>
                  <small>{row.created_at || "No timestamp"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.approved_by || row.rejected_by || row.submitted_by || "Pending"}</span>
                  <small>{row.approved_at || row.rejected_at || row.submitted_at || "No approval event"}</small>
                </div>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.posted_by || row.voided_by || "Not posted"}</span>
                  <small>{row.posted_at || row.voided_at || "No posting event"}</small>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function InventoryValuationTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Item</th>
            <th>Name</th>
            <th>Type</th>
            <th>Category</th>
            <th>Warehouse</th>
            <th>Qty on hand</th>
            <th>Unit cost</th>
            <th>Inventory value</th>
            <th>Last transaction</th>
            <th>Cost status</th>
            <th>Note</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.item_id}-${row.warehouse_id}`}>
              <td>{row.item_number}</td>
              <td>{row.item_name}</td>
              <td>{row.item_type || "Unknown"}</td>
              <td>{row.category || "Uncategorized"}</td>
              <td>{row.warehouse_code}</td>
              <td>{formatNumber(row.quantity_on_hand)}</td>
              <td>{formatMoney(row.unit_cost)}</td>
              <td>{formatMoney(row.inventory_value)}</td>
              <td>{row.last_transaction_number || "None"}</td>
              <td>
                <span className={`status-badge ${row.has_missing_cost ? "blocked" : "posted"}`}>
                  {row.has_missing_cost ? "Missing" : "Costed"}
                </span>
              </td>
              <td>{row.valuation_note || "Standard Cost valuation."}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ApAgingTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Vendor</th>
            <th>Invoice</th>
            <th>Invoice date</th>
            <th>Due date</th>
            <th>Terms</th>
            <th>Currency</th>
            <th>Total</th>
            <th>Paid</th>
            <th>Scheduled</th>
            <th>Open</th>
            <th>Payment</th>
            <th>Days</th>
            <th>Bucket</th>
            <th>Last run</th>
            <th>Vendor hold</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.ap_invoice_id}>
              <td>
                <span>{row.vendor_number}</span>
                <small>{row.vendor_name || row.vendor_status}</small>
              </td>
              <td>
                <div className="stacked-cell">
                  <span>{row.invoice_number}</span>
                  <small>{row.vendor_invoice_number || "No supplier number"}</small>
                </div>
              </td>
              <td>{row.invoice_date || "None"}</td>
              <td>{row.due_date || "None"}</td>
              <td>{row.payment_terms || "None"}</td>
              <td>{row.currency}</td>
              <td>{formatMoney(row.total_amount)}</td>
              <td>{formatMoney(row.paid_amount)}</td>
              <td>{formatMoney(row.scheduled_amount)}</td>
              <td>{formatMoney(row.open_amount)}</td>
              <td>
                <StatusBadge status={row.payment_status || "Unknown"} />
              </td>
              <td>{formatNumber(row.days_past_due)}</td>
              <td>{row.aging_bucket}</td>
              <td>
                <div className="stacked-cell">
                  <span>{row.last_payment_run_date || "None"}</span>
                  <small>{row.last_payment_reference || "No reference"}</small>
                </div>
              </td>
              <td>
                <span className={`status-badge ${row.on_hold_or_blocked_vendor ? "blocked" : "active"}`}>
                  {row.on_hold_or_blocked_vendor ? "Hold" : "Clear"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function VendorBalanceTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Vendor</th>
            <th>Status</th>
            <th>Currency</th>
            <th>Terms</th>
            <th>Open invoices</th>
            <th>Total invoices</th>
            <th>Open AP</th>
            <th>Current</th>
            <th>Past due</th>
            <th>Scheduled</th>
            <th>Paid</th>
            <th>Net payable</th>
            <th>Oldest due</th>
            <th>Max days</th>
            <th>Eligibility</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.vendor_id}-${row.currency}`}>
              <td>
                <span>{row.vendor_number}</span>
                <small>{row.vendor_name}</small>
              </td>
              <td>
                <StatusBadge status={row.vendor_status || "Unknown"} />
              </td>
              <td>{row.currency || row.default_currency}</td>
              <td>{row.payment_terms || "None"}</td>
              <td>{formatNumber(row.open_invoice_count)}</td>
              <td>{formatMoney(row.total_invoice_amount)}</td>
              <td>{formatMoney(row.total_open_amount)}</td>
              <td>{formatMoney(row.current_amount)}</td>
              <td>{formatMoney(row.past_due_amount)}</td>
              <td>{formatMoney(row.scheduled_payment_amount)}</td>
              <td>{formatMoney(row.paid_amount)}</td>
              <td>{formatMoney(row.net_payable_balance)}</td>
              <td>{row.oldest_due_date || "None"}</td>
              <td>{formatNumber(row.max_days_past_due)}</td>
              <td>
                <span className={`status-badge ${row.blocked_or_on_hold ? "blocked" : row.payment_eligible ? "active" : "inactive"}`}>
                  {row.blocked_or_on_hold ? "Hold" : row.payment_eligible ? "Eligible" : "Blocked"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ArAgingTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Customer</th>
            <th>Invoice</th>
            <th>Invoice date</th>
            <th>Due date</th>
            <th>Terms</th>
            <th>Currency</th>
            <th>Total</th>
            <th>Open</th>
            <th>Payment</th>
            <th>Days</th>
            <th>Bucket</th>
            <th>Last receipt</th>
            <th>Credit</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.invoice_id}>
              <td>
                <span>{row.customer_number}</span>
                <small>{row.customer_name || row.customer_status}</small>
              </td>
              <td>{row.invoice_number}</td>
              <td>{row.invoice_date || "None"}</td>
              <td>{row.due_date || "None"}</td>
              <td>{row.payment_terms || "None"}</td>
              <td>{row.currency}</td>
              <td>{formatMoney(row.total_amount)}</td>
              <td>{formatMoney(row.open_amount)}</td>
              <td>
                <StatusBadge status={row.payment_status || "Unknown"} />
              </td>
              <td>{formatNumber(row.days_past_due)}</td>
              <td>{row.aging_bucket}</td>
              <td>{row.last_receipt_date || "None"}</td>
              <td>
                <span className={`status-badge ${row.credit_hold ? "credit" : row.invoice_eligible ? "active" : "blocked"}`}>
                  {row.credit_hold ? "Hold" : row.invoice_eligible ? "Eligible" : "Blocked"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CustomerBalanceTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Customer</th>
            <th>Status</th>
            <th>Currency</th>
            <th>Credit limit</th>
            <th>Open invoices</th>
            <th>Total invoices</th>
            <th>Open AR</th>
            <th>Current</th>
            <th>Past due</th>
            <th>Unapplied cash</th>
            <th>Net balance</th>
            <th>Oldest due</th>
            <th>Max days</th>
            <th>Credit</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.customer_id}-${row.currency}`}>
              <td>
                <span>{row.customer_number}</span>
                <small>{row.customer_name}</small>
              </td>
              <td>
                <StatusBadge status={row.customer_status || "Unknown"} />
              </td>
              <td>{row.currency || row.default_currency}</td>
              <td>{formatMoney(row.credit_limit)}</td>
              <td>{formatNumber(row.open_invoice_count)}</td>
              <td>{formatMoney(row.total_invoice_amount)}</td>
              <td>{formatMoney(row.total_open_amount)}</td>
              <td>{formatMoney(row.current_amount)}</td>
              <td>{formatMoney(row.past_due_amount)}</td>
              <td>{formatMoney(row.unapplied_cash_amount)}</td>
              <td>{formatMoney(row.net_balance)}</td>
              <td>{row.oldest_due_date || "None"}</td>
              <td>{formatNumber(row.max_days_past_due)}</td>
              <td>
                <span className={`status-badge ${row.credit_hold ? "credit" : row.invoice_eligible ? "active" : "blocked"}`}>
                  {row.credit_hold ? "Hold" : row.invoice_eligible ? "Eligible" : "Blocked"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CashReceiptModal({
  busy,
  customers,
  eligibleInvoices,
  errors,
  fiscalPeriods,
  form,
  modal,
  onAddApplication,
  onApplicationChange,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  onRemoveApplication,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewReceipt = preview?.preview?.cash_receipt;
  const invoiceUpdates = preview?.preview?.invoice_balance_updates ?? [];
  const accountingImpact = preview?.preview?.accounting_impact;
  const totals = cashReceiptTotals(form);
  const activeCustomers = customers.filter((customer) => customer.status === "Active");
  const activeCustomerIds = new Set(activeCustomers.map((customer) => customer.customer_id));
  const selectedLineIds = new Set(form.applications.map((line) => line.ar_invoice_id));
  const selectableInvoices = eligibleInvoices.filter((invoice) => {
    if (selectedLineIds.has(invoice.ar_invoice_id)) return false;
    if (!form.customer_id) return true;
    return invoice.customer_id === form.customer_id;
  });
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");
  const isAction = modal.mode === "action";
  const needsPosting = isAction && modal.action === "post";
  const needsVoidReason = isAction && modal.action === "void";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Cash Receipts</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {isAction ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.cashReceipt.receipt_number} from {modal.cashReceipt.status} to {modal.targetStatus}
            </strong>
            <p>
              Cash Receipt actions are previewed before commit. Posting reduces eligible AR invoice open balances; void reverses posted applications when balances are unchanged.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {needsPosting && (
              <div className="form-grid">
                <label className="form-field">
                  <span>Posting date</span>
                  <input
                    onChange={(event) => onFormChange("posting_date", event.target.value)}
                    type="date"
                    value={form.posting_date}
                  />
                </label>
                <label className="form-field">
                  <span>Fiscal period</span>
                  <select
                    onChange={(event) => onFormChange("period_id", event.target.value)}
                    value={form.period_id}
                  >
                    <option value="">Select open period</option>
                    {form.period_id && !openPeriods.some((period) => period.period_id === form.period_id) && (
                      <option value={form.period_id}>{form.period_id}</option>
                    )}
                    {openPeriods.map((period) => (
                      <option key={period.period_id} value={period.period_id}>
                        {period.fiscal_year} P{period.period_number} - {period.period_name}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            )}
            {needsVoidReason && (
              <label className="form-field">
                <span>Void reason</span>
                <input
                  onChange={(event) => onFormChange("void_reason", event.target.value)}
                  value={form.void_reason}
                />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Receipt number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("receipt_number", event.target.value)}
                  value={form.receipt_number}
                />
              </label>
              <label className="form-field">
                <span>Customer</span>
                <select
                  onChange={(event) => onFormChange("customer_id", event.target.value)}
                  value={form.customer_id}
                >
                  <option value="">Select customer</option>
                  {form.customer_id && !activeCustomerIds.has(form.customer_id) && (
                    <option value={form.customer_id}>{form.customer_id}</option>
                  )}
                  {activeCustomers.map((customer) => (
                    <option key={customer.customer_id} value={customer.customer_id}>
                      {customer.customer_number} - {customer.customer_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Receipt date</span>
                <input
                  onChange={(event) => onFormChange("receipt_date", event.target.value)}
                  type="date"
                  value={form.receipt_date}
                />
              </label>
              <label className="form-field">
                <span>Payment method</span>
                <select
                  onChange={(event) => onFormChange("payment_method", event.target.value)}
                  value={form.payment_method}
                >
                  {!cashReceiptPaymentMethods.includes(form.payment_method) && <option value={form.payment_method}>{form.payment_method}</option>}
                  {cashReceiptPaymentMethods.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Payment reference</span>
                <input
                  onChange={(event) => onFormChange("payment_reference", event.target.value)}
                  value={form.payment_reference}
                />
              </label>
              <label className="form-field">
                <span>Currency</span>
                <select
                  onChange={(event) => onFormChange("currency", event.target.value)}
                  value={form.currency}
                >
                  {!customerCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {customerCurrencies.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Receipt amount</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("receipt_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.receipt_amount}
                />
              </label>
              <label className="form-field">
                <span>Actor</span>
                <input
                  onChange={(event) => onFormChange("actor", event.target.value)}
                  type="email"
                  value={form.actor}
                />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input
                  onChange={(event) => onFormChange("notes", event.target.value)}
                  value={form.notes}
                />
              </label>
            </div>

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Invoice Applications</span>
                  <strong>Apply cash to eligible Posted invoices; discounts and writeoffs reduce invoice balance but not applied cash</strong>
                </div>
                <div className="table-actions">
                  <select
                    aria-label="Eligible AR invoice"
                    disabled={busy || !form.customer_id}
                    onChange={(event) => onFormChange("selected_invoice_id", event.target.value)}
                    value={form.selected_invoice_id}
                  >
                    <option value="">Select eligible invoice</option>
                    {selectableInvoices.map((invoice) => (
                      <option key={invoice.ar_invoice_id} value={invoice.ar_invoice_id}>
                        {invoice.invoice_number} - {invoice.customer_number || invoice.customer_id} - {formatMoney(invoice.open_amount)}
                      </option>
                    ))}
                  </select>
                  <button
                    className="control-button compact"
                    disabled={busy || !form.selected_invoice_id}
                    onClick={onAddApplication}
                    type="button"
                  >
                    <Plus size={16} />
                    <span>Add Invoice</span>
                  </button>
                </div>
              </div>
              <div className="cash-receipt-line-grid header" aria-hidden="true">
                <span>Invoice</span>
                <span>Open before</span>
                <span>Apply</span>
                <span>Discount</span>
                <span>Writeoff</span>
                <span>Open after</span>
                <span>Status</span>
                <span>Memo</span>
                <span />
              </div>
              {form.applications.length ? (
                form.applications.map((line, index) => {
                  const openAfter = cashReceiptOpenAfter(line);
                  const reduction = cashReceiptApplicationReduction(line);
                  const nextStatus = reduction > 0 ? (Number(openAfter) <= 0 ? "Paid" : "Partially Paid") : line.invoice_payment_status_before;
                  return (
                    <div className="cash-receipt-line-grid" key={`cash-receipt-line-${line.ar_invoice_id || index}`}>
                      <output aria-label={`Cash receipt line ${index + 1} invoice`}>
                        {line.invoice_number || line.ar_invoice_id}
                      </output>
                      <output aria-label={`Cash receipt line ${index + 1} open before`}>
                        {formatMoney(line.invoice_open_amount_before)}
                      </output>
                      <input
                        aria-label={`Cash receipt line ${index + 1} application amount`}
                        min="0"
                        onChange={(event) => onApplicationChange(index, "application_amount", event.target.value)}
                        step="0.01"
                        type="number"
                        value={line.application_amount}
                      />
                      <input
                        aria-label={`Cash receipt line ${index + 1} discount taken`}
                        min="0"
                        onChange={(event) => onApplicationChange(index, "discount_taken", event.target.value)}
                        step="0.01"
                        type="number"
                        value={line.discount_taken}
                      />
                      <input
                        aria-label={`Cash receipt line ${index + 1} writeoff amount`}
                        min="0"
                        onChange={(event) => onApplicationChange(index, "writeoff_amount", event.target.value)}
                        step="0.01"
                        type="number"
                        value={line.writeoff_amount}
                      />
                      <output aria-label={`Cash receipt line ${index + 1} open after`}>
                        {formatMoney(openAfter)}
                      </output>
                      <output aria-label={`Cash receipt line ${index + 1} payment status`}>{nextStatus}</output>
                      <input
                        aria-label={`Cash receipt line ${index + 1} memo`}
                        onChange={(event) => onApplicationChange(index, "memo", event.target.value)}
                        value={line.memo}
                      />
                      <button
                        className="icon-button"
                        disabled={busy}
                        onClick={() => onRemoveApplication(index)}
                        title="Remove application"
                        type="button"
                      >
                        <X size={15} />
                      </button>
                    </div>
                  );
                })
              ) : (
                <div className="empty-state">Leave the grid empty to hold the full receipt as unapplied cash.</div>
              )}
            </div>

            <div className={totals.unappliedAmount < 0 ? "journal-totals out-of-balance" : "journal-totals balanced"}>
              <div>
                <span>Receipt</span>
                <strong>{formatMoney(totals.receiptAmount)}</strong>
              </div>
              <div>
                <span>Applied cash</span>
                <strong>{formatMoney(totals.appliedAmount)}</strong>
              </div>
              <div>
                <span>Invoice reduction</span>
                <strong>{formatMoney(totals.invoiceReduction)}</strong>
              </div>
              <div>
                <span>Unapplied</span>
                <strong>{formatMoney(totals.unappliedAmount)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewReceipt && (
          <div className="preview-summary">
            <div>
              <span>Receipt</span>
              <strong>{previewReceipt.receipt_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Receipt amount</span>
              <strong>{formatMoney(previewReceipt.receipt_amount)}</strong>
            </div>
            <div>
              <span>Applied</span>
              <strong>{formatMoney(previewReceipt.applied_amount)}</strong>
            </div>
            <div>
              <span>Unapplied</span>
              <strong>{formatMoney(previewReceipt.unapplied_amount)}</strong>
            </div>
            <div>
              <span>Applications</span>
              <strong>{formatNumber(preview.preview.applications?.length ?? 0)}</strong>
            </div>
          </div>
        )}

        {accountingImpact && (
          <div className="preview-summary">
            <div>
              <span>Cash debit</span>
              <strong>{formatMoney(accountingImpact.cash_debit)}</strong>
            </div>
            <div>
              <span>AR reduction</span>
              <strong>{formatMoney(accountingImpact.accounts_receivable_reduction)}</strong>
            </div>
            <div>
              <span>Unapplied</span>
              <strong>{formatMoney(accountingImpact.unapplied_cash)}</strong>
            </div>
            <div>
              <span>GL journal</span>
              <strong>{accountingImpact.journal_creation === "not_implemented" ? "Future" : "Ready"}</strong>
            </div>
          </div>
        )}

        {invoiceUpdates.length > 0 && (
          <div className="preview-summary">
            <div>
              <span>Invoice updates</span>
              <strong>{formatNumber(invoiceUpdates.length)}</strong>
            </div>
            <div>
              <span>First invoice</span>
              <strong>{invoiceUpdates[0]?.invoice_number ?? "Pending"}</strong>
            </div>
            <div>
              <span>Open before</span>
              <strong>{formatMoney(invoiceUpdates[0]?.open_amount_before)}</strong>
            </div>
            <div>
              <span>Open after</span>
              <strong>{formatMoney(invoiceUpdates[0]?.open_amount_after)}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function ArInvoiceModal({
  accounts,
  busy,
  customers,
  errors,
  fiscalPeriods,
  form,
  modal,
  onAddLine,
  onClose,
  onCommit,
  onFormChange,
  onLineChange,
  onPreview,
  onRemoveLine,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewInvoice = preview?.preview?.invoice;
  const accountingImpact = preview?.preview?.accounting_impact;
  const totals = arInvoiceTotals(form, previewInvoice?.status);
  const activeCustomers = customers.filter((customer) => customer.status === "Active");
  const activeCustomerIds = new Set(activeCustomers.map((customer) => customer.customer_id));
  const selectedCustomer = customers.find((customer) => customer.customer_id === form.customer_id);
  const accountOptions = accounts.filter((account) => account.status === "Active" && account.is_posting_account);
  const accountCodes = new Set(accountOptions.map((account) => account.account_code));
  const openPeriods = fiscalPeriods.filter((period) => period.status === "Open");
  const isAction = modal.mode === "action";
  const needsReason = isAction && ["reject", "void"].includes(modal.action);
  const needsPosting = isAction && modal.action === "post";
  const creditHoldWarning = selectedCustomer?.status === "Credit Hold" || selectedCustomer?.credit_hold;
  const debitCount = accountingImpact?.debits?.length ?? 0;
  const creditCount = accountingImpact?.credits?.length ?? 0;
  const creditTotal = (accountingImpact?.credits ?? []).reduce((total, item) => total + Number(item.amount || 0), 0);

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal journal-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>AR Invoices</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {isAction ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.invoice.invoice_number} from {modal.invoice.status} to {modal.targetStatus}
            </strong>
            <p>
              AR invoice actions are previewed before commit. Posted invoices expose open amount for future Cash Receipts and AR Aging.
            </p>
            {creditHoldWarning && (
              <div className="validation-list" role="alert">
                <div>
                  <strong>Credit hold</strong>
                  <span>Selected customer is on Credit Hold. Posting requires an override and reason.</span>
                </div>
              </div>
            )}
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
            {needsPosting && (
              <div className="form-grid">
                <label className="form-field">
                  <span>Posting date</span>
                  <input
                    onChange={(event) => onFormChange("posting_date", event.target.value)}
                    type="date"
                    value={form.posting_date}
                  />
                </label>
                <label className="form-field">
                  <span>Fiscal period</span>
                  <select
                    onChange={(event) => onFormChange("period_id", event.target.value)}
                    value={form.period_id}
                  >
                    <option value="">Select open period</option>
                    {form.period_id && !openPeriods.some((period) => period.period_id === form.period_id) && (
                      <option value={form.period_id}>{form.period_id}</option>
                    )}
                    {openPeriods.map((period) => (
                      <option key={period.period_id} value={period.period_id}>
                        {period.fiscal_year} P{period.period_number} - {period.period_name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="form-field checkbox-field">
                  <span>Credit hold override</span>
                  <input
                    checked={form.credit_hold_override}
                    onChange={(event) => onFormChange("credit_hold_override", event.target.checked)}
                    type="checkbox"
                  />
                </label>
                <label className="form-field span-2">
                  <span>Override reason</span>
                  <input
                    onChange={(event) => onFormChange("credit_hold_override_reason", event.target.value)}
                    value={form.credit_hold_override_reason}
                  />
                </label>
              </div>
            )}
            {needsReason && (
              <label className="form-field">
                <span>Reason</span>
                <input
                  onChange={(event) => onFormChange("reason", event.target.value)}
                  value={form.reason}
                />
              </label>
            )}
          </div>
        ) : (
          <>
            <div className="form-grid">
              <label className="form-field">
                <span>Invoice number</span>
                <input
                  disabled={modal.mode === "edit"}
                  onChange={(event) => onFormChange("invoice_number", event.target.value)}
                  value={form.invoice_number}
                />
              </label>
              <label className="form-field">
                <span>Customer</span>
                <select
                  onChange={(event) => onFormChange("customer_id", event.target.value)}
                  value={form.customer_id}
                >
                  <option value="">Select customer</option>
                  {form.customer_id && !activeCustomerIds.has(form.customer_id) && (
                    <option value={form.customer_id}>{form.customer_id}</option>
                  )}
                  {activeCustomers.map((customer) => (
                    <option key={customer.customer_id} value={customer.customer_id}>
                      {customer.customer_number} - {customer.customer_name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Invoice date</span>
                <input
                  onChange={(event) => onFormChange("invoice_date", event.target.value)}
                  type="date"
                  value={form.invoice_date}
                />
              </label>
              <label className="form-field">
                <span>Due date</span>
                <input
                  onChange={(event) => onFormChange("due_date", event.target.value)}
                  type="date"
                  value={form.due_date}
                />
              </label>
              <label className="form-field">
                <span>Payment terms</span>
                <select
                  onChange={(event) => onFormChange("payment_terms", event.target.value)}
                  value={form.payment_terms}
                >
                  {!customerPaymentTerms.includes(form.payment_terms) && <option value={form.payment_terms}>{form.payment_terms}</option>}
                  {customerPaymentTerms.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Currency</span>
                <select
                  onChange={(event) => onFormChange("currency", event.target.value)}
                  value={form.currency}
                >
                  {!customerCurrencies.includes(form.currency) && <option value={form.currency}>{form.currency}</option>}
                  {customerCurrencies.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
              <label className="form-field">
                <span>Tax</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("tax_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.tax_amount}
                />
              </label>
              <label className="form-field">
                <span>Shipping</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("shipping_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.shipping_amount}
                />
              </label>
              <label className="form-field">
                <span>Discount</span>
                <input
                  min="0"
                  onChange={(event) => onFormChange("discount_amount", event.target.value)}
                  step="0.01"
                  type="number"
                  value={form.discount_amount}
                />
              </label>
              <label className="form-field">
                <span>Actor</span>
                <input
                  onChange={(event) => onFormChange("actor", event.target.value)}
                  type="email"
                  value={form.actor}
                />
              </label>
              <label className="form-field span-2">
                <span>Notes</span>
                <input
                  onChange={(event) => onFormChange("notes", event.target.value)}
                  value={form.notes}
                />
              </label>
            </div>

            {creditHoldWarning && (
              <div className="validation-list" role="alert">
                <div>
                  <strong>Credit hold</strong>
                  <span>Credit Hold customers cannot be posted without a documented override.</span>
                </div>
              </div>
            )}

            <div className="journal-lines">
              <div className="journal-lines-heading">
                <div>
                  <span>Invoice Lines</span>
                  <strong>Line amount is calculated from quantity and unit price; revenue account is optional but validated when supplied</strong>
                </div>
                <button className="control-button compact" disabled={busy} onClick={onAddLine} type="button">
                  <Plus size={16} />
                  <span>Add Line</span>
                </button>
              </div>
              <div className="ap-invoice-line-grid header" aria-hidden="true">
                <span>Description</span>
                <span>Category</span>
                <span>Qty</span>
                <span>Unit price</span>
                <span>Amount</span>
                <span>Revenue</span>
                <span>Department</span>
                <span>Project</span>
                <span>Memo</span>
                <span />
              </div>
              {form.lines.map((line, index) => (
                <div className="ap-invoice-line-grid" key={`ar-invoice-line-${index + 1}`}>
                  <input
                    aria-label={`AR invoice line ${index + 1} description`}
                    onChange={(event) => onLineChange(index, "item_description", event.target.value)}
                    value={line.item_description}
                  />
                  <select
                    aria-label={`AR invoice line ${index + 1} category`}
                    onChange={(event) => onLineChange(index, "category", event.target.value)}
                    value={line.category}
                  >
                    {!requisitionCategories.includes(line.category) && <option value={line.category}>{line.category}</option>}
                    {requisitionCategories.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`AR invoice line ${index + 1} quantity`}
                    min="0"
                    onChange={(event) => onLineChange(index, "quantity", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.quantity}
                  />
                  <input
                    aria-label={`AR invoice line ${index + 1} unit price`}
                    min="0"
                    onChange={(event) => onLineChange(index, "unit_price", event.target.value)}
                    step="0.01"
                    type="number"
                    value={line.unit_price}
                  />
                  <output aria-label={`AR invoice line ${index + 1} amount`}>{formatMoney(arInvoiceLineAmount(line))}</output>
                  <select
                    aria-label={`AR invoice line ${index + 1} revenue account`}
                    onChange={(event) => onLineChange(index, "revenue_account_code", event.target.value)}
                    value={line.revenue_account_code}
                  >
                    <option value="">Optional</option>
                    {line.revenue_account_code && !accountCodes.has(line.revenue_account_code) && (
                      <option value={line.revenue_account_code}>{line.revenue_account_code}</option>
                    )}
                    {accountOptions.map((account) => (
                      <option key={account.account_id} value={account.account_code}>
                        {account.account_code} - {account.account_name}
                      </option>
                    ))}
                  </select>
                  <input
                    aria-label={`AR invoice line ${index + 1} department`}
                    onChange={(event) => onLineChange(index, "department", event.target.value)}
                    value={line.department}
                  />
                  <input
                    aria-label={`AR invoice line ${index + 1} project`}
                    onChange={(event) => onLineChange(index, "project", event.target.value)}
                    value={line.project}
                  />
                  <input
                    aria-label={`AR invoice line ${index + 1} memo`}
                    onChange={(event) => onLineChange(index, "memo", event.target.value)}
                    value={line.memo}
                  />
                  <button
                    className="icon-button"
                    disabled={busy || form.lines.length <= 1}
                    onClick={() => onRemoveLine(index)}
                    title="Remove line"
                    type="button"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            <div className="journal-totals balanced">
              <div>
                <span>Subtotal</span>
                <strong>{formatMoney(totals.subtotal)}</strong>
              </div>
              <div>
                <span>Tax + shipping</span>
                <strong>{formatMoney(totals.tax + totals.shipping)}</strong>
              </div>
              <div>
                <span>Discount</span>
                <strong>{formatMoney(totals.discount)}</strong>
              </div>
              <div>
                <span>Total</span>
                <strong>{formatMoney(totals.total)}</strong>
              </div>
              <div>
                <span>Open after post</span>
                <strong>{formatMoney(totals.total)}</strong>
              </div>
            </div>
          </>
        )}

        <ValidationErrors errors={errors} />

        {previewInvoice && (
          <div className="preview-summary">
            <div>
              <span>Invoice</span>
              <strong>{previewInvoice.invoice_number}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Total</span>
              <strong>{formatMoney(previewInvoice.total_amount)}</strong>
            </div>
            <div>
              <span>Open amount</span>
              <strong>{formatMoney(previewInvoice.open_amount)}</strong>
            </div>
            <div>
              <span>Approval</span>
              <strong>{previewInvoice.approval_status}</strong>
            </div>
            <div>
              <span>Payment</span>
              <strong>{previewInvoice.payment_status}</strong>
            </div>
          </div>
        )}

        {accountingImpact && (
          <div className="preview-summary">
            <div>
              <span>Accounting</span>
              <strong>{accountingImpact.journal_creation === "not_implemented" ? "Preview only" : "Ready"}</strong>
            </div>
            <div>
              <span>Debit lines</span>
              <strong>{formatNumber(debitCount)}</strong>
            </div>
            <div>
              <span>Credit lines</span>
              <strong>{formatNumber(creditCount)}</strong>
            </div>
            <div>
              <span>Credits</span>
              <strong>{formatMoney(creditTotal)}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function CustomerModal({
  busy,
  errors,
  form,
  modal,
  onClose,
  onCommit,
  onFormChange,
  onPreview,
  preview,
}) {
  const canCommit = Boolean(preview?.validation?.valid);
  const previewCustomer = preview?.preview?.customer;

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>Customer Management</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {modal.mode === "status" ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {modal.customer.customer_number} from {modal.customer.status} to {modal.targetStatus}
            </strong>
            <p>
              Status changes are previewed first and only persist after confirmed commit. Active customers are eligible for future AR invoice creation; Credit Hold, Draft, Blocked, and Inactive customers are not.
            </p>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
          </div>
        ) : (
          <div className="form-grid">
            <label className="form-field">
              <span>Customer number</span>
              <input
                disabled={modal.mode === "edit"}
                onChange={(event) => onFormChange("customer_number", event.target.value)}
                value={form.customer_number}
              />
            </label>
            <label className="form-field">
              <span>Customer name</span>
              <input
                onChange={(event) => onFormChange("customer_name", event.target.value)}
                value={form.customer_name}
              />
            </label>
            <label className="form-field">
              <span>Customer type</span>
              <select
                onChange={(event) => onFormChange("customer_type", event.target.value)}
                value={form.customer_type}
              >
                {!customerTypes.includes(form.customer_type) && <option value={form.customer_type}>{form.customer_type}</option>}
                {customerTypes.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Payment terms</span>
              <select
                onChange={(event) => onFormChange("payment_terms", event.target.value)}
                value={form.payment_terms}
              >
                {!customerPaymentTerms.includes(form.payment_terms) && <option value={form.payment_terms}>{form.payment_terms}</option>}
                {customerPaymentTerms.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Default currency</span>
              <select
                onChange={(event) => onFormChange("default_currency", event.target.value)}
                value={form.default_currency}
              >
                {!customerCurrencies.includes(form.default_currency) && <option value={form.default_currency}>{form.default_currency}</option>}
                {customerCurrencies.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="form-field">
              <span>Credit limit</span>
              <input
                onChange={(event) => onFormChange("credit_limit", event.target.value)}
                value={form.credit_limit}
              />
            </label>
            <label className="form-field">
              <span>Tax ID</span>
              <input
                onChange={(event) => onFormChange("tax_id", event.target.value)}
                value={form.tax_id}
              />
            </label>
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select
                  onChange={(event) => onFormChange("status", event.target.value)}
                  value={form.status}
                >
                  {customerStatuses.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field span-2">
              <span>Billing address line 1</span>
              <input
                onChange={(event) => onFormChange("billing_address_line1", event.target.value)}
                value={form.billing_address_line1}
              />
            </label>
            <label className="form-field span-2">
              <span>Billing address line 2</span>
              <input
                onChange={(event) => onFormChange("billing_address_line2", event.target.value)}
                value={form.billing_address_line2}
              />
            </label>
            <label className="form-field">
              <span>Billing city</span>
              <input
                onChange={(event) => onFormChange("billing_city", event.target.value)}
                value={form.billing_city}
              />
            </label>
            <label className="form-field">
              <span>Billing state</span>
              <input
                onChange={(event) => onFormChange("billing_state", event.target.value)}
                value={form.billing_state}
              />
            </label>
            <label className="form-field">
              <span>Billing postal code</span>
              <input
                onChange={(event) => onFormChange("billing_postal_code", event.target.value)}
                value={form.billing_postal_code}
              />
            </label>
            <label className="form-field">
              <span>Billing country</span>
              <input
                onChange={(event) => onFormChange("billing_country", event.target.value)}
                value={form.billing_country}
              />
            </label>
            <label className="form-field span-2">
              <span>Shipping address line 1</span>
              <input
                onChange={(event) => onFormChange("shipping_address_line1", event.target.value)}
                value={form.shipping_address_line1}
              />
            </label>
            <label className="form-field span-2">
              <span>Shipping address line 2</span>
              <input
                onChange={(event) => onFormChange("shipping_address_line2", event.target.value)}
                value={form.shipping_address_line2}
              />
            </label>
            <label className="form-field">
              <span>Shipping city</span>
              <input
                onChange={(event) => onFormChange("shipping_city", event.target.value)}
                value={form.shipping_city}
              />
            </label>
            <label className="form-field">
              <span>Shipping state</span>
              <input
                onChange={(event) => onFormChange("shipping_state", event.target.value)}
                value={form.shipping_state}
              />
            </label>
            <label className="form-field">
              <span>Shipping postal code</span>
              <input
                onChange={(event) => onFormChange("shipping_postal_code", event.target.value)}
                value={form.shipping_postal_code}
              />
            </label>
            <label className="form-field">
              <span>Shipping country</span>
              <input
                onChange={(event) => onFormChange("shipping_country", event.target.value)}
                value={form.shipping_country}
              />
            </label>
            <label className="form-field">
              <span>Contact name</span>
              <input
                onChange={(event) => onFormChange("contact_name", event.target.value)}
                value={form.contact_name}
              />
            </label>
            <label className="form-field">
              <span>Contact email</span>
              <input
                onChange={(event) => onFormChange("contact_email", event.target.value)}
                type="email"
                value={form.contact_email}
              />
            </label>
            <label className="form-field">
              <span>Contact phone</span>
              <input
                onChange={(event) => onFormChange("contact_phone", event.target.value)}
                value={form.contact_phone}
              />
            </label>
            <label className="form-field">
              <span>Actor</span>
              <input
                onChange={(event) => onFormChange("actor", event.target.value)}
                type="email"
                value={form.actor}
              />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />

        {previewCustomer && (
          <div className="preview-summary">
            <div>
              <span>Customer</span>
              <strong>
                {previewCustomer.customer_number} - {previewCustomer.customer_name}
              </strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Invoice eligibility</span>
              <strong>{preview.preview.invoice_eligible_after_commit ? "Eligible" : "Not eligible"}</strong>
            </div>
            <div>
              <span>Credit hold</span>
              <strong>{preview.preview.credit_hold_after_commit ? "On hold" : "Clear"}</strong>
            </div>
            <div>
              <span>Credit limit</span>
              <strong>{formatMoney(previewCustomer.credit_limit)}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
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

function ErpAdministrationPage({
  analytics,
  canManage,
  busy,
  errors,
  form,
  loading,
  modal,
  onClose,
  onCommit,
  onCreate,
  onEdit,
  onFormChange,
  onPreview,
  onRefresh,
  onNavigate,
  onStatusChange,
  preview,
  records,
  role,
}) {
  const allRecords = adminConfigAreas.flatMap((area) => records[area.key] ?? []);
  const activeRecords = allRecords.filter((record) => record.status === "Active").length;
  const draftRecords = allRecords.filter((record) => record.status === "Draft").length;
  const retiredRecords = allRecords.filter((record) => record.status === "Retired").length;

  return (
    <>
      <section className="status-strip compact" aria-label="ERP Administration configuration status">
        <Metric label="Config areas" value={formatNumber(adminConfigAreas.length)} tone="teal" />
        <Metric label="Records" value={formatNumber(allRecords.length)} tone="green" />
        <Metric label="Active" value={formatNumber(activeRecords)} tone="green" />
        <Metric label="Draft" value={formatNumber(draftRecords)} tone="amber" />
        <Metric label="Retired" value={formatNumber(retiredRecords)} tone="red" />
      </section>

      <section className="content-grid">
        <Panel title="ERP Administration Configuration" meta={loading ? "loading" : "ERP-10 active"} wide>
          <div className="module-intro module-intro-actions">
            <p>
              Administration now owns the shared configuration foundation for approval rules, payment terms, tax codes, numbering sequences, reason codes, posting rules, currencies, and module settings.
            </p>
            <button className="control-button compact" disabled={loading} onClick={onRefresh} type="button">
              <RefreshCw size={16} />
              <span>Refresh</span>
            </button>
          </div>
          <ReadinessCards
            cards={[
              ["Preview", "Active", "Configuration changes return non-mutating previews before commit."],
              ["Commit", canManage ? "Active" : "Restricted", "Commits require X-Confirm-Generation: true, an allowed admin role, and append audit events."],
              ["Persistence", "Active", "CSV catalogs and module_settings.json are stored under data/erp."],
              ["RBAC", "Active", "X-ERP-User and X-ERP-Role headers drive local role checks while missing headers default to System Admin."],
            ]}
          />
          {!canManage && (
            <StatusNotice
              tone="amber"
              title="Administration commits restricted"
              message={`${role} can review configuration and the RBAC matrix, but configuration commits require System Admin or ERP Admin.`}
            />
          )}
          {errors.length > 0 && !modal && <ValidationErrors errors={errors} />}
        </Panel>

        <RolePermissionMatrix activeRole={role} />

        <AnalyticsReadinessSection analytics={analytics} role={role} />

        <AccountingConfigurationDiagnosticsSection
          onOpenFinancialClose={() => onNavigate?.("Financial Reporting")}
          onOpenPostingRules={() => onCreate("posting-rules")}
          onOpenSubledgerPosting={() => onNavigate?.("Subledger Posting")}
        />

        {adminConfigAreas.map((area) => (
          <AdminConfigSection
            area={area}
            busy={busy}
            canManage={canManage}
            key={area.key}
            loading={loading}
            onCreate={onCreate}
            onEdit={onEdit}
            onRefresh={onRefresh}
            onStatusChange={onStatusChange}
            records={records[area.key] ?? []}
          />
        ))}
      </section>

      {modal && (
        <AdminConfigModal
          busy={busy}
          errors={errors}
          form={form}
          modal={modal}
          onClose={onClose}
          onCommit={onCommit}
          onFormChange={onFormChange}
          onPreview={onPreview}
          preview={preview}
          canManage={canManage}
          role={role}
        />
      )}
    </>
  );
}

function AdminConfigSection({ area, busy, canManage, loading, onCreate, onEdit, onRefresh, onStatusChange, records }) {
  return (
    <Panel title={area.title} meta={loading ? "loading" : `${formatNumber(records.length)} records`} wide>
      <div className="module-intro module-intro-actions">
        <p>{area.description}</p>
        <div className="control-grid compact">
          <button className="control-button compact primary" disabled={busy || !canManage} onClick={() => onCreate(area.key)} type="button">
            <Plus size={16} />
            <span>Create</span>
          </button>
          <button className="control-button compact" disabled={loading} onClick={onRefresh} type="button">
            <RefreshCw size={16} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {records.length ? (
        <AdminConfigTable
          area={area}
          busy={busy}
          canManage={canManage}
          onEdit={onEdit}
          onStatusChange={onStatusChange}
          records={records}
        />
      ) : (
        <div className="empty-state tall">
          No {area.title.toLowerCase()} records exist yet. Add the first configuration record here; consuming transactional workflows will be connected in later sprints.
        </div>
      )}
    </Panel>
  );
}

function AdminConfigTable({ area, busy, canManage, onEdit, onStatusChange, records }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Code</th>
            <th>Name</th>
            <th>Scope</th>
            <th>Values</th>
            <th>Status</th>
            <th>Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {records.map((record) => (
            <tr key={record[area.idField]}>
              <td>{record[area.codeField]}</td>
              <td>{record[area.nameField] || "Baseline"}</td>
              <td>{adminConfigScope(record)}</td>
              <td>{adminConfigValueSummary(area, record)}</td>
              <td>
                <StatusBadge status={record.status} />
              </td>
              <td>{record.updated_at || record.created_at || "Not updated"}</td>
              <td>
                <div className="row-actions">
                  <button
                    className="icon-button"
                    disabled={busy || !canManage}
                    onClick={() => onEdit(area.key, record)}
                    title={`Edit ${area.title}`}
                    type="button"
                  >
                    <Edit3 size={15} />
                  </button>
                  {adminConfigStatusActions(record.status).map(({ icon: Icon, label, status }) => (
                    <button
                      className="icon-button"
                      disabled={busy || !canManage}
                      key={status}
                      onClick={() => onStatusChange(area.key, record, status)}
                      title={label}
                      type="button"
                    >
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

function AdminConfigModal({ busy, canManage, errors, form, modal, onClose, onCommit, onFormChange, onPreview, preview, role }) {
  const area = adminConfigArea(modal.areaKey);
  const canCommit = Boolean(preview?.validation?.valid) && canManage;
  const previewRecord = preview?.preview?.record;
  const isStatusMode = modal.mode === "status";

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="workflow-modal" aria-modal="true" role="dialog">
        <div className="modal-heading">
          <div>
            <span>ERP Administration</span>
            <h2>{modal.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} title="Close" type="button">
            <X size={17} />
          </button>
        </div>

        {isStatusMode ? (
          <div className="status-change-summary">
            <span>Requested transition</span>
            <strong>
              {adminConfigRecordLabel(area, modal.record)} from {modal.record.status} to {modal.targetStatus}
            </strong>
            <p>Status changes are previewed first and persist only after confirmed commit.</p>
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
            {modal.targetStatus === "Retired" && area.fields.some(([field]) => field === "retired_date") && (
              <label className="form-field">
                <span>Retired date</span>
                <input
                  onChange={(event) => onFormChange("retired_date", event.target.value)}
                  type="date"
                  value={form.retired_date}
                />
              </label>
            )}
          </div>
        ) : (
          <div className="form-grid">
            {area.fields.map(([field, label, type]) => (
              <AdminConfigField
                disabled={modal.mode === "edit" && adminConfigLockedOnEdit(area, field)}
                field={field}
                key={field}
                label={label}
                onChange={onFormChange}
                type={type}
                value={form[field] ?? ""}
              />
            ))}
            {modal.mode === "create" && (
              <label className="form-field">
                <span>Status</span>
                <select onChange={(event) => onFormChange("status", event.target.value)} value={form.status}>
                  {adminConfigStatuses.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="form-field">
              <span>Actor</span>
              <input onChange={(event) => onFormChange("actor", event.target.value)} type="email" value={form.actor} />
            </label>
          </div>
        )}

        <ValidationErrors errors={errors} />
        {!canManage && (
          <StatusNotice
            tone="amber"
            title="Commit unavailable for selected role"
            message={`${role} can inspect this workflow, but configuration commits require System Admin or ERP Admin.`}
          />
        )}

        {previewRecord && (
          <div className="preview-summary">
            <div>
              <span>Record</span>
              <strong>{adminConfigRecordLabel(area, previewRecord)}</strong>
            </div>
            <div>
              <span>Status</span>
              <strong>
                {preview.preview.status_before
                  ? `${preview.preview.status_before} to ${preview.preview.status_after}`
                  : preview.preview.status_after}
              </strong>
            </div>
            <div>
              <span>Persistence</span>
              <strong>{area.key === "module-settings" ? "JSON" : "CSV"}</strong>
            </div>
            <div>
              <span>Audit</span>
              <strong>{preview.impact_summary.audit_event === "will_append_on_commit" ? "Ready" : "Blocked"}</strong>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button className="control-button compact" disabled={busy} onClick={onClose} type="button">
            <X size={16} />
            <span>Cancel</span>
          </button>
          <button className="control-button compact" disabled={busy} onClick={onPreview} type="button">
            <Eye size={16} />
            <span>Preview</span>
          </button>
          <button
            className="control-button compact primary"
            disabled={busy || !canCommit}
            onClick={onCommit}
            type="button"
          >
            <Save size={16} />
            <span>Commit</span>
          </button>
        </div>
      </section>
    </div>
  );
}

function AdminConfigField({ disabled, field, label, onChange, type, value }) {
  const options = adminConfigFieldOptions(field, value);
  if (options.length) {
    return (
      <label className="form-field">
        <span>{label}</span>
        <select disabled={disabled} onChange={(event) => onChange(field, event.target.value)} value={value}>
          <option value="">Select...</option>
          {options.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>
      </label>
    );
  }
  return (
    <label className="form-field">
      <span>{label}</span>
      <input
        disabled={disabled}
        onChange={(event) => onChange(field, event.target.value)}
        step={type === "number" ? adminConfigNumberStep(field) : undefined}
        type={type ?? "text"}
        value={value}
      />
    </label>
  );
}

function adminConfigFieldOptions(field, value) {
  const options = adminConfigSelectOptions[field] ?? [];
  if (!value || options.includes(value)) return options;
  return [value, ...options];
}

function adminConfigLockedOnEdit(area, field) {
  if (field === area.codeField) return true;
  return area.key === "module-settings" && field === "module";
}

function adminConfigNumberStep(field) {
  return ["due_days", "discount_days", "next_number", "padding", "decimal_places"].includes(field) ? "1" : "0.01";
}

function adminConfigRecordLabel(area, record) {
  const code = record?.[area.codeField] || record?.[area.idField] || "New record";
  const name = record?.[area.nameField] ?? "";
  return name && name !== code ? `${code} - ${name}` : code;
}

function adminConfigScope(record) {
  const scope = [record.module, record.workflow || record.document_type].filter(Boolean).join(" / ");
  return scope || record.tax_type || "Global";
}

function adminConfigValueSummary(area, record) {
  const skipped = new Set([area.codeField, area.nameField, "status", "retired_date"]);
  const values = area.fields
    .filter(([field]) => !skipped.has(field) && record[field])
    .slice(0, 3)
    .map(([field, label]) => `${label}: ${adminConfigDisplayValue(field, record[field])}`);
  return values.length ? values.join(" | ") : "Baseline";
}

function adminConfigDisplayValue(field, value) {
  if (["threshold_amount"].includes(field)) return formatMoney(value);
  if (["tax_rate", "discount_percent"].includes(field)) return `${value}%`;
  return String(value);
}

function adminConfigStatusActions(status) {
  if (status === "Retired") return [];
  if (status === "Draft") {
    return [
      { status: "Active", label: "Activate configuration", icon: CheckCircle2 },
      { status: "Inactive", label: "Deactivate configuration", icon: Ban },
      { status: "Retired", label: "Retire configuration", icon: Archive },
    ];
  }
  if (status === "Active") {
    return [
      { status: "Inactive", label: "Deactivate configuration", icon: Ban },
      { status: "Retired", label: "Retire configuration", icon: Archive },
    ];
  }
  if (status === "Inactive") {
    return [
      { status: "Active", label: "Activate configuration", icon: CheckCircle2 },
      { status: "Retired", label: "Retire configuration", icon: Archive },
    ];
  }
  return [];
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

function RolePermissionMatrix({ activeRole }) {
  return (
    <Panel title="Role Permission Matrix" meta="read-only RBAC baseline" wide>
      <div className="module-intro">
        <p>
          Local ERP requests send X-ERP-User and X-ERP-Role headers from the topbar.
        </p>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Role</th>
              <th>Permission scope</th>
              <th>Mode</th>
            </tr>
          </thead>
          <tbody>
            {erpRoleMatrix.map(([role, scope]) => (
              <tr className={role === activeRole ? "selected-row" : ""} key={role}>
                <td>{role}</td>
                <td>{scope}</td>
                <td>
                  <StatusBadge status={role === "Auditor" ? "Read Only" : role === "System Admin" ? "Full Access" : "Scoped"} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}

function AnalyticsReadinessSection({ analytics, role }) {
  const taxonomy = analytics?.taxonomy ?? { subject_areas: [], entries: [] };
  const summary = analytics?.summary ?? {};
  const events = analytics?.events ?? [];
  const dataQuality = analytics?.dataQuality ?? {};
  const moduleCoverage = analytics?.moduleCoverage?.modules ?? [];
  const lineage = analytics?.lineage;
  const filters = analytics?.filters ?? defaultAnalyticsEventFilters();
  const lineageForm = analytics?.lineageForm ?? defaultAnalyticsLineageForm();
  const issues = dataQuality.issues ?? [];
  const readyModules = moduleCoverage.filter((row) => row.readiness_status === "Ready").length;
  const subjectAreas = taxonomy.subject_areas ?? [];
  const taxonomyEntries = taxonomy.entries ?? [];
  const domainOptions = [
    "",
    "General Ledger",
    "Accounts Payable",
    "Accounts Receivable",
    "Procurement",
    "Inventory",
    "Fixed Assets",
    "Financial Close",
    "Administration",
    "Reporting",
  ];
  const actionOptions = ["", "CREATE", "UPDATE", "STATUS_CHANGE", "POST", "APPROVE", "REJECT", "VOID", "workflow_commit"];
  const recordTypeOptions = [
    "chart_of_account",
    "fiscal_period",
    "journal_entry",
    "journal_entry_line",
    "vendor",
    "ap_invoice",
    "purchase_order",
    "inventory_transaction",
    "customer",
    "ar_invoice",
    "fixed_asset",
    "financial_close_run",
    "module_setting",
  ];

  return (
    <Panel title="Analytics Readiness" meta={analytics?.loading ? "loading" : "read-only foundation"} wide>
      <div className="module-intro module-intro-actions">
        <p>
          ERP analytics reads committed ERP files and workflow metadata for coverage, lineage, and data quality.
        </p>
        <div className="control-grid compact">
          <button className="control-button compact" disabled={analytics?.loading} onClick={analytics?.onRefresh} type="button">
            <RefreshCw size={16} />
            <span>Refresh</span>
          </button>
          <button className="control-button compact" disabled={analytics?.loading} onClick={analytics?.onReset} type="button">
            <X size={16} />
            <span>Reset</span>
          </button>
        </div>
      </div>

      <ReadinessCards
        cards={[
          ["Taxonomy", `${formatNumber(subjectAreas.length)} areas`, "ERP domains are mapped for analytics."],
          ["Events", formatNumber(summary.total_event_count ?? events.length), "Audit events are normalized without append."],
          ["Quality", issues.length ? `${formatNumber(issues.length)} issues` : "Clean", "Committed records are checked for lineage and keys."],
          ["RBAC", role === "Auditor" ? "Auditor" : "Scoped", "Read-only analytics uses report.read access."],
        ]}
      />

      {analytics?.error && <StatusNotice tone="red" title="Analytics Readiness unavailable" message={analytics.error} />}

      <section className="status-strip compact" aria-label="ERP Analytics Readiness metrics">
        <Metric label="Taxonomy entries" value={formatNumber(taxonomyEntries.length)} tone="teal" />
        <Metric label="Events" value={formatNumber(summary.total_event_count ?? events.length)} tone="green" />
        <Metric label="Confirmed" value={formatNumber(summary.confirmed_commit_count)} tone="green" />
        <Metric label="DQ errors" value={formatNumber(dataQuality.failed_check_count)} tone={dataQuality.failed_check_count ? "red" : "green"} />
        <Metric label="Ready modules" value={`${formatNumber(readyModules)} / ${formatNumber(moduleCoverage.length)}`} tone="violet" />
      </section>

      <div className="report-filter-grid audit-filter-grid">
        <label className="form-field">
          <span>Domain</span>
          <select disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("domain", event.target.value)} value={filters.domain}>
            {domainOptions.map((option) => (
              <option key={option || "all"} value={option}>
                {option || "All domains"}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Workflow</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("workflow", event.target.value)} value={filters.workflow} />
        </label>
        <label className="form-field">
          <span>Action</span>
          <select disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("action", event.target.value)} value={filters.action}>
            {actionOptions.map((option) => (
              <option key={option || "all"} value={option}>
                {option || "All actions"}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Record type</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("record_type", event.target.value)} value={filters.record_type} />
        </label>
        <label className="form-field">
          <span>Record id</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("record_id", event.target.value)} value={filters.record_id} />
        </label>
        <label className="form-field">
          <span>Actor</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("actor", event.target.value)} value={filters.actor} />
        </label>
        <label className="form-field">
          <span>Role</span>
          <select disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("role", event.target.value)} value={filters.role}>
            {["", ...erpRoles].map((option) => (
              <option key={option || "all"} value={option}>
                {option || "All roles"}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Source operation</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onFilterChange("source_operation_id", event.target.value)} value={filters.source_operation_id} />
        </label>
      </div>

      <AnalyticsModuleCoverageTable rows={moduleCoverage} />
      <AnalyticsDataQualityTable issues={issues} />
      <AnalyticsEventsTable events={events} />

      <div className="report-filter-grid">
        <label className="form-field">
          <span>Lineage type</span>
          <select disabled={analytics?.loading} onChange={(event) => analytics?.onLineageFormChange("record_type", event.target.value)} value={lineageForm.record_type}>
            {recordTypeOptions.map((option) => (
              <option key={option} value={option}>
                {option.replaceAll("_", " ")}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Lineage id</span>
          <input disabled={analytics?.loading} onChange={(event) => analytics?.onLineageFormChange("record_id", event.target.value)} value={lineageForm.record_id} />
        </label>
        <button className="control-button compact" disabled={analytics?.loading} onClick={analytics?.onLineageLookup} type="button">
          <Eye size={16} />
          <span>Lineage</span>
        </button>
      </div>
      <AnalyticsLineageSummary lineage={lineage} />
    </Panel>
  );
}

function AnalyticsModuleCoverageTable({ rows }) {
  if (!rows.length) {
    return <div className="empty-state tall">No module coverage rows are available.</div>;
  }
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Subject area</th>
            <th>Status</th>
            <th>Score</th>
            <th>Events</th>
            <th>Records</th>
            <th>Missing source</th>
            <th>Issues</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.module}>
              <td>{row.module}</td>
              <td>
                <StatusBadge status={row.readiness_status} />
              </td>
              <td>{formatNumber(row.readiness_score)}</td>
              <td>{formatNumber(row.event_count)}</td>
              <td>{formatNumber(row.records_scanned)}</td>
              <td>{formatNumber(row.records_missing_source_operation_id)}</td>
              <td>
                {formatNumber(row.data_quality_error_count)} errors / {formatNumber(row.data_quality_warning_count)} warnings
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function AnalyticsDataQualityTable({ issues }) {
  if (!issues.length) {
    return <div className="empty-state tall">No analytics data quality issues were found.</div>;
  }
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Severity</th>
            <th>Check</th>
            <th>Record</th>
            <th>Field</th>
            <th>Issue</th>
            <th>Remediation</th>
          </tr>
        </thead>
        <tbody>
          {issues.slice(0, 12).map((issue, index) => (
            <tr key={`${issue.record_type}-${issue.record_id}-${issue.check_code}-${index}`}>
              <td>
                <StatusBadge status={issue.severity} />
              </td>
              <td>{String(issue.check_code || "").replaceAll("_", " ")}</td>
              <td>{[issue.record_type, issue.record_id].filter(Boolean).join(" / ") || issue.file_name}</td>
              <td>{issue.field_name || "Record"}</td>
              <td>{issue.issue_summary}</td>
              <td>{issue.recommended_remediation || "Review source workflow metadata."}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {issues.length > 12 && <div className="empty-state">Showing 12 of {formatNumber(issues.length)} data quality issues.</div>}
    </div>
  );
}

function AnalyticsEventsTable({ events }) {
  if (!events.length) {
    return <div className="empty-state tall">No workflow events match the current analytics filters.</div>;
  }
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Timestamp</th>
            <th>Area</th>
            <th>Workflow</th>
            <th>Action</th>
            <th>Record</th>
            <th>Actor</th>
            <th>Role</th>
            <th>Authorization</th>
          </tr>
        </thead>
        <tbody>
          {events.slice(0, 12).map((event) => (
            <tr key={event.operation_id || `${event.record_type}-${event.record_id}-${event.timestamp}`}>
              <td>{event.timestamp || "Not recorded"}</td>
              <td>{event.analytics_subject_area || event.domain || "Unassigned"}</td>
              <td>{event.workflow || "Not recorded"}</td>
              <td>{event.action || "Not recorded"}</td>
              <td>{[event.record_type, event.record_id].filter(Boolean).join(" / ") || "Not recorded"}</td>
              <td>{event.actor || "Not recorded"}</td>
              <td>{event.role || "not_recorded"}</td>
              <td>
                <StatusBadge status={event.authorization_result || "not_recorded"} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {events.length > 12 && <div className="empty-state">Showing 12 of {formatNumber(events.length)} workflow events.</div>}
    </div>
  );
}

function AnalyticsLineageSummary({ lineage }) {
  if (!lineage) {
    return <div className="empty-state tall">No lineage record is selected.</div>;
  }
  if (lineage.status === "not_found") {
    return (
      <StatusNotice
        tone="amber"
        title="Lineage not found"
        message={(lineage.lineage_warnings ?? []).join(" ") || "No matching committed record was found."}
      />
    );
  }
  const warnings = lineage.lineage_warnings ?? [];
  const creatingEvent = lineage.creating_event ?? {};
  return (
    <div className="preview-summary">
      <div>
        <span>Record</span>
        <strong>{[lineage.record_type, lineage.record_id].filter(Boolean).join(" / ")}</strong>
      </div>
      <div>
        <span>Source workflow</span>
        <strong>{lineage.source_workflow || "Missing"}</strong>
      </div>
      <div>
        <span>Source operation</span>
        <strong>{lineage.source_operation_id || "Missing"}</strong>
      </div>
      <div>
        <span>Creating event</span>
        <strong>{creatingEvent.operation_id || "Not matched"}</strong>
      </div>
      <div>
        <span>Lifecycle</span>
        <strong>{(lineage.lifecycle_statuses ?? []).join(", ") || "Not recorded"}</strong>
      </div>
      <div>
        <span>Related events</span>
        <strong>{formatNumber((lineage.related_events ?? []).length)}</strong>
      </div>
      <div>
        <span>Parents</span>
        <strong>{formatNumber((lineage.parent_records ?? []).length)}</strong>
      </div>
      <div>
        <span>Children</span>
        <strong>{formatNumber((lineage.child_records ?? []).length)}</strong>
      </div>
      {warnings.length > 0 && (
        <div>
          <span>Warnings</span>
          <strong>{warnings.join(" ")}</strong>
        </div>
      )}
    </div>
  );
}

function AuditLogPage({ error, events, filters, loading, onFilterChange, onRefresh, onReset, role }) {
  const confirmedCount = events.filter((event) => Boolean(event.confirm_generation)).length;
  return (
    <>
      <section className="status-strip compact" aria-label="ERP Audit Log status">
        <Metric label="Events" value={formatNumber(events.length)} tone="teal" />
        <Metric label="Confirmed" value={formatNumber(confirmedCount)} tone="green" />
        <Metric label="Role" value={role} tone={role === "Auditor" ? "amber" : "violet"} />
      </section>

      <section className="content-grid">
        <Panel title="ERP Audit Log" meta="metadata/workflow_operations.json" wide>
          <div className="module-intro module-intro-actions">
            <p>
              Workflow commits append standardized operation events. This view reads the ledger without mutating it and handles older records that do not yet contain RBAC metadata.
            </p>
            <div className="control-grid compact">
              <button className="control-button compact" disabled={loading} onClick={onRefresh} type="button">
                <RefreshCw size={16} />
                <span>Refresh</span>
              </button>
              <button className="control-button compact" disabled={loading} onClick={onReset} type="button">
                <X size={16} />
                <span>Reset</span>
              </button>
            </div>
          </div>
          {error && <StatusNotice tone="red" title="Audit Log unavailable" message={error} />}
          <AuditLogFilters filters={filters} loading={loading} onFilterChange={onFilterChange} />
          {events.length ? <AuditLogTable events={events} /> : <div className="empty-state tall">No audit events match the current filters.</div>}
        </Panel>
      </section>
    </>
  );
}

function AuditLogFilters({ filters, loading, onFilterChange }) {
  const domainOptions = [
    "",
    "Administration",
    "General Ledger",
    "Accounts Payable",
    "Accounts Receivable",
    "Procurement",
    "Inventory",
    "Fixed Assets",
  ];
  return (
    <div className="report-filter-grid audit-filter-grid">
      <label className="form-field">
        <span>Module</span>
        <input disabled={loading} onChange={(event) => onFilterChange("module", event.target.value)} value={filters.module} />
      </label>
      <label className="form-field">
        <span>Domain</span>
        <select disabled={loading} onChange={(event) => onFilterChange("domain", event.target.value)} value={filters.domain}>
          {domainOptions.map((option) => (
            <option key={option || "all"} value={option}>
              {option || "All domains"}
            </option>
          ))}
        </select>
      </label>
      <label className="form-field">
        <span>Workflow</span>
        <input disabled={loading} onChange={(event) => onFilterChange("workflow", event.target.value)} value={filters.workflow} />
      </label>
      <label className="form-field">
        <span>Action</span>
        <input disabled={loading} onChange={(event) => onFilterChange("action", event.target.value)} value={filters.action} />
      </label>
      <label className="form-field">
        <span>Actor</span>
        <input disabled={loading} onChange={(event) => onFilterChange("actor", event.target.value)} value={filters.actor} />
      </label>
      <label className="form-field">
        <span>Record type</span>
        <input disabled={loading} onChange={(event) => onFilterChange("record_type", event.target.value)} value={filters.record_type} />
      </label>
      <label className="form-field">
        <span>Record ID</span>
        <input disabled={loading} onChange={(event) => onFilterChange("record_id", event.target.value)} value={filters.record_id} />
      </label>
      <label className="form-field">
        <span>Start date</span>
        <input disabled={loading} onChange={(event) => onFilterChange("start_date", event.target.value)} type="date" value={filters.start_date} />
      </label>
      <label className="form-field">
        <span>End date</span>
        <input disabled={loading} onChange={(event) => onFilterChange("end_date", event.target.value)} type="date" value={filters.end_date} />
      </label>
      <label className="form-field">
        <span>Confirmed</span>
        <select
          disabled={loading}
          onChange={(event) => onFilterChange("confirm_generation", event.target.value)}
          value={filters.confirm_generation}
        >
          <option value="">Any</option>
          <option value="true">Confirmed</option>
          <option value="false">Unconfirmed</option>
        </select>
      </label>
      <label className="form-field">
        <span>Status before</span>
        <input disabled={loading} onChange={(event) => onFilterChange("status_before", event.target.value)} value={filters.status_before} />
      </label>
      <label className="form-field">
        <span>Status after</span>
        <input disabled={loading} onChange={(event) => onFilterChange("status_after", event.target.value)} value={filters.status_after} />
      </label>
    </div>
  );
}

function AuditLogTable({ events }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Operation</th>
            <th>Workflow</th>
            <th>Action</th>
            <th>Actor</th>
            <th>Timestamp</th>
            <th>Record</th>
            <th>Status</th>
            <th>Confirm</th>
            <th>Authorization</th>
          </tr>
        </thead>
        <tbody>
          {events.map((event) => (
            <tr key={event.operation_id}>
              <td>{event.operation_id}</td>
              <td>{[event.module, event.domain, event.workflow].filter(Boolean).join(" / ")}</td>
              <td>{event.action || "Not recorded"}</td>
              <td>{event.actor || "Not recorded"}</td>
              <td>{formatTimestamp(event.timestamp)}</td>
              <td>{[event.record_type, event.record_id].filter(Boolean).join(" / ") || "Not recorded"}</td>
              <td>{[event.status_before, event.status_after].filter(Boolean).join(" to ") || "Not recorded"}</td>
              <td>
                <StatusBadge status={event.confirm_generation ? "Confirmed" : "Unconfirmed"} />
              </td>
              <td>{auditAuthorizationLabel(event)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function formatTimestamp(value) {
  if (!value) return "Not recorded";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function auditAuthorizationLabel(event) {
  const role = event.role && event.role !== "not_recorded" ? event.role : "Role not recorded";
  const result = event.authorization_result && event.authorization_result !== "not_recorded" ? event.authorization_result : "legacy event";
  const permission = event.permission_checked && event.permission_checked !== "not_recorded" ? event.permission_checked : "";
  return [role, result, permission].filter(Boolean).join(" / ");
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
